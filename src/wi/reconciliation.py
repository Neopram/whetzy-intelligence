"""Owner-controlled reconciliation for external actions with uncertain outcomes.

A reconciliation decision is an auditable statement backed by an evidence reference.
It never retries, replays, or executes an external action.
"""
from __future__ import annotations
from contextlib import closing

import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from .ledger import EventLedger, utc_now


_DECISIONS = {"CONFIRMED_COMPLETED", "CONFIRMED_NOT_EXECUTED", "UNRESOLVED"}
_KEY = re.compile(r"^[ -~]{8,128}$")


class ReconciliationError(RuntimeError):
    """Raised when an uncertain action cannot be safely reconciled."""


class ActionReconciler:
    """Record owner decisions for uncertain/in-flight idempotent tool actions."""

    def __init__(self, database: str | Path, *, owner_id: str, ledger: EventLedger | None = None):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(database)
        self.owner_id = owner_id
        self.ledger = ledger
        if ledger is not None and Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Action reconciliation and event ledger must share one database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            # Runtime action columns may be upgraded by multiple workers at startup.
            db.execute("BEGIN IMMEDIATE")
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
            db.execute("""CREATE TABLE IF NOT EXISTS resource_budget_reconciliations (
                reservation_type TEXT NOT NULL CHECK(reservation_type IN ('PRIMARY','AUXILIARY')),
                request_id TEXT NOT NULL, owner_id TEXT NOT NULL, disposition TEXT NOT NULL,
                evidence_ref TEXT NOT NULL, accounted_units INTEGER, recorded_at TEXT NOT NULL,
                PRIMARY KEY(reservation_type,request_id))""")
            if "resource_dimension_reservations" in tables:
                budget_columns = {row[1] for row in db.execute(
                    "PRAGMA table_info(resource_dimension_reservations)")}
                if "actual_is_estimate" not in budget_columns:
                    db.execute("ALTER TABLE resource_dimension_reservations ADD COLUMN actual_is_estimate INTEGER NOT NULL DEFAULT 0")

    def list_unresolved(self, *, owner_id: str, limit: int = 200) -> list[dict[str, Any]]:
        """Owner-only inventory of actions whose external outcome is still uncertain."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner may inspect unresolved external actions")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT agent_id,idempotency_key,mission_id,status,created_at
                FROM runtime_action_requests WHERE status IN ('IN_PROGRESS','UNCERTAIN')
                ORDER BY created_at,agent_id,idempotency_key LIMIT ?""", (limit,)).fetchall()
        return [dict(row) for row in rows]

    def resolve_authenticated(self, *, owner_sessions: Any, owner_session: str,
                              agent_id: str, idempotency_key: str, decision: str,
                              evidence_ref: str) -> dict[str, Any]:
        """Authenticate the owner session before allowing a reconciliation decision."""
        # The authoritative verification is repeated inside the same write
        # transaction that reconciles the action and its auxiliary reservation.
        return self.resolve(agent_id=agent_id, idempotency_key=idempotency_key,
                            decision=decision, evidence_ref=evidence_ref,
                            owner_id=self.owner_id, _owner_sessions=owner_sessions,
                            _owner_session=owner_session)

    def history_authenticated(self, *, owner_sessions: Any, owner_session: str,
                              agent_id: str, idempotency_key: str) -> list[dict[str, Any]]:
        """Verify Owner authority and read history in one consistent SQLite transaction."""
        if not isinstance(agent_id, str) or not agent_id.strip() or len(agent_id) > 128:
            raise ValueError("agent_id must contain 1–128 characters")
        if not isinstance(idempotency_key, str) or not _KEY.fullmatch(idempotency_key):
            raise ValueError("A printable 8–128 character idempotency key is required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            identity = owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Authenticated session is not the configured Owner")
            rows = db.execute("""SELECT mission_id,decision,evidence_ref,owner_id,recorded_at
                FROM runtime_reconciliation_audit
                WHERE agent_id=? AND idempotency_key=? ORDER BY audit_id""",
                (agent_id, idempotency_key)).fetchall()
            return [dict(row) for row in rows]

    def list_unresolved_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                      limit: int = 200) -> list[dict[str, Any]]:
        """Verify Owner authority and list unresolved actions in one read transaction."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            identity = owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Authenticated session is not the configured Owner")
            rows = db.execute("""SELECT agent_id,idempotency_key,mission_id,status,created_at
                FROM runtime_action_requests WHERE status IN ('IN_PROGRESS','UNCERTAIN')
                ORDER BY created_at,agent_id,idempotency_key LIMIT ?""", (limit,)).fetchall()
            return [dict(row) for row in rows]

    def resolve(self, *, agent_id: str, idempotency_key: str, decision: str,
                evidence_ref: str, owner_id: str, _owner_sessions: Any = None,
                _owner_session: str | None = None) -> dict[str, Any]:
        """Record a decision. Confirmed outcomes are terminal and never auto-replayed."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner may reconcile an external action")
        if self.ledger is None:
            raise ReconciliationError("Shared EventLedger is required for auditable action reconciliation")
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
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                owner_id = identity.owner_id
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
                next_status = "UNCERTAIN" if action["status"] == "IN_PROGRESS" else action["status"]
            budget_disposition = "NOT_APPLICABLE"
            if decision != "UNRESOLVED":
                tables = {row[0] for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                if "resource_dimension_reservations" in tables:
                    if self.ledger is None:
                        raise ReconciliationError("Shared EventLedger is required to reconcile a tool budget atomically")
                    budget_request_id = "tool:" + hashlib.sha256(
                        (agent_id + ":" + idempotency_key).encode("utf-8")).hexdigest()
                    budget = db.execute("""SELECT * FROM resource_dimension_reservations
                        WHERE request_id=?""", (budget_request_id,)).fetchone()
                    if budget is not None:
                        if budget["actor_id"] != agent_id or budget["dimension"] != "tool":
                            raise ReconciliationError("Tool budget reservation does not match the action identity")
                        previous_budget_status = budget["status"]
                        previous_estimated = bool(budget["actual_is_estimate"])
                        if decision == "CONFIRMED_COMPLETED":
                            if previous_budget_status == "RELEASED":
                                raise ReconciliationError("Completed action conflicts with a released tool budget")
                            if previous_budget_status == "SETTLED" and not previous_estimated:
                                disposition = "SETTLE_EVIDENCED_USAGE"
                                final_units = budget["actual_units"]
                                estimate_flag = 0
                            else:
                                disposition = "SETTLE_AT_RESERVED_ESTIMATE"
                                final_units = (budget["actual_units"] if previous_budget_status == "SETTLED"
                                               else budget["reserved_units"])
                                estimate_flag = 1
                            next_budget_status = "SETTLED"
                        else:
                            if previous_budget_status == "SETTLED" and not previous_estimated:
                                # The external side effect may be absent even though the tool invocation
                                # consumed measured resources. Preserve measured usage; resolve action state separately.
                                disposition = "SETTLE_EVIDENCED_USAGE"
                                final_units = budget["actual_units"]
                                estimate_flag = 0
                                next_budget_status = "SETTLED"
                            else:
                                disposition = "RELEASE_CONFIRMED_UNUSED"
                                final_units = None
                                estimate_flag = 0
                                next_budget_status = "RELEASED"
                        prior_budget = db.execute("""SELECT owner_id,disposition,evidence_ref,accounted_units
                            FROM resource_budget_reconciliations
                            WHERE reservation_type='AUXILIARY' AND request_id=?""",
                            (budget_request_id,)).fetchone()
                        if prior_budget is not None:
                            if ((prior_budget["owner_id"], prior_budget["disposition"], prior_budget["evidence_ref"]) != (
                                    owner_id, disposition, evidence_ref.strip())
                                    or prior_budget["accounted_units"] != final_units):
                                raise ReconciliationError("Tool budget was already reconciled with different evidence or usage")
                            if (budget["status"] != next_budget_status
                                    or budget["actual_units"] != final_units
                                    or bool(budget["actual_is_estimate"]) != bool(estimate_flag)):
                                raise ReconciliationError("Tool budget reconciliation record and reservation state disagree")
                            budget_disposition = budget["status"]
                        else:
                            overrun = int(final_units is not None and final_units > budget["reserved_units"])
                            if budget["status"] != next_budget_status or (
                                    budget["status"] == "SETTLED" and previous_estimated and not estimate_flag):
                                changed_budget = db.execute("""UPDATE resource_dimension_reservations
                                    SET status=?,actual_units=?,overrun=?,actual_is_estimate=?,settled_at=?
                                    WHERE request_id=? AND status=?""",
                                    (next_budget_status, final_units, overrun, estimate_flag, now,
                                     budget_request_id, previous_budget_status)).rowcount
                                if changed_budget != 1:
                                    raise ReconciliationError("Tool budget changed during action reconciliation")
                            db.execute("""INSERT INTO resource_budget_reconciliations
                                (reservation_type,request_id,owner_id,disposition,evidence_ref,accounted_units,recorded_at)
                                VALUES('AUXILIARY',?,?,?,?,?,?)""",
                                (budget_request_id, owner_id, disposition, evidence_ref.strip(), final_units, now))
                            budget_disposition = next_budget_status
                            if self.ledger is not None:
                                self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                                    domain="operations", event_type="resource_budget.reservation_reconciled",
                                    aggregate_id=budget_request_id, correlation_id=action["mission_id"] or idempotency_key,
                                    payload={"reservation_type":"AUXILIARY","dimension":"tool",
                                        "disposition":disposition,"evidence_ref":evidence_ref.strip(),
                                        "previous_status":previous_budget_status,"new_status":next_budget_status,
                                        "reserved_units":budget["reserved_units"],"accounted_units":final_units,
                                        "accounted_units_are_estimated":bool(estimate_flag),
                                        "action_agent_id":agent_id,"action_idempotency_key":idempotency_key})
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
            elif action["status"] == "IN_PROGRESS":
                changed = db.execute("""UPDATE runtime_action_requests SET status='UNCERTAIN'
                    WHERE agent_id=? AND idempotency_key=? AND status='IN_PROGRESS'""",
                    (agent_id,idempotency_key)).rowcount
                if changed != 1:
                    raise ReconciliationError("Action state changed while marking its outcome uncertain")
            if self.ledger is not None:
                self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                    domain="operations", event_type="runtime.action.reconciled",
                    aggregate_id=agent_id + ":" + idempotency_key,
                    correlation_id=action["mission_id"] or idempotency_key,
                    payload={"agent_id":agent_id,"idempotency_key":idempotency_key,
                        "decision":decision,"status":next_status,"evidence_ref":evidence_ref.strip(),
                        "budget_disposition":budget_disposition,"automatic_replay":False})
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
            "budget_disposition": budget_disposition,
        }

    def history(self, *, agent_id: str, idempotency_key: str,
                owner_id: str) -> list[dict[str, Any]]:
        """Return the append-only reconciliation history to the configured owner."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner may inspect reconciliation history")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT mission_id,decision,evidence_ref,owner_id,recorded_at
                FROM runtime_reconciliation_audit
                WHERE agent_id=? AND idempotency_key=? ORDER BY audit_id""",
                (agent_id, idempotency_key)).fetchall()
        return [dict(row) for row in rows]
