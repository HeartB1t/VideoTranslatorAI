import contextlib
import os
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

import numpy as np
import soundfile as sf

from videotranslator import media
from videotranslator.media import (
    build_extract_audio_cmd,
    build_resample_vocals_cmd,
    demucs_apply_kwargs,
    extract_audio,
    media_path_arg,
    run_ffmpeg,
    separate_audio,
    separate_instrumental,
)


class MediaPathArgTests(unittest.TestCase):
    def test_a_relative_path_becomes_absolute(self):
        self.assertEqual(media_path_arg("clip.mp4"),
                         os.path.join(os.getcwd(), "clip.mp4"))

    def test_a_leading_dash_name_is_neutralized(self):
        out = media_path_arg("-weird.mp3")
        self.assertTrue(os.path.isabs(out))
        self.assertFalse(out.startswith("-"))

    def test_an_absolute_path_is_kept(self):
        # Build an already-absolute path for the running OS, so this holds on
        # Windows too (where "/tmp/x" is not absolute).
        absolute = os.path.abspath(os.path.join(os.sep, "x", "out.wav"))
        self.assertTrue(os.path.isabs(absolute))
        self.assertEqual(media_path_arg(absolute), absolute)

    def test_is_idempotent(self):
        once = media_path_arg("clip.mp4")
        self.assertEqual(media_path_arg(once), once)

    def test_accepts_os_pathlike(self):
        from pathlib import Path
        self.assertEqual(media_path_arg(Path("a.flac")), media_path_arg("a.flac"))


class MediaTests(unittest.TestCase):
    def test_build_extract_audio_cmd_matches_pipeline_contract(self):
        cmd = build_extract_audio_cmd("input.mp4", "audio.wav")

        self.assertEqual(cmd[:4], ["ffmpeg", "-y", "-i", "input.mp4"])
        self.assertIn("pcm_s16le", cmd)
        self.assertEqual(cmd[-1], "audio.wav")

    def test_run_ffmpeg_returns_completed_process_on_success(self):
        completed = subprocess.CompletedProcess(["ffmpeg"], 0, stderr="")

        result = run_ffmpeg(["ffmpeg"], run=lambda *_args, **_kwargs: completed)

        self.assertIs(result, completed)

    def test_run_ffmpeg_raises_concise_tail_on_failure(self):
        stderr = "\n".join(f"line {i}" for i in range(12))
        completed = subprocess.CompletedProcess(["ffmpeg"], 1, stderr=stderr)

        with self.assertRaises(RuntimeError) as ctx:
            run_ffmpeg(["ffmpeg"], step="mux", run=lambda *_args, **_kwargs: completed)

        message = str(ctx.exception)
        self.assertIn("mux failed (exit 1)", message)
        self.assertNotIn("line 0", message)
        self.assertIn("line 11", message)

    def test_extract_audio_logs_and_uses_runner(self):
        calls = []
        logs = []

        def runner(cmd, step):
            calls.append((cmd, step))

        extract_audio("video.mp4", "audio.wav", log_cb=logs.append, runner=runner)

        self.assertEqual(calls[0][1], "extract_audio")
        self.assertEqual(calls[0][0], build_extract_audio_cmd("video.mp4", "audio.wav"))
        self.assertEqual(logs[0], "[1/6] Extracting audio from: video.mp4")
        self.assertEqual(logs[-1], "     -> audio.wav")

    def test_build_resample_vocals_cmd_matches_pipeline_contract(self):
        cmd = build_resample_vocals_cmd("vocals_raw.wav", "vocals_16k.wav")

        self.assertEqual(cmd[:4], ["ffmpeg", "-y", "-i", "vocals_raw.wav"])
        self.assertIn("16000", cmd)
        self.assertIn("1", cmd)
        self.assertEqual(cmd[-1], "vocals_16k.wav")

    def test_demucs_apply_kwargs_adds_chunking_when_supported(self):
        def apply_model(_model, _waveform, *, device, segment=None, overlap=None):
            return device, segment, overlap

        kwargs = demucs_apply_kwargs(apply_model, "cuda")

        self.assertEqual(kwargs["device"], "cuda")
        self.assertEqual(kwargs["segment"], 7.0)
        self.assertEqual(kwargs["overlap"], 0.25)

    def test_demucs_apply_kwargs_stays_minimal_for_old_signature(self):
        def apply_model(_model, _waveform, *, device):
            return device

        self.assertEqual(demucs_apply_kwargs(apply_model, "cpu"), {"device": "cpu"})


