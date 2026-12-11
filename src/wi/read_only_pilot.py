"""Bounded, authenticated read-only institutional pilot registry.

This service prepares and records pilot governance only. It never starts agents,
executes callbacks, contacts providers, or performs financial/external actions.
"""
from __future__ import annotations
from contextlib import closing

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now

READ_ONLY_CAPABILITIES = {"runtime.status.read", "context.read", "artifact.read"}


class ReadOnlyPilot:
    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str,
                 owner_sessions: Any, runtime_sessions: Any,
                 registered_agent_ids: list[str]):
        if not owner_id or not owner_id.strip():
            raise ValueError("Canonical Owner identity is required")
        if Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Pilot registry and ledger must share one database")
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if not callable(getattr(runtime_sessions, "verify", None)):
            raise ValueError("Trusted runtime SessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(database).resolve():
            raise ValueError("OwnerSessionAuthority and pilot registry must share one database")
        if Path(runtime_sessions.database).resolve() != Path(database).resolve():
            raise ValueError("Runtime SessionAuthority and pilot registry must share one database")
        if not isinstance(registered_agent_ids, list) or any(
            not isinstance(agent_id, str) or not agent_id.strip() for agent_id in registered_agent_ids
        ):
            raise ValueError("Canonical registered agent identities must be a list of non-empty strings")
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.registered_agent_ids = set(registered_agent_ids)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS read_only_pilots (
                pilot_id TEXT PRIMARY KEY, status TEXT NOT NULL,
                principal_ids_json TEXT NOT NULL, capabilities_json TEXT NOT NULL,
                approval_ref TEXT NOT NULL, scope_json TEXT NOT NULL,
                created_at TEXT NOT NULL, completed_at TEXT,
                reviewer_id TEXT, evidence_refs_json TEXT,
                reviewer_runtime_version TEXT, owner_accepted_at TEXT,
                owner_acceptance_ref TEXT)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(read_only_pilots)")}
            for name in ("reviewer_runtime_version", "owner_accepted_at", "owner_acceptance_ref"):
                if name not in columns:
                    db.execute("ALTER TABLE read_only_pilots ADD COLUMN " + name + " TEXT")

    def _owner(self, owner_token: str, *, _connection: sqlite3.Connection | None = None) -> str:
        if self.owner_sessions is None:
            raise PermissionError("Trusted OwnerSessionAuthority is not configured")
        try:
            identity = self.owner_sessions.verify(owner_token,_connection=_connection)
        except Exception as exc:
            raise PermissionError("A valid FGT Owner session is required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the canonical Owner may control a pilot")
        return identity.owner_id

    def _reviewer(self, agent_token: str, *, _connection: sqlite3.Connection | None = None):
        try:
            _, principal = self.runtime_sessions.verify(agent_token,_connection=_connection)
        except Exception as exc:
            raise PermissionError("A valid independent runtime reviewer session is required") from exc
        if principal.agent_id not in self.registered_agent_ids:
            raise PermissionError("Reviewer is not a registered institutional agent")
        if not (set(principal.departments) & {"whetzy-audit", "financial-audit", "global-audit"}):
            raise PermissionError("Pilot reviewer must belong to an approved audit department")
        if not (set(principal.skills) & {"quality-assurance", "systematic-review", "audit-trail-integrity"}):
            raise PermissionError("Pilot reviewer lacks an approved quality/audit competency")
        return principal

    def prepare(self, *, owner_token: str, pilot_id: str, principal_ids: list[str],
                approval_ref: str, scope: dict) -> dict:
        if not isinstance(pilot_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{3,80}", pilot_id):
            raise ValueError("Invalid pilot identifier")
        if not isinstance(principal_ids, list) or not 2 <= len(principal_ids) <= 4:
            raise ValueError("A read-only pilot requires 2-4 principals")
        if any(not isinstance(x, str) or not x.strip() for x in principal_ids):
            raise ValueError("Pilot principals must be unique non-empty identities")
        if len(set(principal_ids)) != len(principal_ids):
            raise ValueError("Pilot principals must be unique non-empty identities")
        if not set(principal_ids) <= self.registered_agent_ids:
            raise ValueError("Every pilot principal must be a registered runtime agent")
        if not isinstance(approval_ref, str) or not approval_ref.strip() or len(approval_ref) > 256:
            raise ValueError("Explicit Owner approval reference is required")
        if not isinstance(scope, dict) or set(scope) != {"capabilities", "external_effects", "financial_actions"}:
            raise ValueError("Pilot scope must contain exactly capabilities, external_effects and financial_actions")
        requested = scope.get("capabilities")
        if (not isinstance(requested, list) or not requested
                or any(not isinstance(x, str) or not x.strip() for x in requested)
                or len(set(requested)) != len(requested)
                or not set(requested) <= READ_ONLY_CAPABILITIES):
            raise PermissionError("Pilot scope contains an unsupported, duplicate or mutating capability")
        if scope.get("external_effects") is not False or scope.get("financial_actions") is not False:
            raise PermissionError("Pilot must explicitly disable external and financial effects")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner_id=self._owner(owner_token,_connection=db)
            if db.execute("SELECT 1 FROM read_only_pilots WHERE pilot_id=?", (pilot_id,)).fetchone():
                raise ValueError("Pilot identifier already exists")
            db.execute("""INSERT INTO read_only_pilots
                (pilot_id,status,principal_ids_json,capabilities_json,approval_ref,scope_json,
                 created_at,completed_at,reviewer_id,evidence_refs_json,
                 reviewer_runtime_version,owner_accepted_at,owner_acceptance_ref)
                VALUES(?,?,?,?,?,?,?,NULL,NULL,NULL,NULL,NULL,NULL)""",
                (pilot_id, "PREPARED", canonical_json(sorted(principal_ids)),
                 canonical_json(sorted(requested)), approval_ref, canonical_json(scope), now))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner-session",
                domain="operations", event_type="read_only_pilot.prepared",
                aggregate_id=pilot_id, correlation_id=pilot_id,
                payload={"principal_count": len(principal_ids), "capabilities": sorted(requested),
                         "external_effects": False, "financial_actions": False,
                         "approval_ref": approval_ref})
        return {"pilot_id": pilot_id, "status": "PREPARED",
                "principal_ids": sorted(principal_ids), "capabilities": sorted(requested),
                "execution_started": False}

    def record_independent_pass(self, *, agent_token: str, pilot_id: str,
                                evidence_refs: list[str]) -> dict:
        if not isinstance(pilot_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{3,80}", pilot_id):
            raise ValueError("Invalid pilot identifier")
        if not isinstance(evidence_refs, list) or not evidence_refs or len(evidence_refs) > 32:
            raise ValueError("Bounded independent evidence references are required")
        if any(not isinstance(x, str) or not x.strip() or len(x) > 1024 for x in evidence_refs):
            raise ValueError("Evidence references must be unique and bounded")
        if len(set(evidence_refs)) != len(evidence_refs):
            raise ValueError("Evidence references must be unique and bounded")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            reviewer=self._reviewer(agent_token,_connection=db)
            row = db.execute("SELECT * FROM read_only_pilots WHERE pilot_id=?", (pilot_id,)).fetchone()
            if row is None:
                raise KeyError(pilot_id)
            if row["status"] != "PREPARED":
                raise ValueError("Only a prepared pilot can receive independent review")
            if reviewer.agent_id in json.loads(row["principal_ids_json"]):
                raise PermissionError("A pilot participant cannot independently review the same pilot")
            db.execute("""UPDATE read_only_pilots SET status='INDEPENDENT_PASS',
                completed_at=?,reviewer_id=?,evidence_refs_json=?,reviewer_runtime_version=?
                WHERE pilot_id=? AND status='PREPARED'""",
                (now, reviewer.agent_id, canonical_json(evidence_refs),
                 reviewer.runtime_version, pilot_id))
            self.ledger.append_in_transaction(db, actor_id=reviewer.agent_id,
                actor_version=reviewer.runtime_version, domain="operations",
                event_type="read_only_pilot.independent_pass",
                aggregate_id=pilot_id, correlation_id=pilot_id,
                payload={"reviewer_id": reviewer.agent_id, "evidence_refs": evidence_refs,
                         "principal_count": len(json.loads(row["principal_ids_json"]))})
        return {"pilot_id": pilot_id, "status": "INDEPENDENT_PASS",
                "reviewer_id": reviewer.agent_id, "evidence_refs": evidence_refs}

    def record_owner_acceptance(self, *, owner_token: str, pilot_id: str,
                                acceptance_ref: str) -> dict:
        if not isinstance(pilot_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{3,80}", pilot_id):
            raise ValueError("Invalid pilot identifier")
        if not isinstance(acceptance_ref, str) or not acceptance_ref.strip() or len(acceptance_ref) > 512:
            raise ValueError("A bounded Owner acceptance evidence reference is required")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            owner_id=self._owner(owner_token,_connection=db)
            row = db.execute("SELECT status,reviewer_id,evidence_refs_json FROM read_only_pilots WHERE pilot_id=?",
                             (pilot_id,)).fetchone()
            if row is None:
                raise KeyError(pilot_id)
            if row["status"] != "INDEPENDENT_PASS" or not row["reviewer_id"] or not row["evidence_refs_json"]:
                raise ValueError("Owner acceptance requires a recorded independent pass")
            db.execute("""UPDATE read_only_pilots SET status='OWNER_ACCEPTED',
                owner_accepted_at=?,owner_acceptance_ref=? WHERE pilot_id=? AND status='INDEPENDENT_PASS'""",
                (now, acceptance_ref.strip(), pilot_id))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner-session",
                domain="operations", event_type="read_only_pilot.owner_accepted",
                aggregate_id=pilot_id, correlation_id=pilot_id,
                payload={"reviewer_id": row["reviewer_id"], "acceptance_ref": acceptance_ref.strip()})
        return {"pilot_id": pilot_id, "status": "OWNER_ACCEPTED",
                "reviewer_id": row["reviewer_id"], "acceptance_ref": acceptance_ref.strip()}

    def get_pilot_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                pilot_id: str) -> dict:
        return self.get_pilot(owner_id=self.owner_id,pilot_id=pilot_id,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def get_pilot(self, *, owner_id: str, pilot_id: str,
                  _owner_sessions: Any = None,
                  _owner_session: str | None = None) -> dict:
        """Return the exact persisted pilot record; inspection never executes the pilot."""
        if _owner_sessions is None and owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may inspect pilot records")
        if not isinstance(pilot_id, str) or not pilot_id.strip():
            raise ValueError("A pilot identifier is required")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            if _owner_sessions is not None:
                owner_id=self._owner(_owner_session,_connection=db)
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
            "reviewer_runtime_version": row["reviewer_runtime_version"],
            "owner_accepted_at": row["owner_accepted_at"],
            "owner_acceptance_ref": row["owner_acceptance_ref"],
            "evidence_refs": json.loads(row["evidence_refs_json"]) if row["evidence_refs_json"] else [],
            "execution_started": False}

    def list_pilots_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                  limit: int = 50) -> list[dict]:
        return self.list_pilots(owner_id=self.owner_id,limit=limit,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def list_pilots(self, *, owner_id: str, limit: int = 50,
                    _owner_sessions: Any = None,
                    _owner_session: str | None = None) -> list[dict]:
        """Bounded Owner-only inventory of prepared and accepted pilots."""
        if _owner_sessions is None and owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may list pilot records")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            if _owner_sessions is not None:
                owner_id=self._owner(_owner_session,_connection=db)
            ids = [row[0] for row in db.execute(
                "SELECT pilot_id FROM read_only_pilots ORDER BY created_at DESC,pilot_id LIMIT ?", (limit,))]
        if _owner_sessions is None:
            return [self.get_pilot(owner_id=owner_id,pilot_id=pilot_id) for pilot_id in ids]
        return [self.get_pilot_authenticated(owner_sessions=_owner_sessions,
            owner_session=_owner_session,pilot_id=pilot_id) for pilot_id in ids]
