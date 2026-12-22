"""Input-source helpers for local files and yt-dlp downloads."""

from __future__ import annotations

import contextlib
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Protocol

from videotranslator.job_cancel import raise_if_cancelled

COOKIES_FILE_KEY = "yt_dlp_cookies_file"


class _YoutubeDLLike(Protocol):
    def __enter__(self) -> "_YoutubeDLLike": ...
    def __exit__(self, exc_type: object, exc: object, tb: object) -> None: ...
    def extract_info(self, url: str, download: bool) -> dict[str, Any]: ...
    def prepare_filename(self, info: dict[str, Any]) -> str: ...


# Browsers yt-dlp can read cookies from, in order of preference: Firefox
# first (its cookies read reliably on every OS), Edge and Chrome last (on
# Windows their cookie store is often locked or app-bound encrypted).
_CHROMIUM_ORDER = ("brave", "vivaldi", "opera", "whale", "chromium", "edge", "chrome")


def _browser_profile_roots(
    sys_platform: str, env: Mapping[str, str], home: Path
) -> list[tuple[str, list[Path], str]]:
    """(browser, profile roots, cookie database name), mirroring where yt-dlp looks."""
    if sys_platform in ("win32", "cygwin"):
        local = Path(env.get("LOCALAPPDATA", home / "AppData" / "Local"))
        roaming = Path(env.get("APPDATA", home / "AppData" / "Roaming"))
        firefox = [roaming / "Mozilla" / "Firefox" / "Profiles",
                   local / "Packages" / "Mozilla.Firefox_n80bbvh6b1yt2" / "LocalCache"
                   / "Roaming" / "Mozilla" / "Firefox" / "Profiles"]
        chromium = {
            "brave": local / "BraveSoftware" / "Brave-Browser" / "User Data",
            "chrome": local / "Google" / "Chrome" / "User Data",
            "chromium": local / "Chromium" / "User Data",
            "edge": local / "Microsoft" / "Edge" / "User Data",
            "opera": roaming / "Opera Software" / "Opera Stable",
            "vivaldi": local / "Vivaldi" / "User Data",
            "whale": local / "Naver" / "Naver Whale" / "User Data",
        }
    elif sys_platform == "darwin":
        support = home / "Library" / "Application Support"
        firefox = [support / "Firefox" / "Profiles"]
        chromium = {
            "brave": support / "BraveSoftware" / "Brave-Browser",
            "chrome": support / "Google" / "Chrome",
            "chromium": support / "Chromium",
            "edge": support / "Microsoft Edge",
            "opera": support / "com.operasoftware.Opera",
            "vivaldi": support / "Vivaldi",
            "whale": support / "Naver" / "Whale",
        }
    else:
        config = Path(env.get("XDG_CONFIG_HOME") or home / ".config")
        firefox = [config / "mozilla" / "firefox",
                   home / ".mozilla" / "firefox",
                   home / ".var" / "app" / "org.mozilla.firefox" / "config" / "mozilla" / "firefox",
                   home / ".var" / "app" / "org.mozilla.firefox" / ".mozilla" / "firefox",
                   home / "snap" / "firefox" / "common" / ".mozilla" / "firefox"]
        chromium = {
            "brave": config / "BraveSoftware" / "Brave-Browser",
            "chrome": config / "google-chrome",
            "chromium": config / "chromium",
            "edge": config / "microsoft-edge",
            "opera": config / "opera",
            "vivaldi": config / "vivaldi",
            "whale": config / "naver-whale",
        }
    return [("firefox", firefox, "cookies.sqlite")] + [
        (name, [chromium[name]], "Cookies") for name in _CHROMIUM_ORDER
    ]


def _has_file_named(root: Path, filename: str, max_depth: int = 3) -> bool:
    """True when ``filename`` exists in ``root`` or up to ``max_depth`` levels below."""
    stack = [(root, 0)]
    while stack:
        folder, depth = stack.pop()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    if entry.name == filename and entry.is_file():
                        return True
                    if depth < max_depth and entry.is_dir(follow_symlinks=False):
                        stack.append((Path(entry.path), depth + 1))
        except OSError:
            continue
    return False


