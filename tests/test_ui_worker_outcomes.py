"""What the GUI workers report to ``_on_done`` and ``_open_editor``.

The worker threads run inline (``threading.Thread`` patched) and ``after``
calls its callback at once, so these tests need no display, no Tk event
loop and no ML stack.
"""

import contextlib
import io
import os
import types
import unittest
from unittest import mock

import video_translator_gui as legacy
from videotranslator import job_cancel
from videotranslator.jobs import JobOutput, TranslationJobConfig
from videotranslator.player_settings import PlayerSettings
from videotranslator.quality_flags import FLAG_TRANSLATION_FALLBACK
from videotranslator.translation import TranslationUnavailableError
from videotranslator.tts_audio import TtsUnavailableError

UNAVAILABLE = "msg_translation_unavailable"


class _InlineThread:
    def __init__(self, target, daemon=None, **_kw):
        self._target = target

    def start(self):
        self._target()


def _result(fallback_segments, clean_segments=1):
    segments = [
        {"text_tgt": "x", "_quality_flags": [FLAG_TRANSLATION_FALLBACK]}
        for _ in range(fallback_segments)
    ]
    segments += [{"text_tgt": "y"} for _ in range(clean_segments)]
    return {"segments": segments}


def _fake_app():
    app = types.SimpleNamespace(
        _running=False,
        _btn=mock.Mock(),
        _btn_download=mock.Mock(),
        _btn_extract_audio=mock.Mock(),
        _progress=mock.Mock(),
        _log=mock.Mock(),
        _log_write=mock.Mock(),
        _edit_subs=types.SimpleNamespace(get=lambda: False),
        _snapshot_params=lambda: TranslationJobConfig(video_in=""),
        _s=lambda key: legacy.UI_STRINGS["en"][key],
        _on_done=mock.Mock(),
        _on_job_outputs=mock.Mock(),
        _open_editor=mock.Mock(),
        _url_rejected=[],
        _log_url_rejected=mock.Mock(),
        _cleanup_editor_tempfile=mock.Mock(),
        _job_started=mock.Mock(),
        _set_stop_enabled=mock.Mock(),
        _on_job_stopped=mock.Mock(),
    )
    app.after = lambda _delay, callback, *args: callback(*args)
    return app


class _WorkerTestCase(unittest.TestCase):
    def setUp(self):
        job_cancel.reset()
        self.addCleanup(job_cancel.reset)
        self.app = _fake_app()
        patcher = mock.patch.object(legacy.threading, "Thread", _InlineThread)
        patcher.start()
        self.addCleanup(patcher.stop)

    def on_done_args(self):
        self.app._on_done.assert_called_once()
        return self.app._on_done.call_args.args


class BatchWorkerTests(_WorkerTestCase):
    def test_outputs_are_forwarded_before_completion(self):
        order = []
        self.app._on_job_outputs = mock.Mock(side_effect=lambda _items: order.append("outputs"))
        self.app._on_done = mock.Mock(side_effect=lambda *_args: order.append("done"))
        with mock.patch.object(legacy, "translate_video", return_value={
            "video": "/videos/translated.mp4", "srt": "/videos/translated.srt",
            "segments": [],
        }):
            legacy.App._run_batch(self.app, ["/videos/source.mp4"])
        self.assertEqual(order, ["outputs", "done"])
        item = self.app._on_job_outputs.call_args.args[0][0]
        self.assertEqual(item.video_path, "/videos/translated.mp4")
        self.assertEqual(item.subtitle_path, "/videos/translated.srt")
        self.assertEqual(item.source_path, "/videos/source.mp4")

    def run_batch(self, *outcomes):
        """One file per outcome: what ``translate_video`` returns or raises."""
        files = [f"/videos/clip{i}.mp4" for i in range(len(outcomes))]
        with mock.patch.object(legacy, "translate_video", side_effect=list(outcomes)):
            legacy.App._run_batch(self.app, files)
        return self.on_done_args()

    def test_success_sums_fallback_segments_across_files(self):
        self.assertEqual(
            self.run_batch(_result(2), _result(0), _result(3)), (True, None, 5),
        )

    def test_translation_unavailable_uses_dedicated_message(self):
        self.assertEqual(
            self.run_batch(TranslationUnavailableError("rate limited")),
            (False, UNAVAILABLE, 0),
        )

    def test_voice_unavailable_uses_dedicated_message(self):
        self.assertEqual(
            self.run_batch(TtsUnavailableError("no voice")),
            (False, "msg_tts_unavailable", 0),
        )

    def test_same_error_on_every_failed_file_keeps_dedicated_message(self):
        self.assertEqual(
            self.run_batch(
                TranslationUnavailableError("rate limited"),
                _result(1),
                TranslationUnavailableError("rate limited"),
            ),
            (False, UNAVAILABLE, 1),
        )

    def test_mixed_errors_use_generic_message(self):
        orders = (
            (TranslationUnavailableError("rate limited"), RuntimeError("disk full")),
            (RuntimeError("disk full"), TranslationUnavailableError("rate limited")),
        )
        for outcomes in orders:
            with self.subTest(first=type(outcomes[0]).__name__):
                self.app = _fake_app()
                self.assertEqual(self.run_batch(*outcomes), (False, None, 0))


