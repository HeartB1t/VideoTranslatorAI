import io
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from videotranslator import voicebox_engine as vb


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _FakeVoicebox:
    """In-memory stand-in for the Voicebox REST API."""

    def __init__(self, *, down=False, fail_generate=False, model_cached=True,
                 polls_until_ready=1, no_model_api=False):
        self.down, self.fail_generate = down, fail_generate
        self.profiles, self.samples, self.generated, self.deleted = {}, [], [], []
        self.model_cached = model_cached
        self.polls_until_ready = polls_until_ready
        self.no_model_api = no_model_api
        self.download_calls = []
        self._polls_after_download = None

    def __call__(self, req, timeout):
        if self.down:
            raise urllib.error.URLError("Connection refused")
        path = req.full_url.split("17493", 1)[1]
        method = req.get_method()
        if (method, path) == ("GET", "/models/status"):
            if self.no_model_api:
                raise urllib.error.HTTPError(req.full_url, 404, "not found", {},
                                             io.BytesIO(b'{"detail": "no such route"}'))
            downloaded = self.model_cached
            if not downloaded and self._polls_after_download is not None:
                self._polls_after_download += 1
                if self._polls_after_download >= self.polls_until_ready:
                    self.model_cached = downloaded = True
            return _Resp(json.dumps({"models": [
                {"model_name": "chatterbox-tts", "downloaded": downloaded,
                 "downloading": not downloaded}]}).encode())
        if (method, path) == ("POST", "/models/download"):
            self.download_calls.append(json.loads(req.data)["model_name"])
            self._polls_after_download = 0
            return _Resp(b"{}")
        if (method, path) == ("GET", "/health"):
            return _Resp(json.dumps({"status": "healthy", "gpu_available": True,
                                     "gpu_type": "CUDA"}).encode())
        if (method, path) == ("POST", "/profiles"):
            body = json.loads(req.data)
            pid = f"p{len(self.profiles) + 1}"
            self.profiles[pid] = body
            return _Resp(json.dumps({"id": pid}).encode())
        if method == "POST" and path.endswith("/samples"):
            self.samples.append((path.split("/")[2], req.get_header("Content-type"), req.data))
            return _Resp(b"{}")
        if (method, path) == ("POST", "/generate/stream"):
            body = json.loads(req.data)
            if self.fail_generate:
                raise urllib.error.HTTPError(req.full_url, 500, "boom", {},
                                             io.BytesIO(b'{"detail": "CUDA error"}'))
            self.generated.append(body)
            return _Resp(b"RIFF....WAVEfmt ")
        if method == "DELETE" and path.startswith("/profiles/"):
            self.deleted.append(path.split("/")[2])
            return _Resp(b"{}")
        raise AssertionError(f"unexpected {method} {path}")


def _segments():
    return [{"text_tgt": "Ciao a tutti.", "speaker": "SPEAKER_00"},
            {"text_tgt": "  ", "speaker": "SPEAKER_00"},
            {"text_tgt": "Seconda voce.", "speaker": "SPEAKER_01"}]