def _detect_browser(
    sys_platform: str | None = None,
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> tuple[str, ...] | None:
    """Return (browser_name,) for yt-dlp cookiesfrombrowser, or None if not found.

    A browser counts only when its cookie database exists: an installed but
    never used browser (or an unsupported one) would make yt-dlp abort the
    download with "failed to load cookies".
    """
    sys_platform = sys.platform if sys_platform is None else sys_platform
    env = os.environ if env is None else env
    home = Path.home() if home is None else home
    for browser, roots, filename in _browser_profile_roots(sys_platform, env, home):
        if any(_has_file_named(root, filename) for root in roots):
            return (browser,)
    return None


COOKIES_FILE_ENV = "VTAI_COOKIES_FILE"


def _configured_cookies_file() -> str | None:
    """The cookies.txt path to use: the ``VTAI_COOKIES_FILE`` env var (set by the
    CLI ``--cookies-file``) wins over the ``yt_dlp_cookies_file`` user config."""
    env_value = os.environ.get(COOKIES_FILE_ENV, "").strip()
    if env_value:
        return env_value

    from videotranslator.config import load_user_config

    try:
        value = load_user_config().get(COOKIES_FILE_KEY)
    except Exception:
        return None
    if not value:
        return None
    return str(value).strip() or None


def _is_cookie_load_error(exc: BaseException) -> bool:
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if type(current).__name__ == "CookieLoadError":
            return True
        current = current.__cause__ or current.__context__
    return "failed to load cookies" in str(exc).lower()


# YouTube can refuse its player API to one extraction and leave only a format
# whose data answers 403 (2026-12-21); a new extraction usually works.
_DATA_403_ATTEMPTS = 3
_DATA_403_PAUSE_S = 3.0


def _is_data_403(exc: BaseException) -> bool:
    text = str(exc).lower()
    return "unable to download video data" in text and "http error 403" in text


def _partial_files(opts: Mapping[str, Any]) -> set[Path]:
    """The unfinished downloads yt-dlp keeps in the output folder to resume them."""
    if "outtmpl" not in opts:           # the live resolver downloads nothing
        return set()
    folder = Path(opts["outtmpl"]).parent
    return {path for pattern in ("*.part", "*.part-Frag*", "*.ytdl")
            for path in folder.glob(pattern)}


def _run_ytdlp(
    ytdlp_cls: Callable[[dict[str, Any]], _YoutubeDLLike],
    opts: dict[str, Any],
    action: Callable[[_YoutubeDLLike], Any],
    log_cb: Callable[[str], None] | None,
    sleep: Callable[[float], None] = time.sleep,
) -> Any:
    """Run ``action`` on a yt-dlp instance; retry once without browser cookies
    when they cannot be read (locked or encrypted store), and a few times from
    a new extraction when the site refuses the video data with a 403."""
    older_partials = _partial_files(opts)
    attempt = 1
    while True:
        try:
            with ytdlp_cls(dict(opts)) as ydl:
                return action(ydl)
        except Exception as exc:
            browser = opts.get("cookiesfrombrowser")
            if browser and _is_cookie_load_error(exc):
                if log_cb is not None:
                    log_cb(f"[!] Could not read the {browser[0]} cookies (close the browser, or set "
                           f"{COOKIES_FILE_KEY} to an exported cookies.txt): retrying without them.")
                opts = {key: value for key, value in opts.items() if key != "cookiesfrombrowser"}
                continue
            if attempt >= _DATA_403_ATTEMPTS or not _is_data_403(exc):
                emit_download_advice(exc, log_cb)
                raise
        attempt += 1
        if log_cb is not None:
            log_cb("[!] The site refused the video data (HTTP 403): asking for new "
                   f"download links (attempt {attempt} of {_DATA_403_ATTEMPTS})...")
        # The new links may be another format under the same name: never resume onto it.
        for path in _partial_files(opts) - older_partials:
            with contextlib.suppress(OSError):
                path.unlink()
        sleep(_DATA_403_PAUSE_S)


def emit_download_warnings(log_cb: Callable[[str], None] | None) -> None:
    """Emit advisory warnings before a URL download (anti-bot / VPN advice)."""
    if log_cb is None:
        return

    log_cb(
        "[!] YouTube may require anti-bot authentication ('Sign in to "
        "confirm you're not a bot'). The block is usually tied to IP "
        "reputation: switching IP with a VPN often clears it. Being logged "
        "into YouTube in your browser also helps (cookies are read automatically), "
        f"or set {COOKIES_FILE_KEY} in config.json to a cookies.txt exported from it."
    )
    log_cb(
        "[!] YouTube is also enforcing a Proof-of-Origin (PO) token for video "
        "data. A plain 403 on the streams that no VPN or browser login clears "
        "usually means this: the remedy is to run a PO token provider for "
        "yt-dlp (bgutil-ytdlp-pot-provider). See the yt-dlp PO Token Guide: "
        "https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide"
    )


# yt-dlp error texts that mean an IP / anti-bot block (the VPN advice helps)
# or a video only paying members can watch (the VPN advice would mislead).
# "http error 403" on YouTube video data (after the manifest extracted fine)
# is an IP / token throttle too: the data URLs are refused without a valid
# session, so the same VPN / logged-in-cookies advice applies.
_BOT_BLOCK_MARKERS = ("not a bot", "sign in to confirm", "http error 429",
                      "too many requests", "http error 403")
_MEMBERS_ONLY_MARKERS = ("members-only", "members only", "join this channel",
                         "available to this channel's members")


def emit_download_advice(error: BaseException, log_cb: Callable[[str], None] | None) -> None:
    """After a failed yt-dlp call, explain the cause when it is a known one.

    The anti-bot / VPN advice is shown only when the error is an IP or bot
    block, not before every download (it misled on unrelated errors).
    """
    if log_cb is None:
        return
    text = str(error).lower()
    if any(marker in text for marker in _MEMBERS_ONLY_MARKERS):
        log_cb("[!] This video is for the channel's paying members only: it cannot be "
               "downloaded without a member account (a VPN does not help).")
    elif any(marker in text for marker in _BOT_BLOCK_MARKERS):
        emit_download_warnings(log_cb)


def build_ytdlp_options(
    out_dir: str | os.PathLike[str],
    *,
    js_runtimes: dict[str, Any] | None = None,
    cookies_file: str | None = None,
    log_cb: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Return the project's standard yt-dlp options for one URL.

    ``js_runtimes`` overrides runtime selection; when None we auto-detect an
    already-available runtime (PATH or app-local bin) so yt-dlp can solve the
    YouTube signature challenge instead of falling back to bot-blocked clients.
    ``cookies_file`` (default: ``yt_dlp_cookies_file`` from the user config) is
    an exported cookies.txt; when it exists it replaces the browser cookies.
    """
    from videotranslator.js_runtime import resolve_js_runtimes

    out_template = os.path.join(str(out_dir), "%(title).80s.%(ext)s")
    opts: dict[str, Any] = {
        "format": "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
        "outtmpl": out_template,
        "quiet": True,
        "no_warnings": True,
        "merge_output_format": "mp4",
        "noplaylist": True,
        "restrictfilenames": True,
        "socket_timeout": 30,
        "retries": 5,
        # "default" keeps yt-dlp's own client choice, which it updates with each
        # release as YouTube changes and adapts to cookies / JS runtime; a fixed
        # list froze it (and android/ios are skipped once cookies are loaded).
        # tv and android_vr are added because they still serve progressive
        # itag 18 for VODs (live mode); android_vr may need a GVS PO token.
        "extractor_args": {
            "youtube": {"player_client": ["default", "tv", "android_vr"]}
        },
    }
    cookies_file = _configured_cookies_file() if cookies_file is None else cookies_file
    if cookies_file and os.path.isfile(os.path.expanduser(cookies_file)):
        opts["cookiefile"] = os.path.expanduser(cookies_file)
    else:
        if cookies_file and log_cb is not None:
            log_cb(f"[!] {COOKIES_FILE_KEY} not found: {cookies_file} (using browser cookies)")
        browser = _detect_browser()
        if browser:
            opts["cookiesfrombrowser"] = browser

    runtimes = js_runtimes if js_runtimes is not None else resolve_js_runtimes()
    if runtimes:
        opts["js_runtimes"] = runtimes
    return opts


def build_ytdlp_audio_options(
    out_dir: str | os.PathLike[str],
    *,
    js_runtimes: dict[str, Any] | None = None,
    cookies_file: str | None = None,
    log_cb: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Return yt-dlp options for an audio-only download.

    Same policy as ``build_ytdlp_options`` (cookies, outtmpl, restrictfilenames,
    js_runtimes, extractor args) but it asks for ``bestaudio/best`` and drops the
    ``merge_output_format`` remux so yt-dlp keeps bestaudio's native container
    (.m4a/.webm/.opus) instead of wrapping it in mp4.
    """
    opts = build_ytdlp_options(out_dir, js_runtimes=js_runtimes,
                               cookies_file=cookies_file, log_cb=log_cb)
    opts["format"] = "bestaudio/best"
    opts.pop("merge_output_format", None)
    return opts


# Containers yt-dlp commonly writes for an audio-only download.
_AUDIO_DOWNLOAD_EXTENSIONS = (
    ".m4a", ".webm", ".opus", ".mp3", ".ogg", ".oga", ".wav", ".aac",
)


def resolve_downloaded_filename(
    prepared_filename: str | os.PathLike[str],
    *,
    extensions: tuple[str, ...] = (".mp4", ".mkv", ".webm"),
) -> str:
    """Return the final file path after yt-dlp merge/output extension changes.

    ``extensions`` lists the containers to probe when the prepared name does not
    exist (the merge/remux changed it); audio-only downloads pass audio ones.
    """
    filename = str(prepared_filename)
    if os.path.exists(filename):
        return filename

    stem = os.path.splitext(filename)[0]
    for ext in extensions:
        candidate = stem + ext
        if os.path.exists(candidate):
            return candidate

    raise RuntimeError(f"Download completed but file not found: {filename}")


def download_url(
    url: str,
    out_dir: str | os.PathLike[str],
    *,
    ytdlp_cls: Callable[[dict[str, Any]], _YoutubeDLLike] | None = None,
    log_cb: Callable[[str], None] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    cancel_check: Callable[[], None] | None = None,
) -> str:
    """Download one URL with yt-dlp and return the final media path.

    ``ytdlp_cls`` and ``sleep`` are injectable so tests can exercise the
    contract without importing yt-dlp, touching the network or waiting.
    ``cancel_check`` runs on every yt-dlp progress update: raising there
    (the GUI Stop button) interrupts the download.
    """
    if ytdlp_cls is None:
        import yt_dlp

        ytdlp_cls = yt_dlp.YoutubeDL

    from videotranslator.js_runtime import ensure_js_runtime

    # Lazy: make sure yt-dlp has a JS runtime (auto-install deno if none).
    js_runtimes = ensure_js_runtime(log_cb=log_cb)
    opts = build_ytdlp_options(out_dir, js_runtimes=js_runtimes, log_cb=log_cb)
    if cancel_check is not None:
        cancel_check()
        opts["progress_hooks"] = [lambda _status: cancel_check()]

    def action(ydl: _YoutubeDLLike) -> str:
        info = ydl.extract_info(url, download=True)
        return resolve_downloaded_filename(ydl.prepare_filename(info))

    filename = _run_ytdlp(ytdlp_cls, opts, action, log_cb, sleep)
    if log_cb is not None:
        log_cb(f"[+] Downloaded: {filename}")
    return filename


def download_audio_url(
    url: str,
    out_dir: str | os.PathLike[str],
    *,
    ytdlp_cls: Callable[[dict[str, Any]], _YoutubeDLLike] | None = None,
    log_cb: Callable[[str], None] | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> str:
    """Download one URL audio-only with yt-dlp and return the final media path.

    Mirrors ``download_url`` (same JS-runtime setup and error advice) but uses
    the bestaudio options and probes audio containers to find the saved file.
    ``ytdlp_cls`` and ``sleep`` are injectable so tests exercise the contract
    without yt-dlp, the network or waiting.
    """
    if ytdlp_cls is None:
        import yt_dlp

        ytdlp_cls = yt_dlp.YoutubeDL

    from videotranslator.js_runtime import ensure_js_runtime

    js_runtimes = ensure_js_runtime(log_cb=log_cb)
    opts = build_ytdlp_audio_options(out_dir, js_runtimes=js_runtimes, log_cb=log_cb)
    # The GUI Stop button; never set outside a GUI job.
    opts["progress_hooks"] = [lambda _status: raise_if_cancelled()]

    def action(ydl: _YoutubeDLLike) -> str:
        info = ydl.extract_info(url, download=True)
        return resolve_downloaded_filename(
            ydl.prepare_filename(info),
            extensions=_AUDIO_DOWNLOAD_EXTENSIONS,
        )

    filename = _run_ytdlp(ytdlp_cls, opts, action, log_cb, sleep)
    if log_cb is not None:
        log_cb(f"[+] Downloaded audio: {filename}")
    return filename


def _pick_stream_url(info: dict[str, Any], max_height: int) -> str | None:
    """Best progressive (audio+video) stream URL in ``info``, or None.

    Prefers the format yt-dlp already selected; otherwise scans every format for
    the tallest muxed one at or below ``max_height`` so both mpv (video+audio)
    and PyAV (audio) read a single stream. For yt-dlp the string "none" is a
    track known to be missing, while None or no key at all is an unknown codec
    (the generic extractor on a direct media link).
    """
    def known_muxed(fmt: dict[str, Any]) -> bool:
        return all((fmt.get(key) or "none") != "none" for key in ("acodec", "vcodec"))

    def maybe_muxed(fmt: dict[str, Any]) -> bool:
        return "none" not in (fmt.get("acodec"), fmt.get("vcodec"))

    def tallest(accept: Callable[[dict[str, Any]], bool]) -> str | None:
        fits = [fmt for fmt in info.get("formats") or []
                if fmt.get("url") and accept(fmt) and (fmt.get("height") or 0) <= max_height]
        return max(fits, key=lambda fmt: fmt.get("height") or 0)["url"] if fits else None

    top = info.get("url")
    if top and known_muxed(info):
        return top
    url = tallest(known_muxed)
    if url:
        return url
    # No format known to be muxed. Fall back to the top-level URL only when it is
    # not known to be video-only: a direct media link carries no codec metadata and
    # must still pass, but a known video-only stream would play muted and make
    # the live audio decoder fail with a cryptic IndexError, so reject it and let
    # resolve_stream_url raise a clear "no playable stream" message.
    if top and (info.get("acodec") != "none" or info.get("vcodec") == "none"):
        return top
    return tallest(maybe_muxed)


# yt-dlp player clients for the LIVE resolver only (downloads keep "default").
# Evidence 2026-11-06, live format filter, bgutil provider running, 4 VODs: with
# ["default", "tv", "android_vr"] the only muxed format is the TVHTML5
# progressive itag 18, which YouTube now answers with HTTP 403 in waves (403 on
# the real video f2m3YaBw4oQ and on dQw4w9WgXcQ). This list brings back the ios
# client, whose muxed HLS formats (91-96, 300/301 via manifest.googlevideo.com)
# answered 206 on all four videos. The PR #1 "default" list stays for downloads,
# which use web + DASH and benefit from the bgutil WebPO token.
# "default" (2026-12-22): without a PO token the clients above can leave only an
# itag 18 that always answers 403; yt-dlp's own choice still serves separate
# video and audio streams that answer 206 (see _split_stream).
LIVE_PLAYER_CLIENTS: tuple[str, ...] = (
    "tv", "android_vr", "web_embedded", "web", "ios", "android", "default")

_PROBE_TIMEOUT_S = 8.0
_HLS_MAGIC = b"#EXTM3U"


def _is_refused(url: str) -> bool:
    """True when the server definitely refuses ``url`` (HTTP 403 or 410).

    Asks as the live decoder does (FFmpeg's identity, not yt-dlp's http_headers,
    which neither PyAV nor mpv receive) and through the system proxies. An HLS
    playlist can answer 200 while its segments answer 403, so it is followed
    down to its first segment. Anything else (405, 416, a timeout) is no proof.
    """
    try:
        for _hop in range(3):           # master playlist, media playlist, segment
            request = urllib.request.Request(
                url, headers={"User-Agent": "Lavf/61.7.100", "Range": "bytes=0-"})
            with urllib.request.urlopen(request, timeout=_PROBE_TIMEOUT_S) as reply:
                if reply.read(len(_HLS_MAGIC)) != _HLS_MAGIC:
                    return False
                lines = reply.read(65536).decode("utf-8", "replace").splitlines()
            url = urllib.parse.urljoin(
                url, next(line.strip() for line in lines[1:]
                          if line.strip() and not line.startswith("#")))
    except urllib.error.HTTPError as exc:
        exc.close()
        return exc.code in (403, 410)
    except Exception:                   # noqa: BLE001 - the player will tell
        pass
    return False


def _split_stream(info: dict[str, Any], max_height: int) -> tuple[str, str] | None:
    """The best video-only and audio-only URLs, or None. H.264 first at equal
    height (the lightest to decode), then a plain file before HLS."""
    formats = [fmt for fmt in info.get("formats") or [] if fmt.get("url")]
    video = [fmt for fmt in formats if fmt.get("acodec") == "none"
             and (fmt.get("vcodec") or "none") != "none"
             and (fmt.get("height") or 0) <= max_height]
    # YouTube's HLS audio comes without a codec name.
    audio = [fmt for fmt in formats if fmt.get("vcodec") == "none"
             and fmt.get("acodec") != "none"]
    if not video or not audio:
        return None
    # Reversed: yt-dlp sorts them worst to best, and max keeps the first of equals.
    best = max(reversed(video), key=lambda fmt: (
        fmt.get("height") or 0, str(fmt["vcodec"]).startswith("avc1"),
        not str(fmt.get("protocol")).startswith("m3u8")))
    # The original language before any dub; -1 is yt-dlp's "nothing to prefer".
    sound = max(reversed(audio), key=lambda fmt: (
        -1 if fmt.get("language_preference") is None else fmt["language_preference"]))
    return best["url"], sound["url"]


def _joined_for_mpv(*urls: str) -> str:
    """One mpv address (EDL) that plays separate streams together, as mpv's own
    ytdl hook does. The lengths are bytes."""
    return "edl://" + ";".join(
        f"!new_stream;!no_clip;!no_chapters;%{len(url.encode())}%{url}" for url in urls)


def audio_address(source: str) -> str:
    """What the live decoder opens for a player address: only mpv reads the
    joined ones, whose last stream is the audio (see _joined_for_mpv)."""
    if not source.startswith("edl://"):
        return source
    return source.rpartition("!no_chapters;%")[2].partition("%")[2]


def _youtube_streams(info: dict[str, Any], picked: str | None, max_height: int,
                     log_cb: Callable[[str], None] | None) -> str:
    """The player address of the first streams YouTube really serves:
    ``picked``, the other muxed formats, then separate video and audio."""
    muxed = [fmt["url"] for fmt in reversed(info.get("formats") or [])
             if fmt.get("url") and (fmt.get("height") or 0) <= max_height
             and all((fmt.get(key) or "none") != "none" for key in ("acodec", "vcodec"))]
    choices = [(url,) for url in dict.fromkeys(([picked] if picked else []) + muxed)]
    split = _split_stream(info, max_height)
    if split:
        choices.append(split)
    if not choices:
        raise RuntimeError("no playable stream found for this URL")
    for urls in choices:
        if not any(_is_refused(url) for url in urls):
            return urls[0] if len(urls) == 1 else _joined_for_mpv(*urls)
        if log_cb is not None and urls is choices[0] and len(choices) > 1:
            log_cb("[!] YouTube refused the stream of this video (HTTP 403): trying another...")
    # Worded like yt-dlp's own refusal: _run_ytdlp retries from a new extraction.
    raise RuntimeError("Unable to download video data: HTTP Error 403: YouTube refused "
                       "every stream of this video")


def resolve_stream_url(
    url: str,
    *,
    ytdlp_cls: Callable[[dict[str, Any]], _YoutubeDLLike] | None = None,
    log_cb: Callable[[str], None] | None = None,
    max_height: int = 720,
    sleep: Callable[[float], None] = time.sleep,
) -> tuple[str, str]:
    """Resolve a video URL to a direct progressive stream URL (design 4.7, P6 VOD).

    Returns ``(stream_url, title)``. Picks a single muxed format so the player
    and the live decoder can both open one URL and stream progressively; for
    YouTube it can also be separate streams joined for mpv, whose audio the
    decoder opens alone (``audio_address``). A true live broadcast (a growing
    stream) is out of scope here. ``ytdlp_cls`` and ``sleep`` are injectable so
    tests exercise the contract without yt-dlp, the network or waiting.
    """
    if ytdlp_cls is None:
        import yt_dlp

        ytdlp_cls = yt_dlp.YoutubeDL

    from videotranslator.js_runtime import ensure_js_runtime

    js_runtimes = ensure_js_runtime(log_cb=log_cb)
    opts = build_ytdlp_options(".", js_runtimes=js_runtimes, log_cb=log_cb)
    del opts["outtmpl"]                  # nothing is downloaded: no partial files to clear
    opts["extractor_args"]["youtube"]["player_client"] = list(LIVE_PLAYER_CLIENTS)
    # Muxed HLS first (evidence 2026-11-06, bgutil running, 4 VODs: the ios
    # client's HLS formats answered 206 every time, the TVHTML5 / ANDROID_VR
    # progressive itag 18 answered 403 in waves). At equal height "best" could
    # still pick the progressive one (240p video), hence the explicit
    # preference; the old selectors stay as fallbacks for sources without HLS.
    opts["format"] = (
        f"best[acodec!=none][vcodec!=none][protocol^=m3u8][height<={max_height}]"
        f"/best[acodec!=none][vcodec!=none][height<={max_height}]"
        "/best[acodec!=none][vcodec!=none]/best/bestvideo+bestaudio"
    )

    def action(ydl: _YoutubeDLLike) -> tuple[str, str]:
        info = ydl.extract_info(url, download=False)
        if info.get("entries"):
            entries = [e for e in info["entries"] if e]
            if not entries:
                raise RuntimeError("the URL resolved to an empty playlist")
            info = entries[0]
        title = info.get("title") or url
        picked = _pick_stream_url(info, max_height)
        # Only YouTube is asked first: it is the site that hands out dead links.
        if str(info.get("extractor_key") or "").startswith("Youtube"):
            return _youtube_streams(info, picked, max_height, log_cb), title
        if not picked:
            raise RuntimeError("no playable progressive stream found for this URL")
        return picked, title

    stream_url, title = _run_ytdlp(ytdlp_cls, opts, action, log_cb, sleep)
    if log_cb is not None:
        log_cb(f"[+] Live source resolved: {title}")
    return stream_url, title


def is_probable_url(value: str) -> bool:
    """Small URL classifier used by future CLI/GUI input handling."""
    text = (value or "").strip().lower()
    return text.startswith(("http://", "https://"))


def normalize_input_path(value: str | os.PathLike[str]) -> str:
    """Expand a local input path without requiring it to exist."""
    return str(Path(value).expanduser())
