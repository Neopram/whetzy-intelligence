"""Windows desktop distribution support for WI.

This module owns only the desktop host boundary: per-user paths, DPAPI-protected
bootstrap secrets, local health probes, redacted diagnostics and support export.
"""
from __future__ import annotations

import getpass
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_VERSION = "0.1.0-alpha.1"
DPAPI_PREFIX = b"WI-DESKTOP-DPAPI-CURRENT-USER-V1:"
DPAPI_ENTROPY = b"WI:windows-desktop:bootstrap-secrets:v1"
SECRET_FILES = {
    "owner_access_token": "owner-bootstrap.dpapi",
    "owner_session_secret": "owner-session.dpapi",
}
SECRET_MIN_BYTES = 32
DEFAULT_PORT = 8765
MAX_LOG_BYTES = 2 * 1024 * 1024

_REDACTION_PATTERNS = (
    (re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[A-Za-z0-9._~+/-]+=*"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(WI_OWNER_ACCESS_TOKEN\s*[=:]\s*)[^\s,;]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(WI_OWNER_SESSION_SECRET\s*[=:]\s*)[^\s,;]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(bootstrap credential\s*[:=]\s*)[^\r\n]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(access token\s*[:=]\s*)[^\r\n]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(api[_ -]?key\s*[:=]\s*)[^\s,;]+"), r"\1[REDACTED]"),
)


@dataclass(frozen=True)
class AppPaths:
    """Per-user data layout; never lives inside the application install directory."""
    home: Path
    data: Path
    backups: Path
    logs: Path
    secrets: Path
    diagnostics: Path
    cloudflared: Path

    @classmethod
    def resolve(cls, home: str | Path | None = None) -> "AppPaths":
        if home is None:
            base = os.environ.get("LOCALAPPDATA")
            root = Path(base) / "WI" if base else Path.home() / "AppData" / "Local" / "WI"
        else:
            root = Path(home).expanduser().resolve()
        return cls(
            home=root,
            data=root / "data",
            backups=(Path.home() / "Documents" / "WI-Backups") if home is None else root / "backups",
            logs=root / "logs",
            secrets=root / "desktop-secrets-v1",
            diagnostics=root / "diagnostics",
            cloudflared=root / "cloudflared",
        )

    @property
    def database(self) -> Path:
        return self.data / "wi.sqlite3"

    def relative_map(self) -> dict[str, str]:
        return {
            "home": "%LOCALAPPDATA%/WI",
            "data": "%LOCALAPPDATA%/WI/data",
            "database": "%LOCALAPPDATA%/WI/data/wi.sqlite3",
            "backups": "%USERPROFILE%/Documents/WI-Backups",
            "logs": "%LOCALAPPDATA%/WI/logs",
            "secrets": "%LOCALAPPDATA%/WI/desktop-secrets-v1",
            "diagnostics": "%LOCALAPPDATA%/WI/diagnostics",
            "cloudflared": "%LOCALAPPDATA%/WI/cloudflared",
            "legacy_secrets": "%LOCALAPPDATA%/WI/secrets (migration source only)",
        }


def ensure_directories(paths: AppPaths) -> None:
    for folder in (paths.home, paths.data, paths.backups, paths.logs,
                   paths.secrets, paths.diagnostics, paths.cloudflared):
        folder.mkdir(parents=True, exist_ok=True)
        secure_user_directory(folder)


