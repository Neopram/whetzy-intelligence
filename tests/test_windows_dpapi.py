import os
import unittest

from wi.windows_dpapi import WindowsDPAPIEncryptionProvider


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

    def test_rejects_unrecognized_ciphertext_prefix(self):
        provider = WindowsDPAPIEncryptionProvider()
        with self.assertRaises(ValueError):
            provider.decrypt(b"not-a-dpapi-payload")


if __name__ == "__main__":
    unittest.main()
