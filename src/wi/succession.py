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

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str):
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        if not owner_id.strip():
            raise ValueError("owner_id is required")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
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

    def create_role(self, *, role_id: str, title: str, department: str,
                    incumbent_agent_id: str, criticality: str, actor_id: str) -> dict[str, Any]:
        """Register a critical position and its current incumbent."""
        fields = (role_id, title, department, incumbent_agent_id, criticality, actor_id)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("All succession role fields must be non-empty strings")
        created = utc_now()
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO succession_roles VALUES (?,?,?,?,?,?)",
                       (role_id, title, department, incumbent_agent_id, criticality, created))
        event = self.ledger.append(actor_id=actor_id, actor_version="core", domain=department,
            event_type="succession.role.registered", aggregate_id=role_id, correlation_id=role_id,
            payload={"title": title, "incumbent_agent_id": incumbent_agent_id,
                     "criticality": criticality})
        return self.get_role(role_id) | {"event_id": event.event_id}

    def add_candidate(self, *, role_id: str, candidate_agent_id: str, actor_id: str) -> dict[str, Any]:
        """Add a potential successor without changing their current role or access."""
        if not candidate_agent_id.strip() or not actor_id.strip():
            raise ValueError("candidate_agent_id and actor_id are required")
        role = self.get_role(role_id)
        if candidate_agent_id == role["incumbent_agent_id"]:
            raise ValueError("The incumbent cannot be their own successor")
        now = utc_now()
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO succession_candidates VALUES (?,?,?,?,?,?,?,?)",
                       (role_id, candidate_agent_id, "CANDIDATE", "[]", 0, None, None, now))
        event = self.ledger.append(actor_id=actor_id, actor_version="core",
            domain=role["department"], event_type="succession.candidate.added",
            aggregate_id=role_id, correlation_id=role_id,
            payload={"candidate_agent_id": candidate_agent_id})
        return {"role_id": role_id, "candidate_agent_id": candidate_agent_id,
                "status": "CANDIDATE", "event_id": event.event_id}

    def assess_readiness(self, *, role_id: str, candidate_agent_id: str,
                         evidence_refs: list[str], sample_size: int, assessor_id: str,
                         runtime_version: str, result: str, actor_id: str) -> dict[str, Any]:
        """Mark a candidate READY only after independent, evidence-linked continuity tests."""
        if not evidence_refs or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            raise ValueError("Readiness requires evidence references")
        if isinstance(sample_size, bool) or not isinstance(sample_size, int) or sample_size < 1:
            raise ValueError("Readiness sample_size must be positive")
        if assessor_id == candidate_agent_id:
            raise ValueError("A candidate cannot assess their own succession readiness")
        if result not in {"PASS", "FAIL"}:
            raise ValueError("Readiness result must be PASS or FAIL")
        role = self.get_role(role_id)
        now = utc_now()
        status = "READY" if result == "PASS" else "NOT_READY"
        with sqlite3.connect(self.database) as db:
            changed = db.execute("""UPDATE succession_candidates SET status=?, evidence_json=?,
                sample_size=?, assessor_id=?, runtime_version=?, updated_at=?
                WHERE role_id=? AND candidate_agent_id=?""",
                (status, json.dumps(evidence_refs), sample_size, assessor_id, runtime_version,
                 now, role_id, candidate_agent_id)).rowcount
            if not changed:
                raise KeyError((role_id, candidate_agent_id))
        event = self.ledger.append(actor_id=actor_id, actor_version=runtime_version,
            domain=role["department"], event_type="succession.readiness.assessed",
            aggregate_id=role_id, correlation_id=role_id,
            payload={"candidate_agent_id": candidate_agent_id, "status": status,
                     "evidence_refs": evidence_refs, "sample_size": sample_size,
                     "assessor_id": assessor_id, "runtime_version": runtime_version})
        return self.get_role(role_id) | {"event_id": event.event_id}

    def appoint_successor(self, *, role_id: str, candidate_agent_id: str,
                          owner_id: str, approval_ref: str) -> dict[str, Any]:
        """Record owner-ratified succession; this does not grant runtime capabilities."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner can ratify succession")
        if not approval_ref.strip():
            raise ValueError("approval_ref is required")
        role = self.get_role(role_id)
        candidate = next((item for item in role["candidates"]
                          if item["candidate_agent_id"] == candidate_agent_id), None)
        if candidate is None:
            raise KeyError((role_id, candidate_agent_id))
        if candidate["status"] != "READY":
            raise ValueError("Candidate must pass independent succession readiness assessment")
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE succession_roles SET incumbent_agent_id=? WHERE role_id=?",
                       (candidate_agent_id, role_id))
        event = self.ledger.append(actor_id=owner_id, actor_version="owner",
            domain=role["department"], event_type="succession.owner_ratified",
            aggregate_id=role_id, correlation_id=role_id,
            payload={"previous_incumbent": role["incumbent_agent_id"],
                     "new_incumbent": candidate_agent_id, "approval_ref": approval_ref,
                     "permissions_changed": False})
        return self.get_role(role_id) | {"event_id": event.event_id,
                                        "note": "Role succession recorded; permissions must be provisioned separately."}

    def get_role(self, role_id: str) -> dict[str, Any]:
        """Return a role and its readiness-evidenced successor candidates."""
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            role = db.execute("SELECT * FROM succession_roles WHERE role_id=?", (role_id,)).fetchone()
            if role is None:
                raise KeyError(role_id)
            candidates = db.execute("SELECT * FROM succession_candidates WHERE role_id=?",
                                    (role_id,)).fetchall()
        result = dict(role)
        result["candidates"] = []
        for row in candidates:
            item = dict(row)
            item["evidence_refs"] = json.loads(item.pop("evidence_json"))
            result["candidates"].append(item)
        return result
