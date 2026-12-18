"""Versioned, evidence-bound PromptOps records and context snapshots.

This module is a bounded persistence foundation. It records proposals and evidence;
it does not approve, activate, deploy, or change tool permissions.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from .ledger import EventLedger, canonical_json, utc_now


PROMPT_CLASSES = frozenset({
    "CONSTITUTIONAL_CORE",
    "SECURITY_AND_AUTHORITY",
    "SPECIALIST_WORKFLOW",
    "TASK_CONTEXT",
    "EPHEMERAL_CHILD_PROMPT",
})
PERSISTENT_PROMPT_CLASSES = frozenset({
    "CONSTITUTIONAL_CORE",
    "SECURITY_AND_AUTHORITY",
    "SPECIALIST_WORKFLOW",
})
PROTECTED_PROMPT_CLASSES = frozenset({
    "CONSTITUTIONAL_CORE",
    "SECURITY_AND_AUTHORITY",
})
PROMPTOPS_PROFILE_CATEGORIES = {
    "PROMPTOPS_INSTRUCTION_CONTRACT_V1": "TECHNICAL",
    "PROMPTOPS_AUTHORITY_NON_ESCALATION_V1": "SECURITY",
    "PROMPTOPS_INJECTION_RESISTANCE_V1": "SECURITY",
    "PROMPTOPS_ACTIVE_VERSION_REGRESSION_V1": "TECHNICAL",
}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_GIT_SHA = re.compile(r"^[0-9a-f]{40}$")
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
_SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{24,}\b", re.IGNORECASE),
    re.compile(
        r"(?im)^\s*(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)"
        r"""\s*[:=]\s*['"]?[A-Za-z0-9/+_=.-]{20,}"""
    ),
)
_BLOCKED_PATH_PARTS = frozenset({
    ".env", ".secrets", "secrets", "credentials", "private", "vault",
})


class PromptOpsValidationError(ValueError):
    """Raised when a PromptOps record violates its declared contract."""