class UrlWorkerTests(_WorkerTestCase):
    def test_url_output_is_forwarded_before_completion_without_temp_source(self):
        order = []
        self.app._on_job_outputs = mock.Mock(side_effect=lambda _items: order.append("outputs"))
        self.app._on_done = mock.Mock(side_effect=lambda *_args: order.append("done"))

        def fake_download(_url, out_dir):
            path = os.path.join(out_dir, "video.mp4")
            with open(path, "wb") as fh:
                fh.write(b"video")
            return path

        with mock.patch.object(legacy, "download_youtube", side_effect=fake_download), \
                mock.patch.object(legacy, "translate_video", return_value={
                    "video": "/videos/translated.mp4", "srt": "/videos/translated.srt",
                    "segments": [],
                }):
            legacy.App._dispatch_download(self.app, ["https://example.invalid/video"])

        self.assertEqual(order, ["outputs", "done"])
        item = self.app._on_job_outputs.call_args.args[0][0]
        self.assertEqual(item.video_path, "/videos/translated.mp4")
        self.assertIsNone(item.source_path)

    def run_urls(self, urls, translate_outcomes):
        """Download every URL (those containing "broken" raise), then feed
        ``translate_outcomes`` to ``translate_video`` in order."""
        def fake_download(url, out_dir):
            if "broken" in url:
                raise OSError("network down")
            path = os.path.join(out_dir, "video.mp4")
            with open(path, "wb") as fh:
                fh.write(b"\0")
            return path

        with mock.patch.object(legacy, "download_youtube", side_effect=fake_download), \
                mock.patch.object(legacy, "translate_video",
                                  side_effect=list(translate_outcomes)) as translate:
            legacy.App._dispatch_download(self.app, urls)
        for call in translate.call_args_list:
            self.assertFalse(os.path.exists(call.kwargs["video_in"]))
        return self.on_done_args()

    def test_success_sums_fallback_segments_across_urls(self):
        self.assertEqual(
            self.run_urls(["https://example.invalid/a", "https://example.invalid/b"],
                          [_result(1), _result(4)]),
            (True, None, 5),
        )

    def test_translation_unavailable_uses_dedicated_message(self):
        self.assertEqual(
            self.run_urls(["https://example.invalid/a"],
                          [TranslationUnavailableError("rate limited")]),
            (False, UNAVAILABLE, 0),
        )

    def test_mixed_translation_errors_use_generic_message(self):
        self.assertEqual(
            self.run_urls(["https://example.invalid/a", "https://example.invalid/b"],
                          [TranslationUnavailableError("rate limited"),
                           RuntimeError("disk full")]),
            (False, None, 0),
        )

    def test_download_failure_next_to_unavailable_translation_is_generic(self):
        self.assertEqual(
            self.run_urls(["https://example.invalid/broken", "https://example.invalid/b"],
                          [TranslationUnavailableError("rate limited")]),
            (False, None, 0),
        )


