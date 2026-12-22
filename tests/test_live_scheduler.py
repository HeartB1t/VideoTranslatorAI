import unittest

from types import SimpleNamespace

from videotranslator.live_scheduler import (
    ClearSubtitle,
    ClipSpeed,
    Drop,
    DubScheduler,
    Duck,
    DuckEnvelope,
    FadeRamp,
    LiveSegment,
    PauseClip,
    PreloadClip,
    RequestTts,
    ResumeClip,
    ShowSubtitle,
    StartClip,
    StopClip,
    ass_escape,
    caption_ass,
    paginate_caption,
    wrap_caption,
)


def _clip(path="c.mp3", *, audible=1.8, vstart=0.1):
    return SimpleNamespace(path=path, audible_s=audible, voice_start_s=vstart)


def _dub_sched(**kw):
    opts = dict(mode="delayed", dub=True, subs=False, lead_s=0.25, preload_s=1.5,
                late_tolerance_s=0.5, duck_gain=0.3, duck_ramp_s=0.2,
                duck_latency_s=0.4, overhang_s=0.6, rate_for=lambda t, s: 10)
    opts.update(kw)
    return DubScheduler(**opts)


def _types(actions):
    return [type(a).__name__ for a in actions]

WJ = "⁠"


def _seg(seg_id, start, end, *, tgt=None, italic=False, src="hello"):
    return LiveSegment(seg_id, 0, start, end, src, text_tgt=tgt, italic=italic)


class WaitingLinesTests(unittest.TestCase):
    def test_many_waiting_lines_do_not_scan_each_other_every_tick(self):
        s = _dub_sched()
        for i in range(300):
            seg = _seg(i, 100.0 + 4 * i, 103.0 + 4 * i, tgt="ciao")
            seg.dub_ok = True
            s.upsert(seg)
        for action in s.tick(0.0, mono=0.0, voice_state="idle"):
            if isinstance(action, RequestTts):
                s.retry_later(action.seg_id, 0, delay_s=1000.0)
        s._max_in_flight = 0                    # the others wait too
        scans = []
        slot_end = s._slot_end
        s._slot_end = lambda seg: scans.append(seg) or slot_end(seg)
        s.tick(0.1, mono=0.1, voice_state="idle")
        self.assertEqual(scans, [])


class WrapCaptionTests(unittest.TestCase):
    def test_short_text_is_one_line(self):
        self.assertEqual(wrap_caption("hello world"), ["hello world"])

    def test_wraps_at_max_chars(self):
        lines = wrap_caption("aaaa bbbb cccc dddd", max_chars=9)
        self.assertTrue(all(len(line) <= 9 for line in lines))
        self.assertEqual(lines, ["aaaa bbbb", "cccc dddd"])

    def test_caps_at_max_lines(self):
        text = " ".join(["word"] * 40)
        self.assertLessEqual(len(wrap_caption(text, max_chars=10, max_lines=2)), 2)


class PaginateCaptionTests(unittest.TestCase):
    def test_short_caption_single_page(self):
        pages = paginate_caption("hello world", 0.0, 2.0)
        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0][0], 0.0)
        self.assertEqual(pages[0][1], 2.0)
        self.assertEqual(pages[0][2], ["hello world"])

    def test_long_caption_paginates_contiguously(self):
        text = " ".join(f"w{i}" for i in range(60))
        pages = paginate_caption(text, 0.0, 10.0)
        self.assertGreater(len(pages), 1)
        # contiguous coverage from start to end
        self.assertEqual(pages[0][0], 0.0)
        self.assertEqual(pages[-1][1], 10.0)
        for a, b in zip(pages, pages[1:]):
            self.assertAlmostEqual(a[1], b[0], places=6)
        # every page has at most two lines
        self.assertTrue(all(len(lines) <= 2 for _, _, lines in pages))

    def test_empty_text_no_pages(self):
        self.assertEqual(paginate_caption("   ", 0.0, 1.0), [])


class AssEscapeTests(unittest.TestCase):
    def test_backslash_gets_word_joiner(self):
        self.assertEqual(ass_escape("a\\nb"), "a\\" + WJ + "nb")

    def test_brace_is_escaped(self):
        self.assertEqual(ass_escape("{bold}"), "\\{bold}")

    def test_plain_text_unchanged(self):
        self.assertEqual(ass_escape("ciao mondo"), "ciao mondo")


class CaptionAssTests(unittest.TestCase):
    def test_style_and_line_break(self):
        out = caption_ass(["line one", "line two"], font_px=40, italic=False)
        self.assertTrue(out.startswith("{\\an2\\fs40\\bord2\\shad0}"))
        self.assertIn("line one\\Nline two", out)
        self.assertNotIn("{\\i1}", out)

    def test_italic_marks_fallback(self):
        out = caption_ass(["x"], font_px=48, italic=True)
        self.assertIn("{\\i1}", out)
        self.assertIn("\\fs48", out)

    def test_content_is_escaped(self):
        out = caption_ass(["a{b}"], font_px=40, italic=False)
        self.assertIn("a\\{b}", out)


