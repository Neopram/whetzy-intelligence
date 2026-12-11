"""Owner-gated administration for authenticated runtime principals and sessions.

Revocations commit with a durable audit outbox in the same SQLite transaction. If the
hash-chained ledger append is unavailable, the revocation remains effective and the
audit event can be reconciled later by an authenticated Owner.
"""
from __future__ import annotations
from contextlib import closing

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now


class RuntimeAdministration:
    def __init__(self, *, owner_sessions: Any, runtime_sessions: Any,
                 ledger: EventLedger, owner_id: str = "FGT") -> None:
        if owner_sessions is None or runtime_sessions is None:
            raise ValueError("Trusted Owner and runtime session authorities are required")
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.ledger = ledger
        self.owner_id = owner_id
        self.database = str(Path(ledger.database).resolve())
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("RuntimeAdministration and OwnerSessionAuthority must share one database")
        if Path(runtime_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("RuntimeAdministration and SessionAuthority must share one database")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_admin_audit_outbox(
                outbox_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, actor_version TEXT NOT NULL,
                domain TEXT NOT NULL, event_type TEXT NOT NULL, aggregate_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL, payload_json TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('PENDING','RECONCILED')),
                created_at TEXT NOT NULL, reconciled_at TEXT, last_error TEXT)""")
            required = {"outbox_id","actor_id","actor_version","domain","event_type",
                "aggregate_id","correlation_id","payload_json","status","created_at","reconciled_at","last_error"}
            actual = {row[1] for row in db.execute("PRAGMA table_info(runtime_admin_audit_outbox)")}
            missing = required - actual
            if missing:
                raise RuntimeError("Legacy runtime_admin_audit_outbox schema is missing required columns: "
                    + ", ".join(sorted(missing)))
            db.execute("CREATE INDEX IF NOT EXISTS idx_runtime_admin_audit_outbox_status ON runtime_admin_audit_outbox(status,created_at)")

    def _authorize(self, owner_token: str, *, _connection: sqlite3.Connection | None = None) -> str:
        identity = (self.owner_sessions.verify(owner_token, _connection=_connection)
                    if _connection is not None else self.owner_sessions.verify(owner_token))
        if identity.owner_id != self.owner_id:
            raise PermissionError("Only the constitutional Owner may administer runtime identity")
        return identity.owner_id

    def _append_or_queue(self, db: sqlite3.Connection, *, actor_id: str,
                         event_type: str, aggregate_id: str, correlation_id: str,
                         payload: dict[str, Any]) -> Exception | None:
        try:
            self.ledger.append_in_transaction(
                db, actor_id=actor_id, actor_version="owner-session", domain="runtime-identity",
                event_type=event_type, aggregate_id=aggregate_id,
                correlation_id=correlation_id, payload=payload,
            )
            return None
        except Exception as exc:
            db.execute("""INSERT INTO runtime_admin_audit_outbox
                (outbox_id,actor_id,actor_version,domain,event_type,aggregate_id,
                 correlation_id,payload_json,status,created_at,reconciled_at,last_error)
                VALUES(?,?,?,?,?,?,?,?,'PENDING',?,NULL,?)""",
                (uuid.uuid4().hex, actor_id, "owner-session", "runtime-identity",
                 event_type, aggregate_id, correlation_id, canonical_json(payload),
                 utc_now(), str(exc)[:500]))
            return exc

    def revoke_agent(self, *, owner_token: str, agent_id: str,
                     reason_ref: str) -> int:
        if not isinstance(reason_ref, str) or not reason_ref.strip():
            raise ValueError("Revocation evidence reference is required")
        audit_error = None
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._authorize(owner_token, _connection=db)
            revoked = self.runtime_sessions.revoke_agent(
                agent_id, reason=reason_ref.strip(), _connection=db)
            audit_error = self._append_or_queue(
                db, actor_id=actor, event_type="runtime.agent_revoked",
                aggregate_id=agent_id, correlation_id=agent_id,
                payload={"reason_ref": reason_ref.strip(), "sessions_revoked": revoked})
        if audit_error is not None:
            raise audit_error
        return revoked

    def revoke_session(self, *, owner_token: str, runtime_token: str,
                       reason_ref: str) -> None:
        if not isinstance(reason_ref, str) or not reason_ref.strip():
            raise ValueError("Revocation evidence reference is required")
        audit_error = None
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._authorize(owner_token, _connection=db)
            claims, principal = self.runtime_sessions.verify(runtime_token, _connection=db)
            self.runtime_sessions.revoke_session(runtime_token, _connection=db)
            audit_error = self._append_or_queue(
                db, actor_id=actor, event_type="runtime.session_revoked",
                aggregate_id=principal.agent_id, correlation_id=claims["nonce"],
                payload={"reason_ref": reason_ref.strip(),
                         "runtime_version": principal.runtime_version})
        if audit_error is not None:
            raise audit_error

    def reconcile_audit_outbox(self, *, owner_token: str, limit: int = 100) -> dict[str, int]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            self._authorize(owner_token, _connection=db)
            rows = db.execute("""SELECT outbox_id,actor_id,actor_version,domain,event_type,
                aggregate_id,correlation_id,payload_json FROM runtime_admin_audit_outbox
                WHERE status='PENDING' ORDER BY created_at,outbox_id LIMIT ?""", (limit,)).fetchall()
            for row in rows:
                self.ledger.append_in_transaction(
                    db, actor_id=row["actor_id"], actor_version=row["actor_version"],
                    domain=row["domain"], event_type=row["event_type"],
                    aggregate_id=row["aggregate_id"], correlation_id=row["correlation_id"],
                    payload=json.loads(row["payload_json"]))
                db.execute("""UPDATE runtime_admin_audit_outbox
                    SET status='RECONCILED',reconciled_at=?,last_error=NULL
                    WHERE outbox_id=? AND status='PENDING'""",
                    (utc_now(), row["outbox_id"]))
            remaining = db.execute(
                "SELECT COUNT(*) FROM runtime_admin_audit_outbox WHERE status='PENDING'").fetchone()[0]
        return {"reconciled": len(rows), "pending": remaining}