def secure_user_directory(path: Path) -> None:
    """Restrict a WI-owned directory to the current user; fail closed on Windows."""
    if os.name == "nt":
        completed = subprocess.run(
            ["icacls.exe", str(path), "/inheritance:r", "/grant:r",
             f"{_windows_identity()}:(OI)(CI)F"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, check=False,
        )
        if completed.returncode != 0:
            raise RuntimeError(f"Could not restrict permissions on WI directory: {path.name}")
    else:
        path.chmod(0o700)


def _windows_identity() -> str:
    completed = subprocess.run(
        ["whoami.exe"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, check=False,
    )
    identity = completed.stdout.strip() if completed.returncode == 0 else ""
    if not identity:
        domain = os.environ.get("USERDOMAIN", "")
        user = os.environ.get("USERNAME") or getpass.getuser()
        identity = f"{domain}\\{user}" if domain else user
    if not identity or any(ch in identity for ch in "\r\n"):
        raise RuntimeError("Could not resolve current Windows identity for ACL protection")
    return identity


class CurrentUserDPAPIStore:
    """Purpose-bound Windows DPAPI store for the two WI bootstrap secrets."""
    def __init__(self, directory: str | Path):
        self.directory = Path(directory)

    def _path(self, name: str) -> Path:
        if name not in SECRET_FILES:
            raise ValueError("Unsupported WI desktop secret identifier")
        return self.directory / SECRET_FILES[name]

    @staticmethod
    def _dpapi(value: bytes, *, protect: bool) -> bytes:
        if os.name != "nt":
            raise RuntimeError("Windows DPAPI is available only on Windows")
        if not isinstance(value, bytes) or not value:
            raise ValueError("DPAPI input must be non-empty bytes")

        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [
                ("cbData", wintypes.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_byte)),
            ]

        def make_blob(raw: bytes):
            buffer = ctypes.create_string_buffer(max(1, len(raw)))
            if raw:
                ctypes.memmove(buffer, raw, len(raw))
            blob = DATA_BLOB(len(raw), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
            return blob, buffer

        crypt32 = ctypes.WinDLL("Crypt32", use_last_error=True)
        kernel32 = ctypes.WinDLL("Kernel32", use_last_error=True)
        crypt32.CryptProtectData.argtypes = [
            ctypes.POINTER(DATA_BLOB), wintypes.LPCWSTR, ctypes.POINTER(DATA_BLOB),
            ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DATA_BLOB),
        ]
        crypt32.CryptProtectData.restype = wintypes.BOOL
        crypt32.CryptUnprotectData.argtypes = [
            ctypes.POINTER(DATA_BLOB), ctypes.POINTER(wintypes.LPWSTR),
            ctypes.POINTER(DATA_BLOB), ctypes.c_void_p, ctypes.c_void_p,
            wintypes.DWORD, ctypes.POINTER(DATA_BLOB),
        ]
        crypt32.CryptUnprotectData.restype = wintypes.BOOL
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        kernel32.LocalFree.restype = ctypes.c_void_p

        source, source_buffer = make_blob(value)
        entropy, entropy_buffer = make_blob(DPAPI_ENTROPY)
        output = DATA_BLOB()
        flags = 0x1  # CRYPTPROTECT_UI_FORBIDDEN; current-user scope is the default.
        if protect:
            okay = crypt32.CryptProtectData(
                ctypes.byref(source), "WI desktop bootstrap secret",
                ctypes.byref(entropy), None, None, flags, ctypes.byref(output),
            )
        else:
            okay = crypt32.CryptUnprotectData(
                ctypes.byref(source), None, ctypes.byref(entropy),
                None, None, flags, ctypes.byref(output),
            )
        if not okay:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return ctypes.string_at(output.pbData, output.cbData)
        finally:
            kernel32.LocalFree(ctypes.cast(output.pbData, ctypes.c_void_p))
            del source_buffer, entropy_buffer

    def write(self, name: str, secret: str) -> None:
        if not isinstance(secret, str) or len(secret.encode("utf-8")) < SECRET_MIN_BYTES:
            raise ValueError("WI secret must contain at least 32 bytes")
        self.directory.mkdir(parents=True, exist_ok=True)
        secure_user_directory(self.directory)
        protected = DPAPI_PREFIX + self._dpapi(secret.encode("utf-8"), protect=True)
        target = self._path(name)
        fd, temporary_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp",
                                               dir=str(self.directory))
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(protected)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_name, target)
            if os.name == "nt":
                completed = subprocess.run(
                    ["icacls.exe", str(target), "/inheritance:r", "/grant:r",
                     f"{_windows_identity()}:F"],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, check=False,
                )
                if completed.returncode != 0:
                    raise RuntimeError("Could not restrict a WI DPAPI secret file")
        finally:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass

    def read(self, name: str) -> str:
        target = self._path(name)
        try:
            protected = target.read_bytes()
        except OSError as exc:
            raise RuntimeError("WI desktop secret is missing or unreadable") from exc
        if not protected.startswith(DPAPI_PREFIX):
            raise RuntimeError("WI desktop secret has an unknown protection format")
        raw = self._dpapi(protected[len(DPAPI_PREFIX):], protect=False)
        try:
            secret = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise RuntimeError("WI desktop secret cannot be decoded") from exc
        if len(raw) < SECRET_MIN_BYTES:
            raise RuntimeError("WI desktop secret is too short")
        return secret

    def status(self) -> dict[str, Any]:
        files = [self._path(name) for name in SECRET_FILES]
        present = [path.is_file() for path in files]
        if not any(present):
            return {"status": "NOT_INITIALIZED", "decryptable": False}
        if not all(present):
            return {"status": "INCOMPLETE", "decryptable": False}
        if os.name != "nt":
            return {"status": "WINDOWS_REQUIRED", "decryptable": False}
        try:
            for name in SECRET_FILES:
                self.read(name)
        except Exception:
            return {"status": "UNREADABLE", "decryptable": False}
        return {"status": "READY", "decryptable": True}


