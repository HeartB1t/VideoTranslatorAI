import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from unittest.mock import Mock

import video_translator_gui as gui
from videotranslator.input_source import _joined_for_mpv


class LiveTransportRoutingTests(unittest.TestCase):
    def test_original_mute_routes_to_session(self):
        gui.App._on_live_command(self.app, "original_mute", {"muted": True})
        self.session.set_original_muted.assert_called_once_with(True)

    def setUp(self):
        self.session = Mock()
        self.controller = Mock()
        self.controller.state = SimpleNamespace(position=15.0, duration=22.0, volume=100,
                                                item=SimpleNamespace(path="/v.mp4"))
        self.app = SimpleNamespace(
            _live_session=self.session, _player_controller=self.controller,
            _player_clock=Mock(), _stop_live_session=Mock(), _log_event=Mock())

    def test_live_pause_is_an_intent_not_a_second_player_writer(self):
        gui.App._on_player_command(self.app, "play_pause", {})
        self.session.toggle_user_pause.assert_called_once_with()
        self.controller.play_pause.assert_not_called()

    def test_regular_player_keeps_its_pause_behavior(self):
        self.app._live_session = None
        gui.App._on_player_command(self.app, "play_pause", {})
        self.controller.play_pause.assert_called_once_with()

    def test_live_relative_seek_uses_same_bounded_target_for_both_consumers(self):
        for name, expected in (("back_10", 5.0), ("forward_10", 22.0)):
            gui.App._on_player_command(self.app, name, {})
            self.controller.seek.assert_called_with(expected)
            self.session.notify_user_seek.assert_called_with(expected)

    def test_drag_restarts_pipeline_only_on_release(self):
        for target in (3, 9, 14):
            gui.App._on_player_command(self.app, "seek", {"seconds": target, "dragging": True})
        self.session.notify_user_seek.assert_not_called()
        self.controller.seek.assert_not_called()
        gui.App._on_player_command(self.app, "seek", {"seconds": 14})
        self.session.notify_user_seek.assert_called_once_with(14)
        self.controller.seek.assert_called_once_with(14, dragging=False)

    def test_live_drag_without_a_seek_does_not_arm_the_restart_wait(self):
        # A live drag sends no seek (only the release does): arming the clock's
        # restart wait here would strand it invalid if the release is lost.
        for target in (3, 9, 14):
            gui.App._on_player_command(self.app, "seek", {"seconds": target, "dragging": True})
        self.app._player_clock.expect_restart.assert_not_called()
        gui.App._on_player_command(self.app, "seek", {"seconds": 14})
        self.app._player_clock.expect_restart.assert_called_once_with()

    def test_relative_seeks_still_arm_the_restart_wait(self):
        gui.App._on_player_command(self.app, "back_10", {})
        self.app._player_clock.expect_restart.assert_called_once_with()

    def test_transport_without_media_explains_instead_of_doing_nothing(self):
        self.app._live_session = None
        self.controller.state.item = None
        self.controller.has_playlist = False
        self.app._player_log = Mock()
        self.app._s = lambda key: key
        for name in ("play_pause", "forward_10", "next"):
            gui.App._on_player_command(self.app, name, {})
        self.assertEqual([c.args[0] for c in self.app._player_log.call_args_list],
                         ["player_no_media_hint"] * 3)
        self.controller.play_pause.assert_not_called()
        self.controller.next.assert_not_called()
        self.controller.has_playlist = True           # next loads from the playlist
        gui.App._on_player_command(self.app, "next", {})
        self.controller.next.assert_called_once_with()
        gui.App._on_player_command(self.app, "volume", {"value": 50})
        self.controller.set_volume.assert_called_once_with(50)

    def test_player_stop_also_stops_live_outputs(self):
        gui.App._on_player_command(self.app, "stop", {})
        self.app._stop_live_session.assert_called_once_with()
        self.controller.stop.assert_called_once_with()


class UnsupportedPythonTests(unittest.TestCase):
    """The relaunch to a supported Python happens before the window
    (system_packages.relaunch_on_unsupported_python); the GUI only explains
    when none was found, and logs a start that was relaunched."""

    def _app(self, **extra):
        return SimpleNamespace(_install_deps=Mock(), _install_ffmpeg=Mock(),
                               _explain_unsupported_python=Mock(), after=Mock(),
                               _pending_pkgs_after_ffmpeg=[], **extra)

    def test_no_pip_attempt_on_an_unsupported_python(self):
        app = self._app()
        with mock.patch.object(gui, "check_dependencies", return_value=(["faster-whisper"], [])), \
                mock.patch.object(gui._system_packages, "python_supported", return_value=False):
            gui.App._check_deps_on_start(app)
        app._explain_unsupported_python.assert_called_once_with(["faster-whisper"])
        app._install_deps.assert_not_called()
        app._install_ffmpeg.assert_not_called()

    def test_a_supported_python_installs_as_before(self):
        app = self._app()
        with mock.patch.object(gui, "check_dependencies", return_value=(["faster-whisper"], [])), \
                mock.patch.object(gui._system_packages, "python_supported", return_value=True):
            gui.App._check_deps_on_start(app)
        app._install_deps.assert_called_once_with(["faster-whisper"])
        app._explain_unsupported_python.assert_not_called()

    def test_without_a_supported_interpreter_the_message_says_what_to_install(self):
        texts = {"msg_python_unsupported": "unsupported {version} {torch} {supported}",
                 "msg_python_none": "none: install {supported}"}
        app = SimpleNamespace(_s=texts.__getitem__, _log_line=Mock())
        with mock.patch.object(gui.messagebox, "showwarning") as warn:
            gui.App._explain_unsupported_python(app, ["faster-whisper"])
        text = app._log_line.call_args_list[0].args[1]
        self.assertTrue(text.startswith("unsupported 3."), text)
        self.assertIn("3.9-3.13", text)
        self.assertEqual(app._log_line.call_args_list[1].args[1],
                         "missing: faster-whisper; no pip install attempted")
        warn.assert_called_once_with("Python", text + "\n\nnone: install 3.9-3.13", parent=app)

    def test_a_relaunched_start_is_logged_in_every_language(self):
        for lang in gui.UI_STRINGS:
            app = SimpleNamespace(_s=lambda key, lang=lang: gui.UI_STRINGS[lang][key])
            note = gui.App._relaunch_note(app, {"VTAI_RELAUNCHED_FROM": "3.14"})
            self.assertIn("3.14", note)
            self.assertIn(gui.sys.executable, note)
            self.assertIn("2.6-2.7", note)
        self.assertIsNone(gui.App._relaunch_note(app, {}))


class SwitchToMarianTests(unittest.TestCase):
    def test_the_banner_button_switches_the_session_and_the_row(self):
        session, bar = Mock(), Mock()
        app = SimpleNamespace(_live_session=session, _live_bar=bar, _log_event=Mock(),
                              _schedule_live_save=Mock(), _refresh_live_voice_info=Mock())
        gui.App._on_live_command(app, "switch_marian", {})
        session.set_engine.assert_called_once_with("marian")
        bar.set_engine_code.assert_called_once_with("marian")
        bar.clear_banner.assert_called_once_with()
        app._schedule_live_save.assert_not_called()    # a choice for this session only

    def test_without_a_session_the_button_does_nothing(self):
        bar = Mock()
        app = SimpleNamespace(_live_session=None, _live_bar=bar, _log_event=Mock(),
                              _schedule_live_save=Mock())
        gui.App._on_live_command(app, "switch_marian", {})
        bar.set_engine_code.assert_not_called()


