import tempfile
import unittest
from pathlib import Path
from unittest import mock

from videotranslator.tts_audio import measure_wav_duration_s
from videotranslator.xtts_engine import generate_tts_xtts


class FakeCuda:
    def is_available(self):
        return False

    def empty_cache(self):
        pass

    def manual_seed_all(self, _seed):
        pass


class FakeTorch:
    cuda = FakeCuda()

    def manual_seed(self, _seed):
        pass


class FakeTTSModel:
    calls = []

    def to(self, device):
        self.device = device
        return self

    def tts_to_file(self, **kwargs):
        self.__class__.calls.append(kwargs)
        Path(kwargs["file_path"]).write_bytes(b"wav")


def fake_tts_factory(_model_name):
    return FakeTTSModel()


class XttsEngineTests(unittest.TestCase):
    def setUp(self):
        FakeTTSModel.calls = []

    def test_unsupported_language_returns_none_without_loading_model(self):
        result = generate_tts_xtts(
            [{"text_tgt": "ciao"}],
            "ref.wav",
            "xx",
            "/tmp",
            tts_factory=mock.Mock(side_effect=AssertionError("should not load")),
            torch_module=FakeTorch(),
            log=lambda *args, **kwargs: None,
        )

        self.assertIsNone(result)

    def test_a_stop_ends_the_queue_after_the_sentence_in_progress(self):
        from videotranslator import job_cancel
        self.addCleanup(job_cancel.reset)
        spoken = []

        class StoppingModel(FakeTTSModel):
            def tts_to_file(self, **kwargs):
                spoken.append(kwargs["text"])
                job_cancel.request_cancel()
                super().tts_to_file(**kwargs)

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("videotranslator.xtts_engine.build_vad_reference_tiered",
                           return_value="ref.wav"), \
                self.assertRaises(job_cancel.JobCancelled):
            generate_tts_xtts(
                [{"text_tgt": f"Frase numero {i}", "start": i, "end": i + 1} for i in range(8)],
                "ref.wav", "it", tmp, tts_factory=lambda _name: StoppingModel(),
                torch_module=FakeTorch(), log=lambda *a, **k: None)
        self.assertEqual(len(spoken), 1)

    def test_generate_tts_xtts_uses_fake_model_and_sanitizes_text(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            ref = Path(tmp_str) / "ref.wav"
            ref.write_bytes(b"ref")

            with mock.patch("videotranslator.xtts_engine.build_vad_reference_tiered", return_value=str(ref)):
                files = generate_tts_xtts(
                    [{"start": 0.0, "end": 3.0, "text_tgt": "Ciao: mondo!"}],
                    str(ref),
                    "it",
                    tmp_str,
                    speed=1.35,
                    tts_factory=fake_tts_factory,
                    torch_module=FakeTorch(),
                    log=lambda *args, **kwargs: None,
                )

        self.assertEqual(len(files), 1)
        self.assertEqual(Path(files[0]).name, "seg_0000.wav")
        self.assertEqual(FakeTTSModel.calls[0]["language"], "it")
        self.assertEqual(FakeTTSModel.calls[0]["text"], "Ciao, mondo")
        self.assertLessEqual(FakeTTSModel.calls[0]["speed"], 1.35)


class ScriptedTTSModel:
    """Writes real wav files, one per call, of the given lengths in seconds."""

    SAMPLE_RATE = 24000

    def __init__(self, lengths):
        self.lengths = iter(lengths)

    def to(self, device):
        return self

    def tts_to_file(self, *, file_path, **_kwargs):
        import numpy as np
        import soundfile as sf
        length = next(self.lengths)
        if isinstance(length, Exception):
            Path(file_path).write_bytes(b"RIFF half written")
            raise length
        # Coqui writes wav data whatever the extension says.
        with open(file_path, "wb") as handle:
            sf.write(handle, np.full(int(length * self.SAMPLE_RATE), 0.1), self.SAMPLE_RATE,
                     format="WAV")


class HallucinationRetryTests(unittest.TestCase):
    """The kept file must be the best attempt, the one the log names."""

    TEXT = "Questa frase ha bisogno di circa tre secondi, forse quattro"   # about 3.7 s

    def _run(self, *lengths, text=TEXT):
        logs = []
        with tempfile.TemporaryDirectory() as tmp_str:
            ref = Path(tmp_str) / "ref.wav"
            ref.write_bytes(b"ref")
            with mock.patch("videotranslator.xtts_engine.build_vad_reference_tiered",
                            return_value=str(ref)):
                files = generate_tts_xtts(
                    [{"start": 0.0, "end": 4.0, "text_tgt": text}], str(ref), "it", tmp_str,
                    tts_factory=lambda _name: ScriptedTTSModel(lengths),
                    torch_module=FakeTorch(),
                    log=lambda *args, **_kwargs: logs.append(" ".join(map(str, args))),
                )
            kept = measure_wav_duration_s(files[0])
            left = sorted(p.name for p in Path(tmp_str).iterdir() if p != ref)
        self.assertEqual(left, ["seg_0000.wav"])
        return kept, "\n".join(logs)

    def test_longer_split_does_not_replace_the_best_attempt(self):
        # Seen for real: "Mantengo miglior tentativo: 8.4s" over a 22.5 s file.
        kept, log = self._run(13.5, 12.0, 8.4, 11.0, 11.5)
        self.assertAlmostEqual(kept, 8.4, places=2)
        self.assertIn("Split no improvement (22.4s)", log)
        self.assertIn("Mantengo miglior tentativo: 8.4s", log)

    def test_longer_split_does_not_replace_the_first_attempt(self):
        kept, log = self._run(13.5, 14.0, 15.0, 11.0, 11.5)
        self.assertAlmostEqual(kept, 13.5, places=2)
        self.assertIn("Mantengo miglior tentativo: 13.5s", log)

    def test_shorter_split_replaces_the_best_attempt(self):
        kept, log = self._run(13.5, 14.0, 12.0, 2.0, 2.05)
        self.assertAlmostEqual(kept, 4.0, places=2)
        self.assertIn("Split OK: 4.0s", log)

    def test_failure_halfway_through_the_split_keeps_the_best_attempt(self):
        kept, log = self._run(13.5, 14.0, 12.0, 2.0, RuntimeError("out of memory"))
        self.assertAlmostEqual(kept, 12.0, places=2)
        self.assertIn("Split failed for seg 0: out of memory", log)

    def test_failure_while_joining_the_split_keeps_the_best_attempt(self):
        def half_written(_paths, output):
            Path(output).write_bytes(b"RIFF half written")
            raise OSError("No space left on device")

        with mock.patch("videotranslator.xtts_engine.concat_wavs", half_written):
            kept, log = self._run(13.5, 14.0, 12.0, 2.0, 2.0)
        self.assertAlmostEqual(kept, 12.0, places=2)
        self.assertIn("Mantengo miglior tentativo: 12.0s", log)

    def test_failed_seeds_keep_the_first_attempt(self):
        kept, _log = self._run(6.0, RuntimeError("boom"), RuntimeError("boom"), text="Ciao a tutti")
        self.assertAlmostEqual(kept, 6.0, places=2)

    def test_good_seed_ends_the_retries(self):
        kept, log = self._run(13.5, 4.0)
        self.assertAlmostEqual(kept, 4.0, places=2)
        self.assertIn("Retry seed=7 OK: 4.0s", log)

    def test_segment_still_far_too_long_is_reported(self):
        _kept, log = self._run(33.5, 34.0, 32.0, 13.0, 12.0)
        self.assertIn("Split OK: 24.9s", log)
        self.assertIn("segment 0 is still", log)
        _kept, log = self._run(13.5, 14.0, 12.0, 2.0, 2.0)
        self.assertNotIn("is still", log)


if __name__ == "__main__":
    unittest.main()
