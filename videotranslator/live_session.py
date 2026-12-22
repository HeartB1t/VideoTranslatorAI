"""Live session controller (design 4.1-4.15). Part 1: config, status, factories
and the session-lock helpers.

The session wires the already-built pure modules (live_segment, live_asr,
live_translate, live_scheduler, live_sync, live_health, live_tts) with heavy
components injected through :class:`LiveFactories`, so the orchestration runs
against fakes with no ML / mpv / audio / network. This file holds the pure and
lock-only pieces; the threaded ``LiveSession`` orchestrator is added on top.

Status/warning/error codes stored here are the SHORT codes (``"busy"``,
``"need_source_lang"``, ``"rate_limited"``); the GUI maps them to i18n keys via
``live_health.STATUS_KEYS/WARN_KEYS/ERROR_KEYS``. No ``live_*`` UI-key literal
ever appears in this module.
"""

from __future__ import annotations

import contextlib
import json
import math
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .live_health import LIVE_STATES, WARN_KEYS, CircuitBreaker
from .platforms import pid_alive, process_start_token
from .player_settings import LiveSettings

_LOCK_NAME = "session.lock"


@dataclass(frozen=True)
class LiveConfig:
    """Immutable options for one live session.

    ``engine_opts`` (which carries the DeepL key) and ``tts_opts`` (the
    ElevenLabs key) are excluded from ``repr`` so a traceback or a log line
    never leaks a key ([CC] G25). ``tts_opts`` is kept apart because the
    translators receive every ``engine_opts`` entry.
    """

    source: str
    source_kind: str            # "file" | "url"
    start_at: float
    lang_source: str
    lang_target: str
    voice: str
    engine: str
    settings: LiveSettings
    session_dir: Path
    device_policy: str = "auto"   # "auto" | "cpu"
    hotwords: list[str] | None = None
    engine_opts: dict = field(default_factory=dict, repr=False)
    tts_opts: dict = field(default_factory=dict, repr=False)

    @property
    def tts_name(self) -> str:
        """The live voice service, for warnings and logs."""
        return "ElevenLabs" if self.tts_opts.get("engine") == "elevenlabs" else "edge-tts"


@dataclass
class LiveStatus:
    """4 Hz snapshot the GUI pulls (design 4.11 step 5). Mutable; the session
    hands out copies under a lock."""

    state: str = "starting"
    lag_s: float | None = None
    target_delay_s: float | None = None
    device: str = "cpu"
    engine: str = "marian"
    startup_ready: bool = False
    voiced: int = 0
    dropped: int = 0          # captions and voice lines together (legacy total)
    voice_dropped: int = 0    # voice lines lost only (the "said / lost" counter)
    dub_on: bool = False
    skipped_s: float = 0.0
    status_params: dict = field(default_factory=dict)  # extra {s}/{total}/{n}
    warning_key: str | None = None
    warning_params: dict = field(default_factory=dict)
    warning_action: str | None = None
    error_key: str | None = None
    error_params: dict = field(default_factory=dict)


@dataclass(frozen=True)
class LiveFactories:
    """Callables that build the heavy components; tests pass fakes.

    For a FILE session only ``decoder, vad, whisper, translator, tts, clock`` are
    used; ``resolve, ingest, store`` belong to the URL path (P6).
    """

    decoder: Callable[..., Any]
    vad: Callable[..., Any]
    whisper: Callable[..., Any]
    translator: Callable[..., Any]
    tts: Callable[..., Any]
    clock: Callable[[], float] = time.monotonic
    resolve: Callable[..., Any] | None = None
    ingest: Callable[..., Any] | None = None
    store: Callable[..., Any] | None = None
    timeouts: Any | None = None


def _voice_breaker() -> CircuitBreaker:
    """The breaker of a TTS: one probe every 15-30 s is gentle enough, and the
    voice comes back soon after a long outage."""
    return CircuitBreaker(cooldown_s=15.0, max_cooldown_s=30.0)


def build_live_factories(cfg: LiveConfig,
                         *, log: Callable[[str], None] = lambda _m: None) -> LiveFactories:
    """Assemble the real heavy components for a live FILE session (design 4.7-4.9).

    Lazily imports PyAV / faster-Whisper / MarianMT so a machine without them
    still loads the module; the callables build one component each when the
    producer threads start. The online engines (google/deepl/ollama) are not
    wired yet, so ``translator`` currently supports MarianMT (offline, with a
    Hub check so an uncached pair can still be downloaded); another engine
    raises :class:`LiveTranslateError`, which the session surfaces as an error.
    """

    def make_decoder(source, **kw):
        from .live_asr import AudioDecoder
        return AudioDecoder(source, **kw)

    def make_vad():
        from .live_asr import StreamingVad
        return StreamingVad()

    def make_whisper(**kw):
        from .live_asr import PersistentWhisper
        return PersistentWhisper(log=log, **kw)

    def make_translator_for(engine):
        from .live_translate import _default_is_cached, default_hub_has, make_translator
        if engine == "marian":
            return make_translator("marian", is_cached=_default_is_cached,
                                   hub_has=default_hub_has)
        if engine == "ollama":
            return make_translator(
                "ollama", sync_mode=cfg.settings.sync_mode,
                api_url=cfg.engine_opts.get("ollama_url", "http://localhost:11434"),
                model=cfg.engine_opts.get("ollama_model", "qwen3:8b"))
        return make_translator(engine, **cfg.engine_opts)

    def make_synth(*, out_dir, breaker, thread_factory, clock):
        from .live_tts import EdgeClipSynth
        av_module = None
        try:                                # optional: measure leading silence for skip_s
            import av as av_module          # noqa: F811
        except Exception:
            av_module = None

        def make_edge():
            return EdgeClipSynth(
                cfg.voice, out_dir, breaker=breaker if not opts else _voice_breaker(),
                av_module=av_module, thread_factory=thread_factory, clock=clock)

        opts = cfg.tts_opts if cfg.tts_opts.get("engine") == "elevenlabs" else {}
        if not opts:
            return make_edge()
        from .elevenlabs_tts import ElevenLabsClipSynth, FallbackClipSynth
        primary = ElevenLabsClipSynth(
            opts.get("api_key", ""), opts.get("voice_id", ""), opts.get("model_id", ""),
            out_dir, breaker=breaker, language=cfg.lang_target, av_module=av_module,
            clock=clock, thread_factory=thread_factory, log=log)
        if not opts.get("fallback", True):
            return primary

        def on_switch(reason):
            log(f"live: ElevenLabs unavailable ({reason}); the voice continues with "
                f"Edge-TTS for this session")
        return FallbackClipSynth(primary, make_edge, on_switch=on_switch)

    return LiveFactories(
        decoder=make_decoder, vad=make_vad, whisper=make_whisper,
        translator=make_translator_for, tts=make_synth,
        clock=time.monotonic)


def build_live_config(values: dict, *, settings: LiveSettings, cache_dir: Path,
                      now: float) -> LiveConfig:
    """Assemble a :class:`LiveConfig` from GUI values. Pure.

    ``now`` is passed in (scripts/tests provide it) so the session directory name
    is deterministic. The DeepL key travels only in ``engine_opts``.
    """
    session_dir = Path(cache_dir) / f"session-{int(now * 1000)}"
    engine_opts = {}
    if values.get("deepl_key"):
        engine_opts["deepl_key"] = values["deepl_key"]
    if values.get("ollama_url"):
        engine_opts["ollama_url"] = values["ollama_url"]
    if values.get("ollama_model"):
        engine_opts["ollama_model"] = values["ollama_model"]
    return LiveConfig(
        source=values["source"],
        source_kind=values.get("source_kind", "file"),
        start_at=float(values.get("start_at", 0.0)),
        lang_source=values.get("lang_source", "auto"),
        lang_target=values["lang_target"],
        voice=values.get("voice", ""),
        engine=values.get("engine", settings.engine),
        settings=settings,
        session_dir=session_dir,
        device_policy=values.get("device_policy", "auto"),
        hotwords=values.get("hotwords") or None,
        engine_opts=engine_opts,
        tts_opts=dict(values.get("tts_opts") or {}),
    )


def write_session_lock(path: Path, *, pid: int, start_token: str | None) -> None:
    """Write ``session.lock`` with the owner pid and its start token."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"pid": pid, "token": start_token}), encoding="utf-8")


def read_session_lock(path: Path) -> tuple[int, str | None] | None:
    """Return ``(pid, token)`` from a lock file, or None if missing/unreadable."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return int(data["pid"]), data.get("token")
    except (OSError, ValueError, KeyError, TypeError):
        return None


def default_owner_alive(pid: int, token: str | None) -> bool:
    """A live pid whose start token still matches (protects a second instance)."""
    return pid_alive(pid) and process_start_token(pid) == token


