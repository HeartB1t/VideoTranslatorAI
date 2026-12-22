"""Runs the clean-up steps of setup_windows.bat on Windows, on made-up folders."""
import ctypes
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SETUP = Path(__file__).resolve().parents[1] / "setup_windows.bat"
START = ":: Detect admin once"          # everything before it only sets variables


@unittest.skipUnless(sys.platform == "win32", "runs cmd.exe")
class WindowsUninstallRunTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        # "&" splits a command where a name is not quoted
        self.home = self.root / "R&D me"
        self.home.mkdir()

    def _run(self, step, *args, name="VideoTranslatorAI"):
        """Call one step of the script, with ``name`` as the name of the app."""
        text = SETUP.read_bytes().decode("ascii").replace("VideoTranslatorAI", name)
        head, rest = text.split(START, 1)
        script = self.root / "step.bat"
        script.write_bytes(f"{head}call %*\r\nexit /b\r\n{START}{rest}".encode("ascii"))
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith(("HF_", "XDG_", "TTS_", "TORCH_", "HUGGINGFACE_", "PYANNOTE_"))}
        env.update(USERPROFILE=str(self.home), LOCALAPPDATA=str(self.home / "AppData/Local"),
                   APPDATA=str(self.home / "AppData/Roaming"))
        quoted = " ".join(f'"{arg}"' for arg in args)
        run = subprocess.run(f'cmd /s /c ""{script}" :{step} {quoted}"', env=env, timeout=120,
                             stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
        self.assertNotIn("not recognized", run.stdout + run.stderr)
        return run.stdout + run.stderr

    def _file(self, *parts):
        path = self.home.joinpath(*parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
        return path

    def test_only_the_models_of_the_app_are_removed(self):
        hub, checkpoints = (".cache", "huggingface", "hub"), (".cache", "torch", "hub", "checkpoints")
        mine = [self._file(*hub, "models--Systran--faster-whisper-tiny", "a"),
                self._file(*hub, "models--Helsinki-NLP--opus-mt-en-it", "a"),
                self._file(*hub, "models--Helsinki-NLP--opus-tatoeba-en-ja", "a"),
                self._file(*hub, ".locks", "models--Systran--faster-whisper-tiny", "a"),
                self._file(*checkpoints, "s3fd-619a316812.pth"),
                self._file(*checkpoints, "955717e8-8726e21a.th"),
                self._file(".cache", "torch", "pyannote", "models--pyannote--segmentation-3.0", "a"),
                self._file("tts", "tts_models--multilingual--multi-dataset--xtts_v2", "a"),
                self._file(".local", "bin", "ffmpeg", "ffmpeg.exe")]
        others = [self._file(*hub, "models--openai--whisper-tiny", "a"),
                  self._file(*hub, "models--me--my-faster-whisper-finetune", "a"),
                  self._file(*hub, "models--pyannote--embedding", "a"),
                  self._file(*checkpoints, "resnet50.pth"),
                  self._file("tts", "tts_models--en--ljspeech--vits", "a"),
                  self._file(".local", "bin", "other.exe")]
        out = self._run("remove_profile_models", self.home, self.home / "tts")
        self.assertIn('"R&D me" : models of the app', out)
        self.assertEqual([str(p) for p in mine if p.exists()], [])
        self.assertEqual([str(p) for p in others if not p.exists()], [])
        for gone in ((*hub, ".locks"), (".cache", "torch", "pyannote"), (".local", "bin", "ffmpeg")):
            self.assertFalse(self.home.joinpath(*gone).exists(), gone)
        log = (self.home / "VideoTranslatorAI-setup.log").read_text(encoding="utf-8")
        self.assertIn("user R&D me: removing the models of the app", log)

    def test_a_cache_moved_with_a_junction_keeps_its_link(self):
        real = self.root / "other disk"
        (real / "hub/checkpoints").mkdir(parents=True)
        (real / "hub/checkpoints/resnet50.pth").write_text("x")
        (real / "hub/checkpoints/s3fd-619a316812.pth").write_text("x")
        link = self.home / ".cache/torch"
        link.parent.mkdir()
        subprocess.run(f'mklink /J "{link}" "{real}"', shell=True, check=True, capture_output=True)
        self._run("remove_torch_models", link)
        self.assertTrue((link / "hub/checkpoints/resnet50.pth").exists())
        self.assertFalse((link / "hub/checkpoints/s3fd-619a316812.pth").exists())

    def test_empty_folders_go_and_missing_ones_are_no_error(self):
        empty = self.home / "empty"
        empty.mkdir()
        self._run("remove_empty_dir", empty)
        self.assertFalse(empty.exists())
        self._run("remove_empty_dir", empty)

    def test_temporary_leftovers(self):
        mine = [self._file("t", "vidtrans_ab", "a.wav"), self._file("t", "vtai_1.txt"),
                self._file("t", "ollama-serve-1.log")]
        other = self._file("t", "yt_holiday.mp4")
        self._run("remove_temp_leftovers", self.home / "t")
        self.assertEqual([p for p in mine if p.exists()], [])
        self.assertTrue(other.exists())

    def test_saved_keys_go_without_python(self):
        name = f"VtaiSelfTest{os.getpid()}"     # never the real keys of this account
        targets = [name, f"hf_token@{name}", f"elevenlabs_api_key@{name}"]
        for target in targets:
            _write_credential(target)
            self.addCleanup(_delete_credential, target)
            self.assertTrue(_has_credential(target))
        self.assertIn("Done.", self._run("remove_saved_keys", name=name))
        self.assertEqual([t for t in targets if _has_credential(t)], [])

    @unittest.skipUnless(os.environ.get("GITHUB_ACTIONS"), "changes the PATH of the account")
    def test_only_the_ffmpeg_entry_leaves_the_user_path(self):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_ALL_ACCESS) as key:
            try:
                old = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                old = None
            try:
                winreg.SetValueEx(key, "Path", 0, winreg.REG_EXPAND_SZ,
                                  rf"%SystemRoot%\keep;{self.home}\.local\bin\ffmpeg;C:\other")
                self._run("remove_ffmpeg_user_path")
                self.assertEqual(winreg.QueryValueEx(key, "Path"),
                                 (r"%SystemRoot%\keep;C:\other", winreg.REG_EXPAND_SZ))
            finally:
                if old:
                    winreg.SetValueEx(key, "Path", 0, old[1], old[0])
                else:
                    winreg.DeleteValue(key, "Path")


class _Credential(ctypes.Structure):
    _fields_ = [("flags", ctypes.c_uint32), ("type", ctypes.c_uint32), ("target", ctypes.c_wchar_p),
                ("comment", ctypes.c_wchar_p), ("written", ctypes.c_uint32 * 2), ("size", ctypes.c_uint32),
                ("blob", ctypes.c_char_p), ("persist", ctypes.c_uint32), ("count", ctypes.c_uint32),
                ("attributes", ctypes.c_void_p), ("alias", ctypes.c_wchar_p), ("user", ctypes.c_wchar_p)]


def _write_credential(target):
    item = _Credential(type=1, target=target, size=2, blob=b"x\0", persist=2, user="test")
    if not ctypes.WinDLL("advapi32", use_last_error=True).CredWriteW(ctypes.byref(item), 0):
        raise ctypes.WinError(ctypes.get_last_error())


def _has_credential(target):
    api, found = ctypes.WinDLL("advapi32"), ctypes.c_void_p()
    if not api.CredReadW(ctypes.c_wchar_p(target), 1, 0, ctypes.byref(found)):
        return False
    api.CredFree(found)
    return True


def _delete_credential(target):
    ctypes.WinDLL("advapi32").CredDeleteW(ctypes.c_wchar_p(target), 1, 0)


if __name__ == "__main__":
    unittest.main()