def load_or_create_owner_credentials(paths: AppPaths) -> tuple[dict[str, str], bool]:
    """Load current-user secrets or perform one-time bootstrap; never overwrite."""
    import secrets
    ensure_directories(paths)
    store = CurrentUserDPAPIStore(paths.secrets)
    present = [store._path(name).is_file() for name in SECRET_FILES]
    database_exists = paths.database.exists()
    if any(present) and not all(present):
        raise RuntimeError("WI secret store is incomplete; recover original profile secrets")
    if all(present):
        return {name: store.read(name) for name in SECRET_FILES}, False
    if database_exists:
        legacy = paths.home / "secrets"
        legacy_present = (legacy / "owner-bootstrap.dpapi").is_file() and (legacy / "owner-session.dpapi").is_file()
        suffix = " Run scripts/migrate_wi_desktop_secrets.ps1 with the original Windows user profile." if legacy_present else ""
        raise RuntimeError(
            "WI database exists but the desktop DPAPI secret store is missing. Startup is blocked to protect existing identity." + suffix
        )
    values = {
        "owner_access_token": secrets.token_urlsafe(48),
        "owner_session_secret": secrets.token_urlsafe(48),
    }
    store.write("owner_access_token", values["owner_access_token"])
    store.write("owner_session_secret", values["owner_session_secret"])
    return values, True


def redact_text(value: str) -> str:
    text = str(value)
    for pattern, replacement in _REDACTION_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def append_launcher_log(paths: AppPaths, message: str) -> None:
    ensure_directories(paths)
    log_path = paths.logs / "launcher.log"
    if log_path.exists() and log_path.stat().st_size > MAX_LOG_BYTES:
        rotated = paths.logs / "launcher.previous.log"
        try:
            rotated.unlink(missing_ok=True)
            log_path.replace(rotated)
        except OSError:
            pass
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{stamp} {redact_text(message).strip()}\n")


def local_health(port: int = DEFAULT_PORT) -> dict[str, Any]:
    """Low-cost health probe for the desktop manager polling loop."""
    return _local_health(port)