class FinishLiveSessionTests(unittest.TestCase):
    def test_the_end_drops_the_warnings_about_the_running_session(self):
        bar = Mock()
        app = SimpleNamespace(
            _live_session=None, _live_last_status=None, _live_stopping=True,
            _live_poll_after=None, _live_bar=bar, _refresh_live_bar_enabled=Mock(),
            _refresh_live_heavy_model_hint=Mock(), _log_event=Mock())
        gui.App._finish_live_session(app)
        self.assertEqual([c[0] for c in bar.method_calls],
                         ["drop_session_warning", "set_active"])
        bar.set_active.assert_called_once_with(False)


    def test_the_end_of_a_session_is_logged_once(self):
        app = SimpleNamespace(
            _live_session=Mock(), _live_last_status=SimpleNamespace(voiced=7, voice_dropped=0),
            _live_stopping=True, _live_poll_after=None, _live_bar=Mock(),
            _refresh_live_bar_enabled=Mock(), _refresh_live_heavy_model_hint=Mock(),
            _log_event=Mock(), _redirecting_thread_factory=Mock())
        gui.App._finish_live_session(app)
        gui.App._finish_live_session(app)
        app._log_event.assert_called_once_with("log_live_end", spoken=7, lost=0)


class HeavyModelHintRefreshTests(unittest.TestCase):
    """The proactive heavy-model hint: one rule for every call site."""

    def _app(self, *, banner_key=None, banner_is_error=False, model="qwen3:32b",
             engine="ollama"):
        bar = Mock()
        bar.current_settings.return_value = {"engine": engine}
        bar.current_banner_key.return_value = banner_key
        bar.current_banner_is_error.return_value = banner_is_error
        return SimpleNamespace(_live_bar=bar, _live_session=None,
                               _ollama_model_var=_Var(model))

    def test_the_hint_never_replaces_an_error(self):
        # A failed session (or a refused start) left its error up: it stays until
        # the user closes it or a new session starts, whatever refreshes the hint.
        app = self._app(banner_key="live_err_ollama", banner_is_error=True)
        gui.App._refresh_live_heavy_model_hint(app)
        app._live_bar.show_banner.assert_not_called()
        app._live_bar.clear_banner.assert_not_called()

    def test_the_hint_shows_on_a_free_bar_or_over_a_session_warning(self):
        for banner_key in (None, "live_warn_engine_slow_ollama"):
            with self.subTest(banner_key=banner_key):
                app = self._app(banner_key=banner_key)
                gui.App._refresh_live_heavy_model_hint(app)
                app._live_bar.show_banner.assert_called_once_with(
                    "live_hint_heavy_model", {"model": "qwen3:32b"})

    def test_a_lighter_model_or_another_engine_drops_the_hint(self):
        for model, engine in (("qwen3:8b", "ollama"), ("qwen3:32b", "marian")):
            with self.subTest(model=model, engine=engine):
                app = self._app(banner_key="live_hint_heavy_model", model=model,
                                engine=engine)
                gui.App._refresh_live_heavy_model_hint(app)
                app._live_bar.clear_banner.assert_called_once_with()
                app._live_bar.show_banner.assert_not_called()


class PollLiveStatusTests(unittest.TestCase):
    def _app(self, bar, **extra):
        return SimpleNamespace(
            _live_session=Mock(), _destroying=False, _live_poll_after="x",
            _live_bar=bar, _live_last_status=None, _live_startup_pending=False,
            _player_log=Mock(), _schedule_live_poll=Mock(),
            _finish_live_session=Mock(), **extra)

    def test_a_render_failure_does_not_break_the_poll_chain(self):
        bar = Mock()
        bar.render.side_effect = RuntimeError("boom")
        app = self._app(bar)
        gui.App._poll_live_status(app)
        # The chain keeps going and the session is not torn down on a transient error.
        app._schedule_live_poll.assert_called_once_with()
        app._finish_live_session.assert_not_called()
        app._player_log.assert_called_once()

    def test_the_poll_error_is_logged_once_not_at_4hz(self):
        bar = Mock()
        bar.render.side_effect = RuntimeError("boom")
        app = self._app(bar)
        for _ in range(3):
            gui.App._poll_live_status(app)
        app._player_log.assert_called_once()             # warned once, not per tick
        self.assertEqual(app._schedule_live_poll.call_count, 3)

    def test_a_terminal_state_still_finishes_the_session(self):
        bar = Mock()
        app = self._app(bar)
        app._live_session.status.return_value = SimpleNamespace(
            state="ended", startup_ready=True)
        gui.App._poll_live_status(app)
        app._finish_live_session.assert_called_once_with()
        app._schedule_live_poll.assert_not_called()


class LiveChoicesPersistenceTests(unittest.TestCase):
    """The live bar remembers mode/engine/dub/subs/delay across launches."""

    def _bar(self, kind="file"):
        return SimpleNamespace(source_kind=kind, current_settings=lambda: {
            "mode": "live", "delay": 12.5, "engine": "ollama",
            "dub": False, "subs": True})

    def test_choice_changes_schedule_a_save_even_without_a_session(self):
        for intent in ("mode", "delay", "engine", "dub", "subs"):
            app = SimpleNamespace(_live_session=None, _schedule_live_save=Mock(),
                                  _log_event=Mock(), _refresh_live_voice_info=Mock(),
                                  _refresh_live_heavy_model_hint=Mock())
            gui.App._on_live_command(app, intent, {})
            app._schedule_live_save.assert_called_once_with()

    def test_original_mute_is_not_persisted(self):
        app = SimpleNamespace(_live_session=Mock(), _schedule_live_save=Mock(),
                              _log_event=Mock())
        gui.App._on_live_command(app, "original_mute", {"muted": True})
        app._log_event.assert_called_once_with("log_live", command="original_mute",
                                               value="muted=True")
        app._schedule_live_save.assert_not_called()

    def test_save_writes_config_keys_with_delay_by_slider_range(self):
        for kind, key in (("file", "live_file_ahead_s"), ("url", "live_delay_s")):
            app = SimpleNamespace(_live_bar=self._bar(kind), _live_save_after=None)
            with mock.patch.object(gui, "save_config") as save:
                gui.App._save_live_choices(app)
            save.assert_called_once_with({
                "live_sync_mode": "live", "live_engine": "ollama",
                "live_dub_enabled": False, "live_subs_enabled": True,
                key: 12.5})

    def test_saved_choices_round_trip_through_normalize(self):
        app = SimpleNamespace(_live_bar=self._bar("file"), _live_save_after=None)
        with mock.patch.object(gui, "save_config") as save:
            gui.App._save_live_choices(app)
        settings = gui._player_settings_module.normalize_live_settings(
            save.call_args.args[0])
        self.assertEqual((settings.sync_mode, settings.engine, settings.dub_enabled,
                          settings.subs_enabled, settings.file_ahead_s),
                         ("live", "ollama", False, True, 12.5))

    def test_schedule_debounces_slider_drags(self):
        app = SimpleNamespace(_live_save_after="old", after=Mock(return_value="new"),
                              after_cancel=Mock(), _save_live_choices=Mock())
        gui.App._schedule_live_save(app)
        app.after_cancel.assert_called_once_with("old")
        self.assertEqual(app._live_save_after, "new")
        app._save_live_choices.assert_not_called()