class EditorPhaseOneTests(_WorkerTestCase):
    VIDEO = "/videos/clip.mp4"
    CLEANUP = "/downloads/yt_clip.mp4"

    def run_phase1(self, outcome):
        with mock.patch.object(legacy, "translate_video", side_effect=[outcome]):
            legacy.App._start_with_editor(self.app, self.VIDEO, self.CLEANUP)

    def test_fallback_count_is_forwarded_to_the_editor(self):
        result = _result(3, clean_segments=2)
        self.run_phase1(result)
        self.app._open_editor.assert_called_once_with(
            self.VIDEO, result["segments"], self.CLEANUP, 3,
        )
        self.app._on_done.assert_not_called()

    def test_translation_unavailable_key_is_forwarded_to_on_done(self):
        self.run_phase1(TranslationUnavailableError("rate limited"))
        self.app._on_done.assert_called_once_with(False, UNAVAILABLE)
        self.app._open_editor.assert_not_called()
        self.app._cleanup_editor_tempfile.assert_called_once_with(self.CLEANUP)

    def test_other_error_uses_generic_message(self):
        self.run_phase1(RuntimeError("disk full"))
        self.app._on_done.assert_called_once_with(False, None)


class EditorPhaseTwoTests(_WorkerTestCase):
    """The voice is generated here when the subtitles are edited first."""

    def test_specific_errors_reach_the_dialog(self):
        for error, key in ((TtsUnavailableError("no voice"), "msg_tts_unavailable"),
                           (RuntimeError("disk full"), None)):
            with self.subTest(key=key), \
                    mock.patch.object(legacy, "translate_video", side_effect=error):
                self.app._on_done.reset_mock()
                legacy.App._run_with_segments(self.app, "/videos/clip.mp4", [], "/downloads/yt.mp4")
                self.app._on_done.assert_called_once_with(False, key)
                self.app._cleanup_editor_tempfile.assert_called_with("/downloads/yt.mp4")


