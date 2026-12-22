"""Stop button for file jobs: the process-wide cancel request.

No network, no GPU: the subprocess tests run the current Python interpreter.
"""

import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from videotranslator import job_cancel
from videotranslator.input_source import download_url


class _CancelTestCase(unittest.TestCase):
    def setUp(self):
        job_cancel.reset()
        self.addCleanup(job_cancel.reset)


class CancelRequestTests(_CancelTestCase):
    def test_nothing_happens_without_a_request(self):
        self.assertFalse(job_cancel.is_cancel_requested())
        job_cancel.raise_if_cancelled()

    def test_a_request_raises_at_the_next_check(self):
        job_cancel.request_cancel()
        self.assertTrue(job_cancel.is_cancel_requested())
        with self.assertRaises(job_cancel.JobCancelled):
            job_cancel.raise_if_cancelled()

    def test_reset_clears_the_request(self):
        job_cancel.request_cancel()
        job_cancel.reset()
        job_cancel.raise_if_cancelled()

    def test_fallback_handlers_do_not_swallow_the_stop(self):
        # The pipeline degrades on "except Exception" (Demucs, XTTS, lip sync):
        # a stop must go through them, not turn into a fallback.
        job_cancel.request_cancel()
        with self.assertRaises(job_cancel.JobCancelled):
            try:
                job_cancel.raise_if_cancelled()
            except Exception:  # noqa: BLE001
                self.fail("JobCancelled was caught as an ordinary error")

    def test_a_request_terminates_the_tracked_processes(self):
        proc = mock.Mock()
        job_cancel.track(proc)
        try:
            job_cancel.request_cancel()
        finally:
            job_cancel.untrack(proc)
        proc.terminate.assert_called_once()

    def test_untracked_processes_are_left_alone(self):
        proc = mock.Mock()
        job_cancel.track(proc)
        job_cancel.untrack(proc)
        job_cancel.request_cancel()
        proc.terminate.assert_not_called()


class RunTrackedTests(_CancelTestCase):
    def test_behaves_like_subprocess_run(self):
        result = job_cancel.run_tracked(
            [sys.executable, "-c", "import sys; print('out'); print('err', file=sys.stderr); sys.exit(3)"],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 3)
        self.assertEqual(result.stdout.strip(), "out")
        self.assertEqual(result.stderr.strip(), "err")

    def test_no_process_starts_after_a_stop(self):
        job_cancel.request_cancel()
        with mock.patch.object(job_cancel.subprocess, "Popen") as popen, \
                self.assertRaises(job_cancel.JobCancelled):
            job_cancel.run_tracked(["ffmpeg", "-version"])
        popen.assert_not_called()

    def test_a_stop_kills_the_running_process(self):
        outcome = {}

        def work():
            started = time.monotonic()
            try:
                job_cancel.run_tracked(
                    [sys.executable, "-c", "import time; time.sleep(60)"],
                    capture_output=True, text=True)
                outcome["result"] = "finished"
            except job_cancel.JobCancelled:
                outcome["result"] = "cancelled"
            outcome["seconds"] = time.monotonic() - started

        worker = threading.Thread(target=work)
        worker.start()
        deadline = time.monotonic() + 10
        while not list(job_cancel._tracked) and time.monotonic() < deadline:
            time.sleep(0.02)
        job_cancel.request_cancel()
        worker.join(15)
        self.assertFalse(worker.is_alive())
        self.assertEqual(outcome["result"], "cancelled")
        self.assertLess(outcome["seconds"], 15)
        self.assertEqual(list(job_cancel._tracked), [])

    @unittest.skipUnless(os.name == "posix", "process groups")
    def test_a_stop_ends_the_children_of_a_tool_too(self):
        # Wav2Lip runs ffmpeg: left alive, it would keep the shared pipe open.
        parent = ("import subprocess, sys; print('up', flush=True); "
                  "subprocess.call([sys.executable, '-c', 'import time; time.sleep(30)'])")
        times = {}

        def work():
            proc = job_cancel.popen_tree([sys.executable, "-c", parent],
                                         stdout=job_cancel.subprocess.PIPE, text=True)
            job_cancel.track(proc, tree=True)
            for _line in proc.stdout:            # ends when every writer is gone
                time.sleep(0.5)                  # let the child start
                times["stop"] = time.monotonic()
                job_cancel.request_cancel()
            times["end"] = time.monotonic()
            proc.wait()
            proc.stdout.close()
            job_cancel.untrack(proc)

        worker = threading.Thread(target=work)
        worker.start()
        worker.join(40)
        self.assertLess(times["end"] - times["stop"], 10)

    def test_from_the_main_thread_ctrl_c_still_reaches_the_tool(self):
        with mock.patch.object(job_cancel.subprocess, "Popen") as popen:
            job_cancel.popen_tree(["tool"])
        self.assertNotIn("start_new_session", popen.call_args.kwargs)

    def test_windows_ends_the_whole_tree(self):
        proc = mock.Mock(pid=4242)
        proc.poll.return_value = None
        with mock.patch.object(job_cancel.os, "name", "nt"), \
                mock.patch.object(job_cancel.subprocess, "run") as run:
            job_cancel._terminate(proc, True)
        self.assertEqual(run.call_args.args[0], ["taskkill", "/T", "/F", "/PID", "4242"])
        proc.terminate.assert_called_once()

    def test_ffmpeg_runner_uses_the_tracked_runner_by_default(self):
        from videotranslator import media
        job_cancel.request_cancel()
        with self.assertRaises(job_cancel.JobCancelled):
            media.run_ffmpeg(["ffmpeg", "-version"], step="probe")


