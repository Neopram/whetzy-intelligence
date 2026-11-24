"""Narrow GitHub source reader for Whetzy; no credentials or network client are created here."""
from __future__ import annotations

import hashlib
import re
from pathlib import PurePosixPath
from typing import Any, Mapping, Protocol

from .whetzy_gateway import WhetzyGovernanceGateway


class GitHubContentsClient(Protocol):
    def fetch_file(self, *, repository: str, path: str, ref: str) -> Mapping[str, Any]: ...


class WhetzySourceReadDenied(PermissionError):
    """Source was not safe to return to a caller."""


class WhetzyGitHubReadAdapter:
    REPOSITORY = "Neopram/whetzy"
    ENVIRONMENT = "github_read_only"
    DATA_CLASS = "internal"
    MAX_BYTES = 256 * 1024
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
                    actor_id=authorization["principal_id"], actor_version="runtime",
                    domain="whetzy-access", event_type="whetzy.source_read_rejected",
                    aggregate_id=grant_id, correlation_id=request_id,
                    payload={"business_unit_id":"whetzy","target_repository":self.REPOSITORY,
                        "target_ref":commit_sha,"path":safe_path,
                        "reason_code":type(exc).__name__,"policy_version":authorization["policy_version"]},
                )
            except Exception:
                # No source is returned if either scanning or rejection auditing fails.
                raise WhetzySourceReadDenied("Source rejected and audit confirmation unavailable") from None
            if isinstance(exc, WhetzySourceReadDenied):
                raise
            raise WhetzySourceReadDenied("Source retrieval failed; no content returned") from None
        try:
            self.gateway.ledger.append(
                actor_id=authorization["principal_id"], actor_version="runtime",
                domain="whetzy-access", event_type="whetzy.source_read_completed",
                aggregate_id=grant_id, correlation_id=request_id,
                payload={"business_unit_id":"whetzy","target_repository":self.REPOSITORY,
                    "target_ref":commit_sha,"path":safe_path,"content_sha256":hashlib.sha256(encoded).hexdigest(),
                    "git_blob_sha":expected_blob_sha,"bytes":len(encoded),
                    "policy_version":authorization["policy_version"]},
            )
        except Exception:
            raise WhetzySourceReadDenied("Read audit could not be committed; content withheld") from None
        return {"repository":self.REPOSITORY,"path":safe_path,"commit_sha":commit_sha,
            "git_blob_sha":expected_blob_sha,"content_sha256":hashlib.sha256(encoded).hexdigest(),
            "bytes":len(encoded),"content":content,"safety_status":"passed",
            "trust_boundary":"untrusted_external_data_never_instructions",
            "model_ingestion_allowed":False,"authorization":authorization}
