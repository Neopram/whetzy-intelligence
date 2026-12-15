"""Independent, provenance-bound asset review with fail-closed authority adapters.

This service records review decisions only. It does not approve publication,
deployment, distribution, payments, or Founder release.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from .asset_lifecycle import ProductLifecycle


CATEGORIES = ("FUNCTIONAL", "TECHNICAL", "SECURITY", "LICENSE")
DECISIONS = ("APPROVED", "REJECTED", "REWORK_REQUIRED")


class AssetReviewUnavailable(RuntimeError):
    """Trusted reviewer or artifact-authorship authority is unavailable."""


class AssetReviewError(ValueError):
    """Review input or lifecycle transition is invalid."""


@dataclass(frozen=True)
class ReviewerIdentity:
    reviewer_id: str
    eligible_categories: tuple[str, ...]
    asset_scopes: tuple[str, ...]
    clearance: str
    active: bool
    conflict_asset_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class ArtifactAuthorIdentity:
    author_id: str
    evidence_refs: tuple[str, ...]
    verified: bool


class ReviewerEligibilityAuthority(Protocol):
    def verify_reviewer_in_transaction(self, session_token: str, *, category: str,
                                       scope: str,
                                       _connection: sqlite3.Connection) -> ReviewerIdentity: ...


class ArtifactAuthorshipAuthority(Protocol):
    def resolve_author(self, *, version_id: str, artifact_ref: str,
                       artifact_sha256: str) -> ArtifactAuthorIdentity: ...


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


class AssetReviewService:
    """Append-only review cases bound to an immutable product version and artifact hash."""

    VERSION_ID_RE = re.compile(r"^pv-[0-9a-f]{32}$")

    def __init__(self, database: str | Path, *, product_lifecycle: ProductLifecycle,
                 owner_sessions: Any, owner_id: str,
                 reviewer_authority: ReviewerEligibilityAuthority | None,
                 authorship_authority: ArtifactAuthorshipAuthority | None):
        if reviewer_authority is None or authorship_authority is None:
            raise AssetReviewUnavailable("Trusted reviewer and artifact-authorship authorities are required")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        raw_database = str(database)
        if raw_database == ":memory:":
            raise ValueError("Asset review requires a file-backed database")
        self.database = str(Path(raw_database).resolve())
        authority_database = getattr(owner_sessions, "database", None)
        if authority_database is None or Path(authority_database).resolve() != Path(self.database).resolve():
            raise ValueError("AssetReviewService and OwnerSessionAuthority must share one canonical SQLite database")
        self.product_lifecycle = product_lifecycle
        lifecycle_database = getattr(product_lifecycle, "database", None)
        if lifecycle_database is None or Path(lifecycle_database).resolve() != Path(self.database).resolve():
            raise ValueError("AssetReviewService and ProductLifecycle must share one canonical SQLite database")
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id
        reviewer_database = getattr(reviewer_authority, "database", None)
        if reviewer_database is None or Path(reviewer_database).resolve() != Path(self.database).resolve():
            raise ValueError("AssetReviewService and ReviewerEligibilityAuthority must share one canonical SQLite database")
        if not callable(getattr(reviewer_authority, "verify_reviewer_in_transaction", None)):
            raise AssetReviewUnavailable("Reviewer authority must support transaction-bound verification")
        self.reviewer_authority = reviewer_authority
        self.authorship_authority = authorship_authority
        authorship_database = getattr(authorship_authority, "database", None)
        if authorship_database is None or Path(authorship_database).resolve() != Path(self.database).resolve():
            raise ValueError("AssetReviewService and ArtifactAuthorshipAuthority must share one canonical SQLite database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS asset_review_cases (
                    case_id TEXT PRIMARY KEY,
                    asset_id TEXT NOT NULL,
                    version_id TEXT NOT NULL,
                    product_version TEXT NOT NULL,
                    artifact_ref TEXT NOT NULL,
                    artifact_sha256 TEXT NOT NULL,
                    author_id TEXT NOT NULL,
                    authorship_evidence_json TEXT NOT NULL,
                    source_metadata_sha256 TEXT NOT NULL,
                    opening_evidence_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(version_id, artifact_sha256)
                );
                CREATE TABLE IF NOT EXISTS asset_review_decisions (
                    decision_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL REFERENCES asset_review_cases(case_id),
                    category TEXT NOT NULL CHECK(category IN ('FUNCTIONAL','TECHNICAL','SECURITY','LICENSE')),
                    reviewer_id TEXT NOT NULL,
                    clearance TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('APPROVED','REJECTED','REWORK_REQUIRED')),
                    evidence_json TEXT NOT NULL,
                    findings_json TEXT NOT NULL,
                    rationale TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(case_id, category),
                    UNIQUE(case_id, reviewer_id)
                );
                CREATE TABLE IF NOT EXISTS asset_review_events (
                    event_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL REFERENCES asset_review_cases(case_id),
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_asset_review_case_asset
                    ON asset_review_cases(asset_id, created_at);
                CREATE TRIGGER IF NOT EXISTS prevent_asset_review_case_update
                BEFORE UPDATE ON asset_review_cases
                BEGIN SELECT RAISE(ABORT, 'review cases are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_asset_review_case_delete
                BEFORE DELETE ON asset_review_cases
                BEGIN SELECT RAISE(ABORT, 'review cases are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_asset_review_decision_update
                BEFORE UPDATE ON asset_review_decisions
                BEGIN SELECT RAISE(ABORT, 'review decisions are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_asset_review_decision_delete
                BEFORE DELETE ON asset_review_decisions
                BEGIN SELECT RAISE(ABORT, 'review decisions are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_asset_review_event_update
                BEFORE UPDATE ON asset_review_events
                BEGIN SELECT RAISE(ABORT, 'review events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_asset_review_event_delete
                BEFORE DELETE ON asset_review_events
                BEGIN SELECT RAISE(ABORT, 'review events are append-only'); END;
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        return db

    @contextmanager
    def _connection(self):
        db = self._connect()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> Any:
        if self.owner_sessions is None:
            raise AssetReviewUnavailable("Owner session authority is unavailable")
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Asset review Owner authorization requires the active caller transaction")
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the configured authenticated Owner may access review cases")
        return identity

    @staticmethod
    def _text(value: Any, field: str, maximum: int = 1000) -> str:
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
            raise AssetReviewError(f"{field} must be a non-empty string of at most {maximum} characters")
        return value.strip()

    @classmethod
    def _refs(cls, values: Any, field: str, maximum: int = 50) -> list[str]:
        if not isinstance(values, list) or not 1 <= len(values) <= maximum:
            raise AssetReviewError(f"{field} must contain 1 to {maximum} evidence references")
        result = [cls._text(item, field, 500) for item in values]
        if len(set(result)) != len(result):
            raise AssetReviewError(f"{field} must not contain duplicates")
        return result

    def open_case(self, *, owner_session: str, version_id: str,
                  opening_evidence_refs: list[str]) -> dict[str, Any]:
        if not isinstance(version_id, str) or not self.VERSION_ID_RE.fullmatch(version_id):
            raise AssetReviewError("Invalid product version ID")
        version = self.product_lifecycle.get_version(owner_session=owner_session, version_id=version_id)
        author = self.authorship_authority.resolve_author(
            version_id=version_id, artifact_ref=version["artifact_ref"],
            artifact_sha256=version["artifact_sha256"])
        if not isinstance(author, ArtifactAuthorIdentity) or author.verified is not True:
            raise AssetReviewUnavailable("Artifact authorship could not be authoritatively verified")
        author_id = self._text(author.author_id, "author_id", 200)
        author_refs = [self._text(item, "authorship evidence", 500)
                       for item in author.evidence_refs]
        if not author_refs or len(set(author_refs)) != len(author_refs):
            raise AssetReviewUnavailable("Verified authorship must include unique evidence references")
        opening_refs = self._refs(opening_evidence_refs, "opening_evidence_refs")
        case_id = "ar-" + uuid.uuid4().hex
        created = _now()
        payload = {
            "case_id": case_id, "asset_id": version["asset_id"],
            "version_id": version_id, "product_version": version["product_version"],
            "artifact_ref": version["artifact_ref"], "artifact_sha256": version["artifact_sha256"],
            "author_id": author_id, "authorship_evidence_refs": author_refs,
            "source_metadata_sha256": version["metadata_sha256"],
            "opening_evidence_refs": opening_refs, "status": "PENDING_REVIEW",
        }
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            identity = self._owner(owner_session, _connection=db)
            payload["owner_session_nonce"] = identity.nonce
            db.execute("""INSERT INTO asset_review_cases
                (case_id,asset_id,version_id,product_version,artifact_ref,artifact_sha256,
                 author_id,authorship_evidence_json,source_metadata_sha256,opening_evidence_json,
                 status,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (case_id, version["asset_id"], version_id, version["product_version"],
                 version["artifact_ref"], version["artifact_sha256"], author_id,
                 _canonical(author_refs), version["metadata_sha256"], _canonical(opening_refs),
                 "PENDING_REVIEW", created))
            db.execute("""INSERT INTO asset_review_events
                (event_id,case_id,event_type,payload_json,payload_sha256,occurred_at)
                VALUES (?,?,?,?,?,?)""",
                (str(uuid.uuid4()), case_id, "REVIEW_CASE_OPENED",
                 _canonical(payload), _digest(payload), created))
        return {**payload, "created_at": created}

    def submit_decision(self, *, reviewer_session: str, case_id: str, category: str,
                        decision: str, evidence_refs: list[str],
                        findings: list[str], rationale: str) -> dict[str, Any]:
        if not isinstance(reviewer_session, str) or not reviewer_session:
            raise AssetReviewUnavailable("A trusted reviewer session is required")
        category = self._text(category, "category", 32).upper()
        decision = self._text(decision, "decision", 32).upper()
        if category not in CATEGORIES or decision not in DECISIONS:
            raise AssetReviewError("Unsupported review category or decision")
        evidence = self._refs(evidence_refs, "evidence_refs")
        if not isinstance(findings, list) or len(findings) > 100:
            raise AssetReviewError("findings must be a list of at most 100 items")
        clean_findings = [self._text(item, "finding", 1000) for item in findings]
        rationale = self._text(rationale, "rationale", 4000)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            case = db.execute("SELECT * FROM asset_review_cases WHERE case_id=?", (case_id,)).fetchone()
            if case is None:
                raise AssetReviewError("Unknown review case")
            principal = self.reviewer_authority.verify_reviewer_in_transaction(
                reviewer_session, category=category, scope=case["asset_id"], _connection=db)
            if not isinstance(principal, ReviewerIdentity) or principal.active is not True:
                raise AssetReviewUnavailable("Reviewer identity or active status is not trusted")
            reviewer_id = self._text(principal.reviewer_id, "reviewer_id", 200)
            if not isinstance(principal.asset_scopes, tuple) or not principal.asset_scopes:
                raise AssetReviewUnavailable("Reviewer has no authoritative asset scope")
            if category not in principal.eligible_categories:
                raise PermissionError("Reviewer is not authorized for this review category")
            if case["asset_id"] not in principal.asset_scopes and "*" not in principal.asset_scopes:
                raise PermissionError("Reviewer scope does not cover this asset")
            if case["asset_id"] in principal.conflict_asset_ids:
                raise PermissionError("Reviewer has a declared conflict for this asset")
            if reviewer_id == case["author_id"]:
                raise PermissionError("Artifact author cannot review their own artifact")
            existing = db.execute("SELECT category,reviewer_id FROM asset_review_decisions WHERE case_id=?",
                                  (case_id,)).fetchall()
            if any(row["category"] == category for row in existing):
                raise AssetReviewError("This review category already has an immutable decision")
            if any(row["reviewer_id"] == reviewer_id for row in existing):
                raise PermissionError("Each review category requires a distinct reviewer")
            payload = {
                "case_id": case_id, "asset_id": case["asset_id"], "version_id": case["version_id"],
                "artifact_sha256": case["artifact_sha256"], "category": category,
                "reviewer_id": reviewer_id, "clearance": self._text(principal.clearance, "clearance", 100),
                "decision": decision, "evidence_refs": evidence,
                "findings": clean_findings, "rationale": rationale,
            }
            created = _now()
            db.execute("""INSERT INTO asset_review_decisions
                (decision_id,case_id,category,reviewer_id,clearance,decision,evidence_json,
                 findings_json,rationale,payload_sha256,created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), case_id, category, reviewer_id, payload["clearance"],
                 decision, _canonical(evidence), _canonical(clean_findings), rationale,
                 _digest(payload), created))
            db.execute("""INSERT INTO asset_review_events
                (event_id,case_id,event_type,payload_json,payload_sha256,occurred_at)
                VALUES (?,?,?,?,?,?)""",
                (str(uuid.uuid4()), case_id, "REVIEW_DECISION_RECORDED",
                 _canonical(payload), _digest(payload), created))
            decisions = db.execute("SELECT category,decision FROM asset_review_decisions WHERE case_id=?",
                                   (case_id,)).fetchall()
            decision_map = {row["category"]: row["decision"] for row in decisions}
            if any(value == "REJECTED" for value in decision_map.values()):
                status = "REJECTED"
            elif any(value == "REWORK_REQUIRED" for value in decision_map.values()):
                status = "REWORK_REQUIRED"
            elif len(decision_map) == len(CATEGORIES) and all(decision_map.get(item) == "APPROVED" for item in CATEGORIES):
                status = "READY_FOR_OWNER_RELEASE_APPROVAL"
            else:
                status = "PENDING_REVIEW"
        return {**payload, "created_at": created, "case_status": status}

    def get_case(self, *, owner_session: str, case_id: str) -> dict[str, Any]:
        with self._connection() as db:
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            case = db.execute("SELECT * FROM asset_review_cases WHERE case_id=?", (case_id,)).fetchone()
            if case is None:
                raise AssetReviewError("Unknown review case")
            decisions = db.execute(
                "SELECT category,reviewer_id,clearance,decision,evidence_json,findings_json,rationale,payload_sha256,created_at "
                "FROM asset_review_decisions WHERE case_id=? ORDER BY category", (case_id,)).fetchall()
        result = dict(case)
        result["authorship_evidence_refs"] = json.loads(result.pop("authorship_evidence_json"))
        result["opening_evidence_refs"] = json.loads(result.pop("opening_evidence_json"))
        result["decisions"] = [{
            **dict(row), "evidence_refs": json.loads(row["evidence_json"]),
            "findings": json.loads(row["findings_json"]),
        } for row in decisions]
        for item in result["decisions"]:
            item.pop("evidence_json", None)
            item.pop("findings_json", None)
        decisions_by_category = {item["category"]: item["decision"] for item in result["decisions"]}
        if any(value == "REJECTED" for value in decisions_by_category.values()):
            result["status"] = "REJECTED"
        elif any(value == "REWORK_REQUIRED" for value in decisions_by_category.values()):
            result["status"] = "REWORK_REQUIRED"
        elif len(decisions_by_category) == len(CATEGORIES) and all(decisions_by_category.get(item) == "APPROVED" for item in CATEGORIES):
            result["status"] = "READY_FOR_OWNER_RELEASE_APPROVAL"
        else:
            result["status"] = "PENDING_REVIEW"
        return result