class _Var:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class ModelChoicesTests(unittest.TestCase):
    """'Models for this PC': apply, restore previous, survive a restart."""

    def setUp(self):
        self.config = {}
        self.enterContext(mock.patch.object(gui, "load_config",
                                            side_effect=lambda: dict(self.config)))
        self.enterContext(mock.patch.object(gui, "save_config",
                                            side_effect=self.config.update))
        self.app = SimpleNamespace(
            _model=_Var("small"), _translation_engine=_Var("google"),
            _ollama_model_var=_Var("qwen3:8b"), _use_xtts=_Var(False),
            _use_voicebox=_Var(False),
            _active_profile=_Var("balanced"), _live_bar=Mock(), _destroying=False,
            _on_engine_change=Mock(), _update_profile_buttons=Mock(),
            _update_start_summary=Mock(), _models_choice_restored=False,
            _refresh_live_heavy_model_hint=Mock())
        for name in ("_current_model_choices", "_set_model_choices"):
            setattr(self.app, name, getattr(gui.App, name).__get__(self.app))

    def test_current_choices_map_the_gui_state(self):
        self.config["live_asr_model"] = "base"
        self.assertEqual(self.app._current_model_choices(),
                         {"asr": "small", "asr_live": "base", "mt": "google", "tts": "edge"})
        self.app._translation_engine.set("llm_ollama")
        self.app._use_xtts.set(True)
        self.assertEqual(self.app._current_model_choices()["mt"], "qwen3:8b")
        self.assertEqual(self.app._current_model_choices()["tts"], "xtts")

    def test_set_choices_updates_batch_and_live_settings(self):
        gui.App._set_model_choices(self.app, {"asr": "large-v3", "asr_live": "medium",
                                              "mt": "qwen3:14b", "tts": "xtts"})
        self.assertEqual((self.app._model.get(), self.app._translation_engine.get(),
                          self.app._ollama_model_var.get(), self.app._use_xtts.get()),
                         ("large-v3", "llm_ollama", "qwen3:14b", True))
        self.assertEqual((self.config["live_asr_model"], self.config["live_engine"]),
                         ("medium", "ollama"))
        self.app._live_bar.set_config_values.assert_called_once()
        self.assertEqual(self.app._active_profile.get(), "custom")
        self.app._on_engine_change.assert_called_once_with()

    def test_voicebox_choice_turns_xtts_off(self):
        self.app._use_xtts.set(True)
        gui.App._set_model_choices(self.app, {"tts": "voicebox"})
        self.assertEqual((self.app._use_voicebox.get(), self.app._use_xtts.get()),
                         (True, False))
        self.assertEqual(self.app._current_model_choices()["tts"], "voicebox")
        gui.App._set_model_choices(self.app, {"tts": "edge"})
        self.assertFalse(self.app._use_voicebox.get())

    def test_unknown_values_are_ignored(self):
        gui.App._set_model_choices(self.app, {"asr": "huge", "mt": "bing", "tts": "robot",
                                              "asr_live": "giant"})
        self.assertEqual((self.app._model.get(), self.app._translation_engine.get(),
                          self.app._use_xtts.get()), ("small", "google", False))
        self.assertNotIn("live_asr_model", self.config)

    def test_apply_saves_previous_and_revert_swaps_back(self):
        new = {"asr": "medium", "asr_live": "small", "mt": "marian", "tts": "edge"}
        gui.App._apply_model_choices(self.app, new)
        self.assertEqual(self.config[gui._MODELS_CHOICE_KEY], new)
        self.assertEqual(self.config[gui._MODELS_PREVIOUS_KEY]["asr"], "small")
        self.assertEqual(self.app._model.get(), "medium")
        restored = gui.App._revert_model_choices(self.app)
        self.assertEqual(restored["asr"], "small")
        self.assertEqual(self.app._model.get(), "small")
        self.assertEqual(self.config[gui._MODELS_PREVIOUS_KEY]["asr"], "medium")

    def test_revert_without_previous_returns_none(self):
        self.assertIsNone(gui.App._revert_model_choices(self.app))

    def test_startup_restores_the_applied_choices(self):
        self.config[gui._MODELS_CHOICE_KEY] = {"asr": "tiny", "mt": "deepl"}
        gui.App._restore_model_choices(self.app)
        self.assertEqual((self.app._model.get(), self.app._translation_engine.get()),
                         ("tiny", "deepl"))
        self.assertTrue(self.app._models_choice_restored)

    def test_startup_logs_the_job_summary_again_after_the_restore(self):
        # The session header logs the job summary before the restore, which
        # runs 1 s later: on the Windows VM it said "Google Translate" while
        # the restored choice was Ollama qwen3:32b.
        self.app._summary_var, self.app._log_line = _Var("DeepL, tiny"), Mock()
        gui.App._restore_model_choices(self.app)
        self.app._log_line.assert_not_called()          # nothing saved, nothing new
        self.config[gui._MODELS_CHOICE_KEY] = {"asr": "tiny", "mt": "deepl"}
        gui.App._restore_model_choices(self.app)
        self.app._log_line.assert_called_once_with("job", "DeepL, tiny")

    def test_a_preset_click_forgets_the_window_choice(self):
        self.config[gui._MODELS_CHOICE_KEY] = {"asr": "tiny"}
        app = SimpleNamespace(**vars(self.app), _no_demucs=_Var(False),
                              _use_lipsync=_Var(False))
        gui.App._apply_profile(app, "fast")
        self.assertIsNone(self.config[gui._MODELS_CHOICE_KEY])
        self.assertEqual(app._model.get(), "small")


