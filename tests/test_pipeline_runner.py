import asyncio
import contextlib
import dataclasses
import functools
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from videotranslator import pipeline_runner
from videotranslator.edge_tts_engine import tts_all, tts_segment
from videotranslator.pipeline_runner import PipelineRuntime, translate_video
from videotranslator.tts_audio import TtsUnavailableError


def _unused(*_args, **_kwargs):
    raise AssertionError("unexpected runtime call")


def _subs_only_runtime(tmp_dir):
    """Minimal runtime for the subs-only path (no TTS, no mux)."""
    def extract_audio(_video_in, audio_raw):
        Path(audio_raw).write_bytes(b"audio")

    def run_ffmpeg(cmd, **_kwargs):
        Path(cmd[-1]).write_bytes(b"resampled")

    return PipelineRuntime(
        languages={"it": {"voices": ["it-IT-TestNeural"]}},
        lang_expansion={"it": 1.0, "en": 1.0},
        suggest_xtts_speed=lambda *_args: (1.25, 1.0, True),
        default_videos_dir=lambda: Path(tmp_dir),
        extract_audio=extract_audio,
        separate_audio=_unused,
        run_ffmpeg=run_ffmpeg,
        transcribe=_unused,
        split_on_punctuation=_unused,
        diarize_audio=_unused,
        assign_speakers=_unused,
        merge_short_segments=_unused,
        repair_split_sentences=_unused,
        expand_tight_slots=_unused,
        add_quality_flag=_unused,
        flag_whisper_suspicious="whisper_suspicious",
        estimate_p90_ratio=_unused,
        tts_speed_factor_for=_unused,
        classify_difficulty=_unused,
        resolve_difficulty_profile=_unused,
        format_profile_log=_unused,
        translate_segments=_unused,
        generate_tts_xtts=_unused,
        generate_tts=_unused,
        build_dubbed_track=_unused,
        has_enough_faces=_unused,
        apply_lipsync=_unused,
    )


def _write_audio(folder, names):
    paths = [os.path.join(folder, name) for name in names]
    for path in paths:
        Path(path).write_bytes(b"audio")
    return paths


