import contextlib
import http.server
import importlib.util
import io
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from videotranslator.input_source import (
    audio_address,
    build_ytdlp_audio_options,
    build_ytdlp_options,
    download_audio_url,
    download_url,
    emit_download_warnings,
    is_probable_url,
    normalize_input_path,
    resolve_downloaded_filename,
    resolve_stream_url,
)


class InputSourceTests(unittest.TestCase):
    def test_build_ytdlp_options_contains_project_policy(self):
        with mock.patch(
            "videotranslator.js_runtime.resolve_js_runtimes", return_value=None
        ):
            opts = build_ytdlp_options("/tmp/videos")

        self.assertEqual(opts["merge_output_format"], "mp4")
        self.assertTrue(opts["noplaylist"])
        self.assertIn("player_client", opts["extractor_args"]["youtube"])
        clients = opts["extractor_args"]["youtube"]["player_client"]
        self.assertEqual(clients[0], "default")
        self.assertIn("tv", clients)
        self.assertIn("android_vr", clients)
        self.assertLess(clients.index("tv"), clients.index("android_vr"))
        self.assertIn("%(title).80s.%(ext)s", opts["outtmpl"])
        self.assertNotIn("js_runtimes", opts)

    def test_build_ytdlp_options_injects_js_runtimes(self):
        opts = build_ytdlp_options(
            "/tmp/videos", js_runtimes={"node": {"path": "/usr/bin/node"}}
        )

        self.assertEqual(opts["js_runtimes"], {"node": {"path": "/usr/bin/node"}})

    def test_resolve_downloaded_filename_returns_existing_prepared_file(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            path = Path(tmp_str) / "video.webm"
            path.write_bytes(b"x")

            self.assertEqual(resolve_downloaded_filename(path), str(path))

    def test_resolve_downloaded_filename_finds_merged_mp4(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            prepared = Path(tmp_str) / "video.webm"
            merged = Path(tmp_str) / "video.mp4"
            merged.write_bytes(b"x")

            self.assertEqual(resolve_downloaded_filename(prepared), str(merged))

    def test_resolve_downloaded_filename_raises_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            with self.assertRaises(RuntimeError):
                resolve_downloaded_filename(Path(tmp_str) / "missing.webm")

    def test_url_and_path_helpers(self):
        self.assertTrue(is_probable_url("https://youtu.be/example"))
        self.assertFalse(is_probable_url("~/Videos/input.mp4"))
        self.assertTrue(normalize_input_path("~/Videos/input.mp4")
                        .endswith(os.path.join("Videos", "input.mp4")))

    def test_download_url_uses_injected_ytdlp_and_logs_final_path(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            final = Path(tmp_str) / "clip.mp4"
            logs: list[str] = []
            seen_opts = {}

            class FakeYoutubeDL:
                def __init__(self, opts):
                    seen_opts.update(opts)

                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return None

                def extract_info(self, url, download):
                    self.url = url
                    self.download = download
                    final.write_bytes(b"x")
                    return {"title": "clip"}

                def prepare_filename(self, info):
                    return str(Path(tmp_str) / "clip.webm")

            # Keep the test hermetic: never resolve/install a real JS runtime.
            with mock.patch(
                "videotranslator.js_runtime.ensure_js_runtime", return_value=None
            ), mock.patch(
                "videotranslator.js_runtime.resolve_js_runtimes", return_value=None
            ):
                result = download_url(
                    "https://youtu.be/example",
                    tmp_str,
                    ytdlp_cls=FakeYoutubeDL,
                    log_cb=logs.append,
                )

        self.assertEqual(result, str(final))
        self.assertEqual(seen_opts["merge_output_format"], "mp4")
        # Final download line is the contract.
        self.assertEqual(logs[-1], f"[+] Downloaded: {final}")
        # the anti-bot / VPN advice appears only after a bot-block error
        self.assertFalse(any("anti-bot" in line for line in logs))

    def _fake_ydl(self, info):
        captured = {}

        class FakeYoutubeDL:
            def __init__(self, opts):
                captured["opts"] = opts

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return None

            def extract_info(self, url, download):
                captured["url"] = url
                captured["download"] = download
                return info

        return FakeYoutubeDL, captured

    def _resolve(self, info, **kw):
        cls, captured = self._fake_ydl(info)
        with mock.patch(
            "videotranslator.js_runtime.ensure_js_runtime", return_value=None
        ):
            result = resolve_stream_url("https://youtu.be/x", ytdlp_cls=cls, **kw)
        return result, captured

    def test_resolve_stream_url_uses_selected_progressive_format(self):
        info = {"title": "Song", "url": "https://cdn/prog.mp4",
                "acodec": "mp4a", "vcodec": "avc1"}
        (url, title), captured = self._resolve(info)
        self.assertEqual(url, "https://cdn/prog.mp4")
        self.assertEqual(title, "Song")
        self.assertFalse(captured["download"])           # never downloads
        self.assertIn("acodec!=none", captured["opts"]["format"])

    def test_resolve_stream_url_uses_the_live_client_list(self):
        # Regression (2026-11-06): with yt-dlp's "default" client list the live
        # resolver only sees the TVHTML5 progressive itag 18, which YouTube now
        # answers with HTTP 403 in waves (verified on the real video). The old
        # list adds the ios client, whose muxed HLS formats still play.
        info = {"title": "Song", "url": "https://cdn/prog.mp4",
                "acodec": "mp4a", "vcodec": "avc1"}
        _result, captured = self._resolve(info)
        clients = captured["opts"]["extractor_args"]["youtube"]["player_client"]
        self.assertEqual(clients, ["tv", "android_vr", "web_embedded", "web", "ios", "android",
                                   "default"])
        # Downloads keep yt-dlp's own default choice (PR #1): live-only override.
        with mock.patch("videotranslator.js_runtime.resolve_js_runtimes", return_value=None):
            download_clients = build_ytdlp_options("/tmp/videos")["extractor_args"]["youtube"]["player_client"]
        self.assertEqual(download_clients[0], "default")

    def test_resolve_stream_url_prefers_hls_muxed_before_progressive(self):
        # Evidence 2026-11-06 (bgutil running, 4 VODs): the muxed HLS formats of
        # the ios client answered 206 every time, the TVHTML5 / ANDROID_VR
        # progressive itag 18 answered 403 in waves. At equal height yt-dlp's
        # "best" could still pick the progressive one (240p video), so the live
        # selector asks for HLS first and keeps the old selectors as fallbacks.
        info = {"title": "Song", "url": "https://cdn/prog.mp4",
                "acodec": "mp4a", "vcodec": "avc1"}
        _result, captured = self._resolve(info, max_height=720)
        fmt = captured["opts"]["format"]
        self.assertTrue(fmt.startswith(
            "best[acodec!=none][vcodec!=none][protocol^=m3u8][height<=720]/"), fmt)
        self.assertIn("/best[acodec!=none][vcodec!=none][height<=720]"
                      "/best[acodec!=none][vcodec!=none]/best", fmt)

    def test_resolve_stream_url_scans_formats_for_tallest_muxed(self):
        info = {"title": "Clip", "formats": [
            {"url": "a", "acodec": "aac", "vcodec": "none", "height": 0},     # audio only
            {"url": "v", "acodec": "none", "vcodec": "avc1", "height": 1080},  # video only
            {"url": "sd", "acodec": "aac", "vcodec": "avc1", "height": 360},
            {"url": "hd", "acodec": "aac", "vcodec": "avc1", "height": 720},
        ]}
        (url, _title), _ = self._resolve(info, max_height=720)
        self.assertEqual(url, "hd")

    def test_resolve_stream_url_respects_max_height(self):
        info = {"title": "Clip", "formats": [
            {"url": "sd", "acodec": "aac", "vcodec": "avc1", "height": 360},
            {"url": "hd", "acodec": "aac", "vcodec": "avc1", "height": 1080},
        ]}
        (url, _title), _ = self._resolve(info, max_height=480)
        self.assertEqual(url, "sd")

    def test_resolve_stream_url_uses_first_playlist_entry(self):
        info = {"entries": [
            None,
            {"title": "First", "url": "https://cdn/first.mp4",
             "acodec": "aac", "vcodec": "avc1"},
        ]}
        (url, title), _ = self._resolve(info)
        self.assertEqual(url, "https://cdn/first.mp4")
        self.assertEqual(title, "First")

    def test_resolve_stream_url_raises_without_a_stream(self):
        with self.assertRaises(RuntimeError):
            self._resolve({"title": "x", "formats": []})

    def test_resolve_stream_url_rejects_a_video_only_top_url(self):
        # A known video-only top URL must not pass (it would play muted and make
        # the live audio decoder fail with a cryptic IndexError).
        info = {"title": "x", "url": "https://cdn/videoonly.m4s",
                "acodec": "none", "vcodec": "avc1"}
        with self.assertRaises(RuntimeError):
            self._resolve(info)

    def test_resolve_stream_url_passes_a_direct_url_without_codec_metadata(self):
        # What the generic extractor returns for http://host/clip.mp4 (yt-dlp
        # 2026.12.12): vcodec present but None, acodec absent, no height.
        fmt = {"format_id": "mp4", "url": "https://cdn/clip.mp4", "ext": "mp4",
               "vcodec": None, "protocol": "https", "video_ext": "mp4",
               "audio_ext": "none", "resolution": None}
        info = {"title": "Direct", "direct": True, "formats": [fmt], **fmt}
        (url, _title), _ = self._resolve(info)
        self.assertEqual(url, "https://cdn/clip.mp4")
        # The formats scan alone accepts it too.
        (url, _title), _ = self._resolve({"title": "Direct", "formats": [fmt]})
        self.assertEqual(url, "https://cdn/clip.mp4")

    def test_resolve_stream_url_prefers_known_muxed_to_unknown_codecs(self):
        info = {"title": "Clip", "formats": [
            {"url": "known", "acodec": "aac", "vcodec": "avc1", "height": 360},
            {"url": "unknown", "vcodec": None, "height": 720},
        ]}
        (url, _title), _ = self._resolve(info)
        self.assertEqual(url, "known")

    def test_resolve_stream_url_rejects_video_only_formats(self):
        # "none" is a track known to be missing, whatever the other codec says.
        for vcodec in ("avc1", None):
            with self.subTest(vcodec=vcodec), self.assertRaises(RuntimeError):
                fmt = {"url": "https://cdn/v.m4s", "acodec": "none", "vcodec": vcodec}
                self._resolve({"title": "x", "formats": [fmt], **fmt})

    def test_emit_download_warnings_is_noop_without_callback(self):
        # Must not raise when there is no log sink.
        emit_download_warnings(None)

    def test_advice_follows_the_real_error(self):
        from videotranslator.input_source import emit_download_advice
        cases = (
            ("ERROR: Sign in to confirm you're not a bot", "VPN"),
            ("HTTP Error 429: Too Many Requests", "VPN"),
            ("ERROR: unable to download video data: HTTP Error 403: Forbidden", "VPN"),
            ("ERROR: Join this channel to get access to members-only content", "members"),
            ("ERROR: Video unavailable", None),
        )
        for message, expected in cases:
            logs: list[str] = []
            emit_download_advice(RuntimeError(message), logs.append)
            if expected is None:
                self.assertEqual(logs, [], message)
            else:
                self.assertTrue(any(expected in line for line in logs), message)
                if expected == "members":
                    self.assertFalse(any("switching IP" in line for line in logs))

    def test_no_vpn_advice_before_a_download_that_works(self):
        class _Ydl:
            def __init__(self, opts):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def extract_info(self, url, download):
                return {"title": "T", "url": "https://cdn/x.mp4", "acodec": "aac",
                        "vcodec": "h264"}
        logs: list[str] = []
        with mock.patch("videotranslator.js_runtime.ensure_js_runtime", return_value={}):
            resolve_stream_url("https://youtu.be/x", ytdlp_cls=_Ydl, log_cb=logs.append)
        self.assertFalse(any("VPN" in line for line in logs))

    def test_emit_download_warnings_advises_on_vpn(self):
        logs: list[str] = []
        emit_download_warnings(logs.append)

        self.assertTrue(any("VPN" in line for line in logs))

    def test_emit_download_warnings_mentions_po_token(self):
        # A plain 403 on the streams is now usually a missing Proof-of-Origin
        # token, so the advice must name it and point to a provider.
        logs: list[str] = []
        emit_download_warnings(logs.append)

        joined = " ".join(logs)
        self.assertIn("PO", joined)
        self.assertTrue(any("bgutil" in line for line in logs))


class AudioDownloadTests(unittest.TestCase):
    def test_build_ytdlp_audio_options_requests_bestaudio_without_mp4_merge(self):
        with mock.patch(
            "videotranslator.js_runtime.resolve_js_runtimes", return_value=None
        ):
            opts = build_ytdlp_audio_options("/tmp/videos")

        self.assertEqual(opts["format"], "bestaudio/best")
        self.assertNotIn("merge_output_format", opts)
        # The rest of the project's policy is preserved.
        self.assertTrue(opts["noplaylist"])
        self.assertTrue(opts["restrictfilenames"])
        self.assertIn("%(title).80s.%(ext)s", opts["outtmpl"])

    def test_build_ytdlp_audio_options_injects_js_runtimes(self):
        opts = build_ytdlp_audio_options(
            "/tmp/videos", js_runtimes={"node": {"path": "/usr/bin/node"}}
        )
        self.assertEqual(opts["js_runtimes"], {"node": {"path": "/usr/bin/node"}})

    def test_resolve_downloaded_filename_finds_audio_extension(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            prepared = Path(tmp_str) / "track.webm"
            audio = Path(tmp_str) / "track.m4a"
            audio.write_bytes(b"x")

            self.assertEqual(
                resolve_downloaded_filename(
                    prepared, extensions=(".m4a", ".opus", ".mp3")),
                str(audio),
            )

    def test_download_audio_url_uses_injected_ytdlp_and_returns_path(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            final = Path(tmp_str) / "track.m4a"
            logs: list[str] = []
            seen_opts: dict = {}

            class FakeYoutubeDL:
                def __init__(self, opts):
                    seen_opts.update(opts)

                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return None

                def extract_info(self, url, download):
                    final.write_bytes(b"x")
                    return {"title": "track"}

                def prepare_filename(self, info):
                    return str(Path(tmp_str) / "track.webm")

            with mock.patch(
                "videotranslator.js_runtime.ensure_js_runtime", return_value=None
            ), mock.patch(
                "videotranslator.js_runtime.resolve_js_runtimes", return_value=None
            ):
                result = download_audio_url(
                    "https://youtu.be/example",
                    tmp_str,
                    ytdlp_cls=FakeYoutubeDL,
                    log_cb=logs.append,
                )

            self.assertEqual(result, str(final))
            self.assertEqual(seen_opts["format"], "bestaudio/best")
            self.assertNotIn("merge_output_format", seen_opts)
            self.assertTrue(any(str(final) in line for line in logs))

    def test_download_audio_url_emits_advice_then_reraises(self):
        class FailingYoutubeDL:
            def __init__(self, opts):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def extract_info(self, url, download):
                raise RuntimeError("Sign in to confirm you're not a bot")

        logs: list[str] = []
        with mock.patch(
            "videotranslator.js_runtime.ensure_js_runtime", return_value=None
        ):
            with self.assertRaises(RuntimeError):
                download_audio_url(
                    "https://youtu.be/x", "/tmp",
                    ytdlp_cls=FailingYoutubeDL, log_cb=logs.append)
        self.assertTrue(any("VPN" in line for line in logs))


def _touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    return path


class DetectBrowserTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def detect(self, platform, env=None):
        from videotranslator.input_source import _detect_browser

        return _detect_browser(platform, env or {}, self.home)

    def test_nothing_found_without_a_cookie_database(self):
        (self.home / ".config" / "google-chrome").mkdir(parents=True)
        (self.home / ".mozilla" / "firefox" / "abc.default").mkdir(parents=True)
        self.assertIsNone(self.detect("linux"))

    def test_linux_firefox_profile_is_found(self):
        _touch(self.home / ".mozilla" / "firefox" / "abc.default" / "cookies.sqlite")
        self.assertEqual(self.detect("linux"), ("firefox",))

    def test_linux_snap_firefox_and_xdg_chromium(self):
        _touch(self.home / "snap" / "firefox" / "common" / ".mozilla" / "firefox"
               / "x.default" / "cookies.sqlite")
        self.assertEqual(self.detect("linux"), ("firefox",))

    def test_linux_xdg_config_home_is_honoured(self):
        xdg = self.home / "xdg"
        _touch(xdg / "chromium" / "Default" / "Cookies")
        self.assertEqual(self.detect("linux", {"XDG_CONFIG_HOME": str(xdg)}), ("chromium",))

    def test_windows_browsers_are_found_by_profile_not_by_path(self):
        local, roaming = self.home / "Local", self.home / "Roaming"
        env = {"LOCALAPPDATA": str(local), "APPDATA": str(roaming)}
        _touch(local / "Microsoft" / "Edge" / "User Data" / "Default" / "Network" / "Cookies")
        self.assertEqual(self.detect("win32", env), ("edge",))
        _touch(roaming / "Mozilla" / "Firefox" / "Profiles" / "p.default" / "cookies.sqlite")
        self.assertEqual(self.detect("win32", env), ("firefox",))

    def test_chrome_comes_after_the_other_chromium_browsers(self):
        local = self.home / "Local"
        env = {"LOCALAPPDATA": str(local), "APPDATA": str(self.home / "Roaming")}
        _touch(local / "Google" / "Chrome" / "User Data" / "Default" / "Network" / "Cookies")
        self.assertEqual(self.detect("win32", env), ("chrome",))
        _touch(local / "BraveSoftware" / "Brave-Browser" / "User Data" / "Default" / "Cookies")
        self.assertEqual(self.detect("win32", env), ("brave",))

    def test_macos_profile_is_found(self):
        _touch(self.home / "Library" / "Application Support" / "Vivaldi" / "Default" / "Cookies")
        self.assertEqual(self.detect("darwin"), ("vivaldi",))

    def test_only_browsers_yt_dlp_supports_are_returned(self):
        from videotranslator.input_source import _browser_profile_roots

        supported = {"brave", "chrome", "chromium", "edge", "opera", "vivaldi", "whale",
                     "firefox", "safari"}
        for platform in ("linux", "win32", "darwin"):
            names = {name for name, _, _ in _browser_profile_roots(platform, {}, self.home)}
            self.assertLessEqual(names, supported, platform)


class CookiesFileTests(unittest.TestCase):
    def test_existing_cookies_file_replaces_browser_cookies(self):
        with tempfile.TemporaryDirectory() as tmp:
            cookies = _touch(Path(tmp) / "cookies.txt")
            with mock.patch("videotranslator.input_source._detect_browser",
                            return_value=("firefox",)):
                opts = build_ytdlp_options(tmp, js_runtimes={}, cookies_file=str(cookies))
        self.assertEqual(opts["cookiefile"], str(cookies))
        self.assertNotIn("cookiesfrombrowser", opts)

    def test_missing_cookies_file_is_reported_and_browser_used(self):
        logs = []
        with mock.patch("videotranslator.input_source._detect_browser",
                        return_value=("firefox",)):
            opts = build_ytdlp_options("/tmp", js_runtimes={},
                                       cookies_file="/nowhere/cookies.txt", log_cb=logs.append)
        self.assertNotIn("cookiefile", opts)
        self.assertEqual(opts["cookiesfrombrowser"], ("firefox",))
        self.assertTrue(any("yt_dlp_cookies_file" in line for line in logs))

    def test_cookies_file_is_read_from_the_user_config(self):
        from videotranslator import input_source

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(input_source.COOKIES_FILE_ENV, None)
            with mock.patch("videotranslator.config.load_user_config",
                            return_value={"yt_dlp_cookies_file": " ~/c.txt "}):
                self.assertEqual(input_source._configured_cookies_file(), "~/c.txt")
            with mock.patch("videotranslator.config.load_user_config", return_value={}):
                self.assertIsNone(input_source._configured_cookies_file())

    def test_env_var_overrides_the_config(self):
        from videotranslator import input_source

        with mock.patch.dict(os.environ, {input_source.COOKIES_FILE_ENV: " /env/c.txt "}):
            # The env value wins and the config is not even consulted.
            with mock.patch("videotranslator.config.load_user_config",
                            side_effect=AssertionError("config must not be read")):
                self.assertEqual(input_source._configured_cookies_file(), "/env/c.txt")

    def test_blank_env_var_falls_back_to_config(self):
        from videotranslator import input_source

        with mock.patch.dict(os.environ, {input_source.COOKIES_FILE_ENV: "   "}):
            with mock.patch("videotranslator.config.load_user_config",
                            return_value={"yt_dlp_cookies_file": "/cfg/c.txt"}):
                self.assertEqual(input_source._configured_cookies_file(), "/cfg/c.txt")


class _CookieLoadError(Exception):
    pass


_CookieLoadError.__name__ = "CookieLoadError"


class _FlakyCookiesYDL:
    """Fails like yt-dlp when browser cookies cannot be read."""

    calls = []

    def __init__(self, opts):
        self.opts = opts
        type(self).calls.append(dict(opts))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return None

    def extract_info(self, url, download):
        if "cookiesfrombrowser" in self.opts:
            try:
                raise _CookieLoadError("failed to load cookies")
            except _CookieLoadError as cause:
                raise RuntimeError("ERROR: could not copy Chrome cookie database") from cause
        return {"title": "t", "url": "https://media/x", "acodec": "aac", "vcodec": "h264"}


class CookieFallbackTests(unittest.TestCase):
    def setUp(self):
        _FlakyCookiesYDL.calls = []
        patches = [
            mock.patch("videotranslator.js_runtime.ensure_js_runtime", return_value={}),
            mock.patch("videotranslator.input_source._detect_browser", return_value=("chrome",)),
            mock.patch("videotranslator.input_source._configured_cookies_file", return_value=None),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_unreadable_browser_cookies_retry_without_them(self):
        logs = []
        url, title = resolve_stream_url("https://youtu.be/x", ytdlp_cls=_FlakyCookiesYDL,
                                        log_cb=logs.append)
        self.assertEqual(url, "https://media/x")
        self.assertEqual(len(_FlakyCookiesYDL.calls), 2)
        self.assertIn("cookiesfrombrowser", _FlakyCookiesYDL.calls[0])
        self.assertNotIn("cookiesfrombrowser", _FlakyCookiesYDL.calls[1])
        self.assertTrue(any("chrome cookies" in line for line in logs))

    def test_other_errors_are_not_retried(self):
        class Blocked(_FlakyCookiesYDL):
            def extract_info(self, url, download):
                raise RuntimeError("Sign in to confirm you're not a bot")

        logs = []
        with self.assertRaises(RuntimeError):
            resolve_stream_url("https://youtu.be/x", ytdlp_cls=Blocked, log_cb=logs.append)
        self.assertEqual(len(Blocked.calls), 1)
        self.assertTrue(any("VPN" in line for line in logs))


DATA_403 = "ERROR: unable to download video data: HTTP Error 403: Forbidden"


class Data403RetryTests(unittest.TestCase):
    """A 403 on the video data is retried from a new extraction."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.folder = Path(self._tmp.name)
        self.logs = []
        self.pauses = []
        self.partial = None
        self.browser = mock.patch("videotranslator.input_source._detect_browser",
                                  return_value=None).start()
        mock.patch("videotranslator.js_runtime.ensure_js_runtime", return_value={}).start()
        mock.patch("videotranslator.input_source._configured_cookies_file",
                   return_value=None).start()
        self.addCleanup(mock.patch.stopall)

    def _download(self, errors, download=download_url):
        """Run ``download`` on a yt-dlp whose successive attempts raise ``errors``
        (None: it works), and return (result, the options of each attempt)."""
        calls = []
        folder, partial = self.folder, self.partial

        class FakeYDL:
            def __init__(self, opts):
                calls.append(opts)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return None

            def extract_info(self, url, download):
                error = errors[len(calls) - 1]
                if error is not None:
                    if partial is not None:
                        partial.write_bytes(b"half")
                    raise error
                (folder / "clip.mp4").write_bytes(b"x")
                return {"title": "clip"}

            def prepare_filename(self, info):
                return str(folder / "clip.mp4")

        self.calls = calls
        return download("https://youtu.be/x", folder, ytdlp_cls=FakeYDL,
                        log_cb=self.logs.append, sleep=self.pauses.append)

    def _advice(self):
        return [line for line in self.logs if "VPN" in line]

    def test_a_refused_download_is_retried_without_advice(self):
        for download in (download_url, download_audio_url):
            with self.subTest(download=download.__name__):
                self.logs.clear()
                self.pauses.clear()
                result = self._download([RuntimeError(DATA_403), None], download)
                self.assertEqual(result, str(self.folder / "clip.mp4"))
                self.assertEqual(len(self.calls), 2)
                self.assertEqual(len(self.pauses), 1)
                self.assertTrue(any("attempt 2 of 3" in line for line in self.logs))
                self.assertEqual(self._advice(), [])

    def test_a_retry_drops_its_own_partial_file_only(self):
        other, own = self.folder / "other.mp4.part", self.folder / "clip.mp4.part"
        other.write_bytes(b"keep")
        self.pauses = mock.Mock()
        self.pauses.append.side_effect = lambda _s: self.assertEqual(
            (own.exists(), other.exists()), (False, True))
        self.partial = own
        self._download([RuntimeError(DATA_403), None])
        self.pauses.append.assert_called_once()

    def test_the_advice_comes_once_after_the_last_attempt(self):
        with self.assertRaisesRegex(RuntimeError, "HTTP Error 403"):
            self._download([RuntimeError(DATA_403)] * 9)
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(len(self.pauses), 2)
        self.assertEqual(len([line for line in self.logs if "anti-bot" in line]), 1)
        self.assertIn("VPN", "".join(self.logs[-2:]))

    def test_other_refusals_are_not_retried(self):
        for message in (
            "ERROR: [youtube] x: Sign in to confirm you're not a bot",
            "ERROR: unable to download video data: HTTP Error 429: Too Many Requests",
            "ERROR: [youtube] x: Join this channel to get access to members-only content",
            "ERROR: [generic] clip: Unable to download webpage: HTTP Error 403: Forbidden "
            "(caused by <HTTPError 403: Forbidden>)",
        ):
            with self.subTest(message=message):
                with self.assertRaises(RuntimeError):
                    self._download([RuntimeError(message)] * 9)
                self.assertEqual(len(self.calls), 1)
                self.assertEqual(self.pauses, [])

    def test_the_cookie_retry_does_not_use_up_an_attempt(self):
        self.browser.return_value = ("chrome",)
        cookies = _CookieLoadError("failed to load cookies")
        self._download([cookies, RuntimeError(DATA_403), RuntimeError(DATA_403), None])
        self.assertEqual(["cookiesfrombrowser" in opts for opts in self.calls],
                         [True, False, False, False])
        self.assertEqual(len(self.pauses), 2)

    def test_readable_cookies_are_kept_on_the_retry(self):
        self.browser.return_value = ("firefox",)
        self._download([RuntimeError(DATA_403), None])
        self.assertEqual([opts.get("cookiesfrombrowser") for opts in self.calls],
                         [("firefox",)] * 2)


class _MediaHandler(http.server.BaseHTTPRequestHandler):
    """Two links to one name: the first breaks off and then answers 403, the
    second serves other bytes. The generic extractor asks once before the data."""

    OLD, NEW = b"o" * 40_000, b"n" * 90_000
    BREAKS_OFF = True

    def log_message(self, *args):
        pass

    def do_GET(self):
        hits = self.server.hits = getattr(self.server, "hits", 0) + 1
        if self.path == "/page.mp4" or (hits == 3 and self.BREAKS_OFF):
            return self.send_error(403)
        first = self.BREAKS_OFF and hits < 3
        body = self.OLD if first else self.NEW
        start = int((self.headers.get("Range") or "bytes=0-")[6:].split("-")[0])
        self.send_response(206 if start else 200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(len(body) - start))
        if start:
            self.send_header("Content-Range", f"bytes {start}-{len(body) - 1}/{len(body)}")
        self.end_headers()
        try:
            self.wfile.write(body[start:len(body) // 2] if first else body[start:])
        except OSError:
            pass


class _YoutubeHandler(http.server.BaseHTTPRequestHandler):
    """Streams whose name says what the server answers, like YouTube's."""

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.asked.append(self.path[1:])
        self.server.agents.add(self.headers.get("User-Agent"))
        if self.path.endswith(".m3u8"):
            child = {"/master.m3u8": "media-ok.m3u8", "/media-ok.m3u8": "ok-seg.ts",
                     "/media-bad.m3u8": "403-seg.ts"}[self.path]
            body = f"#EXTM3U\n#EXT-X-VERSION:3\n\n{child}\n".encode()
            code = 206
        else:
            body = b"0123456789"
            code = int(self.path[1:4]) if self.path[1:4].isdigit() else 206
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        with contextlib.suppress(OSError):
            self.wfile.write(body)


class YoutubeRefusedStreamTests(unittest.TestCase):
    """YouTube can hand out links that answer 403: the live resolver asks the
    server before the player and the decoder open them."""

    def setUp(self):
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _YoutubeHandler)
        self.server.asked, self.server.agents = [], set()
        self.base = f"http://127.0.0.1:{self.server.server_port}/"
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.logs, self.pauses, self.opts = [], [], []
        for patch in (
            mock.patch.dict(os.environ, {"NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}),
            mock.patch("videotranslator.js_runtime.ensure_js_runtime", return_value={}),
            mock.patch("videotranslator.input_source._detect_browser", return_value=None),
            mock.patch("videotranslator.input_source._configured_cookies_file",
                       return_value=None),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def _muxed(self, name, height=360):
        return {"url": self.base + name, "acodec": "mp4a", "vcodec": "avc1", "height": height}

    def _video(self, name, height=360, vcodec="avc1.4D400C", protocol="https"):
        return {"url": self.base + name, "acodec": "none", "vcodec": vcodec,
                "height": height, "protocol": protocol}

    def _audio(self, name, preference=None):
        return {"url": self.base + name, "acodec": "opus", "vcodec": "none",
                "language_preference": preference}

    def _resolve(self, *extractions, key="Youtube"):
        """Resolve with the formats of each extraction (worst to best, as
        yt-dlp lists them; the last muxed one is the selected format)."""
        opts_seen = self.opts

        class FakeYDL:
            def __init__(self, opts):
                opts_seen.append(opts)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return None

            def extract_info(self, url, download):
                formats = extractions[min(len(opts_seen), len(extractions)) - 1]
                muxed = [f for f in formats if "none" not in (f["acodec"], f["vcodec"])]
                return {"title": "T", "extractor_key": key, "formats": formats,
                        **(muxed[-1] if muxed else {})}

        stream, title = resolve_stream_url(
            "https://youtu.be/x", ytdlp_cls=FakeYDL, log_cb=self.logs.append,
            sleep=self.pauses.append)
        self.assertEqual(title, "T")
        self.assertNotIn(self.base, audio_address(stream)[1:])
        return stream.replace(self.base, ""), audio_address(stream).replace(self.base, "")

    def test_a_working_link_costs_one_request(self):
        self.assertEqual(self._resolve([self._muxed("ok.mp4")]), ("ok.mp4", "ok.mp4"))
        self.assertEqual(self.server.asked, ["ok.mp4"])
        # asked as PyAV will ask, not as yt-dlp
        self.assertTrue(all(agent.startswith("Lavf/") for agent in self.server.agents))

    def test_a_refused_link_gives_way_to_the_next_format(self):
        for refusal in ("403", "410"):
            with self.subTest(refusal=refusal):
                self.opts.clear()
                self.assertEqual(
                    self._resolve([self._muxed("ok.mp4"), self._muxed(refusal + ".mp4", 720)]),
                    ("ok.mp4", "ok.mp4"))
                self.assertEqual(len(self.opts), 1)
        self.assertEqual(self.pauses, [])

    def test_separate_streams_replace_a_refused_muxed_one(self):
        # What YouTube served on 2026-12-22: itag 18 answers 403 and the only
        # streams that answer 206 are the separate ones.
        player, audio = self._resolve([
            self._audio("ok-dub", -1), self._audio("ok-original", 10), self._audio("ok-dub2", -1),
            self._video("ok-h264-lower-rate"), self._video("ok-h264"), self._video("ok-h264-hls", protocol="m3u8_native"),
            self._video("ok-vp9", vcodec="vp9"), self._video("ok-1080", 1080),
            self._muxed("403.mp4")])
        self.assertEqual(audio, "ok-original")
        length = {name: len(self.base + name) for name in ("ok-h264", "ok-original")}
        self.assertEqual(
            player, f"edl://!new_stream;!no_clip;!no_chapters;%{length['ok-h264']}%ok-h264;"
            f"!new_stream;!no_clip;!no_chapters;%{length['ok-original']}%ok-original")
        self.assertEqual(self.server.asked, ["403.mp4", "ok-h264", "ok-original"])

    def test_the_best_audio_wins_when_no_language_is_preferred(self):
        # yt-dlp says None on YouTube's HLS formats and -1 on the others.
        self.assertEqual(
            self._resolve([{**self._audio("ok-hls"), "acodec": None}, self._audio("ok-low", -1),
                           self._audio("ok-best", -1), self._video("ok-v")])[1], "ok-best")

    def test_audio_without_a_codec_name_is_audio(self):
        audio = {**self._audio("ok-hls-audio"), "acodec": None}
        images = {"url": self.base + "ok-images", "acodec": "none", "vcodec": "none"}
        self.assertEqual(self._resolve([images, audio, self._video("ok-v")])[1], "ok-hls-audio")

    def test_a_playlist_is_refused_with_its_first_segment(self):
        self.assertEqual(
            self._resolve([self._muxed("master.m3u8"), self._muxed("media-bad.m3u8", 720)]),
            ("master.m3u8", "master.m3u8"))
        self.assertEqual(self.server.asked, ["media-bad.m3u8", "403-seg.ts",
                                             "master.m3u8", "media-ok.m3u8", "ok-seg.ts"])

    def test_a_new_extraction_follows_when_every_stream_is_refused(self):
        self.assertEqual(self._resolve([self._muxed("403.mp4")], [self._muxed("ok.mp4")]),
                         ("ok.mp4", "ok.mp4"))
        self.assertEqual((len(self.opts), len(self.pauses)), (2, 1))
        self.assertFalse(any("VPN" in line for line in self.logs))

    def test_it_gives_up_with_a_clear_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            # A browser download in the current folder is not ours to delete.
            self.addCleanup(os.chdir, os.getcwd())
            os.chdir(tmp)
            film = Path("film.mkv.part")
            self.pauses = mock.Mock()
            self.pauses.append.side_effect = (
                lambda _s: self.pauses.append.call_count == 1 and film.write_bytes(b"x"))
            with self.assertRaisesRegex(RuntimeError, "403: YouTube refused every stream"):
                self._resolve([self._muxed("403.mp4"), self._video("403-v"), self._audio("ok-a")])
            self.assertTrue(film.exists())
            os.chdir(os.path.dirname(tmp))
        self.assertEqual(len(self.opts), 3)
        self.assertEqual(len([line for line in self.logs if "anti-bot" in line]), 1)

    def test_only_a_definite_refusal_rejects_a_link(self):
        for name in ("405.mp4", "416.mp4", "404.mp4", "500.mp4"):
            with self.subTest(name=name):
                self.opts.clear()
                self.assertEqual(self._resolve([self._muxed(name)]), (name, name))
        for error in (TimeoutError("slow"), OSError("reset")):
            with self.subTest(error=error), \
                    mock.patch("urllib.request.urlopen", side_effect=error):
                self.opts.clear()
                self.assertEqual(self._resolve([self._muxed("403.mp4")]), ("403.mp4", "403.mp4"))

    def test_other_sites_are_not_asked(self):
        self.assertEqual(self._resolve([self._muxed("403.mp4")], key="Generic"),
                         ("403.mp4", "403.mp4"))
        self.assertEqual(self.server.asked, [])


class _PlainMediaHandler(_MediaHandler):
    BREAKS_OFF = False


@unittest.skipUnless(importlib.util.find_spec("yt_dlp"), "yt-dlp is not installed")
class RealYtdlpTests(unittest.TestCase):
    """The real yt-dlp on a local server: its error texts, files and metadata."""

    def _serve(self, handler):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server, f"http://127.0.0.1:{server.server_port}"

    def setUp(self):
        for patch in (
            mock.patch.dict(os.environ, {"NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}),
            mock.patch("videotranslator.js_runtime.ensure_js_runtime", return_value={}),
            mock.patch("videotranslator.input_source._detect_browser", return_value=None),
            mock.patch("videotranslator.input_source._configured_cookies_file",
                       return_value=None),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        for redirect in (contextlib.redirect_stdout, contextlib.redirect_stderr):
            quiet = redirect(io.StringIO())
            quiet.__enter__()
            self.addCleanup(quiet.__exit__, None, None, None)

    def test_a_partial_file_is_not_resumed_onto_the_new_link(self):
        _server, base = self._serve(_MediaHandler)
        with tempfile.TemporaryDirectory() as tmp:
            others = Path(tmp) / "someone-else.part"
            others.write_bytes(b"keep")
            path = download_url(f"{base}/clip.mp4", tmp, sleep=lambda _s: None)
            self.assertEqual(Path(path).read_bytes(), _MediaHandler.NEW)
            self.assertEqual(sorted(os.listdir(tmp)), ["clip.mp4", "someone-else.part"])

    def test_a_403_on_the_page_is_asked_once(self):
        server, base = self._serve(_PlainMediaHandler)
        with tempfile.TemporaryDirectory() as tmp, \
                self.assertRaisesRegex(Exception, "HTTP Error 403"):
            download_url(f"{base}/page.mp4", tmp, sleep=lambda _s: self.fail("retried"))
        self.assertEqual(server.hits, 1)

    def test_a_direct_media_link_is_playable_live(self):
        _server, base = self._serve(_PlainMediaHandler)
        self.assertEqual(resolve_stream_url(f"{base}/clip.mp4"),
                         (f"{base}/clip.mp4", "clip"))


if __name__ == "__main__":
    unittest.main()
