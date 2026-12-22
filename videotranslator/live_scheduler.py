"""Caption rendering helpers for live mode (design 4.11, 4.12).

Pure helpers used by the live scheduler: greedy caption wrapping, time-boxed
pagination of long captions, and ASS escaping/rendering that mirrors mpv's own
OSD escaping. The stateful ``DubScheduler`` (segment state machine, clip and
duck actions) lands with the live session.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

# U+2060 WORD JOINER, inserted after every backslash so a literal "\n"/"\N" in
# speech stays literal (design 4.12, [CT] finding 12).
_WORD_JOINER = "\u2060"


def _greedy_lines(text: str, max_chars: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= max_chars:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def wrap_caption(text: str, max_chars: int = 42, max_lines: int = 2) -> list[str]:
    """Greedy word-wrap into lines of at most ``max_chars``, at most ``max_lines``.

    Returns one page of lines; use :func:`paginate_caption` for text that needs
    more than ``max_lines`` lines.
    """
    return _greedy_lines(text, max_chars)[:max_lines]


def paginate_caption(text: str, start: float, end: float
                     ) -> list[tuple[float, float, list[str]]]:
    """Split a long caption into time-boxed pages of at most two lines.

    Each page's duration is proportional to its character count; the last page
    ends exactly at ``end``.
    """
    max_chars, max_lines = 42, 2
    lines = _greedy_lines(text, max_chars)
    if not lines:
        return []
    pages = [lines[i:i + max_lines] for i in range(0, len(lines), max_lines)]
    weights = [max(1, len(" ".join(page))) for page in pages]
    total = sum(weights)
    span = end - start
    out: list[tuple[float, float, list[str]]] = []
    cursor = start
    for i, (page, weight) in enumerate(zip(pages, weights)):
        page_end = end if i == len(pages) - 1 else cursor + span * weight / total
        out.append((cursor, page_end, page))
        cursor = page_end
    return out


def ass_escape(text: str) -> str:
    """Mirror mpv's OSD escaping (osd_libass.c:200-252, [CT] finding 12).

    Every backslash is followed by U+2060 so typed "\\n"/"\\N" stays literal, and
    every "{" becomes "\\{". Nothing is doubled. Real line breaks are inserted as
    "\\N" by :func:`caption_ass` after escaping.
    """
    return text.replace("\\", "\\" + _WORD_JOINER).replace("{", "\\{")


def caption_ass(lines: Sequence[str], *, font_px: int, italic: bool) -> str:
    """Render caption lines as an ASS events string (design 4.12 style)."""
    style = "{\\an2\\fs%d\\bord2\\shad0}" % font_px
    if italic:
        style += "{\\i1}"
    return style + "\\N".join(ass_escape(line) for line in lines)


# --- Live scheduler: caption path (design 4.11) -----------------------------
# The dub/clip/duck actions and their scheduling are P5; this carries the
# caption state machine only (dub=False), which is pure and fake-clock testable.

@dataclass
class LiveSegment:
    seg_id: int
    gen: int
    start: float
    end: float
    text_src: str
    text_tgt: str | None = None
    italic: bool = False
    dub_ok: bool = False
    clip: object | None = None
    state: str = "transcribed"


@dataclass(frozen=True)
class ShowSubtitle:
    seg_id: int
    ass: str


@dataclass(frozen=True)
class ClearSubtitle:
    pass


@dataclass(frozen=True)
class Drop:
    seg_id: int
    reason: str


# --- Dub/voice/duck actions (design 2.2, P5) --------------------------------
# Emitted by DubScheduler on the dub path and applied by LiveSession._execute on
# the injected voice backend and video.rt. Pure data; no behaviour here.

@dataclass(frozen=True)
class RequestTts:
    """Ask the TTS worker to synthesize ``text`` to fit its slot by ``deadline``."""
    seg_id: int
    gen: int
    text: str
    rate_pct: int
    deadline_mono: float


@dataclass(frozen=True)
class PreloadClip:
    """Load a synthesized clip paused, skipping its leading silence."""
    seg_id: int
    path: str
    skip_s: float


@dataclass(frozen=True)
class StartClip:
    seg_id: int
    speed: float


@dataclass(frozen=True)
class PauseClip:
    pass


@dataclass(frozen=True)
class ResumeClip:
    pass


@dataclass(frozen=True)
class StopClip:
    fade_s: float = 0.0


@dataclass(frozen=True)
class ClipSpeed:
    value: float


@dataclass(frozen=True)
class Duck:
    """Target duck gain for the original audio (1.0 = no duck)."""
    gain: float


class DuckEnvelope:
    """Linear ramp of the duck gain toward a target, one step per ~20 ms tick.

    A full transition takes about ``ramp_s`` (``round(ramp_s/tick_s)`` steps), so
    each step moves ``delta / n_steps`` toward the target (0.07 for the default
    1.0 -> 0.3 duck). ``step`` returns the gain to write, or ``None`` when there
    is nothing to write (already at target, or frozen while the player is paused).
    """

    def __init__(self, *, ramp_s: float = 0.2, tick_s: float = 0.02,
                 min_delta: float = 0.02) -> None:
        self._n_steps = max(1, round(ramp_s / tick_s)) if tick_s > 0 else 1
        self._min_delta = min_delta
        self._current = 1.0
        self._target = 1.0
        self._step = 0.0

    @property
    def current(self) -> float:
        return self._current

    def set_target(self, gain: float) -> None:
        self._target = min(1.0, max(0.0, float(gain)))
        remaining = abs(self._target - self._current)
        self._step = remaining / self._n_steps if remaining else 0.0

    def step(self, *, frozen: bool = False) -> float | None:
        if frozen or self._current == self._target:
            return None
        delta = self._target - self._current
        move = min(abs(delta), max(self._step, self._min_delta))
        self._current += move if delta > 0 else -move
        if abs(self._target - self._current) < 1e-6:
            self._current = self._target
        return self._current

    def snap(self, gain: float) -> float:
        """Jump immediately to ``gain`` (used on stop/seek). Returns it."""
        self._current = self._target = min(1.0, max(0.0, float(gain)))
        self._step = 0.0
        return self._current


class FadeRamp:
    """Linear fade of a value to zero over ``fade_s``, one step per ``tick_s``.

    Used for ``StopClip(fade_s)``: the voice volume goes from its current value
    to 0 before the clip is stopped, so a cut is not audible.
    """

    def __init__(self, start: float, *, fade_s: float, tick_s: float = 0.02) -> None:
        self._value = max(0.0, float(start))
        steps = max(1, math.ceil(fade_s / tick_s)) if fade_s > 0 else 1
        self._step = self._value / steps
        self._done = fade_s <= 0 or self._value <= 0.0

    @property
    def done(self) -> bool:
        return self._done

    def step(self) -> float:
        if self._done:
            return 0.0
        self._value = max(0.0, self._value - self._step)
        if self._value <= 1e-6:
            self._value = 0.0
            self._done = True
        return self._value


def _percentile(values: Sequence[float], pct: int) -> float:
    """Nearest-rank percentile of ``values`` (0.0 when empty)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, -(-pct * len(ordered) // 100))   # ceil(pct/100 * n)
    return float(ordered[min(rank, len(ordered)) - 1])


_GRACE = {"delayed": 1.5, "live": 6.0}
# Memory bound for long videos: finished segments older than _KEEP_HISTORY_S
# behind the playhead are forgotten (a backward seek there restarts the
# producers, and the clip cache still avoids a second TTS), and at most
# _MAX_SEGMENTS are kept, so the 50 Hz tick never scans an unbounded history.
_KEEP_HISTORY_S = 120.0
_MAX_SEGMENTS = 2000
_MAX_CLIP_CACHE = 2000
# A line the TTS could not take is asked again only while its moment is at least
# this far (media seconds); closer than that it gets one last request.
_RETRY_MIN_SLACK_S = 5.0
_ACTIVE_DUB = frozenset(("translated", "synth", "ready", "preloaded", "playing"))
_SUB_MIN_DISPLAY_S = 1.5
_CAPTION_CLEAR_TAIL_S = 0.3
# Wall-clock bound for a pacer recovery that never reaches "playing": past it the
# recovery (and the pacer waiting for it) is force-released, a backstop for any
# path where the recovery clip can neither preload nor expire.
_RECOVERY_ARM_TIMEOUT_S = 8.0


class DubScheduler:
    """Media-time caption scheduler (design 4.11, caption path).

    ``upsert`` registers translated segments; ``tick(now, ...)`` returns the
    caption actions for the current media time. Captions are shown at
    ``max(start, arrival)`` while ``now`` is inside the grace window, paginated
    into two-line pages, and cleared at ``max(end + 0.3, shown + 1.5)`` or when a
    newer caption takes over. Voice, clips and ducking are added with P5.
    """

    def __init__(self, *, mode: str = "delayed", overhang_s: float = 0.6,
                 merge_gap_s: float = 0.6, caption_font_px: int = 40,
                 dub: bool = False, subs: bool = True,
                 rate_for=lambda text, slot_s: 0, lead_s: float = 0.25,
                 preload_s: float = 1.5, late_tolerance_s: float = 0.5,
                 max_live_lag_s: float = 4.0, max_speed: float = 1.3,
                 unduck_tail_s: float = 0.2, duck_gain: float = 0.3,
                 duck_ramp_s: float = 0.2, duck_latency_s: float = 0.4,
                 max_in_flight: int = 8, overlap_wait_s: float = 0.6,
                 overlap_max_s: float = 1.0, overlap_fade_s: float = 0.18) -> None:
        self._mode = mode
        self._overhang = overhang_s
        self._merge_gap = merge_gap_s
        self._font_px = caption_font_px
        self._dub = dub
        self._subs = subs
        self._segments: dict[int, LiveSegment] = {}
        self._arrival: dict[int, float] = {}
        self._dropped: set[int] = set()
        self._shown: tuple[int, int] | None = None  # (seg_id, page index)
        self._shown_at: float | None = None
        self._last_epoch = 0
        self._last_now: float | None = None
        self._metrics = {"voiced": 0.0, "dropped": 0.0, "late": 0.0, "margin_p90": 0.0}
        # --- dub path (P5) ---
        self._rate_for = rate_for
        self._lead = lead_s
        self._preload_s = preload_s
        self._late_tol = late_tolerance_s
        self._max_live_lag = max_live_lag_s
        self._max_speed = max_speed
        self._unduck_tail = unduck_tail_s
        self._duck_gain = duck_gain
        self._duck_ramp = duck_ramp_s
        self._duck_latency = duck_latency_s
        self._max_in_flight = max_in_flight
        # Overlap policy, delayed mode (design 4.11): a next clip waits up to
        # overlap_wait_s for the playing one; beyond that the playing clip goes
        # to max_speed, and if the wait would still exceed overlap_max_s it
        # stops with an overlap_fade_s fade.
        self._overlap_wait = overlap_wait_s
        self._overlap_max = overlap_max_s
        self._overlap_fade = overlap_fade_s
        self._held: int | None = None          # next clip waiting behind the playing one
        self._playing_fit = 1.0                # speed factor of the playing clip
        self._overlap_sped = False
        self._dub_state: dict[int, str] = {}   # seg_id -> translated/synth/ready/
                                               # preloaded/playing/done/dropped/
                                               # skipped (jumped over by a seek,
                                               # or passed while the dub was off)
        # Lines the TTS could not take, asked again later: seg_id -> (mono time of
        # the next request, failed attempts). See retry_later.
        self._retry: dict[int, tuple[float, int]] = {}
        self._last_mono = 0.0
        self._clips: dict[int, object] = {}    # seg_id -> Clip
        self._clip_cache: dict[tuple, object] = {}  # (rstart, rend, tgt) -> Clip
        self._preloaded: int | None = None
        self._playing: int | None = None
        self._pacer_recovery_seg: int | None = None
        self._clip_paused = False
        self._expected_end: float = 0.0
        # Wall-clock (mono) bound of a recovery clip: with the picture held the
        # media clock is frozen, so its end cannot be detected from media time.
        self._recovery_mono_end: float = 0.0
        self._recovery_armed_mono: float = 0.0
        self._duck_target: float = 1.0
        self._margins: list[float] = []        # recent start margins for p90
        self._voiced = 0
        self._dub_dropped = 0
        self._last_prune: float | None = None

    def set_mode(self, mode: str) -> None:
        self._mode = mode
        self._held = None          # the overlap policy is delayed-mode only

    def set_subs(self, on: bool) -> list[object]:
        self._subs = on
        if not on and self._shown is not None:
            self._shown = None
            return [ClearSubtitle()]
        return []

    def upsert(self, seg: LiveSegment) -> None:
        self._segments[seg.seg_id] = seg
        if self._dub and self._dub_eligible(seg) and seg.seg_id not in self._dub_state:
            cached = self._clip_cache.get(self._cache_key(seg))
            if cached is not None:              # replay after a seek: reuse the clip
                self._clips[seg.seg_id] = cached
                seg.clip = cached
                self._dub_state[seg.seg_id] = "ready"
            else:
                self._dub_state[seg.seg_id] = "translated"

    # -- dub path (P5) ------------------------------------------------------

    def _dub_eligible(self, seg: LiveSegment) -> bool:
        return bool(seg.dub_ok and seg.text_tgt and seg.seg_id not in self._dropped)

    def _cache_key(self, seg: LiveSegment) -> tuple:
        return (round(seg.start, 2), round(seg.end, 2), seg.text_tgt)

    def segment_for_clip(self, seg_id: int, gen: int, clip: object) -> LiveSegment | None:
        seg = self._segments.get(seg_id)
        if seg is not None and seg.gen == gen and self._clips.get(seg_id) is clip:
            return seg
        return None

    def _slot_end(self, seg: LiveSegment) -> float:
        cap = seg.end + self._overhang
        nexts = [s.start for s in self._segments.values()
                 if s.start > seg.start and self._dub_eligible(s)]
        return min(cap, min(nexts)) if nexts else cap

    def _slot_len(self, seg: LiveSegment) -> float:
        return max(0.1, self._slot_end(seg) - seg.start)

    def set_lead(self, lead_s: float) -> None:
        self._lead = lead_s

    def set_duck_latency(self, seconds: float) -> None:
        self._duck_latency = seconds

    def clip_ready(self, seg_id: int, gen: int, clip: object | None,
                   reason: str | None = None) -> bool:
        """Consume a synthesized clip (or a failure) for a requested segment."""
        self._retry.pop(seg_id, None)
        seg = self._segments.get(seg_id)
        if seg is None or seg.gen != gen:
            return False
        state = self._dub_state.get(seg_id)
        if state == "skipped" and clip is not None:
            # A late result for a line a forward seek jumped over: the line
            # stays skipped (not ready, not counted), but the clip is kept so a
            # seek back re-arms it as "ready" from _clips or the cache instead
            # of asking the TTS again (with ElevenLabs a second paid call).
            self._store_clip(seg, clip)
            return False
        if state not in ("synth", "translated"):
            return False
        if clip is None:
            if not self._dub:
                # A request kept in flight through dub-off (set_dub) failed
                # while the dub is off: the line was never going to be voiced
                # then, so it is forgotten, not counted as a lost voice line,
                # and set_dub(True) asks for it again if it is still in time.
                self._dub_state.pop(seg_id, None)
                return False
            self._dub_state[seg_id] = "dropped"
            self._dub_dropped += 1
            return False
        self._store_clip(seg, clip)
        self._dub_state[seg_id] = "ready"
        return True

    def retry_later(self, seg_id: int, gen: int, *, delay_s: float,
                    max_failures: int | None = None) -> bool:
        """Put a requested line back in the queue instead of losing it.

        The translation can run minutes ahead of the picture, so a short network
        outage must not silence lines that are far from their moment. False when
        the line is needed too soon, or already failed ``max_failures`` times
        (None: the request never left, nothing to count): the caller then reports
        it lost. A line waiting here never holds the picture (``_dub_pending``).
        """
        seg = self._segments.get(seg_id)
        if (seg is None or seg.gen != gen or not self._dub or self._mode == "live"
                or self._dub_state.get(seg_id) != "synth" or self._last_now is None
                or seg.start - self._lead - self._last_now <= _RETRY_MIN_SLACK_S):
            return False
        failures = self._retry.get(seg_id, (0.0, 0))[1]
        if max_failures is not None:
            failures += 1
            if failures >= max_failures:
                return False
            delay_s *= 2 ** (failures - 1)
        self._retry[seg_id] = (self._last_mono + delay_s, failures)
        self._dub_state[seg_id] = "translated"
        return True

    def _store_clip(self, seg: LiveSegment, clip: object) -> None:
        """Attach ``clip`` to ``seg`` and remember it in the bounded clip cache."""
        self._clips[seg.seg_id] = clip
        seg.clip = clip
        self._clip_cache[self._cache_key(seg)] = clip
        while len(self._clip_cache) > _MAX_CLIP_CACHE:
            self._clip_cache.pop(next(iter(self._clip_cache)))    # oldest first

    def _still_voiceable(self, seg: LiveSegment, now: float | None) -> bool:
        """Whether a clip for ``seg`` could still be voiced at media time ``now``.

        Live mode tolerates up to the lag bound behind the sentence start;
        delayed mode needs the slot not to have ended yet.
        """
        if now is None:
            return True
        if self._mode == "live":
            return now - seg.start <= self._max_live_lag
        if now >= seg.end + self._overhang:
            return False        # the slot never extends past end + overhang: no scan
        if now < seg.start:
            return True         # nor ends before its start: no scan per waiting line
        return now < self._slot_end(seg)

    def _re_armable(self, seg: LiveSegment, now: float | None) -> bool:
        """Whether re-arming ``seg`` at ``now`` leads to a real voice line.

        Stricter than ``_still_voiceable``: in delayed mode ``_dub_actions``
        drops a "ready" clip as late once ``now > start - lead + late_tol``, so
        re-arming past that point only wastes a TTS request and adds a spurious
        lost voice line (the very count and paid call the seek fixes remove).
        The skip pass keeps using ``_still_voiceable`` (there, being generous
        is right); re-arming must use this tighter rule.
        """
        if now is None:
            return True
        if self._mode == "live":
            return self._still_voiceable(seg, now)
        return now < seg.start - self._lead + self._late_tolerance(seg)

    @property
    def dub_on(self) -> bool:
        return self._dub

    def set_dub(self, on: bool) -> list[object]:
        was_on = self._dub
        self._dub = on
        if on != was_on:
            self._retry.clear()
        actions: list[object] = []
        if not on:
            if self._playing is not None or self._preloaded is not None:
                actions.append(StopClip(0.18))
            self._abandon_clips()
            # Dub off: _dub_actions no longer runs, so it can neither voice nor
            # expire the queued lines; drained(), ready_until() and
            # startup_ready ignore the dub states while the dub is off, so no
            # line left here holds the auto-stop or the pacer. Drop the
            # never-spoken lines with nothing pending (translated, ready; the
            # preloaded/held clip went with _abandon_clips); done/dropped are
            # kept and no counter changes. A "synth" line keeps its state: its
            # TTS request is in flight and cannot be cancelled, and dropping it
            # threw the result away (clip_ready found no state) so that
            # set_dub(True) asked the TTS again, with ElevenLabs a second paid
            # call per toggled line. clip_ready keeps that result as "ready" (or
            # forgets a failure, uncounted); set_dub(True) re-arms the lines
            # still in time and skips the others.
            for seg_id in [sid for sid, st in self._dub_state.items()
                           if st in _ACTIVE_DUB and st != "synth"]:
                self._dub_state.pop(seg_id, None)
            if self._duck_target != 1.0:
                self._duck_target = 1.0
                actions.append(Duck(1.0))
            return actions
        if was_on:
            # Already on: no dub-off dropped or kept anything to re-arm, and the
            # skip pass below would wrongly skip a line legitimately waiting
            # past its re-arm point (a slow request still inside its slot).
            return actions
        # Only sentences that can still be voiced: past ones would expire at once
        # and be counted as lost voice lines that were never really missed. A
        # cached clip re-arms as "ready" (no second TTS request), like on_seek.
        # A line a forward seek skipped re-arms like an absent one: a seek back
        # while the dub was off could not re-arm it (on_seek only does with the
        # dub on), and left "skipped" it would never be voiced again.
        for seg in self._segments.values():
            state = self._dub_state.get(seg.seg_id)
            if state in ("synth", "ready"):
                # Kept through the dub-off: a request still in flight, or the
                # clip it delivered meanwhile. Still re-armable, it keeps its
                # state (no second TTS request). Past that point it could only
                # expire or be dropped as late, a lost voice line although the
                # dub was off when its moment came: it is skipped instead, as a
                # forward seek skips it (not active, not counted); a late clip
                # is still kept by clip_ready, and a seek back re-arms it from
                # _clips.
                if not self._re_armable(seg, self._last_now):
                    self._dub_state[seg.seg_id] = "skipped"
            elif (state in (None, "skipped") and self._dub_eligible(seg)
                    and self._re_armable(seg, self._last_now)):
                self._dub_state[seg.seg_id] = (
                    "ready" if seg.seg_id in self._clips else "translated")
        return actions

    def _finish_playing(self) -> None:
        if self._playing is not None:
            self._dub_state[self._playing] = "done"
            if self._pacer_recovery_seg == self._playing:
                self._pacer_recovery_seg = None
            self._playing = None
        self._clip_paused = False

    @property
    def pacer_recovery_pending(self) -> bool:
        return self._pacer_recovery_seg is not None

    def _next_ready(self, now: float, pacer_paused: bool = False) -> LiveSegment | None:
        live = self._mode == "live"
        cands = [s for s in self._segments.values()
                 if self._dub_state.get(s.seg_id) == "ready"
                 and (s.start >= now - (self._max_live_lag if live
                                        else self._late_tolerance(s)) or
                      (pacer_paused and s.seg_id == self._pacer_recovery_seg))]
        return min(cands, key=lambda s: s.start) if cands else None

    def _imminent_clip(self, now: float) -> bool:
        # A clip held behind the previous one is due already: keep the duck.
        held_due = (self._held is not None
                    and self._dub_state.get(self._held) in ("ready", "preloaded"))
        return held_due or any(
            self._dub_state.get(s.seg_id) in ("ready", "preloaded")
            and 0.0 <= s.start - now <= 0.6 for s in self._segments.values())

    def _abandon_clips(self) -> None:
        """Clear the clip pointers and finalize their segments' dub state.

        A seek, an epoch change or dub-off abandons the clip in flight and clears
        the pointers; without finalizing the per-segment state a "playing" segment
        would orphan in an active dub state. No _dub_actions loop reaches a
        "playing" state once _playing is None (the only "playing" -> "done"
        transition needs _playing to point at it), so drained() would stay false
        forever (the intermittent auto-stop hang after a seek past a speaking
        clip). The interrupted "playing" clip has already been spoken -> "done"
        (the voiced count stays). A "preloaded" or held clip was never spoken:
        drop it from the dub state (not "done", so it is not counted spoken, and
        not left active, which would orphan drained() at dub-off where
        _dub_actions no longer runs). on_seek and set_dub(True) re-arm it if it
        is still in time.
        """
        if self._playing is not None and self._dub_state.get(self._playing) == "playing":
            self._dub_state[self._playing] = "done"
        for seg_id in (self._preloaded, self._held):
            if seg_id is not None and self._dub_state.get(seg_id) in _ACTIVE_DUB:
                self._dub_state.pop(seg_id, None)
        self._playing = self._preloaded = None
        self._pacer_recovery_seg = None
        self._held = None
        self._clip_paused = False

    def _dub_reset(self) -> list[object]:
        """Stop any clip and unduck (epoch change / seek)."""
        actions: list[object] = []
        if self._playing is not None or self._preloaded is not None:
            actions.append(StopClip(0.0))
        self._abandon_clips()
        if self._duck_target != 1.0:
            self._duck_target = 1.0
            actions.append(Duck(1.0))
        return actions

    def _late_tolerance(self, seg: LiveSegment) -> float:
        """How long after its lead time a delayed clip may still start.

        A clip held behind a playing one gets the overlap budget on top: the
        overlap policy guarantees the device is free within overlap_max_s.
        """
        if seg.seg_id == self._held:
            return self._late_tol + self._overlap_max
        return self._late_tol

    def _overlap_actions(self, now: float, main_speed: float) -> list[object]:
        """Delayed mode: the next sentence is due while a clip still plays."""
        cur = self._segments.get(self._playing) if self._playing is not None else None
        if cur is None:
            return []
        nexts = [s for s in self._segments.values()
                 if s.start > cur.start and self._dub_state.get(s.seg_id) == "ready"]
        if not nexts:
            return []
        nxt = min(nexts, key=lambda s: s.start)
        if now < nxt.start - self._lead:
            return []
        self._held = nxt.seg_id
        actions: list[object] = []
        remaining = self._expected_end - now
        if (remaining > self._overlap_wait and not self._overlap_sped
                and self._playing_fit < self._max_speed):
            # Speed the playing clip up: the audio left plays in less media time.
            remaining = remaining * self._playing_fit / self._max_speed
            self._playing_fit = self._max_speed
            self._expected_end = now + remaining
            self._overlap_sped = True
            actions.append(ClipSpeed(self._max_speed * main_speed))
        if remaining > self._overlap_max or now >= self._expected_end + 0.2:
            # Still too long (or running past its estimate): fade it out so the
            # next sentence is not lost.
            actions.append(StopClip(self._overlap_fade))
            self._finish_playing()
        return actions

    def _dub_freeze(self) -> list[object]:
        """Pause a playing clip while the media clock is invalid (load/seek)."""
        if self._playing is not None and not self._clip_paused:
            self._clip_paused = True
            return [PauseClip()]
        return []

    def _dub_actions(self, now: float, mono: float, main_running: bool,
                     main_speed: float, voice_state: str,
                     pacer_paused: bool = False) -> list[object]:
        actions: list[object] = []
        live = self._mode == "live"
        self._last_mono = mono
        # Safety net: a recovery armed but never reaching "playing" (a lost
        # preload/expire path) must not pin the pacer forever. Past a wall-clock
        # bound, release it so _run_pacer can resume and the session can drain.
        if (self._pacer_recovery_seg is not None
                and self._pacer_recovery_seg != self._playing
                and mono - self._recovery_armed_mono > _RECOVERY_ARM_TIMEOUT_S):
            rec = self._pacer_recovery_seg
            self._pacer_recovery_seg = None
            if self._preloaded == rec:
                self._preloaded = None
                actions.append(StopClip(0.0))
            if self._held == rec:
                # The recovery clip may also be the one held behind the previous
                # voice line: release it as the late-drop pass does, or drained()
                # (False while _held is set) blocks the auto-stop forever.
                self._held = None
            if self._dub_state.get(rec) in _ACTIVE_DUB:
                self._dub_state[rec] = "dropped"
                self._dub_dropped += 1
                actions.append(Drop(rec, "late"))
        # Pause/resume the playing clip with the main transport, then detect end.
        if self._playing is not None:
            recovery_playing = (self._playing == self._pacer_recovery_seg
                                and pacer_paused)
            if recovery_playing and (voice_state == "idle"
                                     or mono >= self._recovery_mono_end):
                # Ended, or its end-of-file marker was lost: the wall-clock bound
                # keeps the recovery (and the pacer waiting for it) from hanging.
                if voice_state != "idle":
                    actions.append(StopClip(0.0))
                self._finish_playing()
            elif not main_running and not recovery_playing:
                if not self._clip_paused:
                    self._clip_paused = True
                    actions.append(PauseClip())
            elif self._clip_paused and not recovery_playing:
                if now < self._expected_end:
                    self._clip_paused = False
                    actions.append(ResumeClip())
                else:
                    actions.append(StopClip(0.0))
                    self._finish_playing()
            elif voice_state == "idle":
                self._finish_playing()
            elif now >= self._expected_end + 1.0:
                actions.append(StopClip(0.0))
                self._finish_playing()
        if (not live and self._playing is not None and main_running
                and self._playing != self._pacer_recovery_seg):
            actions.extend(self._overlap_actions(now, main_speed))
        # Request TTS for translated segments still inside their slot; also let a
        # "synth" that never produced a result expire, so a stuck or rejected
        # request cannot leave a permanent coverage hole (the pacer then waits
        # only for requests that can still arrive).
        in_flight = sum(1 for st in self._dub_state.values() if st == "synth")
        for seg in sorted(self._segments.values(), key=lambda s: s.start):
            st = self._dub_state.get(seg.seg_id)
            if st not in ("translated", "synth"):
                continue
            if not self._still_voiceable(seg, now):
                # The voice was not ready in time (never requested, or the TTS
                # too slow): report it instead of dropping it silently.
                actions.append(Drop(seg.seg_id, "expired"))
                self._dub_state[seg.seg_id] = "dropped"
                self._dub_dropped += 1
                self._retry.pop(seg.seg_id, None)
                continue
            if st == "synth":
                continue                      # already requested, awaiting a result
            if (mono < self._retry.get(seg.seg_id, (0.0, 0))[0]
                    and seg.start - self._lead - now > _RETRY_MIN_SLACK_S):
                continue                      # its turn comes later (retry_later)
            if in_flight >= self._max_in_flight:
                continue
            rate = int(self._rate_for(seg.text_tgt, self._slot_len(seg)))
            if live:
                deadline = mono + max(0.5, seg.start + self._max_live_lag - now)
            else:
                # The deadline only bounds the network wait; the media-time "late"
                # rule below protects sync. While the picture is paused (the pacer
                # holding for coverage) there is no rush, so give TTS real time
                # instead of a sub-second deadline the first clip can never meet.
                floor = 0.5 if main_running else 4.0
                deadline = mono + max(floor, (seg.start - self._lead - now) / max(main_speed, 0.1))
            actions.append(RequestTts(seg.seg_id, seg.gen, seg.text_tgt, rate, deadline))
            self._dub_state[seg.seg_id] = "synth"
            in_flight += 1
        # Drop clips that missed their window (late in delayed, too far behind in live).
        for seg in list(self._segments.values()):
            if self._dub_state.get(seg.seg_id) not in ("ready", "preloaded"):
                continue
            if live:
                too_late, reason = now - seg.start > self._max_live_lag, "lag"
            else:
                too_late = now > seg.start - self._lead + self._late_tolerance(seg)
                reason = "late"
            if too_late:
                # A clip late only because the pacer held the picture can still
                # be voiced (recovery) while the picture stays held. Only a clip
                # that is actually late, within the freshness bound, and only with
                # the voice device free: a paused clip occupying it would never let
                # the recovery start, and the pacer waits for the recovery.
                recover_late = (pacer_paused and not live and self._playing is None
                                and now - seg.start <= self._max_live_lag)
                if recover_late:
                    if self._pacer_recovery_seg is None:
                        self._pacer_recovery_seg = seg.seg_id
                        self._recovery_armed_mono = mono
                    if (self._preloaded is not None
                            and self._preloaded != self._pacer_recovery_seg):
                        # The device holds a later clip that can neither start
                        # (picture held, not the recovery) nor expire (clock
                        # frozen), so the recovery could never preload and the
                        # pacer would wait for it forever: unload it (it stays
                        # "ready" and preloads again after the recovery).
                        self._dub_state[self._preloaded] = "ready"
                        self._preloaded = None
                        actions.append(StopClip(0.0))
                    continue
                if self._preloaded == seg.seg_id:
                    # The clip was loaded into the voice device: stop it so the
                    # device returns to idle, otherwise the session's voice_state
                    # stays "preloaded" forever and no further clip can start.
                    self._preloaded = None
                    actions.append(StopClip(0.0))
                actions.append(Drop(seg.seg_id, reason))
                self._dub_state[seg.seg_id] = "dropped"
                self._dub_dropped += 1
                if self._held == seg.seg_id:
                    self._held = None
                if self._pacer_recovery_seg == seg.seg_id:
                    # A clip armed for pacer recovery then dropped (the hold
                    # ended: user pause, another clip started, pacer resumed)
                    # must release the recovery pointer, or drained() stays false
                    # and _run_pacer stays blocked (pacer_recovery_pending) for
                    # the rest of the session.
                    self._pacer_recovery_seg = None
        # Preload the next ready clip when the voice device is free.
        if voice_state == "idle" and self._preloaded is None and self._playing is None:
            cand = self._next_ready(now, pacer_paused)
            if cand is not None:
                if live:
                    # On a file the pipeline runs ahead of playback, so a clip is
                    # often ready before its sentence. It waits for it (preload
                    # within preload_s) instead of playing as soon as the device is
                    # free, which drifted the voice seconds ahead of the picture.
                    # Late clips keep the FIFO catch-up up to the lag bound.
                    ready_to_preload = (cand.start - self._preload_s <= now
                                        and now - cand.start <= self._max_live_lag)
                else:
                    ready_to_preload = (cand.start - self._preload_s <= now
                                        < cand.start - self._lead
                                        + self._late_tolerance(cand)
                                        or (pacer_paused
                                            and cand.seg_id == self._pacer_recovery_seg))
                if ready_to_preload:
                    clip = self._clips[cand.seg_id]
                    actions.append(PreloadClip(cand.seg_id, clip.path,
                                               getattr(clip, "voice_start_s", 0.0)))
                    self._dub_state[cand.seg_id] = "preloaded"
                    self._preloaded = cand.seg_id
        # Duck ahead of the preloaded clip so the attenuation is complete when the
        # voice becomes audible; a clip that is already late ducks at once.
        if self._preloaded is not None:
            seg = self._segments[self._preloaded]
            if (now >= seg.start - self._duck_latency - self._duck_ramp
                    and self._duck_target != self._duck_gain):
                self._duck_target = self._duck_gain
                actions.append(Duck(self._duck_gain))
        # Start the preloaded clip (at its lead time in delayed, at once in live).
        if self._preloaded is not None and voice_state == "preloaded":
            seg = self._segments[self._preloaded]
            clip = self._clips[seg.seg_id]
            slot_len = self._slot_len(seg)
            audible = getattr(clip, "audible_s", slot_len) or slot_len
            if live:
                start_now = now >= seg.start - self._lead   # never ahead of its sentence
                fit = min(self._max_speed, max(1.0, 1.0 + (now - seg.start) / 8.0))
                base = now
            else:
                start_now = (now >= seg.start - self._lead
                             or (pacer_paused and seg.seg_id == self._pacer_recovery_seg))
                fit = min(self._max_speed, max(1.0, audible / slot_len))
                # A clip started after its sentence (recovery, or held behind the
                # previous clip) ends from now, not from the sentence start.
                base = (now if seg.seg_id == self._pacer_recovery_seg
                        else max(now, seg.start))
            if start_now and (main_running or (pacer_paused
                                               and seg.seg_id == self._pacer_recovery_seg)):
                actions.append(StartClip(seg.seg_id, fit * main_speed))
                self._playing = seg.seg_id
                self._preloaded = None
                self._clip_paused = False
                self._dub_state[seg.seg_id] = "playing"
                self._playing_fit = fit
                self._overlap_sped = False
                if self._held == seg.seg_id:
                    self._held = None
                self._expected_end = base + audible / max(fit, 0.1)
                self._recovery_mono_end = mono + audible / max(fit, 0.1) + 1.0
                self._voiced += 1
                self._margins.append(seg.start - self._lead - now)
                self._margins = self._margins[-32:]
        # Unduck after the clip ends, unless another clip is imminent.
        if self._playing is None and self._duck_target != 1.0 and not self._imminent_clip(now):
            if now >= self._expected_end + self._unduck_tail - self._duck_latency:
                self._duck_target = 1.0
                actions.append(Duck(1.0))
        return actions

    def _caption_ready(self, seg: LiveSegment) -> bool:
        return seg.seg_id not in self._dropped and (
            seg.text_tgt is not None or seg.italic)

    def _caption_text(self, seg: LiveSegment) -> str:
        if seg.italic or seg.text_tgt is None:
            return seg.text_src
        return seg.text_tgt

    def _grace(self) -> float:
        return _GRACE.get(self._mode, 1.5)

    def _show_time(self, seg: LiveSegment) -> float:
        return max(seg.start, self._arrival.get(seg.seg_id, seg.start))

    def _clear_time(self, seg: LiveSegment) -> float:
        return max(seg.end + _CAPTION_CLEAR_TAIL_S,
                   self._show_time(seg) + _SUB_MIN_DISPLAY_S)

    def _visible(self, now: float):
        best = None
        for seg in self._segments.values():
            if not self._caption_ready(seg):
                continue
            show = self._show_time(seg)
            if show > now:
                continue
            if now >= self._clear_time(seg):
                continue
            if show >= seg.end + self._grace():
                continue  # arrived too late to be worth showing
            if best is None or show > self._show_time(best):
                best = seg
        if best is None:
            return None
        pages = paginate_caption(self._caption_text(best), best.start, best.end)
        if not pages:
            return None
        page_idx = 0
        for i, (ps, pe) in enumerate((p[0], p[1]) for p in pages):
            if now >= ps:
                page_idx = i
            if ps <= now < pe:
                page_idx = i
                break
        return best, page_idx, pages[page_idx][2]

    def tick(self, now: float | None, mono: float = 0.0, *, main_running: bool = True,
             main_speed: float = 1.0, voice_state: str = "idle",
             clock_epoch: int = 0, pacer_paused: bool = False) -> list[object]:
        actions: list[object] = []
        if now is None:  # invalid clock (loading / seeking)
            if self._shown is not None:
                self._shown = None
                actions.append(ClearSubtitle())
            if self._dub:
                actions.extend(self._dub_freeze())
            return actions
        if (clock_epoch != self._last_epoch and self._last_now is not None
                and abs(now - self._last_now) > 1.0):
            actions.extend(self.on_seek(now, 0))
        self._last_epoch = clock_epoch
        self._last_now = now
        # Caption path (only when subtitles are on).
        if self._subs:
            for seg in self._segments.values():
                if seg.seg_id not in self._arrival and self._caption_ready(seg):
                    self._arrival[seg.seg_id] = now
            visible = self._visible(now)
            if visible is None:
                if self._shown is not None:
                    self._shown = None
                    actions.append(ClearSubtitle())
            else:
                seg, page_idx, lines = visible
                key = (seg.seg_id, page_idx)
                if key != self._shown:
                    self._shown = key
                    self._shown_at = now
                    actions.append(ShowSubtitle(
                        seg.seg_id,
                        caption_ass(lines, font_px=self._font_px, italic=seg.italic)))
        elif self._shown is not None:
            self._shown = None
            actions.append(ClearSubtitle())
        # Dub path (independent of subtitles).
        if self._dub:
            actions.extend(self._dub_actions(now, mono, main_running, main_speed,
                                             voice_state, pacer_paused))
        if (self._last_prune is None or abs(now - self._last_prune) >= 1.0
                or len(self._segments) > _MAX_SEGMENTS):
            self._last_prune = now
            self._prune(now)
        return actions

    def _prune(self, now: float) -> None:
        """Forget finished segments far behind the playhead (memory bound)."""
        busy = {self._playing, self._preloaded, self._held, self._pacer_recovery_seg,
                self._shown[0] if self._shown is not None else None}

        def finished(seg: LiveSegment) -> bool:
            return (seg.seg_id not in busy
                    and self._dub_state.get(seg.seg_id) not in _ACTIVE_DUB)

        old = [s.seg_id for s in self._segments.values()
               if s.end < now - _KEEP_HISTORY_S and finished(s)]
        excess = len(self._segments) - len(old) - _MAX_SEGMENTS
        if excess > 0:
            behind = sorted((s for s in self._segments.values()
                             if s.end < now and finished(s) and s.seg_id not in old),
                            key=lambda s: s.end)
            old.extend(s.seg_id for s in behind[:excess])
        for seg_id in old:
            del self._segments[seg_id]
            self._arrival.pop(seg_id, None)
            self._dropped.discard(seg_id)
            self._dub_state.pop(seg_id, None)
            self._clips.pop(seg_id, None)

    def _dub_pending(self, seg: LiveSegment) -> bool:
        """Whether this segment's dubbed clip can still arrive (dub on).

        "translated"/"synth" are still coming; every other state (ready,
        preloaded, playing, done, dropped) is resolved, so a dropped or rejected
        clip never leaves a permanent hole that stalls the pacer. Nor does a line
        waiting for the TTS to answer again.
        """
        return (self._dub and self._dub_eligible(seg) and seg.seg_id not in self._retry
                and self._dub_state.get(seg.seg_id) in ("translated", "synth"))

    def ready_until(self, now: float) -> float:
        """End of the translated coverage ahead of ``now`` (design 5.5).

        One decode, one ASR and one MT thread emit segments in media order, so
        a gap between segments already here (or before the first one) is
        silence, not speech still being processed: it is covered. Coverage
        stops at a segment whose dubbed clip is still coming (the FilePacer
        waits for the voice, not just the subtitle) and after the last segment,
        where nothing is known yet. Stopping at every silence longer than a
        small gap held the delayed-mode video until the whole file was done.
        """
        coverage = now
        for seg in sorted(self._segments.values(), key=lambda s: s.start):
            if seg.end <= now:
                continue
            if self._dub_pending(seg):
                return max(now, seg.start)       # the silence before it is covered
            coverage = max(coverage, seg.end)
        return coverage

    @property
    def startup_ready(self) -> bool:
        """Whether at least one initial unit can be presented without a hole."""
        resolved = {"ready", "preloaded", "playing", "done", "dropped", "skipped"}
        for seg in sorted(self._segments.values(), key=lambda item: item.start):
            if not self._caption_ready(seg):
                continue
            if (self._dub and self._dub_eligible(seg) and seg.seg_id not in self._retry
                    and self._dub_state.get(seg.seg_id) not in resolved):
                continue
            return True
        return False

    def drained(self, now: float | None) -> bool:
        """Whether nothing is left to show, synthesize or voice at media time ``now``.

        Used by the soft auto-stop at end of source: True only when no clip is
        playing, preloaded, held or in pacer recovery, no dubbed line is still
        translating/synthesizing/ready, and every caption's display window has
        already elapsed (``now`` past ``_clear_time``, so the last subtitle kept
        its ``_SUB_MIN_DISPLAY_S`` minimum before the stop clears the overlay).
        ``now`` is None (invalid clock) is never drained. The dub, which finishes
        last, is the gate that keeps a stop from cutting queued voice lines short.
        """
        if now is None:
            return False
        if (self._playing is not None or self._preloaded is not None
                or self._held is not None or self._pacer_recovery_seg is not None):
            return False
        for seg in self._segments.values():
            if self._dub and self._dub_state.get(seg.seg_id) in _ACTIVE_DUB:
                return False
            if self._subs and self._caption_ready(seg) and self._clear_time(seg) > now:
                return False
        return True

    def on_seek(self, now: float, gen: int, *, restart: bool = False) -> list[object]:
        """Reset presentation state for a seek to ``now``.

        ``restart`` is True when the producers restart decoding from this point
        (a seek outside coverage): they will emit the rest of the file again with
        new segment ids, so the segments after ``now`` are superseded and dropped
        here. Otherwise the same sentence would exist twice, requested from TTS
        and voiced twice. Clips stay in the timing/text cache for reuse.
        """
        self._last_now = now
        actions: list[object] = []
        if self._shown is not None:
            self._shown = None
            actions.append(ClearSubtitle())
        self._retry.clear()
        if self._dub:
            actions.extend(self._dub_reset())    # stop any clip, unduck
        if restart:
            self._forget_after(now)
        # Let the remaining segments after the new position show again.
        for seg in self._segments.values():
            if seg.end > now:
                self._arrival.pop(seg.seg_id, None)
                self._dropped.discard(seg.seg_id)
        if self._dub:
            # Segments that a real voice line can still reach from the new
            # position play again: ready if the clip is cached, else re-request.
            # `_re_armable` is tighter than the skip pass below: in live it is
            # the lag bound (a line is voiced up to max_live_lag after its
            # start, so a seek back inside the lag recovers a skipped line); in
            # delayed it stops before the "late" drop point, so a seek back into
            # `[end, end + overhang)` does not re-arm a line that _dub_actions
            # would immediately drop as late (a spurious lost line and, without
            # a cached clip, a wasted paid TTS request).
            for seg in self._segments.values():
                if self._dub_eligible(seg) and self._re_armable(seg, now):
                    if self._dub_state.get(seg.seg_id) != "synth":
                        self._dub_state[seg.seg_id] = (
                            "ready" if seg.seg_id in self._clips else "translated")
                    # An in-flight request retains its original gen and filename.
                    # Reissuing it races os.replace and wastes a network request.
            # Lines a forward seek jumped over were skipped by the user, not
            # lost: take them out of the queue without counting them. Left
            # active, the late/expired passes reported each one as a lost voice
            # line and inflated the said/lost summary. A late TTS result keeps
            # its clip but leaves the line skipped (clip_ready); a seek back
            # re-arms them (loop above).
            for seg in self._segments.values():
                if (self._dub_state.get(seg.seg_id) in ("translated", "synth", "ready")
                        and not self._still_voiceable(seg, now)):
                    self._dub_state[seg.seg_id] = "skipped"
        return actions

    def _forget_after(self, now: float) -> None:
        """Drop every segment ending after ``now`` and its per-segment state."""
        for seg_id in [s.seg_id for s in self._segments.values() if s.end > now]:
            del self._segments[seg_id]
            self._arrival.pop(seg_id, None)
            self._dropped.discard(seg_id)
            self._dub_state.pop(seg_id, None)
            self._clips.pop(seg_id, None)

    def covers(self, now: float) -> bool:
        """Whether a seek target already has a translated/caption fallback segment."""
        return any(s.start <= now < s.end and self._caption_ready(s)
                   for s in self._segments.values())

    def on_discontinuity(self, now: float) -> list[object]:
        # Drop the slots already passed; keep the ASR (caller's concern).
        actions: list[object] = []
        for seg in self._segments.values():
            if seg.end < now and seg.seg_id not in self._dropped:
                self._dropped.add(seg.seg_id)
                actions.append(Drop(seg.seg_id, "late"))
                if self._pacer_recovery_seg == seg.seg_id:
                    self._pacer_recovery_seg = None
        if self._shown is not None and self._shown[0] in self._dropped:
            self._shown = None
            actions.append(ClearSubtitle())
        return actions

    def metrics(self) -> dict[str, float]:
        return {
            "voiced": float(self._voiced),
            "dropped": float(len(self._dropped) + self._dub_dropped),
            "late": float(self._dub_dropped),
            "voice_dropped": float(self._dub_dropped),   # voice lines only
            "margin_p90": _percentile(self._margins, 90),
        }