class ClientTests(unittest.TestCase):
    def test_only_loopback_addresses(self):
        self.assertTrue(vb.is_local_url("http://127.0.0.1:17493"))
        self.assertTrue(vb.is_local_url("http://localhost:17600"))
        self.assertFalse(vb.is_local_url("http://192.168.1.10:17493"))
        with self.assertRaises(vb.VoiceboxError):
            vb.VoiceboxClient("http://10.0.0.2:17493")
        # accepted as localhost, sent to 127.0.0.1 (platforms.loopback_ipv4)
        self.assertEqual(vb.VoiceboxClient("http://localhost:17600/").base_url,
                         "http://127.0.0.1:17600")

    def test_language_support(self):
        self.assertTrue(vb.supports_language("it"))
        self.assertTrue(vb.supports_language("pt-BR"))
        self.assertFalse(vb.supports_language("vi"))

    def test_sample_upload_is_multipart_with_the_reference_text(self):
        fake = _FakeVoicebox()
        client = vb.VoiceboxClient(opener=fake)
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "ref.wav"
            wav.write_bytes(b"RIFFdata")
            client.add_sample("p1", str(wav), "ciao mondo")
        pid, ctype, body = fake.samples[0]
        self.assertEqual(pid, "p1")
        self.assertTrue(ctype.startswith("multipart/form-data; boundary="))
        self.assertIn(b'name="reference_text"\r\n\r\nciao mondo', body)
        self.assertIn(b'name="file"; filename="ref.wav"', body)
        self.assertIn(b"RIFFdata", body)

    def test_errors_are_classified(self):
        with self.assertRaises(vb.VoiceboxError) as ctx:
            vb.VoiceboxClient(opener=_FakeVoicebox(down=True)).health()
        self.assertEqual(ctx.exception.kind, "unreachable")
        with self.assertRaises(vb.VoiceboxError) as ctx:
            vb.VoiceboxClient(opener=_FakeVoicebox(fail_generate=True)).generate(
                "p", "x", "it", engine="chatterbox")
        self.assertEqual(ctx.exception.kind, "server")
        self.assertIn("CUDA error", str(ctx.exception))

    def test_describe_health(self):
        self.assertEqual(vb.describe_health({"gpu_available": True, "gpu_type": "CUDA"}),
                         "CUDA")
        self.assertEqual(vb.describe_health({"gpu_available": False}), "CPU")


class GenerateTests(unittest.TestCase):
    def _run(self, fake, *, diar=None, lang="it", transcript="testo di prova",
             reference_ok=True):
        logs = []
        with tempfile.TemporaryDirectory() as tmp:
            def build_reference(src, out, **kw):
                if not reference_ok:
                    return None
                Path(out).write_bytes(b"RIFFref")
                return out

            def speaker_reference(src, diar_segments, spk, tmp_dir):
                path = os.path.join(tmp_dir, f"ref_{spk}.wav")
                Path(path).write_bytes(b"RIFFspk")
                return path

            files = vb.generate_tts_voicebox(
                _segments(), "/vocals.wav", lang, tmp, diar_segments=diar,
                client=vb.VoiceboxClient(opener=fake), build_reference=build_reference,
                speaker_reference=speaker_reference,
                transcribe=lambda path, lang_: transcript,
                log=lambda *a, **k: logs.append(a[0]))
            existing = [os.path.exists(f) for f in files] if files else None
        return files, existing, logs

    def test_a_stop_ends_between_sentences_and_removes_the_profiles(self):
        from videotranslator import job_cancel
        self.addCleanup(job_cancel.reset)
        fake = _FakeVoicebox()
        generate, calls = vb.VoiceboxClient.generate, []

        def stop_after_one(client, *args, **kwargs):
            calls.append(1)
            job_cancel.request_cancel()
            return generate(client, *args, **kwargs)
        with mock.patch.object(vb.VoiceboxClient, "generate", stop_after_one), \
                self.assertRaises(job_cancel.JobCancelled):
            self._run(fake)
        self.assertEqual(len(calls), 1)
        self.assertTrue(fake.deleted)

    def test_clones_generates_and_cleans_up(self):
        fake = _FakeVoicebox()
        files, existing, _ = self._run(fake)
        self.assertEqual([Path(f).name for f in files],
                         ["seg_0000.wav", "seg_0001.wav", "seg_0002.wav"])
        self.assertEqual(existing, [True, False, True])       # empty sentence skipped
        self.assertEqual(len(fake.profiles), 1)
        self.assertEqual(fake.profiles["p1"]["language"], "it")
        self.assertEqual([g["text"] for g in fake.generated],
                         ["Ciao a tutti.", "Seconda voce."])
        self.assertEqual({g["engine"] for g in fake.generated}, {"chatterbox"})
        self.assertEqual(fake.deleted, ["p1"])                  # temporary profile removed

    def test_one_profile_per_speaker_with_diarization(self):
        fake = _FakeVoicebox()
        diar = [{"speaker": "SPEAKER_00", "start": 0, "end": 5},
                {"speaker": "SPEAKER_01", "start": 5, "end": 9}]
        self._run(fake, diar=diar)
        self.assertEqual(len(fake.profiles), 3)                 # global + 2 speakers
        self.assertEqual([g["profile_id"] for g in fake.generated], ["p2", "p3"])
        self.assertEqual(sorted(fake.deleted), ["p1", "p2", "p3"])

    def test_unreachable_server_falls_back(self):
        files, _, logs = self._run(_FakeVoicebox(down=True))
        self.assertIsNone(files)
        self.assertTrue(any("not available" in line for line in logs))

    def test_generation_error_falls_back_and_still_cleans_up(self):
        fake = _FakeVoicebox(fail_generate=True)
        files, _, logs = self._run(fake)
        self.assertIsNone(files)
        self.assertEqual(fake.deleted, ["p1"])
        self.assertTrue(any("falling back to Edge-TTS" in line for line in logs))

    def test_unsupported_language_or_no_sample_falls_back(self):
        self.assertIsNone(self._run(_FakeVoicebox(), lang="vi")[0])
        self.assertIsNone(self._run(_FakeVoicebox(), reference_ok=False)[0])
        self.assertIsNone(self._run(_FakeVoicebox(), transcript="")[0])

    def test_a_cached_model_is_not_downloaded_again(self):
        fake = _FakeVoicebox()                 # model_cached=True by default
        files, _, _ = self._run(fake)
        self.assertEqual(files and [Path(f).name for f in files][0], "seg_0000.wav")
        self.assertEqual(fake.download_calls, [])

    def test_a_missing_model_is_downloaded_then_generation_proceeds(self):
        fake = _FakeVoicebox(model_cached=False, polls_until_ready=2)
        with mock.patch.object(vb.time, "sleep"):
            files, existing, logs = self._run(fake)
        self.assertEqual(fake.download_calls, ["chatterbox-tts"])
        self.assertEqual(existing, [True, False, True])
        self.assertTrue(any("chatterbox-tts" in line for line in logs))

    def test_an_old_server_without_the_models_api_still_generates(self):
        fake = _FakeVoicebox(no_model_api=True)
        files, _, _ = self._run(fake)
        self.assertEqual(fake.download_calls, [])
        self.assertEqual([g["text"] for g in fake.generated], ["Ciao a tutti.", "Seconda voce."])