class StopButtonWorkerTests(_WorkerTestCase):
    """The Stop button: the worker gives up cleanly and says so."""

    def _stop_on_call(self, call_number, outcome=None):
        """A translate_video fake that presses Stop during call ``call_number``."""
        calls = []

        def translate(**kwargs):
            calls.append(kwargs["video_in"])
            if len(calls) == call_number:
                job_cancel.request_cancel()
                raise outcome or job_cancel.JobCancelled()
            return {"video": f"/out/{len(calls)}.mp4", "segments": []}
        return translate, calls

    def test_batch_stop_keeps_finished_files_and_skips_the_rest(self):
        translate, calls = self._stop_on_call(2)
        with mock.patch.object(legacy, "translate_video", side_effect=translate):
            legacy.App._run_batch(self.app, ["/v/a.mp4", "/v/b.mp4", "/v/c.mp4"])
        self.assertEqual(calls, ["/v/a.mp4", "/v/b.mp4"])
        self.app._job_started.assert_called_once()
        self.app._on_job_stopped.assert_called_once()
        self.app._on_done.assert_not_called()
        outputs = self.app._on_job_outputs.call_args.args[0]
        self.assertEqual([o.video_path for o in outputs], ["/out/1.mp4"])

    def test_a_tool_killed_by_the_stop_is_not_reported_as_an_error(self):
        translate, _calls = self._stop_on_call(1, RuntimeError("ffmpeg failed (exit -15)"))
        with mock.patch.object(legacy, "translate_video", side_effect=translate):
            legacy.App._run_batch(self.app, ["/v/a.mp4"])
        self.app._on_job_stopped.assert_called_once()
        self.app._on_done.assert_not_called()
        logged = "".join(str(c.args) for c in self.app._log_write.call_args_list)
        self.assertNotIn("ffmpeg failed", logged)

    def test_audio_extraction_can_be_stopped(self):
        from videotranslator import audio_extract
        app = self.app
        app.__dict__.update(
            _ollama_setup_in_flight=False, _player_release_pending=False,
            _block_if_live_active=lambda: False, _absorb_pasted_paths=lambda: None,
            _batch_files=["/v/a.mp4", "/v/b.mp4"], _get_urls=lambda: [],
            _current_audio_format_key=lambda: "wav",
            _instrumental_var=types.SimpleNamespace(get=lambda: False),
            _output_dir_var=types.SimpleNamespace(get=lambda: "/out"),
            _on_extract_done=mock.Mock())
        calls = []

        def extract(src, *_a, **_kw):
            calls.append(src)
            job_cancel.request_cancel()
            raise job_cancel.JobCancelled()
        with mock.patch.object(audio_extract, "extract_music", side_effect=extract):
            legacy.App._extract_audio(app)
        self.assertEqual(calls, ["/v/a.mp4"])
        app._job_started.assert_called_once()
        app._on_job_stopped.assert_called_once()
        app._on_extract_done.assert_not_called()

    def test_url_stop_during_download_removes_the_download_folder(self):
        folders = []

        def download(_url, out_dir):
            folders.append(out_dir)
            with open(os.path.join(out_dir, "video.mp4.part"), "wb") as fh:
                fh.write(b"half")
            job_cancel.request_cancel()
            job_cancel.raise_if_cancelled()

        with mock.patch.object(legacy, "download_youtube", side_effect=download), \
                mock.patch.object(legacy, "translate_video") as translate:
            legacy.App._dispatch_download(
                self.app, ["https://example.invalid/a", "https://example.invalid/b"])
        translate.assert_not_called()
        self.assertEqual(len(folders), 1)
        self.assertFalse(os.path.exists(folders[0]))
        self.app._on_job_stopped.assert_called_once()
        self.app._on_done.assert_not_called()

    def test_url_stop_during_translation_removes_the_download(self):
        seen = []

        def download(_url, out_dir):
            path = os.path.join(out_dir, "video.mp4")
            with open(path, "wb") as fh:
                fh.write(b"video")
            return path

        def translate(**kwargs):
            seen.append(kwargs["video_in"])
            job_cancel.request_cancel()
            raise job_cancel.JobCancelled()

        with mock.patch.object(legacy, "download_youtube", side_effect=download), \
                mock.patch.object(legacy, "translate_video", side_effect=translate):
            legacy.App._dispatch_download(self.app, ["https://example.invalid/a"])
        self.assertEqual(len(seen), 1)
        self.assertFalse(os.path.exists(seen[0]))
        self.app._on_job_stopped.assert_called_once()

    def test_editor_phase_one_stop_opens_no_editor(self):
        def translate(**_kwargs):
            job_cancel.request_cancel()           # pressed as phase 1 ends
            return {"segments": [{"text_tgt": "x"}]}
        with mock.patch.object(legacy, "translate_video", side_effect=translate):
            legacy.App._start_with_editor(self.app, "/v/a.mp4", "/tmp/yt_a.mp4")
        self.app._open_editor.assert_not_called()
        self.app._cleanup_editor_tempfile.assert_called_once_with("/tmp/yt_a.mp4")
        self.app._on_job_stopped.assert_called_once()
        self.app._on_done.assert_not_called()

    def test_editor_phase_one_after_a_download_keeps_the_stop_request(self):
        with mock.patch.object(legacy, "translate_video", return_value={"segments": []}):
            legacy.App._start_with_editor(self.app, "/v/a.mp4", "/tmp/yt_a.mp4")
        self.app._job_started.assert_not_called()
        self.app._set_stop_enabled.assert_called_with(True)

    def test_editor_phase_two_stop(self):
        with mock.patch.object(legacy, "translate_video",
                               side_effect=job_cancel.JobCancelled()):
            legacy.App._run_with_segments(self.app, "/v/a.mp4", [], "/tmp/yt_a.mp4")
        self.app._on_job_stopped.assert_called_once()
        self.app._on_done.assert_not_called()
        self.app._cleanup_editor_tempfile.assert_called_with("/tmp/yt_a.mp4")