class LaunchLiveSessionConfigTests(unittest.TestCase):
    """What the window settings put into a live session's configuration."""

    def _launch(self, config, *, el_key="", source="/v.mp4", keywords=""):
        bar = Mock()
        bar.current_settings.return_value = {
            "mode": "delayed", "delay": 8.0, "engine": "marian", "dub": False,
            "subs": True, "original_mute": False}
        app = SimpleNamespace(
            _live_bar=bar, _lang_tgt=_Var("it"), _lang_src=_Var("en"),
            _player_controller=Mock(state=SimpleNamespace(position=0.0), paused=False),
            _live_voice_for=lambda tgt: "it-IT-X", _deepl_key_var=_Var(""),
            _hotwords_var=_Var(keywords),
            _ollama_url_var=_Var(""), _ollama_model_var=_Var(""),
            _voice_backend=None, _player_backend=Mock(), _player_clock=Mock(),
            _player_log=Mock(), _log_line=Mock(), _s=lambda key: key,
            _log_event=Mock(), _live_voice_info_text=lambda: "voice",
            _redirecting_thread_factory=None,
            _schedule_live_poll=Mock(), _request_voice_backend=Mock(),
            _refresh_live_bar_enabled=Mock(), _refresh_live_heavy_model_hint=Mock(),
            _live_resolving=True)
        app._elevenlabs_settings = lambda: dict(config.get("elevenlabs") or {})
        app._live_tts_opts = gui.App._live_tts_opts.__get__(app)
        captured = {}

        def session(cfg, **kw):
            captured["cfg"] = cfg
            return Mock()
        with mock.patch.object(gui, "load_config", return_value=config), \
                mock.patch.object(gui, "load_elevenlabs_key", return_value=el_key), \
                mock.patch.object(gui._live_session_module, "LiveSession", side_effect=session):
            gui.App._launch_live_session(app, source, "file", title=None)
        return captured["cfg"]

    def test_the_decoder_opens_the_audio_of_joined_streams(self):
        joined = _joined_for_mpv("https://cdn/v?a=%2C1", "https://cdn/a?b=%2C2")
        self.assertEqual(self._launch({}, source=joined).source, "https://cdn/a?b=%2C2")
        self.assertEqual(self._launch({}).source, "/v.mp4")
        # the model benchmark reads the loaded media too
        app = SimpleNamespace(_player_backend=Mock(), _player_controller=Mock(
            state=SimpleNamespace(item=SimpleNamespace(path=joined, kind="source"))))
        self.assertEqual(gui.App._live_media_path(app), "https://cdn/a?b=%2C2")

    def test_the_keywords_reach_the_live_speech_recognition(self):
        self.assertEqual(self._launch({}, keywords="Nmap, Kali Linux").hotwords,
                         ["Nmap", "Kali Linux"])
        self.assertIsNone(self._launch({}).hotwords)

    def test_file_slider_is_the_file_buffer(self):
        settings = self._launch({}).settings
        self.assertEqual((settings.file_ahead_s, settings.delay_s), (8.0, None))

    def test_live_asr_model_from_the_models_window_reaches_the_session(self):
        self.assertEqual(self._launch({"live_asr_model": "base"}).settings.asr_model, "base")
        self.assertEqual(self._launch({}).settings.asr_model, "auto")

    def test_elevenlabs_options_reach_the_session_only_when_complete(self):
        el = {"enabled": True, "voice_id": "v", "model_id": "eleven_flash_v2_5",
              "fallback": False}
        cfg = self._launch({"elevenlabs": el}, el_key="sk")
        self.assertEqual(cfg.tts_opts, {"engine": "elevenlabs", "api_key": "sk",
                                        "voice_id": "v", "model_id": "eleven_flash_v2_5",
                                        "fallback": False})
        self.assertEqual(self._launch({"elevenlabs": el}, el_key="").tts_opts, {})
        self.assertEqual(self._launch({"elevenlabs": {**el, "enabled": False}},
                                      el_key="sk").tts_opts, {})


class LanguageNameTests(unittest.TestCase):
    def test_languages_are_named_in_their_own_language(self):
        self.assertEqual(gui.LANGUAGES["de"]["name"], "🇩🇪 Deutsch")
        self.assertEqual(gui.LANGUAGES["ja"]["name"], "🇯🇵 日本語")
        self.assertEqual(set(gui.LANGUAGE_NATIVE_NAMES), set(gui.LANGUAGES))

    def test_auto_detect_label_follows_the_ui_language(self):
        for lang in ("en", "it", "de"):
            app = SimpleNamespace(_s=lambda key, lang=lang: gui.UI_STRINGS[lang][key])
            labels = gui.App._source_lang_labels(app)
            self.assertEqual(labels[0], "🔍 " + gui.UI_STRINGS[lang]["lang_auto_detect"])
            self.assertEqual(labels[1:], [gui.SOURCE_LANGS[c]
                                          for c in gui.SOURCE_LANG_CODES[1:]])
        self.assertEqual(gui.UI_STRINGS["de"]["lang_auto_detect"], "Automatisch erkennen")


class VoiceboxCheckTests(unittest.TestCase):
    def test_result_text_is_built_on_the_tk_thread(self):
        app = SimpleNamespace(_destroying=False, _lbl_vb_status=Mock(),
                              _btn_vb_check=Mock(), _log_line=Mock(),
                              _s=lambda key: {"vb_ok": "ok {device}",
                                              "vb_unreachable": "down {url}"}[key])
        app._vb_status = lambda text, level="info": gui.App._vb_status(app, text, level)
        gui.App._show_voicebox_check(app, "http://127.0.0.1:17493", "CUDA")
        app._lbl_vb_status.configure.assert_called_with(text="ok CUDA")
        gui.App._show_voicebox_check(app, "http://127.0.0.1:17493", None)
        app._lbl_vb_status.configure.assert_called_with(text="down http://127.0.0.1:17493")
        app._btn_vb_check.configure.assert_called_with(state="normal")
        app._log_line.assert_called_with("voicebox", "down http://127.0.0.1:17493", "warn")




class ButtonSymbolTests(unittest.TestCase):
    """Symbols in the UI texts must be in the base UI fonts: Tk borrows a
    missing glyph from another font, and on a Windows VM that failed for
    "⬇ Scarica e Traduci" (an empty box), while ▶ and ▲ always showed."""

    def test_no_ui_text_uses_the_arrows_segoe_ui_lacks(self):
        offenders = [(lang, key) for lang, table in gui.UI_STRINGS.items()
                     for key, text in table.items()
                     if any(0x2B00 <= ord(char) <= 0x2BFF for char in str(text))]
        self.assertEqual(offenders, [])

    def test_the_download_button_keeps_a_plain_arrow_in_every_language(self):
        wrong = [lang for lang, table in gui.UI_STRINGS.items()
                 if not table["btn_download"].startswith("↓ ")]
        self.assertEqual(wrong, [])


