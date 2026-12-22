"""uninstall_linux.sh on a fake home: what goes, what stays, and nothing outside.

Every run gets its own HOME, TMPDIR and PATH, a stub Python environment (real
interpreter, fake packages, a pip and a keyring that only record) and stub
system tools, so that nothing of the real machine can be read or removed.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "uninstall_linux.sh"
XTTS = "tts_models--multilingual--multi-dataset--xtts_v2"
HASHES = {"whisper": "a1" + "0" * 62, "common": "b2" + "0" * 62, "other": "c3" + "0" * 62}

PIP_STUB = '''
import os, shutil, sys
from pathlib import Path
site = Path(__file__).resolve().parents[1]
if sys.argv[1] == "--version":
    sys.exit(0)
with open(os.environ["STUB_LOG"], "a", encoding="utf-8") as log:
    log.write(os.environ.get("PIP_BREAK_SYSTEM_PACKAGES", "") + " " + " ".join(sys.argv[1:]) + "\\n")
for name in sys.argv[3:]:
    for info in site.glob("*.dist-info"):
        if ("Name: " + name + "\\n") in (info / "METADATA").read_text().lower().replace("name:", "Name:"):
            shutil.rmtree(info)
            break
'''
KEYRING_STUB = '''
import json, os
path = os.environ["STUB_KEYS"]
def _load():
    return json.load(open(path, encoding="utf-8"))
def get_password(service, user):
    return _load().get(service + "/" + user)
def delete_password(service, user):
    data = _load()
    del data[service + "/" + user]
    json.dump(data, open(path, "w", encoding="utf-8"))
'''


@unittest.skipUnless(os.name == "posix" and shutil.which("bash"), "needs bash on a POSIX system")
class UninstallLinuxTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="vtai test ")
        self.addCleanup(tmp.cleanup)
        # A space and an accent in every path.
        self.base = Path(os.path.realpath(tmp.name)) / "Casa di José"
        self.home = self.base / "home"
        self.temp = self.base / "tmp dir"
        self.bin = self.base / "bin"
        self.log = self.base / "pip.log"
        self.keys = self.base / "keys.json"
        for folder in (self.home, self.temp, self.bin):
            folder.mkdir(parents=True)
        for tool in ("bash", "sh", "awk", "basename", "cat", "cmp", "cut", "dirname", "du", "env", "find", "grep", "id",
                     "readlink", "rm", "rmdir", "sed", "sort", "tr", "uname"):
            os.symlink(shutil.which(tool), self.bin / tool)
        # Where rm is a wrapper that calls the next rm on PATH, that one must be there.
        self.path = f"{self.bin}{os.pathsep}{self.base / 'system'}"
        (self.base / "system").mkdir()
        os.symlink(shutil.which("rm", path=os.defpath) or shutil.which("rm"), self.base / "system" / "rm")
        self.site = self.base / "venv" / "lib" / "site-packages"
        self.python = self.base / "venv" / "bin" / "python"
        self._make_python()

    # -- fixtures --

    def write(self, path, data="x" * 2000):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
        return path

    def package(self, name, requires=(), installer="pip", requested=False):
        info = self.site / f"{name.replace('-', '_')}-1.0.dist-info"
        lines = ["Metadata-Version: 2.1", f"Name: {name}", "Version: 1.0"]
        self.write(info / "METADATA", "\n".join(lines + [f"Requires-Dist: {r}" for r in requires]) + "\n")
        self.write(info / "INSTALLER", installer + "\n")
        if installer == "pip":
            self.write(info / "RECORD", "")
        if requested:
            self.write(info / "REQUESTED", "")
        return info

    def _make_python(self):
        """A "python" that sees only the stub site-packages."""
        self.write(self.site / "pip" / "__init__.py", "")
        self.write(self.site / "pip" / "__main__.py", PIP_STUB)
        self.write(self.site / "keyring.py", KEYRING_STUB)
        self.write(self.python, f'#!/bin/sh\nPYTHONPATH="{self.site}" exec "{sys.executable}" -S "$@"\n')
        self.python.chmod(0o755)
        self.keys.write_text(json.dumps({"VideoTranslatorAI/hf_token": "a", "Other/hf_token": "b"}), encoding="utf-8")

    def hub(self, root, model, links=()):
        """A model folder of the Hugging Face cache; ``links`` are files in the common blobs."""
        root = Path(root)
        snapshot = self.write(root / model / "blobs" / "small").parent.parent / "snapshots" / "rev"
        snapshot.mkdir(parents=True)
        os.symlink("../../blobs/small", snapshot / "config.json")
        self.write(root / ".locks" / model / "small.lock", "")
        for digest in links:
            self.write(root / "blobs" / ".huggingface-shared-blobs", "1\n")
            for suffix in ("", ".lock", ".refs"):
                self.write(root / "blobs" / digest[:2] / (digest + suffix))
            os.symlink(f"../../blobs/{digest[:2]}/{digest}", root / model / "blobs" / digest)
        return root / model

    def populate(self):
        """The files of the app (returned first) and those of other programs."""
        home, hub = self.home, self.home / ".cache/huggingface/hub"
        data = home / ".local/share"
        mine = [
            self.write(home / ".config/videotranslatorai/config.json", "{}"),
            self.write(home / ".config/videotranslatorai/logs/videotranslator.log"),
            self.write(home / ".videotranslatorai_config.json", "{}"),
            self.write(data / "VideoTranslatorAI/bin/deno"),
            self.write(data / "VideoTranslatorAI/ollama/bin/ollama"),
            self.write(data / "fonts/VideoTranslatorAI/VT323-Regular.ttf"),
            self.write(data / "wav2lip/Wav2Lip/inference.py"),
            self.write(data / "wav2lip/wav2lip_gan.pth"),
            self.write(data / "tts" / XTTS / "model.pth"),
            self.write(home / ".cache/wav2lip/temp/result.avi"),
            self.write(home / ".cache/torch/hub/checkpoints/s3fd-619a316812.pth"),
            self.write(home / ".cache/torch/hub/checkpoints/955717e8-8726e21a.th"),
            self.hub(home / ".cache/torch/pyannote", "models--pyannote--segmentation-3.0"),
            self.hub(hub, "models--Systran--faster-whisper-small", [HASHES["whisper"], HASHES["common"]]),
            self.hub(hub, "models--Helsinki-NLP--opus-mt-en-it"),
            self.hub(hub, "models--Helsinki-NLP--opus-tatoeba-en-ja"),
            self.hub(hub, "models--adefossez--HTDemucs"),
            self.hub(hub, "models--tts-hub--XTTS-v2"),
            hub / "blobs" / HASHES["whisper"][:2],
            hub / ".locks/models--adefossez--HTDemucs",
            self.write(self.temp / "VideoTranslatorAI/live/session-1/a.wav"),
            self.write(self.temp / "VideoTranslatorAI/amber.glsl"),
            self.write(self.temp / "VideoTranslatorAI/vtai_voice_preview_1.mp3"),
            self.write(self.temp / "VideoTranslatorAI-ab12_xyz/live/a.wav"),
            self.write(self.temp / "vidtrans_abc/x.wav"),
            self.write(self.temp / "ollama-serve-1.log"),
        ]
        others = [
            self.hub(hub, "models--openai--whisper-large-v3", [HASHES["common"], HASHES["other"]]),
            self.hub(hub, "models--meta-llama--Llama-3"),
            self.write(hub / "datasets--faster-whisper--x/blobs/a"),
            hub / "blobs" / HASHES["common"][:2] / HASHES["common"],
            hub / "blobs" / HASHES["common"][:2] / (HASHES["common"] + ".refs"),
            hub / "blobs" / HASHES["other"][:2] / HASHES["other"],
            hub / ".locks/models--meta-llama--Llama-3/small.lock",
            self.write(home / ".cache/huggingface/token", "secret"),
            self.write(home / ".cache/torch/hub/checkpoints/resnet50.pth"),
            self.write(data / "tts/tts_models--it--mai_female--vits/model.pth"),
            self.write(data / "fonts/Other.ttf"),
            self.write(home / ".ollama/models/blobs/sha256-1"),
            self.write(home / "Videos/VideoTranslatorAI/film.mp4"),
            self.write(home / "Videos/film.srt"),
            self.write(self.temp / "other.log"),
            self.write(self.temp / "yt_abc.mp4"),
            # Models of other programs that look like those of the app
            self.hub(hub, "models--me--my-faster-whisper-finetune"),
            self.hub(hub, "models--pyannote--embedding"),
            self.hub(hub, "models--other-coqui--XTTS-german"),
            # What the user keeps in the temporary folder under the name of the app
            self.write(self.temp / "VideoTranslatorAI-v2.1.6.zip"),
            self.write(self.temp / "VideoTranslatorAI-videos/film.mp4"),
            self.write(self.temp / "VideoTranslatorAI-progetti/live/film.mp4"),
            self.write(self.temp / "VideoTranslatorAI-work/repo/video_translator_gui.py"),
        ]
        (self.temp / "VideoTranslatorAI-ab12_xyz").chmod(0o700)
        (self.temp / "VideoTranslatorAI-progetti").chmod(0o755)
        for path in mine + others:
            self.assertTrue(path.exists(), path)
        return mine, others

    def run_script(self, *args, answers="", python=True, env=None, home=None):
        environ = {"PATH": self.path, "HOME": str(home or self.home), "TMPDIR": str(self.temp),
                   "STUB_LOG": str(self.log), "STUB_KEYS": str(self.keys), "LANG": "C.UTF-8", **(env or {})}
        if python:
            args += ("--python", str(self.python))
        return subprocess.run([str(self.bin / "bash"), str(SCRIPT), *args], input=answers, env=environ, cwd=self.base,
                              capture_output=True, text=True, encoding="utf-8", timeout=120)

    def tree(self):
        return {str(path.relative_to(self.base)): path.is_file() and path.lstat().st_mtime_ns
                for path in self.base.rglob("*") if "__pycache__" not in path.parts}

    # -- what is removed --

    def test_dry_run_lists_everything_and_deletes_nothing(self):
        mine, others = self.populate()
        self.package("faster-whisper")
        before = self.tree()
        for args in (("--dry-run",), ("--dry-run", "--yes")):
            run = self.run_script(*args)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertEqual(run.stderr, "")
        self.assertEqual({k: v for k, v in self.tree().items() if k in before}, before)
        self.assertFalse(self.log.exists())
        for text in ("config.json", "models--Systran--faster-whisper-small", XTTS, "s3fd-619a316812.pth",
                     "VideoTranslatorAI/ollama", "hf_token", "faster-whisper 1.0", " KB  "):
            self.assertIn(text, run.stdout)
        for text in ("openai--whisper", "Llama", "resnet50", "mai_female", "film", "token\n  "):
            self.assertNotIn(text, run.stdout)

    def test_yes_removes_the_files_of_the_app_and_only_those(self):
        mine, others = self.populate()
        run = self.run_script("--yes")
        self.assertEqual((run.returncode, run.stderr), (0, ""), run.stdout)
        self.assertEqual([str(p) for p in mine if p.exists() or p.is_symlink()], [])
        self.assertEqual([str(p) for p in others if not p.exists()], [])
        for name in (".config/videotranslatorai", ".local/share/VideoTranslatorAI", ".local/share/wav2lip",
                     ".local/share/fonts/VideoTranslatorAI", ".cache/torch/pyannote"):
            self.assertFalse((self.home / name).exists(), name)
        for name in ("VideoTranslatorAI", "VideoTranslatorAI-ab12_xyz"):
            self.assertFalse((self.temp / name).exists(), name)
        self.assertEqual(json.loads(self.keys.read_text(encoding="utf-8")), {"Other/hf_token": "b"})
        again = self.run_script("--yes")
        self.assertIn("Nothing of the app was found", again.stdout)

    def test_each_group_is_asked_and_the_default_is_no(self):
        mine, others = self.populate()
        before = self.tree()
        run = self.run_script(answers="")               # no terminal, no answer
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual({k: v for k, v in self.tree().items() if k in before}, before)
        # keys no, settings yes, models no, runtimes no, Ollama yes, its models no
        run = self.run_script(answers="n\ny\n\nn\ny\nn\n")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        gone = {str(p.relative_to(self.home)) for p in mine if not p.exists()}
        self.assertEqual(gone, {".config/videotranslatorai/config.json", ".videotranslatorai_config.json",
                                ".config/videotranslatorai/logs/videotranslator.log",
                                ".local/share/VideoTranslatorAI/ollama/bin/ollama"})
        self.assertIn("hf_token", self.keys.read_text(encoding="utf-8"))
        self.assertTrue((self.home / ".ollama/models/blobs/sha256-1").exists())

    def test_the_models_of_ollama_go_only_with_their_own_answer(self):
        self.write(self.home / ".local/share/VideoTranslatorAI/ollama/bin/ollama")
        models = self.write(self.home / ".ollama/models/blobs/sha256-1")
        key = self.write(self.home / ".ollama/id_ed25519")
        self.run_script(answers="n\ny\ny\n")
        self.assertFalse(models.exists())
        self.assertTrue(key.exists())

    def test_folders_moved_by_environment_variables(self):
        moved = self.base / "altro disco"
        env, mine = {}, []
        for variable, sub in (("HF_HOME", "hub"), ("HF_HUB_CACHE", ""), ("HUGGINGFACE_HUB_CACHE", ""),
                              ("TRANSFORMERS_CACHE", "")):
            env[variable] = str(moved / variable)
            mine.append(self.hub(moved / variable / sub, "models--Helsinki-NLP--opus-mt-en-it"))
        env["PYANNOTE_CACHE"] = str(moved / "py")
        mine.append(self.hub(moved / "py", "models--pyannote--segmentation-3.0"))
        env["TORCH_HOME"] = str(moved / "torch")
        mine.append(self.write(moved / "torch/hub/checkpoints/s3fd-619a316812.pth"))
        env["TTS_HOME"] = str(moved / "voci")
        mine.append(self.write(moved / "voci/tts" / XTTS / "model.pth"))
        env["XDG_CONFIG_HOME"] = str(moved / "conf")
        mine.append(self.write(moved / "conf/videotranslatorai/config.json", "{}"))
        env["XDG_DATA_HOME"] = str(moved / "data")
        mine += [self.write(moved / "data/VideoTranslatorAI/bin/deno"),
                 self.write(moved / "data/wav2lip/wav2lip_gan.pth"),
                 self.write(moved / "data/tts" / XTTS / "model.pth")]
        env["XDG_CACHE_HOME"] = str(moved / "cache")
        mine += [self.hub(moved / "cache/huggingface/hub", "models--adefossez--HTDemucs"),
                 self.write(moved / "cache/torch/hub/checkpoints/955717e8-8726e21a.th"),
                 self.write(moved / "cache/wav2lip/temp/a.avi")]
        other = self.write(moved / "torch/hub/checkpoints/other.pth")
        run = self.run_script("--yes", env=env)
        self.assertEqual((run.returncode, run.stderr), (0, ""), run.stdout)
        self.assertEqual([str(p) for p in mine if p.exists()], [])
        self.assertTrue(other.exists())

    # -- what must never happen --

    def test_links_are_not_followed(self):
        outside = self.base / "outside"
        kept = [self.write(outside / "ollama/data"), self.write(outside / "logs/a"),
                self.write(outside / "cache/huggingface/hub/models--adefossez--HTDemucs/x"),
                self.write(outside / "model/x")]
        (self.home / ".local/share/VideoTranslatorAI").mkdir(parents=True)
        (self.home / ".config/videotranslatorai").mkdir(parents=True)
        os.symlink(outside / "ollama", self.home / ".local/share/VideoTranslatorAI/ollama")
        os.symlink(outside / "logs", self.home / ".config/videotranslatorai/logs")
        os.symlink(outside / "cache", self.home / ".cache")
        run = self.run_script("--yes")
        self.assertEqual((run.returncode, run.stderr), (0, ""), run.stdout)
        self.assertEqual([str(p) for p in kept if not p.exists()], [])
        self.assertIn(f"{self.home / '.cache'} is a link to {outside / 'cache'}", run.stdout)
        self.assertEqual(run.stdout.count("is a link to"), 3)

    def test_a_home_that_is_itself_a_link_works(self):
        mine, others = self.populate()
        link = self.base / "home link"
        os.symlink(self.home, link)
        self.assertEqual(self.run_script("--yes", home=link).returncode, 0)
        self.assertEqual([str(p) for p in mine if p.exists()], [])
        self.assertEqual([str(p) for p in others if not p.exists()], [])

    def test_the_output_folder_survives_inside_a_folder_of_the_app(self):
        # In the temporary folder: not even on a second run, without settings.
        clip = self.write(self.temp / "VideoTranslatorAI/film.mp4")
        output = self.home / ".local/share/wav2lip/Wav2Lip/results"
        film = self.write(output / "film.mp4")
        config = {"output_dir": str(output)}
        self.write(self.home / ".config/videotranslatorai/config.json", json.dumps(config))     # \\u00e9 inside
        run = self.run_script("--yes")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertTrue(film.exists())
        self.assertIn("holds the output folder", run.stdout)
        self.assertFalse((self.home / ".config/videotranslatorai").exists())
        self.run_script("--yes", python=False)
        self.assertTrue(clip.exists())

    def test_a_copy_of_the_program_in_the_data_folder_survives(self):
        source = self.write(self.home / ".local/share/VideoTranslatorAI/video_translator_gui.py")
        self.write(self.home / ".local/share/VideoTranslatorAI/bin/deno")
        clone = self.write(self.temp / "vidtrans_src/video_translator_gui.py")
        run = self.run_script("--yes")
        self.assertEqual(run.returncode, 0)
        self.assertTrue(source.exists())
        self.assertTrue(clone.exists())
        self.assertIn("is a copy of the program", run.stdout)

    def test_sudo_is_refused(self):
        if os.getuid():
            (self.bin / "id").unlink()
            self.write(self.bin / "id", "#!/bin/sh\necho 0\n").chmod(0o755)
        mine, _ = self.populate()
        run = self.run_script("--yes", env={"SUDO_USER": "someone"})
        self.assertEqual(run.returncode, 2, run.stdout)
        self.assertIn("without sudo", run.stderr)
        self.assertEqual([p for p in mine if not p.exists()], [])

    def test_failures_are_reported(self):
        deno = self.write(self.home / ".local/share/VideoTranslatorAI/bin/deno")
        for folder in (self.bin, self.base / "system"):
            (folder / "rm").unlink()
            self.write(folder / "rm", "#!/bin/sh\nexit 1\n").chmod(0o755)
        run = self.run_script("--yes")
        self.assertEqual(run.returncode, 1, run.stdout)
        self.assertIn(f"Could not remove {deno}", run.stdout)
        self.assertNotRegex(run.stdout, r"temporary files\? yes\n.*\n  Removed\.")

    def test_without_pip_the_packages_are_named_and_stay(self):
        info = self.package("faster-whisper")
        shutil.rmtree(self.site / "pip")
        run = self.run_script("--yes")
        self.assertEqual(run.returncode, 1, run.stdout)
        self.assertIn("pip is missing in this Python", run.stdout)
        self.assertTrue(info.exists())

    def test_an_interrupted_run_can_be_finished(self):
        # The shared file went first: the links of the model still lead to it.
        hub = self.home / ".cache/huggingface/hub"
        model = self.hub(hub, "models--Systran--faster-whisper-small", [HASHES["whisper"], HASHES["other"]])
        shared = hub / "blobs" / HASHES["other"][:2] / HASHES["other"]
        (hub / "blobs" / HASHES["whisper"][:2] / HASHES["whisper"]).unlink()
        self.assertEqual(self.run_script("--yes").returncode, 0)
        self.assertFalse(shared.exists())
        self.assertFalse(model.exists())
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertLess(text.index('add models "$base" "$rel/blobs/'), text.index('add models "$base" "$rel/$name"'))

    def test_packages_left_halfway_go_on_the_next_run(self):
        # Without --python: only faster-whisper says which Python is of the app.
        os.symlink(self.python, self.bin / "python3")
        packages = [self.package(name) for name in ("demucs", "faster-whisper", "torch", "transformers", "triton")]
        broken = PIP_STUB.replace("for name in sys.argv[3:]:\n", "for name in sys.argv[3:]:\n    if name == 'torch':\n"
                                  "        sys.exit(2)\n")
        self.write(self.site / "pip/__main__.py", broken)
        run = self.run_script("--yes", python=False)
        self.assertEqual(run.returncode, 1, run.stdout)
        self.assertIn("Still there: faster-whisper torch", run.stdout)
        self.write(self.site / "pip/__main__.py", PIP_STUB)
        run = self.run_script("--yes", python=False)
        self.assertEqual(run.returncode, 0, run.stdout)
        self.assertEqual([p.name for p in packages if p.exists()], [])

    def test_ctrl_c_during_pip_stops_the_script(self):
        self.package("faster-whisper")
        # As real pip does: the signal becomes an ordinary error.
        self.write(self.site / "pip/__main__.py", "import os, signal, sys\nif sys.argv[1] == '--version': sys.exit(0)\n"
                   "open(os.environ['STUB_LOG'], 'a').write('call\\n')\nsignal.signal(signal.SIGINT, signal.SIG_IGN)\n"
                   "os.killpg(0, signal.SIGINT)\nsys.exit(1)\n")
        env = {"PATH": self.path, "HOME": str(self.home), "TMPDIR": str(self.temp), "STUB_LOG": str(self.log),
               "STUB_KEYS": str(self.keys), "LANG": "C.UTF-8"}
        run = subprocess.run([str(self.bin / "bash"), str(SCRIPT), "--yes", "--python", str(self.python)], env=env,
                             cwd=self.base, capture_output=True, text=True, timeout=60, start_new_session=True,
                             stdin=subprocess.DEVNULL)
        self.assertEqual(run.returncode, 130, run.stdout + run.stderr)
        self.assertEqual(self.log.read_text(), "call\n")

    def test_empty_root_and_relative_paths_are_refused(self):
        for home in ("", "/", "//", "relative", str(self.base / "missing")):
            with self.subTest(home=home):
                run = self.run_script("--yes", env={"HOME": home})
                self.assertEqual(run.returncode, 2, run.stdout)
                self.assertIn("HOME", run.stderr)
        run = self.run_script("--dry-run", env={"XDG_CACHE_HOME": "/", "HF_HOME": "", "TORCH_HOME": "torch"})
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("Refused: XDG_CACHE_HOME is the root folder", run.stdout)
        self.assertIn("TORCH_HOME is not an absolute path", run.stdout)
        self.assertEqual(self.run_script("--delete-all").returncode, 2)
        self.assertEqual(self.run_script("--yes", "--python", str(self.base / "no"), python=False).returncode, 2)

    def test_it_never_runs_sudo(self):
        text = SCRIPT.read_text(encoding="utf-8")
        for line in text.splitlines():
            code = line.split("#")[0]
            if "sudo " in code:
                with self.subTest(line=line.strip()):
                    self.assertRegex(code, r'command="sudo |echo ".*sudo ')
        self.assertNotRegex(text, r"(?m)^\s*(sudo|eval|\$command)\b")
        for line in re.findall(r"rm -rf .*", text):
            self.assertTrue(line.startswith('rm -rf -- "$RESOLVED"') or "echo" in text[:text.index(line)].splitlines()[-1],
                            line)

    # -- Python packages --

    def test_packages_present_go_and_shared_or_system_ones_stay(self):
        gone = [self.package("faster-whisper"), self.package("torch", ["nvidia-cublas-cu12", "triton==3"]),
                self.package("yt-dlp"), self.package("nvidia-cublas-cu12"), self.package("videotranslatorai")]
        gone[2].rename(gone[2].with_name("yt_dlp-0.9.dist-info"))
        gone += [self.package("yt-dlp")]                            # a second copy, as in the user folder
        kept = [self.package("numpy"), self.package("requests"), self.package("cupy", ["nvidia-cufft-cu12"]),
                self.package("nvidia-cufft-cu12"), self.package("triton", requested=True),
                self.package("nvidia-ml-py", requested=True), self.package("keyring", installer="debian"),
                self.package("tensorflow", ['nvidia-nccl-cu12<3; extra == "and-cuda"']), self.package("nvidia-nccl-cu12")]
        weights = self.write(self.site / "facexlib/weights/detection.pth")
        gone += [self.package("facexlib"), weights]
        run = self.run_script("--yes")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual([p.name for p in gone if p.exists()], [])
        self.assertEqual([p.name for p in kept if not p.exists()], [])
        self.assertFalse((self.site / "facexlib").exists())
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), [
            "1 uninstall -y nvidia-cublas-cu12 facexlib videotranslatorai yt-dlp torch",
            "1 uninstall -y yt-dlp", "1 uninstall -y faster-whisper"])
        self.assertIn("Other programs that use this Python would lose them too", run.stdout)
        self.assertIn("Left: keyring in", run.stdout)

    def test_without_python_the_files_still_go(self):
        mine, others = self.populate()
        run = self.run_script("--yes", python=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("No Python found", run.stdout)
        self.assertEqual([str(p) for p in mine if p.exists()], [])
        self.assertEqual([str(p) for p in others if not p.exists()], [])

    def test_default_python_is_the_one_with_the_packages(self):
        # python3 too new for PyTorch: the app restarted in python3.13.
        self.write(self.bin / "python3", f'#!/bin/sh\nexec "{sys.executable}" -S "$@"\n').chmod(0o755)
        os.symlink(self.python, self.bin / "python3.13")
        self.assertIn("Nothing of the app", self.run_script(python=False, env={"STUB_KEYS": "/dev/null"}).stdout)
        self.package("faster-whisper")
        run = self.run_script("--dry-run", python=False)
        self.assertIn(f"Python packages in {self.bin}/python3.13:", run.stdout)

    def test_the_packages_of_another_project_stay(self):
        # The app ran in a virtual environment, or was already removed: the
        # PyTorch of the default python3 is of somebody else.
        os.symlink(self.python, self.bin / "python3")
        kept = [self.package("torch"), self.package("opencv-python"), self.package("yt-dlp")]
        run = self.run_script("--yes", python=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual([p.name for p in kept if not p.exists()], [])
        self.assertFalse(self.log.exists())
        self.assertIn(f"The packages of the app are not in {self.bin}/python3", run.stdout)
        self.assertNotIn("hf_token", self.keys.read_text(encoding="utf-8").replace("Other/hf_token", ""))
        run = self.run_script("--yes")                  # named by the user: a partial install
        self.assertEqual([p.name for p in kept if p.exists()], [])

    def test_a_package_of_the_system_with_a_file_list_stays(self):
        info = self.package("yt-dlp", installer="rpm")
        self.write(info / "RECORD", "")
        self.run_script("--yes")
        self.assertTrue(info.exists())

    # -- macOS --

    def test_macos_folders(self):
        (self.bin / "uname").unlink()
        self.write(self.bin / "uname", "#!/bin/sh\necho Darwin\n").chmod(0o755)
        data = self.home / "Library/Application Support/VideoTranslatorAI"
        font = self.home / "Library/Fonts/VT323-Regular.ttf"
        font.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "assets/fonts/VT323-Regular.ttf", font)
        mine = [self.write(data / "config.json", "{}"), self.write(data / "logs/a.log"), self.write(data / "bin/deno"),
                self.write(data / "wav2lip/wav2lip_gan.pth"), font,
                self.write(self.home / "Library/Caches/VideoTranslatorAI/wav2lip-work/a"),
                self.write(self.home / "Library/Application Support/tts" / XTTS / "model.pth"),
                self.hub(self.home / ".cache/huggingface/hub", "models--adefossez--HTDemucs")]
        other = self.write(self.home / "Library/Fonts/PixelifySans.ttf", "another version")
        run = self.run_script("--yes")
        self.assertEqual((run.returncode, run.stderr), (0, ""), run.stdout)
        self.assertEqual([str(p) for p in mine if p.exists()], [])
        self.assertFalse(data.exists())
        self.assertTrue(other.exists())

    # -- the lists --

    def _list(self, name):
        return re.search(rf'^{name}="([^"]*)"', SCRIPT.read_text(encoding="utf-8"), re.M)[1].split()

    def test_the_lists_are_those_of_the_windows_uninstaller(self):
        bat = (ROOT / "setup_windows.bat").read_text(encoding="utf-8")

        def words(name):
            value = re.search(rf'^set "{name}=(.*)"', bat, re.M)[1]
            return re.sub(r"%(\w+)%", lambda ref: " ".join(words(ref[1])), value).split()

        self.assertEqual(set(self._list("PACKAGES")), set(words("PKG_ALL")) | {"videotranslatorai"})
        for mine, theirs in (("SHARED_PACKAGES", "PKG_SHARED"), ("HUB_MODELS", "HUB_MODELS"), ("HUB_PREFIX", "HUB_PREFIX"),
                             ("TORCH_MODELS", "TORCH_MODELS"), ("XTTS_MODEL", "XTTS_MODEL")):
            self.assertEqual(self._list(mine), words(theirs), mine)

    def test_the_script_is_in_the_release_and_parses(self):
        self.assertIn("include uninstall_linux.sh", (ROOT / "MANIFEST.in").read_text(encoding="utf-8").splitlines())
        self.assertNotIn(b"\r", SCRIPT.read_bytes())
        self.assertEqual(subprocess.run(["bash", "-n", str(SCRIPT)], timeout=30).returncode, 0)


if __name__ == "__main__":
    unittest.main()