class DiscardOnCancelTests(_CancelTestCase):
    """Each job writes over the files of an earlier run ("old")."""

    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.old = self.dir / "out.srt"
        self.old.write_text("old")
        self.new = self.dir / "out.mp4"

    def _content(self):
        return {p.name: p.read_text() for p in self.dir.iterdir()}

    def _job(self, end):
        with job_cancel.discard_on_cancel() as outputs:
            for path in (self.old, self.new):
                outputs.add(str(path))
                path.write_text("new")
            outputs.add(str(self.new))         # written twice, as with Lip Sync
            end()

    def _stop(self):
        job_cancel.request_cancel()
        job_cancel.raise_if_cancelled()

    def test_a_stop_removes_new_files_and_restores_the_earlier_ones(self):
        with self.assertRaises(job_cancel.JobCancelled):
            self._job(self._stop)
        self.assertEqual(self._content(), {"out.srt": "old"})

    def test_a_stop_before_writing_keeps_the_earlier_file(self):
        with self.assertRaises(job_cancel.JobCancelled):
            with job_cancel.discard_on_cancel() as outputs:
                outputs.add(str(self.old))
                self._stop()
        self.assertEqual(self._content(), {"out.srt": "old"})

    def test_an_error_caused_by_a_killed_process_becomes_a_stop(self):
        def killed():
            job_cancel.request_cancel()
            raise RuntimeError("Wav2Lip failed (exit -15)")
        with self.assertRaises(job_cancel.JobCancelled):
            self._job(killed)
        self.assertEqual(self._content(), {"out.srt": "old"})

    def test_an_ordinary_error_keeps_files_and_type(self):
        with self.assertRaises(RuntimeError):
            self._job(mock.Mock(side_effect=RuntimeError("disk full")))
        self.assertEqual(self._content(), {"out.srt": "new", "out.mp4": "new"})

    def test_an_error_before_writing_restores_the_earlier_file(self):
        with self.assertRaises(RuntimeError):
            with job_cancel.discard_on_cancel() as outputs:
                outputs.add(str(self.old))
                raise RuntimeError("ffmpeg failed")
        self.assertEqual(self._content(), {"out.srt": "old"})

    def test_success_replaces_the_earlier_files(self):
        self._job(lambda: None)
        self.assertEqual(self._content(), {"out.srt": "new", "out.mp4": "new"})

    def test_a_file_that_cannot_be_set_aside_is_never_deleted(self):
        with mock.patch.object(job_cancel.os, "replace", side_effect=PermissionError):
            with self.assertRaises(job_cancel.JobCancelled):
                with job_cancel.discard_on_cancel() as outputs:
                    outputs.add(str(self.old))
                    self._stop()
        self.assertEqual(self._content(), {"out.srt": "old"})


class TranslationStopTests(_CancelTestCase):
    def test_a_stop_ends_the_ollama_translation_between_sentences(self):
        from videotranslator import ollama_translate
        asked = []

        def answer(*_args, **_kwargs):
            asked.append(1)
            job_cancel.request_cancel()
            raise RuntimeError("stop here")
        segments = [{"start": i, "end": i + 1, "text": f"Sentence number {i}."}
                    for i in range(8)]
        with mock.patch("requests.post", side_effect=answer), \
                mock.patch.object(ollama_translate, "_ollama_health_check",
                                  return_value=(True, "", "m")), \
                self.assertRaises(job_cancel.JobCancelled):
            ollama_translate.translate_with_ollama(
                segments, "en", "it", api_url="http://127.0.0.1:1",
                use_document_context=False)
        self.assertLessEqual(len(asked), 2)


class DownloadCancelTests(_CancelTestCase):
    def test_a_stop_interrupts_the_download_without_retrying(self):
        attempts = []

        class FakeYoutubeDL:
            def __init__(self, opts):
                self.hooks = opts.get("progress_hooks", [])
                attempts.append(opts)

            def __enter__(self):
                return self

            def __exit__(self, *_exc):
                return None

            def extract_info(self, url, download):
                for hook in self.hooks:
                    hook({"status": "downloading"})
                job_cancel.request_cancel()          # the user presses Stop
                for hook in self.hooks:
                    hook({"status": "downloading"})
                raise AssertionError("the download went on after the stop")

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("videotranslator.js_runtime.ensure_js_runtime", return_value=None), \
                mock.patch("videotranslator.js_runtime.resolve_js_runtimes", return_value=None), \
                self.assertRaises(job_cancel.JobCancelled):
            download_url("https://youtu.be/example", tmp, ytdlp_cls=FakeYoutubeDL,
                         cancel_check=job_cancel.raise_if_cancelled)
        self.assertEqual(len(attempts), 1)

    def test_no_hook_without_a_cancel_check(self):
        seen = {}

        class FakeYoutubeDL:
            def __init__(self, opts):
                seen.update(opts)

            def __enter__(self):
                return self

            def __exit__(self, *_exc):
                return None

            def extract_info(self, url, download):
                Path(tmp, "clip.mp4").write_bytes(b"x")
                return {}

            def prepare_filename(self, info):
                return str(Path(tmp, "clip.mp4"))

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("videotranslator.js_runtime.ensure_js_runtime", return_value=None), \
                mock.patch("videotranslator.js_runtime.resolve_js_runtimes", return_value=None):
            download_url("https://youtu.be/example", tmp, ytdlp_cls=FakeYoutubeDL)
        self.assertNotIn("progress_hooks", seen)


if __name__ == "__main__":
    unittest.main()