class OllamaCheckTests(unittest.TestCase):
    URL = "http://localhost:11434"

    def _app(self, lang="en"):
        app = SimpleNamespace(_destroying=False, _lbl_ollama_status=Mock(),
                              _btn_ollama_check=Mock(), _log_line=Mock(),
                              _set_ollama_badge=Mock(),
                              _OLLAMA_CHECK_TEXTS=gui.App._OLLAMA_CHECK_TEXTS,
                              _OLLAMA_BADGE_LEVELS=gui.App._OLLAMA_BADGE_LEVELS,
                              _s=lambda key: gui.UI_STRINGS[lang][key])
        app._ollama_status = lambda text, level="info": gui.App._ollama_status(app, text, level)
        app._ollama_check_text = lambda url, model, result: gui.App._ollama_check_text(
            app, url, model, result)
        return app

    # -- the header dot: grey on Windows and Linux even with "Ollama pronto" in the log --

    def test_the_verify_answer_lights_the_header_dot(self):
        from videotranslator.ollama_runtime import OllamaCheck
        for state, level in (("ready", "ok"), ("fallback", "warn"), ("missing", None),
                             ("stopped", None), ("absent", None), ("unreachable", None)):
            with self.subTest(state=state):
                app = self._app("en")
                gui.App._show_ollama_check(app, self.URL, "qwen3:8b",
                                           OllamaCheck(state, "0.34.4", "qwen3:8b"))
                text = app._log_line.call_args.args[1]
                app._set_ollama_badge.assert_called_once_with(level, text)

    def test_the_dot_takes_the_colour_of_its_level_and_keeps_the_text_for_the_tip(self):
        app = SimpleNamespace(_ollama_badge_dot=Mock(), _ollama_badge_text="")
        gui.App._set_ollama_badge(app, "ok", "Ollama 0.34.4 answers")
        app._ollama_badge_dot.configure.assert_called_with(fg=gui.OK)
        self.assertEqual(app._ollama_badge_text, "Ollama 0.34.4 answers")
        gui.App._set_ollama_badge(app, "warn", "other model")
        app._ollama_badge_dot.configure.assert_called_with(fg=gui.WARN)
        gui.App._set_ollama_badge(app, None, "")
        app._ollama_badge_dot.configure.assert_called_with(fg=gui.FG2)
        # before the header exists (a check that answers very early): no error
        gui.App._set_ollama_badge(SimpleNamespace(), "ok", "x")

    def test_the_startup_check_lights_the_dot_without_a_log_line(self):
        from videotranslator.ollama_runtime import OllamaCheck
        app = self._app("it")
        gui.App._ollama_badge_from_check(app, self.URL, "qwen3:32b",
                                         OllamaCheck("ready", "0.34.4", "qwen3:32b"))
        app._set_ollama_badge.assert_called_once_with(
            "ok", "Ollama 0.34.4 risponde su http://localhost:11434: il modello qwen3:32b è pronto.")
        app._log_line.assert_not_called()
        app._lbl_ollama_status.configure.assert_not_called()

    def test_the_preparation_before_a_translation_sets_the_dot(self):
        app = SimpleNamespace(_ollama_setup_running=True, _ollama_setup_pending=[],
                              _set_ollama_badge=Mock(), _s=lambda key: gui.UI_STRINGS["en"][key],
                              _ollama_ready_note=(self.URL, "qwen3:8b"))
        gui.App._ollama_setup_done(app, True, None)
        app._set_ollama_badge.assert_called_once_with(
            "ok", gui.UI_STRINGS["en"]["ollama_ready"].format(ollama="Ollama", url=self.URL,
                                                             model="qwen3:8b"))
        app._set_ollama_badge.reset_mock()
        gui.App._ollama_setup_done(app, False, None)    # unreachable, refused, not pulled
        app._set_ollama_badge.assert_called_once_with(None, "")

    def test_ready_names_version_address_and_model(self):
        from videotranslator.ollama_runtime import OllamaCheck
        app = self._app("it")
        gui.App._show_ollama_check(app, self.URL, "qwen3:14b",
                                   OllamaCheck("ready", "0.12.3", "qwen3:14b"))
        text = "Ollama 0.12.3 risponde su http://localhost:11434: il modello qwen3:14b è pronto."
        app._lbl_ollama_status.configure.assert_called_with(text=text)
        app._log_line.assert_called_with("ollama", text, "info")
        app._btn_ollama_check.configure.assert_called_with(state="normal")

    def test_fallback_names_the_model_that_will_be_used_and_warns(self):
        from videotranslator.ollama_runtime import OllamaCheck
        app = self._app("en")
        gui.App._show_ollama_check(app, self.URL, "qwen3:14b",
                                   OllamaCheck("fallback", "", "qwen3:8b"))
        text = app._log_line.call_args.args[1]
        self.assertTrue(text.startswith("Ollama answers at"), text)     # no version: "Ollama"
        self.assertIn("qwen3:14b", text)
        self.assertIn("qwen3:8b", text)
        self.assertEqual(app._log_line.call_args.args[2], "warn")

    def test_a_failed_check_reads_as_unreachable(self):
        app = self._app("en")
        gui.App._show_ollama_check(app, self.URL, "qwen3:14b", None)
        self.assertEqual(app._log_line.call_args.args[1:],
                         (gui.UI_STRINGS["en"]["ollama_unreachable"].format(url=self.URL), "warn"))

    def test_every_answer_formats_in_every_language(self):
        from videotranslator.ollama_runtime import OllamaCheck
        for lang in gui.UI_STRINGS:
            for state in gui.App._OLLAMA_CHECK_TEXTS:
                with self.subTest(lang=lang, state=state):
                    app = self._app(lang)
                    gui.App._show_ollama_check(app, self.URL, "qwen3:14b",
                                               OllamaCheck(state, "0.12.3", "qwen3:8b"))
                    self.assertNotIn("{", app._log_line.call_args.args[1])


class LiveVoiceForTests(unittest.TestCase):
    def _call(self, current, tgt):
        fake = SimpleNamespace(_voice=SimpleNamespace(get=lambda: current))
        return gui.App._live_voice_for(fake, tgt)

    def test_keeps_the_user_voice_when_it_fits_the_target(self):
        voices = gui.LANGUAGES["it"]["voices"]
        self.assertEqual(self._call(voices[1], "it"), voices[1])

    def test_falls_back_to_the_first_catalog_voice(self):
        # an English voice cannot be used for an Italian dub
        self.assertEqual(self._call("en-US-JennyNeural", "it"),
                         gui.LANGUAGES["it"]["voices"][0])

    def test_unknown_target_returns_the_current_voice(self):
        self.assertEqual(self._call("whatever", "zz"), "whatever")


class _FakeVoice:
    def __init__(self):
        self.terminated = False

    def terminate(self, _timeout):
        self.terminated = True
        return True


class RequestVoiceBackendTests(unittest.TestCase):
    """The voice mpv is built on a worker and adopted on Tk only if still valid."""

    def _fake(self, *, session=None):
        threads, posted, logged, stopped = [], [], [], []
        fake = SimpleNamespace(
            _destroying=False, _player_backend=object(), _player_bridge=object(),
            _voice_backend=None, _voice_lock=threading.Lock(),
            _voice_build_token=None, _voice_built=None, _voice_init_thread=None,
            _live_session=session, _player_log=logged.append,
            threads=threads, posted=posted, logged=logged, stopped=stopped)
        fake._redirecting_thread_factory = (
            lambda target, name=None: threads.append(target) or SimpleNamespace(
                start=lambda: None, is_alive=lambda: False, join=lambda *_a: None))
        fake._post_if_alive = posted.append
        fake._on_voice_backend_ready = lambda: gui.App._on_voice_backend_ready(fake)
        fake._on_voice_backend_failed = (
            lambda exc: gui.App._on_voice_backend_failed(fake, exc))
        fake._terminate_voice_async = stopped.append
        return fake

    def _build(self, fake, create):
        # Patches stay active for the whole test: the worker runs after this
        # returns, and must never reach the real libmpv.
        self.enterContext(mock.patch.object(gui._libmpv_runtime, "load_mpv",
                                            return_value="MOD"))
        self.enterContext(mock.patch.object(gui._player_engine,
                                            "create_voice_backend", create))
        gui.App._request_voice_backend(fake)
        return list(fake.threads)

    def test_libmpv_runs_on_the_worker_not_on_tk(self):
        voice = _FakeVoice()
        calls = []
        create = lambda **kw: calls.append(kw) or voice
        fake = self._fake()
        with mock.patch.object(gui._libmpv_runtime, "load_mpv", return_value="MOD"), \
                mock.patch.object(gui._player_engine, "create_voice_backend", create):
            gui.App._request_voice_backend(fake)
            self.assertEqual(calls, [])                   # nothing built on Tk
            fake.threads[0]()                             # the worker runs it
        self.assertIs(calls[0]["bridge"], fake._player_bridge)
        for fn in fake.posted:
            fn()
        self.assertIs(fake._voice_backend, voice)

    def test_only_one_build_at_a_time(self):
        fake = self._fake()
        self._build(fake, lambda **kw: _FakeVoice())
        with mock.patch.object(gui._libmpv_runtime, "load_mpv", return_value="MOD"):
            gui.App._request_voice_backend(fake)
        self.assertEqual(len(fake.threads), 1)

    def test_ready_backend_is_attached_to_the_running_session(self):
        session = Mock()
        fake = self._fake(session=session)
        voice = _FakeVoice()
        worker, = self._build(fake, lambda **kw: voice)
        worker()
        fake.posted[0]()
        session.attach_voice.assert_called_once_with(voice)

    def test_result_for_a_replaced_bridge_is_terminated_not_adopted(self):
        fake = self._fake()
        voice = _FakeVoice()
        worker, = self._build(fake, lambda **kw: voice)
        worker()
        fake._player_bridge = object()                    # VO fallback replaced it
        fake.posted[0]()
        self.assertIsNone(fake._voice_backend)
        self.assertEqual(fake.stopped, [voice])

    def test_close_during_the_build_terminates_the_result(self):
        fake = self._fake()
        voice = _FakeVoice()
        worker, = self._build(fake, lambda **kw: voice)
        gui.App._take_voice_build(fake)                   # what close/fallback do
        worker()                                          # build ends afterwards
        self.assertTrue(voice.terminated)
        self.assertEqual(fake.posted, [])

    def test_build_failure_tells_the_session_and_logs(self):
        session = Mock()
        fake = self._fake(session=session)

        def boom(**_kw):
            raise RuntimeError("no libmpv")
        worker, = self._build(fake, boom)
        worker()
        fake.posted[0]()
        session.voice_unavailable.assert_called_once_with()
        self.assertTrue(fake.logged)
        self.assertIsNone(fake._voice_build_token)


