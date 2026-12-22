import re
import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _requirement_lines(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


class RequirementsStaticTests(unittest.TestCase):
    def test_aggregate_requirements_reference_existing_profiles(self):
        lines = _requirement_lines(ROOT / "requirements.txt")
        refs = [line.split(maxsplit=1)[1] for line in lines if line.startswith("-r ")]

        self.assertEqual(
            refs,
            [
                "requirements/core.txt",
                "requirements/optional.txt",
                "requirements/wav2lip.txt",
                "requirements/gpu-cu124.txt",
                "requirements/player.txt",
            ],
        )
        for ref in refs:
            self.assertTrue((ROOT / ref).exists(), ref)

    def test_dev_requirements_match_ci_lightweight_dependencies(self):
        lines = set(_requirement_lines(ROOT / "requirements/dev.txt"))

        self.assertIn("opencv-python-headless<5", lines)
        self.assertIn("numpy>=2.0,<2.4", lines)
        self.assertIn("soundfile", lines)
        # The CI "validate package metadata" step runs pip with
        # --no-build-isolation, so the [build-system] backend must be
        # installed explicitly: Python 3.12+ venvs no longer ship setuptools.
        self.assertIn("setuptools>=69", lines)
        self.assertIn("wheel", lines)

    def test_core_and_optional_profiles_keep_expected_runtime_families(self):
        core = set(_requirement_lines(ROOT / "requirements/core.txt"))
        optional = set(_requirement_lines(ROOT / "requirements/optional.txt"))
        wav2lip = set(_requirement_lines(ROOT / "requirements/wav2lip.txt"))
        gpu = set(_requirement_lines(ROOT / "requirements/gpu-cu124.txt"))

        self.assertIn("faster-whisper", core)
        self.assertIn("requests", core)
        self.assertIn("coqui-tts>=0.27.5", optional)
        self.assertIn("pyannote.audio>=3.1,<4.0", optional)
        self.assertIn("new-basicsr", wav2lip)
        self.assertIn("facexlib", wav2lip)
        self.assertIn("dlib", wav2lip)
        self.assertIn("torch>=2.6.0,<2.8", gpu)
        self.assertIn("torchaudio==2.6.0", gpu)


    def test_edge_tts_floor_is_the_same_in_requirements_and_pyproject(self):
        # Field bug (2026-10-20): edge-tts 7.2.8 gets HTTP 403 from the Edge
        # read-aloud service, 7.3.1 works. The installer runs pip without
        # --upgrade, so only a floor makes a repair or an update replace an
        # old copy: the default TTS (file dub and live voice) depends on it.
        core = set(_requirement_lines(ROOT / "requirements/core.txt"))
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))

        self.assertIn("edge-tts>=7.3.1", core)
        self.assertIn("edge-tts>=7.3.1", project["project"]["dependencies"])

    def test_opencv_stays_below_5_everywhere_it_is_installed(self):
        # OpenCV 5 removed cv2.CascadeClassifier (face_detector.py). facexlib and
        # new-basicsr ask for opencv-python without a ceiling, so every way of
        # installing the lip sync stack needs its own.
        from videotranslator import system_packages, wav2lip_runtime

        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        extras = project["project"]["optional-dependencies"]
        self.assertIn("opencv-python<5", _requirement_lines(ROOT / "requirements/wav2lip.txt"))
        self.assertIn("opencv-python<5", extras["wav2lip"])
        self.assertIn("opencv-python-headless<5", extras["dev"])
        cv2 = next(req for req in wav2lip_runtime.WAV2LIP_BASE_REQUIREMENTS if req.module == "cv2")
        self.assertEqual((cv2.pip_name, cv2.below_major), ("opencv-python<5", 5))
        self.assertIn("requirements/wav2lip.txt", system_packages.CONSTRAINT_PROFILES)
        bat = (ROOT / "setup_windows.bat").read_text(encoding="utf-8")
        self.assertIn('set "WAV2LIP_REQUIREMENTS=%INSTALL_DIR%\\requirements\\wav2lip.txt"', bat)
        line = next(line for line in bat.splitlines()
                    if line.startswith('"%PYTHON_EXE%"') and " facexlib " in line)
        self.assertIn('-c "%WAV2LIP_REQUIREMENTS%" opencv-python ', line)

    def test_diarization_versions_are_the_ones_the_code_adapts_to(self):
        # diarization.py adapts pyannote 3.x to transformers 5 (huggingface_hub 1.x).
        optional = _requirement_lines(ROOT / "requirements/optional.txt")
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        for pin in ("pyannote.audio>=3.1,<4.0", "transformers>=4.40.0,<5.1"):
            with self.subTest(pin=pin):
                self.assertIn(pin, optional)
                self.assertIn(pin, project["project"]["optional-dependencies"]["optional"])

    def test_player_profile_pins_python_mpv_everywhere_the_same(self):
        from videotranslator.libmpv_runtime import PYTHON_MPV_REQUIREMENT

        self.assertEqual(PYTHON_MPV_REQUIREMENT, "mpv>=1.0.6,<2")
        self.assertEqual(_requirement_lines(ROOT / "requirements/player.txt"), [PYTHON_MPV_REQUIREMENT])
        data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["optional-dependencies"]["player"], [PYTHON_MPV_REQUIREMENT])

    def test_no_other_new_requirement_file_or_package(self):
        self.assertEqual(sorted(path.name for path in ROOT.glob("requirements*.txt")),
                         ["requirements.txt"])
        names = sorted(path.relative_to(ROOT).as_posix()
                       for path in (ROOT / "requirements").glob("*.txt"))
        self.assertEqual(names, [
            "requirements/core.txt", "requirements/dev.txt", "requirements/gpu-cu124.txt",
            "requirements/optional.txt", "requirements/player.txt", "requirements/wav2lip.txt",
        ])
        for name in names:
            for line in _requirement_lines(ROOT / name):
                package = re.split(r"[<>=!~;\[\s]", line, maxsplit=1)[0].lower()
                with self.subTest(file=name, line=line):
                    if name == "requirements/core.txt" and package == "av":
                        # A ceiling only: faster-whisper still brings av; PyAV 19
                        # dropped the av.open() argument faster-whisper 1.2.1 passes.
                        self.assertRegex(line, r"^av<\d+$")
                        continue
                    # av and onnxruntime arrive with faster-whisper (spec R8);
                    # python-mpv would install a second mpv.py.
                    self.assertNotIn(package, {"av", "onnxruntime", "python-mpv"})
        dev = {re.split(r"[<>=!~;\[\s]", line, maxsplit=1)[0].lower()
               for line in _requirement_lines(ROOT / "requirements/dev.txt")}
        self.assertNotIn("mpv", dev)  # CI must never import a python-mpv without libmpv

    def test_gitignore_keeps_player_binaries_out_of_git(self):
        lines = {line.strip() for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()}
        for entry in ("mpv-runtime/", "*.dll", "*.7z"):
            self.assertIn(entry, lines)

if __name__ == "__main__":
    unittest.main()
