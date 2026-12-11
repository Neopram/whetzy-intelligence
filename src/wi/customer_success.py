"""Authenticated, privacy-minimizing internal customer-success case ledger.

No external customer channel is connected. Cases are opened by verified internal
agents, managed by the constitutional Owner, and retained/redacted under explicit
evidence-backed policy.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


class CustomerSuccessError(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(value: datetime | None = None) -> str:
    return (value or _now()).isoformat(timespec="seconds")


_EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d .()/-]{6,}\d)(?!\w)")


class CustomerSuccessService:
    CATEGORIES = {"BILLING", "DELIVERY", "PRODUCT", "ACCOUNT", "PRIVACY", "COMPLAINT", "OTHER"}
    SEVERITIES = {"LOW", "NORMAL", "HIGH", "CRITICAL"}
    STATUSES = {"IN_PROGRESS", "WAITING_CUSTOMER", "RESOLVED", "CLOSED", "ESCALATED"}
    RETENTION_DAYS = 365

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, *, owner_sessions: Any,
                 runtime_sessions: Any, owner_id: str):
        if owner_sessions is None or runtime_sessions is None:
            raise ValueError("Owner and runtime session authorities are required")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("Owner identity is required")
        self.database = str(Path(database).resolve())
        for label, authority in (("OwnerSessionAuthority", owner_sessions),
                                 ("RuntimeSessionAuthority", runtime_sessions)):
            authority_database = getattr(authority, "database", None)
            if authority_database is None or Path(authority_database).resolve() != Path(self.database).resolve():
                raise ValueError(f"CustomerSuccessService and {label} must share one canonical SQLite database")
        self.sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS support_cases(
                case_id TEXT PRIMARY KEY, customer_ref_hash TEXT NOT NULL, order_id TEXT,
                category TEXT NOT NULL, severity TEXT NOT NULL, status TEXT NOT NULL,
                summary TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS support_case_events(
                event_id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES support_cases(case_id),
                actor_id TEXT NOT NULL, event_type TEXT NOT NULL, evidence_ref TEXT NOT NULL,
                payload_json TEXT NOT NULL, occurred_at TEXT NOT NULL)""")
            self._ensure_column(db, "support_cases", "purpose_ref", "TEXT NOT NULL DEFAULT 'legacy-unscoped'")
            self._ensure_column(db, "support_cases", "intake_actor_id", "TEXT NOT NULL DEFAULT 'LEGACY_SYSTEM'")
            self._ensure_column(db, "support_cases", "retention_until", "TEXT")
            self._ensure_column(db, "support_cases", "legal_hold", "INTEGER NOT NULL DEFAULT 0")
            self._ensure_column(db, "support_cases", "redacted_at", "TEXT")
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TRIGGER IF NOT EXISTS support_events_no_update
            BEFORE UPDATE ON support_case_events BEGIN SELECT RAISE(ABORT,'support events are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS support_events_no_delete
            BEFORE DELETE ON support_case_events BEGIN SELECT RAISE(ABORT,'support events are immutable'); END;
            """)

    @staticmethod
    def _ensure_column(db: sqlite3.Connection, table: str, column: str, definition: str) -> None:
        columns = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
        if column not in columns:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    def _owner(self, token: str, *, _connection: sqlite3.Connection):
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Customer-success Owner authorization requires the consuming transaction")
        ident = self.sessions.verify(token, _connection=_connection)
        if getattr(ident, "owner_id", None) != self.owner_id:
            raise PermissionError("Constitutional Owner authorization required")
        return ident

    def _agent(self, token: str, *, _connection: sqlite3.Connection):
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Customer-success agent authorization requires the consuming transaction")
        try:
            _, principal = self.runtime_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise PermissionError("A valid internal agent session is required for support intake") from exc
        actor_id = getattr(principal, "agent_id", None)
        if not isinstance(actor_id, str) or not actor_id:
            raise PermissionError("Verified internal agent identity is unavailable")
        return actor_id

    @staticmethod
    def _validate_ref(value: str, label: str, max_length: int = 256) -> str:
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
            raise CustomerSuccessError(f"{label} is required and bounded")
        return value.strip()

    @staticmethod
    def _validate_summary(summary: str) -> str:
        if not isinstance(summary, str) or not summary.strip() or len(summary.strip()) > 1000:
            raise CustomerSuccessError("Summary must be non-empty and at most 1000 characters")
        if _EMAIL.search(summary) or _PHONE.search(summary):
            raise CustomerSuccessError("Summary appears to contain direct contact or account data; use a pseudonymous reference")
        return summary.strip()

    def open_case(self, *, agent_token: str, customer_ref_hash: str, category: str,
                  severity: str, summary: str, purpose_ref: str,
                  order_id: str | None = None) -> dict[str, Any]:
        if not isinstance(customer_ref_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", customer_ref_hash):
            raise CustomerSuccessError("Customer reference must be a lowercase SHA-256 pseudonym")
        if category not in self.CATEGORIES:
            raise CustomerSuccessError("Unsupported case category")
        if severity not in self.SEVERITIES:
            raise CustomerSuccessError("Unsupported severity")
        purpose = self._validate_ref(purpose_ref, "Purpose evidence reference")
        safe_summary = self._validate_summary(summary)
        if order_id is not None:
            order_id = self._validate_ref(order_id, "Order reference", 128)
        case_id = "cs-" + uuid.uuid4().hex
        now = _now()
        retention_until = now + timedelta(days=self.RETENTION_DAYS)
        escalation = severity in {"HIGH", "CRITICAL"} or category in {"PRIVACY", "COMPLAINT"}
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor_id = self._agent(agent_token, _connection=db)
            if order_id:
                order = db.execute("SELECT buyer_ref_hash FROM commercial_orders WHERE order_id=?", (order_id,)).fetchone()
                if not order or order[0] != customer_ref_hash:
                    raise CustomerSuccessError("Order must match the pseudonymous customer reference")
            db.execute("""INSERT INTO support_cases
                (case_id,customer_ref_hash,order_id,category,severity,status,summary,created_at,updated_at,
                 purpose_ref,intake_actor_id,retention_until,legal_hold,redacted_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,0,NULL)""",
                (case_id, customer_ref_hash, order_id, category, severity, "OPEN", safe_summary,
                 _stamp(now), _stamp(now), purpose, actor_id, _stamp(retention_until)))
            db.execute("""INSERT INTO support_case_events
                (event_id,case_id,actor_id,event_type,evidence_ref,payload_json,occurred_at)
                VALUES(?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), case_id, actor_id, "CASE_OPENED", purpose,
                 json.dumps({"status": "OPEN", "category": category, "severity": severity,
                             "retention_until": _stamp(retention_until)}, sort_keys=True), _stamp(now)))
            if escalation:
                db.execute("""INSERT INTO support_case_events
                    (event_id,case_id,actor_id,event_type,evidence_ref,payload_json,occurred_at)
                    VALUES(?,?,?,?,?,?,?)""",
                    (str(uuid.uuid4()), case_id, actor_id, "HUMAN_ESCALATION_REQUIRED", purpose,
                     json.dumps({"reason": "PRIVACY_OR_COMPLAINT_OR_HIGH_SEVERITY"}, sort_keys=True), _stamp(now)))
        return {"case_id": case_id, "status": "OPEN", "intake_actor": actor_id,
                "escalation_required": escalation, "retention_until": _stamp(retention_until),
                "external_contact": "DISABLED"}

    def list_cases(self, *, owner_session: str, limit: int = 50) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise CustomerSuccessError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT case_id,order_id,category,severity,status,summary,
                created_at,updated_at,purpose_ref,intake_actor_id,retention_until,legal_hold,redacted_at
                FROM support_cases ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
            output = []
            for row in rows:
                events = db.execute("""SELECT actor_id,event_type,evidence_ref,payload_json,occurred_at
                    FROM support_case_events WHERE case_id=? ORDER BY occurred_at""", (row["case_id"],)).fetchall()
                output.append(dict(row) | {"events": [dict(e) for e in events],
                    "customer_identity": "PSEUDONYMOUS_REFERENCE_NOT_EXPOSED"})
        return output

    def update_case(self, *, owner_session: str, case_id: str, status: str,
                    evidence_ref: str, decision_note: str) -> dict[str, Any]:
        if status not in self.STATUSES:
            raise CustomerSuccessError("Unsupported case status")
        evidence = self._validate_ref(evidence_ref, "Decision evidence reference")
        note = self._validate_summary(decision_note)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session, _connection=db)
            row = db.execute("SELECT status,legal_hold,redacted_at FROM support_cases WHERE case_id=?", (case_id,)).fetchone()
            if not row:
                raise CustomerSuccessError("Unknown support case")
            if row[2] is not None:
                raise CustomerSuccessError("Redacted case cannot be modified")
            if row[0] in {"CLOSED", "RESOLVED"}:
                raise CustomerSuccessError("Terminal case cannot be reopened or changed")
            if row[0] == "ESCALATED" and status not in {"ESCALATED", "IN_PROGRESS", "RESOLVED", "CLOSED"}:
                raise CustomerSuccessError("Escalated case transition is not permitted")
            now = _stamp()
            db.execute("UPDATE support_cases SET status=?,updated_at=? WHERE case_id=?", (status, now, case_id))
            db.execute("""INSERT INTO support_case_events
                (event_id,case_id,actor_id,event_type,evidence_ref,payload_json,occurred_at)
                VALUES(?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), case_id, self.owner_id, "CASE_STATUS_CHANGED", evidence,
                 json.dumps({"from": row[0], "to": status, "note": note}, sort_keys=True), now))
        return {"case_id": case_id, "status": status, "actor": self.owner_id}

    def set_legal_hold(self, *, owner_session: str, case_id: str, enabled: bool,
                       evidence_ref: str) -> dict[str, Any]:
        if not isinstance(enabled, bool):
            raise CustomerSuccessError("Legal hold state must be boolean")
        evidence = self._validate_ref(evidence_ref, "Legal hold evidence")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session, _connection=db)
            row = db.execute("SELECT legal_hold FROM support_cases WHERE case_id=?", (case_id,)).fetchone()
            if not row:
                raise CustomerSuccessError("Unknown support case")
            db.execute("UPDATE support_cases SET legal_hold=?,updated_at=? WHERE case_id=?",
                       (int(enabled), _stamp(), case_id))
            db.execute("""INSERT INTO support_case_events
                (event_id,case_id,actor_id,event_type,evidence_ref,payload_json,occurred_at)
                VALUES(?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), case_id, self.owner_id, "LEGAL_HOLD_CHANGED", evidence,
                 json.dumps({"from": bool(row[0]), "to": enabled}, sort_keys=True), _stamp()))
        return {"case_id": case_id, "legal_hold": enabled}

    def redact_case(self, *, owner_session: str, case_id: str, evidence_ref: str,
                    reason: str) -> dict[str, Any]:
        evidence = self._validate_ref(evidence_ref, "Erasure authorization evidence")
        reason = self._validate_ref(reason, "Erasure reason", 500)
        now = _stamp()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session, _connection=db)
            row = db.execute("SELECT status,legal_hold,redacted_at FROM support_cases WHERE case_id=?", (case_id,)).fetchone()
            if not row:
                raise CustomerSuccessError("Unknown support case")
            if row[2] is not None:
                raise CustomerSuccessError("Case is already redacted")
            if row[1]:
                raise CustomerSuccessError("Legal hold blocks redaction")
            if row[0] not in {"RESOLVED", "CLOSED"}:
                raise CustomerSuccessError("Only resolved or closed cases may be redacted")
            db.execute("""UPDATE support_cases SET customer_ref_hash=?,summary='[REDACTED]',
                order_id=NULL,redacted_at=?,updated_at=? WHERE case_id=?""",
                (hashlib.sha256(secrets.token_bytes(32)).hexdigest(), now, now, case_id))
            db.execute("""INSERT INTO support_case_events
                (event_id,case_id,actor_id,event_type,evidence_ref,payload_json,occurred_at)
                VALUES(?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), case_id, self.owner_id, "CASE_PERSONAL_DATA_REDACTED", evidence,
                 json.dumps({"reason": reason, "redacted_at": now}, sort_keys=True), now))
        return {"case_id": case_id, "redacted": True, "event_history": "RETAINED_IMMUTABLE"}

    def retention_preview(self, *, owner_session: str) -> dict[str, Any]:
        now = _stamp()
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            expired = db.execute("""SELECT COUNT(*) FROM support_cases
                WHERE retention_until IS NOT NULL AND retention_until<=?
                AND status IN ('RESOLVED','CLOSED') AND legal_hold=0 AND redacted_at IS NULL""", (now,)).fetchone()[0]
            held = db.execute("SELECT COUNT(*) FROM support_cases WHERE legal_hold=1").fetchone()[0]
            open_cases = db.execute("SELECT COUNT(*) FROM support_cases WHERE status NOT IN ('RESOLVED','CLOSED')").fetchone()[0]
        return {"expired_eligible_for_redaction": expired, "legal_hold_cases": held,
                "open_or_unresolved_cases": open_cases, "automatic_deletion": "DISABLED"}

    def redact_expired(self, *, owner_session: str, evidence_ref: str, limit: int = 50) -> dict[str, Any]:
        evidence = self._validate_ref(evidence_ref, "Retention review evidence")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise CustomerSuccessError("limit must be between 1 and 200")
        now = _stamp()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session, _connection=db)
            rows = db.execute("""SELECT case_id FROM support_cases WHERE retention_until<=?
                AND status IN ('RESOLVED','CLOSED') AND legal_hold=0 AND redacted_at IS NULL
                ORDER BY retention_until LIMIT ?""", (now, limit)).fetchall()
        redacted = []
        for (case_id,) in rows:
            result = self.redact_case(owner_session=owner_session, case_id=case_id,
                evidence_ref=evidence, reason="OWNER_APPROVED_RETENTION_EXPIRY")
            redacted.append(result["case_id"])
        return {"redacted_case_ids": redacted, "count": len(redacted),
                "automatic_deletion": "DISABLED"}