class _FakeTensor(np.ndarray):
    def numpy(self):
        return np.asarray(self)

    def to(self, device):
        raise AssertionError(f"the full mix must stay on the CPU, not on {device}")


class _FakeDemucs:
    """Stand-in for torch and demucs (CI has neither). The stems of call ``n``
    are the mix times ``STEM_GAINS`` times ``call_gain(n)``."""

    STEM_GAINS = (0.1, 0.2, 0.3, 0.4)

    def __init__(self, cuda=False, call_gain=lambda n: 1.0):
        self.call_gain = call_gain
        self.calls = []
        self.cache_cleared = 0
        torch = types.SimpleNamespace(
            cuda=types.SimpleNamespace(is_available=lambda: cuda,
                                       empty_cache=self._empty_cache),
            no_grad=contextlib.nullcontext,
            from_numpy=lambda a: a.view(_FakeTensor),
        )
        demucs = types.ModuleType("demucs")
        demucs.pretrained = types.SimpleNamespace(
            get_model=lambda _name: types.SimpleNamespace(to=lambda _d: None))
        demucs.apply = types.SimpleNamespace(apply_model=self._apply_model)
        self.modules = {
            "torch": torch, "demucs": demucs,
            "demucs.pretrained": demucs.pretrained, "demucs.apply": demucs.apply,
        }

    def _empty_cache(self):
        self.cache_cleared += 1

    def _apply_model(self, _model, mix, *, device):
        gain = self.call_gain(len(self.calls))
        self.calls.append((mix.shape, device))
        gains = np.array(self.STEM_GAINS, dtype="float32")[None, :, None, None]
        return mix[:, None] * gains * np.float32(gain)