class StopButtonStateTests(unittest.TestCase):
    def setUp(self):
        job_cancel.reset()
        self.addCleanup(job_cancel.reset)
        self.app = types.SimpleNamespace(
            _running=True, _destroying=False,
            _btn=mock.Mock(), _btn_download=mock.Mock(), _btn_extract_audio=mock.Mock(), _progress=mock.Mock(),
            _btn_stop=mock.Mock(), _btn_stop_url=mock.Mock(),
            _log_line=mock.Mock(),
            _s=lambda key: legacy.UI_STRINGS["en"][key],
        )
        self.app._set_stop_enabled = lambda enabled: legacy.App._set_stop_enabled(
            self.app, enabled)

    def test_stop_requests_the_cancel_once_and_disables_the_buttons(self):
        legacy.App._stop_job(self.app)
        legacy.App._stop_job(self.app)               # a second click does nothing
        self.assertTrue(job_cancel.is_cancel_requested())
        self.app._btn_stop.configure.assert_called_once_with(state="disabled")
        self.app._btn_stop_url.configure.assert_called_once_with(state="disabled")
        self.app._log_line.assert_called_once_with(
            "app", "Stopping the job...", level="warn")

    def test_stop_without_a_job_does_nothing(self):
        self.app._running = False
        legacy.App._stop_job(self.app)
        self.assertFalse(job_cancel.is_cancel_requested())
        self.app._log_line.assert_not_called()

    def test_job_stopped_restores_the_idle_state(self):
        job_cancel.request_cancel()
        legacy.App._on_job_stopped(self.app)
        self.assertFalse(self.app._running)
        self.assertFalse(job_cancel.is_cancel_requested())
        self.app._progress.stop.assert_called_once()
        self.app._btn.configure.assert_called_with(
            state="normal", text=legacy.UI_STRINGS["en"]["btn_start"])
        self.app._btn_stop.configure.assert_called_with(state="disabled")
        self.app._log_line.assert_called_once_with(
            "app", legacy.UI_STRINGS["en"]["log_job_stopped"], level="warn")

    def test_job_started_clears_an_old_request_and_enables_the_buttons(self):
        job_cancel.request_cancel()
        legacy.App._job_started(self.app)
        self.assertFalse(job_cancel.is_cancel_requested())
        self.app._btn_stop.configure.assert_called_with(state="normal")