class DubSchedulerCaptionTests(unittest.TestCase):
    def test_shows_then_clears_a_translated_caption(self):
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 1.0, 3.0, tgt="ciao"))
        self.assertEqual(sch.tick(0.5), [])
        acts = sch.tick(1.0)
        self.assertEqual(len(acts), 1)
        self.assertIsInstance(acts[0], ShowSubtitle)
        self.assertEqual(acts[0].seg_id, 0)
        self.assertIn("ciao", acts[0].ass)
        self.assertEqual(sch.tick(2.0), [])                 # unchanged
        acts = sch.tick(3.4)                                 # past clear time
        self.assertEqual([type(a).__name__ for a in acts], ["ClearSubtitle"])

    def test_next_caption_takes_over(self):
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 1.0, 3.0, tgt="uno"))
        sch.upsert(_seg(1, 3.0, 5.0, tgt="due"))
        sch.tick(1.0)
        acts = sch.tick(3.0)
        self.assertEqual(len(acts), 1)
        self.assertIsInstance(acts[0], ShowSubtitle)
        self.assertEqual(acts[0].seg_id, 1)

    def test_captions_off_clears_and_suppresses(self):
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 1.0, 3.0, tgt="ciao"))
        sch.tick(1.0)
        self.assertEqual([type(a).__name__ for a in sch.set_subs(False)], ["ClearSubtitle"])
        self.assertEqual(sch.tick(2.0), [])

    def test_fallback_line_is_italic_source_text(self):
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 1.0, 3.0, italic=True, src="untranslated"))
        acts = sch.tick(1.0)
        self.assertIn("untranslated", acts[0].ass)
        self.assertIn("{\\i1}", acts[0].ass)

    def test_untranslated_segment_is_not_shown(self):
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 1.0, 3.0))          # no tgt, not italic
        self.assertEqual(sch.tick(1.0), [])

    def test_invalid_clock_clears(self):
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 1.0, 3.0, tgt="ciao"))
        sch.tick(1.0)
        self.assertEqual([type(a).__name__ for a in sch.tick(None)], ["ClearSubtitle"])

    def test_ready_until_bridges_silence_between_emitted_sentences(self):
        # The pipeline emits sentences in media order, so the gap 5-8 s between
        # two sentences already here is silence, not speech still in progress.
        # Stopping there held the delayed-mode video until the whole file was
        # processed (the operator saw it stuck at 00:00 on a 44 min video).
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 1.0, 3.0, tgt="a"))
        sch.upsert(_seg(1, 3.0, 5.0, tgt="b"))
        sch.upsert(_seg(2, 8.0, 10.0, tgt="c"))   # silence before it
        self.assertEqual(sch.ready_until(1.0), 10.0)

    def test_ready_until_covers_leading_silence(self):
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 2.0, 4.0, tgt="a"))     # first speech at 2 s
        self.assertEqual(sch.ready_until(0.0), 4.0)

    def test_ready_until_ends_after_the_last_emitted_sentence(self):
        # What follows the last sentence is not known yet: never covered.
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 1.0, 3.0, tgt="a"))
        self.assertEqual(sch.ready_until(2.0), 3.0)
        self.assertEqual(sch.ready_until(5.0), 5.0)

    def test_on_seek_clears_and_reshows(self):
        sch = DubScheduler(mode="delayed")
        sch.upsert(_seg(0, 1.0, 3.0, tgt="ciao"))
        sch.tick(1.0)
        self.assertEqual([type(a).__name__ for a in sch.on_seek(0.0, 1)], ["ClearSubtitle"])
        acts = sch.tick(1.0)                        # shows again after the seek
        self.assertEqual([type(a).__name__ for a in acts], ["ShowSubtitle"])