def cleanup_stale_sessions(root: Path, *, owner_alive: Callable[[int, str | None], bool]
                           = default_owner_alive, now: float, max_age_h: float = 24.0,
                           remover: Callable[[str], None] = shutil.rmtree) -> list[Path]:
    """Remove dead session directories under ``root`` (design 4.15, [CC] G12).

    A directory with a lock whose owner is alive is never touched. A dead or
    recycled owner (token mismatch) is removed. When the lock is missing or
    unreadable, the directory is removed only if older than ``max_age_h``.
    """
    root = Path(root)
    removed: list[Path] = []
    if not root.exists():
        return removed
    for entry in sorted(root.iterdir()):
        if not entry.is_dir():
            continue
        lock = read_session_lock(entry / _LOCK_NAME)
        if lock is not None:
            pid, token = lock
            if owner_alive(pid, token):
                continue
            drop = True
        else:
            try:
                age_h = (now - entry.stat().st_mtime) / 3600.0
            except OSError:
                continue
            drop = age_h > max_age_h
        if drop:
            try:
                remover(str(entry))
                removed.append(entry)
            except OSError:
                pass
    return removed


def _assert_state(state: str) -> str:
    """Guard used by the orchestrator: every published state is a known one."""
    if state not in LIVE_STATES:
        raise ValueError(f"unknown live state: {state!r}")
    return state


# --- Threaded orchestrator (design 4.11 live-sched). ------------------------
# Part 2: the scheduler loop that turns translated segments into caption/clip
# actions on the injected backend, paces a file, publishes a 4 Hz status and
# tears down cleanly. The decode/ASR/MT producer threads are wired on top; here
# the loop consumes `sched_in` (translated LiveSegments), so it is unit-testable
# by feeding that queue and calling `_tick_once` with no threads and a fake clock.

import os
import queue
import threading
from collections import deque

# Sentences waiting for a paused online engine (as many as the scheduler keeps).
_MAX_HELD = 2000
# A held sentence is due (shown in the original) this close to its start.
_HELD_DUE_S = 0.5
# How long the delayed-mode picture may wait for a paused online engine in one
# pause episode (about two breaker probes at the default 30 s doubling
# cooldown): only a quota pauses the breaker for good, so it bounds the frozen
# picture when the engine never recovers (a revoked key, no network, a crashed
# Ollama). Past it a held sentence is shown in the original once the picture
# needs it; the ones further ahead still wait for the engine.
_MAX_HOLD_S = 120.0


@dataclass(frozen=True)
class _PipelineEnd:
    gen: int


@dataclass(frozen=True)
class _PipelineSilence:
    gen: int
    end: float
    start: float = 0.0           # where this silence began
    leading: bool = False        # it began where decoding started (no speech yet)


# A leading silence releases the startup hold only when it is this long (an
# intro without speech): a short pause before the first sentence must wait for
# that sentence, or the picture starts and the first line arrives late.
_STARTUP_SILENCE_S = 6.0
# Once 2 s of silence are seen, the decoder reports it again every second while
# it lasts, so a long leading silence can reach _STARTUP_SILENCE_S.
_SILENCE_REPORT_S = 1.0

from .live_scheduler import (
    ClearSubtitle, ClipSpeed, Drop, DubScheduler, Duck, DuckEnvelope, FadeRamp,
    LiveSegment,
    PauseClip, PreloadClip, RequestTts, ResumeClip, ShowSubtitle, StartClip, StopClip,
)
from .live_sync import FilePacer, derive_live_timing
from .live_translate import TIMEOUTS_S, LiveTranslateError
from .live_tts import LiveTtsUnavailable