class HfTokenPersistTests(unittest.TestCase):
    TOKEN = "hf_abcdefghijklmnopqrstuvwxyz123456"

    def _app(self, value, saved=""):
        app = types.SimpleNamespace(
            _hf_token_var=types.SimpleNamespace(get=lambda: value),
            _hf_token_saved=saved, _hf_saved_after=None,
            _lbl_hf_saved=mock.Mock(),
            _log_line=mock.Mock(),
            _s=lambda key: legacy.UI_STRINGS["en"][key],
            after=mock.Mock(return_value="after#1"), after_cancel=mock.Mock(),
        )
        app._clear_hf_saved_label = lambda: None
        return app

    def _persist(self, app, mode="keyring"):
        with mock.patch.object(legacy, "save_hf_token", return_value=mode) as save:
            legacy.App._persist_hf_token(app)
        return save

    def _everything_shown(self, app):
        texts = [str(c) for c in app._log_line.call_args_list]
        texts += [str(c) for c in app._lbl_hf_saved.configure.call_args_list]
        return "\n".join(texts)

    def test_a_new_token_is_saved_with_a_confirmation_that_hides_it(self):
        app = self._app(f"  {self.TOKEN}  ")
        save = self._persist(app)
        save.assert_called_once_with(self.TOKEN)
        app._log_line.assert_called_once_with(
            "app", legacy.UI_STRINGS["en"]["msg_hf_token_saved"], level="info")
        app._lbl_hf_saved.configure.assert_called_with(
            text=legacy.UI_STRINGS["en"]["msg_hf_token_saved"])
        self.assertNotIn(self.TOKEN, self._everything_shown(app))
        self.assertNotIn(self.TOKEN[:8], self._everything_shown(app))

    def test_empty_field_saves_nothing(self):
        app = self._app("   ")
        with mock.patch.object(legacy, "delete_hf_token") as delete:
            self._persist(app).assert_not_called()
        delete.assert_not_called()                   # nothing was stored
        app._log_line.assert_not_called()

    def test_an_emptied_field_removes_the_stored_token_and_says_so(self):
        for removed, key, left in ((True, "msg_hf_token_removed", ""),
                                   (False, "msg_hf_token_not_removed", self.TOKEN)):
            with self.subTest(removed=removed):
                app = self._app("", saved=self.TOKEN)
                with mock.patch.object(legacy, "delete_hf_token", return_value=removed) as delete:
                    self._persist(app).assert_not_called()
                delete.assert_called_once_with()
                app._lbl_hf_saved.configure.assert_called_with(
                    text=legacy.UI_STRINGS["en"][key])
                self.assertEqual(app._hf_token_saved, left)      # a failure is tried again

    def test_leaving_the_whole_window_saves_and_removes_nothing(self):
        event = types.SimpleNamespace(type=legacy.tk.EventType.FocusOut)
        for value, in_app, expected in ((self.TOKEN, False, 0), (self.TOKEN, True, 1)):
            with self.subTest(in_app=in_app):
                app = self._app(value)
                app.focus_get = lambda found=in_app: mock.Mock() if found else None
                app._window_lost_focus = lambda a=app: legacy.App._window_lost_focus(a)
                with mock.patch.object(legacy, "save_hf_token", return_value="keyring") as save:
                    legacy.App._persist_hf_token(app, event)
                self.assertEqual(save.call_count, expected)

    def test_a_config_that_cannot_be_written_keeps_the_token_for_the_session(self):
        app = self._app(self.TOKEN)
        with mock.patch.object(legacy, "_save_secret_token",
                               side_effect=OSError(28, "No space left on device")), \
                mock.patch.object(legacy, "_keyring_available", return_value=None), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            legacy.App._persist_hf_token(app)
            legacy.App._persist_hf_token(app)        # not repeated at every focus loss
        app._log_line.assert_called_once_with(
            "app", legacy.UI_STRINGS["en"]["msg_secret_session_only"], level="warn")
        self.assertNotIn(self.TOKEN, out.getvalue())

    def test_unchanged_token_is_not_saved_again(self):
        app = self._app(self.TOKEN, saved=self.TOKEN)
        self._persist(app).assert_not_called()

    def test_session_only_storage_warns(self):
        app = self._app(self.TOKEN)
        self._persist(app, mode="session")
        app._log_line.assert_called_once_with(
            "app", legacy.UI_STRINGS["en"]["msg_secret_session_only"], level="warn")


