import contextlib
import io
import subprocess
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


class CliSmokeTests(unittest.TestCase):
    def test_help_does_not_require_runtime_dependencies(self):
        root = Path(__file__).resolve().parents[1]
        proc = subprocess.run(
            [sys.executable, str(root / "video_translator_gui.py"), "--help"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )

        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("--translation-engine", proc.stdout)
        self.assertIn("--no-cove", proc.stdout)
        self.assertIn("--hotwords", proc.stdout)
        self.assertIn("--preflight", proc.stdout)
        self.assertIn("--preflight-player", proc.stdout)
        self.assertIn("--no-original-audio", proc.stdout)
        self.assertIn("--output-dir", proc.stdout)
        self.assertIn("--extract-audio", proc.stdout)
        self.assertIn("--audio-format", proc.stdout)
        self.assertIn("--audio-bitrate", proc.stdout)
        self.assertIn("--instrumental", proc.stdout)
        self.assertIn("--cookies-file", proc.stdout)

    def test_cookies_file_flag_sets_the_env_override(self):
        from videotranslator.input_source import COOKIES_FILE_ENV

        with mock.patch.dict("os.environ", {}, clear=False):
            import os as _os
            _os.environ.pop(COOKIES_FILE_ENV, None)
            self._translate_kwargs_for({}, ["--cookies-file", "/my/cookies.txt"])
            self.assertEqual(_os.environ.get(COOKIES_FILE_ENV), "/my/cookies.txt")

    def test_no_cookies_file_flag_leaves_the_env_unset(self):
        from videotranslator.input_source import COOKIES_FILE_ENV

        with mock.patch.dict("os.environ", {}, clear=False):
            import os as _os
            _os.environ.pop(COOKIES_FILE_ENV, None)
            self._translate_kwargs_for({}, [])
            self.assertNotIn(COOKIES_FILE_ENV, _os.environ)

    def _translate_kwargs_for(self, config, extra_args):
        """Run the CLI with an isolated config and capture the kwargs that
        reach ``translate_video``."""
        import video_translator_gui as legacy
        from videotranslator.cli import _cli

        captured = {}

        def fake_translate(**kwargs):
            captured.update(kwargs)
            return {"video": "/tmp/out.mp4", "segments": []}

        with tempfile.NamedTemporaryFile(suffix=".mp4") as video, \
                mock.patch.object(legacy, "check_dependencies", return_value=([], [])), \
                mock.patch.object(legacy, "load_config", return_value=config), \
                mock.patch.object(legacy, "load_hf_token", return_value=""), \
                mock.patch.object(legacy, "translate_video", side_effect=fake_translate), \
                contextlib.redirect_stdout(io.StringIO()):
            _cli([video.name, "--lang-target", "it"] + extra_args)
        return captured

    def _keep_original_audio_for(self, config, extra_args):
        return self._translate_kwargs_for(config, extra_args)["keep_original_audio"]

    def test_output_dir_flag_flows_to_translate_video(self):
        self.assertEqual(
            self._translate_kwargs_for({}, ["--output-dir", "/data/out"])["output_dir"],
            "/data/out",
        )

    def test_output_dir_from_config_when_flag_absent(self):
        self.assertEqual(
            self._translate_kwargs_for({"output_dir": "/cfg/out"}, [])["output_dir"],
            "/cfg/out",
        )

    def test_output_dir_flag_overrides_config(self):
        self.assertEqual(
            self._translate_kwargs_for(
                {"output_dir": "/cfg/out"}, ["--output-dir", "/flag/out"])["output_dir"],
            "/flag/out",
        )

    def test_output_dir_is_none_by_default(self):
        self.assertIsNone(self._translate_kwargs_for({}, [])["output_dir"])

    def test_original_audio_kept_by_default(self):
        self.assertTrue(self._keep_original_audio_for({}, []))

    def test_no_original_audio_flag_disables_it(self):
        self.assertFalse(self._keep_original_audio_for({}, ["--no-original-audio"]))

    def test_config_can_disable_original_audio(self):
        self.assertFalse(
            self._keep_original_audio_for({"keep_original_audio": False}, []))

    def test_flag_overrides_config_enabling_it(self):
        self.assertFalse(
            self._keep_original_audio_for(
                {"keep_original_audio": True}, ["--no-original-audio"]))

    def _run_extract(self, config, argv, fail_for=None):
        """Run the CLI extract branch with extract_music mocked and return
        (calls, exit code, stdout). ``fail_for`` maps a source to the exception
        its extraction raises."""
        import video_translator_gui as legacy
        from videotranslator import audio_extract
        from videotranslator.cli import _cli

        calls = []

        def fake_extract(source, out_dir, **kwargs):
            calls.append((source, out_dir, kwargs))
            if fail_for and source in fail_for:
                raise fail_for[source]
            return f"{out_dir}/out{kwargs.get('fmt', 'mp3')}"

        out = io.StringIO()
        with mock.patch.object(legacy, "load_config", return_value=config), \
                mock.patch.object(audio_extract, "extract_music",
                                  side_effect=fake_extract), \
                contextlib.redirect_stdout(out):
            try:
                _cli(argv)
            except SystemExit as exc:
                code = exc.code
            except Exception as exc:  # noqa: BLE001
                self.fail(f"{type(exc).__name__} escaped the CLI: {exc}")
            else:
                self.fail("the CLI must end with an explicit exit status")
        return calls, code, out.getvalue()

    def _extract_calls_for(self, config, argv):
        """Run the CLI extract branch with extract_music mocked, check it exits
        0 and return the list of (args, kwargs) it was called with."""
        calls, code, _out = self._run_extract(config, argv)
        self.assertEqual(code, 0)
        return calls

    def test_extract_audio_local_file_calls_extract_music(self):
        with tempfile.NamedTemporaryFile(suffix=".mp4") as video:
            calls = self._extract_calls_for(
                {}, [video.name, "--extract-audio", "--audio-format", "flac"])
        self.assertEqual(len(calls), 1)
        source, _out_dir, kwargs = calls[0]
        self.assertEqual(source, video.name)
        self.assertEqual(kwargs["fmt"], "flac")
        self.assertFalse(kwargs["instrumental"])

    def test_extract_audio_passes_bitrate_and_instrumental(self):
        with tempfile.NamedTemporaryFile(suffix=".mp4") as video:
            calls = self._extract_calls_for(
                {}, [video.name, "--extract-audio", "--audio-format", "mp3",
                     "--audio-bitrate", "320", "--instrumental"])
        _source, _out_dir, kwargs = calls[0]
        self.assertEqual(kwargs["fmt"], "mp3")
        self.assertEqual(kwargs["bitrate"], 320)
        self.assertTrue(kwargs["instrumental"])

    def test_extract_audio_respects_output_dir(self):
        with tempfile.NamedTemporaryFile(suffix=".mp4") as video:
            calls = self._extract_calls_for(
                {}, [video.name, "--extract-audio", "--output-dir", "/data/music"])
        _source, out_dir, _kwargs = calls[0]
        self.assertEqual(out_dir, "/data/music")

    def test_extract_audio_accepts_a_url_without_existence_check(self):
        calls = self._extract_calls_for(
            {}, ["https://youtu.be/abc", "--extract-audio"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "https://youtu.be/abc")

    def test_extract_audio_honours_output_file_for_single_input(self):
        # Field bug (collaudo 2026-10-22): -o/--output was silently ignored in
        # --extract-audio, so a single input went next to the source instead of
        # the requested file. It must now reach extract_music as out_file.
        with tempfile.NamedTemporaryFile(suffix=".mp4") as video:
            calls = self._extract_calls_for(
                {}, [video.name, "--extract-audio", "-o", "/data/song.mp3"])
        _source, _out_dir, kwargs = calls[0]
        self.assertEqual(kwargs["out_file"], "/data/song.mp3")

    def test_extract_audio_ignores_output_file_for_a_batch(self):
        # One -o cannot name the output of many inputs: it is dropped (with a
        # notice) and out_file stays None so each input keeps its derived name.
        with tempfile.NamedTemporaryFile(suffix=".mp4") as a, \
                tempfile.NamedTemporaryFile(suffix=".mp4") as b:
            calls, code, out = self._run_extract(
                {}, ["--batch", a.name, b.name, "--extract-audio",
                     "-o", "/data/song.mp3"])
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 2)
        self.assertIsNone(calls[0][2]["out_file"])
        self.assertIsNone(calls[1][2]["out_file"])
        self.assertIn("-o/--output ignored for multiple inputs", out)

    def _run_translate(self, argv, config=None, download_errors=None,
                       translate_error=None):
        """Run the CLI translate branch and return (translate_video kwargs of
        each call, download folders, exit code, stdout). Like the real ones,
        the fake translate_video refuses a path that does not exist and the
        fake download writes a file named after the title."""
        import video_translator_gui as legacy
        from videotranslator.cli import _cli

        calls, folders = [], []

        def fake_download(url, out_dir):
            folders.append(out_dir)
            if url in (download_errors or {}):
                raise download_errors[url]
            path = Path(out_dir) / "Some_title.webm"
            path.write_bytes(url.encode())
            return str(path)

        def fake_translate(**kwargs):
            if not Path(kwargs["video_in"]).exists():
                raise FileNotFoundError(f"Video not found: {kwargs['video_in']}")
            calls.append({**kwargs, "content": Path(kwargs["video_in"]).read_bytes()})
            if translate_error is not None:
                raise translate_error
            return {"video": "/tmp/out.mp4", "segments": []}

        out = io.StringIO()
        with mock.patch.object(legacy, "check_dependencies", return_value=([], [])), \
                mock.patch.object(legacy, "load_config", return_value=config or {}), \
                mock.patch.object(legacy, "load_hf_token", return_value=""), \
                mock.patch.object(legacy, "download_youtube", side_effect=fake_download), \
                mock.patch.object(legacy, "translate_video", side_effect=fake_translate), \
                contextlib.redirect_stdout(out):
            try:
                _cli([*argv, "--lang-target", "it"])
                code = 0
            except SystemExit as exc:
                code = exc.code
        return calls, folders, code, out.getvalue()

    def test_translate_downloads_a_url_before_the_pipeline(self):
        # Field bug (2026-12-21): the URL itself reached translate_video, which
        # only reads local files ("Video not found: https://..."). The old test
        # replaced translate_video with a fake that accepted anything.
        url = "https://youtu.be/abc"
        calls, folders, code, out = self._run_translate([url], {"output_dir": "/cfg/out"})
        self.assertEqual(code, 0)
        self.assertNotIn("not found", out)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["content"], url.encode())
        # The output goes where a local file's would, never in the temp folder.
        self.assertIsNone(calls[0]["output"])
        self.assertEqual(calls[0]["output_dir"], "/cfg/out")
        # Output names come from this one: yt_<random>, as in the GUI.
        self.assertRegex(Path(calls[0]["video_in"]).name, r"^yt_.+\.mp4$")
        self.assertFalse(Path(folders[0]).exists())

    def test_translate_url_honours_the_output_file(self):
        calls, _folders, code, _out = self._run_translate(
            ["https://youtu.be/abc", "-o", "/data/dub.mp4"])
        self.assertEqual(code, 0)
        self.assertEqual(calls[0]["output"], "/data/dub.mp4")

    def test_translate_batch_goes_on_after_a_url_that_fails(self):
        gone, good = "https://youtu.be/gone", "https://youtu.be/good"
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "local.mp4"     # closed: Windows cannot read it while open
            video.write_bytes(b"")
            calls, folders, code, out = self._run_translate(
                ["--batch", gone, good, str(video)],
                download_errors={gone: Exception("ERROR: Video unavailable")})
        self.assertEqual([call["content"] for call in calls], [good.encode(), b""])
        self.assertEqual(code, 1)
        self.assertIn(f"Translation failed for {gone}: Exception: ERROR: Video unavailable", out)
        self.assertEqual([f for f in folders if Path(f).exists()], [])

    def test_translate_batch_ends_with_a_summary_of_the_failed_inputs(self):
        gone = "https://youtu.be/gone"
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "local.mp4"
            video.write_bytes(b"")
            missing = str(Path(tmp) / "missing clip.mp4")
            _calls, _folders, code, out = self._run_translate(
                ["--batch", gone, missing, str(video)],
                download_errors={gone: Exception("ERROR: Video unavailable")})
        self.assertEqual(code, 1)
        self.assertEqual(out.strip().splitlines()[-1],
                         f"[!] 2 of 3 inputs failed: {gone}, missing clip.mp4")

    def test_a_corrupt_local_file_does_not_stop_the_batch(self):
        # ffmpeg failures are plain RuntimeErrors: they ended the whole batch.
        with tempfile.TemporaryDirectory() as tmp:
            videos = [str(Path(tmp) / name) for name in ("bad.mp4", "worse.mp4")]
            for video in videos:
                Path(video).write_bytes(b"")
            for error in (RuntimeError("Invalid data found"), OSError("disk full")):
                with self.subTest(error=error):
                    calls, _folders, code, out = self._run_translate(
                        ["--batch", *videos], translate_error=error)
                    self.assertEqual(len(calls), 2)
                    self.assertEqual(code, 1)
                    self.assertIn(f"Translation failed for {videos[0]}: "
                                  f"{type(error).__name__}: {error}", out)
                    self.assertEqual(out.strip().splitlines()[-1],
                                     "[!] 2 of 2 inputs failed: bad.mp4, worse.mp4")
            # A single input still raises, with its traceback.
            with self.assertRaisesRegex(RuntimeError, "Invalid data"):
                self._run_translate([videos[0]], translate_error=RuntimeError("Invalid data"))

    def test_a_batch_without_failures_prints_no_summary(self):
        _calls, _folders, code, out = self._run_translate(
            ["--batch", "https://youtu.be/a", "https://youtu.be/b"])
        self.assertEqual(code, 0)
        self.assertNotIn("inputs failed", out)

    def test_a_single_failed_input_needs_no_summary(self):
        _calls, _folders, code, out = self._run_translate(
            ["https://youtu.be/abc"], translate_error=RuntimeError("no speech"))
        self.assertEqual(code, 1)
        self.assertNotIn("inputs failed", out)

    def test_a_download_that_cannot_be_deleted_is_not_a_failed_translation(self):
        # On Windows an antivirus can still hold the file.
        tempfile.gettempdir()       # its first call deletes a probe file
        with mock.patch("os.unlink", side_effect=PermissionError("in use")):
            calls, folders, code, out = self._run_translate(["https://youtu.be/abc"])
        self.addCleanup(shutil.rmtree, folders[0], ignore_errors=True)
        self.assertEqual((len(calls), code), (1, 0))
        self.assertNotIn("Translation failed", out)

    def test_translate_url_removes_the_download_when_the_pipeline_fails(self):
        calls, folders, code, out = self._run_translate(
            ["https://youtu.be/abc"], translate_error=RuntimeError("no speech"))
        self.assertEqual(len(calls), 1)
        self.assertEqual(code, 1)
        self.assertIn("RuntimeError: no speech", out)
        self.assertFalse(Path(folders[0]).exists())

    def test_extract_audio_skips_a_missing_local_file_and_exits_non_zero(self):
        # Nothing was produced: a script must not read the run as a success.
        calls, code, out = self._run_extract(
            {}, ["/no/such/file.mp4", "--extract-audio"])
        self.assertEqual(calls, [])
        self.assertEqual(code, 1)
        self.assertIn("File not found: /no/such/file.mp4", out)

    def test_extract_audio_goes_on_after_an_input_that_fails(self):
        # Field bug (ultrareview 2026-10-20): a URL yt-dlp could not download
        # raised DownloadError (an Exception, not a RuntimeError), which escaped
        # with a traceback and skipped every input after it. A missing Demucs
        # (ImportError) did the same with --instrumental.
        class DownloadError(Exception):
            """Stand-in for yt_dlp.utils.DownloadError (an Exception subclass)."""

        url = "https://youtu.be/gone"
        for error in (DownloadError("ERROR: Video unavailable"),
                      ImportError("No module named 'demucs'")):
            with self.subTest(error=type(error).__name__), \
                    tempfile.NamedTemporaryFile(suffix=".mp4") as video:
                calls, code, out = self._run_extract(
                    {}, ["--batch", url, video.name, "--extract-audio"],
                    fail_for={url: error})
                self.assertEqual([c[0] for c in calls], [url, video.name])
                self.assertEqual(code, 1)
                self.assertIn(f"Audio extraction failed for {url}", out)
                self.assertIn(str(error), out)
                self.assertIn("[+] Audio saved:", out)

    def test_translation_unavailable_exits_with_clear_message(self):
        import video_translator_gui as legacy
        from videotranslator.cli import _cli
        from videotranslator.translation import TranslationUnavailableError

        # Isolate from the machine: CI lacks the ML stack (check_dependencies
        # would exit first) and the real config/keyring must not be read.
        with tempfile.NamedTemporaryFile(suffix=".mp4") as video, \
                mock.patch.object(legacy, "check_dependencies", return_value=([], [])), \
                mock.patch.object(legacy, "load_config", return_value={}), \
                mock.patch.object(legacy, "load_hf_token", return_value=""), \
                mock.patch.object(
                    legacy, "translate_video",
                    side_effect=TranslationUnavailableError("Google blocked"),
                ), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as ctx:
                _cli([video.name, "--lang-target", "it"])
        self.assertEqual(ctx.exception.code, 1)
        self.assertIn("[!] Google blocked", out.getvalue())

    def test_voice_unavailable_exits_with_clear_message(self):
        import video_translator_gui as legacy
        from videotranslator.cli import _cli
        from videotranslator.tts_audio import TtsUnavailableError

        for batch in (False, True):
            with self.subTest(batch=batch), \
                    tempfile.NamedTemporaryFile(suffix=".mp4") as video, \
                    mock.patch.object(legacy, "check_dependencies", return_value=([], [])), \
                    mock.patch.object(legacy, "load_config", return_value={}), \
                    mock.patch.object(legacy, "load_hf_token", return_value=""), \
                    mock.patch.object(legacy, "translate_video",
                                      side_effect=TtsUnavailableError("no voice")), \
                    contextlib.redirect_stdout(io.StringIO()) as out:
                inputs = ["--batch", video.name, video.name, "missing.mp4"] if batch else [video.name]
                with self.assertRaises(SystemExit) as ctx:
                    _cli([*inputs, "--lang-target", "it"])
                self.assertEqual(ctx.exception.code, 1)
                # A failed file does not stop the others of the batch.
                self.assertEqual(out.getvalue().count("[!] no voice"), 2 if batch else 1)


if __name__ == "__main__":
    unittest.main()
