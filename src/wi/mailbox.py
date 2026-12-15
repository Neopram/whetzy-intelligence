"""Authenticated, department-scoped persistent agent mailbox.

Messages are durable coordination records, not instructions with elevated authority.
All recipients must be registered, enabled runtime principals. Cross-department
messages require an explicitly shared department grant. Owner-only actions remain
outside this interface.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .runtime import RuntimeDenied, SessionAuthority
from .ledger import EventLedger
from .communication_contract import build_communication_envelope


class MailboxError(ValueError):
    """Mailbox operation violates a routing, state or validation invariant."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def _digest(value: dict[str, Any]) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class AgentMailbox:
    """SQLite-backed agent-to-agent inbox with idempotent sends and leased claims."""

    def __init__(self, database: str | Path, sessions: SessionAuthority, *, encryption_provider=None, per_minute_limit: int = 30, per_day_limit: int = 500, owner_id: str | None = None, max_delivery_attempts: int = 5, retry_base_backoff_seconds: int = 15, retry_max_backoff_seconds: int = 900, ledger: EventLedger | None = None):
        self.database = str(database)
        self.ledger = ledger
        if self.ledger is not None and Path(self.ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("AgentMailbox and EventLedger must share one canonical database")
        if self.database == ":memory:":
            raise ValueError("Mailbox requires a file-backed database")
        if Path(sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("AgentMailbox and SessionAuthority must share one canonical database")
        self.sessions = sessions
        self.owner_id = owner_id
        self.encryption_provider = encryption_provider
        if isinstance(per_minute_limit, bool) or not isinstance(per_minute_limit, int) or not 1 <= per_minute_limit <= 1000:
            raise ValueError("per_minute_limit must be between 1 and 1000")
        if isinstance(per_day_limit, bool) or not isinstance(per_day_limit, int) or not 1 <= per_day_limit <= 10000:
            raise ValueError("per_day_limit must be between 1 and 10000")
        self.per_minute_limit = per_minute_limit
        self.per_day_limit = per_day_limit
        if isinstance(max_delivery_attempts, bool) or not isinstance(max_delivery_attempts, int) or not 1 <= max_delivery_attempts <= 10:
            raise ValueError("max_delivery_attempts must be between 1 and 10")
        if isinstance(retry_base_backoff_seconds, bool) or not isinstance(retry_base_backoff_seconds, int) or not 1 <= retry_base_backoff_seconds <= 300:
            raise ValueError("retry_base_backoff_seconds must be between 1 and 300")
        if isinstance(retry_max_backoff_seconds, bool) or not isinstance(retry_max_backoff_seconds, int) or not retry_base_backoff_seconds <= retry_max_backoff_seconds <= 3600:
            raise ValueError("retry_max_backoff_seconds must be between base backoff and 3600")
        self.max_delivery_attempts = max_delivery_attempts
        self.retry_base_backoff_seconds = retry_base_backoff_seconds
        self.retry_max_backoff_seconds = retry_max_backoff_seconds
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript("""BEGIN IMMEDIATE;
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
                    claim_generation INTEGER NOT NULL DEFAULT 0,
                    response_to TEXT UNIQUE REFERENCES agent_messages(message_id),
                    payload_encrypted INTEGER NOT NULL DEFAULT 0,
                    payload_erased_at TEXT,
                    UNIQUE(sender_id,idempotency_key)
                );
                CREATE INDEX IF NOT EXISTS idx_agent_messages_inbox
                  ON agent_messages(recipient_id,status,created_at);
                CREATE INDEX IF NOT EXISTS idx_agent_messages_expiry
                  ON agent_messages(status,expires_at);
                CREATE TABLE IF NOT EXISTS agent_mailbox_rate_events (event_id TEXT PRIMARY KEY,sender_id TEXT NOT NULL,occurred_at TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS idx_agent_mailbox_rate_sender_time ON agent_mailbox_rate_events(sender_id,occurred_at);
                CREATE TABLE IF NOT EXISTS agent_message_events (
                    event_id TEXT PRIMARY KEY,
                    message_id TEXT NOT NULL REFERENCES agent_messages(message_id),
                    actor_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_agent_message_events_message
                  ON agent_message_events(message_id,occurred_at);
                CREATE TABLE IF NOT EXISTS agent_message_dead_letters (
                    message_id TEXT PRIMARY KEY REFERENCES agent_messages(message_id),
                    sender_id TEXT NOT NULL,
                    recipient_id TEXT NOT NULL,
                    reason_code TEXT NOT NULL,
                    delivery_attempts INTEGER NOT NULL CHECK(delivery_attempts > 0),
                    payload_sha256 TEXT NOT NULL,
                    dead_lettered_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_agent_message_dead_letters_recipient
                  ON agent_message_dead_letters(recipient_id,dead_lettered_at);
                CREATE TRIGGER IF NOT EXISTS prevent_agent_message_payload_update
                BEFORE UPDATE ON agent_messages
                WHEN OLD.sender_id IS NOT NEW.sender_id
                  OR OLD.recipient_id IS NOT NEW.recipient_id
                  OR OLD.subject IS NOT NEW.subject
                  OR OLD.body IS NOT NEW.body
                  OR OLD.correlation_id IS NOT NEW.correlation_id
                  OR OLD.idempotency_key IS NOT NEW.idempotency_key
                  OR OLD.payload_sha256 IS NOT NEW.payload_sha256
                  OR OLD.created_at IS NOT NEW.created_at
                  OR OLD.expires_at IS NOT NEW.expires_at
                  OR OLD.response_to IS NOT NEW.response_to
                BEGIN SELECT RAISE(ABORT, 'agent message payload is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_agent_message_delete
                BEFORE DELETE ON agent_messages
                BEGIN SELECT RAISE(ABORT, 'agent messages cannot be deleted'); END;
                CREATE TRIGGER IF NOT EXISTS enforce_agent_message_status_transitions
                BEFORE UPDATE OF status ON agent_messages
                WHEN NOT (
                  OLD.status = NEW.status
                  OR (OLD.status = 'QUEUED' AND NEW.status IN ('CLAIMED','EXPIRED'))
                  OR (OLD.status = 'CLAIMED' AND NEW.status IN ('CLAIMED','READ','ANSWERED','EXPIRED'))
                  OR (OLD.status = 'READ' AND NEW.status IN ('ANSWERED','EXPIRED'))
                )
                BEGIN SELECT RAISE(ABORT, 'invalid agent message status transition'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_agent_message_event_update
                BEFORE UPDATE ON agent_message_events
                BEGIN SELECT RAISE(ABORT, 'agent message events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_agent_message_event_delete
                BEFORE DELETE ON agent_message_events
                BEGIN SELECT RAISE(ABORT, 'agent message events are append-only'); END;
            """)
            columns = {row[1] for row in db.execute("PRAGMA table_info(agent_messages)")}
            if "claim_generation" not in columns:
                db.execute("ALTER TABLE agent_messages ADD COLUMN claim_generation INTEGER NOT NULL DEFAULT 0")
                db.execute("UPDATE agent_messages SET claim_generation=claim_count")
            if "payload_encrypted" not in columns:
                db.execute("ALTER TABLE agent_messages ADD COLUMN payload_encrypted INTEGER NOT NULL DEFAULT 0")
            if "payload_erased_at" not in columns:
                db.execute("ALTER TABLE agent_messages ADD COLUMN payload_erased_at TEXT")
            db.execute("DROP TRIGGER IF EXISTS prevent_agent_message_payload_update")
            if self.encryption_provider is not None:
                legacy = db.execute("""SELECT message_id,subject,body FROM agent_messages
                    WHERE payload_encrypted=0 AND payload_erased_at IS NULL""").fetchall()
                for row in legacy:
                    encrypted = self._encrypt_payload(row["subject"], row["body"])
                    db.execute("""UPDATE agent_messages SET subject='[ENCRYPTED]',body=?,
                        payload_encrypted=1 WHERE message_id=?""", (encrypted, row["message_id"]))
            db.execute("""CREATE TRIGGER prevent_agent_message_payload_update
                BEFORE UPDATE ON agent_messages
                WHEN OLD.sender_id IS NOT NEW.sender_id
                  OR OLD.recipient_id IS NOT NEW.recipient_id
                  OR (OLD.subject IS NOT NEW.subject AND NOT
                    (OLD.payload_erased_at IS NULL AND NEW.payload_erased_at IS NOT NULL AND OLD.status='EXPIRED' AND OLD.expires_at<=NEW.payload_erased_at AND NEW.subject='[ERASED]'))
                  OR (OLD.body IS NOT NEW.body AND NOT
                    (OLD.payload_erased_at IS NULL AND NEW.payload_erased_at IS NOT NULL AND OLD.status='EXPIRED' AND OLD.expires_at<=NEW.payload_erased_at AND NEW.body=''))
                  OR OLD.correlation_id IS NOT NEW.correlation_id
                  OR OLD.idempotency_key IS NOT NEW.idempotency_key
                  OR OLD.payload_sha256 IS NOT NEW.payload_sha256
                  OR OLD.created_at IS NOT NEW.created_at
                  OR OLD.expires_at IS NOT NEW.expires_at
                  OR OLD.response_to IS NOT NEW.response_to
                  OR OLD.payload_encrypted IS NOT NEW.payload_encrypted
                  OR (OLD.payload_erased_at IS NOT NEW.payload_erased_at AND
                      NOT (OLD.payload_erased_at IS NULL AND NEW.payload_erased_at IS NOT NULL
                           AND OLD.status='EXPIRED' AND OLD.expires_at<=NEW.payload_erased_at
                           AND NEW.subject='[ERASED]' AND NEW.body=''))
                BEGIN SELECT RAISE(ABORT, 'agent message payload is immutable except one-way retention erasure'); END;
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

    @staticmethod
    def _record_event(
        db: sqlite3.Connection, *, message_id: str, actor_id: str,
        event_type: str, payload: dict[str, Any] | None = None,
        ledger: EventLedger | None = None,
        causation_id_override: str | None = None,
    ) -> None:
        digest = _digest(payload or {})
        event_id = str(uuid.uuid4())
        occurred_at = _iso(_utc_now())
        # Preserve the per-message event chain. Read the predecessor before
        # appending this event, so the first event correctly has no cause.
        previous = db.execute(
            "SELECT event_id FROM agent_message_events WHERE message_id=? ORDER BY occurred_at DESC,event_id DESC LIMIT 1",
            (message_id,),
        ).fetchone()
        causation_id = (causation_id_override if causation_id_override is not None
                        else previous["event_id"] if previous is not None else None)
        db.execute(
            """INSERT INTO agent_message_events
               (event_id,message_id,actor_id,event_type,payload_sha256,occurred_at)
               VALUES (?,?,?,?,?,?)""",
            (event_id, message_id, actor_id, event_type, digest, occurred_at),
        )
        if ledger is not None:
            message = db.execute(
                "SELECT correlation_id FROM agent_messages WHERE message_id=?",
                (message_id,),
            ).fetchone()
            if message is None:
                raise MailboxError("Cannot append a mailbox event without its message record")
            correlation_id = message["correlation_id"]
            envelope = build_communication_envelope(
                event_id=event_id,
                schema_version="1.0.0",
                event_type="agent_mailbox." + event_type.lower(),
                occurred_at=occurred_at,
                recorded_at=occurred_at,
                actor_id=actor_id,
                actor_runtime_version="agent-mailbox-v1",
                mission_id=correlation_id,
                correlation_id=correlation_id,
                causation_id=causation_id,
                department="coordination",
                compartment="agent_mailbox",
                classification="INTERNAL",
                idempotency_key=event_id,
                provenance_refs=[],
            )
            ledger.append_communication_event_in_transaction(db, envelope)

    @property
    def protection_ready(self) -> bool:
        return (self.encryption_provider is not None
                and callable(getattr(self.encryption_provider, "encrypt", None))
                and callable(getattr(self.encryption_provider, "decrypt", None)))

    def _require_protection(self) -> None:
        if not self.protection_ready:
            raise MailboxError("Mailbox encryption provider is not configured; mailbox operations are disabled")

    def _encrypt_payload(self, subject: str, body: str) -> str:
        self._require_protection()
        raw = json.dumps({"subject": subject, "body": body}, sort_keys=True,
                         separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        encrypted = self.encryption_provider.encrypt(raw)
        if not isinstance(encrypted, bytes) or not encrypted:
            raise MailboxError("Encryption provider returned invalid ciphertext")
        return base64.b64encode(encrypted).decode("ascii")

    def _decrypt_payload(self, ciphertext: str) -> tuple[str, str]:
        self._require_protection()
        try:
            encrypted = base64.b64decode(ciphertext, validate=True)
            value = json.loads(self.encryption_provider.decrypt(encrypted).decode("utf-8"))
            subject, body = value["subject"], value["body"]
        except Exception as exc:
            raise MailboxError("Mailbox ciphertext cannot be authenticated or decoded") from exc
        if not isinstance(subject, str) or not isinstance(body, str):
            raise MailboxError("Mailbox decrypted payload has invalid shape")
        return subject, body

    def _enforce_rate_limit(self, db: sqlite3.Connection, sender_id: str, now: datetime) -> None:
        minute_ago = _iso(now - timedelta(minutes=1))
        day_ago = _iso(now - timedelta(days=1))
        minute_count = db.execute("SELECT COUNT(*) FROM agent_mailbox_rate_events WHERE sender_id=? AND occurred_at>?",
                                  (sender_id, minute_ago)).fetchone()[0]
        day_count = db.execute("SELECT COUNT(*) FROM agent_mailbox_rate_events WHERE sender_id=? AND occurred_at>?",
                               (sender_id, day_ago)).fetchone()[0]
        if minute_count >= self.per_minute_limit or day_count >= self.per_day_limit:
            raise MailboxError("Mailbox sender rate limit exceeded")
        db.execute("INSERT INTO agent_mailbox_rate_events VALUES (?,?,?)",
                   (str(uuid.uuid4()), sender_id, _iso(now)))

    def _principal(self, token: str, *, _connection: sqlite3.Connection | None = None):
        # Authorization must share the caller's transaction with protected data access.
        _, principal = self.sessions.verify(token, _connection=_connection)
        return principal

    @staticmethod
    def _can_contact(sender, recipient) -> bool:
        return bool(set(sender.departments).intersection(recipient.departments))

    def send(
        self, *, sender_token: str, recipient_id: str, subject: str, body: str,
        idempotency_key: str, correlation_id: str | None = None,
        task_id: str | None = None, ttl_seconds: int = 86400,
    ) -> dict[str, Any]:
        self._require_protection()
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
        if task_id is not None:
            if (not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", task_id)
                    or correlation_id not in (None, "wi-task:" + task_id)):
                raise MailboxError("Task-linked messages require a valid task_id and its canonical correlation")
            with self._connection() as db:
                task = db.execute(
                    "SELECT mission_id,department,assigned_agent_id,status FROM task_queue WHERE task_id=?",
                    (task_id,),
                ).fetchone()
            if task is None:
                raise MailboxError("Task-linked message must reference an existing durable task")
            if task["department"] not in sender.departments or task["department"] not in recipient.departments:
                raise RuntimeDenied("Both mailbox participants need the task department grant")
            reviewer_skills = {"audit", "independent-review"}
            sender_is_participant = sender.agent_id == task["assigned_agent_id"] or bool(reviewer_skills.intersection(sender.skills))
            recipient_is_participant = recipient.agent_id == task["assigned_agent_id"] or bool(reviewer_skills.intersection(recipient.skills))
            if not sender_is_participant or not recipient_is_participant:
                raise RuntimeDenied("Task-linked messages are limited to the assigned agent and qualified reviewers")
            correlation = "wi-task:" + task_id
        else:
            if isinstance(correlation_id, str) and correlation_id.startswith("wi-task:"):
                raise MailboxError("Reserved task correlation requires a validated task_id")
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
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            sender = self._principal(sender_token, _connection=db)
            if task_id is not None:
                # Revalidate under the same write transaction as message insertion;
                # a task cannot close or change scope between validation and enqueue.
                task = db.execute(
                    "SELECT department,assigned_agent_id,status FROM task_queue WHERE task_id=?",
                    (task_id,),
                ).fetchone()
                if task is None:
                    raise MailboxError("Task-linked message must reference an existing durable task")
                if task["department"] not in sender.departments or task["department"] not in recipient.departments:
                    raise RuntimeDenied("Both mailbox participants need the task department grant")
                reviewer_skills = {"audit", "independent-review"}
                if not (sender.agent_id == task["assigned_agent_id"] or reviewer_skills.intersection(sender.skills)):
                    raise RuntimeDenied("Sender is no longer an authorized task participant")
                if not (recipient.agent_id == task["assigned_agent_id"] or reviewer_skills.intersection(recipient.skills)):
                    raise RuntimeDenied("Recipient is no longer an authorized task participant")
            prior = db.execute(
                "SELECT message_id,payload_sha256 FROM agent_messages WHERE sender_id=? AND idempotency_key=?",
                (sender.agent_id, idempotency_key),
            ).fetchone()
            if prior:
                if prior["payload_sha256"] != payload_hash:
                    raise MailboxError("Idempotency key was already used for a different message")
                # An exact replay is retrieval of an already-authorized immutable
                # message, not a new coordination action. Current principal,
                # recipient, department and task-participant checks still apply.
                return self._get(db, prior["message_id"])
            if task_id is not None and task["status"] not in {
                    "QUEUED", "RUNNING", "AWAITING_REVIEW", "BLOCKED_RECONCILIATION"}:
                raise MailboxError("Task is not in a state that accepts new coordination messages")
            self._enforce_rate_limit(db, sender.agent_id, created)
            encrypted_payload = self._encrypt_payload(payload["subject"], body)
            db.execute(
                """INSERT INTO agent_messages
                (message_id,sender_id,recipient_id,subject,body,correlation_id,
                 idempotency_key,payload_sha256,status,created_at,expires_at,payload_encrypted)
                VALUES (?,?,?,?,?,?,?,?, 'QUEUED',?,?,1)""",
                (message_id, sender.agent_id, recipient_id, "[ENCRYPTED]", encrypted_payload,
                 correlation, idempotency_key, payload_hash, _iso(created), _iso(expires)),
            )
            self._record_event(db, message_id=message_id, actor_id=sender.agent_id,
                               event_type="MESSAGE_SENT", payload={"recipient_id":recipient_id,"correlation_id":correlation} , ledger=self.ledger)
            return self._get(db, message_id)

    def _get(self, db: sqlite3.Connection, message_id: str) -> dict[str, Any]:
        row = db.execute(
            """SELECT message_id,sender_id,recipient_id,subject,body,correlation_id,
               status,created_at,expires_at,lease_until,claim_count,claim_generation,response_to,
               payload_encrypted,payload_erased_at
               FROM agent_messages WHERE message_id=?""",
            (message_id,),
        ).fetchone()
        if row is None:
            raise MailboxError("Unknown message")
        result = dict(row)
        # The fencing generation is independent from delivery-attempt accounting.
        if result["payload_erased_at"] is not None:
            result["subject"], result["body"] = "[ERASED]", ""
        elif result["payload_encrypted"]:
            result["subject"], result["body"] = self._decrypt_payload(result["body"])
        else:
            raise MailboxError("Legacy plaintext message is quarantined pending encrypted migration")
        result.pop("payload_encrypted", None)
        # Erasure timestamp is non-sensitive audit metadata and remains visible.
        return result

    def claim_next(self, *, recipient_token: str, lease_seconds: int = 120) -> dict[str, Any] | None:
        self._require_protection()
        recipient = self._principal(recipient_token)
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or not 15 <= lease_seconds <= 900:
            raise MailboxError("Claim lease must be between 15 and 900 seconds")
        now = _utc_now()
        now_text = _iso(now)
        lease_until = _iso(now + timedelta(seconds=lease_seconds))
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            recipient = self._principal(recipient_token, _connection=db)
            expired_rows = db.execute(
                """SELECT message_id FROM agent_messages
                   WHERE recipient_id=? AND status IN ('QUEUED','CLAIMED') AND expires_at<=?""",
                (recipient.agent_id, now_text),
            ).fetchall()
            db.execute(
                "UPDATE agent_messages SET status='EXPIRED',lease_until=NULL WHERE recipient_id=? AND status IN ('QUEUED','CLAIMED') AND expires_at<=?",
                (recipient.agent_id, now_text),
            )
            for expired in expired_rows:
                self._record_event(db, message_id=expired["message_id"], actor_id=recipient.agent_id,
                                   event_type="MESSAGE_EXPIRED" , ledger=self.ledger)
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
                """UPDATE agent_messages SET status='CLAIMED',lease_until=?,
                   claim_count=claim_count+1,claim_generation=claim_generation+1
                   WHERE message_id=?""",
                (lease_until, row["message_id"]),
            )
            self._record_event(db, message_id=row["message_id"], actor_id=recipient.agent_id,
                               event_type="MESSAGE_CLAIMED", payload={"lease_until":lease_until,
                                   "claim_generation": db.execute("SELECT claim_generation FROM agent_messages WHERE message_id=?",
                                       (row["message_id"],)).fetchone()["claim_generation"]} , ledger=self.ledger)
            return self._get(db, row["message_id"])


    def defer(self, *, recipient_token: str, message_id: str, claim_generation: int,
              reason_code: str) -> dict[str, Any]:
        self._require_protection()
        recipient = self._principal(recipient_token)
        if not isinstance(message_id, str) or not message_id.strip():
            raise MailboxError("message_id is required")
        if isinstance(claim_generation, bool) or not isinstance(claim_generation, int) or claim_generation < 1:
            raise MailboxError("A valid claim generation is required")
        if not isinstance(reason_code, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", reason_code):
            raise MailboxError("A bounded retry reason code is required")
        now = _utc_now()
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            recipient = self._principal(recipient_token, _connection=db)
            row = db.execute("""SELECT sender_id,recipient_id,status,claim_count,claim_generation,expires_at,lease_until,payload_sha256
                FROM agent_messages WHERE message_id=?""", (message_id,)).fetchone()
            if row is None or row["recipient_id"] != recipient.agent_id:
                raise RuntimeDenied("Only the addressed recipient can defer this message")
            if row["status"] != "CLAIMED":
                raise MailboxError("Only a claimed message can be deferred")
            if row["claim_generation"] != claim_generation or not row["lease_until"] or row["lease_until"] <= _iso(now):
                raise MailboxError("Mailbox claim is stale or its lease has expired")
            if row["expires_at"] <= _iso(now):
                db.execute("UPDATE agent_messages SET status='EXPIRED',lease_until=NULL WHERE message_id=?",
                           (message_id,))
                self._record_event(db, message_id=message_id, actor_id=recipient.agent_id,
                                   event_type="MESSAGE_EXPIRED",
                                   payload={"reason_code": reason_code, "claim_count": row["claim_count"]} , ledger=self.ledger)
                return {"message_id": message_id, "status": "EXPIRED",
                        "message_status": "EXPIRED", "claim_count": row["claim_count"]}
            if row["claim_count"] >= self.max_delivery_attempts:
                dead_lettered_at = _iso(now)
                db.execute("UPDATE agent_messages SET status='EXPIRED',lease_until=NULL WHERE message_id=?",
                           (message_id,))
                db.execute("""INSERT INTO agent_message_dead_letters
                    (message_id,sender_id,recipient_id,reason_code,delivery_attempts,payload_sha256,dead_lettered_at)
                    VALUES(?,?,?,?,?,?,?) ON CONFLICT(message_id) DO NOTHING""",
                    (message_id,row["sender_id"],recipient.agent_id,reason_code,
                     row["claim_count"],row["payload_sha256"],dead_lettered_at))
                self._record_event(db, message_id=message_id, actor_id=recipient.agent_id,
                                   event_type="MESSAGE_DEAD_LETTERED",
                                   payload={"reason_code": reason_code,
                                            "claim_count": row["claim_count"],
                                            "dead_lettered_at": dead_lettered_at} , ledger=self.ledger)
                return {"message_id": message_id, "status": "DEAD_LETTERED",
                        "message_status": "EXPIRED", "claim_count": row["claim_count"],
                        "dead_lettered_at": dead_lettered_at}
            exponential = self.retry_base_backoff_seconds * (2 ** max(0, row["claim_count"] - 1))
            jitter_material = f"wi-mailbox-retry:{message_id}:{row['claim_count']}".encode("utf-8")
            jitter_fraction = int.from_bytes(hashlib.sha256(jitter_material).digest()[:8], "big") / (2 ** 64)
            jitter_multiplier = 0.5 + jitter_fraction
            delay = min(self.retry_max_backoff_seconds, max(1, int(exponential * jitter_multiplier)))
            retry_at = now + timedelta(seconds=delay)
            if _iso(retry_at) >= row["expires_at"]:
                db.execute("UPDATE agent_messages SET status='EXPIRED',lease_until=NULL WHERE message_id=?",
                           (message_id,))
                self._record_event(db, message_id=message_id, actor_id=recipient.agent_id,
                                   event_type="MESSAGE_EXPIRED",
                                   payload={"reason_code": reason_code, "claim_count": row["claim_count"]} , ledger=self.ledger)
                return {"message_id": message_id, "status": "EXPIRED",
                        "claim_count": row["claim_count"]}
            db.execute("""UPDATE agent_messages SET lease_until=?,claim_generation=claim_generation+1
                WHERE message_id=? AND status='CLAIMED' AND claim_generation=?""",
                       (_iso(retry_at), message_id, claim_generation))
            self._record_event(db, message_id=message_id, actor_id=recipient.agent_id,
                               event_type="MESSAGE_RETRY_SCHEDULED",
                               payload={"reason_code": reason_code, "claim_count": row["claim_count"],
                                        "claim_generation": claim_generation + 1,
                                        "retry_at": _iso(retry_at), "backoff_seconds": delay,
                                        "backoff_strategy": "exponential_backoff_with_deterministic_jitter"} , ledger=self.ledger)
            return {"message_id": message_id, "status": "RETRY_SCHEDULED",
                    "claim_count": row["claim_count"], "retry_at": _iso(retry_at),
                    "backoff_seconds": delay}

    def list_dead_letters(self, *, recipient_token: str, limit: int = 100) -> list[dict[str, Any]]:
        """List bounded dead-letter metadata for the authenticated recipient only.

        Message bodies and subjects are deliberately excluded; the queue stores
        immutable payload digests so review does not require decrypting message content.
        """
        self._require_protection()
        recipient = self._principal(recipient_token)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise MailboxError("Dead-letter limit must be between 1 and 500")
        with self._connection() as db:
            db.execute("BEGIN")
            recipient = self._principal(recipient_token, _connection=db)
            rows = db.execute("""SELECT message_id,sender_id,recipient_id,reason_code,
                delivery_attempts,payload_sha256,dead_lettered_at
                FROM agent_message_dead_letters
                WHERE recipient_id=? ORDER BY dead_lettered_at DESC,message_id LIMIT ?""",
                (recipient.agent_id, limit)).fetchall()
            return [dict(row) for row in rows]

    def close_uncertain(self, *, recipient_token: str, message_id: str,
                         claim_generation: int, reason_code: str) -> dict[str, Any]:
        """Quarantine a message whose runtime reply outcome is durably UNCERTAIN.

        The mailbox transport uses its existing terminal EXPIRED state, while the
        append-only event distinguishes uncertainty from TTL expiry or retry exhaustion.
        """
        self._require_protection()
        recipient = self._principal(recipient_token)
        if not isinstance(message_id, str) or not message_id.strip():
            raise MailboxError("message_id is required")
        if isinstance(claim_generation, bool) or not isinstance(claim_generation, int) or claim_generation < 1:
            raise MailboxError("A valid claim generation is required")
        if not isinstance(reason_code, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", reason_code):
            raise MailboxError("A bounded uncertainty reason code is required")
        now_text = _iso(_utc_now())
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            recipient = self._principal(recipient_token, _connection=db)
            row = db.execute("""SELECT recipient_id,status,claim_generation,expires_at,lease_until
                FROM agent_messages WHERE message_id=?""", (message_id,)).fetchone()
            if row is None or row["recipient_id"] != recipient.agent_id:
                raise RuntimeDenied("Only the addressed recipient can close an uncertain reply")
            if row["status"] != "CLAIMED":
                raise MailboxError("Only a claimed message can be closed as uncertain")
            if row["claim_generation"] != claim_generation or not row["lease_until"] or row["lease_until"] <= now_text:
                raise MailboxError("Mailbox claim is stale or its lease has expired")
            if row["expires_at"] <= now_text:
                raise MailboxError("Message TTL has expired; uncertainty quarantine cannot override TTL expiry")
            db.execute("UPDATE agent_messages SET status='EXPIRED',lease_until=NULL WHERE message_id=?",
                       (message_id,))
            self._record_event(db, message_id=message_id, actor_id=recipient.agent_id,
                               event_type="MESSAGE_REPLY_UNCERTAIN",
                               payload={"reason_code": reason_code,
                                        "claim_generation": claim_generation,
                                        "message_status": "EXPIRED"} , ledger=self.ledger)
            return {"message_id": message_id, "status": "UNCERTAIN",
                    "message_status": "EXPIRED", "claim_generation": claim_generation}

    def acknowledge_read(self, *, recipient_token: str, message_id: str,
                         claim_generation: int) -> dict[str, Any]:
        self._require_protection()
        recipient = self._principal(recipient_token)
        if isinstance(claim_generation, bool) or not isinstance(claim_generation, int) or claim_generation < 1:
            raise MailboxError("A valid claim generation is required")
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            recipient = self._principal(recipient_token, _connection=db)
            row = db.execute(
                "SELECT recipient_id,status,expires_at,lease_until,claim_count,claim_generation FROM agent_messages WHERE message_id=?",
                (message_id,),
            ).fetchone()
            if row is None or row["recipient_id"] != recipient.agent_id:
                raise RuntimeDenied("Only the addressed recipient can acknowledge this message")
            now_text = _iso(_utc_now())
            if row["status"] != "CLAIMED" or row["expires_at"] <= now_text:
                raise MailboxError("Message must be actively claimed and unexpired before acknowledgement")
            if row["claim_generation"] != claim_generation or not row["lease_until"] or row["lease_until"] <= now_text:
                raise MailboxError("Mailbox claim is stale or its lease has expired")
            db.execute(
                "UPDATE agent_messages SET status='READ',lease_until=NULL WHERE message_id=?",
                (message_id,),
            )
            self._record_event(db, message_id=message_id, actor_id=recipient.agent_id,
                               event_type="MESSAGE_READ" , ledger=self.ledger)
            return self._get(db, message_id)

    def respond(
        self, *, recipient_token: str, message_id: str, subject: str, body: str,
        idempotency_key: str, claim_generation: int, ttl_seconds: int = 86400,
    ) -> dict[str, Any]:
        self._require_protection()
        recipient = self._principal(recipient_token)
        if isinstance(claim_generation, bool) or not isinstance(claim_generation, int) or claim_generation < 1:
            raise MailboxError("A valid claim generation is required")
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            recipient = self._principal(recipient_token, _connection=db)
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
            encrypted_payload = self._encrypt_payload(payload["subject"], body)
            response_id = str(uuid.uuid4())
            existing = db.execute(
                "SELECT message_id,payload_sha256 FROM agent_messages WHERE sender_id=? AND idempotency_key=?",
                (recipient.agent_id, idempotency_key),
            ).fetchone()
            if existing:
                if existing["payload_sha256"] != payload_hash:
                    raise MailboxError("Idempotency key was already used for a different response")
                return self._get(db, existing["message_id"])
            if original["claim_generation"] != claim_generation:
                raise MailboxError("Mailbox claim generation is stale")
            if original["status"] == "CLAIMED":
                if not original["lease_until"] or original["lease_until"] <= _iso(now):
                    raise MailboxError("Mailbox claim lease has expired")
            elif original["status"] != "READ":
                raise MailboxError("Only a claimed or read, unexpired message can be answered")
            if original["expires_at"] <= _iso(now):
                raise MailboxError("Only an unexpired message can be answered")
            try:
                self._enforce_rate_limit(db, recipient.agent_id, now)
                db.execute(
                    """INSERT INTO agent_messages
                    (message_id,sender_id,recipient_id,subject,body,correlation_id,
                     idempotency_key,payload_sha256,status,created_at,expires_at,response_to,payload_encrypted)
                    VALUES (?,?,?,?,?,?,?,?, 'QUEUED',?,?,?,1)""",
                    (response_id, recipient.agent_id, sender_id, "[ENCRYPTED]", encrypted_payload,
                     original["correlation_id"], idempotency_key, payload_hash,
                     _iso(now), _iso(expires), message_id),
                )
                db.execute(
                    "UPDATE agent_messages SET status='ANSWERED',lease_until=NULL WHERE message_id=?",
                    (message_id,),
                )
                original_event = db.execute(
                    "SELECT event_id FROM agent_message_events WHERE message_id=? ORDER BY occurred_at DESC,event_id DESC LIMIT 1",
                    (message_id,),
                ).fetchone()
                self._record_event(db, message_id=response_id, actor_id=recipient.agent_id,
                                   event_type="MESSAGE_RESPONSE_SENT", payload={"response_to":message_id},
                                   ledger=self.ledger,
                                   causation_id_override=original_event["event_id"] if original_event else None)
                self._record_event(db, message_id=message_id, actor_id=recipient.agent_id,
                                   event_type="MESSAGE_ANSWERED", payload={"response_id":response_id} , ledger=self.ledger)
            except sqlite3.IntegrityError as exc:
                raise MailboxError("Message has already been answered") from exc
            return self._get(db, response_id)

    def list_inbox(self, *, recipient_token: str, limit: int = 50) -> list[dict[str, Any]]:
        self._require_protection()
        recipient = self._principal(recipient_token)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise MailboxError("Inbox limit must be between 1 and 100")
        now = _iso(_utc_now())
        with self._connection() as db:
            db.execute("BEGIN")
            recipient = self._principal(recipient_token, _connection=db)
            rows = db.execute(
                """SELECT message_id,sender_id,recipient_id,subject,body,correlation_id,
                   status,created_at,expires_at,lease_until,claim_count,response_to
                   FROM agent_messages WHERE recipient_id=? AND status!='EXPIRED' AND expires_at>?
                   ORDER BY created_at DESC LIMIT ?""",
                (recipient.agent_id, now, limit),
            ).fetchall()
            return [self._get(db, row['message_id']) for row in rows]

    def list_outbox(self, *, sender_token: str, limit: int = 50) -> list[dict[str, Any]]:
        self._require_protection()
        sender = self._principal(sender_token)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise MailboxError("Outbox limit must be between 1 and 100")
        now = _iso(_utc_now())
        with self._connection() as db:
            db.execute("BEGIN")
            sender = self._principal(sender_token, _connection=db)
            rows = db.execute("""SELECT message_id FROM agent_messages
                WHERE sender_id=? AND status!='EXPIRED' AND expires_at>?
                ORDER BY created_at DESC LIMIT ?""", (sender.agent_id, now, limit)).fetchall()
            return [self._get(db, row["message_id"]) for row in rows]


    def _verify_owner(self, owner_sessions, owner_session: str,
                      db: sqlite3.Connection) -> str:
        if not self.owner_id or owner_sessions is None:
            raise RuntimeDenied("Canonical Owner authority is required for mailbox administration")
        try:
            identity=owner_sessions.verify(owner_session,_connection=db)
        except Exception as exc:
            raise RuntimeDenied("A valid Owner session is required for mailbox administration") from exc
        if identity.owner_id != self.owner_id:
            raise RuntimeDenied("Authenticated session is not the configured mailbox Owner")
        return identity.owner_id

    def retention_preview_authenticated(self, *, owner_sessions, owner_session: str,
            now: datetime | None = None, limit: int = 500) -> dict[str, Any]:
        return self.retention_preview(owner_id=self.owner_id,now=now,limit=limit,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def retention_preview(self, *, owner_id: str, now: datetime | None = None,
            limit: int = 500, _owner_sessions=None,
            _owner_session: str | None = None) -> dict[str, Any]:
        """Owner-only dry run; reports counts without erasing payloads or deleting rate events."""
        self._require_protection()
        if _owner_sessions is None:
            raise RuntimeDenied("Mailbox retention preview requires an authenticated Owner session")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 5000:
            raise MailboxError("Retention preview limit must be between 1 and 5000")
        moment = now or _utc_now()
        if moment.tzinfo is None:
            raise MailboxError("Retention preview requires a timezone-aware timestamp")
        cutoff = _iso(moment)
        with self._connection() as db:
            db.execute("BEGIN")
            if _owner_sessions is not None:
                owner_id=self._verify_owner(_owner_sessions,_owner_session,db)
            payload_count = db.execute("""SELECT COUNT(*) FROM agent_messages
                WHERE status='EXPIRED' AND expires_at<=? AND payload_erased_at IS NULL""",
                (cutoff,)).fetchone()[0]
            uncertain_count = db.execute("""SELECT COUNT(*) FROM agent_messages AS message
                WHERE message.status='EXPIRED' AND message.payload_erased_at IS NULL
                  AND EXISTS (SELECT 1 FROM agent_message_events AS event
                    WHERE event.message_id=message.message_id
                      AND event.event_type='MESSAGE_REPLY_UNCERTAIN')""").fetchone()[0]
            uncertain_waiting_for_ttl = db.execute("""SELECT COUNT(*) FROM agent_messages AS message
                WHERE message.status='EXPIRED' AND message.expires_at>? AND message.payload_erased_at IS NULL
                  AND EXISTS (SELECT 1 FROM agent_message_events AS event
                    WHERE event.message_id=message.message_id
                      AND event.event_type='MESSAGE_REPLY_UNCERTAIN')""",
                (cutoff,)).fetchone()[0]
            rate_event_count = db.execute("SELECT COUNT(*) FROM agent_mailbox_rate_events WHERE occurred_at<=?",
                (_iso(moment - timedelta(days=1)),)).fetchone()[0]
        return {"payloads_eligible": payload_count, "payloads_eligible_by_ttl": payload_count,
                "uncertain_quarantine_total": uncertain_count,
                "uncertain_quarantine_waiting_for_ttl": uncertain_waiting_for_ttl,
                "payloads_in_next_batch": min(payload_count, limit),
                "rate_events_eligible_for_cleanup": rate_event_count, "batch_limit": limit,
                "read_only": True, "erasure_performed": False}

    def retention_sweep_authenticated(self, *, owner_sessions, owner_session: str,
            now: datetime | None = None, limit: int = 500) -> int:
        return self.retention_sweep(now=now,limit=limit,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def retention_sweep(self, *, now: datetime | None = None, limit: int = 500,
                        _owner_sessions=None,_owner_session: str | None = None) -> int:
        self._require_protection()
        if _owner_sessions is None:
            raise RuntimeDenied("Mailbox retention sweep requires an authenticated Owner session")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 5000:
            raise MailboxError("Retention batch limit must be between 1 and 5000")
        moment = now or _utc_now()
        if moment.tzinfo is None:
            raise MailboxError("Retention sweep requires a timezone-aware timestamp")
        cutoff = _iso(moment)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            owner_id=self._verify_owner(_owner_sessions,_owner_session,db)
            rows = db.execute("""SELECT message_id FROM agent_messages
                WHERE status='EXPIRED' AND expires_at<=? AND payload_erased_at IS NULL
                ORDER BY expires_at LIMIT ?""", (cutoff, limit)).fetchall()
            for row in rows:
                db.execute("""UPDATE agent_messages SET subject='[ERASED]',body='',
                    payload_erased_at=? WHERE message_id=? AND payload_erased_at IS NULL""",
                    (cutoff, row["message_id"]))
                self._record_event(db, message_id=row["message_id"], actor_id="system:mailbox-retention",
                                   event_type="MESSAGE_PAYLOAD_ERASED" , ledger=self.ledger)
            db.execute("DELETE FROM agent_mailbox_rate_events WHERE occurred_at<=?",
                       (_iso(moment - timedelta(days=1)),))
            return len(rows)

    def list_owner_outbox_authenticated(self, *, owner_sessions, owner_session: str,
            limit: int = 100) -> list[dict[str, Any]]:
        return self.list_owner_outbox(owner_id=self.owner_id,limit=limit,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def list_owner_outbox(self, *, owner_id: str, limit: int = 100,
            _owner_sessions=None,_owner_session: str | None = None) -> list[dict[str, Any]]:
        self._require_protection()
        if _owner_sessions is None:
            raise RuntimeDenied("Mailbox oversight requires an authenticated Owner session")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise MailboxError("Owner outbox limit must be between 1 and 100")
        with self._connection() as db:
            db.execute("BEGIN")
            if _owner_sessions is not None:
                owner_id=self._verify_owner(_owner_sessions,_owner_session,db)
            rows = db.execute("""SELECT message_id FROM agent_messages
                ORDER BY created_at DESC,message_id DESC LIMIT ?""", (limit,)).fetchall()
            messages = []
            for row in rows:
                message = self._get(db, row["message_id"])
                events = db.execute("""SELECT actor_id,event_type,occurred_at
                    FROM agent_message_events WHERE message_id=?
                    ORDER BY rowid""", (row["message_id"],)).fetchall()
                message["events"] = [dict(event) for event in events]
                messages.append(message)
            return messages