class PastedPathsInUrlFieldTests(unittest.TestCase):
    def test_paths_go_to_the_input_list_and_urls_stay(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            clip = os.path.join(tmp, "clip one.mp4")
            with open(clip, "wb") as fh:
                fh.write(b"v")
            missing = os.path.join(tmp, "gone.mp4")
            field = mock.Mock()
            field.get.return_value = f'"{clip}"\nhttps://youtu.be/x\n{missing}\n'
            app = types.SimpleNamespace(
                _url_placeholder_active=False, _destroying=False, _url_text=field,
                _batch_files=[], _batch_listbox=mock.Mock(),
                _log_line=mock.Mock(), _log_event=mock.Mock(),
                _sync_player_playlist=mock.Mock(), _url_rejected=[],
                _refresh_url_note=mock.Mock(),
                _s=lambda key: legacy.UI_STRINGS["en"][key],
            )
            app._log_url_rejected = lambda items: legacy.App._log_url_rejected(app, items)
            legacy.App._absorb_pasted_paths(app)
        self.assertEqual(app._batch_files, [clip])
        app._batch_listbox.insert.assert_called_once_with("end", "clip one.mp4")
        field.insert.assert_called_once_with("1.0", f"https://youtu.be/x\n{missing}")
        lines = [c.args[1] for c in app._log_line.call_args_list]
        self.assertIn(f"Not found, skipped: {missing}", lines)
        self.assertIn("Added 1 file(s) from the pasted paths.", lines)
        app._sync_player_playlist.assert_called_once()

    def test_urls_only_leave_the_field_alone(self):
        field = mock.Mock()
        field.get.return_value = "https://youtu.be/x\n"
        app = types.SimpleNamespace(_url_placeholder_active=False, _destroying=False,
                                    _url_text=field, _url_rejected=[],
                                    _log_url_rejected=mock.Mock(),
                                    _refresh_url_note=mock.Mock())
        legacy.App._absorb_pasted_paths(app)
        field.delete.assert_not_called()


def _player_settings(*, autoload, keep_original=True):
    return PlayerSettings(
        volume=100, muted=False, audio="dubbed", subs_visible=False,
        autoload_result=autoload, vo_profile=None,
        keep_original_audio=keep_original,
    )


def _job_outputs_app(*, autoload, keep_original=True):
    return types.SimpleNamespace(
        _destroying=False,
        _player_results=[],
        _player_settings=_player_settings(autoload=autoload, keep_original=keep_original),
        _sync_player_playlist=mock.Mock(),
        _source_media_items=lambda: [],
        _player_controller=mock.Mock(),
        _ensure_or_show_player_status=mock.Mock(),
    )


class OnJobOutputsTests(unittest.TestCase):
    """The real ``_on_job_outputs`` handoff: Results, autoload and A/B source."""

    def _output(self, path, *, source="/videos/src.mp4", srt=None):
        return JobOutput(video_path=path, subtitle_path=srt,
                         source_path=source, title=None)

    def test_autoload_off_adds_results_without_loading(self):
        app = _job_outputs_app(autoload=False)
        legacy.App._on_job_outputs(app, [self._output("/videos/a.mp4")])
        self.assertEqual([x.path for x in app._player_results], ["/videos/a.mp4"])
        app._sync_player_playlist.assert_called_once()
        app._player_controller.load.assert_not_called()
        app._player_controller.set_playlist.assert_not_called()

    def test_autoload_on_loads_only_the_first_of_three_paused(self):
        app = _job_outputs_app(autoload=True)
        outs = [self._output(f"/videos/{n}.mp4") for n in ("a", "b", "c")]
        legacy.App._on_job_outputs(app, outs)
        self.assertEqual([x.path for x in app._player_results],
                         ["/videos/a.mp4", "/videos/b.mp4", "/videos/c.mp4"])
        app._player_controller.load.assert_called_once()
        self.assertEqual(app._player_controller.load.call_args.args[0].path,
                         "/videos/a.mp4")
        self.assertTrue(app._player_controller.load.call_args.kwargs.get("paused"))
        app._player_controller.set_playlist.assert_called_once()

    def test_results_are_deduplicated_by_path(self):
        app = _job_outputs_app(autoload=False)
        legacy.App._on_job_outputs(app, [self._output("/videos/a.mp4")])
        legacy.App._on_job_outputs(app, [self._output("/videos/a.mp4")])
        self.assertEqual([x.path for x in app._player_results], ["/videos/a.mp4"])

    def test_source_path_dropped_when_original_is_embedded(self):
        app = _job_outputs_app(autoload=False, keep_original=True)
        legacy.App._on_job_outputs(
            app, [self._output("/videos/a.mp4", source="/videos/src.mp4")])
        self.assertIsNone(app._player_results[0].source_path)

    def test_source_path_kept_when_original_not_embedded(self):
        app = _job_outputs_app(autoload=False, keep_original=False)
        legacy.App._on_job_outputs(
            app, [self._output("/videos/a.mp4", source="/videos/src.mp4")])
        self.assertEqual(app._player_results[0].source_path, "/videos/src.mp4")

    def test_outputs_without_video_are_skipped(self):
        app = _job_outputs_app(autoload=True)
        legacy.App._on_job_outputs(
            app, [JobOutput(video_path=None, subtitle_path="/videos/a.srt")])
        self.assertEqual(app._player_results, [])
        app._player_controller.load.assert_not_called()


if __name__ == "__main__":
    unittest.main()
