import itertools
import re
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from videotranslator import ui_theme
from videotranslator.ui_theme import (
    ACCENT_CHOICES,
    DEFAULT_ACCENT,
    DEFAULT_LANG,
    DEFAULT_SCALE,
    DEFAULT_THEME,
    Palette,
    SCALES,
    THEME_CHOICES,
    contrast_ratio,
    derive_accent,
    normalize_ui_settings,
    resolve_palette,
)

CONCRETE_THEMES = [t for t in THEME_CHOICES if t != "auto"]


class ContrastTests(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(contrast_ratio("#000000", "#ffffff"), 21.0, places=1)

    def test_symmetry(self):
        self.assertAlmostEqual(
            contrast_ratio("#3574f0", "#1e1f22"), contrast_ratio("#1e1f22", "#3574f0"))

    def test_same_colour_is_1(self):
        self.assertAlmostEqual(contrast_ratio("#808080", "#808080"), 1.0, places=6)


class PlayerIconColorsTests(unittest.TestCase):
    def test_action_colours_remain_distinct_and_legible_in_every_theme(self):
        roles = ("play", "pause", "stop", "next", "snapshot", "open_folder")
        for theme, accent, hovered in itertools.product(
                CONCRETE_THEMES, ACCENT_CHOICES, (False, True)):
            with self.subTest(theme=theme, accent=accent, hovered=hovered):
                palette = resolve_palette(theme, accent)
                pairs = [ui_theme.player_icon_colors(palette, role, hovered=hovered)
                         for role in roles]
                self.assertEqual(len({fg for fg, _ in pairs}), len(roles))
                for fg, bg in pairs:
                    self.assertGreaterEqual(contrast_ratio(fg, bg), 3.0)
                for role in ("previous", "back", "forward"):
                    self.assertEqual(ui_theme.player_icon_colors(palette, role, hovered=hovered),
                                     pairs[3])

    def test_disabled_controls_are_neutral_even_when_hovered(self):
        for theme in CONCRETE_THEMES:
            palette = resolve_palette(theme)
            face = ui_theme.player_chip_colors(palette, "play", enabled=False).face
            for hovered in (False, True):
                self.assertEqual(ui_theme.player_icon_colors(
                    palette, "play", enabled=False, hovered=hovered),
                    (palette.FG2, face))
            self.assertGreaterEqual(contrast_ratio(palette.FG2, face), 3.0, theme)

    def test_icon_colours_sit_on_the_chip_face_in_every_state(self):
        roles = ("play", "pause", "stop", "next", "snapshot", "open_folder", "volume",
                 "muted", "fullscreen")
        for theme, accent in itertools.product(CONCRETE_THEMES, ACCENT_CHOICES):
            palette = resolve_palette(theme, accent)
            for role, hovered, pressed in itertools.product(roles, (False, True), (False, True)):
                with self.subTest(theme=theme, accent=accent, role=role, hovered=hovered,
                                  pressed=pressed):
                    fg, bg = ui_theme.player_icon_colors(palette, role, hovered=hovered,
                                                         pressed=pressed)
                    chip = ui_theme.player_chip_colors(palette, role, hovered=hovered,
                                                       pressed=pressed)
                    self.assertEqual(bg, chip.face)
                    self.assertGreaterEqual(contrast_ratio(fg, bg), 3.0)


class PlayerChipColorsTests(unittest.TestCase):
    """The raised chip under each transport icon (bevel, hover, pressed, disabled)."""

    ICONS = ("play", "pause", "stop", "next", "snapshot", "open_folder", "volume", "fullscreen")

    def test_raised_chip_has_its_upper_edge_lighter_and_inverts_when_pressed(self):
        lum = ui_theme.relative_luminance
        for theme, accent, hovered in itertools.product(CONCRETE_THEMES, ACCENT_CHOICES,
                                                         (False, True)):
            palette = resolve_palette(theme, accent)
            for icon in self.ICONS:
                with self.subTest(theme=theme, accent=accent, icon=icon, hovered=hovered):
                    chip = ui_theme.player_chip_colors(palette, icon, hovered=hovered)
                    self.assertGreater(lum(chip.top_left), lum(chip.bottom_right))
                    self.assertGreater(lum(chip.face), lum(chip.bottom_right))
                    pressed = ui_theme.player_chip_colors(palette, icon, hovered=hovered,
                                                          pressed=True)
                    self.assertLess(lum(pressed.top_left), lum(pressed.bottom_right))
                    self.assertNotEqual(pressed.face, chip.face)
                    for value in (chip.face, chip.top_left, chip.bottom_right,
                                  pressed.face, pressed.top_left, pressed.bottom_right):
                        self.assertRegex(value, r"^#[0-9a-f]{6}$")

    def test_face_starts_from_the_button_role_and_hover_tints_it_towards_the_action(self):
        lum = ui_theme.relative_luminance
        for theme in CONCRETE_THEMES:
            palette = resolve_palette(theme)
            with self.subTest(theme=theme):
                base = ui_theme.player_chip_colors(palette, "play").face
                self.assertEqual(base, palette.BTN)
                hover = ui_theme.player_chip_colors(palette, "play", hovered=True).face
                self.assertNotEqual(hover, base)
                if palette.dark:
                    self.assertGreater(lum(hover), lum(base))
                else:
                    self.assertLess(lum(hover), lum(base))
                # The tint carries the action: play and stop hover faces differ.
                self.assertNotEqual(
                    hover, ui_theme.player_chip_colors(palette, "stop", hovered=True).face)

    def test_disabled_chip_keeps_a_faded_relief_and_ignores_the_pointer(self):
        # Flat disabled keys read as "not a button" (a Windows VM showed six of
        # the eight transport keys flat with no video loaded): the relief stays,
        # faded, on a face between BTN and SURFACE.
        lum = ui_theme.relative_luminance
        for theme in CONCRETE_THEMES:
            palette = resolve_palette(theme)
            with self.subTest(theme=theme):
                chip = ui_theme.player_chip_colors(palette, "play", enabled=False)
                self.assertGreater(lum(chip.top_left), lum(chip.bottom_right))
                self.assertNotIn(chip.face, (chip.top_left, chip.bottom_right))
                enabled = ui_theme.bevel_colors(chip.face)
                self.assertLess(contrast_ratio(chip.top_left, chip.bottom_right),
                                contrast_ratio(enabled.top_left, enabled.bottom_right))
                low, high = sorted((lum(palette.BTN), lum(palette.SURFACE)))
                self.assertTrue(low <= lum(chip.face) <= high)
                for hovered, pressed in ((True, False), (False, True), (True, True)):
                    self.assertEqual(ui_theme.player_chip_colors(
                        palette, "play", enabled=False, hovered=hovered, pressed=pressed), chip)


class BevelTests(unittest.TestCase):
    """The raised-key edge shared by the transport keys and every button."""

    ROLES = ("BTN", "ACC", "ACC_SOFT", "BORDER", "SEL")

    def test_every_key_face_of_every_theme_gets_a_clearly_visible_edge(self):
        lum = ui_theme.relative_luminance
        for theme, accent in itertools.product(CONCRETE_THEMES, ACCENT_CHOICES):
            palette = resolve_palette(theme, accent)
            for role in self.ROLES:
                face = getattr(palette, role)
                with self.subTest(theme=theme, accent=accent, role=role):
                    raised = ui_theme.bevel_colors(face)
                    self.assertEqual(raised.face, face)
                    self.assertGreaterEqual(
                        contrast_ratio(raised.top_left, raised.bottom_right), 1.8)
                    self.assertGreater(lum(raised.top_left), lum(raised.bottom_right))
                    self.assertLess(lum(raised.bottom_right), lum(face))
                    sunk = ui_theme.bevel_colors(face, pressed=True)
                    self.assertEqual((sunk.top_left, sunk.bottom_right),
                                     (raised.bottom_right, raised.top_left))

    def test_the_upper_edge_stands_out_on_every_face_even_a_mid_tone_accent(self):
        # On a Windows VM the teal accent keys (Avvia Traduzione, Scarica e
        # Traduci) looked flat: a fixed 28% tint gave a lit edge of 1.35:1.
        for theme, accent in itertools.product(CONCRETE_THEMES, ACCENT_CHOICES):
            palette = resolve_palette(theme, accent)
            for role in self.ROLES + ("ACC_HOVER",):
                face = getattr(palette, role)
                with self.subTest(theme=theme, accent=accent, role=role):
                    upper = ui_theme.bevel_colors(face).top_left
                    if ui_theme.relative_luminance(face) < 0.5:
                        self.assertGreaterEqual(contrast_ratio(upper, face), 1.6)
                    else:
                        self.assertGreaterEqual(contrast_ratio(upper, face), 1.25)

    def test_dark_faces_get_a_lit_upper_edge_and_light_faces_an_outline(self):
        lum = ui_theme.relative_luminance
        for face in ("#15152e", "#393b40", "#0f3810"):
            with self.subTest(face=face):
                self.assertGreater(lum(ui_theme.bevel_colors(face).top_left), lum(face))
        for face in ("#f6f7f9", "#ffe9a8", "#00ff88"):
            with self.subTest(face=face):
                self.assertLess(lum(ui_theme.bevel_colors(face).top_left), lum(face))

    def test_disabled_edge_is_fainter_but_still_there(self):
        for face in ("#393b40", "#f6f7f9", "#3574f0"):
            with self.subTest(face=face):
                on = ui_theme.bevel_colors(face)
                off = ui_theme.bevel_colors(face, enabled=False)
                self.assertLess(contrast_ratio(off.top_left, off.bottom_right),
                                contrast_ratio(on.top_left, on.bottom_right))
                self.assertGreater(contrast_ratio(off.top_left, off.bottom_right), 1.2)

    def test_edges_are_one_pixel_with_a_thicker_bottom_and_scale(self):
        graphite, dex = resolve_palette("graphite"), resolve_palette("dex")
        self.assertEqual(ui_theme.bevel_edges(graphite), (1, 3))
        self.assertEqual(ui_theme.bevel_edges(graphite, 0.9), (1, 3))
        self.assertEqual(ui_theme.bevel_edges(graphite, 2.0), (2, 6))
        self.assertEqual(ui_theme.bevel_edges(dex), (2, 4))       # chunky skin


class DeriveAccentTests(unittest.TestCase):
    def test_returns_four_lower_hex_values(self):
        for value in derive_accent("#3574F0", "#2b2d30", dark=True):
            self.assertRegex(value, r"^#[0-9a-f]{6}$")

    def test_dark_theme_hover_is_lighter_light_theme_hover_is_darker(self):
        _, hover_dark, _, _ = derive_accent("#3574f0", "#2b2d30", dark=True)
        _, hover_light, _, _ = derive_accent("#3574f0", "#ffffff", dark=False)
        lum = ui_theme.relative_luminance
        self.assertGreater(lum(hover_dark), lum("#3574f0"))
        self.assertLess(lum(hover_light), lum("#3574f0"))

    def test_fg_picks_highest_contrast(self):
        _, _, _, fg_on_blue = derive_accent("#2563eb", "#ffffff", dark=False)
        _, _, _, fg_on_amber = derive_accent("#d9932a", "#ffffff", dark=False)
        self.assertEqual(fg_on_blue, "#ffffff")
        self.assertEqual(fg_on_amber, "#000000")

    def test_soft_is_between_accent_and_surface(self):
        acc, _, soft, _ = derive_accent("#3574f0", "#2b2d30", dark=True)
        lum = ui_theme.relative_luminance
        self.assertTrue(min(lum(acc), lum("#2b2d30")) <= lum(soft) <= max(lum(acc), lum("#2b2d30")))


class ResolvePaletteTests(unittest.TestCase):
    def test_every_theme_and_accent_has_distinct_colours(self):
        for theme, accent in itertools.product(CONCRETE_THEMES, ACCENT_CHOICES):
            with self.subTest(theme=theme, accent=accent):
                colours = resolve_palette(theme, accent).colors()
                self.assertEqual(len(colours), len(Palette.COLOR_FIELDS))
                self.assertEqual(len(set(colours.values())), len(colours))
                for value in colours.values():
                    self.assertRegex(value, r"^#[0-9a-f]{6}$")

    def test_contrast_floors(self):
        for theme, accent in itertools.product(CONCRETE_THEMES, ACCENT_CHOICES):
            with self.subTest(theme=theme, accent=accent):
                p = resolve_palette(theme, accent)
                self.assertGreaterEqual(contrast_ratio(p.FG, p.BG), 4.5)
                self.assertGreaterEqual(contrast_ratio(p.FG, p.SURFACE), 4.5)
                self.assertGreaterEqual(contrast_ratio(p.FG2, p.SURFACE), 3.0)
                self.assertGreaterEqual(contrast_ratio(p.ACC_FG, p.ACC), 3.0)

    def test_default_accent_uses_theme_own_accent(self):
        self.assertEqual(resolve_palette("graphite", "default").ACC, "#3574f0")
        self.assertEqual(resolve_palette("slate", "default").ACC, "#2aa198")
        self.assertEqual(resolve_palette("neon", "default").ACC, "#00ff88")

    def test_named_accent_overrides(self):
        self.assertEqual(resolve_palette("graphite", "rose").ACC, ui_theme.ACCENTS["rose"])

    def test_auto_follows_system(self):
        self.assertEqual(resolve_palette("auto", system_dark=True).name, "graphite")
        self.assertEqual(resolve_palette("auto", system_dark=False).name, "light")
        self.assertEqual(resolve_palette("auto", system_dark=None).name, "graphite")

    def test_unknown_theme_or_accent_fall_back(self):
        p = resolve_palette("banana", "cyanmagenta")
        self.assertEqual(p.name, DEFAULT_THEME)
        self.assertEqual(p.ACC, resolve_palette(DEFAULT_THEME).ACC)

    def test_non_string_theme_or_accent_fall_back(self):
        # A non-string accent (e.g. a stray list from bad config) must not
        # raise: "accent in ACCENTS" only runs after an isinstance guard.
        self.assertEqual(resolve_palette("graphite", ["blue"]).ACC, resolve_palette("graphite").ACC)
        self.assertEqual(resolve_palette(None).name, DEFAULT_THEME)

    def test_skins_are_themes_with_their_own_font_and_frame(self):
        self.assertEqual(ui_theme.THEME_CHOICES, ui_theme.BASE_THEMES + ui_theme.SKIN_CHOICES)
        self.assertEqual(ui_theme.SKIN_CHOICES, ("dex", "handheld", "crt", "crt_amber"))
        self.assertEqual((resolve_palette("dex").font_family, resolve_palette("dex").border_px,
                          resolve_palette("dex").dark), ("pixel", 3, False))
        self.assertEqual((resolve_palette("crt_amber").font_family,
                          resolve_palette("crt_amber").border_px), ("crt", 1))
        self.assertEqual(resolve_palette("graphite").border_px, 1)
        self.assertEqual(normalize_ui_settings({"ui_theme": "crt"})["ui_theme"], "crt")

    def test_font_family_role(self):
        self.assertEqual(resolve_palette("neon").font_family, "mono")
        self.assertEqual(resolve_palette("graphite").font_family, "sans")
        self.assertTrue(resolve_palette("light").dark is False)


class AccentForegroundTests(unittest.TestCase):
    """Regression coverage for the >=4.0 white-text preference (fix round 1, item 6).

    resolve_palette nudges ACC_FG one unit away from pure white/black (Tk
    default colours, see TkDefaultColourTests), so these assert the property
    the literal stood for: near-white or near-black, with the same contrast.
    """

    def assert_near(self, value, literal, acc):
        lum = ui_theme.relative_luminance(value)
        if literal == "#ffffff":
            self.assertGreater(lum, 0.99)
        else:
            self.assertLess(lum, 0.01)
        self.assertAlmostEqual(
            contrast_ratio(value, acc), contrast_ratio(literal, acc), delta=0.05)

    def test_graphite_accent_prefers_white_text(self):
        # #3574f0: white contrast is 4.28 (clears the 4.0 floor), black is
        # 4.91. White wins despite scoring a hair lower, matching the
        # approved UI mockup where the primary button shows white text.
        p = resolve_palette("graphite")
        self.assert_near(p.ACC_FG, "#ffffff", p.ACC)

    def test_slate_accent_keeps_black_text_below_threshold(self):
        # #2aa198 (teal): white contrast is only ~3.16, below the 4.0 floor,
        # so the highest-contrast rule applies and black (~6.65) wins.
        p = resolve_palette("slate")
        self.assert_near(p.ACC_FG, "#000000", p.ACC)

    def test_amber_accent_keeps_black_text(self):
        # #d9932a: white contrast is ~2.57, well below the 4.0 floor; black
        # (~8.16) wins under both the old and the new rule.
        p = resolve_palette("graphite", "amber")
        self.assert_near(p.ACC_FG, "#000000", p.ACC)

    def test_light_surface_stays_near_white(self):
        self.assertGreater(ui_theme.relative_luminance(resolve_palette("light").SURFACE), 0.99)


class TkDefaultColourTests(unittest.TestCase):
    """I2a: the live recolour maps old hex -> new hex per role, so a role
    equal to a Tk default colour would drag every widget that left that
    option at its default along with it."""

    def test_constant_lists_the_tk_defaults(self):
        self.assertEqual(set(ui_theme.TK_DEFAULT_COLORS), {
            "#000000", "#ffffff", "#d9d9d9", "#ececec", "#a3a3a3", "#c3c3c3",
            "#f0f0f0", "#e1e1e1", "#0078d7", "#6d6d6d"})

    def test_no_role_equals_a_tk_default(self):
        for theme, accent in itertools.product(CONCRETE_THEMES, ACCENT_CHOICES):
            with self.subTest(theme=theme, accent=accent):
                colours = resolve_palette(theme, accent).colors()
                for field in Palette.COLOR_FIELDS:
                    self.assertNotIn(colours[field], ui_theme.TK_DEFAULT_COLORS, field)
                self.assertEqual(len(set(colours.values())), len(Palette.COLOR_FIELDS))


class EnsureDistinctTests(unittest.TestCase):
    def test_terminates_and_returns_distinct_values(self):
        # "#000000" and "#000001" are both already taken, so the third
        # duplicate must walk past both before finding a free value. This
        # must terminate (fix round 1, item 1: no more infinite +-1 loop).
        result = ui_theme._ensure_distinct({"a": "#000000", "b": "#000001", "c": "#000000"})
        self.assertEqual(len(result), 3)
        self.assertEqual(len(set(result.values())), 3)
        self.assertEqual(result["a"], "#000000")
        self.assertEqual(result["b"], "#000001")
        self.assertEqual(result["c"], "#000002")


class NormalizeSettingsTests(unittest.TestCase):
    def test_defaults_when_missing(self):
        self.assertEqual(normalize_ui_settings({}), {
            "ui_theme": DEFAULT_THEME, "ui_accent": DEFAULT_ACCENT,
            "ui_scale": DEFAULT_SCALE, "ui_lang": DEFAULT_LANG})

    def test_defaults_when_wrong_types_or_unknown(self):
        cfg = {"ui_theme": 42, "ui_accent": ["blue"], "ui_scale": "huge", "ui_lang": None}
        self.assertEqual(normalize_ui_settings(cfg), normalize_ui_settings({}))

    def test_not_a_dict(self):
        self.assertEqual(normalize_ui_settings("nope"), normalize_ui_settings({}))

    def test_valid_values_pass_through(self):
        cfg = {"ui_theme": "slate", "ui_accent": "rose", "ui_scale": "large", "ui_lang": "fr"}
        self.assertEqual(normalize_ui_settings(cfg, lang_codes={"it", "en", "fr"}), cfg)

    def test_lang_validated_against_codes(self):
        out = normalize_ui_settings({"ui_lang": "xx"}, lang_codes={"it", "en"})
        self.assertEqual(out["ui_lang"], DEFAULT_LANG)

    def test_scales_are_sane(self):
        self.assertIn(DEFAULT_SCALE, SCALES)
        self.assertEqual(SCALES[DEFAULT_SCALE], 1.0)
        for v in SCALES.values():
            self.assertTrue(0.5 < v < 2.0)


class SystemDarkCacheTests(unittest.TestCase):
    """M7: the auto theme paints from a cached value while the OS probe runs."""

    def test_cache_key_name(self):
        self.assertEqual(ui_theme.SYSTEM_DARK_KEY, "ui_last_system_dark")

    def test_cached_value_is_read_when_it_is_a_bool(self):
        self.assertIs(ui_theme.cached_system_dark({"ui_last_system_dark": True}), True)
        self.assertIs(ui_theme.cached_system_dark({"ui_last_system_dark": False}), False)

    def test_cached_value_absent_or_malformed_is_unknown(self):
        for cfg in ({}, {"ui_last_system_dark": None}, {"ui_last_system_dark": "false"},
                    {"ui_last_system_dark": 0}, {"ui_last_system_dark": 1},
                    {"ui_last_system_dark": [True]}, {"ui_last_system_dark": {}},
                    None, "nope", ["ui_last_system_dark"]):
            with self.subTest(cfg=cfg):
                self.assertIsNone(ui_theme.cached_system_dark(cfg))

    def test_unknown_cache_paints_dark(self):
        self.assertEqual(
            resolve_palette("auto", system_dark=ui_theme.cached_system_dark({})).name,
            DEFAULT_THEME)

    def test_known_detection_replaces_the_previous_value(self):
        for previous in (None, True, False):
            for detected in (True, False):
                with self.subTest(previous=previous, detected=detected):
                    self.assertIs(ui_theme.settle_system_dark(previous, detected), detected)

    def test_unknown_detection_keeps_the_previous_value(self):
        for previous in (None, True, False):
            with self.subTest(previous=previous):
                self.assertIs(ui_theme.settle_system_dark(previous, None), previous)

    def test_reapply_only_when_auto_switches_between_dark_and_light(self):
        cases = {
            (None, True): False, (True, None): False, (True, True): False,
            (False, False): False, (None, None): False,
            (None, False): True, (True, False): True,
            (False, True): True, (False, None): True,
        }
        for (before, after), expected in cases.items():
            with self.subTest(before=before, after=after):
                self.assertIs(ui_theme.needs_auto_reapply("auto", before, after), expected)
                # The decision matches the palettes resolve_palette would paint.
                changes = (resolve_palette("auto", system_dark=before).name
                           != resolve_palette("auto", system_dark=after).name)
                self.assertIs(changes, expected)

    def test_reapply_never_needed_outside_auto(self):
        for theme in CONCRETE_THEMES + ["banana", None]:
            for before, after in itertools.product((None, True, False), repeat=2):
                with self.subTest(theme=theme, before=before, after=after):
                    self.assertFalse(ui_theme.needs_auto_reapply(theme, before, after))


class DetectSystemDarkTests(unittest.TestCase):
    def _runner(self, table):
        """Build a fake runner: command tuple -> (rc, stdout) or None."""
        calls = []

        def run(cmd):
            calls.append(list(cmd))
            return table.get(tuple(cmd))
        run.calls = calls
        return run

    def test_linux_prefer_dark(self):
        # env={} pins the non-XFCE order (gsettings first) regardless of the
        # host this suite runs on (this dev box's own XDG_CURRENT_DESKTOP is
        # XFCE, see fix round 1 item 4).
        run = self._runner({
            ("gsettings", "get", "org.gnome.desktop.interface", "color-scheme"): (0, "'prefer-dark'\n"),
        })
        self.assertIs(ui_theme.detect_system_dark("linux", runner=run, env={}), True)

    def test_linux_prefer_light(self):
        run = self._runner({
            ("gsettings", "get", "org.gnome.desktop.interface", "color-scheme"): (0, "'prefer-light'\n"),
        })
        self.assertIs(ui_theme.detect_system_dark("linux", runner=run, env={}), False)

    def test_linux_falls_back_to_gtk_theme_name(self):
        run = self._runner({
            ("gsettings", "get", "org.gnome.desktop.interface", "color-scheme"): (0, "'default'\n"),
            ("gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"): (0, "'Kali-Dark'\n"),
        })
        self.assertIs(ui_theme.detect_system_dark("linux", runner=run, env={}), True)

    def test_linux_falls_back_to_xfconf(self):
        run = self._runner({
            ("xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName"): (0, "Adwaita\n"),
        })
        self.assertIs(ui_theme.detect_system_dark("linux", runner=run, env={}), False)

    def test_linux_nothing_available_is_unknown(self):
        run = self._runner({})
        self.assertIsNone(ui_theme.detect_system_dark("linux", runner=run, env={}))

    def test_linux_color_scheme_nonzero_falls_back(self):
        # (a) gsettings color-scheme exits non-zero (no schema / no daemon):
        # must fall through to the next check instead of stopping.
        run = self._runner({
            ("gsettings", "get", "org.gnome.desktop.interface", "color-scheme"): (1, ""),
            ("gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"): (0, "'Kali-Dark'\n"),
        })
        self.assertIs(ui_theme.detect_system_dark("linux", runner=run, env={}), True)

    def test_linux_gtk_theme_empty_falls_back_to_xfconf(self):
        # (b) gtk-theme returns rc=0 but an empty string: must fall through
        # to xfconf rather than treating empty as a theme name.
        run = self._runner({
            ("gsettings", "get", "org.gnome.desktop.interface", "color-scheme"): (0, "'default'\n"),
            ("gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"): (0, ""),
            ("xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName"): (0, "Kali-Dark\n"),
        })
        self.assertIs(ui_theme.detect_system_dark("linux", runner=run, env={}), True)

    def test_linux_fallback_order_when_not_xfce(self):
        # (e) order check: color-scheme, then gtk-theme, then xfconf, when
        # XDG_CURRENT_DESKTOP does not mention XFCE.
        run = self._runner({})
        ui_theme.detect_system_dark("linux", runner=run, env={"XDG_CURRENT_DESKTOP": "GNOME"})
        self.assertEqual(run.calls, [
            ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
            ["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"],
            ["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName"],
        ])

    def test_linux_xfce_checks_xfconf_first(self):
        # Fix round 1, item 4: on an XFCE session, xfconf is authoritative
        # and gsettings is often absent or stale, so it goes first.
        run = self._runner({
            ("xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName"): (0, "Kali-Dark\n"),
            ("gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"): (0, "'Adwaita'\n"),
        })
        result = ui_theme.detect_system_dark("linux", runner=run, env={"XDG_CURRENT_DESKTOP": "XFCE"})
        self.assertIs(result, True)
        self.assertEqual(run.calls[0], ["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName"])

    def test_linux_xfce_detection_is_case_insensitive(self):
        run = self._runner({
            ("xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName"): (0, "Adwaita\n"),
        })
        ui_theme.detect_system_dark("linux", runner=run, env={"XDG_CURRENT_DESKTOP": "xfce"})
        self.assertEqual(run.calls[0], ["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName"])

    def test_macos_dark_and_light(self):
        dark = self._runner({("defaults", "read", "-g", "AppleInterfaceStyle"): (0, "Dark\n")})
        light = self._runner({("defaults", "read", "-g", "AppleInterfaceStyle"): (1, "")})
        self.assertIs(ui_theme.detect_system_dark("darwin", runner=dark), True)
        self.assertIs(ui_theme.detect_system_dark("darwin", runner=light), False)

    def test_macos_runner_returns_none_is_unknown(self):
        # (c) the command is simply not in the fake runner's table.
        run = self._runner({})
        self.assertIsNone(ui_theme.detect_system_dark("darwin", runner=run))

    def test_windows_registry(self):
        class FakeKey:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        class FakeWinreg:
            HKEY_CURRENT_USER = object()

            def __init__(self, value):
                self._value = value

            def OpenKey(self, root, path):
                return FakeKey()

            def QueryValueEx(self, key, name):
                return (self._value, 4)

        self.assertIs(ui_theme.detect_system_dark("win32", winreg_module=FakeWinreg(0)), True)
        self.assertIs(ui_theme.detect_system_dark("win32", winreg_module=FakeWinreg(1)), False)

    def test_windows_registry_error_is_unknown(self):
        class Broken:
            HKEY_CURRENT_USER = object()

            def OpenKey(self, root, path):
                raise OSError("no key")

        self.assertIsNone(ui_theme.detect_system_dark("win32", winreg_module=Broken()))

    def test_run_quiet_handles_missing_binary(self):
        self.assertIsNone(ui_theme._run_quiet(["definitely-not-a-real-binary-xyz"]))

    def test_run_quiet_handles_timeout(self):
        # (d) subprocess.TimeoutExpired is a SubprocessError subclass, so
        # the existing except clause already covers it; this pins that.
        timeout_error = subprocess.TimeoutExpired(cmd=["slow"], timeout=2)
        with mock.patch("videotranslator.ui_theme.subprocess.run", side_effect=timeout_error):
            self.assertIsNone(ui_theme._run_quiet(["slow"]))


GUI_SOURCE = Path(__file__).resolve().parents[1] / "video_translator_gui.py"
# The App class lives in the GUI file and its mixins.
GUI_SOURCES = [GUI_SOURCE, *sorted((GUI_SOURCE.parent / "videotranslator").glob("app_*_tk.py"))]


class GuiSourceStaticTests(unittest.TestCase):
    """Guard rails: colours and fonts in the GUI come from the theme system."""

    def setUp(self):
        self.src = "\n".join(path.read_text(encoding="utf-8") for path in GUI_SOURCES)

    def test_scans_the_app_mixins(self):
        self.assertGreater(len(GUI_SOURCES), 1)
        self.assertIn("class BuildMixin", self.src)

    def test_no_font_tuples_left(self):
        hits = re.findall(r'font\s*=\s*\(', self.src)
        self.assertEqual(hits, [], f"fixed font tuples still present: {hits}")

    def test_no_legacy_mono_constants(self):
        for name in ("_MONO_B", "_MONO_SM", "_MONO_LG"):
            self.assertNotRegex(self.src, rf"\b{name}\b")

    def test_gui_imports_theme_system(self):
        self.assertIn("from videotranslator.ui_theme_tk import", self.src)
        self.assertIn("ThemeManager(", self.src)

    def test_no_hardcoded_hex_colours(self):
        hits = re.findall(r"""["']#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})["']""", self.src)
        self.assertEqual(hits, [], f"hard-coded colours in GUI: {hits}")

    COLOR_OPTION_RE = re.compile(
        r"""\b(bg|fg|background|foreground|activebackground|activeforeground|"""
        r"""selectbackground|selectforeground|highlightbackground|highlightcolor|"""
        r"""insertbackground|troughcolor)\s*=\s*["']"""
        r"""(white|black|gr[ae]y\d*|red|green|blue|yellow|orange|purple|cyan|magenta)["']""",
        re.IGNORECASE)

    def test_no_named_colours_as_colour_options(self):
        hits = self.COLOR_OPTION_RE.findall(self.src)
        self.assertEqual(hits, [], f"named colours in GUI colour options: {hits}")

    def test_static_colour_patterns_catch_the_forms_they_claim(self):
        # Guards the guard: each form the tests above claim to catch is caught.
        samples = ["bg='#fff'", 'fg="#ABC"', "bg='#a1b2c3'"]
        for sample in samples:
            self.assertTrue(
                re.search(r"""["']#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})["']""", sample), sample)
        for sample in ['fg="white"', "bg='grey30'", 'highlightcolor = "Black"',
                       "troughcolor='gray'"]:
            self.assertTrue(self.COLOR_OPTION_RE.search(sample), sample)
        self.assertIsNone(self.COLOR_OPTION_RE.search('text="white"'))
        self.assertTrue(re.search(r'font\s*=\s*\(', 'font = ("Inter", 9)'))

    SCROLLBAR_RE = r"(?<![\w.])(?:_g\.)?tk\.Scrollbar\("

    def test_no_classic_tk_scrollbars(self):
        # Lookbehind: "ttk.Scrollbar(" contains "tk.Scrollbar(" as a substring;
        # the App mixins spell the module "_g.tk".
        self.assertNotRegex(self.src, self.SCROLLBAR_RE)

    def test_scrollbar_pattern_catches_both_spellings(self):
        self.assertRegex("x = tk.Scrollbar(f)", self.SCROLLBAR_RE)
        self.assertRegex("x = _g.tk.Scrollbar(f)", self.SCROLLBAR_RE)
        self.assertNotRegex("x = ttk.Scrollbar(f)", self.SCROLLBAR_RE)
        self.assertNotRegex("x = _g.ttk.Scrollbar(f)", self.SCROLLBAR_RE)



class DangerColourTests(unittest.TestCase):
    """The Stop buttons: a red key with readable text on every theme."""

    def test_danger_is_red_and_readable_on_every_theme(self):
        for theme, accent in itertools.product(CONCRETE_THEMES, ACCENT_CHOICES):
            with self.subTest(theme=theme, accent=accent):
                p = resolve_palette(theme, accent)
                for face in (p.DANGER, p.DANGER_HOVER):
                    r, g, b = ui_theme._hex_to_rgb(face)
                    self.assertGreater(r, g + 80, face)
                    self.assertGreater(r, b + 80, face)
                    self.assertGreaterEqual(contrast_ratio(p.DANGER_FG, face), 4.5, face)
                self.assertNotEqual(p.DANGER, p.DANGER_HOVER)
                # The red key stands out from the card it sits on.
                self.assertGreaterEqual(contrast_ratio(p.DANGER, p.SURFACE), 1.5)

    def test_danger_hover_follows_the_accent_direction(self):
        dark, light = resolve_palette("graphite"), resolve_palette("light")
        lum = ui_theme.relative_luminance
        self.assertGreater(lum(dark.DANGER_HOVER), lum(dark.DANGER))
        self.assertLess(lum(light.DANGER_HOVER), lum(light.DANGER))


if __name__ == "__main__":
    unittest.main()