"""W10.9 independent internal capital/model-risk review and FGT decision journal."""
from __future__ import annotations

import hashlib
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

class AQILRiskGovernanceError(ValueError):
    pass

_SHA = re.compile(r"[0-9a-f]{64}")
_REVIEW_RULES = {
    "DATA_LINEAGE": {"global-audit", "financial-audit"},
    "MODEL_RISK": {"global-audit", "financial-audit"},
    "PORTFOLIO_RISK": {"financial-audit", "global-audit"},
    "OPERATIONAL_RISK": {"compliance", "global-audit"},
    "PRIVACY": {"compliance", "global-audit"},
    "PAPER_EXECUTION": {"financial-audit", "global-audit"},
}


class AQILRiskGovernance:
    OWNER_ID = "FGT"
    _SUBJECT_TABLES = {
        "EXPERIMENT": ("aqil_experiment_manifests", "experiment_id", "manifest_sha256"),
        "RUN_PLAN": ("aqil_research_run_plans", "run_id", "run_manifest_sha256"),
        "DATASET": ("aqil_dataset_manifests", "dataset_id", "data_sha256"),
    }

    def __init__(self, database: str, *, owner_sessions: Any,
                 runtime_sessions: Any, owner_id: str = "FGT"):
        if (owner_sessions is None or runtime_sessions is None or owner_id != self.OWNER_ID
                or not callable(getattr(owner_sessions, "verify", None))
                or not callable(getattr(runtime_sessions, "verify", None))):
            raise ValueError("FGT Owner and Agent session authorities are required")
        self.database = str(Path(database).resolve())
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        for label, authority in (("OwnerSessionAuthority", owner_sessions),
                                 ("RuntimeSessionAuthority", runtime_sessions)):
            authority_database = getattr(authority, "database", None)
            if (authority_database is None
                    or Path(authority_database).resolve() != Path(self.database).resolve()):
                raise ValueError(
                    f"AQILRiskGovernance and {label} must share one canonical SQLite database"
                )
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("PRAGMA busy_timeout=10000")
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS aqil_risk_reviews(
                    review_id TEXT PRIMARY KEY,subject_type TEXT NOT NULL,subject_id TEXT NOT NULL,
                    subject_sha256 TEXT NOT NULL,review_scope TEXT NOT NULL,decision TEXT NOT NULL,
                    rationale TEXT NOT NULL,evidence_sha256 TEXT NOT NULL,conflict_of_interest INTEGER NOT NULL,
                    conflict_declaration_sha256 TEXT NOT NULL,reviewer_agent_id TEXT NOT NULL,
                    reviewer_department TEXT NOT NULL,reviewed_at TEXT NOT NULL,
                    UNIQUE(subject_type,subject_id,review_scope,reviewer_agent_id));
                CREATE TABLE IF NOT EXISTS aqil_owner_risk_decisions(
                    decision_id TEXT PRIMARY KEY,subject_type TEXT NOT NULL,subject_id TEXT NOT NULL,
                    decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_sha256 TEXT NOT NULL,
                    risk_veto_present INTEGER NOT NULL,created_at TEXT NOT NULL);
                CREATE TRIGGER IF NOT EXISTS aqil_risk_reviews_no_update BEFORE UPDATE ON aqil_risk_reviews
                    BEGIN SELECT RAISE(ABORT,'AQIL risk reviews are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS aqil_risk_reviews_no_delete BEFORE DELETE ON aqil_risk_reviews
                    BEGIN SELECT RAISE(ABORT,'AQIL risk reviews are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS aqil_owner_risk_decisions_no_update BEFORE UPDATE ON aqil_owner_risk_decisions
                    BEGIN SELECT RAISE(ABORT,'AQIL owner risk decisions are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS aqil_owner_risk_decisions_no_delete BEFORE DELETE ON aqil_owner_risk_decisions
                    BEGIN SELECT RAISE(ABORT,'AQIL owner risk decisions are immutable'); END;
            """)

    def _owner(self, token: str, *, _connection: sqlite3.Connection):
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("AQIL Owner authorization requires the active caller transaction")
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if getattr(identity, "owner_id", None) != self.OWNER_ID:
            raise PermissionError("Constitutional FGT Owner authorization required")
        return identity

    def _subject_digest(self, subject_type: str, subject_id: str, *,
                        _connection: sqlite3.Connection) -> str:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise AQILRiskGovernanceError("Subject resolution requires the active decision transaction")
        spec = self._SUBJECT_TABLES.get(subject_type)
        if spec is None:
            raise AQILRiskGovernanceError("Unsupported review subject_type")
        table, key, digest = spec
        row = _connection.execute(
            f"SELECT {digest} FROM {table} WHERE {key}=?", (subject_id,)
        ).fetchone()
        if row is None:
            raise AQILRiskGovernanceError("Review subject is unavailable")
        return row[0]

    @staticmethod
    def _validate_digest(value: Any, name: str) -> None:
        if not isinstance(value, str) or not _SHA.fullmatch(value):
            raise AQILRiskGovernanceError(name + " must be lowercase SHA-256")

    @staticmethod
    def _summary_from_connection(db: sqlite3.Connection, subject_type: str,
                                 subject_id: str) -> dict[str, Any]:
        rows = db.execute(
            """SELECT review_scope,decision,reviewer_agent_id,reviewer_department,
                      conflict_of_interest,reviewed_at
               FROM aqil_risk_reviews WHERE subject_type=? AND subject_id=? ORDER BY reviewed_at""",
            (subject_type, subject_id),
        ).fetchall()
        veto = any(row[1] == "VETO" for row in rows)
        changes = any(row[1] == "REQUEST_CHANGES" for row in rows)
        return {
            "subject_type": subject_type,
            "subject_id": subject_id,
            "reviews": [
                {"scope": row[0], "decision": row[1], "reviewer": row[2],
                 "department": row[3], "conflict_of_interest": bool(row[4]),
                 "reviewed_at": row[5]}
                for row in rows
            ],
            "status": "BLOCKED_BY_RISK_VETO" if veto else (
                "REMEDIATION_REQUIRED" if changes else "INTERNAL_REVIEWS_ONLY"
            ),
            "risk_veto": veto,
            "external_legal_clearance": "NOT_PROVIDED",
            "external_security_audit": "NOT_PROVIDED",
            "promotion": "NOT_AUTHORIZED",
        }

    def review(self, *, agent_token, subject_type, subject_id, subject_sha256, review_scope,
               decision, rationale, evidence_sha256, conflict_of_interest,
               conflict_declaration_sha256):
        if not isinstance(review_scope, str):
            raise AQILRiskGovernanceError("review_scope must be text")
        if review_scope == "LEGAL_RIGHTS":
            raise PermissionError(
                "Legal/license clearance requires qualified external counsel, not an internal Agent"
            )
        required = _REVIEW_RULES.get(review_scope)
        if required is None:
            raise AQILRiskGovernanceError("Unsupported risk review scope")
        if not isinstance(conflict_of_interest, bool):
            raise AQILRiskGovernanceError("conflict_of_interest must be boolean")
        if not isinstance(decision, str):
            raise AQILRiskGovernanceError("decision must be text")
        if conflict_of_interest and decision != "RECUSAL":
            raise PermissionError("Conflicted reviewers must recuse; no approval or veto recorded")
        if not conflict_of_interest and decision not in {"APPROVE", "VETO", "REQUEST_CHANGES"}:
            raise AQILRiskGovernanceError("Unsupported review decision")
        if not isinstance(subject_type, str) or not isinstance(subject_id, str) or not subject_id:
            raise AQILRiskGovernanceError("Review subject is invalid")
        self._validate_digest(subject_sha256, "subject_sha256")
        self._validate_digest(evidence_sha256, "evidence_sha256")
        self._validate_digest(conflict_declaration_sha256, "conflict_declaration_sha256")
        if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 1600:
            raise AQILRiskGovernanceError("Review rationale is required and bounded")

        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        review_id = "aqil-risk-review-" + uuid.uuid4().hex
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            try:
                # Agent revocation/expiry, subject digest and review insert share one DB snapshot.
                _, principal = self.runtime_sessions.verify(agent_token, _connection=db)
                reviewer = getattr(principal, "agent_id", None)
                departments = set(getattr(principal, "departments", ()) or ())
                if not isinstance(reviewer, str) or not reviewer:
                    raise PermissionError("Verified reviewer identity unavailable")
                qualified = departments.intersection(required)
                if not qualified:
                    raise PermissionError("Agent department is not qualified for this risk review scope")
                actual = self._subject_digest(subject_type, subject_id, _connection=db)
                if actual != subject_sha256:
                    raise AQILRiskGovernanceError(
                        "Review digest does not match the immutable subject"
                    )
                department = sorted(qualified)[0]
                try:
                    db.execute(
                        """INSERT INTO aqil_risk_reviews VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (review_id, subject_type, subject_id, subject_sha256, review_scope,
                         decision, rationale.strip(), evidence_sha256, int(conflict_of_interest),
                         conflict_declaration_sha256, reviewer, department, now),
                    )
                except sqlite3.IntegrityError as exc:
                    raise AQILRiskGovernanceError(
                        "Reviewer already reviewed this subject and scope"
                    ) from exc
            except Exception:
                db.rollback()
                raise
        return {
            "review_id": review_id, "decision": decision, "review_scope": review_scope,
            "reviewer_agent_id": reviewer, "review_status": "INTERNAL_AGENT_REVIEW_ONLY",
            "external_legal_clearance": "NOT_PROVIDED",
            "external_security_audit": "NOT_PROVIDED",
            "promotion_authority": "FGT_DECISION_REQUIRED", "trading_authority": "NONE",
        }

    def review_summary(self, *, owner_session, subject_type, subject_id):
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            return self._summary_from_connection(db, subject_type, subject_id)

    def owner_decide(self, *, owner_session, subject_type, subject_id, decision,
                     rationale, evidence_sha256):
        if not isinstance(decision, str) or decision not in {
            "STOP", "DEFER", "REMEDIATE", "RECOMMEND_FOR_EXTERNAL_REVIEW"
        }:
            raise AQILRiskGovernanceError(
                "Owner decision must be STOP, DEFER, REMEDIATE or RECOMMEND_FOR_EXTERNAL_REVIEW"
            )
        if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 1600:
            raise AQILRiskGovernanceError("Owner rationale is required and bounded")
        self._validate_digest(evidence_sha256, "evidence_sha256")
        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        decision_id = "aqil-owner-risk-decision-" + uuid.uuid4().hex
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            try:
                self._owner(owner_session, _connection=db)
                self._subject_digest(subject_type, subject_id, _connection=db)
                summary = self._summary_from_connection(db, subject_type, subject_id)
                if summary["risk_veto"] and decision == "RECOMMEND_FOR_EXTERNAL_REVIEW":
                    raise PermissionError(
                        "A risk veto blocks promotion; FGT may only stop, defer or remediate"
                    )
                if decision == "RECOMMEND_FOR_EXTERNAL_REVIEW":
                    approvals = {
                        row["scope"] for row in summary["reviews"] if row["decision"] == "APPROVE"
                    }
                    reviewers = {
                        row["reviewer"] for row in summary["reviews"] if row["decision"] == "APPROVE"
                    }
                    departments = {
                        row["department"] for row in summary["reviews"] if row["decision"] == "APPROVE"
                    }
                    if len(approvals) < 2 or len(reviewers) < 2 or len(departments) < 2:
                        raise PermissionError(
                            "At least two distinct review scopes, reviewers and departments "
                            "are required before external-review recommendation"
                        )
                db.execute(
                    "INSERT INTO aqil_owner_risk_decisions VALUES(?,?,?,?,?,?,?,?)",
                    (decision_id, subject_type, subject_id, decision, rationale.strip(),
                     evidence_sha256, int(summary["risk_veto"]), now),
                )
            except Exception:
                db.rollback()
                raise
        return {
            "decision_id": decision_id, "decision": decision,
            "risk_veto_present": summary["risk_veto"],
            "external_review": "RECOMMENDED_NOT_PERFORMED"
            if decision == "RECOMMEND_FOR_EXTERNAL_REVIEW" else "NOT_REQUESTED",
            "research_promotion": "NOT_AUTHORIZED", "live_execution": "DISABLED",
        }

    def snapshot(self, *, owner_session, limit=100):
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 300:
            raise AQILRiskGovernanceError("limit must be between 1 and 300")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            db.row_factory = sqlite3.Row
            reviews = [dict(row) for row in db.execute(
                """SELECT review_id,subject_type,subject_id,subject_sha256,review_scope,decision,
                          reviewer_agent_id,reviewer_department,conflict_of_interest,reviewed_at
                   FROM aqil_risk_reviews ORDER BY reviewed_at DESC LIMIT ?""", (limit,)
            ).fetchall()]
            decisions = [dict(row) for row in db.execute(
                """SELECT decision_id,subject_type,subject_id,decision,risk_veto_present,created_at
                   FROM aqil_owner_risk_decisions ORDER BY created_at DESC LIMIT ?""", (limit,)
            ).fetchall()]
        return {
            "compartment": "WI_INSTITUTIONAL_RESEARCH", "read_only": True,
            "reviews": reviews, "owner_decisions": decisions,
            "external_legal_clearance": "NOT_PROVIDED",
            "external_security_audit": "NOT_PROVIDED",
            "risk_veto_blocks_promotion": True, "live_execution": "DISABLED",
        }