class DemucsSeparationTests(unittest.TestCase):
    """The mix never goes to the GPU as a whole, and a long file is processed in
    bounded blocks joined by a crossfade."""

    SR = 1000
    TOL = 3 / 32768  # two 16-bit roundings

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.src = os.path.join(self.tmp, "in.wav")
        self.out = os.path.join(self.tmp, "out.wav")
        for name, value in (("DEMUCS_BLOCK_SECONDS", 3), ("DEMUCS_OVERLAP_SECONDS", 1)):
            patcher = mock.patch.object(media, name, value, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _write_source(self, frames, channels=2):
        rng = np.random.default_rng(0)
        data = rng.uniform(-0.9, 0.9, (frames, channels))
        sf.write(self.src, data, self.SR, "PCM_16")
        return data

    def _instrumental(self, fake, log_cb=None):
        with mock.patch.dict(sys.modules, fake.modules):
            self.assertEqual(
                separate_instrumental(self.src, self.out, log_cb=log_cb), self.out)
        data, rate = sf.read(self.out, always_2d=True)
        self.assertEqual(rate, self.SR)  # original sample rate, not resampled
        return data

    def test_short_instrumental_is_one_pass_and_stereo(self):
        data = self._write_source(3000)
        fake = _FakeDemucs()
        logs = []
        result = self._instrumental(fake, logs.append)
        self.assertEqual([shape for shape, _ in fake.calls], [(1, 2, 3000)])
        np.testing.assert_allclose(result, data * 0.6, atol=self.TOL)
        self.assertIn("nstrumental", logs[0])

    def test_mono_source_is_duplicated_to_stereo(self):
        data = self._write_source(500, channels=1)
        result = self._instrumental(_FakeDemucs())
        np.testing.assert_allclose(result, np.repeat(data, 2, axis=1) * 0.6, atol=self.TOL)

    def test_long_file_is_split_into_bounded_blocks_without_loss(self):
        # Around the block (3000) and hop (2000) boundaries, and well past them.
        for frames in (3001, 5000, 5001, 7000, 12345):
            with self.subTest(frames=frames):
                data = self._write_source(frames)
                fake = _FakeDemucs()
                result = self._instrumental(fake)
                sizes = [shape[-1] for shape, _ in fake.calls]
                self.assertLessEqual(max(sizes), 3000)
                self.assertGreater(min(sizes), 1000)
                self.assertEqual(len(result), frames)
                np.testing.assert_allclose(result, data * 0.6, atol=self.TOL)

    def test_blocks_are_crossfaded_not_cut(self):
        sf.write(self.src, np.full((9000, 2), 0.5), self.SR, "PCM_16")
        # Blocks that disagree by 50 % would click if they were just joined.
        result = self._instrumental(_FakeDemucs(call_gain=lambda n: 1.0 + 0.5 * (n % 2)))
        self.assertAlmostEqual(result.min(), 0.30, places=3)
        self.assertAlmostEqual(result.max(), 0.45, places=3)
        self.assertLess(np.abs(np.diff(result, axis=0)).max(), 0.001)

    def test_separate_audio_keeps_the_mix_off_the_gpu(self):
        data = self._write_source(7000)
        fake = _FakeDemucs(cuda=True)
        resampled = []
        with mock.patch.dict(sys.modules, fake.modules):
            vocals_16k, bg_path = separate_audio(
                self.src, self.tmp, ffmpeg_runner=lambda cmd, _step: resampled.append(cmd))
        self.assertEqual({device for _, device in fake.calls}, {"cuda"})
        self.assertEqual(fake.cache_cleared, 1)
        vocals_raw = os.path.join(self.tmp, "vocals_raw.wav")
        self.assertEqual(resampled, [build_resample_vocals_cmd(vocals_raw, vocals_16k)])
        mono = data.mean(axis=1)
        np.testing.assert_allclose(sf.read(vocals_raw)[0], mono * 0.4, atol=self.TOL)
        np.testing.assert_allclose(sf.read(bg_path)[0], mono * 0.6, atol=self.TOL)

    def test_a_demucs_failure_reaches_the_caller_and_frees_the_gpu(self):
        # The pipeline catches it and goes on without separation.
        self._write_source(7000)

        def fail_on_second(n):
            if n == 1:
                raise RuntimeError("CUDA out of memory")
            return 1.0

        fake = _FakeDemucs(cuda=True, call_gain=fail_on_second)
        with mock.patch.dict(sys.modules, fake.modules), \
                self.assertRaisesRegex(RuntimeError, "out of memory"):
            separate_audio(self.src, self.tmp, ffmpeg_runner=mock.Mock())
        self.assertEqual(fake.cache_cleared, 1)

    def test_a_stop_is_noticed_between_blocks(self):
        from videotranslator import job_cancel
        self.addCleanup(job_cancel.reset)
        self._write_source(9000)

        def stop(_n):
            job_cancel.request_cancel()
            return 1.0
        fake = _FakeDemucs(call_gain=stop)
        with mock.patch.dict(sys.modules, fake.modules), \
                self.assertRaises(job_cancel.JobCancelled):
            separate_audio(self.src, self.tmp, ffmpeg_runner=mock.Mock())
        self.assertEqual(len(fake.calls), 1)

    def test_an_empty_track_says_why(self):
        self._write_source(0)
        with mock.patch.dict(sys.modules, _FakeDemucs().modules), \
                self.assertRaisesRegex(RuntimeError, "empty"):
            separate_audio(self.src, self.tmp, ffmpeg_runner=mock.Mock())


if __name__ == "__main__":
    unittest.main()
