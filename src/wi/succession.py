"""Evidence-gated succession planning for critical WI roles.

Succession readiness is a continuity property, not a permission grant or automatic appointment.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .ledger import EventLedger, utc_now


class SuccessionRegistry:
    """Track incumbents, deputies, readiness evidence and owner-ratified handovers."""

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str):
        self.database = str(Path(database).resolve())
        self.ledger = ledger
        self.owner_id = owner_id
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("SuccessionRegistry and EventLedger must share one database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("""CREATE TABLE IF NOT EXISTS succession_roles (
                role_id TEXT PRIMARY KEY, title TEXT NOT NULL, department TEXT NOT NULL,
                incumbent_agent_id TEXT NOT NULL, criticality TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS succession_candidates (
                role_id TEXT NOT NULL REFERENCES succession_roles(role_id),
                candidate_agent_id TEXT NOT NULL, status TEXT NOT NULL,
                evidence_json TEXT NOT NULL, sample_size INTEGER NOT NULL,
                assessor_id TEXT, runtime_version TEXT, updated_at TEXT NOT NULL,
                PRIMARY KEY(role_id, candidate_agent_id))""")

    def _assert_transaction(self, db: sqlite3.Connection) -> None:
        if not db.in_transaction:
            raise ValueError("SuccessionRegistry requires an active caller-owned transaction")
        actual = db.execute("PRAGMA database_list").fetchone()[2]
        if not actual or Path(actual).resolve() != Path(self.database).resolve():
            raise ValueError("SuccessionRegistry and caller transaction must share one database")

    @staticmethod
    def _get_role(db: sqlite3.Connection, role_id: str) -> dict[str, Any]:
        db.row_factory = sqlite3.Row
        role = db.execute("SELECT * FROM succession_roles WHERE role_id=?", (role_id,)).fetchone()
        if role is None:
            raise KeyError(role_id)
        candidates = db.execute(
            "SELECT * FROM succession_candidates WHERE role_id=?",
            (role_id,),
        ).fetchall()
        result = dict(role)
        result["candidates"] = []
        for row in candidates:
            item = dict(row)
            item["evidence_refs"] = json.loads(item.pop("evidence_json"))
            result["candidates"].append(item)
        return result

    def create_role_in_transaction(self, db: sqlite3.Connection, *, role_id: str, title: str,
                                   department: str, incumbent_agent_id: str, criticality: str,
                                   actor_id: str) -> dict[str, Any]:
        """Create role and append its ledger event in the caller's transaction."""
        self._assert_transaction(db)
        fields = (role_id, title, department, incumbent_agent_id, criticality, actor_id)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("All succession role fields must be non-empty strings")
        created = utc_now()
        db.execute("INSERT INTO succession_roles VALUES (?,?,?,?,?,?)",
                   (role_id, title, department, incumbent_agent_id, criticality, created))
        event = self.ledger.append_in_transaction(
            db, actor_id=actor_id, actor_version="core", domain=department,
            event_type="succession.role.registered", aggregate_id=role_id,
            correlation_id=role_id,
            payload={"title": title, "incumbent_agent_id": incumbent_agent_id,
                     "criticality": criticality})
        return self._get_role(db, role_id) | {"event_id": event.event_id}

    def create_role(self, *, role_id: str, title: str, department: str,
                    incumbent_agent_id: str, criticality: str, actor_id: str) -> dict[str, Any]:
        """Atomic standalone wrapper for trusted internal callers."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            return self.create_role_in_transaction(
                db, role_id=role_id, title=title, department=department,
                incumbent_agent_id=incumbent_agent_id, criticality=criticality, actor_id=actor_id)

    def add_candidate_in_transaction(self, db: sqlite3.Connection, *, role_id: str,
                                     candidate_agent_id: str, actor_id: str) -> dict[str, Any]:
        """Add a candidate and append the event in the caller's transaction."""
        self._assert_transaction(db)
        if not isinstance(candidate_agent_id, str) or not candidate_agent_id.strip() or not isinstance(actor_id, str) or not actor_id.strip():
            raise ValueError("candidate_agent_id and actor_id are required")
        role = self._get_role(db, role_id)
        if candidate_agent_id == role["incumbent_agent_id"]:
            raise ValueError("The incumbent cannot be their own successor")
        now = utc_now()
        db.execute("INSERT INTO succession_candidates VALUES (?,?,?,?,?,?,?,?)",
                   (role_id, candidate_agent_id, "CANDIDATE", "[]", 0, None, None, now))
        event = self.ledger.append_in_transaction(
            db, actor_id=actor_id, actor_version="core", domain=role["department"],
            event_type="succession.candidate.added", aggregate_id=role_id,
            correlation_id=role_id, payload={"candidate_agent_id": candidate_agent_id})
        return {"role_id": role_id, "candidate_agent_id": candidate_agent_id,
                "status": "CANDIDATE", "event_id": event.event_id}

    def add_candidate(self, *, role_id: str, candidate_agent_id: str, actor_id: str) -> dict[str, Any]:
        """Atomic standalone wrapper for trusted internal callers."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            return self.add_candidate_in_transaction(
                db, role_id=role_id, candidate_agent_id=candidate_agent_id, actor_id=actor_id)

    def assess_readiness_in_transaction(self, db: sqlite3.Connection, *, role_id: str,
                                        candidate_agent_id: str, evidence_refs: list[str],
                                        sample_size: int, assessor_id: str, runtime_version: str,
                                        result: str, actor_id: str) -> dict[str, Any]:
        """Persist readiness and its evidence event in the caller's transaction."""
        self._assert_transaction(db)
        if not isinstance(evidence_refs, list) or not evidence_refs or any(
                not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            raise ValueError("Readiness requires evidence references")
        if isinstance(sample_size, bool) or not isinstance(sample_size, int) or sample_size < 1:
            raise ValueError("Readiness sample_size must be positive")
        if not all(isinstance(value, str) and value.strip() for value in
                   (candidate_agent_id, assessor_id, runtime_version, actor_id)):
            raise ValueError("Candidate, assessor, runtime version and actor are required")
        if assessor_id == candidate_agent_id:
            raise ValueError("A candidate cannot assess their own succession readiness")
        if result not in {"PASS", "FAIL"}:
            raise ValueError("Readiness result must be PASS or FAIL")
        role = self._get_role(db, role_id)
        now = utc_now()
        status = "READY" if result == "PASS" else "NOT_READY"
        changed = db.execute("""UPDATE succession_candidates SET status=?, evidence_json=?,
            sample_size=?, assessor_id=?, runtime_version=?, updated_at=?
            WHERE role_id=? AND candidate_agent_id=?""",
            (status, json.dumps(evidence_refs), sample_size, assessor_id, runtime_version,
             now, role_id, candidate_agent_id)).rowcount
        if not changed:
            raise KeyError((role_id, candidate_agent_id))
        event = self.ledger.append_in_transaction(
            db, actor_id=actor_id, actor_version=runtime_version, domain=role["department"],
            event_type="succession.readiness.assessed", aggregate_id=role_id,
            correlation_id=role_id,
            payload={"candidate_agent_id": candidate_agent_id, "status": status,
                     "evidence_refs": evidence_refs, "sample_size": sample_size,
                     "assessor_id": assessor_id, "runtime_version": runtime_version})
        return self._get_role(db, role_id) | {"event_id": event.event_id}

    def assess_readiness(self, *, role_id: str, candidate_agent_id: str,
                         evidence_refs: list[str], sample_size: int, assessor_id: str,
                         runtime_version: str, result: str, actor_id: str) -> dict[str, Any]:
        """Atomic standalone wrapper for trusted internal callers."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            return self.assess_readiness_in_transaction(
                db, role_id=role_id, candidate_agent_id=candidate_agent_id,
                evidence_refs=evidence_refs, sample_size=sample_size, assessor_id=assessor_id,
                runtime_version=runtime_version, result=result, actor_id=actor_id)

    def appoint_successor_in_transaction(self, db: sqlite3.Connection, *, role_id: str,
                                         candidate_agent_id: str, owner_id: str,
                                         approval_ref: str) -> dict[str, Any]:
        """Ratify a ready successor and append the event in the caller's transaction."""
        self._assert_transaction(db)
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner can ratify succession")
        if not isinstance(approval_ref, str) or not approval_ref.strip():
            raise ValueError("approval_ref is required")
        role = self._get_role(db, role_id)
        candidate = next((item for item in role["candidates"]
                          if item["candidate_agent_id"] == candidate_agent_id), None)
        if candidate is None:
            raise KeyError((role_id, candidate_agent_id))
        if candidate["status"] != "READY":
            raise ValueError("Candidate must pass independent succession readiness assessment")
        db.execute("UPDATE succession_roles SET incumbent_agent_id=? WHERE role_id=?",
                   (candidate_agent_id, role_id))
        event = self.ledger.append_in_transaction(
            db, actor_id=owner_id, actor_version="owner", domain=role["department"],
            event_type="succession.owner_ratified", aggregate_id=role_id,
            correlation_id=role_id,
            payload={"previous_incumbent": role["incumbent_agent_id"],
                     "new_incumbent": candidate_agent_id, "approval_ref": approval_ref,
                     "permissions_changed": False})
        return self._get_role(db, role_id) | {
            "event_id": event.event_id,
            "note": "Role succession recorded; permissions must be provisioned separately."}

    def appoint_successor(self, *, role_id: str, candidate_agent_id: str,
                          owner_id: str, approval_ref: str) -> dict[str, Any]:
        """Atomic standalone wrapper for trusted internal callers."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            return self.appoint_successor_in_transaction(
                db, role_id=role_id, candidate_agent_id=candidate_agent_id,
                owner_id=owner_id, approval_ref=approval_ref)

    def get_role(self, role_id: str) -> dict[str, Any]:
        """Return a role and its readiness-evidenced successor candidates."""
        with self._connect() as db:
            return self._get_role(db, role_id)
