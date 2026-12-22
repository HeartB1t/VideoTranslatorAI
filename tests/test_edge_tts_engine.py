import asyncio
import functools
import os
import tempfile
import unittest
from pathlib import Path

from videotranslator.edge_tts_engine import generate_tts, tts_all, tts_segment


class FakeCommunicate:
    attempts = 0
    fail_until = 0
    calls = []

    def __init__(self, text, voice, rate="+0%"):
        self.text = text
        self.voice = voice
        self.rate = rate
        self.__class__.calls.append((text, voice, rate))

    async def save(self, out_path):
        self.__class__.attempts += 1
        if self.__class__.attempts <= self.__class__.fail_until:
            raise RuntimeError("temporary")
        Path(out_path).write_text(self.text, encoding="utf-8")


class OfflineCommunicate:
    """Like edge_tts.Communicate.save: the output is opened before connecting."""

    def __init__(self, text, voice, rate="+0%"):
        self.text = text

    async def save(self, out_path):
        with open(out_path, "wb") as audio:
            if self.text != "ok":
                raise ConnectionError("cannot connect")
            audio.write(b"mp3")


class EdgeTtsSegmentTests(unittest.TestCase):
    def setUp(self):
        FakeCommunicate.attempts = 0
        FakeCommunicate.fail_until = 0
        FakeCommunicate.calls = []

    def test_tts_segment_saves_file(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            out = os.path.join(tmp_str, "seg.mp3")

            asyncio.run(
                tts_segment(
                    "ciao",
                    "it-IT-Test",
                    out,
                    rate="+5%",
                    communicate_factory=FakeCommunicate,
                )
            )

            self.assertTrue(os.path.exists(out))
            self.assertEqual(FakeCommunicate.calls, [("ciao", "it-IT-Test", "+5%")])

    def test_tts_segment_retries_before_success(self):
        FakeCommunicate.fail_until = 2
        sleeps = []

        async def fake_sleep(seconds):
            sleeps.append(seconds)

        with tempfile.TemporaryDirectory() as tmp_str:
            out = os.path.join(tmp_str, "seg.mp3")

            asyncio.run(
                tts_segment(
                    "ciao",
                    "it-IT-Test",
                    out,
                    retries=3,
                    communicate_factory=FakeCommunicate,
                    sleep=fake_sleep,
                    log=lambda *args, **kwargs: None,
                )
            )

            self.assertTrue(os.path.exists(out))
            self.assertEqual(sleeps, [1, 2])


class EdgeTtsAllTests(unittest.TestCase):
    def test_tts_all_skips_empty_segments_and_returns_expected_paths(self):
        seen = []

        async def fake_runner(text, voice, out_path, rate="+0%"):
            seen.append((text, voice, Path(out_path).name, rate))
            Path(out_path).write_text(text, encoding="utf-8")

        with tempfile.TemporaryDirectory() as tmp_str:
            files = asyncio.run(
                tts_all(
                    [{"text_tgt": "uno"}, {"text_tgt": "  "}, {"text_tgt": "due"}],
                    "voice",
                    tmp_str,
                    "+0%",
                    segment_runner=fake_runner,
                    log=lambda *args, **kwargs: None,
                )
            )

            self.assertEqual([Path(p).name for p in files], ["seg_0000.mp3", "seg_0001.mp3", "seg_0002.mp3"])
            self.assertEqual(seen, [("uno", "voice", "seg_0000.mp3", "+0%"), ("due", "voice", "seg_0002.mp3", "+0%")])

    def test_tts_all_sanitizes_text_before_edge(self):
        seen = []

        async def fake_runner(text, voice, out_path, rate="+0%"):
            seen.append(text)
            Path(out_path).write_text(text, encoding="utf-8")

        with tempfile.TemporaryDirectory() as tmp_str:
            asyncio.run(
                tts_all(
                    [{"text_tgt": "americano: l'ho scritto \u2014 davvero..."}],
                    "voice",
                    tmp_str,
                    "+0%",
                    segment_runner=fake_runner,
                    log=lambda *args, **kwargs: None,
                )
            )

        self.assertEqual(seen, ["americano, l'ho scritto, davvero."])

    def test_failed_segments_are_counted_and_leave_no_empty_file(self):
        logs = []
        runner = functools.partial(
            tts_segment, retries=1, communicate_factory=OfflineCommunicate,
            log=lambda *args, **kwargs: None,
        )
        with tempfile.TemporaryDirectory() as tmp_str:
            files = asyncio.run(
                tts_all(
                    [{"text_tgt": t} for t in ("uno", "ok", "", "due")],
                    "voice",
                    tmp_str,
                    "+0%",
                    segment_runner=runner,
                    log=lambda *args, **kwargs: logs.append(str(args[0])),
                )
            )
            self.assertEqual(len(files), 4)
            self.assertEqual(os.listdir(tmp_str), ["seg_0001.mp3"])
        self.assertEqual(len([line for line in logs if "2/4 TTS segments failed" in line]), 1)

    def _attempts(self, works):
        """How many of 100 segments are tried when ``works(text)`` says which succeed."""
        tried = []

        async def runner(text, voice, path, rate="+0%"):
            tried.append(text)
            await asyncio.sleep(0)
            if works(text):
                Path(path).write_bytes(b"mp3")

        with tempfile.TemporaryDirectory() as tmp_str:
            asyncio.run(tts_all([{"text_tgt": f"frase {i}"} for i in range(100)], "voice",
                                tmp_str, "+0%", segment_runner=runner, log=lambda *a, **k: None))
        return len(tried)

    def test_no_connection_gives_up_early(self):
        self.assertLess(self._attempts(lambda text: False), 20)

    def test_failures_after_a_success_never_give_up(self):
        self.assertEqual(self._attempts(lambda text: text == "frase 0"), 100)

    def test_total_failure_does_not_announce_silent_segments(self):
        # Field report: "N/N TTS segments failed and will be silent" and
        # "TTS done" came right before the job stopped with no video at all.
        logs = []
        runner = functools.partial(
            tts_segment, retries=1, communicate_factory=OfflineCommunicate,
            log=lambda *args, **kwargs: None,
        )

        async def all_runner(segments, voice, tmp_dir, rate):
            return await tts_all(segments, voice, tmp_dir, rate, segment_runner=runner,
                                 log=lambda *a, **k: logs.append(str(a[0])))

        with tempfile.TemporaryDirectory() as tmp_str:
            generate_tts([{"text_tgt": t} for t in ("uno", "due")], "voice", tmp_str,
                         all_runner=all_runner,
                         log=lambda *a, **k: logs.append(str(a[0])))
        text = "\n".join(logs)
        self.assertNotIn("will be silent", text)
        self.assertNotIn("TTS done", text)
        self.assertIn("no voice was generated for any of the 2 sentences", text)

    def test_partial_failure_still_warns_and_completes(self):
        logs = []
        runner = functools.partial(
            tts_segment, retries=1, communicate_factory=OfflineCommunicate,
            log=lambda *args, **kwargs: None,
        )

        async def all_runner(segments, voice, tmp_dir, rate):
            return await tts_all(segments, voice, tmp_dir, rate, segment_runner=runner,
                                 log=lambda *a, **k: logs.append(str(a[0])))

        with tempfile.TemporaryDirectory() as tmp_str:
            generate_tts([{"text_tgt": t} for t in ("uno", "ok")], "voice", tmp_str,
                         all_runner=all_runner,
                         log=lambda *a, **k: logs.append(str(a[0])))
        text = "\n".join(logs)
        self.assertIn("1/2 TTS segments failed and will be silent", text)
        self.assertIn("TTS done", text)

    def test_a_stop_skips_the_remaining_sentences(self):
        from videotranslator import job_cancel
        job_cancel.reset()
        self.addCleanup(job_cancel.reset)
        tried = []

        async def runner(text, voice, path, rate="+0%"):
            tried.append(text)
            job_cancel.request_cancel()
            Path(path).write_bytes(b"mp3")

        async def all_runner(segments, voice, tmp_dir, rate):
            return await tts_all(segments, voice, tmp_dir, rate, max_concurrent=1,
                                 segment_runner=runner, log=lambda *a, **k: None)

        with tempfile.TemporaryDirectory() as tmp_str, \
                self.assertRaises(job_cancel.JobCancelled):
            generate_tts([{"text_tgt": f"frase {i}"} for i in range(10)], "voice", tmp_str,
                         all_runner=all_runner, log=lambda *a, **k: None)
        self.assertEqual(tried, ["frase 0"])

    def test_a_stop_skips_sentences_already_waiting_for_a_connection(self):
        # Field report: a Stop during the voice took 8 s on 36 sentences,
        # because every sentence passed the stop check before queueing on the
        # semaphore. A real Edge-TTS request yields to the event loop.
        from videotranslator import job_cancel
        job_cancel.reset()
        self.addCleanup(job_cancel.reset)
        tried = []

        async def runner(text, voice, path, rate="+0%"):
            tried.append(text)
            await asyncio.sleep(0.01)
            job_cancel.request_cancel()
            Path(path).write_bytes(b"mp3")

        async def all_runner(segments, voice, tmp_dir, rate):
            return await tts_all(segments, voice, tmp_dir, rate, max_concurrent=1,
                                 segment_runner=runner, log=lambda *a, **k: None)

        with tempfile.TemporaryDirectory() as tmp_str, \
                self.assertRaises(job_cancel.JobCancelled):
            generate_tts([{"text_tgt": f"frase {i}"} for i in range(10)], "voice", tmp_str,
                         all_runner=all_runner, log=lambda *a, **k: None)
        self.assertEqual(tried, ["frase 0"])

    def test_a_stop_interrupts_requests_in_flight(self):
        # A slow or retrying request must not hold the job after a Stop.
        import threading
        import time
        from videotranslator import job_cancel
        job_cancel.reset()
        self.addCleanup(job_cancel.reset)

        async def runner(text, voice, path, rate="+0%"):
            await asyncio.sleep(30)

        async def all_runner(segments, voice, tmp_dir, rate):
            return await tts_all(segments, voice, tmp_dir, rate,
                                 segment_runner=runner, log=lambda *a, **k: None)

        timer = threading.Timer(0.2, job_cancel.request_cancel)
        timer.start()
        self.addCleanup(timer.cancel)
        started = time.monotonic()
        with tempfile.TemporaryDirectory() as tmp_str, \
                self.assertRaises(job_cancel.JobCancelled):
            generate_tts([{"text_tgt": f"frase {i}"} for i in range(8)], "voice", tmp_str,
                         all_runner=all_runner, log=lambda *a, **k: None)
        self.assertLess(time.monotonic() - started, 2.0)

    def test_generate_tts_uses_runner_and_logs(self):
        logs = []

        async def fake_all_runner(segments, voice, tmp_dir, rate):
            return [os.path.join(tmp_dir, "seg_0000.mp3")]

        files = generate_tts(
            [{"text_tgt": "uno"}],
            "voice",
            "/tmp/work",
            rate="-10%",
            all_runner=fake_all_runner,
            log=lambda *args, **kwargs: logs.append(" ".join(str(arg) for arg in args)),
        )

        self.assertEqual(files, [os.path.join("/tmp/work", "seg_0000.mp3")])
        self.assertTrue(any("Generating TTS" in item for item in logs))


if __name__ == "__main__":
    unittest.main()