class DubSchedulerDubPathTests(unittest.TestCase):
    def test_preloaded_clip_waits_for_resume_in_both_modes(self):
        for mode in ("live", "delayed"):
            s = _dub_sched(mode=mode)
            s.upsert(self._seg())
            s.clip_ready(0, 0, _clip())
            s.tick(4.8, main_running=False)
            acts = s.tick(4.8, main_running=False, voice_state="preloaded")
            self.assertNotIn("StartClip", _types(acts))
            acts = s.tick(4.8, main_running=True, voice_state="preloaded")
            self.assertIn("StartClip", _types(acts))

    def test_restart_seek_drops_segments_the_producers_will_emit_again(self):
        # A seek outside coverage restarts the decoder, which re-emits this span
        # with new ids: the superseded segment must go, so the sentence is not
        # requested (and voiced) twice.
        s = _dub_sched()
        s.upsert(LiveSegment(1, 0, 10.0, 12.0, "hello", text_tgt="ciao", dub_ok=True))
        s.tick(9.0, mono=100.0, voice_state="idle")           # old request in flight
        s.on_seek(5.0, 1, restart=True)
        s.upsert(LiveSegment(2, 1, 10.0, 12.0, "hello", text_tgt="ciao", dub_ok=True))
        reqs = [a for a in s.tick(9.0, mono=101.0, voice_state="idle")
                if isinstance(a, RequestTts)]
        self.assertEqual([r.seg_id for r in reqs], [2])
        self.assertEqual([seg.seg_id for seg in s._segments.values()
                          if seg.start <= 10.5 < seg.end], [2])
        # the old in-flight result is not accepted for a segment that is gone
        self.assertFalse(s.clip_ready(1, 0, _clip()))

    def test_restart_seek_reuses_an_identical_cached_clip(self):
        s = _dub_sched()
        s.upsert(LiveSegment(1, 0, 10.0, 12.0, "hello", text_tgt="ciao", dub_ok=True))
        s.tick(9.0, mono=100.0, voice_state="idle")
        s.clip_ready(1, 0, _clip())
        s.on_seek(5.0, 1, restart=True)
        s.upsert(LiveSegment(2, 1, 10.0, 12.0, "hello", text_tgt="ciao", dub_ok=True))
        self.assertEqual(s._dub_state.get(2), "ready")        # clip reused
        self.assertNotIn("RequestTts", _types(s.tick(9.0, mono=101.0,
                                                      voice_state="idle")))

    def test_restart_seek_keeps_segments_before_the_target(self):
        s = _dub_sched()
        s.upsert(LiveSegment(1, 0, 1.0, 3.0, "a", text_tgt="uno", dub_ok=True))
        s.upsert(LiveSegment(2, 0, 10.0, 12.0, "b", text_tgt="due", dub_ok=True))
        s.on_seek(5.0, 1, restart=True)
        self.assertEqual(sorted(s._segments), [1])

    def test_covered_seek_keeps_the_segments(self):
        s = _dub_sched()
        s.upsert(LiveSegment(1, 0, 10.0, 12.0, "hello", text_tgt="ciao", dub_ok=True))
        s.on_seek(10.5, 0)
        self.assertEqual(sorted(s._segments), [1])

    def test_seek_does_not_duplicate_an_inflight_request(self):
        s = _dub_sched()
        s.upsert(self._seg())
        s.tick(1.0)
        s.on_seek(4.0, 1)
        self.assertNotIn("RequestTts", _types(s.tick(4.0)))
        s.clip_ready(0, 0, _clip())
        self.assertIn("PreloadClip", _types(s.tick(4.0)))

    def _jumped_over(self, mode):
        """Three lines before a forward seek: a ready clip, a translated line and
        a request still in flight."""
        s = _dub_sched(mode=mode, max_live_lag_s=4.0)
        for sid, start in ((1, 10.0), (2, 20.0), (3, 30.0)):
            s.upsert(LiveSegment(sid, 0, start, start + 2.0, "a", text_tgt="uno",
                                 dub_ok=True))
        s.tick(9.0, mono=100.0, voice_state="idle")          # requests 1..3
        s.clip_ready(1, 0, _clip())                           # 1 ready, 2-3 in flight
        return s

    def test_forward_seek_skips_the_jumped_lines_without_counting_them_lost(self):
        # 30/09 acceptance test: a seek 60 s -> 150 s reported the 21 lines in
        # between as "lost (late)" and the summary said "lost 22".
        for mode in ("delayed", "live"):
            with self.subTest(mode=mode):
                s = self._jumped_over(mode)
                s.on_seek(50.0, 1)
                acts = s.tick(50.0, mono=101.0, voice_state="idle")
                acts += s.tick(51.0, mono=102.0, voice_state="idle")
                self.assertNotIn("Drop", _types(acts))
                self.assertEqual(s.metrics()["voice_dropped"], 0)
                self.assertFalse(s.clip_ready(2, 0, _clip()))   # late result ignored
                self.assertEqual(s.metrics()["voice_dropped"], 0)
                self.assertTrue(s.drained(51.0))

    def test_backward_seek_re_arms_the_skipped_lines(self):
        s = self._jumped_over("delayed")
        s.on_seek(50.0, 1)
        s.tick(50.0, mono=101.0, voice_state="idle")
        s.on_seek(8.0, 2)
        self.assertEqual(s._dub_state.get(1), "ready")         # cached clip again
        self.assertEqual(s._dub_state.get(2), "translated")

    def test_late_clip_for_a_skipped_line_is_kept_for_a_seek_back(self):
        # Review of 30/09: a TTS result landing for a line a forward seek had
        # jumped over was refused AND not cached, so a seek back over it asked
        # the TTS again: with ElevenLabs a second paid call for the same text.
        # The clip must be kept (line still "skipped", not counted) and reused.
        for mode in ("delayed", "live"):
            with self.subTest(mode=mode):
                s = self._jumped_over(mode)
                s.on_seek(50.0, 1)
                s.tick(50.0, mono=101.0, voice_state="idle")
                self.assertEqual(s._dub_state.get(2), "skipped")
                self.assertFalse(s.clip_ready(2, 0, _clip("late.mp3")))
                self.assertEqual(s._dub_state.get(2), "skipped")   # not "ready"
                self.assertIn(2, s._clips)                         # but kept
                self.assertTrue(s.drained(51.0))
                self.assertEqual(s.metrics()["voice_dropped"], 0)
                s.on_seek(18.0, 2)                                 # back over it
                self.assertEqual(s._dub_state.get(2), "ready")
                acts = s.tick(18.6, mono=102.0, voice_state="idle")
                self.assertNotIn(2, [a.seg_id for a in acts if isinstance(a, RequestTts)])
                self.assertEqual([a.seg_id for a in acts if isinstance(a, PreloadClip)], [2])

    def test_skipped_lines_are_re_armed_when_the_voice_comes_back(self):
        # Review of 30/09: seek forward (lines skipped) -> voice off -> seek
        # back (dub off: on_seek does not re-arm) -> voice on. set_dub(True)
        # only re-armed lines absent from the dub state, and "skipped" is in
        # it, so those lines stayed skipped for the rest of the session.
        for mode in ("delayed", "live"):
            with self.subTest(mode=mode):
                s = self._jumped_over(mode)
                s.on_seek(50.0, 1)
                s.tick(50.0, mono=101.0, voice_state="idle")
                s.set_dub(False)
                s.on_seek(8.0, 2)
                self.assertEqual(s._dub_state.get(1), "skipped")   # dub off: untouched
                s.set_dub(True)
                self.assertEqual(s._dub_state.get(1), "ready")     # cached clip
                self.assertEqual(s._dub_state.get(2), "translated")
                self.assertEqual(s._dub_state.get(3), "translated")
                acts = s.tick(8.6, mono=102.0, voice_state="idle")
                armed = sorted({a.seg_id for a in acts
                                if isinstance(a, (RequestTts, PreloadClip))})
                self.assertEqual(armed, [1, 2, 3])

    def test_live_seek_back_within_the_lag_recovers_a_skipped_line(self):
        # Review of 30/09: on_seek re-armed with `end > now` while it skips
        # with `_still_voiceable`. In live mode a line is voiceable up to
        # max_live_lag after its start (catch-up), so a skipped line reached
        # again by a seek back past its end but inside the lag stayed skipped.
        s = self._jumped_over("live")              # 1: 10-12 s, clip ready
        s.on_seek(50.0, 1)
        s.tick(50.0, mono=101.0, voice_state="idle")
        self.assertEqual(s._dub_state.get(1), "skipped")
        s.on_seek(13.0, 2)                         # 3 s after its start, past its end
        self.assertEqual(s._dub_state.get(1), "ready")
        self.assertEqual(s._dub_state.get(2), "translated")
        acts = s.tick(13.0, mono=102.0, voice_state="idle")
        self.assertEqual([a.seg_id for a in acts if isinstance(a, PreloadClip)], [1])

    def test_seek_back_to_a_line_no_longer_voiceable_keeps_it_skipped(self):
        # Guard for the change above: a line whose moment is really gone (past
        # the delayed slot, or beyond the live lag) is not re-armed by a seek
        # back, so it cannot expire at once and be counted as a lost voice line.
        for mode, now in (("delayed", 13.0), ("live", 14.5)):
            with self.subTest(mode=mode, now=now):
                s = self._jumped_over(mode)
                s.on_seek(50.0, 1)
                s.tick(50.0, mono=101.0, voice_state="idle")
                s.on_seek(now, 2)
                self.assertEqual(s._dub_state.get(1), "skipped")
                acts = s.tick(now, mono=102.0, voice_state="idle")
                self.assertNotIn("Drop", _types(acts))
                self.assertEqual(s.metrics()["voice_dropped"], 0)

    def test_small_live_seek_keeps_a_line_still_in_the_lag(self):
        s = _dub_sched(mode="live", max_live_lag_s=4.0)
        s.upsert(self._seg(start=10.0, end=12.0))
        s.tick(9.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())
        s.on_seek(11.0, 1)                                     # 1 s after its start
        self.assertEqual(s._dub_state.get(0), "ready")
        self.assertIn("PreloadClip", _types(s.tick(11.0, mono=101.0, voice_state="idle")))

    def test_delayed_seek_back_into_the_overhang_window_keeps_skipped(self):
        # Regression (2nd review, 30/09): a delayed seek back into the window
        # [end, end + overhang) re-armed a skipped line that _dub_actions then
        # dropped as "late", restoring the inflated lost count (and, with no
        # cached clip, a wasted paid TTS request). _re_armable stops re-arming
        # before the late-drop point, so the line stays skipped.
        # seg 1 (10-12 s) has a cached clip; seg 2 (20-22 s) is still in flight.
        for target, seg_id in ((12.3, 1), (22.3, 2)):
            with self.subTest(target=target, seg_id=seg_id):
                s = self._jumped_over("delayed")
                s.on_seek(50.0, 1)
                s.tick(50.0, mono=101.0, voice_state="idle")
                self.assertEqual(s._dub_state.get(seg_id), "skipped")
                s.on_seek(target, 2)                          # just past its own slot
                self.assertEqual(s._dub_state.get(seg_id), "skipped")
                acts = s.tick(target, mono=102.0, voice_state="idle")
                self.assertNotIn("Drop", _types(acts))
                self.assertFalse([a for a in acts if isinstance(a, RequestTts)
                                  and a.seg_id == seg_id])
                self.assertEqual(s.metrics()["voice_dropped"], 0)

    def test_restart_event_without_jump_does_not_abandon_preload(self):
        s = _dub_sched()
        s.upsert(self._seg())
        s.clip_ready(0, 0, _clip())
        s.tick(4.0)
        s.tick(None, clock_epoch=1, voice_state="preloaded")
        acts = s.tick(4.8, clock_epoch=1, voice_state="preloaded")
        self.assertIn("StartClip", _types(acts))

    def _seg(self, seg_id=0, *, start=5.0, end=7.0, gen=0):
        return LiveSegment(seg_id, gen, start, end, "hello", text_tgt="ciao",
                           dub_ok=True)

    def test_requests_tts_for_a_translated_segment(self):
        s = _dub_sched()
        s.upsert(self._seg())
        acts = s.tick(1.0, mono=100.0, voice_state="idle")
        reqs = [a for a in acts if isinstance(a, RequestTts)]
        self.assertEqual(len(reqs), 1)
        self.assertEqual((reqs[0].seg_id, reqs[0].rate_pct), (0, 10))
        self.assertGreater(reqs[0].deadline_mono, 100.0)
        # no second request while it is being synthesized
        self.assertFalse([a for a in s.tick(1.1, mono=100.1, voice_state="idle")
                          if isinstance(a, RequestTts)])

    def test_full_flow_preload_duck_start_unduck(self):
        s = _dub_sched()
        s.upsert(self._seg())
        s.tick(1.0, mono=100.0, voice_state="idle")           # -> RequestTts
        s.clip_ready(0, 0, _clip(audible=1.8, vstart=0.1))
        # preload while the voice device is idle and we are inside the window
        acts = s.tick(4.0, mono=103.0, voice_state="idle")
        pre = [a for a in acts if isinstance(a, PreloadClip)]
        self.assertEqual(len(pre), 1)
        self.assertEqual((pre[0].seg_id, pre[0].skip_s), (0, 0.1))
        # duck ramp begins before the clip becomes audible
        acts = s.tick(4.5, mono=103.5, voice_state="preloaded")
        self.assertIn(0.3, [a.gain for a in acts if isinstance(a, Duck)])
        # start at start - lead
        acts = s.tick(4.8, mono=103.8, voice_state="preloaded")
        starts = [a for a in acts if isinstance(a, StartClip)]
        self.assertEqual(len(starts), 1)
        self.assertAlmostEqual(starts[0].speed, 1.0, places=3)
        self.assertEqual(s.metrics()["voiced"], 1.0)
        # clip ends -> unduck
        acts = s.tick(7.0, mono=106.0, voice_state="idle")
        self.assertIn(1.0, [a.gain for a in acts if isinstance(a, Duck)])

    def test_clip_none_drops_the_segment(self):
        s = _dub_sched()
        s.upsert(self._seg())
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, None, reason="error")
        acts = s.tick(4.0, mono=103.0, voice_state="idle")
        self.assertFalse([a for a in acts if isinstance(a, PreloadClip)])
        self.assertEqual(s.metrics()["dropped"], 1.0)

    def test_late_clip_is_dropped(self):
        s = _dub_sched()
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())
        # never preloaded/started; now well past start - lead + tol (5.25)
        acts = s.tick(6.0, mono=105.0, voice_state="idle")
        self.assertIn("Drop", _types(acts))
        self.assertEqual(s.metrics()["late"], 1.0)

    def test_pacer_hold_does_not_start_a_future_clip(self):
        # R3: while the pacer holds the picture at 1.0 s, a clip whose sentence
        # starts at 5.0 s is not late: it must not be recovered and voiced now.
        s = _dub_sched(max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(0.5, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())
        vs = "idle"
        for i in range(3):
            acts = _types(s.tick(1.0, mono=101.0 + i, main_running=False,
                                 voice_state=vs, pacer_paused=True))
            self.assertNotIn("StartClip", acts)
            if "PreloadClip" in acts:
                vs = "preloaded"
        self.assertFalse(s.pacer_recovery_pending)

    def test_no_recovery_while_a_paused_clip_holds_the_voice_device(self):
        # R1: a clip paused by the pacer still occupies the voice device, so a
        # late clip cannot be recovered; marking it pending would freeze the
        # pacer (it waits for the recovery) and the video forever.
        s = _dub_sched(max_live_lag_s=4.0)
        s.upsert(LiveSegment(1, 0, 2.0, 4.0, "a", text_tgt="uno", dub_ok=True))
        s.upsert(LiveSegment(2, 0, 4.2, 6.0, "b", text_tgt="due", dub_ok=True))
        s.tick(0.5, mono=100.0)
        s.clip_ready(1, 0, _clip(audible=3.0))
        s.tick(1.0, mono=100.5, voice_state="idle")               # preload 1
        s.tick(1.8, mono=101.3, voice_state="preloaded")          # start 1
        s.tick(4.6, mono=102.0, main_running=False, voice_state="playing",
               pacer_paused=True)                                  # clip 1 paused
        s.clip_ready(2, 0, _clip())                                # clip 2 late
        s.tick(4.6, mono=103.0, main_running=False, voice_state="playing",
               pacer_paused=True)
        self.assertFalse(s.pacer_recovery_pending)

    def test_recovery_clip_without_an_eof_is_stopped_after_its_length(self):
        # R2: with the picture held the media clock does not move, so the
        # recovery clip needs a wall-clock bound in case its end-of-file
        # marker is lost; otherwise the recovery (and the pacer) waits forever.
        s = _dub_sched(max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip(audible=1.8))
        s.tick(6.0, mono=105.0, main_running=False, voice_state="idle",
               pacer_paused=True)                                  # preload
        s.tick(6.0, mono=105.02, main_running=False, voice_state="preloaded",
               pacer_paused=True)                                  # start
        self.assertTrue(s.pacer_recovery_pending)
        acts = s.tick(6.0, mono=200.0, main_running=False, voice_state="playing",
                      pacer_paused=True)                           # no eof ever
        self.assertIn("StopClip", _types(acts))
        self.assertFalse(s.pacer_recovery_pending)

    def test_late_clip_is_recovered_while_the_pacer_holds_the_playhead(self):
        s = _dub_sched(max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())

        acts = s.tick(6.0, mono=105.0, main_running=False,
                      voice_state="idle", pacer_paused=True)

        self.assertNotIn("Drop", _types(acts))
        self.assertIn("PreloadClip", _types(acts))
        self.assertTrue(s.pacer_recovery_pending)

        acts = s.tick(6.0, mono=105.02, main_running=False,
                      voice_state="preloaded", pacer_paused=True)
        self.assertIn("StartClip", _types(acts))
        self.assertTrue(s.pacer_recovery_pending)

        s.tick(6.0, mono=107.0, main_running=False,
               voice_state="idle", pacer_paused=True)
        self.assertFalse(s.pacer_recovery_pending)

    def test_late_clip_is_still_dropped_if_buffer_pause_is_too_old(self):
        s = _dub_sched(max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())
        acts = s.tick(10.0, mono=109.0, main_running=False,
                      voice_state="idle", pacer_paused=True)
        self.assertIn("Drop", _types(acts))

    def test_ready_until_stops_at_a_pending_dub_clip_after_silence(self):
        s = _dub_sched()
        for sid, st, en in [(0, 0.5, 2.0), (1, 5.0, 7.0), (2, 9.0, 10.0)]:
            s.upsert(LiveSegment(sid, 0, st, en, "h", text_tgt="x", dub_ok=True))
        s.clip_ready(0, 0, _clip())
        s.clip_ready(2, 0, _clip())
        # silence 2-5 is covered; the voice for 5-7 is still coming: stop there
        self.assertEqual(s.ready_until(0.0), 5.0)

    def test_a_dropped_clip_does_not_block_ready_until(self):
        # P0 (review finding 1): a dropped segment between two ready ones must not
        # stop coverage, or the FilePacer stalls the video at that hole.
        s = _dub_sched()
        for sid, st, en in [(0, 0.5, 2.0), (1, 2.0, 4.0), (2, 4.0, 6.0)]:
            s.upsert(LiveSegment(sid, 0, st, en, "h", text_tgt="ciao", dub_ok=True))
        s.clip_ready(0, 0, _clip())
        s.clip_ready(1, 0, None, reason="error")     # the middle clip failed
        s.clip_ready(2, 0, _clip())
        self.assertEqual(s.ready_until(0.0), 6.0)

    def test_a_stuck_synth_segment_expires(self):
        # review finding 1: a request that never returns must expire, not keep the
        # segment "synth" (and coverage blocked) forever.
        s = _dub_sched()
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(1.0, mono=100.0, voice_state="idle")  # -> RequestTts, state synth
        self.assertEqual(s.ready_until(0.0), 5.0)     # blocked at the pending one
        s.tick(8.0, mono=107.0, voice_state="idle")  # past slot end (7.6): expires
        self.assertEqual(s.metrics()["dropped"], 1.0)

    def test_preloaded_clip_dropped_emits_stopclip(self):
        # review finding 4: a preloaded clip dropped as late must free the voice
        # device (StopClip), or the session's voice_state stays "preloaded".
        s = _dub_sched()
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())
        acts = s.tick(4.0, mono=103.0, voice_state="idle")   # preload (window 3.5..5.25)
        self.assertIn("PreloadClip", _types(acts))
        late = s.tick(6.0, mono=105.0, voice_state="idle")   # long stall, now late
        self.assertIn("StopClip", _types(late))
        self.assertIn("Drop", _types(late))

    def test_pause_and_resume_with_main_transport(self):
        s = _dub_sched()
        s.upsert(self._seg())
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip(audible=1.8))
        s.tick(4.0, mono=103.0, voice_state="idle")           # preload
        s.tick(4.8, mono=103.8, voice_state="preloaded")      # start (expected_end 6.8)
        paused = s.tick(5.5, mono=104.5, main_running=False, voice_state="playing")
        self.assertIn("PauseClip", _types(paused))
        resumed = s.tick(5.6, mono=104.6, main_running=True, voice_state="paused")
        self.assertIn("ResumeClip", _types(resumed))

    def test_set_dub_off_stops_and_unducks(self):
        s = _dub_sched()
        s.upsert(self._seg())
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())
        s.tick(4.0, mono=103.0, voice_state="idle")           # preload
        s.tick(4.5, mono=103.5, voice_state="preloaded")      # duck starts (0.3)
        acts = s.set_dub(False)
        self.assertIn("StopClip", _types(acts))
        self.assertIn(1.0, [a.gain for a in acts if isinstance(a, Duck)])

    def test_ready_until_requires_the_clip_when_dub_is_on(self):
        s = _dub_sched()
        s.upsert(self._seg(start=0.5, end=2.0))
        # no clip yet: coverage stops where that sentence starts (the silence
        # before it is covered), not past it
        self.assertEqual(s.ready_until(0.0), 0.5)
        s.tick(0.0, mono=100.0, voice_state="idle")           # requests tts
        s.clip_ready(0, 0, _clip())
        self.assertEqual(s.ready_until(0.0), 2.0)             # now the clip covers it

    def test_cache_replay_after_seek_avoids_a_new_request(self):
        s = _dub_sched()
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())
        s.on_seek(4.0, gen=1)                                  # seek back before it
        acts = s.tick(4.0, mono=110.0, voice_state="idle")
        self.assertFalse([a for a in acts if isinstance(a, RequestTts)])  # cached

    def test_live_mode_starts_asap_with_catchup_speed(self):
        s = _dub_sched(mode="live", max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(6.0, mono=100.0, voice_state="idle")           # 1 s behind -> request
        s.clip_ready(0, 0, _clip(audible=2.0))
        acts = s.tick(6.1, mono=100.1, voice_state="idle")    # preload + duck together
        self.assertIn("PreloadClip", _types(acts))
        self.assertIn(0.3, [a.gain for a in acts if isinstance(a, Duck)])
        acts = s.tick(6.2, mono=100.2, voice_state="preloaded")
        starts = [a for a in acts if isinstance(a, StartClip)]
        self.assertEqual(len(starts), 1)
        self.assertGreater(starts[0].speed, 1.0)              # catch-up speed

    def test_live_early_clip_waits_for_its_sentence(self):
        # On a file the pipeline runs faster than playback, so a clip is often
        # ready before its sentence. Live mode must not play it early: it preloads
        # within preload_s of the start and starts at start - lead, like delayed.
        s = _dub_sched(mode="live", max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip(audible=1.8))
        self.assertNotIn("PreloadClip", _types(s.tick(1.0, mono=100.1,
                                                      voice_state="idle")))
        self.assertNotIn("PreloadClip", _types(s.tick(3.4, mono=102.5,
                                                      voice_state="idle")))
        self.assertIn("PreloadClip", _types(s.tick(3.6, mono=102.7,
                                                   voice_state="idle")))
        self.assertNotIn("StartClip", _types(s.tick(4.7, mono=103.8,
                                                    voice_state="preloaded")))
        starts = [a for a in s.tick(4.76, mono=103.86, voice_state="preloaded")
                  if isinstance(a, StartClip)]
        self.assertEqual(len(starts), 1)
        self.assertAlmostEqual(starts[0].speed, 1.0, places=6)  # on time: no catch-up

    def test_live_early_clip_ducks_just_before_the_voice(self):
        s = _dub_sched(mode="live", max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(1.0, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())
        acts = s.tick(3.6, mono=102.7, voice_state="idle")     # preload, too early
        self.assertIn("PreloadClip", _types(acts))
        self.assertNotIn("Duck", _types(acts))
        self.assertNotIn("Duck", _types(s.tick(4.3, mono=103.4,
                                               voice_state="preloaded")))
        # duck ramp starts at start - duck_latency - duck_ramp (5.0-0.4-0.2)
        acts = s.tick(4.4, mono=103.5, voice_state="preloaded")
        self.assertIn(0.3, [a.gain for a in acts if isinstance(a, Duck)])

    def test_live_back_to_back_clips_keep_their_own_timing(self):
        # Two early clips with a pause between them: the second must not start
        # right after the first one ends, but at its own sentence.
        s = _dub_sched(mode="live", max_live_lag_s=4.0)
        s.upsert(LiveSegment(1, 0, 2.0, 3.0, "a", text_tgt="uno", dub_ok=True))
        s.upsert(LiveSegment(2, 0, 8.0, 9.0, "b", text_tgt="due", dub_ok=True))
        s.tick(0.0, mono=100.0)
        s.clip_ready(1, 0, _clip(audible=1.0))
        s.clip_ready(2, 0, _clip(audible=1.0))
        vs, t, started = "idle", 0.5, {}
        while t < 10.0:
            for a in s.tick(t, mono=100.0 + t, voice_state=vs):
                if isinstance(a, PreloadClip):
                    vs = "preloaded"
                elif isinstance(a, StartClip):
                    vs, started[a.seg_id], end = "playing", t, t + 1.0
            if vs == "playing" and t >= end:
                vs = "idle"
            t = round(t + 0.02, 2)
        self.assertAlmostEqual(started[1], 1.76, delta=0.03)   # 2.0 - lead
        self.assertAlmostEqual(started[2], 7.76, delta=0.03)   # 8.0 - lead

    def test_expired_request_emits_a_drop_with_its_reason(self):
        # A sentence whose voice was not ready in time used to vanish silently:
        # it now emits Drop("expired") so the session can log it, and counts as a
        # lost voice line.
        s = _dub_sched(mode="live", max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(5.5, mono=100.0, voice_state="idle")           # -> RequestTts (synth)
        acts = s.tick(9.6, mono=104.1, voice_state="idle")    # 4.6 s behind, no clip
        drops = [a for a in acts if isinstance(a, Drop)]
        self.assertEqual([(d.seg_id, d.reason) for d in drops], [(0, "expired")])
        self.assertEqual(s.metrics()["voice_dropped"], 1.0)

    def test_voice_dropped_counts_only_voice_not_captions(self):
        s = _dub_sched(mode="live", max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(5.5, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, None, reason="error")               # one lost voice line
        m = s.metrics()
        self.assertEqual((m["voiced"], m["voice_dropped"]), (0.0, 1.0))

    def test_enabling_dub_skips_sentences_already_past(self):
        # Turning the dub on mid-session (or the voice arriving late) must not
        # queue sentences whose moment has passed: they would expire at once and
        # be counted as lost voice lines that were never really missed.
        s = _dub_sched(mode="live", max_live_lag_s=4.0, dub=False)
        s.upsert(LiveSegment(1, 0, 1.0, 3.0, "a", text_tgt="uno", dub_ok=True))
        s.upsert(LiveSegment(2, 0, 12.0, 14.0, "b", text_tgt="due", dub_ok=True))
        s.tick(10.0, mono=100.0)                                # playhead at 10 s
        s.set_dub(True)
        self.assertNotIn(1, s._dub_state)                       # 9 s behind: skipped
        self.assertEqual(s._dub_state.get(2), "translated")
        s.tick(10.1, mono=100.1, voice_state="idle")
        self.assertEqual(s.metrics()["voice_dropped"], 0.0)

    def test_live_mode_drops_segments_too_far_behind(self):
        s = _dub_sched(mode="live", max_live_lag_s=4.0)
        s.upsert(self._seg(start=5.0, end=7.0))
        s.tick(5.5, mono=100.0, voice_state="idle")
        s.clip_ready(0, 0, _clip())
        acts = s.tick(10.0, mono=104.5, voice_state="idle")   # 5 s behind > 4 s lag
        drops = [a for a in acts if isinstance(a, Drop)]
        self.assertTrue(drops and drops[0].reason == "lag")


class OverlapPolicyTests(unittest.TestCase):
    """Delayed mode, design 4.11: a next sentence due while a clip still plays."""

    LATENCY = 0.25   # a started clip becomes audible after the lead

    def _run(self, segs, t_end, *, fade_s_seen=None, pause_at=None, resume_at=None):
        """Tick a delayed scheduler at 50 Hz with a simulated voice device."""
        s = _dub_sched()
        clips = {}
        for seg_id, start, end, audible in segs:
            s.upsert(LiveSegment(seg_id, 0, start, end, "x", text_tgt=f"t{seg_id}",
                                 dub_ok=True))
            clips[seg_id] = _clip(f"{seg_id}.mp3", audible=audible, vstart=0.0)
        voice = {"state": "idle", "left": 0.0, "speed": 1.0, "at": 0.0,
                 "seg": None, "fade_until": None}
        log = {"started": {}, "dropped": [], "speeds": [], "stops": [], "ducks": []}
        now, mono, dt = 0.0, 100.0, 0.02
        for seg_id, clip in clips.items():
            s.clip_ready(seg_id, 0, clip)
        while now < t_end and mono < 100.0 + t_end + 5.0:
            running = not (pause_at is not None and pause_at <= now
                           and (resume_at is None or now < resume_at))
            if voice["state"] == "playing" and running and mono >= voice["at"]:
                voice["left"] -= voice["speed"] * dt
                if voice["left"] <= 0:
                    voice["state"] = "idle"
            if voice["state"] == "fading" and mono >= voice["fade_until"]:
                voice["state"] = "idle"
            for a in s.tick(now, mono=mono, main_running=running,
                            voice_state=voice["state"]):
                if isinstance(a, PreloadClip):
                    voice.update(state="preloaded", seg=a.seg_id,
                                 left=clips[a.seg_id].audible_s)
                elif isinstance(a, StartClip):
                    voice.update(state="playing", speed=a.speed,
                                 at=mono + self.LATENCY)
                    log["started"][a.seg_id] = now
                elif isinstance(a, ClipSpeed):
                    voice["speed"] = a.value
                    log["speeds"].append((voice["seg"], a.value))
                elif isinstance(a, StopClip):
                    log["stops"].append((voice["seg"], a.fade_s))
                    if a.fade_s > 0 and voice["state"] == "playing":
                        voice.update(state="fading", fade_until=mono + a.fade_s)
                    else:
                        voice["state"] = "idle"
                elif isinstance(a, Drop):
                    log["dropped"].append((a.seg_id, a.reason))
                elif isinstance(a, Duck):
                    log["ducks"].append((now, a.gain))
            if running:
                now = round(now + dt, 4)
            mono = round(mono + dt, 4)
        return s, log

    def test_short_overlap_makes_the_next_sentence_wait(self):
        # A (fit capped at 1.3) is audible until ~7.77, 0.82 s after B is due:
        # B waits for it instead of being dropped as late.
        s, log = self._run([(1, 5.0, 7.0, 3.6), (2, 7.2, 9.0, 1.0)], 10.0)
        self.assertEqual(log["dropped"], [])
        self.assertEqual(log["stops"], [])
        self.assertIn(2, log["started"])
        self.assertGreater(log["started"][2], log["started"][1])
        self.assertLess(log["started"][2], 7.2 - 0.25 + 1.5)
        # the original audio stays ducked between the two clips (no pumping)
        self.assertFalse([t for t, g in log["ducks"]
                          if g == 1.0 and t < log["started"][2]])

    def test_long_overlap_fades_the_playing_clip_out(self):
        s, log = self._run([(1, 5.0, 7.0, 4.5), (2, 7.2, 9.0, 1.0)], 10.0)
        self.assertEqual(log["stops"], [(1, 0.18)])
        self.assertEqual(log["dropped"], [])
        self.assertIn(2, log["started"])
        self.assertLess(log["started"][2], 7.2)

    def test_clip_started_late_is_sped_up_before_being_cut(self):
        # B waits behind A and starts late at its own speed 1.0; when C is due,
        # B still has more than 0.6 s: it goes to 1.3x and finishes, no cut.
        s, log = self._run([(1, 1.0, 3.0, 3.6), (2, 3.2, 6.0, 2.8),
                            (3, 6.0, 8.0, 1.0)], 9.0)
        self.assertEqual(log["dropped"], [])
        self.assertIn((2, 1.3), log["speeds"])
        self.assertEqual(log["stops"], [])
        self.assertEqual(sorted(log["started"]), [1, 2, 3])

    def test_no_overlap_keeps_the_old_behaviour(self):
        s, log = self._run([(1, 5.0, 7.0, 1.5), (2, 8.0, 9.0, 0.8)], 10.0)
        self.assertEqual((log["dropped"], log["stops"], log["speeds"]), ([], [], []))
        self.assertAlmostEqual(log["started"][2], 7.76, places=2)

    def test_pause_during_overlap_keeps_both_sentences(self):
        s, log = self._run([(1, 5.0, 7.0, 3.6), (2, 7.2, 9.0, 1.0)], 10.0,
                           pause_at=7.0, resume_at=None)
        self.assertEqual(log["dropped"], [])
        self.assertNotIn(2, log["started"])      # still paused: waits, no drop

    def test_seek_clears_the_held_sentence(self):
        s, log = self._run([(1, 5.0, 7.0, 3.6), (2, 7.2, 9.0, 1.0)], 7.1)
        self.assertEqual(s._held, 2)
        s.on_seek(2.0, 1)
        self.assertIsNone(s._held)

    def test_live_mode_is_untouched(self):
        s = _dub_sched(mode="live")
        s.upsert(LiveSegment(1, 0, 5.0, 7.0, "x", text_tgt="a", dub_ok=True))
        s.upsert(LiveSegment(2, 0, 7.2, 9.0, "x", text_tgt="b", dub_ok=True))
        s.clip_ready(1, 0, _clip(audible=4.5))
        s.tick(4.0, voice_state="idle")
        s.tick(4.8, voice_state="preloaded")
        self.assertEqual(s._playing, 1)
        s.clip_ready(2, 0, _clip(audible=1.0))
        acts = s.tick(7.0, voice_state="playing")
        self.assertNotIn("StopClip", _types(acts))
        self.assertNotIn("ClipSpeed", _types(acts))


class LongVideoMemoryTests(unittest.TestCase):
    """Old finished segments are forgotten so the 50 Hz tick stays cheap."""

    def test_three_hour_video_keeps_a_bounded_history(self):
        s = DubScheduler(mode="delayed", dub=False, subs=True)
        shown = 0
        peak = 0
        for i in range(3600):                       # one 3 s sentence every 3 s
            start = i * 3.0
            s.upsert(LiveSegment(i, 0, start, start + 2.5, "x", text_tgt=f"t{i}"))
            for step in (0.5, 1.5):
                acts = s.tick(start + step)
                shown += sum(isinstance(a, ShowSubtitle) for a in acts)
            peak = max(peak, len(s._segments))
        self.assertEqual(shown, 3600)               # every caption still shown
        self.assertLessEqual(peak, 50)              # ~120 s of history, not 3 h
        now = 3599 * 3.0 + 1.5
        self.assertTrue(s.covers(now - 60.0))       # recent past: cheap backward seek
        self.assertFalse(s.covers(10.0))            # far past: producers restart

    def test_active_dub_segments_are_never_forgotten(self):
        s = _dub_sched()
        s.upsert(LiveSegment(1, 0, 5.0, 7.0, "x", text_tgt="uno", dub_ok=True))
        s.tick(0.0, mono=100.0, voice_state="idle")          # -> synth (in flight)
        s._prune(1000.0)
        self.assertIn(1, s._segments)
        s._dub_state[1] = "done"
        s._prune(1000.0)
        self.assertNotIn(1, s._segments)

    def test_clip_cache_is_bounded(self):
        from videotranslator import live_scheduler as ls
        s = _dub_sched()
        for i in range(ls._MAX_CLIP_CACHE + 5):
            s.upsert(LiveSegment(i, 0, float(i), i + 0.5, "x", text_tgt=f"t{i}",
                                 dub_ok=True))
            s.clip_ready(i, 0, _clip())
        self.assertEqual(len(s._clip_cache), ls._MAX_CLIP_CACHE)


class DuckEnvelopeTests(unittest.TestCase):
    def test_ramps_to_target_in_about_ten_small_steps(self):
        env = DuckEnvelope(ramp_s=0.2, tick_s=0.02)
        env.set_target(0.3)
        vals = []
        for _ in range(30):
            v = env.step()
            if v is None:
                break
            vals.append(v)
        self.assertAlmostEqual(vals[-1], 0.3, places=6)
        self.assertLessEqual(len(vals), 12)            # ~10 steps
        deltas = [abs(b - a) for a, b in zip([1.0, *vals], vals)]
        self.assertLessEqual(max(deltas), 0.07 + 1e-9)  # each step small

    def test_step_returns_none_at_target_and_when_frozen(self):
        env = DuckEnvelope()
        self.assertIsNone(env.step())                  # already at 1.0
        env.set_target(0.3)
        self.assertIsNone(env.step(frozen=True))       # frozen: no write
        self.assertEqual(env.current, 1.0)

    def test_snap_jumps_immediately(self):
        env = DuckEnvelope()
        env.set_target(0.3)
        env.step()
        self.assertEqual(env.snap(1.0), 1.0)
        self.assertIsNone(env.step())                  # nothing more to write

    def test_retarget_midramp_reaches_new_target(self):
        env = DuckEnvelope(ramp_s=0.2, tick_s=0.02)
        env.set_target(0.3)
        env.step()
        env.set_target(1.0)                            # unduck mid-ramp
        last = None
        for _ in range(30):
            v = env.step()
            if v is None:
                break
            last = v
        self.assertAlmostEqual(last, 1.0, places=6)


class FadeRampTests(unittest.TestCase):
    def test_fades_to_zero_over_steps(self):
        ramp = FadeRamp(1.0, fade_s=0.1, tick_s=0.02)   # ~5 steps
        vals = []
        while not ramp.done:
            vals.append(ramp.step())
        self.assertEqual(vals[-1], 0.0)
        self.assertLessEqual(len(vals), 6)
        self.assertTrue(all(b <= a for a, b in zip([1.0, *vals], vals)))

    def test_zero_fade_is_immediate(self):
        ramp = FadeRamp(0.8, fade_s=0.0)
        self.assertTrue(ramp.done)
        self.assertEqual(ramp.step(), 0.0)


if __name__ == "__main__":
    unittest.main()
