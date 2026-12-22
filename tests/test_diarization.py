import contextlib
import sys
import types
import unittest
from unittest import mock

from videotranslator import diarization


class AssignSpeakersTests(unittest.TestCase):
    def test_picks_speaker_with_largest_overlap(self):
        segs = [{"start": 0.0, "end": 4.0}, {"start": 4.0, "end": 6.0}]
        diar = [
            {"start": 0.0, "end": 1.0, "speaker": "A"},
            {"start": 1.0, "end": 5.5, "speaker": "B"},
        ]
        out = diarization.assign_speakers(segs, diar)
        self.assertEqual([s["speaker"] for s in out], ["B", "B"])

    def test_no_overlap_leaves_segment_untouched(self):
        segs = [{"start": 10.0, "end": 11.0}]
        out = diarization.assign_speakers(segs, [{"start": 0.0, "end": 1.0, "speaker": "A"}])
        self.assertNotIn("speaker", out[0])

    def test_empty_diarization_returns_input(self):
        segs = [{"start": 0.0, "end": 1.0}]
        self.assertIs(diarization.assign_speakers(segs, []), segs)


class DiarizeAudioTests(unittest.TestCase):
    """The fakes keep the traits of the real libraries that broke diarization:
    pyannote 3.4 passes use_auth_token and returns None when access is denied,
    huggingface_hub 1.x takes only token, and torch 2.6 with lightning 2.6
    refuses to unpickle a class that is not in its safe globals."""

    def setUp(self):
        self.granted = {diarization.DIARIZATION_MODEL, "pyannote/segmentation-3.0"}
        self.downloads = []
        self.hub_error = None
        self.safe = []
        turn = types.SimpleNamespace(start=0.5, end=2.0)
        result = mock.Mock()
        result.itertracks.return_value = [(turn, None, "SPEAKER_00")]
        self.pipeline = mock.Mock(return_value=result)
        self.modules = self._fake_modules()
        for patcher in (mock.patch.dict(sys.modules, self.modules), mock.patch("builtins.print")):
            patcher.start()
            self.addCleanup(patcher.stop)

    def _fake_modules(self):
        names = ("torch", "huggingface_hub", "huggingface_hub.utils", "pyannote", "pyannote.audio",
                 "pyannote.audio.core", "pyannote.audio.core.model",
                 "pyannote.audio.core.pipeline", "pyannote.audio.core.task")
        mods = {name: types.ModuleType(name) for name in names}
        for name, module in mods.items():
            parent, _, child = name.rpartition(".")
            if parent:
                setattr(mods[parent], child, module)
        torch, hub, task = mods["torch"], mods["huggingface_hub"], mods["pyannote.audio.core.task"]
        model, pipeline = mods["pyannote.audio.core.model"], mods["pyannote.audio.core.pipeline"]

        class RepositoryNotFoundError(Exception):
            pass

        def hf_hub_download(repo_id, filename, *, repo_type=None, cache_dir=None, token=None):
            self.downloads.append((repo_id, token))
            if self.hub_error is not None:
                raise self.hub_error
            if repo_id not in self.granted:
                raise RepositoryNotFoundError(repo_id)
            return filename

        @contextlib.contextmanager
        def safe_globals(classes):
            self.safe = list(classes)
            try:
                yield
            finally:
                self.safe = []

        torch.cuda = types.SimpleNamespace(is_available=lambda: False, empty_cache=lambda: None)
        torch.torch_version = types.SimpleNamespace(TorchVersion=type("TorchVersion", (str,), {}))
        torch.serialization = types.SimpleNamespace(safe_globals=safe_globals)
        hub.hf_hub_download = hf_hub_download
        hub.utils.RepositoryNotFoundError = RepositoryNotFoundError
        for name in ("Problem", "Resolution", "Specifications"):
            setattr(task, name, type(name, (), {}))
        in_checkpoint = {torch.torch_version.TorchVersion, task.Problem, task.Resolution,
                         task.Specifications}

        def download(module, repo_id, filename, use_auth_token):
            try:
                return module.hf_hub_download(repo_id, filename, repo_type="model", cache_dir="c",
                                              use_auth_token=use_auth_token)
            except RepositoryNotFoundError:
                return None

        class Pipeline:
            @classmethod
            def from_pretrained(cls, checkpoint_path, use_auth_token=None):
                if download(pipeline, checkpoint_path, "config.yaml", use_auth_token) is None:
                    return None
                weights = download(model, "pyannote/segmentation-3.0", "pytorch_model.bin",
                                   use_auth_token)
                if weights is None:
                    raise AttributeError("'NoneType' object has no attribute 'eval'")
                if not in_checkpoint <= set(self.safe):
                    raise RuntimeError("Weights only load failed")
                return self.pipeline

        model.hf_hub_download = pipeline.hf_hub_download = hf_hub_download
        mods["pyannote.audio"].Pipeline = Pipeline
        return mods

    def test_returns_turns_from_pipeline(self):
        segs = diarization.diarize_audio("vocals.wav", "hf_x")
        self.assertEqual(segs, [{"start": 0.5, "end": 2.0, "speaker": "SPEAKER_00"}])
        self.assertEqual(self.downloads, [(diarization.DIARIZATION_MODEL, "hf_x"),
                                          ("pyannote/segmentation-3.0", "hf_x")])
        self.pipeline.assert_called_once_with("vocals.wav")

    def test_the_libraries_are_left_as_they_were(self):
        original = self.modules["huggingface_hub"].hf_hub_download
        diarization.diarize_audio("vocals.wav", "hf_x")
        self.granted.clear()
        with self.assertRaises(RuntimeError):
            diarization.diarize_audio("vocals.wav", "hf_x")
        for name in ("pyannote.audio.core.model", "pyannote.audio.core.pipeline"):
            self.assertIs(self.modules[name].hf_hub_download, original)
        self.assertEqual(self.safe, [])

    def test_denied_access_names_the_repository_to_accept(self):
        # The two repositories are gated separately: accepting only one is common.
        for repo_id in (diarization.DIARIZATION_MODEL, "pyannote/segmentation-3.0"):
            with self.subTest(repo=repo_id):
                self.granted = {diarization.DIARIZATION_MODEL, "pyannote/segmentation-3.0"} - {repo_id}
                with self.assertRaises(RuntimeError) as caught:
                    diarization.diarize_audio("vocals.wav", "bad")
                self.assertIn(f"https://huggingface.co/{repo_id} ", str(caught.exception))
                self.assertIn("token", str(caught.exception))

    def test_a_token_without_the_permission_is_not_a_connection_problem(self):
        # huggingface_hub 1.x hides this 403 behind LocalEntryNotFoundError.
        refused = Exception("403 Forbidden: enable access to public gated repositories")
        refused.response = types.SimpleNamespace(status_code=403)
        self.hub_error = FileNotFoundError("Please check your connection")
        self.hub_error.__cause__ = refused
        with self.assertRaisesRegex(RuntimeError, "fine-grained"):
            diarization.diarize_audio("vocals.wav", "hf_x")

    def test_a_real_connection_problem_keeps_its_own_error(self):
        self.hub_error = FileNotFoundError("Please check your connection")
        with self.assertRaisesRegex(FileNotFoundError, "check your connection"):
            diarization.diarize_audio("vocals.wav", "hf_x")

    def test_a_none_pipeline_is_reported_as_denied_access(self):
        self.pipeline = None
        with self.assertRaisesRegex(RuntimeError, "accept the model terms"):
            diarization.diarize_audio("vocals.wav", "hf_x")


if __name__ == "__main__":
    unittest.main()