def _local_health(port: int) -> dict[str, Any]:
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/health",
        headers={"Host": f"127.0.0.1:{port}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=1.5) as response:
            payload = json.loads(response.read(8192))
        healthy = payload.get("service") == "wi-mission-control" and payload.get("history_chain_valid") is True
        return {
            "status": "HEALTHY" if healthy else "UNHEALTHY",
            "http_status": 200,
            "history_chain_valid": payload.get("history_chain_valid") is True,
            "runtime": payload.get("runtime", "unknown"),
            "external_connectors": payload.get("external_connectors", "unknown"),
        }
    except urllib.error.HTTPError as exc:
        return {"status": "HTTP_ERROR", "http_status": exc.code}
    except Exception:
        return {"status": "NOT_RESPONDING", "http_status": None}


def _port_available(port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.35)
        return sock.connect_ex(("127.0.0.1", port)) != 0


def _database_status(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"status": "NOT_CREATED", "integrity": None, "size_bytes": 0}
    connection = None
    try:
        connection = sqlite3.connect(str(path), timeout=1.0)
        row = connection.execute("PRAGMA quick_check").fetchone()
        okay = bool(row and row[0] == "ok")
        return {
            "status": "INTEGRITY_OK" if okay else "INTEGRITY_FAILED",
            "integrity": row[0] if row else "NO_RESULT",
            "size_bytes": path.stat().st_size,
        }
    except Exception as exc:
        return {"status": "UNREADABLE", "integrity": type(exc).__name__,
                "size_bytes": path.stat().st_size}
    finally:
        if connection is not None:
            connection.close()


def _find_cloudflared() -> str | None:
    found = shutil.which("cloudflared.exe") or shutil.which("cloudflared")
    if found:
        return found
    if os.name == "nt":
        for root in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
            if root:
                candidate = Path(root) / "cloudflared" / "cloudflared.exe"
                if candidate.is_file():
                    return str(candidate)
    return None


def collect_diagnostics(
    paths: AppPaths | None = None, *, app_root: str | Path | None = None,
    port: int = DEFAULT_PORT,
) -> dict[str, Any]:
    """Create privacy-minimized readiness snapshot; never includes secrets or DB rows."""
    paths = paths or AppPaths.resolve()
    root = Path(app_root).resolve() if app_root else None
    health = _local_health(port)
    database = _database_status(paths.database)
    secret_status = CurrentUserDPAPIStore(paths.secrets).status()
    legacy_secret_files = (
        (paths.home / "secrets" / "owner-bootstrap.dpapi").is_file()
        and (paths.home / "secrets" / "owner-session.dpapi").is_file()
    )
    existing_database_without_desktop_secrets = (
        paths.database.is_file() and secret_status["status"] == "NOT_INITIALIZED"
    )
    port_free = _port_available(port)
    cloudflared = _find_cloudflared()
    bundle_ready = bool(root and (root / "ui" / "index.html").is_file()
                        and (root / "config" / "departments.json").is_file())
    checks = [
        {"id": "platform", "status": "PASS" if os.name == "nt" else "WARN",
         "detail": f"{platform.system()} {platform.release()} · {platform.machine()}"},
        {"id": "bundle_resources", "status": "PASS" if bundle_ready else "WARN",
         "detail": "UI and config assets present" if bundle_ready else "Bundle root or assets not found"},
        {"id": "owner_secrets", "status": "PASS" if secret_status["status"] == "READY"
         else ("PENDING" if secret_status["status"] == "NOT_INITIALIZED" and not existing_database_without_desktop_secrets
               else "FAIL"),
         "detail": ("LEGACY_MIGRATION_AVAILABLE" if existing_database_without_desktop_secrets and legacy_secret_files
                   else ("EXISTING_DATABASE_KEYS_MISSING" if existing_database_without_desktop_secrets
                         else secret_status["status"]))},
        {"id": "database", "status": "PASS" if database["status"] in {"NOT_CREATED", "INTEGRITY_OK"}
         else "FAIL", "detail": database["status"]},
        {"id": "mission_control", "status": "PASS" if health["status"] == "HEALTHY"
         else "PENDING", "detail": health["status"]},
        {"id": "loopback_port", "status": "PASS" if (port_free or health["status"] == "HEALTHY") else "FAIL",
         "detail": "WI responding" if health["status"] == "HEALTHY"
         else ("FREE" if port_free else "BUSY; identify listener before starting WI")},
        {"id": "cloudflared", "status": "PASS" if cloudflared else "OPTIONAL",
         "detail": "Installed" if cloudflared else "Not installed (remote access is optional)"},
    ]
    if health["status"] == "HEALTHY" and database["status"] in {"NOT_CREATED", "INTEGRITY_OK"}:
        overall = "RUNNING_HEALTHY"
    elif (os.name == "nt" and database["status"] in {"NOT_CREATED", "INTEGRITY_OK"}
          and secret_status["status"] in {"NOT_INITIALIZED", "READY"}
          and not existing_database_without_desktop_secrets
          and (port_free or health["status"] == "HEALTHY")):
        overall = "READY_TO_START"
    else:
        overall = "NEEDS_ATTENTION"
    return {
        "schema_version": "1.0.0",
        "product": "Whetzy Intelligence Desktop",
        "app_version": APP_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "platform": {"system": platform.system(), "release": platform.release(),
                     "machine": platform.machine(), "python": platform.python_version(),
                     "frozen": bool(getattr(sys, "frozen", False))},
        "result": overall,
        "paths": paths.relative_map(),
        "health": health,
        "database": database,
        "secrets": secret_status,
        "cloudflared": {"installed": bool(cloudflared)},
        "legacy_secret_migration": {
            "available": legacy_secret_files,
            "required": existing_database_without_desktop_secrets,
            "destination_status": secret_status["status"],
        },
        "checks": checks,
        "next_actions": _next_actions(overall, health, database, secret_status, port_free,
                                      legacy_secret_files, existing_database_without_desktop_secrets),
        "privacy": {
            "contains_owner_secret": False, "contains_session_secret": False,
            "contains_database_rows": False, "contains_cloudflare_credentials": False,
            "absolute_user_paths_omitted": True,
        },
    }


def _next_actions(overall: str, health: dict[str, Any], database: dict[str, Any],
                  secret_status: dict[str, Any], port_free: bool,
                  legacy_secret_files: bool = False,
                  existing_database_without_desktop_secrets: bool = False) -> list[str]:
    actions: list[str] = []
    if not port_free and health["status"] != "HEALTHY":
        actions.append("Port 8765 is occupied by a process that did not identify itself as WI; inspect it before starting.")
    if existing_database_without_desktop_secrets and legacy_secret_files:
        actions.append("Import the existing PowerShell DPAPI secrets with scripts/migrate_wi_desktop_secrets.ps1 under the original Windows user profile; the legacy files will be preserved.")
    elif existing_database_without_desktop_secrets:
        actions.append("The WI database exists but Owner DPAPI keys are missing. Recover both original keys from the same Windows profile; do not generate replacements.")
    if secret_status["status"] == "INCOMPLETE":
        actions.append("Restore the missing DPAPI secret from the original Windows user profile backup; do not generate replacements.")
    elif secret_status["status"] == "UNREADABLE":
        actions.append("The current Windows profile cannot decrypt WI secrets; restore the original user profile.")
    elif secret_status["status"] == "NOT_INITIALIZED":
        actions.append("Start WI once to create current-user DPAPI bootstrap secrets.")
    if database["status"] == "INTEGRITY_FAILED":
        actions.append("Stop WI and make a copy of the database before attempting recovery.")
    elif database["status"] == "UNREADABLE":
        actions.append("Check file permissions and disk space; do not delete the database.")
    if health["status"] != "HEALTHY":
        actions.append("Start WI Mission Control, then rerun diagnostics.")
    if overall == "RUNNING_HEALTHY":
        actions.append("Core health check passed; continue with Owner login, backup/restore and Windows upgrade tests.")
    return actions


def write_diagnostic_report(paths: AppPaths, report: dict[str, Any]) -> Path:
    ensure_directories(paths)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = paths.diagnostics / f"wi-diagnostic-{stamp}.json"
    encoded = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    target.write_text(encoded, encoding="utf-8")
    (paths.diagnostics / "latest.json").write_text(encoded, encoding="utf-8")
    return target


def export_support_bundle(paths: AppPaths, report: dict[str, Any] | None = None) -> Path:
    """Export redacted logs and diagnostics only; never bundles DB, secrets, backups or tunnel credentials."""
    ensure_directories(paths)
    if report is None:
        latest = paths.diagnostics / "latest.json"
        report = json.loads(latest.read_text(encoding="utf-8")) if latest.is_file() else collect_diagnostics(paths)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = paths.diagnostics / f"wi-support-{stamp}.zip"
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("diagnostics.json", json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        log_path = paths.logs / "launcher.log"
        if log_path.is_file():
            try:
                text = log_path.read_text(encoding="utf-8", errors="replace")
                safe_lines = "\n".join(redact_text(line) for line in text.splitlines()[-600:])
                archive.writestr("launcher.log", safe_lines + "\n")
            except OSError:
                archive.writestr("launcher.log", "[log unavailable]\n")
        archive.writestr(
            "README.txt",
            "WI diagnostic support bundle. Contains redacted diagnostics and launcher logs only.\n"
            "It excludes the SQLite database, backups, Owner secrets, session secrets, "
            "Cloudflare tunnel credentials and config.yml.\n"
        )
    return target