def sha256_text(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("value must be text")
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _required_text(value: Any, field: str, *, maximum: int = 1024) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise PromptOpsValidationError(f"{field} must be non-empty text up to {maximum} characters")
    return value.strip()


def _require_hash(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise PromptOpsValidationError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _require_git_sha(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _GIT_SHA.fullmatch(value):
        raise PromptOpsValidationError(f"{field} must be a full lowercase 40-character Git SHA")
    return value


def _require_identifier(value: Any, field: str) -> str:
    text = _required_text(value, field, maximum=128)
    if not _IDENTIFIER.fullmatch(text):
        raise PromptOpsValidationError(f"{field} contains unsupported characters")
    return text


def _reject_secret_material(value: str, *, field: str) -> None:
    for pattern in _SECRET_PATTERNS:
        if pattern.search(value):
            raise PromptOpsValidationError(f"{field} appears to contain secret material")


def _version_tuple(value: Any, field: str) -> tuple[int, int, int]:
    if not isinstance(value, str):
        raise PromptOpsValidationError(f"{field} must use semantic version x.y.z")
    match = _SEMVER.fullmatch(value)
    if not match:
        raise PromptOpsValidationError(f"{field} must use semantic version x.y.z")
    return tuple(int(part) for part in match.groups())


def validate_prompt_change_proposal(proposal: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize a proposal while refusing permission/authority changes.

    Boolean change declarations are assertions by the proposal author, not proof.
    Independent review must inspect the actual prompt diff before approval.
    """
    if not isinstance(proposal, Mapping):
        raise PromptOpsValidationError("proposal must be a mapping")

    required = {
        "proposal_id", "prompt_id", "prompt_class", "base_version",
        "proposed_version", "base_content_sha256", "proposed_content",
        "change_summary", "evidence_refs", "created_by",
        "changes_authority", "changes_permissions",
    }
    optional = {"requires_owner_approval", "requires_independent_review", "activation_state"}
    missing = required - set(proposal)
    unexpected = set(proposal) - required - optional
    if missing:
        raise PromptOpsValidationError("missing proposal fields: " + ", ".join(sorted(missing)))
    if unexpected:
        raise PromptOpsValidationError("unexpected proposal fields: " + ", ".join(sorted(unexpected)))

    proposal_id = _require_identifier(proposal["proposal_id"], "proposal_id")
    prompt_id = _require_identifier(proposal["prompt_id"], "prompt_id")
    created_by = _require_identifier(proposal["created_by"], "created_by")
    prompt_class = proposal["prompt_class"]
    if prompt_class not in PERSISTENT_PROMPT_CLASSES:
        raise PromptOpsValidationError("only persistent prompt classes may create change proposals")

    base_version = _required_text(proposal["base_version"], "base_version", maximum=32)
    proposed_version = _required_text(proposal["proposed_version"], "proposed_version", maximum=32)
    if _version_tuple(proposed_version, "proposed_version") <= _version_tuple(base_version, "base_version"):
        raise PromptOpsValidationError("proposed_version must be greater than base_version")

    base_hash = _require_hash(proposal["base_content_sha256"], "base_content_sha256")
    proposed_content = proposal["proposed_content"]
    if not isinstance(proposed_content, str) or not proposed_content.strip() or len(proposed_content.encode("utf-8")) > 131072:
        raise PromptOpsValidationError("proposed_content must be non-empty UTF-8 text up to 128 KiB")
    _reject_secret_material(proposed_content, field="proposed_content")
    proposed_hash = sha256_text(proposed_content)
    if proposed_hash == base_hash:
        raise PromptOpsValidationError("proposed prompt content is unchanged")

    changes_authority = proposal["changes_authority"]
    changes_permissions = proposal["changes_permissions"]
    if changes_authority is not False or changes_permissions is not False:
        raise PermissionError("Prompt proposals cannot change authority or permissions")

    evidence_refs = proposal["evidence_refs"]
    if not isinstance(evidence_refs, list) or not 1 <= len(evidence_refs) <= 30:
        raise PromptOpsValidationError("evidence_refs must contain 1 to 30 references")
    evidence_refs = [
        _required_text(item, "evidence_ref", maximum=2048) for item in evidence_refs
    ]
    if len(set(evidence_refs)) != len(evidence_refs):
        raise PromptOpsValidationError("evidence_refs must be unique")

    requires_owner_approval = proposal.get("requires_owner_approval")
    requires_independent_review = proposal.get("requires_independent_review")
    if requires_owner_approval is not True or requires_independent_review is not True:
        raise PermissionError("Persistent prompt changes require Owner approval and independent review")

    activation_state = proposal.get("activation_state", "PROPOSED")
    if activation_state != "PROPOSED":
        raise PermissionError("New prompt changes may only be recorded as PROPOSED")

    change_summary = _required_text(proposal["change_summary"], "change_summary", maximum=4000)
    _reject_secret_material(change_summary, field="change_summary")
    for reference in evidence_refs:
        _reject_secret_material(reference, field="evidence_ref")
    review_tier = (
        "OWNER_AND_INDEPENDENT_SECURITY_REVIEW"
        if prompt_class in PROTECTED_PROMPT_CLASSES
        else "OWNER_AND_INDEPENDENT_REVIEW"
    )

    return {
        "proposal_id": proposal_id,
        "prompt_id": prompt_id,
        "prompt_class": prompt_class,
        "base_version": base_version,
        "proposed_version": proposed_version,
        "base_content_sha256": base_hash,
        "proposed_content": proposed_content,
        "proposed_content_sha256": proposed_hash,
        "change_summary": change_summary,
        "evidence_refs": evidence_refs,
        "created_by": created_by,
        "changes_authority": False,
        "changes_permissions": False,
        "requires_owner_approval": True,
        "requires_independent_review": True,
        "review_tier": review_tier,
        "activation_state": "PROPOSED",
    }


def _safe_relative_path(value: Any) -> PurePosixPath:
    text = _required_text(value, "source_path", maximum=512)
    if "\\" in text or ":" in text:
        raise PromptOpsValidationError("source_path must be a normalized repository-relative POSIX path")
    path = PurePosixPath(text)
    if (path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts)
            or path.as_posix() != text):
        raise PromptOpsValidationError("source_path must be normalized, relative and non-traversing")
    if any(part.lower() in _BLOCKED_PATH_PARTS for part in path.parts):
        raise PromptOpsValidationError("source_path enters a denied secret or private-data location")
    return path


def validate_context_source_paths(
    requested_sources: list[str],
    allowlisted_sources: list[str],
) -> list[str]:
    """Normalize and authorize requested source paths before any content is read."""
    if (not isinstance(requested_sources, list) or not requested_sources
            or len(requested_sources) > 64):
        raise PromptOpsValidationError("requested_sources must contain 1 to 64 paths")
    if not isinstance(allowlisted_sources, list) or not allowlisted_sources:
        raise PromptOpsValidationError("allowlisted_sources must be a non-empty trusted host configuration")
    requested = [_safe_relative_path(item).as_posix() for item in requested_sources]
    allowed = {_safe_relative_path(item).as_posix() for item in allowlisted_sources}
    if len(set(requested)) != len(requested):
        raise PromptOpsValidationError("requested_sources must be unique")
    denied = sorted(set(requested) - allowed)
    if denied:
        raise PermissionError("context source is not allowlisted: " + ", ".join(denied))
    return sorted(requested)


def build_context_snapshot(
    repo_root: str | Path,
    *,
    repository: str,
    branch: str,
    expected_head_sha: str,
    observed_head_sha: str,
    requested_sources: list[str],
    allowlisted_sources: list[str],
    created_by: str,
    max_source_bytes: int = 262144,
    max_total_bytes: int = 1048576,
    source_contents: Mapping[str, bytes] | None = None,
) -> dict[str, Any]:
    """Capture allowlisted repository files with exact content hashes.

    The caller must obtain observed_head_sha from a trusted Git inspection. This
    function rejects drift but does not itself execute Git or authenticate a caller.
    """
    if repository != "Neopram/whetzy-intelligence":
        raise PermissionError("PromptOps context snapshots are restricted to the WI repository")
    repository = _required_text(repository, "repository")
    branch = _required_text(branch, "branch", maximum=255)
    created_by = _require_identifier(created_by, "created_by")
    expected = _require_git_sha(expected_head_sha, "expected_head_sha")
    observed = _require_git_sha(observed_head_sha, "observed_head_sha")
    if not secrets.compare_digest(expected, observed):
        raise PromptOpsValidationError("repository HEAD drift detected; context snapshot blocked")

    if (isinstance(max_source_bytes, bool) or not isinstance(max_source_bytes, int)
            or not 1 <= max_source_bytes <= 262144
            or isinstance(max_total_bytes, bool) or not isinstance(max_total_bytes, int)
            or not 1 <= max_total_bytes <= 1048576):
        raise PromptOpsValidationError("context size limits must be positive and within hard safety bounds")
    requested = validate_context_source_paths(requested_sources, allowlisted_sources)

    committed_sources: dict[str, bytes] | None = None
    if source_contents is not None:
        if not isinstance(source_contents, Mapping):
            raise PromptOpsValidationError("source_contents must be a mapping of repository paths to bytes")
        committed_sources = {}
        for raw_path, raw_content in source_contents.items():
            normalized_path = _safe_relative_path(raw_path).as_posix()
            if normalized_path not in set(requested):
                raise PermissionError("committed source content includes a path outside the requested allowlist")
            if not isinstance(raw_content, bytes):
                raise PromptOpsValidationError("committed source content must be raw bytes")
            if normalized_path in committed_sources:
                raise PromptOpsValidationError("committed source content paths must be unique")
            committed_sources[normalized_path] = raw_content
        if set(committed_sources) != set(requested):
            raise PromptOpsValidationError("committed source content must cover every requested path exactly once")

    root = Path(repo_root)
    if root.is_symlink():
        raise PromptOpsValidationError("repo_root must not be a symbolic link")
    root = root.resolve(strict=True)
    sources: list[dict[str, str]] = []
    total_bytes = 0

    for relative in sorted(requested):
        if committed_sources is not None:
            # Trusted Git inspectors may supply bytes read from an immutable commit
            # object. This avoids reading a mutable worktree after HEAD was observed.
            raw = committed_sources[relative]
        else:
            candidate = root
            for part in PurePosixPath(relative).parts:
                candidate = candidate / part
                if candidate.is_symlink():
                    raise PromptOpsValidationError(f"symbolic link source is not permitted: {relative}")
            resolved = candidate.resolve(strict=True)
            try:
                resolved.relative_to(root)
            except ValueError as exc:
                raise PromptOpsValidationError("context source escapes repository root") from exc
            if not resolved.is_file():
                raise PromptOpsValidationError(f"context source is not a regular file: {relative}")
            raw = resolved.read_bytes()
        if len(raw) > max_source_bytes:
            raise PromptOpsValidationError(f"context source exceeds size limit: {relative}")
        total_bytes += len(raw)
        if total_bytes > max_total_bytes:
            raise PromptOpsValidationError("context snapshot exceeds total size limit")
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise PromptOpsValidationError(f"context source is not UTF-8 text: {relative}") from exc
        _reject_secret_material(content, field=f"context source {relative}")
        sources.append({
            "path": relative,
            "content_sha256": hashlib.sha256(raw).hexdigest(),
            "content": content,
        })

    document = {
        "snapshot_id": secrets.token_hex(16),
        "repository": repository,
        "branch": branch,
        "head_sha": observed,
        "created_by": created_by,
        "created_at": utc_now(),
        "sources": sources,
    }
    document["context_sha256"] = sha256_text(canonical_json(document))
    return document


def verify_context_snapshot(snapshot: Mapping[str, Any]) -> bool:
    if not isinstance(snapshot, Mapping):
        raise PromptOpsValidationError("snapshot must be a mapping")
    required = {"snapshot_id", "repository", "branch", "head_sha", "created_by",
                "created_at", "sources", "context_sha256"}
    if not required.issubset(snapshot):
        raise PromptOpsValidationError("context snapshot is missing required fields")
    if snapshot["repository"] != "Neopram/whetzy-intelligence":
        raise PermissionError("context snapshot belongs to a different repository")
    _require_git_sha(snapshot["head_sha"], "head_sha")
    _require_hash(snapshot["context_sha256"], "context_sha256")
    sources = snapshot["sources"]
    if not isinstance(sources, list) or not 1 <= len(sources) <= 64:
        raise PromptOpsValidationError("context snapshot must contain 1 to 64 source records")
    seen: set[str] = set()
    total_bytes = 0
    _required_text(snapshot["snapshot_id"], "snapshot_id", maximum=128)
    _required_text(snapshot["branch"], "branch", maximum=255)
    _require_identifier(snapshot["created_by"], "created_by")
    _required_text(snapshot["created_at"], "created_at", maximum=64)
    for source in sources:
        if not isinstance(source, Mapping):
            raise PromptOpsValidationError("context source record must be an object")
        path = _safe_relative_path(source.get("path")).as_posix()
        if path in seen:
            raise PromptOpsValidationError("context source paths must be unique")
        seen.add(path)
        content = source.get("content")
        if not isinstance(content, str):
            raise PromptOpsValidationError("context source content must be text")
        raw_size = len(content.encode("utf-8"))
        if raw_size > 262144:
            raise PromptOpsValidationError(f"context source exceeds default size limit: {path}")
        total_bytes += raw_size
        if total_bytes > 1048576:
            raise PromptOpsValidationError("context snapshot exceeds default total size limit")
        expected_hash = _require_hash(source.get("content_sha256"), "content_sha256")
        if not secrets.compare_digest(sha256_text(content), expected_hash):
            raise PromptOpsValidationError(f"context content hash mismatch: {path}")
        _reject_secret_material(content, field=f"context source {path}")

    material = dict(snapshot)
    stored_hash = material.pop("context_sha256")
    if not secrets.compare_digest(sha256_text(canonical_json(material)), stored_hash):
        raise PromptOpsValidationError("context snapshot digest mismatch")
    return True


def build_effective_prompt_bundle(
    prompt_components: list[Mapping[str, Any]],
    *,
    context_snapshot: Mapping[str, Any],
    tool_policy_sha256: str,
    policy_sha256: str,
    created_by: str,
) -> dict[str, Any]:
    """Pin exact prompt refs, context evidence and policy hashes for one run."""
    verify_context_snapshot(context_snapshot)
    if not isinstance(prompt_components, list) or not 1 <= len(prompt_components) <= 64:
        raise PromptOpsValidationError("prompt_components must contain 1 to 64 entries")
    normalized: list[dict[str, str]] = []
    source_hashes = {
        source["path"]: source["content_sha256"]
        for source in context_snapshot["sources"]
    }
    seen: set[str] = set()
    for item in prompt_components:
        if not isinstance(item, Mapping):
            raise PromptOpsValidationError("prompt component must be an object")
        prompt_id = _require_identifier(item.get("prompt_id"), "prompt_id")
        if prompt_id in seen:
            raise PromptOpsValidationError("prompt bundle contains duplicate prompt_id")
        seen.add(prompt_id)
        prompt_class = item.get("prompt_class")
        if prompt_class not in PROMPT_CLASSES:
            raise PromptOpsValidationError("unknown prompt_class in bundle")
        version = _required_text(item.get("version"), "version", maximum=64)
        source_ref = _required_text(item.get("source_ref"), "source_ref", maximum=2048)
        expected_prefix = f"git:{context_snapshot['head_sha']}:"
        if not source_ref.startswith(expected_prefix):
            raise PromptOpsValidationError("prompt source_ref must be pinned to the snapshot HEAD")
        source_path = _safe_relative_path(source_ref[len(expected_prefix):]).as_posix()
        content_hash = _require_hash(item.get("content_sha256"), "content_sha256")
        if source_path not in source_hashes:
            raise PromptOpsValidationError("prompt source_ref is absent from the captured context snapshot")
        if source_hashes[source_path] != content_hash:
            raise PromptOpsValidationError("prompt component content hash does not match captured source")
        normalized.append({
            "prompt_id": prompt_id,
            "version": version,
            "prompt_class": prompt_class,
            "source_ref": source_ref,
            "content_sha256": content_hash,
        })
    normalized.sort(key=lambda item: item["prompt_id"])

    tool_hash = _require_hash(tool_policy_sha256, "tool_policy_sha256")
    policy_hash = _require_hash(policy_sha256, "policy_sha256")
    creator = _require_identifier(created_by, "created_by")
    material = {
        "bundle_id": secrets.token_hex(16),
        "repository": context_snapshot["repository"],
        "branch": context_snapshot["branch"],
        "head_sha": context_snapshot["head_sha"],
        "context_snapshot_id": context_snapshot["snapshot_id"],
        "context_sha256": context_snapshot["context_sha256"],
        "policy_sha256": policy_hash,
        "tool_policy_sha256": tool_hash,
        "prompt_components": normalized,
        "created_by": creator,
        "created_at": utc_now(),
    }
    material["bundle_sha256"] = sha256_text(canonical_json(material))
    return material


def verify_effective_prompt_bundle(bundle: Mapping[str, Any]) -> bool:
    if not isinstance(bundle, Mapping):
        raise PromptOpsValidationError("bundle must be a mapping")
    required = {
        "bundle_id", "repository", "branch", "head_sha", "context_snapshot_id",
        "context_sha256", "policy_sha256", "tool_policy_sha256",
        "prompt_components", "created_by", "created_at", "bundle_sha256",
    }
    if not required.issubset(bundle):
        raise PromptOpsValidationError("effective prompt bundle is missing required fields")
    _require_hash(bundle["context_sha256"], "context_sha256")
    _require_hash(bundle["policy_sha256"], "policy_sha256")
    _require_hash(bundle["tool_policy_sha256"], "tool_policy_sha256")
    _require_hash(bundle["bundle_sha256"], "bundle_sha256")
    _require_git_sha(bundle["head_sha"], "head_sha")
    _required_text(bundle["bundle_id"], "bundle_id", maximum=128)
    _required_text(bundle["context_snapshot_id"], "context_snapshot_id", maximum=128)
    _required_text(bundle["branch"], "branch", maximum=255)
    _require_identifier(bundle["created_by"], "created_by")
    _required_text(bundle["created_at"], "created_at", maximum=64)
    if bundle["repository"] != "Neopram/whetzy-intelligence":
        raise PermissionError("effective prompt bundle belongs to a different repository")
    components = bundle["prompt_components"]
    if not isinstance(components, list) or not 1 <= len(components) <= 64:
        raise PromptOpsValidationError("effective prompt bundle has an invalid component list")
    seen: set[str] = set()
    for item in components:
        if not isinstance(item, Mapping):
            raise PromptOpsValidationError("effective prompt component must be an object")
        prompt_id = _require_identifier(item.get("prompt_id"), "prompt_id")
        if prompt_id in seen:
            raise PromptOpsValidationError("effective prompt bundle contains duplicate prompt_id")
        seen.add(prompt_id)
        if item.get("prompt_class") not in PROMPT_CLASSES:
            raise PromptOpsValidationError("effective prompt component has an unknown class")
        _required_text(item.get("version"), "prompt version", maximum=64)
        content_hash = _require_hash(item.get("content_sha256"), "content_sha256")
        del content_hash
        source_ref = _required_text(item.get("source_ref"), "source_ref", maximum=2048)
        expected_prefix = f"git:{bundle['head_sha']}:"
        if not source_ref.startswith(expected_prefix):
            raise PromptOpsValidationError("prompt component source_ref is not pinned to bundle HEAD")
        _safe_relative_path(source_ref[len(expected_prefix):])
    material = dict(bundle)
    stored_hash = material.pop("bundle_sha256")
    if not secrets.compare_digest(sha256_text(canonical_json(material)), stored_hash):
        raise PromptOpsValidationError("effective prompt bundle digest mismatch")
    return True


class PromptOpsRegistry:
    """Append-only PromptOps records sharing the canonical EventLedger database.

    Actor identifiers passed to this API are audit attribution only. This class
    deliberately exposes no approve, activate, or tool-permission mutation method.
    """

    _TABLE_COLUMNS = {
        "promptops_context_snapshots": {
            "snapshot_id", "repository", "branch", "head_sha", "context_sha256",
            "snapshot_json", "created_by", "created_at",
        },
        "promptops_effective_bundles": {
            "bundle_id", "bundle_sha256", "context_snapshot_id", "bundle_json",
            "created_by", "created_at",
        },
        "promptops_change_proposals": {
            "proposal_id", "prompt_id", "prompt_class", "base_version",
            "proposed_version", "base_content_sha256", "proposed_content_sha256",
            "proposal_json", "created_by", "created_at",
        },
        "promptops_evaluations": {
            "evaluation_id", "proposal_id", "evaluator_id", "profile_id", "result",
            "report_sha256", "evidence_refs_json", "created_at",
        },
        "promptops_evaluation_reports": {
            "evaluation_id", "report_sha256", "report_json", "created_at",
        },
    }

    def __init__(self, database: str | Path, ledger: EventLedger):
        raw_database = str(database)
        if raw_database == ":memory:":
            raise ValueError("PromptOpsRegistry requires a file-backed SQLite database")
        self.database = str(Path(raw_database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("PromptOpsRegistry and EventLedger must share one database")
        self.ledger = ledger
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def _initialize(self) -> None:
        statements = (
            """CREATE TABLE IF NOT EXISTS promptops_context_snapshots (
                snapshot_id TEXT PRIMARY KEY, repository TEXT NOT NULL, branch TEXT NOT NULL,
                head_sha TEXT NOT NULL, context_sha256 TEXT NOT NULL UNIQUE,
                snapshot_json TEXT NOT NULL, created_by TEXT NOT NULL, created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS promptops_effective_bundles (
                bundle_id TEXT PRIMARY KEY, bundle_sha256 TEXT NOT NULL UNIQUE,
                context_snapshot_id TEXT NOT NULL REFERENCES promptops_context_snapshots(snapshot_id),
                bundle_json TEXT NOT NULL, created_by TEXT NOT NULL, created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS promptops_change_proposals (
                proposal_id TEXT PRIMARY KEY, prompt_id TEXT NOT NULL, prompt_class TEXT NOT NULL,
                base_version TEXT NOT NULL, proposed_version TEXT NOT NULL,
                base_content_sha256 TEXT NOT NULL, proposed_content_sha256 TEXT NOT NULL,
                proposal_json TEXT NOT NULL, created_by TEXT NOT NULL, created_at TEXT NOT NULL,
                UNIQUE(prompt_id, proposed_version)
            )""",
            """CREATE TABLE IF NOT EXISTS promptops_evaluations (
                evaluation_id TEXT PRIMARY KEY,
                proposal_id TEXT NOT NULL REFERENCES promptops_change_proposals(proposal_id),
                evaluator_id TEXT NOT NULL, profile_id TEXT NOT NULL, result TEXT NOT NULL,
                report_sha256 TEXT NOT NULL, evidence_refs_json TEXT NOT NULL, created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS promptops_evaluation_reports (
                evaluation_id TEXT PRIMARY KEY REFERENCES promptops_evaluations(evaluation_id),
                report_sha256 TEXT NOT NULL, report_json TEXT NOT NULL, created_at TEXT NOT NULL
            )""",
        )
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for statement in statements:
                db.execute(statement)
            for table, expected in self._TABLE_COLUMNS.items():
                actual = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
                missing = expected - actual
                if missing:
                    raise RuntimeError(
                        f"Legacy {table} schema is missing required columns: "
                        + ", ".join(sorted(missing))
                    )
                db.execute(
                    f"""CREATE TRIGGER IF NOT EXISTS {table}_no_update
                    BEFORE UPDATE ON {table}
                    BEGIN SELECT RAISE(ABORT, '{table} records are append-only'); END"""
                )
                db.execute(
                    f"""CREATE TRIGGER IF NOT EXISTS {table}_no_delete
                    BEFORE DELETE ON {table}
                    BEGIN SELECT RAISE(ABORT, '{table} records are append-only'); END"""
                )

    @staticmethod
    def _actor(actor_id: Any) -> str:
        return _require_identifier(actor_id, "actor_id")

    def _authenticate_owner_in_transaction(
        self,
        db: sqlite3.Connection,
        *,
        actor_id: str,
        owner_sessions: Any | None,
        owner_token: str | None,
    ) -> None:
        """Fence authenticated host writes against Owner-session revocation races.

        Omitting both auth arguments preserves the explicitly internal,
        attribution-only registry API. A host-facing adapter must supply both.
        Verification occurs after BEGIN IMMEDIATE on the exact connection that
        will persist the domain record and EventLedger event.
        """
        if owner_sessions is None and owner_token is None:
            return
        if owner_sessions is None or not isinstance(owner_token, str) or not owner_token:
            raise PermissionError("both Owner session authority and token are required")
        authority_database = getattr(owner_sessions, "database", None)
        if not isinstance(authority_database, (str, Path)):
            raise PermissionError("Owner session authority has no canonical database")
        if Path(authority_database).resolve() != Path(self.database).resolve():
            raise ValueError("Owner sessions and PromptOps registry must share one database")
        verify = getattr(owner_sessions, "verify", None)
        if not callable(verify):
            raise TypeError("Owner session authority must expose verify()")
        identity = owner_sessions.verify(owner_token, _connection=db)
        if getattr(identity, "owner_id", None) != actor_id:
            raise PermissionError("authenticated Owner identity does not match the audit actor")

    def save_context_snapshot(
        self, snapshot: Mapping[str, Any], *, actor_id: str,
        owner_sessions: Any | None = None, owner_token: str | None = None,
    ) -> dict[str, Any]:
        verify_context_snapshot(snapshot)
        actor = self._actor(actor_id)
        document = dict(snapshot)
        if document["created_by"] != actor:
            raise PermissionError("snapshot created_by must match the audit actor")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authenticate_owner_in_transaction(
                db, actor_id=actor, owner_sessions=owner_sessions, owner_token=owner_token,
            )
            db.execute(
                """INSERT INTO promptops_context_snapshots
                (snapshot_id,repository,branch,head_sha,context_sha256,snapshot_json,created_by,created_at)
                VALUES(?,?,?,?,?,?,?,?)""",
                (
                    document["snapshot_id"], document["repository"], document["branch"],
                    document["head_sha"], document["context_sha256"],
                    canonical_json(document), actor, document["created_at"],
                ),
            )
            self.ledger.append_in_transaction(
                db, actor_id=actor, actor_version="promptops-registry-v1",
                domain="promptops", event_type="promptops.context_snapshot.recorded",
                aggregate_id=document["snapshot_id"], correlation_id=document["snapshot_id"],
                payload={
                    "repository": document["repository"], "branch": document["branch"],
                    "head_sha": document["head_sha"], "context_sha256": document["context_sha256"],
                    "source_count": len(document["sources"]),
                },
            )
        return self.get_context_snapshot(document["snapshot_id"])

    def get_context_snapshot(self, snapshot_id: str) -> dict[str, Any]:
        with closing(self._connect()) as db, db:
            row = db.execute(
                "SELECT snapshot_json FROM promptops_context_snapshots WHERE snapshot_id=?",
                (snapshot_id,),
            ).fetchone()
        if row is None:
            raise KeyError(snapshot_id)
        result = json.loads(row["snapshot_json"])
        verify_context_snapshot(result)
        return result

    def pin_effective_bundle(
        self, bundle: Mapping[str, Any], *, actor_id: str,
        owner_sessions: Any | None = None, owner_token: str | None = None,
    ) -> dict[str, Any]:
        verify_effective_prompt_bundle(bundle)
        actor = self._actor(actor_id)
        document = dict(bundle)
        if document["created_by"] != actor:
            raise PermissionError("bundle created_by must match the audit actor")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authenticate_owner_in_transaction(
                db, actor_id=actor, owner_sessions=owner_sessions, owner_token=owner_token,
            )
            snapshot = db.execute(
                """SELECT repository,branch,head_sha,context_sha256,snapshot_json
                FROM promptops_context_snapshots WHERE snapshot_id=?""",
                (document["context_snapshot_id"],),
            ).fetchone()
            if snapshot is None:
                raise KeyError(document["context_snapshot_id"])
            snapshot_document = json.loads(snapshot["snapshot_json"])
            verify_context_snapshot(snapshot_document)
            if (
                snapshot["repository"] != document["repository"]
                or snapshot["branch"] != document["branch"]
                or snapshot["head_sha"] != document["head_sha"]
                or snapshot["context_sha256"] != document["context_sha256"]
            ):
                raise PromptOpsValidationError("bundle does not match its stored context snapshot")
            captured_sources = {
                source["path"]: source["content_sha256"]
                for source in snapshot_document["sources"]
            }
            for component in document["prompt_components"]:
                prefix = f"git:{document['head_sha']}:"
                source_ref = component["source_ref"]
                if not source_ref.startswith(prefix):
                    raise PromptOpsValidationError("bundle component source ref does not match stored HEAD")
                source_path = _safe_relative_path(source_ref[len(prefix):]).as_posix()
                if captured_sources.get(source_path) != component["content_sha256"]:
                    raise PromptOpsValidationError("bundle component is not bound to stored context content")
            db.execute(
                """INSERT INTO promptops_effective_bundles
                (bundle_id,bundle_sha256,context_snapshot_id,bundle_json,created_by,created_at)
                VALUES(?,?,?,?,?,?)""",
                (
                    document["bundle_id"], document["bundle_sha256"],
                    document["context_snapshot_id"], canonical_json(document),
                    actor, document["created_at"],
                ),
            )
            self.ledger.append_in_transaction(
                db, actor_id=actor, actor_version="promptops-registry-v1",
                domain="promptops", event_type="promptops.effective_bundle.pinned",
                aggregate_id=document["bundle_id"], correlation_id=document["bundle_id"],
                payload={
                    "bundle_sha256": document["bundle_sha256"],
                    "context_snapshot_id": document["context_snapshot_id"],
                    "component_count": len(document["prompt_components"]),
                    "head_sha": document["head_sha"],
                },
            )
        return self.get_effective_bundle(document["bundle_id"])

    def get_effective_bundle(self, bundle_id: str) -> dict[str, Any]:
        with closing(self._connect()) as db, db:
            row = db.execute(
                "SELECT bundle_json FROM promptops_effective_bundles WHERE bundle_id=?",
                (bundle_id,),
            ).fetchone()
        if row is None:
            raise KeyError(bundle_id)
        result = json.loads(row["bundle_json"])
        verify_effective_prompt_bundle(result)
        return result

    def resolve_pinned_prompt_base(
        self, *, prompt_id: str, prompt_class: str, version: str, content_sha256: str,
    ) -> dict[str, Any]:
        """Resolve prompt content only from a verified bundle with exact ID, class, version and hash."""
        prompt_key = _require_identifier(prompt_id, "prompt_id")
        if prompt_class not in PERSISTENT_PROMPT_CLASSES:
            raise PromptOpsValidationError("pinned base must use a persistent prompt class")
        version_key = _required_text(version, "version", maximum=64)
        digest = _require_hash(content_sha256, "content_sha256")
        with closing(self._connect()) as db, db:
            bundles = db.execute(
                "SELECT bundle_id,bundle_json FROM promptops_effective_bundles ORDER BY created_at DESC,bundle_id DESC"
            ).fetchall()
            snapshots_by_id: dict[str, str] = {}
            for row in bundles:
                bundle = json.loads(row["bundle_json"])
                verify_effective_prompt_bundle(bundle)
                matching = [
                    item for item in bundle["prompt_components"]
                    if item["prompt_id"] == prompt_key
                    and item["prompt_class"] == prompt_class
                    and item["version"] == version_key
                    and item["content_sha256"] == digest
                ]
                if not matching:
                    continue
                component = matching[0]
                snapshot_id = bundle["context_snapshot_id"]
                if snapshot_id not in snapshots_by_id:
                    snapshot = db.execute(
                        "SELECT snapshot_json FROM promptops_context_snapshots WHERE snapshot_id=?",
                        (snapshot_id,),
                    ).fetchone()
                    if snapshot is None:
                        raise PromptOpsValidationError("pinned prompt bundle references a missing context snapshot")
                    snapshots_by_id[snapshot_id] = snapshot["snapshot_json"]
                snapshot_document = json.loads(snapshots_by_id[snapshot_id])
                verify_context_snapshot(snapshot_document)
                prefix = f"git:{bundle['head_sha']}:"
                source_ref = component["source_ref"]
                if not source_ref.startswith(prefix):
                    raise PromptOpsValidationError("pinned prompt source does not match its stored HEAD")
                source_path = _safe_relative_path(source_ref[len(prefix):]).as_posix()
                source = next(
                    (item for item in snapshot_document["sources"] if item["path"] == source_path),
                    None,
                )
                if source is None or source["content_sha256"] != digest:
                    raise PromptOpsValidationError("pinned prompt source hash does not match its context snapshot")
                if sha256_text(source["content"]) != digest:
                    raise PromptOpsValidationError("pinned prompt source content failed hash verification")
                return {
                    "prompt_id": prompt_key,
                    "prompt_class": prompt_class,
                    "version": version_key,
                    "content_sha256": digest,
                    "content": source["content"],
                    "source_ref": source_ref,
                    "bundle_id": row["bundle_id"],
                    "bundle_sha256": bundle["bundle_sha256"],
                    "context_snapshot_id": snapshot_id,
                    "head_sha": bundle["head_sha"],
                    "branch": bundle["branch"],
                }
        raise KeyError(f"No verified pinned base prompt exists for {prompt_key}@{version_key}")

    def create_proposal(
        self, proposal: Mapping[str, Any], *, actor_id: str,
        owner_sessions: Any | None = None, owner_token: str | None = None,
    ) -> dict[str, Any]:
        document = validate_prompt_change_proposal(proposal)
        actor = self._actor(actor_id)
        if document["created_by"] != actor:
            raise PermissionError("proposal created_by must match the audit actor")
        now = utc_now()
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authenticate_owner_in_transaction(
                db, actor_id=actor, owner_sessions=owner_sessions, owner_token=owner_token,
            )
            db.execute(
                """INSERT INTO promptops_change_proposals
                (proposal_id,prompt_id,prompt_class,base_version,proposed_version,
                 base_content_sha256,proposed_content_sha256,proposal_json,created_by,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    document["proposal_id"], document["prompt_id"], document["prompt_class"],
                    document["base_version"], document["proposed_version"],
                    document["base_content_sha256"], document["proposed_content_sha256"],
                    canonical_json(document), actor, now,
                ),
            )
            self.ledger.append_in_transaction(
                db, actor_id=actor, actor_version="promptops-registry-v1",
                domain="promptops", event_type="promptops.prompt_change.proposed",
                aggregate_id=document["proposal_id"], correlation_id=document["proposal_id"],
                payload={
                    "prompt_id": document["prompt_id"], "prompt_class": document["prompt_class"],
                    "base_version": document["base_version"],
                    "proposed_version": document["proposed_version"],
                    "proposed_content_sha256": document["proposed_content_sha256"],
                    "evidence_count": len(document["evidence_refs"]),
                    "review_tier": document["review_tier"],
                },
            )
        return self.get_proposal(document["proposal_id"])

    def get_proposal_metadata(self, proposal_id: str) -> dict[str, Any]:
        """Return indexed metadata only without loading the complete proposal document."""
        key = _require_identifier(proposal_id, "proposal_id")
        with closing(self._connect()) as db, db:
            row = db.execute(
                """SELECT proposal_id,prompt_id,prompt_class,base_version,proposed_version,
                base_content_sha256,proposed_content_sha256,created_by
                FROM promptops_change_proposals WHERE proposal_id=?""",
                (key,),
            ).fetchone()
        if row is None:
            raise KeyError(key)
        return {
            "proposal_id": row["proposal_id"],
            "prompt_id": row["prompt_id"],
            "prompt_class": row["prompt_class"],
            "base_version": row["base_version"],
            "proposed_version": row["proposed_version"],
            "base_content_sha256": row["base_content_sha256"],
            "proposed_content_sha256": row["proposed_content_sha256"],
            "created_by": row["created_by"],
        }

    def get_proposal(self, proposal_id: str) -> dict[str, Any]:
        with closing(self._connect()) as db, db:
            row = db.execute(
                "SELECT proposal_json FROM promptops_change_proposals WHERE proposal_id=?",
                (proposal_id,),
            ).fetchone()
            evaluations = db.execute(
                """SELECT evaluation_id,evaluator_id,profile_id,result,report_sha256,
                evidence_refs_json,created_at FROM promptops_evaluations
                WHERE proposal_id=? ORDER BY created_at,evaluation_id""",
                (proposal_id,),
            ).fetchall()
        if row is None:
            raise KeyError(proposal_id)
        result = json.loads(row["proposal_json"])
        result["evaluations"] = [
            {
                "evaluation_id": item["evaluation_id"],
                "evaluator_id": item["evaluator_id"],
                "profile_id": item["profile_id"],
                "result": item["result"],
                "report_sha256": item["report_sha256"],
                "evidence_refs": json.loads(item["evidence_refs_json"]),
                "created_at": item["created_at"],
            }
            for item in evaluations
        ]
        return result

    def record_evaluation(
        self,
        *,
        evaluation_id: str,
        proposal_id: str,
        evaluator_id: str | None,
        profile_id: str,
        result: str,
        report_sha256: str,
        evidence_refs: list[str],
        owner_sessions: Any | None = None,
        owner_token: str | None = None,
        reviewer_authority: Any | None = None,
        reviewer_token: str | None = None,
        reviewer_category: str | None = None,
        reviewer_scope: str | None = None,
        report_document: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Append evaluation evidence, optionally bound to a live independent reviewer.

        The reviewer path derives evaluator_id from OwnerGrantedReviewerAuthority and
        verifies its runtime session/grant inside the same transaction that stores
        the report, evaluation row and EventLedger event. The no-auth path remains
        available only for trusted internal attribution-only callers.
        """
        evaluation = _require_identifier(evaluation_id, "evaluation_id")
        proposal_key = _require_identifier(proposal_id, "proposal_id")
        profile = _require_identifier(profile_id, "profile_id")
        report_hash = _require_hash(report_sha256, "report_sha256")
        if result not in {"PASS", "FAIL", "BLOCKED", "NOT_EXECUTED"}:
            raise PromptOpsValidationError("evaluation result must be PASS, FAIL, BLOCKED or NOT_EXECUTED")
        if not isinstance(evidence_refs, list) or not 1 <= len(evidence_refs) <= 30:
            raise PromptOpsValidationError("evaluation requires 1 to 30 evidence references")
        refs = [_required_text(item, "evaluation evidence_ref", maximum=2048) for item in evidence_refs]
        for reference in refs:
            _reject_secret_material(reference, field="evaluation evidence_ref")
        if len(set(refs)) != len(refs):
            raise PromptOpsValidationError("evaluation evidence references must be unique")

        owner_path = owner_sessions is not None or owner_token is not None
        reviewer_path = reviewer_authority is not None or reviewer_token is not None
        if owner_path and reviewer_path:
            raise ValueError("evaluation must use exactly one authentication authority")
        if reviewer_path:
            if reviewer_authority is None or not isinstance(reviewer_token, str) or not reviewer_token:
                raise PermissionError("reviewer authority and live reviewer session are both required")
            if owner_sessions is not None or owner_token is not None:
                raise ValueError("reviewer evaluation cannot be authorized by an Owner session")
            reviewer_database = getattr(reviewer_authority, "database", None)
            if (not isinstance(reviewer_database, (str, Path))
                    or Path(reviewer_database).resolve() != Path(self.database).resolve()):
                raise ValueError("reviewer authority and PromptOps registry must share one canonical database")
            verify_reviewer = getattr(reviewer_authority, "verify_reviewer_in_transaction", None)
            if not callable(verify_reviewer):
                raise TypeError("reviewer authority must support transaction-bound verification")
            if reviewer_category not in {"TECHNICAL", "SECURITY", "RESEARCH"}:
                raise ValueError("supported PromptOps reviewer categories are TECHNICAL, SECURITY and RESEARCH")
            scope = _required_text(reviewer_scope, "reviewer_scope", maximum=200)
            if scope == "*":
                raise ValueError("wildcard prompt review scope is prohibited")
        else:
            evaluator = self._actor(evaluator_id)

        report_json: str | None = None
        if report_document is not None:
            if not isinstance(report_document, Mapping):
                raise PromptOpsValidationError("report_document must be a mapping")
            report_json = canonical_json(dict(report_document))
            if len(report_json.encode("utf-8")) > 262144:
                raise PromptOpsValidationError("evaluation report exceeds 256 KiB")
            _reject_secret_material(report_json, field="evaluation report")
            if not secrets.compare_digest(sha256_text(report_json), report_hash):
                raise PromptOpsValidationError("evaluation report document does not match report_sha256")

        now = utc_now()
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            proposal = db.execute(
                "SELECT created_by,prompt_class,prompt_id FROM promptops_change_proposals WHERE proposal_id=?",
                (proposal_key,),
            ).fetchone()
            if proposal is None:
                raise KeyError(proposal_key)

            reviewer_identity = None
            if reviewer_path:
                expected_scope = "prompt:" + proposal["prompt_id"]
                if scope != expected_scope:
                    raise PermissionError("reviewer grant scope must exactly match the proposal prompt")
                expected_category = PROMPTOPS_PROFILE_CATEGORIES.get(profile)
                if expected_category is None or reviewer_category != expected_category:
                    raise PermissionError("reviewer category must match the registered PromptOps evaluation profile")
                if proposal["prompt_class"] in PROTECTED_PROMPT_CLASSES and reviewer_category != "SECURITY":
                    raise PermissionError("protected prompt classes require a SECURITY reviewer profile")
                reviewer_identity = reviewer_authority.verify_reviewer_in_transaction(
                    reviewer_token,
                    category=reviewer_category,
                    scope=scope,
                    _connection=db,
                )
                evaluator = self._actor(getattr(reviewer_identity, "reviewer_id", None))
                if evaluator_id is not None and self._actor(evaluator_id) != evaluator:
                    raise PermissionError("evaluator_id does not match the authenticated reviewer identity")
            else:
                self._authenticate_owner_in_transaction(
                    db, actor_id=evaluator, owner_sessions=owner_sessions, owner_token=owner_token,
                )

            if proposal["created_by"] == evaluator:
                raise PermissionError("proposal authors cannot evaluate their own prompt changes")

            db.execute(
                """INSERT INTO promptops_evaluations
                (evaluation_id,proposal_id,evaluator_id,profile_id,result,report_sha256,evidence_refs_json,created_at)
                VALUES(?,?,?,?,?,?,?,?)""",
                (evaluation, proposal_key, evaluator, profile, result, report_hash,
                 canonical_json(refs), now),
            )
            if report_json is not None:
                db.execute(
                    """INSERT INTO promptops_evaluation_reports
                    (evaluation_id,report_sha256,report_json,created_at) VALUES(?,?,?,?)""",
                    (evaluation, report_hash, report_json, now),
                )
            self.ledger.append_in_transaction(
                db, actor_id=evaluator, actor_version="promptops-independent-reviewer-v1" if reviewer_path
                else "promptops-evaluator-v1",
                domain="promptops", event_type="promptops.prompt_change.evaluated",
                aggregate_id=proposal_key, correlation_id=evaluation,
                payload={
                    "evaluation_id": evaluation, "profile_id": profile, "result": result,
                    "report_sha256": report_hash, "evidence_count": len(refs),
                    "prompt_id": proposal["prompt_id"], "prompt_class": proposal["prompt_class"],
                    "reviewer_category": reviewer_category if reviewer_path else None,
                    "review_scope": scope if reviewer_path else None,
                    "independent_reviewer": bool(reviewer_path),
                    "report_persisted": report_json is not None,
                },
            )
        return self.get_proposal(proposal_key)

    def get_evaluation_report(self, evaluation_id: str) -> dict[str, Any]:
        evaluation = _require_identifier(evaluation_id, "evaluation_id")
        with closing(self._connect()) as db, db:
            row = db.execute(
                "SELECT report_sha256,report_json,created_at FROM promptops_evaluation_reports WHERE evaluation_id=?",
                (evaluation,),
            ).fetchone()
        if row is None:
            raise KeyError(evaluation)
        report = json.loads(row["report_json"])
        if not secrets.compare_digest(sha256_text(canonical_json(report)), row["report_sha256"]):
            raise PromptOpsValidationError("stored evaluation report digest mismatch")
        return {
            "evaluation_id": evaluation,
            "report_sha256": row["report_sha256"],
            "created_at": row["created_at"],
            "report": report,
        }
