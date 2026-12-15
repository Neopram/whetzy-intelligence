"""Founder-gated release readiness records; never publishes or deploys."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .asset_lifecycle import ProductLifecycle
from .asset_review import AssetReviewService, AssetReviewUnavailable
from .runtime import ArtifactStore


class ReleaseReadinessError(ValueError):
    pass


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


class ReleaseReadinessService:
    """Records an explicit Owner decision for one reviewed, immutable product version."""

    def __init__(self, database: str | Path, *, product_lifecycle: ProductLifecycle,
                 asset_review: AssetReviewService, owner_sessions: Any, owner_id: str,
                 artifact_store: ArtifactStore, governance: Any):
        if not all((product_lifecycle, asset_review, owner_sessions, artifact_store, governance)):
            raise ValueError("Release readiness requires lifecycle, QA, Owner sessions, artifact store and institutional governance")
        if not callable(getattr(governance, "require_owner_ratified_resolution", None)):
            raise ValueError("Institutional governance ratification verifier is required")
        self.database = str(Path(database).resolve())
        required_databases = {
            "OwnerSessionAuthority": getattr(owner_sessions, "database", None),
            "AssetReviewService": getattr(asset_review, "database", None),
            "ProductLifecycle": getattr(product_lifecycle, "database", None),
            "InstitutionalGovernance": getattr(governance, "database", None),
        }
        for component, component_database in required_databases.items():
            if component_database is None or Path(component_database).resolve() != Path(self.database).resolve():
                raise ValueError(f"ReleaseReadinessService and {component} must share one canonical SQLite database")
        self.product_lifecycle = product_lifecycle
        self.asset_review = asset_review
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id
        self.artifact_store = artifact_store
        self.governance = governance
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS owner_release_approvals(
                    approval_id TEXT PRIMARY KEY, asset_id TEXT NOT NULL, version_id TEXT NOT NULL UNIQUE,
                    artifact_ref TEXT NOT NULL, artifact_sha256 TEXT NOT NULL, review_case_id TEXT NOT NULL,
                    rights_evidence_json TEXT NOT NULL, release_manifest_json TEXT NOT NULL,
                    release_manifest_sha256 TEXT NOT NULL, owner_id TEXT NOT NULL,
                    owner_session_nonce TEXT NOT NULL, approved_at TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status='OWNER_RELEASE_APPROVED_NOT_PUBLISHED'),
                    governance_docket_id TEXT,
                    governance_decision_digest TEXT
                );
                CREATE TRIGGER IF NOT EXISTS release_approvals_no_update
                BEFORE UPDATE ON owner_release_approvals BEGIN SELECT RAISE(ABORT,'release approvals are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS release_approvals_no_delete
                BEFORE DELETE ON owner_release_approvals BEGIN SELECT RAISE(ABORT,'release approvals are append-only'); END;
            """)
            columns={row[1] for row in db.execute("PRAGMA table_info(owner_release_approvals)")}
            if "governance_docket_id" not in columns:
                db.execute("ALTER TABLE owner_release_approvals ADD COLUMN governance_docket_id TEXT")
            if "governance_decision_digest" not in columns:
                db.execute("ALTER TABLE owner_release_approvals ADD COLUMN governance_decision_digest TEXT")
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS release_governance_docket_unique
                ON owner_release_approvals(governance_docket_id)
                WHERE governance_docket_id IS NOT NULL""")

    def approve(self, *, owner_session: str, version_id: str, review_case_id: str,
                rights_evidence_refs: list[str], release_manifest: dict[str, Any],
                governance_docket_id: str) -> dict[str, Any]:
        identity = self.owner_sessions.verify(owner_session)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the configured authenticated Owner may approve release readiness")
        if not isinstance(governance_docket_id, str) or not governance_docket_id.strip():
            raise ReleaseReadinessError("A FGT-ratified institutional governance docket is required")
        if not isinstance(rights_evidence_refs, list) or not rights_evidence_refs:
            raise ReleaseReadinessError("Explicit rights and chain-of-title evidence is required")
        if any(not isinstance(ref, str) or not ref.strip() or len(ref) > 500 for ref in rights_evidence_refs):
            raise ReleaseReadinessError("Rights evidence references must be non-empty")
        if len(set(rights_evidence_refs)) != len(rights_evidence_refs):
            raise ReleaseReadinessError("Duplicate rights evidence references are prohibited")
        required = {"distribution_unit", "package_ref", "package_sha256",
                    "dependency_manifest_sha256", "build_provenance_ref",
                    "rollback_ref", "release_notes_ref"}
        if not isinstance(release_manifest, dict) or not required <= set(release_manifest):
            raise ReleaseReadinessError("Release manifest is incomplete")
        for key in ("package_sha256", "dependency_manifest_sha256"):
            value = release_manifest[key]
            if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ReleaseReadinessError(f"{key} must be a lowercase SHA-256 digest")
        for key in ("distribution_unit", "package_ref", "build_provenance_ref", "rollback_ref", "release_notes_ref"):
            if not isinstance(release_manifest[key], str) or not release_manifest[key].strip():
                raise ReleaseReadinessError(f"{key} must be a non-empty evidence reference")
        case = self.asset_review.get_case(owner_session=owner_session, case_id=review_case_id)
        if case["status"] != "READY_FOR_OWNER_RELEASE_APPROVAL":
            raise ReleaseReadinessError("All four independent QA categories must be approved first")
        version = self.product_lifecycle.get_version(owner_session=owner_session, version_id=version_id)
        if case["version_id"] != version_id or case["artifact_sha256"] != version["artifact_sha256"]:
            raise ReleaseReadinessError("QA case does not match this exact product version and artifact hash")
        decisions = {item["category"]: item["decision"] for item in case["decisions"]}
        if set(decisions) != {"FUNCTIONAL", "TECHNICAL", "SECURITY", "LICENSE"} or any(
            value != "APPROVED" for value in decisions.values()
        ):
            raise ReleaseReadinessError("Complete independent approval set is required")
        license_review = next(item for item in case["decisions"] if item["category"] == "LICENSE")
        license_evidence = set(license_review["evidence_refs"])
        if not set(rights_evidence_refs) <= license_evidence:
            raise ReleaseReadinessError("Owner rights evidence must be included in the approved LICENSE review evidence")
        try:
            self.artifact_store.get(version["artifact_ref"])
        except Exception as exc:
            raise ReleaseReadinessError("Registered artifact is unavailable or failed integrity verification") from exc
        manifest_json = _canonical(release_manifest)
        manifest_hash = hashlib.sha256(manifest_json.encode()).hexdigest()
        required_governance_refs = [
            f"release-version:{version_id}",
            f"release-manifest-sha256:{manifest_hash}",
        ]
        approval_id = "ra-" + uuid.uuid4().hex
        approved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            with closing(sqlite3.connect(self.database)) as db, db:
                db.row_factory = sqlite3.Row
                db.execute("BEGIN IMMEDIATE")
                transaction_identity = self.owner_sessions.verify(owner_session, _connection=db)
                if (getattr(transaction_identity, "owner_id", None) != self.owner_id
                        or getattr(transaction_identity, "nonce", None) != getattr(identity, "nonce", None)):
                    raise PermissionError("Owner session changed or was revoked before release approval commit")
                governance_proof = self.governance.require_owner_ratified_resolution(
                    owner_token=owner_session,
                    docket_id=governance_docket_id.strip(),
                    required_evidence_refs=required_governance_refs,
                    _connection=db,
                )
                if (not isinstance(governance_proof, dict)
                        or governance_proof.get("docket_id") != governance_docket_id.strip()
                        or governance_proof.get("resolution_status") != "RATIFIED"
                        or governance_proof.get("owner_decision") != "RATIFY"
                        or governance_proof.get("bound_evidence_refs") != sorted(required_governance_refs)
                        or not isinstance(governance_proof.get("decision_digest"), str)
                        or len(governance_proof["decision_digest"]) != 64
                        or any(c not in "0123456789abcdef" for c in governance_proof["decision_digest"])):
                    raise PermissionError("Governance proof is not validly bound to this exact release version and manifest")

                db.execute("""INSERT INTO owner_release_approvals
                (approval_id,asset_id,version_id,artifact_ref,artifact_sha256,review_case_id,
                 rights_evidence_json,release_manifest_json,release_manifest_sha256,owner_id,
                 owner_session_nonce,approved_at,status,governance_docket_id,governance_decision_digest)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (approval_id, version["asset_id"], version_id, version["artifact_ref"],
                 version["artifact_sha256"], review_case_id, _canonical(rights_evidence_refs),
                 manifest_json, manifest_hash, self.owner_id, identity.nonce, approved_at,
                 "OWNER_RELEASE_APPROVED_NOT_PUBLISHED", governance_proof["docket_id"],
                 governance_proof["decision_digest"]))
        except sqlite3.IntegrityError as exc:
            raise ReleaseReadinessError(
                "This release version or governance docket has already been consumed"
            ) from exc
        return {"approval_id": approval_id, "asset_id": version["asset_id"],
                "version_id": version_id, "artifact_sha256": version["artifact_sha256"],
                "review_case_id": review_case_id, "release_manifest_sha256": manifest_hash,
                "owner_id": self.owner_id, "approved_at": approved_at,
                "status": "OWNER_RELEASE_APPROVED_NOT_PUBLISHED",
                "governance_docket_id": governance_proof["docket_id"],
                "governance_decision_digest": governance_proof["decision_digest"]}
