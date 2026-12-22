"""Full paths pasted in the URL field: files, folders and URLs mixed."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from videotranslator.pasted_paths import (
    VIDEO_EXTENSIONS,
    clean_path_line,
    looks_like_path,
    parse_pasted_inputs,
)


class LooksLikePathTests(unittest.TestCase):
    def test_urls_are_not_paths(self):
        for line in ("https://youtu.be/abc", "HTTP://example.com/v.mp4",
                     "www.youtube.com/watch?v=x", "abc"):
            with self.subTest(line=line):
                self.assertFalse(looks_like_path(line))

    def test_posix_windows_unc_home_and_file_uri_are_paths(self):
        for line in ("/home/me/v.mp4", "~/Videos/v.mp4", "C:\\Users\\me\\v.mp4",
                     "d:/clips/v.mkv", "\\\\server\\share\\v.mp4",
                     "file:///home/me/v.mp4", "./clip.mp4", "..\\clip.mp4"):
            with self.subTest(line=line):
                self.assertTrue(looks_like_path(line))


class CleanPathLineTests(unittest.TestCase):
    def test_windows_copy_as_path_quotes_are_removed(self):
        self.assertEqual(clean_path_line('  "C:\\Users\\Me\\My Videos\\a b.mp4"  '),
                         "C:\\Users\\Me\\My Videos\\a b.mp4")
        self.assertEqual(clean_path_line("'/home/me/a b.mp4'"), "/home/me/a b.mp4")

    def test_unc_path_keeps_its_leading_backslashes(self):
        self.assertEqual(clean_path_line('"\\\\nas\\video\\clip.mp4"'),
                         "\\\\nas\\video\\clip.mp4")

    def test_home_is_expanded(self):
        with mock.patch.dict(os.environ, {"HOME": "/home/tester", "USERPROFILE": "C:\\Users\\tester"}):
            self.assertEqual(os.path.normpath(clean_path_line("~/Videos/a b.mp4")),
                             os.path.join(os.path.expanduser("~"), "Videos", "a b.mp4"))

    def test_file_uris_become_paths(self):
        self.assertEqual(clean_path_line("file:///home/me/a%20b.mp4"), "/home/me/a b.mp4")
        self.assertEqual(clean_path_line("file:///C:/Users/me/a%20b.mp4"), "C:/Users/me/a b.mp4")
        self.assertEqual(clean_path_line("file://nas/share/clip.mp4"), "//nas/share/clip.mp4")


class ParsePastedInputsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.single = self.root / "single clip.mp4"
        self.single.write_bytes(b"v")
        self.folder = self.root / "my folder"
        self.folder.mkdir()
        for name in ("b.MKV", "a.mp4", "notes.txt", "c.webm"):
            (self.folder / name).write_bytes(b"v")
        (self.folder / "sub.mp4").mkdir()             # a folder named like a video
        self.empty = self.root / "empty"
        self.empty.mkdir()

    def test_files_folders_urls_and_missing_lines_mixed(self):
        missing = str(self.root / "gone.mp4")
        text = "\n".join([
            f'"{self.single}"',
            "https://youtu.be/abc",
            "",
            str(self.folder),
            missing,
            "   ",
            str(self.empty) + os.sep,
            "https://example.com/video",
        ])
        parsed = parse_pasted_inputs(text)
        self.assertEqual(parsed.files, (
            str(self.single),
            str(self.folder / "a.mp4"), str(self.folder / "b.MKV"), str(self.folder / "c.webm"),
        ))
        self.assertEqual(parsed.missing, (missing,))
        self.assertEqual(parsed.empty_dirs, (str(self.empty),))
        self.assertEqual(parsed.remaining, ("https://youtu.be/abc", "https://example.com/video"))

    def test_only_urls_change_nothing(self):
        parsed = parse_pasted_inputs("https://youtu.be/a\r\nhttps://youtu.be/b\r\n")
        self.assertEqual(parsed.files, ())
        self.assertEqual(parsed.missing, ())
        self.assertEqual(parsed.remaining, ("https://youtu.be/a", "https://youtu.be/b"))
        self.assertFalse(parsed.has_paths)

    def test_a_pasted_file_is_kept_whatever_its_extension(self):
        audio = self.root / "talk.mp3"
        audio.write_bytes(b"a")
        self.assertEqual(parse_pasted_inputs(str(audio)).files, (str(audio),))

    def test_windows_paths_that_do_not_exist_here_are_reported(self):
        text = '"C:\\Users\\Me\\clip.mp4"\n\\\\nas\\share\\clip.mp4'
        # Injected checks: on Windows a real lookup of \\nas would go to the network.
        parsed = parse_pasted_inputs(text, isfile=lambda _p: False, isdir=lambda _p: False,
                                     normpath=lambda p: p)
        self.assertEqual(parsed.missing, ("C:\\Users\\Me\\clip.mp4", "\\\\nas\\share\\clip.mp4"))
        self.assertEqual(parsed.files, ())

    def test_folder_that_cannot_be_read_is_reported_as_missing(self):
        parsed = parse_pasted_inputs(str(self.folder),
                                     listdir=mock.Mock(side_effect=PermissionError("denied")))
        self.assertEqual(parsed.missing, (str(self.folder),))

    def test_same_extensions_as_the_add_dialog(self):
        self.assertEqual(VIDEO_EXTENSIONS, (".mp4", ".mkv", ".webm", ".avi", ".mov"))


if __name__ == "__main__":
    unittest.main()