class EnsureModelTests(unittest.TestCase):
    def _client(self, fake):
        return vb.VoiceboxClient(opener=fake)

    def test_cached_model_is_a_noop(self):
        fake = _FakeVoicebox()
        vb.ensure_model(self._client(fake), "chatterbox", log=lambda *a, **k: None)
        self.assertEqual(fake.download_calls, [])

    def test_missing_model_is_triggered_and_awaited(self):
        fake = _FakeVoicebox(model_cached=False, polls_until_ready=3)
        clock = [0.0]
        vb.ensure_model(self._client(fake), "chatterbox", log=lambda *a, **k: None,
                        poll_s=1.0, wait_s=100.0,
                        sleep=lambda s: clock.__setitem__(0, clock[0] + s),
                        clock=lambda: clock[0])
        self.assertEqual(fake.download_calls, ["chatterbox-tts"])
        self.assertTrue(fake.model_cached)

    def test_timeout_raises_voicebox_error(self):
        fake = _FakeVoicebox(model_cached=False, polls_until_ready=10_000)
        clock = [0.0]
        with self.assertRaises(vb.VoiceboxError) as ctx:
            vb.ensure_model(self._client(fake), "chatterbox", log=lambda *a, **k: None,
                            poll_s=1.0, wait_s=3.0,
                            sleep=lambda s: clock.__setitem__(0, clock[0] + s),
                            clock=lambda: clock[0])
        self.assertEqual(ctx.exception.kind, "timeout")

    def test_old_server_without_models_api_is_a_noop(self):
        fake = _FakeVoicebox(no_model_api=True)
        vb.ensure_model(self._client(fake), "chatterbox", log=lambda *a, **k: None)
        self.assertEqual(fake.download_calls, [])

    def test_unknown_engine_is_a_noop(self):
        fake = _FakeVoicebox(model_cached=False)
        vb.ensure_model(self._client(fake), "no-such-engine", log=lambda *a, **k: None)
        self.assertEqual(fake.download_calls, [])


if __name__ == "__main__":
    unittest.main()