class VoFallbackLiveOutputsTests(unittest.TestCase):
    """A VO fallback replaces the player backend and its bridge: the live session
    and the voice mpv bound to them must be retired first, never reused."""

    def _events(self):
        events = []
        live = Mock()
        live.join.side_effect = lambda *_a: events.append("live.join")
        live.request_stop.side_effect = lambda: events.append("live.request_stop")
        voice = Mock()
        voice.terminate.side_effect = lambda *_a: events.append("voice.terminate")
        built = Mock()
        built.terminate.side_effect = lambda *_a: events.append("built.terminate")
        backend = Mock()
        backend.terminate.side_effect = lambda *_a: events.append("backend.terminate")
        bridge = Mock()
        bridge.close.side_effect = lambda: events.append("bridge.close")
        return events, live, voice, built, backend, bridge

    def _fake(self, live, voice, built, bridge):
        fake = SimpleNamespace(
            _live_session=live, _live_stopping=True, _live_startup_pending=True,
            _live_poll_after=None, _voice_backend=voice, _voice_lock=threading.Lock(),
            _voice_build_token=object(), _voice_built=(bridge, object(), built),
            _live_bar=Mock(), _player_log=lambda *_a: None, _player_bridge=bridge,
            _player_guard=None, _player_init_thread=None)
        fake._refresh_live_bar_enabled = lambda: None
        fake._take_voice_build = lambda: gui.App._take_voice_build(fake)
        fake._fallback_lock = threading.Lock()
        fake._fallback_ready = None
        fake._take_fallback_ready = lambda: gui.App._take_fallback_ready(fake)
        fake._adopt_fallback_player = lambda: gui.App._adopt_fallback_player(fake)
        fake._retire_live_outputs = gui.App._retire_live_outputs
        fake._redirecting_thread_factory = (
            lambda target, name=None: SimpleNamespace(start=target))
        fake._post_if_alive = lambda fn: fn()
        return fake

    def test_detach_stops_the_session_and_takes_every_voice(self):
        events, live, voice, built, _backend, bridge = self._events()
        fake = self._fake(live, voice, built, bridge)
        got_live, voices = gui.App._detach_live_outputs(fake)
        self.assertIs(got_live, live)
        self.assertEqual(events, ["live.request_stop"])  # no blocking join on Tk
        self.assertEqual(voices, [voice, built])
        self.assertIsNone(fake._live_session)
        self.assertIsNone(fake._voice_backend)             # never reused afterwards
        self.assertIsNone(fake._voice_build_token)         # a running build is void
        fake._live_bar.set_active.assert_called_with(False)

    def test_failed_player_retires_live_outputs_before_its_backend(self):
        events, live, voice, built, backend, bridge = self._events()
        fake = self._fake(live, voice, built, bridge)
        done = []
        gui.App._terminate_failed_player(fake, backend, lambda: done.append(True),
                                         live=live, voices=[voice, built])
        self.assertEqual(events, ["live.join", "voice.terminate", "built.terminate",
                                  "backend.terminate", "bridge.close"])
        self.assertEqual(done, [True])

    def _run_replacement(self, fake, backend, events, *, post=None,
                         destroy_before_handoff=False):
        fake.__dict__.update(
            _player_backend=backend, _player_status=SimpleNamespace(vo_profiles_ok=("a",)),
            _player_vo_profile="x", _player_controller=Mock(), _player_init_running=False,
            _player_vo_retries=0, _player_guard=SimpleNamespace(
                captured=True, restore=lambda: events.append("guard.restore")),
            _player_panel=SimpleNamespace(host_wid=lambda: 1), _player_mixer=object(),
            _destroying=False)
        fake._detach_live_outputs = lambda: gui.App._detach_live_outputs(fake)
        fake._on_player_fallback_ready = lambda *a: events.append("fallback.ready")
        fake._on_player_init_failed = lambda exc: events.append(f"failed:{exc}")
        if post is not None:
            fake._post_if_alive = post
        replacement = Mock()
        replacement.terminate.side_effect = (
            lambda *_a: events.append("replacement.terminate"))

        def create(**_kw):
            if destroy_before_handoff:
                fake._destroying = True          # a close starts meanwhile
            return replacement
        with mock.patch.object(gui._player_engine, "next_vo_profile", return_value="b"), \
                mock.patch.object(gui._libmpv_runtime, "load_mpv", return_value="M"), \
                mock.patch.object(gui._player_engine, "EventBridge", return_value=Mock()), \
                mock.patch.object(gui._player_engine, "create_video_backend", create), \
                mock.patch.object(gui.sys, "platform", "linux"):
            gui.App._begin_player_vo_fallback(fake)
        return replacement

    def test_close_before_handoff_terminates_the_replacement_in_the_worker(self):
        events, live, voice, built, backend, bridge = self._events()
        fake = self._fake(live, voice, built, bridge)
        self._run_replacement(fake, backend, events, destroy_before_handoff=True)
        self.assertIn("replacement.terminate", events)
        self.assertNotIn("fallback.ready", events)
        # the guard is restored only after the replacement mpv is gone
        self.assertGreater(len(events) - events[::-1].index("guard.restore"),
                           events.index("replacement.terminate"))
        self.assertIsNone(gui.App._take_fallback_ready(fake))

    def test_close_after_handoff_can_take_the_replacement(self):
        # The Tk callback is dropped once closing: the replacement waits in the
        # slot, where the close takes it (and terminates it) instead of leaking.
        events, live, voice, built, backend, bridge = self._events()
        fake = self._fake(live, voice, built, bridge)
        replacement = self._run_replacement(fake, backend, events,
                                            post=lambda fn: None)
        taken = gui.App._take_fallback_ready(fake)
        self.assertIs(taken[0], replacement)
        self.assertNotIn("fallback.ready", events)

    def test_replacement_branch_retires_live_outputs_before_its_backend(self):
        events, live, voice, built, backend, bridge = self._events()
        fake = self._fake(live, voice, built, bridge)
        fake.__dict__.update(
            _player_backend=backend, _player_status=SimpleNamespace(vo_profiles_ok=("a",)),
            _player_vo_profile="x", _player_controller=Mock(), _player_init_running=False,
            _player_vo_retries=0, _player_guard=SimpleNamespace(captured=True,
                                                               restore=lambda: None),
            _player_panel=SimpleNamespace(host_wid=lambda: 1), _player_mixer=object(),
            _destroying=False)
        fake._detach_live_outputs = lambda: gui.App._detach_live_outputs(fake)
        fake._on_player_fallback_ready = lambda *a: events.append("fallback.ready")
        fake._on_player_init_failed = lambda exc: events.append(f"failed:{exc}")
        replacement = Mock()
        with mock.patch.object(gui._player_engine, "next_vo_profile", return_value="b"), \
                mock.patch.object(gui._libmpv_runtime, "load_mpv", return_value="M"), \
                mock.patch.object(gui._player_engine, "EventBridge", return_value=Mock()), \
                mock.patch.object(gui._player_engine, "create_video_backend",
                                  return_value=replacement), \
                mock.patch.object(gui.sys, "platform", "linux"):
            gui.App._begin_player_vo_fallback(fake)
        self.assertEqual(events, ["live.request_stop", "live.join", "voice.terminate",
                                  "built.terminate", "backend.terminate",
                                  "bridge.close", "fallback.ready"])


