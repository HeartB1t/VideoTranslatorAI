"""Collaudo follow-ups on the real Tk widgets: Stop buttons, HF token field,
pasted paths, close log line, subtitle editor hint and keyboard edit."""

import os
import tempfile
import unittest
from tkinter import font as tkfont
from unittest import mock

from test_ui_theme_tk import HAS_DISPLAY, built_app

from videotranslator import job_cancel


@unittest.skipUnless(HAS_DISPLAY, "needs a display (Tk)")
class JobControlsTkTests(unittest.TestCase):
    def setUp(self):
        job_cancel.reset()
        self.addCleanup(job_cancel.reset)

    @staticmethod
    def _show(app):
        """Map the window: pointer events only reach a mapped key."""
        import time
        app.deiconify()
        deadline = time.monotonic() + 5
        while not app.winfo_viewable() and time.monotonic() < deadline:
            app.update()
            time.sleep(0.01)

    @staticmethod
    def _settle(app):
        for _ in range(4):
            app.update()

    def _type_urls(self, app, *lines):
        app._url_focus_in()
        app._url_text.delete("1.0", "end")
        app._url_text.insert("1.0", "\n".join(lines))

    def _log_text(self, app):
        return app._log.get("1.0", "end")

    def test_stop_buttons_are_idle_and_translated(self):
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _):
            for btn in (app._btn_stop, app._btn_stop_url):
                self.assertEqual(str(btn.cget("state")), "disabled")
                self.assertEqual(btn.cget("text"), "Stop")
            app._ui_lang.set("it")
            app._apply_lang()
            self.assertEqual(app._btn_stop.cget("text"), "Ferma")
            self.assertEqual(app._btn_stop_url.cget("text"), "Ferma")

    def test_stop_buttons_are_red_when_active_on_every_theme(self):
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _):
            self._show(app)
            for theme in ("graphite", "slate", "light", "neon", "dex", "handheld",
                          "crt", "crt_amber"):
                with self.subTest(theme=theme):
                    app._ui_theme_var.set(theme)
                    app._apply_ui_settings()
                    p = app._theme.palette
                    app._running = True
                    app._job_started()
                    for btn in (app._btn_stop, app._btn_stop_url):
                        self.assertEqual(btn.cget("bg"), p.DANGER)
                        self.assertEqual(btn.cget("fg"), p.DANGER_FG)
                        self.assertEqual(btn.cget("activebackground"), p.DANGER_HOVER)
                        btn.event_generate("<Enter>")
                        self.assertEqual(btn.cget("bg"), p.DANGER_HOVER)
                        btn.event_generate("<Leave>")
                        self.assertEqual(btn.cget("bg"), p.DANGER)
                    app._on_job_stopped()
                    for btn in (app._btn_stop, app._btn_stop_url):
                        self.assertEqual(btn.cget("bg"), p.BTN)
                        self.assertEqual(btn.cget("disabledforeground"), p.FG2)

    def test_start_button_gets_its_accent_back_after_a_stop(self):
        # Field report: after a stop "Start" looked grey. The pointer had left
        # it while it was disabled, and the leave handler painted it grey.
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _):
            app._running = True
            app._job_started()
            self._show(app)
            app._btn.configure(state="disabled", text=app._s("btn_processing"))
            app._btn.event_generate("<Enter>")
            app._btn.event_generate("<Leave>")
            app._stop_job()
            app._on_job_stopped()
            self.assertEqual(str(app._btn.cget("state")), "normal")
            self.assertEqual(app._btn.cget("bg"), app._theme.palette.ACC)
            self.assertEqual(app._btn_download.cget("bg"), app._theme.palette.ACC)

    def test_url_buttons_leave_the_field_its_width(self):
        # The Stop key sits under "Download and Translate", not beside it.
        with built_app({"ui_theme": "graphite", "ui_lang": "it"}) as (gui, app, _):
            self.assertIs(app._btn_stop_url.outer.master, app._btn_download.outer.master)
            self.assertEqual(app._btn_stop_url.outer.pack_info()["side"], "top")
            self.assertEqual(str(app._url_text.cget("wrap")), "word")   # placeholder wraps
            app._url_focus_in()
            self.assertEqual(str(app._url_text.cget("wrap")), "none")   # URLs stay one per line
            app._url_focus_out()
            self.assertEqual(str(app._url_text.cget("wrap")), "word")

    def test_stop_buttons_follow_the_job(self):
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _):
            app._running = True
            app._job_started()
            self.assertEqual(str(app._btn_stop.cget("state")), "normal")
            app._stop_job()
            self.assertTrue(job_cancel.is_cancel_requested())
            self.assertEqual(str(app._btn_stop.cget("state")), "disabled")
            app._on_job_stopped()
            self.assertFalse(app._running)
            self.assertFalse(job_cancel.is_cancel_requested())
            self.assertIn("Job stopped by the user", self._log_text(app))

    def test_hf_token_is_saved_on_enter_and_never_shown(self):
        token = "hf_test_token_value_123456"
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _), \
                mock.patch.object(gui, "save_hf_token", return_value="keyring") as save:
            app._hf_token_saved = ""
            app._hf_token_var.set(token)
            for sequence in ("<FocusOut>", "<Return>", "<KP_Enter>"):
                self.assertIn("_persist_hf_token", app._hf_token_entry.bind(sequence))
            # A withdrawn test window gets no focus events: run what they run.
            app._persist_hf_token()
            save.assert_called_once_with(token)
            self.assertEqual(app._lbl_hf_saved.cget("text"), "Hugging Face token saved.")
            self.assertNotIn(token, self._log_text(app))

    def test_hf_token_buttons_save_and_remove(self):
        token = "hf_test_token_value_123456"
        with built_app({"ui_theme": "graphite", "ui_lang": "it"}) as (gui, app, _), \
                mock.patch.object(gui, "save_hf_token", return_value="keyring") as save, \
                mock.patch.object(gui, "delete_hf_token", return_value=True) as delete:
            self.assertEqual([app._btn_hf_save.cget("text"), app._btn_hf_remove.cget("text")],
                             ["Salva", "Rimuovi"])
            app._hf_token_saved = ""
            app._hf_token_var.set("")
            app._btn_hf_save.invoke()                   # nothing to save, nothing to delete
            app._btn_hf_remove.invoke()
            save.assert_not_called()
            delete.assert_not_called()
            app._hf_token_var.set(token)
            app._btn_hf_save.invoke()
            self.assertEqual(app._lbl_hf_saved.cget("text"), "Token Hugging Face salvato.")
            app._clear_hf_saved_label()
            app._btn_hf_save.invoke()                   # already saved: it still answers
            self.assertEqual(app._lbl_hf_saved.cget("text"), "Token Hugging Face salvato.")
            save.assert_called_with(token)
            app._btn_hf_remove.invoke()
            delete.assert_called_once_with()
            self.assertEqual(app._hf_token_var.get(), "")
            self.assertEqual(app._lbl_hf_saved.cget("text"), "Token Hugging Face rimosso.")
            self.assertNotIn(token, self._log_text(app))

    def test_a_token_saved_by_a_job_start_is_removed_when_the_field_is_emptied(self):
        # Tk buttons take no focus on click: the job start is the first save.
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _), \
                mock.patch.object(gui, "save_hf_token", return_value="keyring"), \
                mock.patch.object(gui, "delete_hf_token", return_value=True) as delete:
            app._hf_token_saved = ""
            app._hf_token_var.set("hf_x")
            app._use_diarization.set(True)
            app._snapshot_params()
            app._hf_token_var.set("")
            app._persist_hf_token()
            delete.assert_called_once_with()

    def test_hf_token_confirmation_is_not_clipped(self):
        for lang in ("de", "ru", "pl", "el"):
            with built_app({"ui_theme": "graphite", "ui_lang": lang}) as (gui, app, _):
                self._show(app)
                app._hf_row.master.pack(fill="x")            # open its section
                app._hf_row.grid()
                for mode in ("keyring", "session"):
                    with self.subTest(lang=lang, mode=mode), \
                            mock.patch.object(gui, "save_hf_token", return_value=mode):
                        app._hf_token_saved = ""
                        app._hf_token_var.set("hf_x")
                        app._persist_hf_token()
                        self._settle(app)
                        label = app._lbl_hf_saved
                        self.assertTrue(label.winfo_ismapped())
                        self.assertLessEqual(label.winfo_reqwidth(), label.winfo_width())
                        self.assertLessEqual(label.winfo_reqheight(), label.winfo_height())
                        # As wide as it asks is not enough: inside the column too.
                        right = label.winfo_rootx() + label.winfo_width()
                        column = app._right_canvas
                        self.assertLessEqual(right, column.winfo_rootx() + column.winfo_width())
                        button = app._btn_hf_remove
                        self.assertTrue(button.winfo_ismapped())
                        self.assertLessEqual(button.winfo_rootx() + button.winfo_width(),
                                             column.winfo_rootx() + column.winfo_width())

    def test_rejected_paths_stay_in_the_field_with_a_visible_reason(self):
        with tempfile.TemporaryDirectory() as tmp, \
                built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _):
            self._show(app)
            missing = os.path.join(tmp, "typo.mp4")
            url = "https://youtu.be/x"
            self._type_urls(app, url, missing, tmp)
            app._absorb_pasted_paths()
            self._settle(app)
            self.assertEqual(app._url_text.get("1.0", "end").split("\n")[:3], [url, missing, tmp])
            note = app._lbl_url_note
            self.assertTrue(note.winfo_ismapped())
            self.assertIn(f"Not found, skipped: {missing}", note.cget("text"))
            self.assertIn(f"No video files in the folder: {tmp}", note.cget("text"))
            self.assertIn(f"Not found, skipped: {missing}", self._log_text(app))
            self.assertEqual(app._get_urls(), [url])          # never sent to yt-dlp
            # Correcting a line removes its reason, and only its own.
            self._type_urls(app, url, tmp)
            app._refresh_url_note()
            self.assertNotIn("Not found", note.cget("text"))
            self.assertIn("No video files", note.cget("text"))
            self._type_urls(app, url)
            app._refresh_url_note()
            self._settle(app)
            self.assertFalse(note.winfo_ismapped())

    def test_rejected_paths_are_logged_again_after_the_job_clears_the_log(self):
        with tempfile.TemporaryDirectory() as tmp, \
                built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _), \
                mock.patch.object(gui.threading, "Thread"):
            missing = os.path.join(tmp, "typo.mp4")
            self._type_urls(app, "https://youtu.be/x", missing)
            app._start_download()
            self.assertTrue(app._running)
            self.assertIn(f"Not found, skipped: {missing}", self._log_text(app))
            app._running = False

    def test_typed_paths_start_the_normal_translation_from_both_buttons(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = os.path.join(tmp, "clip.mp4")
            with open(clip, "wb") as fh:
                fh.write(b"v")
            for method in ("_start", "_start_download"):
                with self.subTest(method=method), \
                        built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _), \
                        mock.patch.object(gui.messagebox, "showerror") as error, \
                        mock.patch.object(app, "_sync_player_playlist"), \
                        mock.patch.object(app, "_run_batch") as run:
                    self._type_urls(app, clip)
                    getattr(app, method)()
                    error.assert_not_called()
                    run.assert_called_once_with([clip])

    def test_download_with_nothing_usable_still_asks_for_a_url(self):
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _), \
                mock.patch.object(gui.messagebox, "showerror") as error, \
                mock.patch.object(app, "_run_batch") as run:
            app._start_download()
            self.assertEqual(error.call_args.args[1], gui.UI_STRINGS["en"]["msg_no_url"])
            run.assert_not_called()

    def test_tab_order_of_the_job_buttons(self):
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _):
            self._show(app)
            app._set_stop_enabled(True)              # a disabled key takes no focus
            self._settle(app)
            self.assertIs(app._btn.tk_focusNext(), app._btn_stop)
            self.assertIs(app._url_text.tk_focusNext(), app._btn_download)
            self.assertIs(app._btn_download.tk_focusNext(), app._btn_stop_url)

    def test_the_url_placeholder_fits_the_field_in_every_language(self):
        for scale in ("normal", "xlarge"):
            with built_app({"ui_theme": "graphite", "ui_lang": "en",
                            "ui_scale": scale}) as (gui, app, _):
                self._show(app)
                field = app._url_text
                if scale == "xlarge":            # a wider system font than here
                    wide = tkfont.Font(root=app, font=field.cget("font"))
                    wide.configure(size=int(wide.cget("size") * 1.2))
                    field.configure(font=wide)
                line_height = tkfont.Font(root=app, font=field.cget("font")).metrics("linespace")
                for lang in gui.UI_STRINGS:
                    with self.subTest(scale=scale, lang=lang):
                        app._ui_lang.set(lang)
                        app._apply_lang()
                        self._settle(app)
                        last = field.dlineinfo("end-2c")     # None when out of sight
                        self.assertIsNotNone(last)
                        self.assertGreaterEqual(last[3], line_height)    # not cut in half

    def test_closing_is_logged(self):
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _):
            app._log_app_closing()
            self.assertIn("Application closed.", self._log_text(app))
            app._running = True
            app._log_app_closing()
            self.assertIn("Application closed while a job was running", self._log_text(app))
            self.assertTrue(job_cancel.is_cancel_requested())
            app._running = False

    def test_subtitle_editor_hint_and_enter_edit(self):
        segments = [{"start": 0.0, "end": 1.0, "text_src": "hello", "text_tgt": "ciao"}]
        with built_app({"ui_theme": "graphite", "ui_lang": "en"}) as (gui, app, _):
            editor = gui.SubtitleEditor(app, segments, lambda _segs: None, ui_s=app._s)
            try:
                self.assertEqual(editor._lbl_edit_hint.cget("text"),
                                 gui.UI_STRINGS["en"]["editor_hint_edit"])
                before = set(editor.winfo_children())
                editor._tree.selection_set("0")
                self.assertEqual(editor._on_edit_selected(), "break")
                popups = [w for w in set(editor.winfo_children()) - before
                          if w.winfo_class() == "Toplevel"]
                self.assertEqual(len(popups), 1)
                entries = [w for w in popups[0].winfo_children() if w.winfo_class() == "Entry"]
                self.assertEqual(entries[0].get(), "ciao")
            finally:
                editor.destroy()


if __name__ == "__main__":
    unittest.main()
