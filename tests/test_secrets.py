import tempfile
import unittest
from pathlib import Path
from unittest import mock

from videotranslator.config import load_json_config, write_json_config
from videotranslator.secrets import delete_secret_token, load_secret_token, save_secret_token


class FakeKeyring:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.values: dict[tuple[str, str], str] = {}

    def get_password(self, service_name: str, username: str) -> str | None:
        if self.fail:
            raise RuntimeError("keyring unavailable")
        return self.values.get((service_name, username))

    def set_password(self, service_name: str, username: str, password: str) -> None:
        if self.fail:
            raise RuntimeError("keyring unavailable")
        self.values[(service_name, username)] = password

    def delete_password(self, service_name: str, username: str) -> None:
        if self.fail:
            raise RuntimeError("keyring unavailable")
        del self.values[(service_name, username)]


class DeleteSecretTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config_path = Path(tmp.name) / "config.json"
        write_json_config(self.config_path, {"hf_token": "old", "lang": "it"})

    def _delete(self, keyring):
        return delete_secret_token(keyring_backend=keyring, config_path=self.config_path)

    def test_delete_clears_keyring_and_config(self):
        keyring = FakeKeyring()
        keyring.set_password("VideoTranslatorAI", "hf_token", "tok")
        self.assertTrue(self._delete(keyring))
        self.assertEqual(keyring.values, {})
        self.assertEqual(load_json_config(self.config_path), {"lang": "it"})
        self.assertTrue(self._delete(keyring))           # nothing stored: no error

    def test_delete_without_a_keyring_clears_the_config(self):
        class NoKeyringError(RuntimeError):
            pass

        no_backend = mock.Mock()
        no_backend.get_password.side_effect = NoKeyringError("no backend")
        for keyring in (None, no_backend):
            write_json_config(self.config_path, {"hf_token": "old"})
            with self.subTest(keyring=keyring):
                self.assertTrue(self._delete(keyring))
                self.assertEqual(load_json_config(self.config_path), {})

    def test_delete_reports_a_copy_that_may_remain(self):
        self.assertFalse(self._delete(FakeKeyring(fail=True)))
        self.assertEqual(load_json_config(self.config_path), {"lang": "it"})
        write_json_config(self.config_path, {"hf_token": "old"})
        with mock.patch("videotranslator.secrets.write_json_config", side_effect=OSError(28, "full")):
            self.assertFalse(self._delete(None))


class SecretsTests(unittest.TestCase):
    def test_load_prefers_keyring_and_clears_json_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            write_json_config(config_path, {"hf_token": "legacy-token", "lang": "it"})
            keyring = FakeKeyring()
            keyring.set_password("VideoTranslatorAI", "hf_token", "keyring-token")

            token = load_secret_token(keyring_backend=keyring, config_path=config_path)

            self.assertEqual(token, "keyring-token")
            self.assertEqual(load_json_config(config_path), {"lang": "it"})

    def test_load_migrates_legacy_json_token_to_keyring(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            write_json_config(config_path, {"hf_token": "legacy-token"})
            keyring = FakeKeyring()

            token = load_secret_token(keyring_backend=keyring, config_path=config_path)

            self.assertEqual(token, "legacy-token")
            self.assertEqual(
                keyring.get_password("VideoTranslatorAI", "hf_token"),
                "legacy-token",
            )
            self.assertEqual(load_json_config(config_path), {})

    def test_load_falls_back_to_json_when_keyring_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            write_json_config(config_path, {"hf_token": "legacy-token"})

            token = load_secret_token(keyring_backend=None, config_path=config_path)

            self.assertEqual(token, "legacy-token")

    def test_save_stores_in_keyring_and_removes_json_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            write_json_config(config_path, {"hf_token": "old-token"})
            keyring = FakeKeyring()

            stored_in_keyring = save_secret_token(
                "new-token",
                keyring_backend=keyring,
                config_path=config_path,
            )

            self.assertTrue(stored_in_keyring)
            self.assertEqual(
                keyring.get_password("VideoTranslatorAI", "hf_token"),
                "new-token",
            )
            self.assertEqual(load_json_config(config_path), {})

    def test_save_falls_back_to_json_when_keyring_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"

            stored_in_keyring = save_secret_token(
                "fallback-token",
                keyring_backend=FakeKeyring(fail=True),
                config_path=config_path,
            )

            self.assertFalse(stored_in_keyring)
            self.assertEqual(load_json_config(config_path), {"hf_token": "fallback-token"})

    def test_no_plaintext_fallback_when_disallowed(self):
        # On Windows without a keyring we must not write a secret in cleartext:
        # the key stays in memory for the session only, never on disk.
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"

            stored = save_secret_token(
                "session-token",
                keyring_backend=None,
                config_path=config_path,
                allow_plaintext=False,
            )

            self.assertFalse(stored)
            self.assertFalse(config_path.exists())

    def test_disallowing_plaintext_does_not_block_keyring(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            keyring = FakeKeyring()

            stored = save_secret_token(
                "kept",
                keyring_backend=keyring,
                config_path=config_path,
                allow_plaintext=False,
            )

            self.assertTrue(stored)
            self.assertEqual(keyring.get_password("VideoTranslatorAI", "hf_token"), "kept")


if __name__ == "__main__":
    unittest.main()