class OnPlayerStateLiveTests(unittest.TestCase):
    def _fake(self, session):
        stopped = []
        fake = SimpleNamespace(
            _live_session=session,
            stopped=stopped,
            _stop_live_session=lambda: stopped.append(True),
            _player_clock=SimpleNamespace(expect_restart=lambda: None),
            _player_loaded_at=1.0,
            _player_video_params_seen=True,
            _player_log_lines=[1, 2],
            _player_panel=None,
            _player_backend=None,
            _refresh_live_bar_enabled=lambda: None,
        )
        return fake

    def test_loading_a_new_media_stops_a_running_session(self):
        fake = self._fake(object())
        gui.App._on_player_state(fake, SimpleNamespace(status="loading", item=None))
        self.assertEqual(fake.stopped, [True])

    def test_loading_does_nothing_without_a_session(self):
        fake = self._fake(None)
        gui.App._on_player_state(fake, SimpleNamespace(status="loading", item=None))
        self.assertEqual(fake.stopped, [])

    def test_non_loading_status_never_stops_the_session(self):
        fake = self._fake(object())
        gui.App._on_player_state(fake, SimpleNamespace(status="playing", item=None))
        self.assertEqual(fake.stopped, [])


SEI_1 = ("h264: Late SEI is not implemented. Update your FFmpeg version to the newest "
         "one from Git. If the problem still occurs, it means that your file has a "
         "feature which has not been implemented.")
SEI_2 = ("h264: If you want to help, upload a sample of this file to "
         "https://streams.videolan.org/upload/ and contact the ffmpeg-devel mailing "
         "list. (ffmpeg-devel@ffmpeg.org)")
MP3 = "mp3: Estimating duration from bitrate, this may be inaccurate"


class HarmlessMpvLogTests(unittest.TestCase):
    def test_classifies_the_repetitive_harmless_notices(self):
        self.assertEqual(gui._harmless_mpv_log_kind(SEI_1), "h264_late_sei")
        self.assertEqual(gui._harmless_mpv_log_kind(SEI_2), "h264_late_sei")
        self.assertEqual(gui._harmless_mpv_log_kind(MP3), "mp3_duration")
        for line in ("Using hardware decoding (nvdec).", "VO: [gpu] 1280x720",
                     "X11 error: BadWindow (invalid Window parameter)",
                     "h264: some other decoder error", ""):
            self.assertIsNone(gui._harmless_mpv_log_kind(line), line)

    def _fake(self):
        written = []
        fake = SimpleNamespace(_mpv_x11_noise=0, _mpv_x11_noise_at=0.0,
                               _mpv_quiet_seen=set(), _player_log_lines=[],
                               _log_write=written.append, written=written)
        return fake

    def test_each_harmless_notice_is_shown_once_then_hidden(self):
        fake = self._fake()
        for line in [SEI_1, SEI_2, MP3, SEI_1, SEI_2, MP3, MP3, "VO: [gpu] 1280x720"]:
            gui.App._log_mpv_line(fake, line)
        text = "".join(fake.written)
        self.assertEqual(text.count("Late SEI"), 1)
        self.assertEqual(text.count("upload a sample"), 0)   # the companion line
        self.assertEqual(text.count("Estimating duration"), 1)
        self.assertEqual(text.count("repeats of this message are hidden"), 2)
        self.assertIn("[mpv] VO: [gpu] 1280x720\n", fake.written)
        self.assertEqual(fake._player_log_lines, ["VO: [gpu] 1280x720"])

    def test_x11_summary_behaviour_is_unchanged(self):
        fake = self._fake()
        block = ["X11 error: BadWindow (invalid Window parameter)",
                 "Type: 0, display: 0x1, resourceid: 2, serial: 3",
                 "Error code: 3, request code: f, minor code: 0"]
        for line in block * 2:
            gui.App._log_mpv_line(fake, line)
        self.assertEqual(fake.written[:3], [f"[mpv] {line}\n" for line in block])
        self.assertIn("harmless X11 window errors", fake.written[3])
        self.assertEqual(len(fake.written), 4)


class NoisyX11LogTests(unittest.TestCase):
    def test_matches_the_x11_badwindow_block(self):
        for line in (
            "X11 error: BadWindow (invalid Window parameter)",
            "Type: 0, display: 0x1f18ba00, resourceid: 4e4307d, serial: 1a484e",
            "Error code: 3, request code: f, minor code: 0",
        ):
            self.assertTrue(gui._is_noisy_x11_log(line), line)

    def test_keeps_normal_mpv_lines(self):
        for line in (
            "Using hardware decoding (nvdec).",
            "VO: [gpu] 1280x720 yuv420p",
            "File tags: title=...",
            "",
        ):
            self.assertFalse(gui._is_noisy_x11_log(line), line)

    def test_keeps_non_badwindow_error_headers(self):
        # a BadMatch/BadAlloc header is a real signal, not collapsed noise
        for line in (
            "X11 error: BadMatch (invalid parameter attributes)",
            "X11 error: BadAlloc (insufficient resources for operation)",
            "X11 error: BadValue (integer parameter out of range)",
        ):
            self.assertFalse(gui._is_noisy_x11_log(line), line)

