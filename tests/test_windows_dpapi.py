import os
import unittest

from wi.windows_dpapi import (WindowsDPAPIEncryptionProvider, WindowsDPAPISecretManager,
    WindowsDPAPICredentialVault)


class WindowsDPAPIEncryptionProviderTests(unittest.TestCase):
    def test_provider_availability_matches_platform(self):
        self.assertEqual(WindowsDPAPIEncryptionProvider.available(), os.name == "nt")

    def test_non_windows_platform_fails_closed(self):
        if os.name == "nt":
            self.skipTest("Windows DPAPI round-trip is exercised on Windows")
        provider = WindowsDPAPIEncryptionProvider()
        with self.assertRaises(RuntimeError):
            provider.encrypt(b"WI test payload")

    def test_windows_current_user_round_trip(self):
        if os.name != "nt":
            self.skipTest("Windows DPAPI is unavailable on this platform")
        provider = WindowsDPAPIEncryptionProvider()
        plaintext = b"WI protected artifact payload"
        ciphertext = provider.encrypt(plaintext)
        self.assertTrue(ciphertext.startswith(provider.PREFIX))
        self.assertNotEqual(ciphertext, plaintext)
        self.assertEqual(provider.decrypt(ciphertext), plaintext)


    def test_dpapi_secret_manager_stages_activates_and_rolls_back_without_plaintext_storage(self):
        import json
        import tempfile
        from pathlib import Path

        class TestCipher:
            def encrypt(self, value):
                return bytes(byte ^ 0x5A for byte in value)
            def decrypt(self, value):
                return bytes(byte ^ 0x5A for byte in value)

        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "runtime-secrets.json"
            manager = WindowsDPAPISecretManager(path, encryption_provider=TestCipher())
            version_one, secret_one = manager.stage_rotation()
            manager.activate_version(version_one)
            self.assertEqual(manager.get_active_secret(), secret_one)
            version_two, secret_two = manager.stage_rotation()
            manager.activate_version(version_two)
            self.assertEqual(manager.get_active_secret(), secret_two)
            manager.rollback_activation(version_two)
            self.assertEqual(manager.get_active_secret(), secret_one)
            store = json.loads(path.read_text("utf-8"))
            self.assertNotIn(secret_one.hex(), path.read_text("utf-8"))
            self.assertEqual(store["active_version"], version_one)


    def test_dpapi_secret_manager_explicit_initial_provisioning_is_one_time(self):
        import tempfile
        from pathlib import Path

        class TestCipher:
            def encrypt(self, value):
                return bytes(byte ^ 0x35 for byte in value)
            def decrypt(self, value):
                return bytes(byte ^ 0x35 for byte in value)

        with tempfile.TemporaryDirectory() as td:
            manager = WindowsDPAPISecretManager(Path(td) / "secrets.json",
                encryption_provider=TestCipher())
            result = manager.provision_initial_key()
            self.assertFalse(result["secret_material_returned"])
            self.assertEqual(len(manager.get_active_secret()), 32)
            with self.assertRaises(RuntimeError):
                manager.provision_initial_key()

    def test_rejects_unrecognized_ciphertext_prefix(self):
        provider = WindowsDPAPIEncryptionProvider()
        with self.assertRaises(ValueError):
            provider.decrypt(b"not-a-dpapi-payload")


    def test_dpapi_status_reports_readiness_without_secret_material(self):
        import tempfile
        from pathlib import Path
        class TestCipher:
            def encrypt(self, value): return bytes(byte ^ 0x35 for byte in value)
            def decrypt(self, value): return bytes(byte ^ 0x35 for byte in value)
        with tempfile.TemporaryDirectory() as td:
            manager=WindowsDPAPISecretManager(Path(td)/"secrets.json", encryption_provider=TestCipher())
            before=manager.status()
            self.assertFalse(before["active_key_present"])
            self.assertFalse(before["secret_material_exposed"])
            manager.provision_initial_key()
            after=manager.status()
            self.assertTrue(after["active_key_present"])
            self.assertTrue(after["profile_bound"])
            self.assertFalse(after["portable_backup_supported"])
            self.assertFalse(after["secret_material_exposed"])


    def test_named_credential_vault_encrypts_and_never_stores_plaintext(self):
        import json
        import tempfile
        from pathlib import Path

        class TestCipher:
            def encrypt(self, value):
                return b"cipher:" + bytes(byte ^ 0x4C for byte in value)
            def decrypt(self, value):
                if not value.startswith(b"cipher:"):
                    raise ValueError("invalid test ciphertext")
                return bytes(byte ^ 0x4C for byte in value[7:])

        secret = b"-----BEGIN PRIVATE KEY-----\nSYNTHETIC-TEST-KEY\n"
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "whetzy-credentials.json"
            vault = WindowsDPAPICredentialVault(path, encryption_provider=TestCipher())
            receipt = vault.put_secret("whetzy-github-app-private-key", secret)
            self.assertTrue(receipt["stored"])
            self.assertTrue(vault.has_secret("whetzy-github-app-private-key"))
            self.assertFalse(receipt["secret_material_returned"])
            raw = path.read_text("utf-8")
            self.assertNotIn(secret.decode("utf-8"), raw)
            self.assertEqual(secret, vault.get_secret("whetzy-github-app-private-key"))
            self.assertEqual(1, vault.status()["secret_count"])
            self.assertFalse(vault.status()["secret_material_exposed"])
            self.assertTrue(vault.delete_secret("whetzy-github-app-private-key"))
            self.assertFalse(vault.has_secret("whetzy-github-app-private-key"))
            self.assertFalse(vault.delete_secret("whetzy-github-app-private-key"))

    def test_named_credential_vault_requires_explicit_replace_and_bounded_ids(self):
        import tempfile
        from pathlib import Path

        class TestCipher:
            def encrypt(self, value): return b"x" + value
            def decrypt(self, value):
                if not value.startswith(b"x"): raise ValueError("invalid")
                return value[1:]

        with tempfile.TemporaryDirectory() as td:
            vault=WindowsDPAPICredentialVault(Path(td)/"vault.json",encryption_provider=TestCipher())
            vault.put_secret("whetzy-github-app-private-key",b"key-one")
            with self.assertRaises(FileExistsError):
                vault.put_secret("whetzy-github-app-private-key",b"key-two")
            vault.put_secret("whetzy-github-app-private-key",b"key-two",replace_existing=True)
            self.assertEqual(b"key-two",vault.get_secret("whetzy-github-app-private-key"))
            with self.assertRaises(ValueError):
                vault.put_secret("../private-key",b"key")
            with self.assertRaises(ValueError):
                vault.put_secret("empty",b"")


if __name__ == "__main__":
    unittest.main()