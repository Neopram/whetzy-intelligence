"""Windows DPAPI current-user encryption adapter for local WI artifact protection.

The adapter delegates key creation, storage and cryptographic operations to Windows.
It is deliberately opt-in, user-profile-bound, and not a cross-machine backup key.
"""
from __future__ import annotations

import os


class WindowsDPAPIEncryptionProvider:
    PREFIX = b"WI-DPAPI-CURRENT-USER-V1:"
    ENTROPY = b"WI:artifact-vault:current-user:v1"

    @staticmethod
    def available() -> bool:
        return os.name == "nt"

    @staticmethod
    def _api():
        if os.name != "nt":
            raise RuntimeError("Windows DPAPI is available only on Windows")
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [
                ("cbData", wintypes.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_byte)),
            ]

        crypt32 = ctypes.WinDLL("Crypt32", use_last_error=True)
        kernel32 = ctypes.WinDLL("Kernel32", use_last_error=True)
        crypt32.CryptProtectData.argtypes = [
            ctypes.POINTER(DATA_BLOB), wintypes.LPCWSTR, ctypes.POINTER(DATA_BLOB),
            wintypes.LPVOID, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(DATA_BLOB),
        ]
        crypt32.CryptProtectData.restype = wintypes.BOOL
        crypt32.CryptUnprotectData.argtypes = [
            ctypes.POINTER(DATA_BLOB), ctypes.POINTER(wintypes.LPWSTR),
            ctypes.POINTER(DATA_BLOB), wintypes.LPVOID, wintypes.LPVOID,
            wintypes.DWORD, ctypes.POINTER(DATA_BLOB),
        ]
        crypt32.CryptUnprotectData.restype = wintypes.BOOL
        kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
        kernel32.LocalFree.restype = wintypes.HLOCAL
        return ctypes, wintypes, DATA_BLOB, crypt32, kernel32

    @staticmethod
    def _blob(ctypes, DATA_BLOB, value: bytes):
        buffer = ctypes.create_string_buffer(value, max(1, len(value)))
        blob = DATA_BLOB(len(value), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
        return blob, buffer

    def encrypt(self, plaintext: bytes) -> bytes:
        if not isinstance(plaintext, bytes):
            raise TypeError("DPAPI plaintext must be bytes")
        ctypes, wintypes, DATA_BLOB, crypt32, kernel32 = self._api()
        source, source_buffer = self._blob(ctypes, DATA_BLOB, plaintext)
        entropy, entropy_buffer = self._blob(ctypes, DATA_BLOB, self.ENTROPY)
        output = DATA_BLOB()
        flags = 0x1  # CRYPTPROTECT_UI_FORBIDDEN; default scope is current user.
        if not crypt32.CryptProtectData(ctypes.byref(source), "WI artifact vault v1",
                                        ctypes.byref(entropy), None, None, flags,
                                        ctypes.byref(output)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return self.PREFIX + ctypes.string_at(output.pbData, output.cbData)
        finally:
            kernel32.LocalFree(ctypes.cast(output.pbData, wintypes.HLOCAL))
            del source_buffer, entropy_buffer

    def decrypt(self, ciphertext: bytes) -> bytes:
        if not isinstance(ciphertext, bytes) or not ciphertext.startswith(self.PREFIX):
            raise ValueError("Ciphertext is not a WI current-user DPAPI payload")
        protected = ciphertext[len(self.PREFIX):]
        if not protected:
            raise ValueError("DPAPI ciphertext is empty")
        ctypes, wintypes, DATA_BLOB, crypt32, kernel32 = self._api()
        source, source_buffer = self._blob(ctypes, DATA_BLOB, protected)
        entropy, entropy_buffer = self._blob(ctypes, DATA_BLOB, self.ENTROPY)
        output = DATA_BLOB()
        if not crypt32.CryptUnprotectData(ctypes.byref(source), None,
                                          ctypes.byref(entropy), None, None, 0,
                                          ctypes.byref(output)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return ctypes.string_at(output.pbData, output.cbData)
        finally:
            kernel32.LocalFree(ctypes.cast(output.pbData, wintypes.HLOCAL))
            del source_buffer, entropy_buffer