class InputStartDirTests(unittest.TestCase):
    def test_add_opens_in_the_output_folder_then_videos_then_home(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            app = SimpleNamespace(_output_dir_var=_Var(tmp))
            self.assertEqual(gui.App._input_start_dir(app), tmp)
            missing = str(Path(tmp) / "missing")
            app = SimpleNamespace(_output_dir_var=_Var(missing))
            with mock.patch.object(gui._platforms, "default_videos_dir",
                                   return_value=Path(tmp)):
                self.assertEqual(gui.App._input_start_dir(app), tmp)
            with mock.patch.object(gui._platforms, "default_videos_dir",
                                   return_value=Path(missing)):
                self.assertEqual(gui.App._input_start_dir(app), str(Path.home()))

class LiveVoiceInfoTests(unittest.TestCase):
    def _app(self, settings, key="sk", dub=True):
        strings = gui.UI_STRINGS["en"]
        app = SimpleNamespace(
            _s=lambda k: strings[k], _lang_tgt=_Var("it"),
            _live_bar=Mock(current_settings=Mock(return_value={"dub": dub})),
            _elevenlabs_settings=lambda: settings, _live_voice_for=lambda tgt: "it-IT-Elsa")
        return app, strings

    def test_the_live_bar_says_which_voice_the_dub_uses(self):
        full = {"enabled": True, "voice_id": "v1", "model_id": "m", "voice_name": "Carmelo"}
        with mock.patch.object(gui, "load_elevenlabs_key", return_value="sk"):
            app, st = self._app({})
            self.assertEqual(gui.App._live_voice_info_text(app),
                             st["live_voice_edge"].format(voice="it-IT-Elsa"))
            app, st = self._app(full)
            self.assertEqual(gui.App._live_voice_info_text(app),
                             st["live_voice_el"].format(voice="Carmelo"))
            app, st = self._app(full, dub=False)
            self.assertEqual(gui.App._live_voice_info_text(app), st["live_voice_off"])
        with mock.patch.object(gui, "load_elevenlabs_key", return_value=""):
            app, st = self._app(full)
            self.assertEqual(gui.App._live_voice_info_text(app), st["live_voice_el_nokey"])


if __name__ == "__main__":
    unittest.main()


class FfmpegWindowsDownloadTests(unittest.TestCase):
    """The Windows ffmpeg fallback keeps only a zip that matches its release's checksums."""

    def _run(self, checksums: str):
        import tempfile

        class _Resp:
            def __init__(self, data):
                self._data, self.headers = data, {"Content-Length": str(len(data))}

            def read(self, n=-1):
                chunk, self._data = (self._data, b"") if n < 0 else (self._data[:n], self._data[n:])
                return chunk

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def urlopen(req, timeout=None):
            url = req.full_url
            return _Resp(checksums.encode() if url.endswith("checksums.sha256") else b"zip bytes")

        logs = []
        fake = SimpleNamespace(after=lambda delay, fn, *a: fn(*a), _log_write=logs.append)
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("urllib.request.urlopen", urlopen), \
                mock.patch.object(gui.Path, "home", return_value=Path(tmp)):
            ok = gui.App._install_ffmpeg_windows(fake)
            left = sorted(p.name for p in (Path(tmp) / ".local" / "bin" / "ffmpeg").iterdir())
        return ok, left, "".join(logs)

    def test_a_zip_that_does_not_match_is_deleted(self):
        ok, left, log = self._run("0" * 64 + "  ffmpeg-master-latest-win64-gpl.zip\n")
        self.assertFalse(ok)
        self.assertEqual(left, [])
        self.assertIn("does not match its published SHA256", log)

    def test_no_published_checksum_means_no_download(self):
        ok, left, log = self._run("1" * 64 + "  ffmpeg-other.zip\n")
        self.assertFalse(ok)
        self.assertEqual(left, [])
        self.assertIn("no published SHA256", log)


class FfmpegLinuxInstallTests(unittest.TestCase):
    """ffmpeg at first launch: every package manager, never a crash without pkexec."""

    def _run(self, tools, *, root=False, codes=(0,)):
        calls = []
        results = list(codes)

        def run_streaming(cmd, *, log):
            calls.append(" ".join(cmd))
            return results.pop(0) if len(results) > 1 else results[0]

        fake = SimpleNamespace(after=lambda *a: None, _log_write=Mock())
        which = lambda name: f"/usr/bin/{name}" if name in tools else None  # noqa: E731
        with mock.patch.object(gui.sys, "platform", "linux"), \
                mock.patch.object(gui.shutil, "which", which), \
                mock.patch.object(gui.os, "geteuid", lambda: 0 if root else 1000, create=True), \
                mock.patch.object(gui._system_packages, "run_streaming", run_streaming):
            ok = gui.App._install_ffmpeg_linux(fake)
        return ok, calls

    def test_without_pkexec_it_goes_on_with_sudo(self):
        ok, calls = self._run({"apt-get", "sudo"}, codes=(1, 0))
        self.assertTrue(ok)
        self.assertEqual(calls, ["sudo -n apt-get update", "sudo apt-get update",
                                 "sudo apt-get install -y ffmpeg"])

    def test_every_attempt_failing_reports_false(self):
        ok, calls = self._run({"pacman", "pkexec", "sudo"}, codes=(1,))
        self.assertFalse(ok)
        self.assertEqual([c.split(" pacman")[0] for c in calls], ["pkexec", "sudo -n", "sudo"])

    def test_root_needs_no_prefix_and_opensuse_is_known(self):
        ok, calls = self._run({"zypper", "sudo"}, root=True)
        self.assertTrue(ok)
        self.assertEqual(calls, ["zypper --non-interactive install ffmpeg"])

    def test_fedora_asks_for_the_files_not_the_package(self):
        _ok, calls = self._run({"dnf", "pkexec"})
        self.assertEqual(calls, ["pkexec dnf install -y /usr/bin/ffmpeg /usr/bin/ffprobe"])

    def test_no_package_manager(self):
        self.assertEqual(self._run({"sudo"}), (False, []))


class RequiredPackagesTests(unittest.TestCase):
    def test_the_audio_packages_are_installed_at_first_launch(self):
        from videotranslator.preflight import default_required_packages
        for name in ("soundfile", "pyloudnorm"):
            self.assertIn(name, gui.REQUIRED_PACKAGES)
            self.assertIn(name, default_required_packages())


class CookiesFileSettingTests(unittest.TestCase):
    def test_persist_saves_the_stripped_path_under_the_config_key(self):
        app = SimpleNamespace(_cookies_file_var=SimpleNamespace(
            get=lambda: "  /home/me/cookies.txt  "))
        with mock.patch.object(gui, "save_config") as save:
            gui.App._persist_cookies_file(app)
        save.assert_called_once_with({"yt_dlp_cookies_file": "/home/me/cookies.txt"})

    def test_browse_sets_the_var_and_persists_the_chosen_file(self):
        holder = {"value": ""}
        app = SimpleNamespace(
            _cookies_file_var=SimpleNamespace(
                get=lambda: holder["value"],
                set=lambda v: holder.__setitem__("value", v)),
            _s=lambda key: key,
            _persist_cookies_file=Mock())
        with mock.patch.object(gui.filedialog, "askopenfilename",
                               return_value="/picked/cookies.txt"):
            gui.App._browse_cookies_file(app)
        self.assertEqual(holder["value"], "/picked/cookies.txt")
        app._persist_cookies_file.assert_called_once_with()

    def test_browse_cancelled_changes_nothing(self):
        app = SimpleNamespace(
            _cookies_file_var=SimpleNamespace(get=lambda: "", set=Mock()),
            _s=lambda key: key,
            _persist_cookies_file=Mock())
        with mock.patch.object(gui.filedialog, "askopenfilename", return_value=""):
            gui.App._browse_cookies_file(app)
        app._cookies_file_var.set.assert_not_called()
        app._persist_cookies_file.assert_not_called()
