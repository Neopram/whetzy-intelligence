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
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        kernel32.LocalFree.restype = ctypes.c_void_p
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
            kernel32.LocalFree(ctypes.cast(output.pbData, ctypes.c_void_p))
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



class WindowsDPAPISecretManager:
    """Single-host current-user DPAPI secret store implementing runtime key rollover.

    The JSON store contains ciphertext only. It is not portable to another Windows
    user profile. A backup must be restored under the same identity/profile.
    """
    FORMAT = "WI-DPAPI-SECRET-STORE-V1"

    def __init__(self, path, *, encryption_provider=None):
        import json
        import threading
        from pathlib import Path
        self.path = Path(path)
        self.provider = encryption_provider or WindowsDPAPIEncryptionProvider()
        if not callable(getattr(self.provider, "encrypt", None)) or not callable(
                getattr(self.provider, "decrypt", None)):
            raise ValueError("A DPAPI-compatible encryption provider is required")
        self._lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write({"format": self.FORMAT, "active_version": None,
                         "previous_active_version": None, "versions": {}})

    def _read(self):
        import json
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise RuntimeError("DPAPI secret store is unavailable or corrupt") from exc
        if (not isinstance(value, dict) or value.get("format") != self.FORMAT
                or not isinstance(value.get("versions"), dict)):
            raise RuntimeError("Unsupported DPAPI secret store format")
        return value

    def _write(self, value):
        import json
        import os
        import tempfile
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"))
        fd, temporary = tempfile.mkstemp(prefix=self.path.name + ".", suffix=".tmp",
                                         dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass

    def stage_rotation(self):
        import base64
        import secrets
        import uuid
        with self._lock:
            state = self._read()
            version = "wi-" + uuid.uuid4().hex
            secret = secrets.token_bytes(32)
            ciphertext = self.provider.encrypt(secret)
            state["versions"][version] = base64.b64encode(ciphertext).decode("ascii")
            self._write(state)
            return version, secret

    def provision_initial_key(self):
        """Explicit one-time bootstrap; refuses to replace an existing active version."""
        with self._lock:
            state = self._read()
            if state.get("active_version") is not None:
                raise RuntimeError("An active runtime key is already provisioned")
            version, _secret = self.stage_rotation()
            self.activate_version(version)
            return {"active_version": version, "secret_material_returned": False}

    def activate_version(self, version):
        with self._lock:
            state = self._read()
            if version not in state["versions"]:
                raise KeyError(version)
            if state.get("active_version") == version:
                return
            state["previous_active_version"] = state.get("active_version")
            state["active_version"] = version
            self._write(state)

    def rollback_activation(self, version):
        with self._lock:
            state = self._read()
            if state.get("active_version") != version:
                return
            previous = state.get("previous_active_version")
            if previous is not None and previous not in state["versions"]:
                raise RuntimeError("Previous DPAPI secret version is missing")
            state["active_version"] = previous
            state["previous_active_version"] = None
            self._write(state)

    def get_active_secret(self):
        import base64
        with self._lock:
            state = self._read()
            version = state.get("active_version")
            if not isinstance(version, str) or version not in state["versions"]:
                raise RuntimeError("DPAPI secret store has no active runtime key")
            try:
                ciphertext = base64.b64decode(state["versions"][version], validate=True)
                secret = self.provider.decrypt(ciphertext)
            except Exception as exc:
                raise RuntimeError("Active DPAPI runtime key cannot be decrypted") from exc
            if not isinstance(secret, bytes) or len(secret) < 32:
                raise RuntimeError("Active DPAPI runtime key is invalid")
            return secret

    def status(self):
        """Read-only key-store readiness projection; never returns secret material."""
        with self._lock:
            state = self._read()
            active = state.get("active_version")
            versions = state.get("versions", {})
            available = self.configured
            return {"configured": bool(available),
                "provider_ready": bool(available),
                "active_key_present": isinstance(active, str) and active in versions,
                "active_version": active if isinstance(active, str) and active in versions else None,
                "inactive_version_count": max(0, len(versions) - (1 if active in versions else 0)),
                "profile_bound": True, "portable_backup_supported": False,
                "secret_material_exposed": False}

    @property
    def configured(self):
        available = getattr(self.provider, "available", None)
        return self.path.exists() and (not callable(available) or available())



class WindowsDPAPICredentialEncryptionProvider(WindowsDPAPIEncryptionProvider):
    """Separate DPAPI purpose/entropy domain for named external credentials."""

    PREFIX = b"WI-DPAPI-CREDENTIAL-CURRENT-USER-V1:"
    ENTROPY = b"WI:credential-vault:current-user:v1"


class WindowsDPAPICredentialVault:
    """Named, current-user DPAPI vault kept separate from WI runtime signing keys.

    The JSON file stores ciphertext only. The store is bound to the current Windows
    user profile and must never be treated as a portable credential backup.
    """

    FORMAT = "WI-DPAPI-CREDENTIAL-VAULT-V1"
    MAX_SECRET_BYTES = 64 * 1024
    MAX_SECRET_COUNT = 100

    def __init__(self, path, *, encryption_provider=None):
        import threading
        from pathlib import Path

        self.path = Path(path)
        self.provider = encryption_provider or WindowsDPAPICredentialEncryptionProvider()
        if not callable(getattr(self.provider, "encrypt", None)) or not callable(
            getattr(self.provider, "decrypt", None)
        ):
            raise ValueError("A DPAPI-compatible credential encryption provider is required")
        self._lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write({"format": self.FORMAT, "secrets": {}})

    @staticmethod
    def _validate_secret_id(secret_id):
        import re

        if (
            not isinstance(secret_id, str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}", secret_id)
        ):
            raise ValueError("Secret ID must be a bounded lowercase identifier")
        return secret_id

    def _read(self):
        import json

        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise RuntimeError("DPAPI credential vault is unavailable or corrupt") from exc
        if (
            not isinstance(value, dict)
            or value.get("format") != self.FORMAT
            or not isinstance(value.get("secrets"), dict)
            or len(value["secrets"]) > self.MAX_SECRET_COUNT
        ):
            raise RuntimeError("Unsupported or invalid DPAPI credential vault format")
        return value

    def _write(self, value):
        import json
        import os
        import tempfile

        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"))
        fd, temporary = tempfile.mkstemp(
            prefix=self.path.name + ".", suffix=".tmp", dir=str(self.path.parent)
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass

    def put_secret(self, secret_id, secret_bytes, *, replace_existing=False):
        """Store opaque secret bytes; never return the plaintext or ciphertext."""
        import base64

        secret_id = self._validate_secret_id(secret_id)
        if not isinstance(secret_bytes, bytes) or not 1 <= len(secret_bytes) <= self.MAX_SECRET_BYTES:
            raise ValueError("Secret material must be 1..65536 bytes")
        if not isinstance(replace_existing, bool):
            raise TypeError("replace_existing must be boolean")
        with self._lock:
            state = self._read()
            if secret_id in state["secrets"] and not replace_existing:
                raise FileExistsError("Secret ID already exists; explicit replacement is required")
            ciphertext = self.provider.encrypt(secret_bytes)
            if not isinstance(ciphertext, bytes) or not ciphertext:
                raise RuntimeError("Credential encryption provider returned invalid ciphertext")
            state["secrets"][secret_id] = base64.b64encode(ciphertext).decode("ascii")
            if len(state["secrets"]) > self.MAX_SECRET_COUNT:
                raise RuntimeError("Credential vault entry limit exceeded")
            self._write(state)
        return {"secret_id": secret_id, "stored": True, "secret_material_returned": False}

    def has_secret(self, secret_id):
        """Check whether a named secret exists without decrypting or exposing it."""
        secret_id = self._validate_secret_id(secret_id)
        with self._lock:
            state = self._read()
            return secret_id in state["secrets"]

    def get_secret(self, secret_id):
        """Return one explicitly requested secret to a trusted adapter in process memory."""
        import base64

        secret_id = self._validate_secret_id(secret_id)
        with self._lock:
            state = self._read()
            encoded = state["secrets"].get(secret_id)
            if not isinstance(encoded, str) or not encoded:
                raise KeyError(secret_id)
            try:
                ciphertext = base64.b64decode(encoded, validate=True)
                secret = self.provider.decrypt(ciphertext)
            except Exception as exc:
                raise RuntimeError("Credential vault entry cannot be decrypted") from exc
            if not isinstance(secret, bytes) or not 1 <= len(secret) <= self.MAX_SECRET_BYTES:
                raise RuntimeError("Credential vault entry contains invalid secret material")
            return secret

    def delete_secret(self, secret_id):
        secret_id = self._validate_secret_id(secret_id)
        with self._lock:
            state = self._read()
            if secret_id not in state["secrets"]:
                return False
            del state["secrets"][secret_id]
            self._write(state)
            return True

    def status(self):
        """Readiness projection; never returns secret names, ciphertext or plaintext."""
        with self._lock:
            state = self._read()
            available = getattr(self.provider, "available", None)
            provider_ready = not callable(available) or bool(available())
            return {
                "configured": bool(self.path.exists() and provider_ready),
                "provider_ready": provider_ready,
                "secret_count": len(state["secrets"]),
                "profile_bound": True,
                "portable_backup_supported": False,
                "secret_material_exposed": False,
            }
