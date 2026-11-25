"""Bounded read-only institutional pilot plan and evidence registry.

The harness prepares and records a pilot; it does not start agents or execute callbacks.
A pilot pass requires 2-4 named principals, exact read-only scope, Owner approval,
independent reviewer evidence and explicit evidence references.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from .ledger import EventLedger, canonical_json, utc_now


READ_ONLY_CAPABILITIES = {"runtime.status.read", "context.read", "artifact.read"}


class ReadOnlyPilot:
    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str):
        if not owner_id or not owner_id.strip():
            raise ValueError("Canonical Owner identity is required")
        if Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Pilot registry and ledger must share one database")
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS read_only_pilots (
                pilot_id TEXT PRIMARY KEY, status TEXT NOT NULL,
                principal_ids_json TEXT NOT NULL, capabilities_json TEXT NOT NULL,
                approval_ref TEXT NOT NULL, scope_json TEXT NOT NULL,
                created_at TEXT NOT NULL, completed_at TEXT,
                reviewer_id TEXT, evidence_refs_json TEXT)""")

    def prepare(self, *, owner_id: str, pilot_id: str, principal_ids: list[str],
                approval_ref: str, scope: dict) -> dict:
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may prepare a pilot")
        if not isinstance(pilot_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{3,80}", pilot_id):
            raise ValueError("Invalid pilot identifier")
        if not isinstance(principal_ids, list) or not 2 <= len(principal_ids) <= 4:
            raise ValueError("A read-only pilot requires 2-4 principals")
        if any(not isinstance(x, str) or not x.strip() for x in principal_ids):
            raise ValueError("Pilot principals must be unique non-empty identities")
        if len(set(principal_ids)) != len(principal_ids):
            raise ValueError("Pilot principals must be unique non-empty identities")
        if not isinstance(approval_ref, str) or not approval_ref.strip() or len(approval_ref) > 256:
            raise ValueError("Explicit Owner approval reference is required")
        if not isinstance(scope, dict) or not scope:
            raise ValueError("An exact bounded read-only scope is required")
        requested = scope.get("capabilities")
        if (not isinstance(requested, list) or not requested
                or any(not isinstance(x, str) or not x.strip() for x in requested)
                or len(set(requested)) != len(requested)
                or not set(requested) <= READ_ONLY_CAPABILITIES):
            raise PermissionError("Pilot scope contains an unsupported, duplicate or mutating capability")
        if scope.get("external_effects") is not False or scope.get("financial_actions") is not False:
            raise PermissionError("Pilot must explicitly disable external and financial effects")
        now = utc_now()
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO read_only_pilots
                (pilot_id,status,principal_ids_json,capabilities_json,approval_ref,scope_json,
                 created_at,completed_at,reviewer_id,evidence_refs_json)
                VALUES(?,?,?,?,?,?,?,NULL,NULL,NULL)""",
                (pilot_id, "PREPARED", canonical_json(sorted(principal_ids)),
                 canonical_json(sorted(requested)), approval_ref, canonical_json(scope), now))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain="operations", event_type="read_only_pilot.prepared",
                aggregate_id=pilot_id, correlation_id=pilot_id,
                payload={"principal_count": len(principal_ids), "capabilities": sorted(requested),
                         "external_effects": False, "financial_actions": False,
                         "approval_ref": approval_ref})
        return {"pilot_id": pilot_id, "status": "PREPARED",
                "principal_ids": sorted(principal_ids), "capabilities": sorted(requested)}

    def record_independent_pass(self, *, owner_id: str, pilot_id: str,
                                reviewer_id: str, evidence_refs: list[str]) -> dict:
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may record pilot acceptance")
        if not isinstance(reviewer_id, str) or not reviewer_id.strip() or reviewer_id == owner_id:
            raise ValueError("An independent reviewer identity is required")
        if not isinstance(evidence_refs, list) or not evidence_refs or len(evidence_refs) > 32:
            raise ValueError("Bounded independent evidence references are required")
        if any(not isinstance(x, str) or not x.strip() or len(x) > 1024 for x in evidence_refs):
            raise ValueError("Evidence references must be unique and bounded")
        if len(set(evidence_refs)) != len(evidence_refs):
            raise ValueError("Evidence references must be unique and bounded")
        now = utc_now()
        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM read_only_pilots WHERE pilot_id=?", (pilot_id,)).fetchone()
            if row is None:
                raise KeyError(pilot_id)
            if row["status"] != "PREPARED":
                raise ValueError("Only a prepared pilot can be independently accepted")
            if reviewer_id in json.loads(row["principal_ids_json"]):
                raise PermissionError("A pilot participant cannot independently review the same pilot")
            db.execute("""UPDATE read_only_pilots SET status='INDEPENDENT_PASS',
                completed_at=?,reviewer_id=?,evidence_refs_json=? WHERE pilot_id=? AND status='PREPARED'""",
                (now, reviewer_id, canonical_json(evidence_refs), pilot_id))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain="operations", event_type="read_only_pilot.independent_pass",
                aggregate_id=pilot_id, correlation_id=pilot_id,
                payload={"reviewer_id": reviewer_id, "evidence_refs": evidence_refs,
                         "principal_count": len(json.loads(row["principal_ids_json"]))})
        return {"pilot_id": pilot_id, "status": "INDEPENDENT_PASS",
                "reviewer_id": reviewer_id, "evidence_refs": evidence_refs}


    def get_pilot(self, *, owner_id: str, pilot_id: str) -> dict:
        """Return the exact persisted pilot record; inspection never executes the pilot."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may inspect pilot records")
        if not isinstance(pilot_id, str) or not pilot_id.strip():
            raise ValueError("A pilot identifier is required")
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM read_only_pilots WHERE pilot_id=?", (pilot_id,)).fetchone()
        if row is None:
            raise KeyError(pilot_id)
        return {"pilot_id": row["pilot_id"], "status": row["status"],
            "principal_ids": json.loads(row["principal_ids_json"]),
            "capabilities": json.loads(row["capabilities_json"]),
            "approval_ref": row["approval_ref"], "scope": json.loads(row["scope_json"]),
            "created_at": row["created_at"], "completed_at": row["completed_at"],
            "reviewer_id": row["reviewer_id"],
            "evidence_refs": json.loads(row["evidence_refs_json"]) if row["evidence_refs_json"] else []}

    def list_pilots(self, *, owner_id: str, limit: int = 50) -> list[dict]:
        """Bounded Owner-only inventory of prepared and accepted pilots."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may list pilot records")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        with sqlite3.connect(self.database) as db:
            ids = [row[0] for row in db.execute(
                "SELECT pilot_id FROM read_only_pilots ORDER BY created_at DESC,pilot_id LIMIT ?", (limit,))]
        return [self.get_pilot(owner_id=owner_id, pilot_id=pilot_id) for pilot_id in ids]
