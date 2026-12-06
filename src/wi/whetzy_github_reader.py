"""Narrow GitHub source reader for Whetzy; no credentials or network client are created here."""
from __future__ import annotations

import hashlib
import re
import base64
import json
import urllib.error
import urllib.parse
import urllib.request
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import PurePosixPath
from typing import Any, Mapping, Protocol

from .whetzy_gateway import WhetzyGovernanceGateway


class GitHubContentsClient(Protocol):
    def fetch_file(self, *, repository: str, path: str, ref: str) -> Mapping[str, Any]: ...


class WhetzySourceReadDenied(PermissionError):
    """Source was not safe to return to a caller."""


@dataclass(frozen=True)
class GitHubReadOnlyCredential:
    token: str
    credential_id: str
    repository: str
    permissions: tuple[str, ...]
    expires_at: str


class GitHubTokenProvider(Protocol):
    def get_read_only_credential(self, *, repository: str) -> GitHubReadOnlyCredential: ...


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Never forward a credential-bearing GitHub request through an HTTP redirect."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None




class GitHubAppInstallationTokenProvider:
    """Issue a one-repository, read-only GitHub App installation token on demand.

    The App private key is read from an injected named-secret vault. No token is
    persisted; one short-lived token is cached in memory until near expiry. The
    provider makes no request until get_read_only_credential() is explicitly called.
    """

    API_ROOT = "https://api.github.com"
    API_VERSION = "2026-03-10"
    REPOSITORY = "Neopram/whetzy"
    MAX_RESPONSE_BYTES = 64 * 1024
    MAX_TOKEN_BYTES = 8192
    TOKEN_LIFETIME_SECONDS = 3600
    JWT_LIFETIME_SECONDS = 540

    def __init__(
        self,
        *,
        secret_manager: Any,
        app_client_id: str,
        installation_id: int,
        private_key_secret_id: str,
        opener=None,
        timeout_seconds: int = 10,
        clock=None,
    ):
        if secret_manager is None or not callable(getattr(secret_manager, "get_secret", None)):
            raise ValueError("A named-secret vault with get_secret() is required")
        if (
            not isinstance(app_client_id, str)
            or not app_client_id.strip()
            or len(app_client_id) > 128
            or any(ch.isspace() for ch in app_client_id)
        ):
            raise ValueError("A bounded GitHub App client ID is required")
        if isinstance(installation_id, bool) or not isinstance(installation_id, int) or installation_id <= 0:
            raise ValueError("A positive GitHub App installation ID is required")
        if (
            not isinstance(private_key_secret_id, str)
            or not private_key_secret_id.strip()
            or len(private_key_secret_id) > 128
            or any(ord(ch) < 33 or ord(ch) > 126 for ch in private_key_secret_id)
        ):
            raise ValueError("A bounded private-key secret ID is required")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int) or not 1 <= timeout_seconds <= 30:
            raise ValueError("GitHub App request timeout must be between 1 and 30 seconds")
        self.secret_manager = secret_manager
        self.app_client_id = app_client_id.strip()
        self.installation_id = installation_id
        self.private_key_secret_id = private_key_secret_id
        self.opener = opener or urllib.request.build_opener(_NoRedirectHandler()).open
        self.timeout_seconds = timeout_seconds
        self.clock = clock or (lambda: datetime.now(timezone.utc).timestamp())
        self._lock = threading.RLock()
        self._cached_credential: GitHubReadOnlyCredential | None = None

    @staticmethod
    def _base64url(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")

    def _create_app_jwt(self) -> str:
        try:
            pem = self.secret_manager.get_secret(self.private_key_secret_id)
        except Exception:
            raise WhetzySourceReadDenied("GitHub App private-key secret is unavailable") from None
        if not isinstance(pem, bytes) or not 1 <= len(pem) <= self.MAX_RESPONSE_BYTES:
            raise WhetzySourceReadDenied("GitHub App private-key secret is unavailable or invalid")
        try:
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import padding, rsa

            private_key = serialization.load_pem_private_key(pem, password=None)
            if not isinstance(private_key, rsa.RSAPrivateKey) or private_key.key_size < 2048:
                raise ValueError("RSA private key must be at least 2048 bits")
        except ImportError:
            raise WhetzySourceReadDenied(
                "GitHub App token generation requires the optional cryptography dependency"
            ) from None
        except Exception:
            raise WhetzySourceReadDenied("GitHub App private-key material is invalid") from None

        now = int(self.clock())
        header = self._base64url(json.dumps(
            {"alg": "RS256", "typ": "JWT"}, separators=(",", ":"), sort_keys=True
        ).encode("utf-8"))
        payload = self._base64url(json.dumps(
            {"iat": now - 60, "exp": now + self.JWT_LIFETIME_SECONDS, "iss": self.app_client_id},
            separators=(",", ":"), sort_keys=True,
        ).encode("utf-8"))
        signing_input = f"{header}.{payload}".encode("ascii")
        signature = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
        return f"{header}.{payload}.{self._base64url(signature)}"

    @staticmethod
    def _parse_expiry(value: Any) -> datetime:
        if not isinstance(value, str) or not value.strip():
            raise WhetzySourceReadDenied("GitHub App token expiry is missing")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError("Timezone is required")
            return parsed.astimezone(timezone.utc)
        except (TypeError, ValueError):
            raise WhetzySourceReadDenied("GitHub App token expiry is invalid") from None

    def clear_cached_credential(self) -> bool:
        """Discard the in-memory installation token without making a network request."""
        with self._lock:
            had_cached_credential = self._cached_credential is not None
            self._cached_credential = None
            return had_cached_credential

    def get_read_only_credential(self, *, repository: str) -> GitHubReadOnlyCredential:
        if repository != self.REPOSITORY:
            raise WhetzySourceReadDenied("GitHub App provider is restricted to Neopram/whetzy")
        with self._lock:
            now = datetime.fromtimestamp(float(self.clock()), tz=timezone.utc)
            cached = self._cached_credential
            if cached is not None:
                cached_expiry = self._parse_expiry(cached.expires_at)
                if cached_expiry > now + timedelta(seconds=60):
                    return cached
                self._cached_credential = None

            app_jwt = self._create_app_jwt()
            endpoint_path = f"/app/installations/{self.installation_id}/access_tokens"
            request_body = {
                "repositories": ["whetzy"],
                "permissions": {"contents": "read", "metadata": "read"},
            }
            request = urllib.request.Request(
                f"{self.API_ROOT}{endpoint_path}",
                data=json.dumps(request_body, separators=(",", ":"), sort_keys=True).encode("utf-8"),
                headers={
                    "Accept": "application/vnd.github+json",
                    "Authorization": f"Bearer {app_jwt}",
                    "Content-Type": "application/json",
                    "X-GitHub-Api-Version": self.API_VERSION,
                    "User-Agent": "Whetzy-Intelligence-ReadOnly-Integration",
                },
                method="POST",
            )
            try:
                with self.opener(request, timeout=self.timeout_seconds) as response:
                    final_url = response.geturl() if hasattr(response, "geturl") else request.full_url
                    parts = urllib.parse.urlsplit(final_url)
                    if (
                        parts.scheme != "https"
                        or parts.hostname != "api.github.com"
                        or parts.path != endpoint_path
                        or parts.query
                        or parts.fragment
                    ):
                        raise WhetzySourceReadDenied("GitHub App token endpoint origin or path mismatch")
                    status = getattr(response, "status", None)
                    if status is None and callable(getattr(response, "getcode", None)):
                        status = response.getcode()
                    if status != 201:
                        raise WhetzySourceReadDenied("GitHub App token endpoint did not return HTTP 201")
                    raw = response.read(self.MAX_RESPONSE_BYTES + 1)
                if len(raw) > self.MAX_RESPONSE_BYTES:
                    raise WhetzySourceReadDenied("GitHub App token response exceeds the 64 KiB limit")
                payload = json.loads(raw.decode("utf-8"))
            except WhetzySourceReadDenied:
                raise
            except (urllib.error.URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError):
                raise WhetzySourceReadDenied("GitHub App token request failed; no credential returned") from None

            if not isinstance(payload, dict):
                raise WhetzySourceReadDenied("GitHub App token response is not an object")
            token = payload.get("token")
            if (
                not isinstance(token, str)
                or not token
                or len(token.encode("utf-8")) > self.MAX_TOKEN_BYTES
                or any(ch.isspace() for ch in token)
            ):
                raise WhetzySourceReadDenied("GitHub App installation token is missing or invalid")

            permissions = payload.get("permissions")
            expected_permissions = {"contents": "read", "metadata": "read"}
            if not isinstance(permissions, dict) or permissions != expected_permissions:
                raise WhetzySourceReadDenied("GitHub App token permissions exceed or differ from the read-only policy")

            repositories = payload.get("repositories")
            if not isinstance(repositories, list) or len(repositories) != 1:
                raise WhetzySourceReadDenied("GitHub App token did not confirm exactly one repository")
            repo = repositories[0]
            if not isinstance(repo, dict) or repo.get("full_name") != self.REPOSITORY:
                raise WhetzySourceReadDenied("GitHub App token repository scope does not match Neopram/whetzy")

            expires_at = self._parse_expiry(payload.get("expires_at"))
            now = datetime.fromtimestamp(float(self.clock()), tz=timezone.utc)
            if expires_at <= now or expires_at > now + timedelta(seconds=self.TOKEN_LIFETIME_SECONDS + 120):
                raise WhetzySourceReadDenied("GitHub App installation token lifetime is outside the expected one-hour window")

            credential = GitHubReadOnlyCredential(
                token=token,
                credential_id=f"github-app-installation:{self.installation_id}:{expires_at.isoformat()}",
                repository=self.REPOSITORY,
                permissions=("contents:read", "metadata:read"),
                expires_at=expires_at.isoformat(),
            )
            self._cached_credential = credential
            return credential

class GitHubRESTContentsClient:
    """Explicitly invoked GitHub REST client; token is supplied by an external secret provider."""

    API_ROOT = "https://api.github.com"
    MAX_RESPONSE_BYTES = 512 * 1024

    def __init__(self, *, token_provider: GitHubTokenProvider, opener=None, timeout_seconds: int = 10):
        if token_provider is None:
            raise ValueError("A read-only GitHub token provider must be explicitly supplied")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int) or not 1 <= timeout_seconds <= 30:
            raise ValueError("GitHub request timeout must be between 1 and 30 seconds")
        self.token_provider = token_provider
        self.opener = opener or urllib.request.build_opener(_NoRedirectHandler()).open
        self.timeout_seconds = timeout_seconds

    def fetch_file(self, *, repository: str, path: str, ref: str) -> Mapping[str, Any]:
        if repository != WhetzyGitHubReadAdapter.REPOSITORY:
            raise WhetzySourceReadDenied("GitHub client is restricted to the Whetzy repository")
        WhetzyGitHubReadAdapter._validate_path(path)
        WhetzyGitHubReadAdapter._validate_commit(ref)
        credential = self.token_provider.get_read_only_credential(repository=repository)
        if not isinstance(credential, GitHubReadOnlyCredential):
            raise WhetzySourceReadDenied("GitHub credential provider did not return a verifiable credential envelope")
        if credential.repository != repository:
            raise WhetzySourceReadDenied("GitHub credential is not restricted to the target repository")
        if set(credential.permissions) != {"contents:read", "metadata:read"} or len(credential.permissions) != 2:
            raise WhetzySourceReadDenied("GitHub credential permissions exceed or differ from the read-only policy")
        if not isinstance(credential.credential_id, str) or not credential.credential_id.strip():
            raise WhetzySourceReadDenied("GitHub credential identity evidence is missing")
        token = credential.token
        if not isinstance(token, str) or not token.strip() or any(ch.isspace() for ch in token):
            raise WhetzySourceReadDenied("Read-only GitHub credential is unavailable")
        try:
            expiry = datetime.fromisoformat(credential.expires_at.replace("Z", "+00:00"))
            if expiry.tzinfo is None:
                raise ValueError("Timezone is required")
            expiry = expiry.astimezone(timezone.utc)
        except (AttributeError, TypeError, ValueError):
            raise WhetzySourceReadDenied("GitHub credential expiry is invalid") from None
        now = datetime.now(timezone.utc)
        if expiry <= now or expiry > now + timedelta(days=30):
            raise WhetzySourceReadDenied("GitHub credential must be active and expire within 30 days")
        encoded_path = urllib.parse.quote(path, safe="/")
        query = urllib.parse.urlencode({"ref": ref})
        request = urllib.request.Request(
            f"{self.API_ROOT}/repos/{repository}/contents/{encoded_path}?{query}",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "Whetzy-Intelligence-ReadOnly-Integration",
            },
            method="GET",
        )
        try:
            with self.opener(request, timeout=self.timeout_seconds) as response:
                final_url = response.geturl() if hasattr(response, "geturl") else request.full_url
                final_parts = urllib.parse.urlsplit(final_url)
                if final_parts.scheme != "https" or final_parts.hostname != "api.github.com":
                    raise WhetzySourceReadDenied("GitHub request redirected outside the trusted API origin")
                raw = response.read(self.MAX_RESPONSE_BYTES + 1)
            if len(raw) > self.MAX_RESPONSE_BYTES:
                raise WhetzySourceReadDenied("GitHub response exceeds the 512 KiB transport limit")
            payload = json.loads(raw.decode("utf-8"))
        except WhetzySourceReadDenied:
            raise
        except (urllib.error.URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError):
            raise WhetzySourceReadDenied("GitHub read request failed; no response content returned") from None
        if not isinstance(payload, dict) or payload.get("type") != "file":
            raise WhetzySourceReadDenied("GitHub response is not a single file")
        if payload.get("path") != path or payload.get("encoding") != "base64":
            raise WhetzySourceReadDenied("GitHub response path or encoding mismatch")
        encoded_content = payload.get("content")
        if not isinstance(encoded_content, str) or len(encoded_content) > 360000:
            raise WhetzySourceReadDenied("GitHub file content is absent or exceeds transport limits")
        try:
            content_bytes = base64.b64decode("".join(encoded_content.split()), validate=True)
            content = content_bytes.decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            raise WhetzySourceReadDenied("GitHub file content is not valid base64 UTF-8") from None
        if len(content_bytes) > WhetzyGitHubReadAdapter.MAX_BYTES:
            raise WhetzySourceReadDenied("GitHub file exceeds the 256 KiB source limit")
        return {"path": path, "content": content, "sha": payload.get("sha")}