class LiveSession:
    """Owns the live worker threads and the orchestration state (design 4.1)."""

    def __init__(self, cfg: LiveConfig, *, video: Any, clock_view: Any,
                 factories: LiveFactories, voice: Any = None,
                 voice_pending: bool = False,
                 thread_factory: Callable[..., Any] = threading.Thread,
                 log: Callable[[str], None] = lambda _m: None,
                 device: str = "cpu", tick_interval: float = 0.02) -> None:
        self._cfg = cfg
        self._video = video
        # The voice backend may arrive after start (the GUI builds the second mpv
        # on a worker): voice_pending means "coming, do not warn"; attach_voice()
        # delivers it and voice_unavailable() reports a failed build. _voice is
        # only written on the scheduler thread once the session runs.
        self._voice = voice
        self._voice_pending = bool(voice_pending)
        self._dub_wanted = bool(cfg.settings.dub_enabled)
        self._clock_view = clock_view
        self._factories = factories
        self._thread_factory = thread_factory
        self._log = log
        self._engine_requested: str | None = None   # set_engine, read by the MT loop
        self._clock = factories.clock
        self._tick_interval = tick_interval

        s = cfg.settings
        # Follows set_sync_mode during the session (cfg.settings stays frozen),
        # so _timeout_key reflects the current mode, not only the initial one.
        self._sync_mode = s.sync_mode
        self._timing = derive_live_timing(
            s.delay_s if s.delay_s is not None else (s.file_ahead_s or 8.0),
            mode=s.sync_mode, device=device, engine=cfg.engine, dub=s.dub_enabled)
        from .live_tts import (VOICE_LEAD_INITIAL_S, EdgeDurationModel, LeadCalibrator,
                               choose_rate)
        # Voice lead learned from the first clips (design 4.11): requested
        # unpause -> first voice time-pos past the skipped leading silence.
        self._lead_cal = LeadCalibrator(VOICE_LEAD_INITIAL_S)
        self._lead_start_mono: float | None = None
        self._preload_skip = 0.0
        from .timing import estimate_tts_duration_s
        from .tts_text_sanitizer import sanitize_for_tts
        # Speed the TTS to fit the slot (was hard +0%: long translations overran
        # and dropped the next clip) and use the user's duck level (was fixed 0.3).
        self._dur_model = EdgeDurationModel(cfg.lang_target,
                                            seed_estimate=estimate_tts_duration_s)
        self._scheduler = DubScheduler(
            mode=s.sync_mode, overhang_s=0.6, merge_gap_s=0.6,
            dub=s.dub_enabled, subs=s.subs_enabled, duck_gain=s.duck_level,
            rate_for=lambda text, slot: choose_rate(sanitize_for_tts(text), slot,
                                                    self._dur_model))
        self._pacer = FilePacer(mode=s.sync_mode, min_ahead_s=self._timing.min_ahead_s,
                                resume_ahead_s=self._timing.resume_ahead_s)
        from .live_sync import AutoDelay
        self._auto_delay = AutoDelay() if s.delay_auto else None
        self._last_seek_mono: float | None = None

        from .live_asr import HallucinationFilter, LanguageLock
        from .live_segment import SentenceAssembler, UtteranceSegmenter
        self._segmenter = UtteranceSegmenter(max_len_s=self._timing.umax_s)
        self._segmenter.reset(0)
        self._assembler = SentenceAssembler(hold_s=self._timing.hold_s)
        self._langlock = LanguageLock(cfg.lang_source)
        self._hallucination = HallucinationFilter()
        self._device = device

        self._utt_q: queue.Queue = queue.Queue(maxsize=8)
        self._mt_q: queue.Queue = queue.Queue(maxsize=64)
        self._sched_in: queue.Queue = queue.Queue(maxsize=256)
        self._control: queue.Queue = queue.Queue()
        self._decode_cancel = threading.Event()
        self._decode_lock = threading.Lock()
        self._decode_request = (0, cfg.start_at, self._decode_cancel)
        self._decode_wake = threading.Event()
        self._seg_id = 0
        self._seg_id_lock = threading.Lock()
        self._stop = threading.Event()
        self._threads: list[Any] = []
        self._gen = 0
        self._self_paused = False
        self._startup_hold = False
        self._asr_ready = threading.Event()
        self._translator_ready = threading.Event()
        self._startup_silence_ready = threading.Event()
        self._user_paused = False
        self._source_done = False
        self._auto_stopped = False
        # End-of-source drain: only at the TRUE end of the media (mpv reports
        # eof-reached) the wall-clock drain kicks in. A user pause or the pacer
        # pause also freezes the clock, but those are not EOF and must not stop
        # the session (see _drain_now). _media_eof is refreshed from the player
        # each tick; without a bridge (tests) it stays as set.
        self._media_eof = False
        self._last_media_now: float | None = None
        self._drain_anchor_mono: float | None = None
        self._drain_anchor_media = 0.0
        # The user's last seek as (monotonic stamp, clock epoch), recorded before
        # the seek reaches mpv (notify_user_seek); (-inf, -1): none yet. Until mpv
        # has run that seek, its eof-reached still reports the position before
        # it, so such a marker is stale (_tick_once).
        self._eof_seek_mark: tuple[float, int] = (-math.inf, -1)
        self._last_pacer_mono = -1e9
        self._last_status_mono = -1e9
        self._overlay: str | None = None

        # Dub/voice state (design 4.11). The voice backend and the TTS worker are
        # created lazily on start(); the scheduler drives them through _execute.
        self._synth: Any = None
        self._tts_outage = False        # failed voice lines are waiting to be asked again
        self._voice_state = "idle"          # idle | preloaded | playing | fading
        self._voice_fade: FadeRamp | None = None   # StopClip(fade_s) in progress
        self._bridge = getattr(video, "bridge", None)
        self._last_eof_count = 0
        self._voice_fail = 0
        self._duck_env = DuckEnvelope(ramp_s=0.2)
        self._duck_applied = 1.0
        self._mix_version = -1

        self._status_lock = threading.Lock()
        self._status = LiveStatus(
            state="starting", engine=cfg.engine, device=device,
            target_delay_s=self._timing_delay())

    # -- public control surface (setters only enqueue) ----------------------

    def start(self, *, startup_hold: bool = False) -> None:
        self._startup_hold = bool(startup_hold)
        self._self_paused = self._startup_hold
        if self._startup_hold:
            rt = getattr(self._video, "rt", None)
            if rt is not None:
                rt.set_pause(True)
        self._cfg.session_dir.mkdir(parents=True, exist_ok=True)
        pid = os.getpid()
        write_session_lock(self._cfg.session_dir / _LOCK_NAME, pid=pid,
                           start_token=process_start_token(pid))
        self._start_dub()
        # The voice backend lives for the whole app run and the bridge keeps the
        # last session's end marker; snapshot it so a stale marker does not close
        # this session's first clip after one tick.
        if self._bridge is not None:
            marker = self._bridge.extra("voice-eof")
            self._last_eof_count = marker[0][0] if marker else 0
        self._set_state("loading_models")
        targets = [("live-sched", self._sched_loop)]
        # A file OR a resolved VOD stream URL is decoded the same way: PyAV opens
        # a local path or an HTTP URL. (A growing live broadcast, P6, would need a
        # dedicated ingest instead.)
        if self._cfg.source_kind in ("file", "url"):
            targets = [("live-decode", self._decode_loop),
                       ("live-asr", self._asr_loop),
                       ("live-mt", self._mt_loop),
                       ("live-sched", self._sched_loop)]
        for name, fn in targets:
            thread = self._thread_factory(target=fn, name=name, daemon=True)
            self._threads.append(thread)
            thread.start()

    def _start_dub(self) -> None:
        """Start the TTS worker for the dub on start(), degrading if it is absent.

        If the voice backend or edge-tts is missing, the dub is turned off for the
        session and subtitles keep working (design row 21).
        """
        if not self._dub_wanted:
            return
        if self._voice is None:
            if self._voice_pending:
                # The voice backend is still being built: keep the dub off quietly
                # (no requests nobody can play, no warning) until attach_voice().
                self._execute(self._scheduler.set_dub(False))
                return
            # Dub was requested but no voice backend was provided (libmpv failed
            # to build a second instance): turn the dub off so the scheduler stops
            # requesting clips, which would otherwise stall the pacer forever.
            self._disable_dub("tts_unavailable")
            return
        self._ensure_synth()

    def _ensure_synth(self) -> bool:
        """Create, start and register the TTS worker; return True on success."""
        if self._synth is not None:
            return True
        if self._voice is None:
            return False
        try:
            synth = self._factories.tts(
                out_dir=self._cfg.session_dir / "clips",
                breaker=_voice_breaker(),
                thread_factory=self._thread_factory, clock=self._clock)
            if synth is None:
                self._disable_dub(None)
                return False
            synth.start()
        except LiveTtsUnavailable:
            self._disable_dub("tts_unavailable")
            return False
        except Exception as exc:            # noqa: BLE001 - never block the session
            self._log(f"live: TTS worker unavailable ({exc}); dub off")
            self._disable_dub(None)
            return False
        self._synth = synth
        # The worker is up: a prior "voice unavailable" banner (set when the dub
        # was auto-disabled) no longer holds, even if only held clips get dubbed
        # next. Clear it now instead of waiting for a fresh clip to succeed.
        self._clear_dub_warning()
        # The scheduler now owns the video volume so the Tk mixer defers to the duck.
        mixer = getattr(self._video, "mixer", None)
        if mixer is not None:
            try:
                mixer.set_owner("sched")
            except Exception:
                pass
        return True

    def _disable_dub(self, warn_code: str | None) -> None:
        # Keep the worker: set_dub(False) stops new RequestTts, join() stops the
        # thread. Nulling it here would leak the live-tts thread and event loop on
        # every runtime dub toggle (review finding 7).
        self._execute(self._scheduler.set_dub(False))
        if warn_code is not None:
            self._set_warning(warn_code, self._cfg.tts_name)

    def request_stop(self) -> None:
        self._set_state("stopping")
        with self._decode_lock:
            self._decode_cancel.set()
        self._stop.set()
        self._decode_wake.set()

    def join(self, timeout_s: float) -> bool:
        deadline = self._clock() + timeout_s
        ok = True
        stuck = []
        if self._synth is not None:
            # Tell it to stop now: a slow thread below can use up the whole
            # timeout, and the TTS worker was then reported stuck for no reason.
            with contextlib.suppress(Exception):
                self._synth.stop(0.0)
        for thread in self._threads:
            remaining = max(0.0, deadline - self._clock())
            thread.join(remaining)
            if thread.is_alive():
                ok = False
                stuck.append(thread.name)
        if self._synth is not None:
            try:
                if not self._synth.stop(max(0.0, deadline - self._clock())):
                    ok = False
                    stuck.append("live-tts")
            except Exception:
                ok = False
        mixer = getattr(self._video, "mixer", None)
        if mixer is not None:
            try:
                mixer.set_owner("cmd")
                mixer.set_original_muted(False)
                # Re-assert the user volume through the command path now that the
                # scheduler no longer owns the mixer, so the player does not stay
                # at the ducked level after the session ends (review finding 5).
                self._video.apply_mix()
            except Exception:
                pass
        if stuck:
            # The state still goes to stopped so the GUI can start again, but a
            # thread that outlived the join (e.g. a model still in VRAM) is worth
            # flagging: a new session then briefly runs two of them (review S8).
            self._log(f"live: threads still alive after join: {', '.join(stuck)}")
        with self._status_lock:
            if self._status.state != "failed":
                self._status.state = "stopped"
        return ok

    def set_sync_mode(self, mode: str) -> None:
        self._control.put(("mode", mode))

    def set_delay(self, seconds: float) -> None:
        self._control.put(("delay", float(seconds)))

    def set_engine(self, engine: str) -> None:
        self._control.put(("engine", engine))

    def set_dub_enabled(self, on: bool) -> None:
        self._control.put(("dub", bool(on)))

    def attach_voice(self, voice: Any) -> None:
        """Hand over a voice backend built after start (applied on the sched thread)."""
        self._control.put(("voice_attach", voice))

    def voice_unavailable(self) -> None:
        """Report that the voice backend could not be built: dub off, with a warning."""
        self._control.put(("voice_failed", None))

    def set_subs_enabled(self, on: bool) -> None:
        self._control.put(("subs", bool(on)))

    def notify_user_seek(self, t: float) -> None:
        # Besides queueing, the seek is marked here, on the caller's thread: the
        # GUI calls this before it sends the seek to mpv, so every eof-reached
        # mpv reports for the new position has a later (on a coarse clock, an
        # equal) stamp, even one that lands before the scheduler drains this
        # command, and comes once mpv has restarted playback there, which the
        # GUI marks by bumping the clock epoch. An older marker, or one from
        # before that restart (mpv ran the seek late and reached the old end
        # first), still reports the position before the seek (_tick_once). One
        # tuple store keeps the pair consistent for the scheduler thread, and
        # the put below publishes it.
        self._eof_seek_mark = (self._clock(), getattr(self._clock_view, "epoch", 0))
        self._control.put(("seek", float(t)))

    def notify_user_pause(self, paused: bool) -> None:
        self._control.put(("pause", bool(paused)))

    def release_startup_hold(self) -> None:
        """Release the initial preparation pause without overriding user pause."""
        self._control.put(("startup_release", None))

    def toggle_user_pause(self) -> None:
        """Toggle user intent on the scheduler thread, independent of pacer pauses."""
        self._control.put(("pause_toggle", None))

    def set_original_muted(self, muted: bool) -> None:
        self._control.put(("original_mute", bool(muted)))

    def submit_segment(self, seg: LiveSegment) -> None:
        """Producer entry point (the MT thread; tests call it directly)."""
        try:
            self._sched_in.put_nowait(seg)
        except queue.Full:
            pass

    def status(self) -> LiveStatus:
        with self._status_lock:
            st = self._status
            return LiveStatus(
                state=st.state, lag_s=st.lag_s, target_delay_s=st.target_delay_s,
                device=st.device, engine=st.engine, voiced=st.voiced, dropped=st.dropped,
                voice_dropped=st.voice_dropped, dub_on=st.dub_on,
                startup_ready=st.startup_ready,
                skipped_s=st.skipped_s, status_params=dict(st.status_params),
                warning_key=st.warning_key, warning_params=dict(st.warning_params),
                warning_action=st.warning_action, error_key=st.error_key,
                error_params=dict(st.error_params))

    @property
    def startup_ready(self) -> bool:
        return (self._scheduler.startup_ready or self._startup_silence_ready.is_set()
                or self._source_done)

    # -- internals ----------------------------------------------------------

    def _timing_delay(self) -> float:
        """The delay in use: on files, the buffer rebuilt after a pause."""
        if self._cfg.source_kind == "file":
            return self._pacer.resume_ahead_s
        s = self._cfg.settings
        return s.delay_s if s.delay_s is not None else (s.file_ahead_s or 8.0)

    def _set_state(self, state: str) -> None:
        with self._status_lock:
            self._status.state = _assert_state(state)

    def _sched_loop(self) -> None:
        try:
            while not self._stop.is_set():
                self._tick_once(self._clock())
                self._stop.wait(self._tick_interval)
        except Exception as exc:            # noqa: BLE001 - surfaced as a live error
            self._fail("internal", str(exc))
        finally:
            self._teardown_outputs()

    def _teardown_outputs(self) -> None:
        """Clear the caption, stop any voice clip and un-duck when the loop ends.

        mpv's osd-overlay and the ducked volume persist across loadfile, so a
        stopped or failed session must not leave the last subtitle on screen, a
        clip still playing, or the original audio attenuated on the next video.
        Safe after the backend is terminated (rt calls become no-ops).
        """
        mixer = getattr(self._video, "mixer", None)
        if mixer is not None:
            mixer.set_original_muted(False)
        rt = getattr(self._video, "rt", None)
        if rt is not None:
            try:
                rt.set_overlay(None)
            except Exception:
                pass
            if self._duck_applied != 1.0 or mixer is not None:
                try:
                    rt.set_duck(1.0)
                except Exception:
                    pass
                self._duck_applied = 1.0
        if self._voice is not None and self._voice_state != "idle":
            try:
                self._voice.stop()
            except Exception:
                pass
            self._voice_state = "idle"
        if self._voice_fade is not None:
            # The voice player outlives the session: never leave it faded out.
            self._voice_fade = None
            try:
                self._restore_voice_volume()
            except Exception:
                pass
        self._overlay = None

    def _tick_once(self, mono: float) -> list[object]:
        self._drain_control(mono)
        self._drain_sched_in()
        self._drain_synth()
        real_now = self._clock_view.now(mono)
        epoch = getattr(self._clock_view, "epoch", 0)
        if self._bridge is not None:
            marker = self._bridge.latest("eof-reached")
            # After the user's last seek, a marker counts only once mpv has run
            # that seek: stamped no earlier than it AND after mpv restarted
            # playback since it (a later clock epoch). Before that its True
            # still reports the position before the seek (a stale one, or a
            # seek run late, after mpv reached the old end): it would run the
            # drain clock on from there with the clock invalid, expiring the
            # lines that on_seek just re-armed and stopping the session as the
            # user seeks back. A seek to the very end counts once mpv restarts.
            seek_stamp, seek_epoch = self._eof_seek_mark
            self._media_eof = bool(marker and marker[0] and marker[1] >= seek_stamp
                                   and epoch > seek_epoch)
        now = self._drain_now(real_now, mono)
        if mono - self._last_pacer_mono >= 1.0:
            self._last_pacer_mono = mono
            self._run_pacer(now)
        # The voice freezes whenever the picture is paused, by the user or by the
        # file pacer catching translation up.
        main_running = not (self._user_paused or self._self_paused)
        self._sync_voice_state()
        self._calibrate_lead()
        actions = self._scheduler.tick(now, mono, main_running=main_running,
                                       main_speed=1.0, voice_state=self._voice_state,
                                       clock_epoch=epoch,
                                       pacer_paused=(self._self_paused
                                                     and not self._user_paused
                                                     and not self._startup_hold))
        self._execute(actions)
        self._step_voice_fade()
        self._apply_duck(frozen=not main_running)
        if mono - self._last_status_mono >= 0.25:
            self._last_status_mono = mono
            self._publish_status(now)
            self._reassert_mixer()
        self._maybe_autostop(now)
        if real_now is not None:
            self._last_media_now = real_now
        return actions

    def _maybe_autostop(self, now: float | None) -> None:
        """Soft stop when a finite source is done and the picture is at its end.

        Requires BOTH signals: ``_source_done`` (the decoder reached EOF and the
        pipeline end reached the MT loop) AND ``_media_eof`` (the picture reached
        the last frame, mpv eof-reached). The source finishes early on a file (the
        decoder runs ahead of the picture), so ``_source_done`` alone must not stop
        while the video is still playing, whether it is mid-play past the last
        caption (a captionless tail) or paused. A live broadcast never sets
        ``_source_done``, so it is never stopped here. The producer queues must be
        empty, the voice device idle and the scheduler drained, so no queued
        caption or dubbed line is cut short. ``now`` here is the effective time
        from ``_drain_now``: at the true end the frozen (or None) media clock is
        replaced by a wall clock so the last caption window and the tail dub slot
        still elapse and never block the stop forever. The session ends the same
        clean way as the Stop button; the player is left on the final frame.
        """
        if (self._auto_stopped or not self._source_done or not self._media_eof
                or self._startup_hold):
            return
        if self._stop.is_set() or self._voice_state != "idle":
            return
        if not (self._utt_q.empty() and self._mt_q.empty()
                and self._sched_in.empty()):
            return
        if not self._scheduler.drained(now):
            return
        self._auto_stopped = True
        self._log("live: source finished and dubbing complete; ending session")
        self._set_state("ended")
        with self._decode_lock:
            self._decode_cancel.set()
        self._stop.set()
        self._decode_wake.set()

    def _drain_now(self, real_now: float | None, mono: float) -> float | None:
        """Effective media time for the tick once the source is finished.

        Before the source finishes, while the media clock still advances, or when
        the picture is only paused/seeking (not at EOF), use the real position and
        keep the wall clock disarmed: a pause or a seek must never let the drain
        run past the pending captions and stop the session. Only at the TRUE end
        of the media (``_media_eof``, from mpv eof-reached) with the clock frozen
        on the last frame or gone None does an effective media time advance on the
        monotonic wall clock, anchored to the last real position: the scheduler
        then expires the last caption's display window (_clear_time) and the tail
        dub's slot (_slot_end / _still_voiceable), so both drain gates can conclude
        and None never blocks the stop forever. Disarmed by every user seek (see
        _drain_control), covered or not, so it re-anchors from the new real
        position when mpv reports eof-reached again; a marker from before mpv
        ran the seek is ignored (_tick_once).
        """
        if not self._source_done:
            self._drain_anchor_mono = None
            return real_now
        advancing = (real_now is not None and self._last_media_now is not None
                     and real_now > self._last_media_now + 1e-6)
        if advancing or not self._media_eof:
            self._drain_anchor_mono = None
            return real_now
        if self._drain_anchor_mono is None:
            base = real_now if real_now is not None else self._last_media_now
            self._drain_anchor_mono = mono
            self._drain_anchor_media = base if base is not None else 0.0
        return self._drain_anchor_media + max(0.0, mono - self._drain_anchor_mono)

    def _reassert_mixer(self) -> None:
        """While the scheduler owns the mixer, apply user volume/mute changes.

        With owner 'sched' the Tk apply_mix defers, so a volume or mute change
        would otherwise not take until the next duck ramp, and the voice would
        follow neither. Re-write on the mixer version bump (design 4.13).
        """
        mixer = getattr(self._video, "mixer", None)
        if mixer is None:
            return
        st = mixer.snapshot()
        if st.owner != "sched" or st.version == self._mix_version:
            return
        self._mix_version = st.version
        rt = getattr(self._video, "rt", None)
        if rt is not None:
            rt.set_duck(self._duck_env.current)     # user volume at the current duck
        if self._voice is not None and self._voice_fade is None:
            # (during a fade the volume is restored from the mixer at its end)
            self._voice.set_volume(st.voice_volume)  # 0 when muted

    def _drain_synth(self) -> None:
        """Hand synthesized clips (or failures) to the scheduler."""
        if self._synth is None:
            return
        while True:
            try:
                seg_id, gen, clip, reason = self._synth.results.get_nowait()
            except queue.Empty:
                return
            except Exception:
                return
            if clip is None and self._retry_voice(seg_id, gen, str(reason or "error")):
                continue
            accepted = self._scheduler.clip_ready(seg_id, gen, clip, reason)
            if clip is not None and self._tts_outage:
                self._tts_outage = False
                self._log("live: the voice service answers again")
            if clip is None:
                detail = str(reason or "TTS synthesis failed")
                self._log(f"live: voice line {seg_id} lost (tts_failed: {detail})")
                kind = detail[len("elevenlabs_"):] if detail.startswith("elevenlabs_") else ""
                warn = {"paid_voice": "el_paid_voice", "quota": "el_quota", "auth": "el_auth",
                        "plan": "el_plan", "voice_not_found": "el_voice_not_found",
                        "model_not_found": "el_model_not_found",
                        "language": "el_language"}.get(kind, "tts_unavailable")
                self._set_warning(warn, getattr(self._synth, "name", self._cfg.tts_name))
            if accepted:
                seg = self._scheduler.segment_for_clip(seg_id, gen, clip)
                if seg is not None:
                    from .tts_text_sanitizer import sanitize_for_tts
                    self._dur_model.observe(sanitize_for_tts(seg.text_tgt),
                                            int(clip.rate.rstrip("%")), clip.audible_s)
                # A working TTS clears its failure warning, but only with the dub
                # on: a request kept in flight through a dub-off also lands here,
                # kept for a later dub-on (clip_ready), and the same warning
                # tells why the dub turned itself off (3 voice-output errors, TTS
                # or voice backend unavailable). Cleared while the dub stays
                # off, the banner would no longer say why the voice is silent.
                if self._scheduler.dub_on:
                    with self._status_lock:
                        if self._status.warning_key == WARN_KEYS.get("tts_unavailable"):
                            self._status.warning_key = None
                            self._status.warning_params = {}
                            self._status.warning_action = None

    def _retry_voice(self, seg_id: int, gen: int, reason: str | None) -> bool:
        """Queue again a voice line the TTS refused (reason None) or failed.

        Not for a failure that would only repeat (nothing to say, an account
        problem, a full disk). An ElevenLabs request that may have been billed
        (a timeout) gets one retry only.
        """
        if self._synth is None or getattr(self._synth, "fatal", None):
            return False
        if reason is None:
            queued = self._scheduler.retry_later(seg_id, gen, delay_s=2.0)
        elif reason in ("empty", "elevenlabs_write"):
            return False
        else:
            queued = self._scheduler.retry_later(
                seg_id, gen, delay_s=5.0,
                max_failures=(2 if reason.startswith("elevenlabs_")
                              and reason != "elevenlabs_unavailable" else 4))
            if queued and not self._tts_outage:
                self._tts_outage = True
                self._log("live: the voice service does not answer, the next voice "
                          f"lines will be asked again ({reason})")
        return queued

    def _calibrate_lead(self) -> None:
        """Feed the voice position to the lead calibrator (first clips only)."""
        if self._bridge is None or self._lead_start_mono is None:
            return
        observed = self._bridge.extra("voice-time-pos")
        if observed is None:
            return
        pts, stamp = observed
        # Only a position read after this start, and past the skipped silence
        # (the preloaded clip sits exactly at skip_s until it plays).
        if pts is None or stamp <= self._lead_start_mono or \
                float(pts) <= self._preload_skip + 0.01:
            return
        self._lead_start_mono = None
        lead = self._lead_cal.on_voice_pts(stamp, float(pts))
        if lead is not None:
            self._scheduler.set_lead(lead)

    def _sync_voice_state(self) -> None:
        """Consume the voice end marker and flip to idle when a CLIP ends.

        Every new marker must be consumed in any state, or a marker that arrives
        while not "playing" (our own StopClip/loadfile, which report reason
        "stop") goes stale and, read one tick into the next clip, cuts it short.
        A "stop" reason is our own doing, not a clip end; "error" feeds the
        dub-off rule (design row 21).
        """
        if self._bridge is None:
            return
        marker = self._bridge.extra("voice-eof")
        if marker is None:
            return
        count, reason = marker[0]
        if count <= self._last_eof_count:
            return
        self._last_eof_count = count            # consumed in EVERY state
        if reason == "stop":
            return                              # our own stop/loadfile, not a clip end
        if reason == "error":
            self._voice_fail += 1
            self._end_voice_fade()
            self._voice_state = "idle"
            if self._voice_fail >= 3:
                self._disable_dub("tts_unavailable")
            return
        if self._voice_state == "fading":
            self._end_voice_fade()               # the clip ended during its fade
            self._voice_state = "idle"
        elif self._voice_state == "playing":
            self._voice_state = "idle"

    def _drain_control(self, mono: float) -> None:
        while True:
            try:
                kind, value = self._control.get_nowait()
            except queue.Empty:
                return
            if kind == "startup_release":
                self._startup_hold = False
                if not self._user_paused:
                    self._self_paused = False
                rt = getattr(self._video, "rt", None)
                if rt is not None:
                    rt.set_pause(self._user_paused or self._self_paused)
            elif kind == "mode":
                self._sync_mode = value
                self._scheduler.set_mode(value)
                self._pacer.set_mode(value)
            elif kind == "subs":
                self._execute(self._scheduler.set_subs(value))
            elif kind == "original_mute":
                mixer = getattr(self._video, "mixer", None)
                if mixer is not None:
                    mixer.set_original_muted(value)
                    rt = getattr(self._video, "rt", None)
                    if rt is not None:
                        rt.set_duck(self._duck_env.current)
                    self._reassert_mixer()
            elif kind in ("pause", "pause_toggle"):
                self._user_paused = (not self._user_paused if kind == "pause_toggle"
                                     else value)
                # The scheduler is the only pause writer during a live session.
                # Resuming user intent cannot override buffering owned by the pacer.
                self._run_pacer(self._clock_view.now(mono))
                rt = getattr(self._video, "rt", None)
                if rt is not None:
                    rt.set_pause(self._user_paused or self._self_paused)
            elif kind == "seek":
                self._last_seek_mono = self._clock()
                restart = not self._scheduler.covers(value)
                # Every seek leaves the end of the media, covered or not: disarm
                # the end-of-source drain so it re-anchors from the new real
                # position when mpv reports eof-reached again. A covered seek
                # back from EOF keeps _source_done, and with the old anchor the
                # drain ran on past the end of the file.
                self._media_eof = False
                self._drain_anchor_mono = None
                # Anchor the media baseline to the seek target now, so a stale
                # pre-seek observe() cannot run the drain from the old position
                # for a tick (a brief flash of the wrong caption).
                self._last_media_now = value
                if restart:
                    with self._decode_lock:
                        self._gen += 1
                        self._source_done = False
                        self._decode_cancel.set()
                        self._decode_cancel = threading.Event()
                        self._decode_request = (self._gen, max(0.0, value - 0.5),
                                                self._decode_cancel)
                        self._decode_wake.set()
                # A restarted decoder re-emits the span after the target with new
                # ids: drop the superseded segments so no sentence exists twice.
                self._execute(self._scheduler.on_seek(value, self._gen,
                                                      restart=restart))
                self._last_pacer_mono = -1e9
            elif kind == "engine":
                with self._status_lock:
                    self._status.engine = value
                    self._engine_requested = value      # the MT loop switches
            elif kind == "dub":
                self._dub_wanted = value
                if value:
                    # Without a voice backend yet, wait for attach_voice() (the GUI
                    # builds it on a worker) instead of silently doing nothing.
                    if self._voice is not None and self._ensure_synth():
                        self._execute(self._scheduler.set_dub(True))
                else:
                    self._disable_dub(None)
            elif kind == "voice_attach":
                self._voice = value
                self._voice_pending = False
                if self._dub_wanted and value is not None and self._ensure_synth():
                    self._execute(self._scheduler.set_dub(True))
            elif kind == "voice_failed":
                self._voice_pending = False
                if self._dub_wanted:
                    self._disable_dub("tts_unavailable")
            elif kind == "delay" and self._cfg.source_kind == "file":
                # On files the delay is the buffer rebuilt after a pause.
                self._pacer.set_resume_ahead(float(value))

    def _drain_sched_in(self) -> None:
        while True:
            try:
                seg = self._sched_in.get_nowait()
            except queue.Empty:
                return
            if getattr(seg, "gen", 0) < self._gen:
                continue  # stale generation, dropped by the consumer
            self._scheduler.upsert(seg)

    def _execute(self, actions: list[object]) -> None:
        rt = getattr(self._video, "rt", None)
        for action in actions:
            if isinstance(action, ShowSubtitle):
                self._overlay = action.ass
                if rt is not None:
                    rt.set_overlay(action.ass)
            elif isinstance(action, ClearSubtitle):
                self._overlay = None
                if rt is not None:
                    rt.set_overlay(None)
            elif isinstance(action, RequestTts):
                ok = self._synth is not None and self._synth.submit(
                    action.seg_id, action.gen, action.text,
                    action.rate_pct, action.deadline_mono)
                if not ok and not self._retry_voice(action.seg_id, action.gen, None):
                    # Rejected (no worker, breaker open, in-flight full, deadline
                    # passed): mark it dropped now so it never stays "synth" and
                    # stalls the pacer waiting for a result that will not come.
                    self._scheduler.clip_ready(action.seg_id, action.gen, None,
                                               "rejected")
                    self._log_lost_voice(action.seg_id, "rejected")
                    if self._tts_outage:
                        self._set_warning("tts_unavailable",
                                          getattr(self._synth, "name", self._cfg.tts_name))
            elif isinstance(action, PreloadClip):
                if self._voice is not None:
                    self._voice.preload(action.path, skip_s=action.skip_s)
                self._voice_state = "preloaded"
                self._preload_skip = float(action.skip_s)
            elif isinstance(action, StartClip):
                if self._voice is not None:
                    self._voice.start(action.speed)
                self._log(f"live: voice line {getattr(action, 'seg_id', '?')} spoken "
                          f"(speed {action.speed:.2f})")
                self._voice_state = "playing"
                self._lead_start_mono = self._clock()
                self._lead_cal.on_start(self._lead_start_mono, self._preload_skip)
            elif isinstance(action, ClipSpeed):
                if self._voice is not None:
                    self._voice.set_speed(action.value)
            elif isinstance(action, PauseClip):
                if self._voice is not None:
                    self._voice.set_pause(True)
            elif isinstance(action, ResumeClip):
                if self._voice is not None:
                    self._voice.set_pause(False)
            elif isinstance(action, StopClip):
                if (action.fade_s > 0 and self._voice is not None
                        and self._voice_state == "playing"):
                    # Fade the voice out, then stop (_step_voice_fade). The device
                    # stays busy meanwhile, so no clip is loaded over the fade.
                    self._voice_fade = FadeRamp(self._voice_volume(),
                                                fade_s=action.fade_s,
                                                tick_s=self._tick_interval)
                    self._voice_state = "fading"
                else:
                    if self._voice is not None:
                        self._voice.stop()
                    self._end_voice_fade()       # an immediate stop cancels a fade
                    self._voice_state = "idle"
            elif isinstance(action, Duck):
                self._duck_env.set_target(action.gain)
            elif isinstance(action, Drop):
                self._log_lost_voice(action.seg_id, action.reason)

    def _voice_volume(self) -> float:
        """The voice volume the mixer wants (0 when muted); 100 without a mixer."""
        mixer = getattr(self._video, "mixer", None)
        return float(mixer.snapshot().voice_volume) if mixer is not None else 100.0

    def _restore_voice_volume(self) -> None:
        if self._voice is not None:
            self._voice.set_volume(self._voice_volume())

    def _end_voice_fade(self) -> None:
        """Drop a fade in progress and put the voice volume back."""
        if self._voice_fade is not None:
            self._voice_fade = None
            self._restore_voice_volume()

    def _step_voice_fade(self) -> None:
        """One step of a StopClip fade; stop the clip when it reaches silence."""
        fade = self._voice_fade
        if fade is None:
            return
        if self._voice is None:
            self._voice_fade = None
            self._voice_state = "idle"
            return
        value = fade.step()
        if not fade.done:
            self._voice.set_volume(value)
            return
        self._voice.stop()
        self._end_voice_fade()
        self._voice_state = "idle"

    # Why a dubbed line was not voiced, for the log (developer-facing, English).
    _LOST_VOICE_REASONS = {
        "late": "clip ready too late for its sentence",
        "lag": "more than the live lag behind the picture",
        "expired": "voice not ready in time (translation or TTS too slow)",
        "rejected": "TTS request rejected (service unavailable or busy)",
    }

    def _log_lost_voice(self, seg_id: int, reason: str) -> None:
        detail = self._LOST_VOICE_REASONS.get(reason, reason)
        self._log(f"live: voice line {seg_id} lost ({reason}: {detail})")

    def _apply_duck(self, *, frozen: bool) -> None:
        """Ramp the original audio toward the scheduler's duck target each tick.

        The ramp lives here (not in the backend) so it is smooth on every platform
        and on mpv < 0.37; the value is written only when it actually moves.
        """
        gain = self._duck_env.step(frozen=frozen)
        if gain is None:
            return
        rt = getattr(self._video, "rt", None)
        if rt is not None and abs(gain - self._duck_applied) >= 0.001:
            self._duck_applied = gain
            rt.set_duck(gain)

    def _run_pacer(self, now: float | None) -> None:
        if self._startup_hold or self._scheduler.pacer_recovery_pending:
            return
        action = self._pacer.step(
            player=now, ready_until=self._scheduler.ready_until(now or 0.0),
            source_done=self._source_done, user_paused=self._user_paused,
            self_paused=self._self_paused)
        rt = getattr(self._video, "rt", None)
        if action.kind == "pause":
            self._self_paused = True
            if rt is not None:
                rt.set_pause(True)
            self._maybe_raise_buffer()
        elif action.kind == "resume":
            self._self_paused = False
            if rt is not None:
                rt.set_pause(False)
            # The "falling behind" notice explains the longer wait; once the
            # picture runs again it has done its job.
            with self._status_lock:
                if self._status.warning_key == WARN_KEYS.get("falling_behind"):
                    self._status.warning_key = None
                    self._status.warning_params = {}

    def _maybe_raise_buffer(self) -> None:
        """The picture stopped to wait for the translation: if that keeps
        happening, rebuild a larger buffer before resuming (delay_auto)."""
        if self._auto_delay is None:
            return
        mono = self._clock()
        if self._last_seek_mono is not None and mono - self._last_seek_mono < 10.0:
            return          # waiting after the user's seek, not falling behind
        raised = self._auto_delay.on_pause(mono, self._pacer.resume_ahead_s)
        if raised is None:
            return
        self._pacer.set_resume_ahead(raised)
        self._log(f"live: translation falling behind; buffer raised to {raised:.0f} s")
        with self._status_lock:
            if self._status.warning_action is not None:
                return      # e.g. a paused engine and its "Switch to MarianMT": keep the way out
            self._status.warning_key = WARN_KEYS.get("falling_behind", "falling_behind")
            self._status.warning_params = {"s": int(round(raised))}
            self._status.warning_action = None

    def _publish_status(self, now: float | None) -> None:
        metrics = self._scheduler.metrics()
        if self._status.state not in ("failed", "stopping", "stopped", "ended"):
            if not self._asr_ready.is_set():
                state = "loading_models"
            elif self._langlock.locked is None:
                state = "detecting"
            elif not self._translator_ready.is_set():
                state = "loading_models"
            elif self._startup_hold or not self.startup_ready:
                state = "buffering"
            else:
                state = "running"
            self._set_state(state)
        with self._status_lock:
            self._status.voiced = int(metrics.get("voiced", 0))
            self._status.dropped = int(metrics.get("dropped", 0))
            self._status.voice_dropped = int(metrics.get("voice_dropped", 0))
            self._status.dub_on = self._scheduler.dub_on
            self._status.target_delay_s = self._timing_delay()
            self._status.startup_ready = self.startup_ready

    # -- producer threads (design 4.7-4.9): decode -> asr -> mt -> sched_in ----

    def _next_seg_id(self) -> int:
        with self._seg_id_lock:
            self._seg_id += 1
            return self._seg_id

    def _put_utt(self, utt) -> None:
        while not self._stop.is_set():
            if utt.gen != self._gen:
                return
            try:
                self._utt_q.put(utt, timeout=0.2)
                return
            except queue.Full:
                continue

    def _emit_segment(self, start, end, src, tgt, *, italic, gen=None, seg_id=None) -> None:
        seg = LiveSegment(
            seg_id if seg_id is not None else self._next_seg_id(),
            gen if gen is not None else self._gen, start, end, src,
            text_tgt=tgt, italic=italic,
            dub_ok=(tgt is not None and self._cfg.settings.dub_enabled))
        self.submit_segment(seg)

    def _fail(self, error_key: str, detail: str) -> None:
        with self._status_lock:
            self._status.error_key = error_key
            self._status.error_params = {"detail": detail} if detail else {}
            self._status.state = "failed"
        with self._decode_lock:
            self._decode_cancel.set()
        self._stop.set()

    def _set_warning(self, code: str, engine: str, *, action: str | None = None,
                     **params) -> None:
        with self._status_lock:
            self._status.warning_key = WARN_KEYS.get(code, code)
            self._status.warning_params = {"engine": engine, **params}
            self._status.warning_action = action

    def _clear_warning(self) -> None:
        with self._status_lock:
            if self._status.warning_key is not None:
                self._status.warning_key = None
                self._status.warning_params = {}
                self._status.warning_action = None

    def _clear_dub_warning(self) -> None:
        """Drop the 'voice unavailable' banner only; leave other warnings be."""
        with self._status_lock:
            if self._status.warning_key == WARN_KEYS.get("tts_unavailable"):
                self._status.warning_key = None
                self._status.warning_params = {}
                self._status.warning_action = None

    def _decode_loop(self) -> None:
        try:
            vad = self._factories.vad()
            while not self._stop.is_set():
                with self._decode_lock:
                    gen, start_at, cancel = self._decode_request
                    self._decode_wake.clear()
                self._segmenter.reset(gen)  # decoder exclusively owns the segmenter
                if hasattr(vad, "reset"):
                    vad.reset()
                decoder = None
                try:
                    decoder = self._factories.decoder(
                        self._cfg.source, start_at=start_at, time_domain="rebased")
                    silent_since: float | None = None
                    silence_sent_at: float | None = None
                    heard_speech = False
                    origin: float | None = None
                    for block_start, samples in decoder.blocks(cancel):
                        if self._stop.is_set() or cancel.is_set():
                            break
                        probs = vad.probs(samples)
                        for utt in self._segmenter.push(block_start, samples, probs):
                            self._put_utt(utt)
                        block_end = block_start + len(samples) / 16000.0
                        if origin is None:
                            origin = block_start
                        if (probs and not self._segmenter.speech_active
                                and all(prob < 0.35 for prob in probs)):
                            if silent_since is None:
                                silent_since = block_start
                            if (block_end - silent_since >= 2.0
                                    and (silence_sent_at is None
                                         or block_end - silence_sent_at
                                         >= _SILENCE_REPORT_S)):
                                self._put_utt(_PipelineSilence(
                                    gen, block_end, silent_since,
                                    leading=not heard_speech
                                    and silent_since <= origin + 0.05))
                                silence_sent_at = block_end
                        else:
                            if probs:
                                heard_speech = True
                            silent_since = None
                            silence_sent_at = None
                    if not cancel.is_set():
                        for utt in self._segmenter.flush():
                            self._put_utt(utt)
                        self._put_utt(_PipelineEnd(gen))
                except Exception:
                    if not cancel.is_set():
                        raise
                finally:
                    if decoder is not None:
                        try:
                            decoder.close()
                        except Exception:
                            pass
                # Keep the worker available for a seek after EOF; no second ASR model.
                while not self._stop.is_set() and not self._decode_wake.wait(0.2):
                    pass
        except Exception as exc:            # noqa: BLE001 - surfaced as a live error
            self._fail("asr", str(exc))

    def _put_sentence(self, sentence) -> None:
        while not self._stop.is_set() and sentence.gen == self._gen:
            try:
                self._mt_q.put(sentence, timeout=0.2)
                return
            except queue.Full:
                pass

    def _asr_loop(self) -> None:
        whisper = None
        media_edge = 0.0
        try:
            kwargs = {"device_policy": self._cfg.device_policy,
                      "hotwords": self._cfg.hotwords}
            asr_model = getattr(self._cfg.settings, "asr_model", "auto")
            if asr_model != "auto":
                kwargs["model"] = asr_model
            whisper = self._factories.whisper(**kwargs)
            # Report the device Whisper actually loaded on (the GUI defaults to
            # "cpu"; on a GPU box the model picks "cuda"), so the badge is honest.
            actual = getattr(whisper, "device", None)
            if actual:
                with self._status_lock:
                    self._status.device = actual
            self._asr_ready.set()
            while not self._stop.is_set():
                try:
                    utt = self._utt_q.get(timeout=0.2)
                except queue.Empty:
                    for sentence in self._assembler.edge(media_edge):
                        self._put_sentence(sentence)
                    continue
                if utt.gen != self._gen:
                    continue
                if self._assembler._gen != utt.gen:
                    self._assembler.reset(utt.gen)
                    from .live_asr import HallucinationFilter
                    self._hallucination = HallucinationFilter()
                    self._langlock.clear_buffered_segments()
                    media_edge = 0.0
                if isinstance(utt, _PipelineEnd):
                    for sentence in self._assembler.edge(1e12):
                        self._put_sentence(sentence)
                    self._put_sentence(utt)
                    continue
                if isinstance(utt, _PipelineSilence):
                    if utt.leading and utt.end - utt.start >= _STARTUP_SILENCE_S:
                        self._startup_silence_ready.set()
                    media_edge = max(media_edge, utt.end)
                    continue
                segs, lang, prob = whisper.transcribe(utt, language=self._langlock.locked)
                if utt.gen != self._gen:
                    continue  # seek completed while the model was transcribing
                media_edge = max(media_edge, float(utt.end))
                state = self._langlock.observe(lang, prob, max(0.0, utt.end - utt.start))
                segs = self._hallucination.filter(segs)
                if state == "failed":
                    self._fail("need_source_lang", "")
                    break
                pieces = [{"start": s["start"], "end": s["end"], "text": s["text"],
                           "flags": ()} for s in segs]
                if self._langlock.locked is None:
                    self._langlock.buffer_segments(pieces)
                    continue
                pieces = self._langlock.take_buffered_segments() + pieces
                for sentence in self._assembler.push(pieces, utt.gen):
                    self._put_sentence(sentence)
        except Exception as exc:            # noqa: BLE001
            self._fail("asr", str(exc))
        finally:
            if whisper is not None:
                try:
                    whisper.close()
                except Exception:
                    pass

    def _log_translator_ready(self, translator) -> None:
        describe = getattr(translator, "describe", None)
        if callable(describe):
            try:
                self._log(f"live: translator ready: {describe()}")
            except Exception:               # noqa: BLE001
                pass

    def _timeout_key(self, engine: str) -> str:
        if engine == "ollama":
            return "ollama_live" if self._sync_mode == "live" else "ollama_delayed"
        return engine

    def _mt_loop(self) -> None:
        translator = None
        prepared = False
        engine = self._cfg.engine
        timeout = TIMEOUTS_S.get(self._timeout_key(engine), 5.0)
        breaker = CircuitBreaker()

        def switch(wanted: str) -> None:
            """Replace the translator with ``wanted`` (the banner's "Switch to
            MarianMT", or the row's engine box during a session). A translator
            that cannot prepare leaves the running one in place."""
            nonlocal translator, engine, online, prepared, timeout, breaker
            nonlocal hold_since, hold_expired
            src = self._langlock.locked or self._cfg.lang_source
            candidate = self._factories.translator(wanted)
            try:
                if prepared or self._langlock.locked is not None:
                    candidate.prepare(src, self._cfg.lang_target)
            except Exception as exc:            # noqa: BLE001 - a missing model, a missing dependency
                key = getattr(exc, "key", type(exc).__name__)
                self._log(f"live: switch to {wanted} failed: {key} {getattr(exc, 'params', '') or exc}")
                with contextlib.suppress(Exception):
                    candidate.close()
                with self._status_lock:
                    self._status.engine = engine
                    self._status.warning_action = None       # the button did not help
                return
            with contextlib.suppress(Exception):
                translator.close()
            translator, engine = candidate, wanted
            online = bool(getattr(translator, "online", False))
            timeout = TIMEOUTS_S.get(self._timeout_key(engine), 5.0)
            breaker = CircuitBreaker()
            hold_since, hold_expired = None, False      # a new engine: no pause yet
            prepared = prepared or self._langlock.locked is not None
            self._clear_warning()
            self._log(f"live: translation engine switched to {engine}")
            if prepared:
                self._log_translator_ready(translator)

        # A finished source (file, downloaded URL) is transcribed far ahead of
        # playback: while an online engine pauses after errors, its sentences
        # wait here instead of all being kept in the original language at once.
        # Only those whose time comes during the pause are shown untranslated.
        held: deque = deque()
        can_hold = self._cfg.source_kind in ("file", "url")
        quota_fallback_tried = False
        # One pause episode starts with the first sentence held for the paused
        # engine and ends when it answers again, on an engine switch, or when a
        # seek drops the held sentences. In delayed mode the pacer freezes the
        # picture once the held sentences leave it no buffer: with an engine
        # that never recovers it would stay frozen for ever, the head sentence
        # re-sent at every probe. Past _MAX_HOLD_S a held sentence no longer
        # waits for its time to come but goes out in the original as soon as
        # the picture needs it (picture_waits). The rest still waits, its head
        # still the breaker's probe: an engine that answers again, or a switch
        # to MarianMT, still translates what is ahead.
        hold_since: float | None = None     # session clock at the episode's first hold
        hold_gen = 0                        # the generation whose sentences it holds
        hold_expired = False
        # The end of the last sentence handed to the scheduler, translated or
        # not, and its generation: how far the pacer's coverage reaches.
        sent_until: float | None = None
        sent_gen = 0

        def media_now() -> float | None:
            try:
                return self._clock_view.now(self._clock())
            except Exception:                   # noqa: BLE001 - no position: nothing is due
                return None

        def sent(sentence) -> None:
            """The scheduler has ``sentence`` now (see sent_until)."""
            nonlocal sent_until, sent_gen
            if sent_until is None or sent_gen != sentence.gen:
                sent_until, sent_gen = sentence.end, sentence.gen
            else:
                sent_until = max(sent_until, sentence.end)

        def keep_original(sentence) -> None:
            self._log(f"live: {sentence.start:.1f}s kept original "
                      f"({self._timeout_key(engine)} paused after errors): "
                      f"{sentence.text[:120]}")
            self._emit_segment(sentence.start, sentence.end, sentence.text, None,
                               italic=True, gen=sentence.gen, seg_id=None)
            sent(sentence)

        def end_of_source(marker) -> None:
            with self._decode_lock:
                if marker.gen == self._gen:
                    self._source_done = True

        def picture_waits(now: float) -> bool:
            """Past the bound, whether the picture would wait for the held head.
            The delayed-mode pacer stops the picture when the coverage runs
            short and plays on once it reaches the resume buffer; it takes the
            silence before a sentence it has for covered, but knows nothing
            past its last one (ready_until). So the head is needed while what
            the scheduler has stops short of that buffer, plus the _HELD_DUE_S
            margin, even when a long silence comes first."""
            if not hold_expired or not self._pacer.can_pause:
                return False
            reach = sent_until if sent_gen == self._gen else None
            return reach is None or reach < now + self._pacer.resume_ahead_s + _HELD_DUE_S

        def release_due() -> None:
            """Show in the original the held sentences whose time has come, or
            that the picture needs past the bound (picture_waits). The end
            marker leaves only after every sentence before it: a done source
            stops the delayed-mode pacer from buffering."""
            now = media_now()
            while held:
                head = held[0]
                if getattr(head, "gen", 0) < self._gen:
                    held.popleft()
                elif isinstance(head, _PipelineEnd):
                    end_of_source(held.popleft())
                elif now is not None and (head.start <= now + _HELD_DUE_S
                                          or picture_waits(now)):
                    keep_original(held.popleft())
                else:
                    return

        def begin_episode(item) -> None:
            """The first sentence held for the paused engine starts the pause
            episode; after a seek, the new generation's first one starts anew."""
            nonlocal hold_since, hold_gen, hold_expired
            gen = getattr(item, "gen", 0)
            if hold_since is None or hold_gen < gen:
                hold_since, hold_gen, hold_expired = self._clock(), gen, False

        def hold(item) -> None:
            begin_episode(item)
            held.append(item)
            if len(held) > _MAX_HELD:
                oldest = held.popleft()
                if isinstance(oldest, _PipelineEnd):
                    end_of_source(oldest)
                elif oldest.gen >= self._gen:
                    keep_original(oldest)

        try:
            translator = self._factories.translator(engine)
            online = bool(getattr(translator, "online", False))
            # Models that expose prepare() can be warmed as soon as language is
            # explicit; auto mode waits until the detector locks a source.
            if self._langlock.locked is not None:
                translator.prepare(self._langlock.locked, self._cfg.lang_target)
                prepared = True
                self._log_translator_ready(translator)
                self._translator_ready.set()
            while not self._stop.is_set():
                with self._status_lock:
                    wanted, self._engine_requested = self._engine_requested, None
                if wanted and wanted != engine:
                    switch(wanted)
                if hold_since is not None and hold_gen < self._gen:
                    hold_since, hold_expired = None, False   # a seek dropped the held sentences
                if (hold_since is not None and not hold_expired and held
                        and self._pacer.can_pause
                        and self._clock() - hold_since >= _MAX_HOLD_S):
                    # The engine did not come back in time: the picture no
                    # longer waits for it (release_due), and the banner still
                    # offers MarianMT. Live mode never pauses: no bound there.
                    hold_expired = True
                    self._log(f"live: {engine} still paused after {_MAX_HOLD_S:.0f} s; "
                              f"showing the original so the video plays on")
                holding = can_hold and online and breaker.holding()
                from_held = bool(held) and not holding
                if from_held:
                    sentence = held.popleft()
                else:
                    try:
                        sentence = self._mt_q.get(timeout=0.2)
                    except queue.Empty:
                        sentence = None
                    if holding:
                        if sentence is not None and getattr(sentence, "gen", 0) >= self._gen:
                            hold(sentence)
                        release_due()
                        continue
                if sentence is None:
                    continue
                if getattr(sentence, "gen", 0) < self._gen:
                    continue
                if isinstance(sentence, _PipelineEnd):
                    end_of_source(sentence)
                    continue
                if not prepared:
                    src = self._langlock.locked or self._cfg.lang_source
                    translator.prepare(src, self._cfg.lang_target)
                    prepared = True
                    self._log_translator_ready(translator)
                    self._translator_ready.set()
                if from_held:
                    now = media_now()
                    if now is not None and sentence.end <= now:
                        keep_original(sentence)     # passed during the pause: no call
                        continue
                # An online engine whose breaker is open keeps the original text
                # (shown in the source language) without spending a call.
                if online and not breaker.allow():
                    if breaker.permanent and can_hold and not quota_fallback_tried:
                        # An exhausted quota never comes back: go on offline, as
                        # the file pipeline does, when MarianMT covers the pair.
                        quota_fallback_tried = True
                        self._log(f"live: {engine} quota exhausted, going on with marian")
                        switch("marian")
                        if not online:
                            with self._status_lock:
                                self._status.engine = engine
                    if online:
                        keep_original(sentence)
                        continue
                # Recompute per sentence: a mid-session mode change (delayed<->live)
                # must shift the Ollama timeout too, not keep the initial one.
                timeout = TIMEOUTS_S.get(self._timeout_key(engine), 5.0)
                outcome = translator.translate(sentence.text, context=(),
                                               timeout_s=timeout)
                if sentence.gen != self._gen:
                    continue
                if online:
                    if outcome.ok:
                        breaker.record_success()
                        self._clear_warning()
                        hold_since, hold_expired = None, False   # the pause is over
                    else:
                        warn = breaker.record_failure(kind=outcome.error or "error")
                        if warn:
                            # "rate_limited" says for how long: the pause the
                            # breaker just opened. The banner offers MarianMT,
                            # offline and fast on a CPU, unless it is running. A
                            # slow Ollama also gets the "try a lighter model"
                            # variant, since the user likely wants to stay local.
                            code = ("engine_slow_ollama"
                                    if warn == "engine_slow" and engine == "ollama"
                                    else warn)
                            # An exhausted quota pauses for good: retry_in_s() is inf.
                            retry = breaker.retry_in_s()
                            self._set_warning(
                                code, engine,
                                s=int(round(retry)) if math.isfinite(retry) else 0,
                                action=None if engine == "marian" else "live_btn_switch_marian")
                        if can_hold and breaker.holding():
                            # This failure paused the engine: the sentence waits too.
                            begin_episode(sentence)
                            self._log(f"live: {sentence.start:.1f}s waits for "
                                      f"{self._timeout_key(engine)} ({outcome.error}, "
                                      f"{outcome.latency_s:.1f} s): {sentence.text[:120]}")
                            held.appendleft(sentence)
                            continue
                # Every sentence to the log: what was heard, what came out, how long.
                if outcome.ok:
                    self._log(f"live: {sentence.start:.1f}s {sentence.text[:120]} -> "
                              f"{outcome.text[:120]} ({outcome.latency_s:.1f} s)")
                else:
                    self._log(f"live: {sentence.start:.1f}s kept original "
                              f"({outcome.error}, {outcome.latency_s:.1f} s): "
                              f"{sentence.text[:120]}")
                self._emit_segment(
                    sentence.start, sentence.end, sentence.text,
                    outcome.text if outcome.ok else None, italic=not outcome.ok,
                    gen=sentence.gen, seg_id=None)
                sent(sentence)
        except LiveTranslateError as exc:
            self._fail(exc.key, "")
        except Exception as exc:            # noqa: BLE001
            self._fail("internal", str(exc))
        finally:
            if translator is not None:
                try:
                    translator.close()
                except Exception:
                    pass
