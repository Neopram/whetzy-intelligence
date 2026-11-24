"""Authenticated, department-scoped persistent agent mailbox.

Messages are durable coordination records, not instructions with elevated authority.
All recipients must be registered, enabled runtime principals. Cross-department
messages require an explicitly shared department grant. Owner-only actions remain
outside this interface.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .runtime import RuntimeDenied, SessionAuthority


class MailboxError(ValueError):
    """Mailbox operation violates a routing, state or validation invariant."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def _digest(value: dict[str, Any]) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class AgentMailbox:
    """SQLite-backed agent-to-agent inbox with idempotent sends and leased claims."""

    def __init__(self, database: str | Path, sessions: SessionAuthority):
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("Mailbox requires a file-backed database")
        self.sessions = sessions
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS agent_messages (
                    message_id TEXT PRIMARY KEY,
                    sender_id TEXT NOT NULL,
                    recipient_id TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    correlation_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN
                      ('QUEUED','CLAIMED','READ','ANSWERED','EXPIRED')),
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    lease_until TEXT,
                    claim_count INTEGER NOT NULL DEFAULT 0,
                    response_to TEXT UNIQUE REFERENCES agent_messages(message_id),
                    UNIQUE(sender_id,idempotency_key)
                );
                CREATE INDEX IF NOT EXISTS idx_agent_messages_inbox
                  ON agent_messages(recipient_id,status,created_at);
                CREATE INDEX IF NOT EXISTS idx_agent_messages_expiry
                  ON agent_messages(status,expires_at);
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        return db

    @contextmanager
    def _connection(self):
        db = self._connect()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def _principal(self, token: str):
        _, principal = self.sessions.verify(token)
        return principal

    @staticmethod
    def _can_contact(sender, recipient) -> bool:
        return bool(set(sender.departments).intersection(recipient.departments))

    def send(
        self, *, sender_token: str, recipient_id: str, subject: str, body: str,
        idempotency_key: str, correlation_id: str | None = None,
        ttl_seconds: int = 86400,
    ) -> dict[str, Any]:
        sender = self._principal(sender_token)
        recipient = self.sessions._principals.get(recipient_id)
        if recipient is None or not recipient.enabled:
            raise MailboxError("Recipient is not an enabled runtime principal")
        if recipient_id == sender.agent_id:
            raise MailboxError("Self-messaging is not supported")
        if not self._can_contact(sender, recipient):
            raise RuntimeDenied("Mailbox routing requires a shared department grant")
        if not isinstance(subject, str) or not subject.strip() or len(subject) > 160:
            raise MailboxError("Subject must contain 1–160 characters")
        if not isinstance(body, str) or not body.strip() or len(body) > 16000:
            raise MailboxError("Body must contain 1–16000 characters")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 160:
            raise MailboxError("A bounded idempotency key is required")
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 60 <= ttl_seconds <= 604800:
            raise MailboxError("Message TTL must be between 60 seconds and 7 days")
        correlation = correlation_id or str(uuid.uuid4())
        if not isinstance(correlation, str) or not correlation.strip() or len(correlation) > 160:
            raise MailboxError("Correlation ID must be a bounded non-empty string")
        created = _utc_now()
        expires = created + timedelta(seconds=ttl_seconds)
        payload = {
            "sender_id": sender.agent_id, "recipient_id": recipient_id,
            "subject": subject.strip(), "body": body,
            "correlation_id": correlation, "ttl_seconds": ttl_seconds,
        }
        payload_hash = _digest(payload)
        message_id = str(uuid.uuid4())
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute(
                "SELECT message_id,payload_sha256 FROM agent_messages WHERE sender_id=? AND idempotency_key=?",
                (sender.agent_id, idempotency_key),
            ).fetchone()
            if prior:
                if prior["payload_sha256"] != payload_hash:
                    raise MailboxError("Idempotency key was already used for a different message")
                return self._get(db, prior["message_id"])
            db.execute(
                """INSERT INTO agent_messages
                (message_id,sender_id,recipient_id,subject,body,correlation_id,
                 idempotency_key,payload_sha256,status,created_at,expires_at)
                VALUES (?,?,?,?,?,?,?,?, 'QUEUED',?,?)""",
                (message_id, sender.agent_id, recipient_id, payload["subject"], body,
                 correlation, idempotency_key, payload_hash, _iso(created), _iso(expires)),
            )
            return self._get(db, message_id)

    @staticmethod
    def _get(db: sqlite3.Connection, message_id: str) -> dict[str, Any]:
        row = db.execute(
            """SELECT message_id,sender_id,recipient_id,subject,body,correlation_id,
               status,created_at,expires_at,lease_until,claim_count,response_to
               FROM agent_messages WHERE message_id=?""",
            (message_id,),
        ).fetchone()
        if row is None:
            raise MailboxError("Unknown message")
        return dict(row)

    def claim_next(self, *, recipient_token: str, lease_seconds: int = 120) -> dict[str, Any] | None:
        recipient = self._principal(recipient_token)
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or not 15 <= lease_seconds <= 900:
            raise MailboxError("Claim lease must be between 15 and 900 seconds")
        now = _utc_now()
        now_text = _iso(now)
        lease_until = _iso(now + timedelta(seconds=lease_seconds))
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "UPDATE agent_messages SET status='EXPIRED' WHERE recipient_id=? AND status IN ('QUEUED','CLAIMED') AND expires_at<=?",
                (recipient.agent_id, now_text),
            )
            row = db.execute(
                """SELECT message_id FROM agent_messages
                   WHERE recipient_id=? AND expires_at>?
                     AND (status='QUEUED' OR (status='CLAIMED' AND lease_until<=?))
                   ORDER BY created_at,message_id LIMIT 1""",
                (recipient.agent_id, now_text, now_text),
            ).fetchone()
            if row is None:
                return None
            db.execute(
                """UPDATE agent_messages SET status='CLAIMED',lease_until=?,claim_count=claim_count+1
                   WHERE message_id=?""",
                (lease_until, row["message_id"]),
            )
            return self._get(db, row["message_id"])

    def acknowledge_read(self, *, recipient_token: str, message_id: str) -> dict[str, Any]:
        recipient = self._principal(recipient_token)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT recipient_id,status,expires_at FROM agent_messages WHERE message_id=?",
                (message_id,),
            ).fetchone()
            if row is None or row["recipient_id"] != recipient.agent_id:
                raise RuntimeDenied("Only the addressed recipient can acknowledge this message")
            if row["status"] not in {"CLAIMED", "READ"} or row["expires_at"] <= _iso(_utc_now()):
                raise MailboxError("Message must be claimed and unexpired before acknowledgement")
            db.execute(
                "UPDATE agent_messages SET status='READ',lease_until=NULL WHERE message_id=?",
                (message_id,),
            )
            return self._get(db, message_id)

    def respond(
        self, *, recipient_token: str, message_id: str, subject: str, body: str,
        idempotency_key: str, ttl_seconds: int = 86400,
    ) -> dict[str, Any]:
        recipient = self._principal(recipient_token)
        with self._connect() as db:
            original = db.execute(
                "SELECT * FROM agent_messages WHERE message_id=?",
                (message_id,),
            ).fetchone()
            if original is None or original["recipient_id"] != recipient.agent_id:
                raise RuntimeDenied("Only the addressed recipient can respond to this message")
            sender_id = original["sender_id"]
            sender_principal = self.sessions._principals.get(sender_id)
            if sender_principal is None or not sender_principal.enabled:
                raise MailboxError("Original sender is no longer an enabled principal")
            if not self._can_contact(recipient, sender_principal):
                raise RuntimeDenied("Response routing requires a shared department grant")
            if not isinstance(subject, str) or not subject.strip() or len(subject) > 160:
                raise MailboxError("Subject must contain 1–160 characters")
            if not isinstance(body, str) or not body.strip() or len(body) > 16000:
                raise MailboxError("Body must contain 1–16000 characters")
            if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 160:
                raise MailboxError("A bounded idempotency key is required")
            if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 60 <= ttl_seconds <= 604800:
                raise MailboxError("Message TTL must be between 60 seconds and 7 days")
            now = _utc_now()
            expires = now + timedelta(seconds=ttl_seconds)
            payload = {
                "sender_id": recipient.agent_id, "recipient_id": sender_id,
                "subject": subject.strip(), "body": body,
                "correlation_id": original["correlation_id"], "ttl_seconds": ttl_seconds,
                "response_to": message_id,
            }
            payload_hash = _digest(payload)
            response_id = str(uuid.uuid4())
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT message_id,payload_sha256 FROM agent_messages WHERE sender_id=? AND idempotency_key=?",
                (recipient.agent_id, idempotency_key),
            ).fetchone()
            if existing:
                if existing["payload_sha256"] != payload_hash:
                    raise MailboxError("Idempotency key was already used for a different response")
                return self._get(db, existing["message_id"])
            if original["status"] not in {"CLAIMED", "READ"} or original["expires_at"] <= _iso(now):
                raise MailboxError("Only a claimed or read, unexpired message can be answered")
            try:
                db.execute(
                    """INSERT INTO agent_messages
                    (message_id,sender_id,recipient_id,subject,body,correlation_id,
                     idempotency_key,payload_sha256,status,created_at,expires_at,response_to)
                    VALUES (?,?,?,?,?,?,?,?, 'QUEUED',?,?,?)""",
                    (response_id, recipient.agent_id, sender_id, payload["subject"], body,
                     original["correlation_id"], idempotency_key, payload_hash,
                     _iso(now), _iso(expires), message_id),
                )
                db.execute(
                    "UPDATE agent_messages SET status='ANSWERED',lease_until=NULL WHERE message_id=?",
                    (message_id,),
                )
            except sqlite3.IntegrityError as exc:
                raise MailboxError("Message has already been answered") from exc
            return self._get(db, response_id)

    def list_inbox(self, *, recipient_token: str, limit: int = 50) -> list[dict[str, Any]]:
        recipient = self._principal(recipient_token)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise MailboxError("Inbox limit must be between 1 and 100")
        now = _iso(_utc_now())
        with self._connect() as db:
            rows = db.execute(
                """SELECT message_id,sender_id,recipient_id,subject,body,correlation_id,
                   status,created_at,expires_at,lease_until,claim_count,response_to
                   FROM agent_messages WHERE recipient_id=? AND status!='EXPIRED' AND expires_at>?
                   ORDER BY created_at DESC LIMIT ?""",
                (recipient.agent_id, now, limit),
            ).fetchall()
        return [dict(row) for row in rows]