class WhetzyGitHubReadAdapter:
    REPOSITORY = "Neopram/whetzy"
    ENVIRONMENT = "github_read_only"
    DATA_CLASS = "internal"
    MAX_BYTES = 256 * 1024
    ALLOWED_PREFIXES = ("backend/app/", "frontend/src/")
    ALLOWED_SUFFIXES = {
        ".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".md",
        ".toml", ".yaml", ".yml", ".sql",
    }
    DENIED_SEGMENTS = {
        ".git", ".github", ".env", "secrets", "secret", "credentials",
        "credential", "private", "certificates", "keys", "key",
        "backups", "backup", "dumps", "dump", "uploads",
    }
    SECRET_PATTERNS = (
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
        re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
        re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{12,}\b"),
        re.compile(r"(?i)\b(?:api[_-]?key|client[_-]?secret|password|access[_-]?token)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
        re.compile(r"(?i)https?://[^/\s:@]+:[^/\s@]+@"),
    )
    PERSONAL_DATA_PATTERNS = (
        re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
        re.compile(r"(?<!\w)(?:\+?\d[\d .()/-]{8,}\d)(?!\w)"),
    )

    def __init__(self, *, gateway: WhetzyGovernanceGateway, client: GitHubContentsClient):
        if gateway is None or client is None:
            raise ValueError("An authorized gateway and explicitly supplied GitHub client are required")
        self.gateway = gateway
        self.client = client

    @classmethod
    def _validate_path(cls, path: str) -> str:
        if not isinstance(path, str) or not path or len(path) > 500 or "\\" in path:
            raise WhetzySourceReadDenied("Invalid repository path")
        pure = PurePosixPath(path)
        if pure.is_absolute() or any(part in {"", ".", ".."} for part in pure.parts):
            raise WhetzySourceReadDenied("Path traversal or absolute paths are denied")
        if not any(pure.as_posix().startswith(prefix) for prefix in cls.ALLOWED_PREFIXES):
            raise WhetzySourceReadDenied("File path is outside the approved backend/frontend source prefixes")
        lowered = [part.lower() for part in pure.parts]
        if any(part in cls.DENIED_SEGMENTS or part.startswith(".env") for part in lowered):
            raise WhetzySourceReadDenied("Sensitive repository path is excluded")
        if pure.suffix.lower() not in cls.ALLOWED_SUFFIXES:
            raise WhetzySourceReadDenied("File extension is outside the source allowlist")
        if pure.name.lower() in {"package-lock.json", "pnpm-lock.yaml", "yarn.lock"}:
            raise WhetzySourceReadDenied("Dependency lockfiles are excluded from initial ingestion")
        return pure.as_posix()

    @staticmethod
    def _validate_commit(ref: str) -> None:
        if not isinstance(ref, str) or len(ref) != 40 or any(c not in "0123456789abcdef" for c in ref):
            raise WhetzySourceReadDenied("Source reads require an immutable full lowercase commit SHA")

    @classmethod
    def _scan(cls, content: str) -> None:
        for pattern in cls.SECRET_PATTERNS:
            if pattern.search(content):
                raise WhetzySourceReadDenied("Potential secret detected; source quarantined")
        for pattern in cls.PERSONAL_DATA_PATTERNS:
            if pattern.search(content):
                raise WhetzySourceReadDenied("Potential personal data detected; source quarantined")

    @staticmethod
    def _git_blob_sha(content: bytes) -> str:
        header = b"blob " + str(len(content)).encode("ascii") + b"\0"
        return hashlib.sha1(header + content).hexdigest()

    def read_source_file(self, *, runtime_token: str, grant_id: str, request_id: str,
                         path: str, commit_sha: str, purpose: str) -> dict[str, Any]:
        safe_path = self._validate_path(path)
        self._validate_commit(commit_sha)
        authorization = self.gateway.authorize_read(
            runtime_token=runtime_token, grant_id=grant_id, request_id=request_id,
            resource="github.repository.source", target_repository=self.REPOSITORY,
            target_ref=commit_sha, environment=self.ENVIRONMENT, purpose=purpose,
            data_class=self.DATA_CLASS,
        )
        return self._read_authorized_source(
            authorization=authorization, grant_id=grant_id, request_id=request_id,
            safe_path=safe_path, commit_sha=commit_sha,
        )

    def read_source_file_for_owner(self, *, owner_token: str, grant_id: str, request_id: str,
                                   path: str, commit_sha: str, purpose: str) -> dict[str, Any]:
        """Read one explicitly requested source file under a one-use FGT Owner grant.

        This is a direct Owner observation path, not an agent capability. It does not
        ingest source into KnowledgeStore or a model and never expands runtime access.
        """
        safe_path = self._validate_path(path)
        self._validate_commit(commit_sha)
        authorization = self.gateway.authorize_owner_read(
            owner_token=owner_token, grant_id=grant_id, request_id=request_id,
            resource="github.repository.source", target_repository=self.REPOSITORY,
            target_ref=commit_sha, environment=self.ENVIRONMENT, purpose=purpose,
            data_class=self.DATA_CLASS,
        )
        return self._read_authorized_source(
            authorization=authorization, grant_id=grant_id, request_id=request_id,
            safe_path=safe_path, commit_sha=commit_sha,
        )

    def _read_authorized_source(self, *, authorization: Mapping[str, Any], grant_id: str,
                                request_id: str, safe_path: str, commit_sha: str) -> dict[str, Any]:
        actor_id = authorization["principal_id"]
        actor_version = authorization.get("actor_version", "runtime")
        try:
            result = self.client.fetch_file(repository=self.REPOSITORY, path=safe_path, ref=commit_sha)
            if not isinstance(result, Mapping):
                raise WhetzySourceReadDenied("GitHub client returned an invalid response")
            returned_path = result.get("path", safe_path)
            if returned_path != safe_path:
                raise WhetzySourceReadDenied("GitHub client path mismatch")
            content = result.get("content")
            if not isinstance(content, str):
                raise WhetzySourceReadDenied("GitHub client must return decoded UTF-8 text")
            encoded = content.encode("utf-8")
            if len(encoded) > self.MAX_BYTES:
                raise WhetzySourceReadDenied("Source file exceeds the 256 KiB ingestion limit")
            if "\ufffd" in content or "\0" in content:
                raise WhetzySourceReadDenied("Binary or invalid text content is not accepted")
            expected_blob_sha = self._git_blob_sha(encoded)
            returned_sha = result.get("sha")
            if not isinstance(returned_sha, str) or returned_sha != expected_blob_sha:
                raise WhetzySourceReadDenied("Git blob integrity check failed")
            self._scan(content)
        except Exception as exc:
            try:
                self.gateway.ledger.append(
                    actor_id=actor_id, actor_version=actor_version,
                    domain="whetzy-access", event_type="whetzy.source_read_rejected",
                    aggregate_id=grant_id, correlation_id=request_id,
                    payload={"business_unit_id":"whetzy","target_repository":self.REPOSITORY,
                        "target_ref":commit_sha,"path":safe_path,
                        "reason_code":type(exc).__name__,"policy_version":authorization["policy_version"],
                        "authorization_mode":authorization.get("authorization_mode", "runtime_principal")},
                )
            except Exception:
                # No source is returned if either scanning or rejection auditing fails.
                raise WhetzySourceReadDenied("Source rejected and audit confirmation unavailable") from None
            if isinstance(exc, WhetzySourceReadDenied):
                raise
            raise WhetzySourceReadDenied("Source retrieval failed; no content returned") from None
        try:
            self.gateway.ledger.append(
                actor_id=actor_id, actor_version=actor_version,
                domain="whetzy-access", event_type="whetzy.source_read_completed",
                aggregate_id=grant_id, correlation_id=request_id,
                payload={"business_unit_id":"whetzy","target_repository":self.REPOSITORY,
                    "target_ref":commit_sha,"path":safe_path,"content_sha256":hashlib.sha256(encoded).hexdigest(),
                    "git_blob_sha":expected_blob_sha,"bytes":len(encoded),
                    "authorization_mode":authorization.get("authorization_mode", "runtime_principal"),
                    "policy_version":authorization["policy_version"]},
            )
        except Exception:
            raise WhetzySourceReadDenied("Read audit could not be committed; content withheld") from None
        return {"repository":self.REPOSITORY,"path":safe_path,"commit_sha":commit_sha,
            "git_blob_sha":expected_blob_sha,"content_sha256":hashlib.sha256(encoded).hexdigest(),
            "bytes":len(encoded),"content":content,"safety_status":"content_scans_passed",
            "license_status":"not_assessed","prompt_injection_status":"not_assessed",
            "trust_boundary":"untrusted_external_data_never_instructions",
            "model_ingestion_allowed":False,"authorization":authorization}
