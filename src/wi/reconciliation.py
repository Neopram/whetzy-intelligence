"""Owner-controlled reconciliation for external actions with uncertain outcomes.

A reconciliation decision is an auditable statement backed by an evidence reference.
It never retries, replays, or executes an external action.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from .ledger import utc_now


_DECISIONS = {"CONFIRMED_COMPLETED", "CONFIRMED_NOT_EXECUTED", "UNRESOLVED"}
_KEY = re.compile(r"^[ -~]{8,128}$")


class ReconciliationError(RuntimeError):
    """Raised when an uncertain action cannot be safely reconciled."""


class ActionReconciler:
    """Record owner decisions for uncertain/in-flight idempotent tool actions."""

    def __init__(self, database: str | Path, *, owner_id: str):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(database)
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if "runtime_action_requests" not in tables:
                raise ReconciliationError("Runtime action registry must be initialized first")
            columns = {row[1] for row in db.execute(
                "PRAGMA table_info(runtime_action_requests)")}
            if not {"agent_id", "idempotency_key", "mission_id", "status"} <= columns:
                raise ReconciliationError("Runtime action registry schema is incomplete")
            additions = {
                "reconciled_by": "TEXT",
                "reconciled_at": "TEXT",
                "reconciliation_decision": "TEXT",
                "reconciliation_evidence_ref": "TEXT",
            }
            for name, kind in additions.items():
                if name not in columns:
                    db.execute(f"ALTER TABLE runtime_action_requests ADD COLUMN {name} {kind}")
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_reconciliation_audit(
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                mission_id TEXT,
                decision TEXT NOT NULL,
                evidence_ref TEXT NOT NULL,
                owner_id TEXT NOT NULL,
                recorded_at TEXT NOT NULL
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS idx_reconciliation_action
                ON runtime_reconciliation_audit(agent_id,idempotency_key,audit_id)""")

    def resolve_authenticated(self, *, owner_sessions: Any, owner_session: str,
                              agent_id: str, idempotency_key: str, decision: str,
                              evidence_ref: str) -> dict[str, Any]:
        """Authenticate the owner session before allowing a reconciliation decision."""
        identity = owner_sessions.verify(owner_session)
        return self.resolve(agent_id=agent_id, idempotency_key=idempotency_key,
                            decision=decision, evidence_ref=evidence_ref,
                            owner_id=identity.owner_id)

    def history_authenticated(self, *, owner_sessions: Any, owner_session: str,
                              agent_id: str, idempotency_key: str) -> list[dict[str, Any]]:
        """Authenticate the owner session before exposing reconciliation history."""
        identity = owner_sessions.verify(owner_session)
        return self.history(agent_id=agent_id, idempotency_key=idempotency_key,
                            owner_id=identity.owner_id)

    def resolve(self, *, agent_id: str, idempotency_key: str, decision: str,
                evidence_ref: str, owner_id: str) -> dict[str, Any]:
        """Record a decision. Confirmed outcomes are terminal and never auto-replayed."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner may reconcile an external action")
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("agent_id is required")
        if not isinstance(idempotency_key, str) or not _KEY.fullmatch(idempotency_key):
            raise ValueError("A printable 8–128 character idempotency key is required")
        if decision not in _DECISIONS:
            raise ValueError("Unsupported reconciliation decision")
        if (not isinstance(evidence_ref, str) or not evidence_ref.strip()
                or len(evidence_ref) > 1024 or any(ord(c) < 32 for c in evidence_ref)):
            raise ValueError("A concise evidence reference is required")
        now = utc_now()
        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            action = db.execute("""SELECT mission_id,status FROM runtime_action_requests
                WHERE agent_id=? AND idempotency_key=?""",
                (agent_id, idempotency_key)).fetchone()
            if action is None:
                raise KeyError("Unknown action idempotency key")
            if action["status"] not in {"IN_PROGRESS", "UNCERTAIN"}:
                raise ReconciliationError("Only in-progress or uncertain actions can be reconciled")
            if action["status"] == "IN_PROGRESS" and decision != "UNRESOLVED":
                raise ReconciliationError(
                    "An in-flight action must first become uncertain before an outcome can be confirmed"
                )
            if decision == "CONFIRMED_COMPLETED":
                next_status = "RECONCILED_COMPLETED"
            elif decision == "CONFIRMED_NOT_EXECUTED":
                next_status = "RECONCILED_NOT_EXECUTED"
            else:
                next_status = action["status"]
            db.execute("""INSERT INTO runtime_reconciliation_audit
                (agent_id,idempotency_key,mission_id,decision,evidence_ref,owner_id,recorded_at)
                VALUES(?,?,?,?,?,?,?)""",
                (agent_id, idempotency_key, action["mission_id"], decision,
                 evidence_ref.strip(), owner_id, now))
            if decision != "UNRESOLVED":
                changed = db.execute("""UPDATE runtime_action_requests
                    SET status=?,reconciled_by=?,reconciled_at=?,
                        reconciliation_decision=?,reconciliation_evidence_ref=?
                    WHERE agent_id=? AND idempotency_key=? AND status IN ('IN_PROGRESS','UNCERTAIN')""",
                    (next_status, owner_id, now, decision, evidence_ref.strip(),
                     agent_id, idempotency_key)).rowcount
                if changed != 1:
                    raise ReconciliationError("Action state changed during reconciliation")
        return {
            "agent_id": agent_id,
            "idempotency_key": idempotency_key,
            "mission_id": action["mission_id"],
            "previous_status": action["status"],
            "status": next_status,
            "decision": decision,
            "evidence_ref": evidence_ref.strip(),
            "reconciled_by": owner_id if decision != "UNRESOLVED" else None,
            "reconciled_at": now if decision != "UNRESOLVED" else None,
            "automatic_replay": False,
        }

    def history(self, *, agent_id: str, idempotency_key: str,
                owner_id: str) -> list[dict[str, Any]]:
        """Return the append-only reconciliation history to the configured owner."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner may inspect reconciliation history")
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT mission_id,decision,evidence_ref,owner_id,recorded_at
                FROM runtime_reconciliation_audit
                WHERE agent_id=? AND idempotency_key=? ORDER BY audit_id""",
                (agent_id, idempotency_key)).fetchall()
        return [dict(row) for row in rows]
