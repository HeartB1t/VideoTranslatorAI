import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from videotranslator.live_translate import EN_LEGS


ROOT = Path(__file__).resolve().parents[1]
SETUP = ROOT / "setup_windows.bat"
PIN = "mpv>=1.0.6,<2"


class WindowsInstallerStaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = SETUP.read_bytes()
        cls.text = cls.raw.decode("ascii")  # raises on any non-ASCII byte
        cls.flat = cls.text.replace("\r\n", "\n")
        cls.lines = cls.flat.split("\n")

    def test_installer_copies_python_package(self):
        self.assertIn(r"%SCRIPT_DIR%videotranslator", self.text)
        self.assertIn(r"%INSTALL_DIR%\videotranslator", self.text)
        self.assertIn(r"videotranslator\*.py", self.text)

    def test_validate_install_imports_application(self):
        self.assertIn('pushd "%INSTALL_DIR%"', self.text)
        self.assertIn('"import video_translator_gui"', self.text)
        self.assertIn("Application importable.", self.text)

    def test_every_exclamation_mark_survives_delayed_expansion(self):
        # The script runs with delayed expansion: a bare "!" vanished ("[!]"
        # printed "[]"), and two on one command deleted everything between
        # them, down to the Start-Process of the Ollama uninstaller. Only
        # !VAR! references and the escaped "^^!" may carry one; PowerShell
        # code builds the marker with [char]33.
        reference = re.compile(r"![A-Za-z_][A-Za-z0-9_]*!")
        for number, line in enumerate(self.lines, 1):
            stripped = line.strip()
            if stripped.startswith("::") or stripped.lower().startswith("rem "):
                continue
            with self.subTest(line=number, text=stripped[:80]):
                self.assertNotIn("!", reference.sub("", line.replace("^^!", "")))

    def test_the_uninstallers_powershell_builds_its_marker_from_char_33(self):
        for label, end in (("remove_python", ":remove_git"), ("remove_git", ":remove_ollama"),
                           ("remove_ollama", ":end")):
            body = self._label_body(label, end)
            with self.subTest(label=label):
                self.assertIn("$W = '[' + [char]33 + ']';", body)
                self.assertIn("Start-Process -FilePath", body)

    def test_a_finished_run_asks_for_a_key_once(self):
        # :print_done already ends with a pause: another one after it made
        # the user press a key twice at the end of an install or repair.
        self.assertTrue(self._label_body("print_done", ":pause_exit").rstrip().endswith("pause\ngoto :eof"))
        for done in ("Installation complete", "Repair complete"):
            with self.subTest(done=done):
                self.assertIn(f'call :print_done "{done}"\nexit /b 0\n', self.flat)

    def test_the_installer_copy_stays_only_when_it_is_the_running_script(self):
        # Run from the release folder, the uninstaller left the install folder
        # behind with only setup_windows.bat in it. A marker written next to
        # the running script tells whether the two folders are the same.
        body = self._label_body("remove_app", ":remove_shortcut_public")
        self.assertIn('set "_KEEP_SELF=1"', body)
        self.assertIn('type nul > "%SCRIPT_DIR%%_SELF_MARK%" 2>nul', body)
        self.assertIn('if not exist "%INSTALL_DIR%\\%_SELF_MARK%" set "_KEEP_SELF="', body)
        self.assertIn('if not defined _KEEP_SELF del /F /Q "%INSTALL_DIR%\\setup_windows.bat" 2>nul', body)
        # The marker check comes before anything is deleted.
        self.assertLess(body.index("_SELF_MARK%"), body.index("rmdir /S /Q"))

    def test_every_line_ends_with_crlf(self):
        lf_only = [number for number, line in enumerate(self.raw.split(b"\n")[:-1], 1)
                   if not line.endswith(b"\r")]
        self.assertEqual(lf_only, [])

    # -- console code page: PowerShell at 65001 turned the font into raster "Terminal" --

    def test_the_console_keeps_its_own_code_page(self):
        head = self.flat[:self.flat.index('set "SCRIPT_VERSION=')]
        # after setlocal: the variables stay out of the calling console
        self.assertLess(head.index("setlocal enabledelayedexpansion"), head.index('set "VTAI_CP="'))
        self.assertIn('set "VTAI_CHCP=%SystemRoot%\\System32\\chcp.com"', head)
        self.assertIn("""for /f "tokens=*" %%a in ('"%VTAI_CHCP%"') do set "VTAI_CP=%%a\"""", head)
        switches = [line.strip() for line in self.lines if "65001" in line and not line.lstrip().startswith("::")]
        self.assertEqual(len(switches), 3)  # :logfile, :log_session, :reload_path
        for line in switches:
            self.assertEqual(line, 'if defined VTAI_CP "%VTAI_CHCP%" 65001 >nul')
        # every chcp by full path: :reload_path empties PATH around its switch
        self.assertNotRegex(self.flat, re.compile(r"^[^:\n]*(?<![\\\"])\bchcp\b(?!\.com)", re.M))

    def test_no_powershell_runs_while_the_console_is_at_utf8(self):
        utf8 = False
        for number, line in enumerate(self.lines, 1):
            if line.lstrip().startswith("::"):
                continue
            if "65001" in line:
                self.assertFalse(utf8, number)
                utf8 = True
            elif utf8 and 'chcp.com' not in line and '"%VTAI_CHCP%" %VTAI_CP%' not in line:
                self.assertNotIn("powershell", line.lower(), number)
                self.assertFalse(line.startswith(":"), f"line {number}: a label inside a UTF-8 section")
            elif '"%VTAI_CHCP%" %VTAI_CP%' in line:
                self.assertTrue(utf8, number)
                utf8 = False
        self.assertFalse(utf8)

    def test_the_log_keeps_the_callers_errorlevel(self):
        # chcp.com resets ERRORLEVEL; callers test it after logging a failure.
        body = self._label_body("logfile", "exit /b %VTAI_LOG_RC%")
        self.assertTrue(body.startswith('set "VTAI_LOG_RC=%ERRORLEVEL%"\n'))
        # through a variable: a user name with "&" would split the line
        self.assertIn('>>"%VTAI_SETUP_LOG%" echo [%TIME%] !VTAI_LOG_MSG!', body)

    def test_player_runtime_paths(self):
        self.assertIn(r'set "MPV_DIR=%INSTALL_DIR%\mpv-runtime"', self.text)
        self.assertIn(r'set "USER_MPV_RUNTIME=%LOCALAPPDATA%\VideoTranslatorAI\mpv-runtime"', self.text)

    def test_player_step_runs_after_ffmpeg_in_install_and_repair(self):
        self.assertRegex(self.flat, r'call :step_ffmpeg "4/6" "0"\s+call :step_player "5/6"\s+'
                                    r'call :step_shortcut "6/6"')
        # Repair always re-creates the shortcuts: an older install gets the
        # Start Menu entries too (comment lines may sit in between).
        self.assertRegex(self.flat, r'call :step_ffmpeg "4/6" "1"\s+call :step_player "5/6"\s+'
                                    r'(?:::[^\n]*\n\s*)*call :step_shortcut "6/6"')
        self.assertNotRegex(self.flat, r'"\d/5"')
        self.assertNotIn("[5/5]", self.text)

    def _label_body(self, label, end_pattern):
        """Text from the line ``:label`` up to the first line matching ``end_pattern``."""
        match = re.search(rf"\n:{label}\n(.*?)\n{end_pattern}\n", self.flat, re.S)
        self.assertIsNotNone(match, f":{label} not found")
        return match.group(1)

    def test_the_player_check_only_warns_after_validation(self):
        pattern = (r'call :validate_install\nif errorlevel 1 \( call :logfile "RESULT: [a-z]+ incomplete" '
                   r'& pause & exit /b 1 \)\ncall :player_check\n')
        self.assertEqual(len(re.findall(pattern, self.flat)), 2)
        body = self._label_body("player_check", "goto :eof")  # the final line, not the early `if`
        self.assertIn('-m videotranslator.libmpv_runtime check --dir "%MPV_DIR%"', body)
        self.assertNotIn("exit /b 1", body)

    def test_player_uses_the_canonical_profile(self):
        body = self._label_body("step_player", ":player_check")
        self.assertIn('-r "%PLAYER_REQUIREMENTS%"', body)
        self.assertIn('set "PLAYER_REQUIREMENTS=%INSTALL_DIR%\\requirements\\player.txt"', self.text)
        self.assertIn(PIN, (ROOT / "requirements/player.txt").read_text(encoding="utf-8"))

    def test_pyannote_uses_profile_constraints_without_cmd_redirection(self):
        # Version bounds live in text files, so cmd never parses their < or >.
        commands = [line for line in self.lines if line.startswith('"%PYTHON_EXE%" -m pip install')]
        command = next(line for line in commands if ' pyannote.audio ' in line)
        self.assertIn('-c "%OPTIONAL_REQUIREMENTS%"', command)
        self.assertIn('pyannote.audio>=3.1,<4.0',
                      (ROOT / 'requirements/optional.txt').read_text())
        self.assertNotRegex(self.flat, re.compile(r'^set "[A-Z_0-9]+="[^"\n]*[<>]', re.M))

    def test_every_pip_install_preserves_the_core_optional_and_torch_bounds(self):
        commands = [line.strip() for line in self.lines
                    if line.lstrip().startswith('"%PYTHON_EXE%" -m pip install ')]
        self.assertGreater(len(commands), 10)
        for command in commands:
            for profile in ('CORE_REQUIREMENTS', 'OPTIONAL_REQUIREMENTS', 'GPU_REQUIREMENTS'):
                with self.subTest(command=command, profile=profile):
                    self.assertIn(f'-c "%{profile}%"', command)

    def test_profiles_are_required_and_copied_for_later_repair(self):
        body = self.flat[self.flat.index('\n:step_copy_files\n'):
                         self.flat.index('\n:step_install_deps\n')]
        for profile in ('core', 'optional', 'gpu-cu124', 'wav2lip', 'player'):
            self.assertEqual(body.count(f' {profile}.txt') + body.count(f'({profile}.txt'), 2)
        self.assertIn('if not exist "%SCRIPT_DIR%requirements\\%%F"', body)
        self.assertLess(body.index('if not exist "%SCRIPT_DIR%requirements\\%%F"'), body.index('os.path.samefile'))
        self.assertIn('copy /Y "%SCRIPT_DIR%requirements\\%%F" "%INSTALL_DIR%\\requirements\\%%F"', body)
        # A missing profile must stop before pip can modify the installation.
        self.assertIn('exit /b 1', body[:body.index('os.path.samefile')])

    def test_libmpv_install_runs_from_the_install_dir_and_never_fails_the_setup(self):
        self.assertIn('-m videotranslator.libmpv_runtime install --dest "%MPV_DIR%"', self.text)
        body = self._label_body("step_player", ":player_check")
        self.assertIn('pushd "%INSTALL_DIR%"', body)
        self.assertIn("Integrated player disabled - everything else works", body)
        self.assertNotIn("exit /b 1", body)

    def test_both_uninstall_lists_remove_python_mpv(self):
        self.assertEqual(self._names("PKG_PLAYER"), ["mpv", "python-mpv"])
        self.assertIn("%PKG_PLAYER%", self._variable("PKG_ALL"))
        self.assertIn('if /i "!Q_MPV!"=="Y" call :pip_remove %PKG_PLAYER%', self.text)

    def test_pip_is_asked_to_remove_only_installed_packages(self):
        # The lists keep legacy names (basicsr, python-mpv, dlib-bin): pip printed
        # "WARNING: Skipping basicsr as it is not installed" for each missing one.
        self.assertNotIn("-m pip uninstall", self.text)
        body = self._label_body("pip_remove", "exit /b")
        self.assertIn("metadata.distributions(", body)
        self.assertIn("re.sub(r'[-_.]+', '-', name).lower()", body)  # pip's name normalization
        self.assertIn("'-m', 'pip', 'uninstall', '-y', *names", body)
        self.assertIn("for names in (present, twice) if names", body)
        self.assertTrue(body.rstrip().endswith("%*"))
        full = self._label_body("remove_python_packages_all", "exit /b 0")
        self.assertIn("call :pip_remove %PKG_ALL%\n", full)
        self.assertNotIn("2>nul\n", full[full.index("call :pip_remove"):])  # real pip errors stay visible

    def test_per_user_cleanup_removes_every_app_folder_and_nothing_else(self):
        # The app's own per-user folders: config + logs (Roaming), data with the
        # player, JS and Wav2Lip runtimes (Local), live cache and shaders (Temp).
        self.assertIn(r'set "USER_APP_DATA=%APPDATA%\VideoTranslatorAI"', self.text)
        self.assertIn(r'set "USER_LOCAL_DATA=%LOCALAPPDATA%\VideoTranslatorAI"', self.text)
        self.assertIn(r'set "USER_TEMP_DATA=%TEMP%\VideoTranslatorAI"', self.text)
        for var in ("USER_APP_DATA", "USER_LOCAL_DATA", "USER_TEMP_DATA"):
            self.assertIn(f'rmdir /S /Q "%{var}%"', self.text)
        for sub in (r"AppData\Roaming\VideoTranslatorAI", r"AppData\Local\VideoTranslatorAI",
                    r"AppData\Local\Temp\VideoTranslatorAI"):
            self.assertIn(f'rmdir /S /Q "%%~U\\{sub}"', self.text)
        # never a parent folder shared with other programs
        for parent in ("%APPDATA%", "%LOCALAPPDATA%", "%TEMP%", r"%%~U\AppData\Local",
                       r"%%~U\AppData\Roaming", r"%%~U\AppData\Local\Temp"):
            self.assertNotIn(f'rmdir /S /Q "{parent}"', self.text)

    def test_uninstall_removes_the_saved_keys_before_the_packages(self):
        # Without Python: a second account has none left after a full uninstall.
        body = self._label_body("remove_saved_keys", "exit /b 0")
        self.assertNotIn("PYTHON", body)
        self.assertIn("in (VideoTranslatorAI hf_token@VideoTranslatorAI elevenlabs_api_key@VideoTranslatorAI) "
                      "do cmdkey /delete:%%K", body)
        full = self.text[self.text.index(":uninst_full"):self.text.index(":uninst_user")]
        self.assertLess(full.index("call :remove_saved_keys"),
                        full.index("call :remove_python_packages_all"))
        self.assertIn("call :remove_saved_keys", self.text[self.text.index(":uninst_user"):
                                                           self.text.index(":uninst_custom")])

    # -- packages: the uninstall lists against the requirement profiles --

    def _variable(self, name):
        values = re.findall(rf'^set "{name}=(.*)"$', self.flat, re.M)
        self.assertEqual(len(values), 1, name)
        return values[0]

    def _names(self, name):
        """The words of a list variable, with its %OTHER% lists expanded."""
        return re.sub(r"%(\w+)%", lambda ref: " ".join(self._names(ref[1])), self._variable(name)).split()

    @staticmethod
    def _profile(path):
        lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())
        return {re.split(r"[\s<>=!~;\[]", line)[0] for line in lines if line and line[0] not in "#-"}

    def test_every_package_of_the_profiles_is_removed_or_kept_on_purpose(self):
        profiles = [path for path in sorted((ROOT / "requirements").glob("*.txt")) if path.name != "dev.txt"]
        self.assertGreaterEqual(len(profiles), 5)
        removed, kept = set(self._names("PKG_ALL")), set(self._names("PKG_SHARED"))
        self.assertFalse(removed & kept)
        for path in profiles:
            with self.subTest(profile=path.name):
                self.assertEqual(self._profile(path) - removed - kept, set(),
                                 "add it to a PKG_ group of setup_windows.bat, or to PKG_SHARED")
        self.assertIn("%PKG_SHARED%", self.flat[self.flat.index("\n:uninst_done\n"):])

    def test_the_custom_menu_offers_every_group_of_the_full_list(self):
        groups = set(re.findall(r'^set "(PKG_\w+)=', self.flat, re.M)) - {"PKG_ALL", "PKG_SHARED"}
        self.assertEqual(set(re.findall(r"%(PKG_\w+)%", self._variable("PKG_ALL"))), groups)
        offered = re.findall(r'^if /i "!Q_\w+!"=="Y" call :pip_remove %(PKG_\w+)%$', self.flat, re.M)
        self.assertEqual(sorted(offered), sorted(groups))

    def test_validation_covers_the_profiles(self):
        modules = {"yt-dlp": "yt_dlp", "edge-tts": "edge_tts", "faster-whisper": "faster_whisper",
                   "deep-translator": "deep_translator"}
        imports = re.search(r'-c "import (torch, faster_whisper[^"]*)"', self.text)[1].split(", ")
        # torchcodec is optional at run time; audioop-lts is only for Python 3.13
        for name in self._profile(ROOT / "requirements/core.txt") - {"torchcodec", "audioop-lts"}:
            with self.subTest(package=name):
                self.assertIn(modules.get(name, name), imports)
        for module in imports:
            self.assertIn(f"call :check_module {module} ", self.text)
        body = self._label_body("check_profiles", "goto :eof")
        for profile in ("CORE", "GPU", "OPTIONAL", "WAV2LIP", "PLAYER"):
            self.assertIn(f'"%{profile}_REQUIREMENTS%"', body)
        self.assertIn("call :check_profiles\n", self._label_body("validate_install", ":check_module"))

    def test_lip_sync_does_not_depend_on_the_voice_cloning_packages(self):
        line = next(line for line in self.lines if "pip install" in line and "new-basicsr" in line)
        for name in self._profile(ROOT / "requirements/wav2lip.txt") - {"dlib"}:  # dlib: its own step
            with self.subTest(package=name):
                self.assertIn(f" {name} ", line)
        # librosa takes these arguments by keyword only
        self.assertIn("'mel(sr=hp.sample_rate, n_fft=hp.n_fft,'", self.text)

    def test_uninstall_uses_the_python_the_packages_were_installed_into(self):
        # The first python on PATH can be the Store stub or another version.
        for label, end in (("remove_python_packages_all", "exit /b 0"), ("remove_hub_blobs", "exit /b 0"),
                           ("remove_user_site_packages", "exit /b 0")):
            with self.subTest(label=label):
                self.assertIn("call :uninst_find_python", self._label_body(label, end))
        self.assertIn("call :uninst_find_python", self.flat[self.flat.index("\n:uninst_custom\n"):
                                                            self.flat.index("\n:uninst_done\n")])

    # -- models: only the ones of the app, in every place they can be --

    def test_the_model_lists_cover_every_model_of_the_app(self):
        source = "\n".join(path.read_text(encoding="utf-8") for path in (ROOT / "videotranslator").glob("*.py"))
        catalog = (ROOT / "videotranslator/model_catalog.py").read_text(encoding="utf-8")
        repos = set(re.findall(r'repo="([\w.-]+/[\w.-]*whisper[\w.-]*)"', catalog))
        repos |= set(re.findall(r'"(pyannote/[\w.-]+)"', source))
        self.assertGreaterEqual(len(repos), 7)
        # what Demucs and Coqui take from the Hub, and the parts of the pyannote pipeline
        repos |= {"adefossez/HTDemucs", "tts-hub/XTTS-v2", "coqui/XTTS-v2", "pyannote/segmentation-3.0",
                  "pyannote/wespeaker-voxceleb-resnet34-LM", "pyannote/speaker-diarization-community-1"}
        repos |= {leg.model for legs in EN_LEGS.values() for leg in legs if leg}
        names = {"models--" + name for name in self._names("HUB_MODELS")}
        prefix = "models--" + self._variable("HUB_PREFIX")
        marian = set()
        for repo in repos:
            folder = "models--" + repo.replace("/", "--")
            with self.subTest(repo=repo):
                self.assertTrue(folder in names or folder.startswith(prefix))
            marian |= {folder} if folder.startswith(prefix) else set()
        self.assertGreater(len(marian), 20)
        # Whole names: a fine-tune of the user or a model of another program stays.
        self.assertEqual(names - {"models--" + repo.replace("/", "--") for repo in repos}, set())
        self.assertIn('for %%N in (%HUB_MODELS%) do if /i "%%~nxM"=="models--%%N"', self.text)
        self.assertIn('findstr /i /b "models--%HUB_PREFIX%"', self.text)
        xtts = re.search(r'"(tts_models/[\w/-]+)"', source)[1]
        self.assertEqual(self._variable("XTTS_MODEL"), xtts.replace("/", "--"))

    def test_models_are_removed_for_all_users_and_for_the_current_one(self):
        self.assertIn(r'call :remove_profile_models "%%~U" "%%~U\AppData\Local\tts"', self.text)
        self.assertIn(r'call :remove_profile_models "%USERPROFILE%" "%LOCALAPPDATA%\tts"', self.text)
        self.assertEqual(self.flat.count("\ncall :remove_moved_models\n"), 2)
        body = self._label_body("remove_moved_models", "exit /b 0")
        for variable in ("XDG_CACHE_HOME", "HF_HOME", "HF_HUB_CACHE", "HUGGINGFACE_HUB_CACHE", "TORCH_HOME",
                         "PYANNOTE_CACHE", "TTS_HOME", "XDG_DATA_HOME"):
            with self.subTest(variable=variable):
                self.assertIn(f"%{variable}%", body)

    def test_the_current_user_mode_needs_no_administrator(self):
        # Elevating, a standard user becomes another account with other keys.
        self.assertIn('if "%IS_ADMIN%"=="0" if /i not "%MODE%"=="uninstall" (', self.text)
        menu = self._label_body("uninst_menu", ":uninst_full")
        stop = menu.index('if "%IS_ADMIN%"=="0" goto uninst_menu')
        self.assertLess(menu.index("goto uninst_user"), stop)
        self.assertLess(stop, menu.index("goto uninst_full"))
        self.assertLess(stop, menu.index("goto uninst_custom"))

    def test_every_removal_step_is_called(self):
        self.assertEqual(self._names("TORCH_MODELS"), ["955717e8-8726e21a.th", "s3fd-619a316812.pth"])
        for label, lines in (
            ("remove_profile_models", (r'call :remove_hub_models "%~1\.cache\huggingface\hub"',
                                       r'call :remove_torch_models "%~1\.cache\torch"',
                                       'call :remove_tts_models "%~2"')),
            ("remove_torch_models", ("in (%TORCH_MODELS%)", r'call :remove_hub_models "%~1\pyannote"')),
            ("remove_hub_models", (r'if exist "%~1\blobs\.huggingface-shared-blobs" call :remove_hub_blobs "%~1"',)),
            ("remove_ffmpeg_path", ("call :remove_ffmpeg_user_path",)),
            ("remove_user_cache_current", ("call :remove_ffmpeg_user_path", 'call :remove_temp_leftovers "%TEMP%"')),
            ("remove_user_caches_all", (r'call :remove_temp_leftovers "%%~U\AppData\Local\Temp"',)),
            ("uninst_user", ("call :remove_user_site_packages",)),
            ("uninst_find_python", ("py -3.11 -c",)),
        ):
            body = self.flat[self.flat.index(f"\n:{label}\n"):]
            body = body[:re.search(r"\n:[a-z]\w*\n", body[1:]).start() + 1]
            for line in lines:
                with self.subTest(label=label, line=line):
                    self.assertIn(line, body)

    def test_incomplete_downloads_are_not_taken_as_present(self):
        clone = self._label_body("step_wav2lip_clone", ":step_wav2lip_repo_done")
        self.assertLess(clone.index('rmdir /S /Q "%WAV2LIP_REPO%"'), clone.index("git clone"))
        self.assertIn("call :wav2lip_model_ok\nif not errorlevel 1 (", self.flat)
        self.assertIn(r'if exist "%FFMPEG_DIR%\ffmpeg.exe" if exist "%FFMPEG_DIR%\ffprobe.exe" (', self.flat)

    def test_the_wav2lip_repo_is_adapted_to_the_installed_librosa(self):
        line = next(line for line in self.lines if "path.write_text(new" in line)
        code = re.search(r'-c "([^"]*)"', line)[1]
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp, "audio.py")
            audio.write_text("return librosa.filters.mel(hp.sample_rate, hp.n_fft, n_mels=hp.num_mels)", "utf-8")
            for _ in range(2):
                subprocess.run([sys.executable, "-c", code, str(audio)], check=True)
                self.assertEqual(audio.read_text("utf-8"), "return librosa.filters.mel("
                                 "sr=hp.sample_rate, n_fft=hp.n_fft, n_mels=hp.num_mels)")

    def test_shared_caches_are_never_deleted_whole(self):
        for line in self.lines:
            if re.search(r"rmdir /S", line, re.I):
                with self.subTest(line=line.strip()):
                    self.assertNotRegex(line, r'(?i)\\(\.cache|huggingface|hub|torch|checkpoints|tts|\.local|bin)"')
                    self.assertNotRegex(line, r'(?i)"%(HF_HOME|HF_HUB_CACHE|TORCH_HOME|TTS_HOME|XDG_\w+)%"')

    def test_a_downloaded_release_in_the_profile_is_not_a_legacy_install(self):
        body = self._label_body("remove_legacy_dir", "exit /b 0")
        self.assertLess(body.index(r'if exist "%~1\VideoTranslatorAI\setup_windows.bat"'),
                        body.index("rmdir /S /Q"))
        self.assertEqual(len(re.findall(r'rmdir /S /Q "[^"]*(?:~U|~1|USERPROFILE%)\\VideoTranslatorAI"', self.text)), 1)

    def test_pipeline_and_torch_install_from_canonical_profiles(self):
        body = self.flat[self.flat.index('\n:step_install_deps\n'):
                         self.flat.index('\n:step_tts_failed\n')]
        self.assertIn('-r "%CORE_REQUIREMENTS%" pyannote.audio sentencepiece sacremoses silero-vad keyring', body)
        self.assertIn('-r "%GPU_REQUIREMENTS%"', body)
        self.assertNotIn('set "PACKAGES=', body)
        self.assertNotIn('"torch==', body)
        # With a version range, --no-deps could pick a torch version that the
        # pinned torchaudio/torchvision cannot use during a forced reinstall.
        self.assertNotIn('--no-deps', body)
        core = (ROOT / 'requirements/core.txt').read_text().splitlines()
        self.assertIn('requests', core)
        self.assertIn('numpy>=2.0,<2.4', core)
        self.assertIn('audioop-lts; python_version >= "3.13"', core)
        self.assertNotRegex(self.text, r"\bav>=|onnxruntime")

    def test_no_folder_named_mpv(self):
        self.assertIsNone(re.search(r'\\mpv(["\\\s]|$)', self.text, re.MULTILINE))

    # -- setup log (install, repair, uninstall) --

    def test_setup_log_survives_the_uninstall(self):
        self.assertIn(r'set "VTAI_SETUP_LOG=%USERPROFILE%\VideoTranslatorAI-setup.log"', self.text)
        for mode in ("INSTALL", "REPAIR", "UNINSTALL"):
            self.assertIn(f'call :log_session "{mode}"', self.text)
        # nothing the uninstaller deletes may contain the log file
        self.assertNotIn(r'del /Q "%USERPROFILE%\VideoTranslatorAI-setup.log"', self.text)

    def test_every_log_call_is_one_safe_quoted_argument(self):
        calls = [line for line in self.lines if "call :logfile" in line]
        self.assertGreater(len(calls), 50)
        for line in calls:
            message = re.search(r'call :logfile "([^"]*)"', line)
            self.assertIsNotNone(message, line)
            self.assertNotRegex(message.group(1), r"[<>|^]", line)

    def test_every_download_hides_the_progress_bar(self):
        # PowerShell 5.1 redraws the bar per chunk: a 416 MB file took minutes.
        lines = self.flat.split("\n")
        downloads = [n for n, line in enumerate(lines) if "Invoke-WebRequest" in line]
        self.assertEqual(len(downloads), 7)
        for n in downloads:
            self.assertIn("$ProgressPreference = 'SilentlyContinue';", lines[n - 1])

    # -- Visual C++ runtime: torch\lib\c10.dll fails with WinError 126 without it --

    def test_the_vc_runtime_comes_before_pytorch_in_install_and_repair(self):
        body = self.flat[self.flat.index("\n:step_install_deps\n"):]
        self.assertLess(body.index("call :step_vc_runtime"), body.index('-r "%GPU_REQUIREMENTS%"'))

    # -- PyTorch: the 2.5 GB CUDA build only where an NVIDIA GPU is found --

    def test_the_cuda_build_is_chosen_only_for_an_nvidia_gpu(self):
        body = self._label_body("detect_torch_build", "exit /b 0")
        self.assertIn("where nvidia-smi", body)
        # the PCI vendor id finds the card even before its driver is installed
        self.assertIn("Get-CimInstance Win32_VideoController", body)
        self.assertIn(r"$_.PNPDeviceID -like 'PCI\VEN_10DE*'", body)
        # the CPU build only once both probes missed
        self.assertLess(body.index("where nvidia-smi"), body.index('set "TORCH_BUILD=cpu"'))
        self.assertLess(body.index("VEN_10DE"), body.index('set "TORCH_BUILD=cpu"'))
        self.assertIn('call :logfile "Step 3/6 PyTorch: no NVIDIA GPU found, CPU build"', body)

    def test_the_cpu_build_skips_every_cuda_install(self):
        body = self.flat[self.flat.index("\n:step_install_deps\n"):self.flat.index("\n:step_tts_failed\n")]
        cuda = [match.start() for match in re.finditer("download.pytorch.org/whl/cu124", body)]
        self.assertEqual(len(cuda), 2)
        # the first install
        skip = body.index('if "%TORCH_BUILD%"=="cpu" goto step_torch_cpu')
        self.assertLess(body.index("call :detect_torch_build"), skip)
        self.assertLess(skip, cuda[0])
        self.assertLess(cuda[0], body.index("goto step_torch_done\n\n:step_torch_cpu\n"))
        cpu = body[body.index("\n:step_torch_cpu\n"):body.index("\n:step_torch_done\n")]
        self.assertIn('-r "%GPU_REQUIREMENTS%"', cpu)  # PyPI's Windows wheels are the CPU build
        self.assertNotIn("--index-url", cpu)
        # the "+cu" check that brings a replaced CUDA build back
        skip = body.index('if "%TORCH_BUILD%"=="cpu" goto step_torch_checked')
        self.assertLess(body.index("\n:step_torch_done\n"), skip)
        self.assertLess(skip, cuda[1])
        self.assertLess(cuda[1], body.index("\n:step_torch_checked\n"))

    # -- per-user packages of Python 3.11 --

    def test_uninstalling_python_also_removes_its_per_user_packages(self):
        # pip without admin rights (the app installs what it misses that way)
        # writes to %APPDATA%\Python\Python311; the Python uninstaller left it,
        # and the next Python 3.11 loaded those packages again.
        self.assertIn(r'set "PY311_USER_SITE=%APPDATA%\Python\Python311"', self.text)
        self.assertEqual(self.text.count("Uninstall Python 3.11 and its per-user packages ? [Y/N]: "), 2)
        body = self._label_body("remove_python", ":remove_git")
        self.assertLess(body.index("Removing leftover folder"), body.index("call :remove_python_user_site"))
        site = self._label_body("remove_python_user_site", "exit /b 0")
        self.assertLess(site.index("call :python311_present"), site.index('rmdir /S /Q "%PY311_USER_SITE%"'))

    def test_the_per_user_packages_stay_while_a_python_311_is_left(self):
        # Every CPython 3.11 of the account shares that folder.
        body = self._label_body("python311_present", "exit /b 1")
        for key in (r"HKCU:\Software\Python\PythonCore\3.11\InstallPath",
                    r"HKLM:\Software\Python\PythonCore\3.11\InstallPath",
                    r"HKLM:\Software\WOW6432Node\Python\PythonCore\3.11\InstallPath"):
            self.assertIn(key, body)
        self.assertIn("(Join-Path $d 'python.exe')", body)
        self.assertIn("'where python 2^>nul'", body)
        self.assertIn("sys.version_info[:2] == (3, 11)", body)

    def test_the_vc_runtime_is_verified_and_run_from_an_admin_only_folder(self):
        body = self._label_body("step_vc_runtime", ":step_vc_runtime_manual")
        self.assertIn(r'set "VC_DIR=%INSTALL_DIR%\_downloads"', body)
        self.assertNotIn("%TEMP%", body)
        self.assertIn("https://aka.ms/vs/17/release/vc_redist.x64.exe", body)
        # the signature is checked before the installer runs
        self.assertLess(body.index("Get-AuthenticodeSignature"), body.index("Start-Process"))
        self.assertIn("-notlike '*O=Microsoft Corporation*'", body)
        for dll in ("msvcp140.dll", "vcruntime140_1.dll"):
            self.assertIn(dll, body)

    def test_the_uninstaller_never_removes_the_shared_vc_runtime(self):
        uninstall = self.flat[self.flat.index("\n:remove_app\n"):]
        self.assertNotIn("vc_redist", uninstall)
        self.assertNotIn("msvcp140", uninstall)

    # -- updater hand-over (docs/superpowers/specs/2026-09-27-windows-updater-design.md) --

    def _mode_repair(self):
        return self.flat[self.flat.index("\n:mode_repair\n"):self.flat.index("\n:mode_uninstall\n")]

    def test_the_handover_flag_is_read_once_and_cleared_before_dispatch(self):
        head = self.flat[:self.flat.index("\n:dispatch\n")]
        self.assertIn('set "VTAI_HANDED_OVER=%VTAI_UPDATE_HANDOFF%"\nset "VTAI_UPDATE_HANDOFF="\n'
                      'set "VTAI_NEW_SETUP="', head)

    def test_the_handover_is_a_top_level_line_without_delayed_expansion(self):
        body = self._mode_repair()
        self.assertIn('set "VTAI_UPDATE_HANDOFF=1"\nsetlocal DisableDelayedExpansion\n'
                      '"%VTAI_NEW_SETUP%" repair', body)
        # reached by goto, never inside parentheses or a called subroutine
        self.assertIn("if defined VTAI_NEW_SETUP goto repair_handover", body)
        self.assertNotIn("call :repair_handover", self.text)
        before = body[:body.index('"%VTAI_NEW_SETUP%" repair')]
        depth = 0
        for line in before.split("\n"):
            code = re.sub(r'"[^"]*"', "", line)
            if not code.strip().startswith("::"):
                depth += code.count("(") - code.count(")")
        self.assertEqual(depth, 0)

    def test_the_update_is_staged_in_program_files_and_handed_over_only_on_10(self):
        self.assertIn(r'set "UPDATE_DIR=%INSTALL_DIR%\_update"', self.text)
        body = self._label_body("update_prepare", ":update_prepare_ready")
        self.assertIn('-m videotranslator.updater download --local "%SCRIPT_DIR%." '
                      '--dest "%UPDATE_DIR%" --log "%VTAI_SETUP_LOG%"', body)
        self.assertIn('if "%UPDATE_RC%"=="10" goto update_prepare_ready', body)
        self.assertNotIn("%TEMP%", body)

    def test_the_installer_is_kept_and_never_copied_onto_itself(self):
        body = self.flat[self.flat.index("\n:step_copy_files\n"):self.flat.index("\n:step_install_deps\n")]
        self.assertIn("os.path.samefile", body)
        self.assertLess(body.index("os.path.samefile"), body.index("Copying script"))
        self.assertIn(r'copy /Y "%SCRIPT_DIR%setup_windows.bat" "%INSTALL_DIR%\setup_windows.bat"', body)

    def test_the_update_entry_runs_elevated_through_cmd(self):
        self.assertIn(r'set "START_MENU_DIR=%ProgramData%\Microsoft\Windows\Start Menu\Programs'
                      r'\Video Translator AI"', self.text)
        self.assertIn("$upd.TargetPath = $env:ComSpec;", self.text)
        self.assertIn("$b[0] -eq 0x4C) { $b[0x15] = $b[0x15] -bor 0x20;", self.text)
        self.assertIn('rmdir /S /Q "%START_MENU_DIR%"', self.text)

    def test_uninstall_never_deletes_the_running_script_early(self):
        body = self._label_body("remove_app", "exit /b 0\n\n:remove_shortcut_public")
        self.assertIn('if /i not "%%~nxF"=="setup_windows.bat" del /F /Q "%%~F"', body)
        # the install folder is never removed recursively: only a plain rmdir,
        # which succeeds when the folder is empty
        self.assertNotIn('rmdir /S /Q "%INSTALL_DIR%"', self.text)
        done = self.flat[self.flat.index("\n:uninst_done\n"):]
        self.assertIn('rmdir "%INSTALL_DIR%" 2>nul', done)


if __name__ == "__main__":
    unittest.main()