class PipelineRunnerTests(unittest.TestCase):
    def test_segments_override_subs_only_uses_injected_runtime(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            video_path = os.path.join(tmp_dir, "input.mp4")
            output_path = os.path.join(tmp_dir, "out.mp4")
            Path(video_path).write_bytes(b"fake")

            def extract_audio(_video_in, audio_raw):
                Path(audio_raw).write_bytes(b"audio")

            def run_ffmpeg(cmd, **_kwargs):
                Path(cmd[-1]).write_bytes(b"resampled")

            runtime = PipelineRuntime(
                languages={"it": {"voices": ["it-IT-TestNeural"]}},
                lang_expansion={"it": 1.0, "en": 1.0},
                suggest_xtts_speed=lambda *_args: (1.25, 1.0, True),
                default_videos_dir=lambda: Path(tmp_dir),
                extract_audio=extract_audio,
                separate_audio=_unused,
                run_ffmpeg=run_ffmpeg,
                transcribe=_unused,
                split_on_punctuation=_unused,
                diarize_audio=_unused,
                assign_speakers=_unused,
                merge_short_segments=_unused,
                repair_split_sentences=_unused,
                expand_tight_slots=_unused,
                add_quality_flag=_unused,
                flag_whisper_suspicious="whisper_suspicious",
                estimate_p90_ratio=_unused,
                tts_speed_factor_for=_unused,
                classify_difficulty=_unused,
                resolve_difficulty_profile=_unused,
                format_profile_log=_unused,
                translate_segments=_unused,
                generate_tts_xtts=_unused,
                generate_tts=_unused,
                build_dubbed_track=_unused,
                has_enough_faces=_unused,
                apply_lipsync=_unused,
            )

            result = translate_video(
                video_path,
                output=output_path,
                lang_target="it",
                no_demucs=True,
                subs_only=True,
                segments_override=[
                    {"start": 0.0, "end": 1.0, "text_src": "hello", "text_tgt": "ciao"}
                ],
                difficulty_profile_enabled=False,
                runtime=runtime,
            )

            self.assertEqual(result["srt"], os.path.join(tmp_dir, "out.srt"))
            self.assertEqual(result["segments"][0]["text_tgt"], "ciao")
            self.assertTrue(os.path.exists(result["srt"]))

    def test_segments_override_subs_only_writes_srt_even_with_no_subs(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            video_path = os.path.join(tmp_dir, "input.mp4")
            output_path = os.path.join(tmp_dir, "out.mp4")
            Path(video_path).write_bytes(b"fake")

            def extract_audio(_video_in, audio_raw):
                Path(audio_raw).write_bytes(b"audio")

            def run_ffmpeg(cmd, **_kwargs):
                Path(cmd[-1]).write_bytes(b"resampled")

            runtime = PipelineRuntime(
                languages={"it": {"voices": ["it-IT-TestNeural"]}},
                lang_expansion={"it": 1.0, "en": 1.0},
                suggest_xtts_speed=lambda *_args: (1.25, 1.0, True),
                default_videos_dir=lambda: Path(tmp_dir),
                extract_audio=extract_audio,
                separate_audio=_unused,
                run_ffmpeg=run_ffmpeg,
                transcribe=_unused,
                split_on_punctuation=_unused,
                diarize_audio=_unused,
                assign_speakers=_unused,
                merge_short_segments=_unused,
                repair_split_sentences=_unused,
                expand_tight_slots=_unused,
                add_quality_flag=_unused,
                flag_whisper_suspicious="whisper_suspicious",
                estimate_p90_ratio=_unused,
                tts_speed_factor_for=_unused,
                classify_difficulty=_unused,
                resolve_difficulty_profile=_unused,
                format_profile_log=_unused,
                translate_segments=_unused,
                generate_tts_xtts=_unused,
                generate_tts=_unused,
                build_dubbed_track=_unused,
                has_enough_faces=_unused,
                apply_lipsync=_unused,
            )

            result = translate_video(
                video_path,
                output=output_path,
                lang_target="it",
                no_demucs=True,
                no_subs=True,
                subs_only=True,
                segments_override=[
                    {"start": 0.0, "end": 1.0, "text_src": "hello", "text_tgt": "ciao"}
                ],
                difficulty_profile_enabled=False,
                runtime=runtime,
            )

            self.assertEqual(result["srt"], os.path.join(tmp_dir, "out.srt"))
            self.assertTrue(os.path.exists(result["srt"]))

    def test_no_subs_omits_srt_from_normal_result(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            video_path = os.path.join(tmp_dir, "input.mp4")
            output_path = os.path.join(tmp_dir, "out.mp4")
            Path(video_path).write_bytes(b"fake")
            tts_file = os.path.join(tmp_dir, "tts.wav")
            Path(tts_file).write_bytes(b"tts")
            dubbed_track = os.path.join(tmp_dir, "dubbed.wav")
            Path(dubbed_track).write_bytes(b"dub")

            def extract_audio(_video_in, audio_raw):
                Path(audio_raw).write_bytes(b"audio")

            def run_ffmpeg(cmd, **_kwargs):
                Path(cmd[-1]).write_bytes(b"resampled")

            runtime = PipelineRuntime(
                languages={"it": {"voices": ["it-IT-TestNeural"]}},
                lang_expansion={"it": 1.0, "en": 1.0},
                suggest_xtts_speed=lambda *_args: (1.25, 1.0, True),
                default_videos_dir=lambda: Path(tmp_dir),
                extract_audio=extract_audio,
                separate_audio=_unused,
                run_ffmpeg=run_ffmpeg,
                transcribe=_unused,
                split_on_punctuation=_unused,
                diarize_audio=_unused,
                assign_speakers=_unused,
                merge_short_segments=_unused,
                repair_split_sentences=_unused,
                expand_tight_slots=_unused,
                add_quality_flag=_unused,
                flag_whisper_suspicious="whisper_suspicious",
                estimate_p90_ratio=_unused,
                tts_speed_factor_for=_unused,
                classify_difficulty=_unused,
                resolve_difficulty_profile=_unused,
                format_profile_log=_unused,
                translate_segments=_unused,
                generate_tts_xtts=_unused,
                generate_tts=lambda *_args, **_kwargs: [tts_file],
                build_dubbed_track=lambda *_args, **_kwargs: dubbed_track,
                has_enough_faces=_unused,
                apply_lipsync=_unused,
            )

            with (
                mock.patch("videotranslator.pipeline_runner.get_duration", return_value=1.0),
                mock.patch("videotranslator.pipeline_runner.mux_video") as mux_video,
                mock.patch("videotranslator.pipeline_runner.save_subtitles") as save_subtitles,
            ):
                result = translate_video(
                    video_path,
                    output=output_path,
                    lang_target="it",
                    no_demucs=True,
                    no_subs=True,
                    segments_override=[
                        {"start": 0.0, "end": 1.0, "text_src": "hello", "text_tgt": "ciao"}
                    ],
                    difficulty_profile_enabled=False,
                    runtime=runtime,
                )

            self.assertEqual(result["video"], output_path)
            self.assertNotIn("srt", result)
            save_subtitles.assert_not_called()
            mux_video.assert_called_once()

    def test_a_face_check_that_cannot_run_keeps_the_finished_dub(self):
        # Field bug: OpenCV 5 has no CascadeClassifier, and the AttributeError
        # killed the job after the dubbed video was already written.
        with tempfile.TemporaryDirectory() as tmp_dir:
            video_path = os.path.join(tmp_dir, "input.mp4")
            output_path = os.path.join(tmp_dir, "out.mp4")
            Path(video_path).write_bytes(b"fake")
            runtime = dataclasses.replace(
                _subs_only_runtime(tmp_dir),
                generate_tts=lambda *_args, **_kwargs: _write_audio(tmp_dir, ["tts.wav"]),
                build_dubbed_track=lambda *_args, **_kwargs: "dubbed.wav",
                has_enough_faces=mock.Mock(side_effect=AttributeError("no CascadeClassifier")),
            )
            with (
                mock.patch("videotranslator.pipeline_runner.get_duration", return_value=1.0),
                mock.patch("videotranslator.pipeline_runner.mux_video") as mux_video,
                mock.patch("builtins.print") as log,
            ):
                result = translate_video(
                    video_path, output=output_path, lang_target="it", no_demucs=True,
                    use_lipsync=True, difficulty_profile_enabled=False, runtime=runtime,
                    segments_override=[
                        {"start": 0.0, "end": 1.0, "text_src": "hello", "text_tgt": "ciao"}
                    ],
                )
        self.assertEqual(result["video"], output_path)
        runtime.has_enough_faces.assert_called_once()
        mux_video.assert_called_once()
        lines = [str(call.args[0]) for call in log.call_args_list if call.args]
        self.assertTrue(any("no CascadeClassifier" in line and "keeping video without lip sync" in line
                            for line in lines), lines)

    def test_default_output_goes_to_the_configured_output_dir(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            video_path = os.path.join(tmp_dir, "input.mp4")
            Path(video_path).write_bytes(b"fake")
            out_dir = os.path.join(tmp_dir, "chosen")

            result = translate_video(
                video_path,
                output=None,
                output_dir=out_dir,
                lang_target="it",
                no_demucs=True,
                subs_only=True,
                segments_override=[
                    {"start": 0.0, "end": 1.0, "text_src": "h", "text_tgt": "c"}
                ],
                difficulty_profile_enabled=False,
                runtime=_subs_only_runtime(tmp_dir),
            )

            self.assertEqual(result["srt"], os.path.join(out_dir, "input_it.srt"))
            self.assertTrue(os.path.isdir(out_dir))

    def test_default_output_falls_back_to_the_app_folder(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            video_path = os.path.join(tmp_dir, "input.mp4")
            Path(video_path).write_bytes(b"fake")

            result = translate_video(
                video_path,
                output=None,
                lang_target="it",
                no_demucs=True,
                subs_only=True,
                segments_override=[
                    {"start": 0.0, "end": 1.0, "text_src": "h", "text_tgt": "c"}
                ],
                difficulty_profile_enabled=False,
                runtime=_subs_only_runtime(tmp_dir),
            )

            expected_dir = os.path.join(tmp_dir, "VideoTranslatorAI")
            self.assertEqual(result["srt"],
                             os.path.join(expected_dir, "input_it.srt"))
            self.assertTrue(os.path.isdir(expected_dir))


if __name__ == "__main__":
    unittest.main()


class VoiceboxBranchTests(unittest.TestCase):
    """tts_engine="voicebox": Voicebox files, or Edge-TTS when it returns None."""

    def _run(self, voicebox_result):
        calls = {}
        with tempfile.TemporaryDirectory() as tmp_dir:
            video_path = os.path.join(tmp_dir, "input.mp4")
            Path(video_path).write_bytes(b"fake")

            def voicebox(segments, vocals, lang, tmp, **kw):
                calls["voicebox"] = (lang, kw["base_url"], kw["engine"])
                if voicebox_result is None:
                    return None
                return _write_audio(tmp, voicebox_result)

            def edge(segments, voice, tmp, rate="+0%"):
                calls["edge"] = voice
                return _write_audio(tmp, ["edge.wav"])

            def build_track(segments, files, *a, **kw):
                calls["files"] = [os.path.basename(f) for f in files]
                return "track.wav"

            runtime = dataclasses.replace(
                _subs_only_runtime(tmp_dir), generate_tts_voicebox=voicebox,
                generate_tts=edge, build_dubbed_track=build_track)
            with mock.patch.object(pipeline_runner, "get_duration", return_value=5.0), \
                    mock.patch.object(pipeline_runner, "mux_video"):
                translate_video(
                    video_path, output=os.path.join(tmp_dir, "out.mp4"), lang_target="it",
                    no_demucs=True, no_subs=True, tts_engine="voicebox",
                    voicebox_url="http://127.0.0.1:17600", voicebox_engine="qwen",
                    segments_override=[{"start": 0.0, "end": 1.0, "text_src": "hi",
                                        "text_tgt": "ciao"}],
                    difficulty_profile_enabled=False, runtime=runtime)
        return calls

    def test_voicebox_files_are_used(self):
        calls = self._run(["vb_0000.wav"])
        self.assertEqual(calls["voicebox"], ("it", "http://127.0.0.1:17600", "qwen"))
        self.assertEqual(calls["files"], ["vb_0000.wav"])
        self.assertNotIn("edge", calls)

    def test_voicebox_failure_falls_back_to_edge(self):
        calls = self._run(None)
        self.assertEqual(calls["files"], ["edge.wav"])
        self.assertEqual(calls["edge"], "it-IT-TestNeural")


class _EdgeCommunicate:
    """Like edge_tts.Communicate.save: the output is opened before connecting."""

    def __init__(self, text, voice, rate="+0%"):
        self.text = text

    async def save(self, out_path):
        with open(out_path, "wb") as audio:
            if self.text != "ok":
                raise ConnectionError("cannot connect")
            audio.write(b"mp3")


class SilentVoiceTests(unittest.TestCase):
    """A dub without any audio is an error, not a silent video."""

    def _run(self, texts, tts_engine="edge", clone_files=()):
        """``clone_files``: content of each XTTS/Voicebox file, None for no file."""
        self.calls = {}
        tmp_obj = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_obj.cleanup)
        tmp_dir = tmp_obj.name
        self.srt = os.path.join(tmp_dir, "out.srt")
        video_path = os.path.join(tmp_dir, "input.mp4")
        Path(video_path).write_bytes(b"fake")

        def clone(segments, vocals, lang, tmp, **_kw):
            paths = [os.path.join(tmp, f"seg_{i:04d}.wav") for i in range(len(segments))]
            for path, content in zip(paths, clone_files):
                if content is not None:
                    Path(path).write_bytes(content)
            return paths

        def edge(segments, voice, tmp, rate="+0%"):
            runner = functools.partial(
                tts_segment, retries=1, communicate_factory=_EdgeCommunicate)
            return asyncio.run(tts_all(segments, voice, tmp, rate, segment_runner=runner))

        def build_track(segments, files, *_a, **_kw):
            self.calls["files"] = [os.path.basename(f) for f in files]
            return "track.wav"

        runtime = dataclasses.replace(
            _subs_only_runtime(tmp_dir), generate_tts_voicebox=clone,
            generate_tts_xtts=clone, generate_tts=edge, build_dubbed_track=build_track)
        self.out = io.StringIO()
        with mock.patch.object(pipeline_runner, "get_duration", return_value=5.0), \
                mock.patch.object(pipeline_runner, "mux_video") as mux, \
                contextlib.redirect_stdout(self.out):
            self.mux = mux
            return translate_video(
                video_path, output=os.path.join(tmp_dir, "out.mp4"), lang_target="it",
                no_demucs=True, tts_engine=tts_engine,
                segments_override=[
                    {"start": float(i), "end": i + 1.0, "text_src": "x", "text_tgt": text}
                    for i, text in enumerate(texts)],
                difficulty_profile_enabled=False, runtime=runtime)

    def test_total_edge_failure_stops_before_muxing_and_keeps_subtitles(self):
        with self.assertRaises(TtsUnavailableError) as raised:
            self._run(["uno", "due"])
        self.assertNotIn("files", self.calls)
        self.mux.assert_not_called()
        self.assertTrue(os.path.exists(self.srt))
        self.assertIn(self.srt, str(raised.exception))
        self.assertNotIn("\n", str(raised.exception))

    def test_partial_failure_is_only_a_warning(self):
        self._run(["uno", "ok"])
        self.mux.assert_called_once()
        self.assertIn("1/2 TTS segments failed", self.out.getvalue())

    def test_nothing_to_say_is_not_an_error(self):
        for texts in ([], ["", "  "], ["..."]):
            for engine in ("edge", "xtts", "voicebox"):
                with self.subTest(texts=texts, engine=engine):
                    self._run(texts, tts_engine=engine)
                    self.mux.assert_called_once()

    def test_cloning_engine_without_audio_degrades_to_edge(self):
        for engine in ("xtts", "voicebox"):
            for clone_files in ((None, None), (b"", b"")):
                with self.subTest(engine=engine, clone_files=clone_files):
                    self._run(["ok", "ok"], engine, clone_files)
                    self.assertEqual(self.calls["files"], ["seg_0000.mp3", "seg_0001.mp3"])

    def test_cloning_engine_and_edge_both_silent_is_an_error(self):
        for engine in ("xtts", "voicebox"):
            with self.subTest(engine=engine), self.assertRaises(TtsUnavailableError):
                self._run(["uno", "due"], engine, (None, None))
            self.mux.assert_not_called()

    def test_cloning_engine_that_loses_most_sentences_degrades_to_edge(self):
        self._run(["ok"] * 5, "xtts", (b"wav", None, None, None, None))
        self.assertTrue(all(name.endswith(".mp3") for name in self.calls["files"]))

    def test_cloning_engine_with_some_audio_is_kept(self):
        self._run(["uno", "due"], "xtts", (None, b"wav"))
        self.assertEqual(self.calls["files"], ["seg_0000.wav", "seg_0001.wav"])


class StopRequestTests(unittest.TestCase):
    """The GUI Stop button: no half-made output survives a stop.

    These runs dub subtitles confirmed in the editor: the .srt with the user's
    corrections is kept.
    """

    def setUp(self):
        from videotranslator import job_cancel
        self.job_cancel = job_cancel
        job_cancel.reset()
        self.addCleanup(job_cancel.reset)
        tmp_obj = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_obj.cleanup)
        self.tmp = tmp_obj.name
        self.video = os.path.join(self.tmp, "input.mp4")
        Path(self.video).write_bytes(b"fake")
        self.output = os.path.join(self.tmp, "out.mp4")

    def _run(self, runtime, *, mux=None, **kwargs):
        def default_mux(_video, _track, output, **_kw):
            Path(output).write_bytes(b"video")
        with mock.patch.object(pipeline_runner, "get_duration", return_value=1.0), \
                mock.patch.object(pipeline_runner, "mux_video", side_effect=mux or default_mux), \
                contextlib.redirect_stdout(io.StringIO()):
            return translate_video(
                self.video, output=self.output, lang_target="it", no_demucs=True,
                difficulty_profile_enabled=False, runtime=runtime,
                segments_override=[{"start": 0.0, "end": 1.0, "text_src": "hi",
                                    "text_tgt": "ciao"}],
                **kwargs)

    def _dub_runtime(self, **overrides):
        def track(*_a, metrics_csv_path=None, **_kw):
            if metrics_csv_path:
                Path(metrics_csv_path).write_text("seg\n", encoding="utf-8")
            return "track.wav"
        fields = dict(generate_tts=lambda *_a, **_kw: _write_audio(self.tmp, ["tts.wav"]),
                      build_dubbed_track=track)
        fields.update(overrides)
        return dataclasses.replace(_subs_only_runtime(self.tmp), **fields)

    def _leftovers(self):
        return sorted(name for name in os.listdir(self.tmp) if name.startswith("out"))

    def test_a_stop_during_the_mux_removes_every_output_of_the_run(self):
        def mux(_video, _track, output, **_kw):
            Path(output).write_bytes(b"half")
            self.job_cancel.request_cancel()
        with self.assertRaises(self.job_cancel.JobCancelled):
            self._run(self._dub_runtime(), mux=mux)
        self.assertEqual(self._leftovers(), ["out.srt"])

    def test_a_stop_during_the_voice_never_reaches_the_mux(self):
        def tts(*_a, **_kw):
            self.job_cancel.request_cancel()
            return []
        mux = mock.Mock()
        with self.assertRaises(self.job_cancel.JobCancelled):
            self._run(self._dub_runtime(generate_tts=tts), mux=mux)
        mux.assert_not_called()
        self.assertEqual(self._leftovers(), ["out.srt"])

    def test_a_stop_during_lip_sync_is_not_a_finished_video(self):
        # Wav2Lip killed by the stop exits with an error; the lip sync
        # fallback must not keep the dub as if the job had finished.
        def lipsync(*_a, **_kw):
            self.job_cancel.request_cancel()
            raise RuntimeError("Wav2Lip failed (exit -15)")
        runtime = self._dub_runtime(has_enough_faces=lambda *_a: (True, 1.0, 15, 15),
                                    apply_lipsync=lipsync)
        with self.assertRaises(self.job_cancel.JobCancelled):
            self._run(runtime, use_lipsync=True)
        self.assertEqual(self._leftovers(), ["out.srt"])

    def test_without_a_stop_the_outputs_stay(self):
        result = self._run(self._dub_runtime())
        self.assertEqual(result["video"], self.output)
        self.assertEqual(self._leftovers(), ["out.mp4", "out.srt", "out_metrics.csv"])

    def test_a_stop_brings_back_the_files_of_an_earlier_run(self):
        self._run(self._dub_runtime())
        for name in ("out.mp4", "out_metrics.csv"):
            Path(self.tmp, name).write_text("earlier")

        def mux(_video, _track, output, **_kw):
            Path(output).write_bytes(b"half")
            self.job_cancel.request_cancel()
        with self.assertRaises(self.job_cancel.JobCancelled):
            self._run(self._dub_runtime(), mux=mux)
        self.assertEqual(self._leftovers(), ["out.mp4", "out.srt", "out_metrics.csv"])
        for name in ("out.mp4", "out_metrics.csv"):
            self.assertEqual(Path(self.tmp, name).read_text(), "earlier")

    def test_an_earlier_output_is_kept_when_the_stop_comes_before_writing(self):
        Path(self.output).write_bytes(b"previous run")

        def tts(*_a, **_kw):
            self.job_cancel.request_cancel()
            return []
        with self.assertRaises(self.job_cancel.JobCancelled):
            self._run(self._dub_runtime(generate_tts=tts), no_subs=True)
        self.assertEqual(Path(self.output).read_bytes(), b"previous run")


class DiarizationWithoutTokenTests(unittest.TestCase):
    def _run(self, hf_token):
        with tempfile.TemporaryDirectory() as tmp_dir:
            video = os.path.join(tmp_dir, "input.mp4")
            Path(video).write_bytes(b"fake")
            diarize = mock.Mock(return_value=[])
            runtime = dataclasses.replace(
                _subs_only_runtime(tmp_dir),
                transcribe=lambda *_a, **_kw: ([{"start": 0.0, "end": 1.0, "text": "hi"}], "en"),
                split_on_punctuation=lambda segs: segs,
                merge_short_segments=lambda segs, **_kw: segs,
                diarize_audio=diarize,
                assign_speakers=lambda segs, _diar: segs,
                translate_segments=lambda segs, *_a, **_kw: [
                    dict(s, text_src=s["text"], text_tgt="ciao") for s in segs],
            )
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                translate_video(
                    video, output=os.path.join(tmp_dir, "out.mp4"), lang_target="it",
                    no_demucs=True, subs_only=True, use_diarization=True,
                    hf_token=hf_token, slot_expansion=False, sentence_repair=False,
                    whisper_sanity=False, difficulty_profile_enabled=False,
                    runtime=runtime)
        return out.getvalue(), diarize

    def test_missing_token_is_said_in_the_log(self):
        log, diarize = self._run("  ")
        diarize.assert_not_called()
        self.assertIn("Diarization skipped: no Hugging Face token", log)

    def test_with_a_token_there_is_no_warning(self):
        log, diarize = self._run("hf_secret_value")
        diarize.assert_called_once()
        self.assertNotIn("Diarization skipped", log)
        self.assertNotIn("hf_secret_value", log)
