"""Persistent local owner channel between WI/agents and FGT.

All mutations and their audit events share the canonical EventLedger database and
one SQLite transaction. Mutating calls require an injected authority that validates
the authenticated principal on that same transaction; actor IDs are attribution only.
"""
from __future__ import annotations
from contextlib import closing

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Callable

from .ledger import EventLedger, utc_now

PRIORITIES = {"INFO", "NORMAL", "IMPORTANT", "URGENT", "CRITICAL"}
OwnerChannelAuthorizer = Callable[[sqlite3.Connection, str, str, str], None]


class OwnerChannel:
    """Persist owner messages; no external delivery is performed."""

    def __init__(
        self, database: str | Path, ledger: EventLedger, *,
        owner_id: str = "FGT", authorize: OwnerChannelAuthorizer | None = None,
    ):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(Path(database).resolve())
        self.ledger = ledger
        self.owner_id = owner_id
        self.authorize = authorize
        if Path(self.database) != Path(ledger.database).resolve():
            raise ValueError("OwnerChannel and EventLedger must share one canonical SQLite database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS owner_messages(
                message_id TEXT PRIMARY KEY, sender_id TEXT NOT NULL, recipient_id TEXT NOT NULL,
                priority TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL,
                evidence_refs_json TEXT NOT NULL, created_at TEXT NOT NULL,
                status TEXT NOT NULL, acknowledged_at TEXT)""")
            db.execute("""CREATE INDEX IF NOT EXISTS idx_owner_messages
                ON owner_messages(recipient_id,status,created_at)""")

    def _authorize(self, db: sqlite3.Connection, actor_id: str, action: str, session_token: str) -> None:
        if self.authorize is None:
            raise PermissionError("OwnerChannel requires a trusted authenticated-principal authorizer")
        self.authorize(db, actor_id, action, session_token)

    @staticmethod
    def _subject_digest(subject: str) -> str:
        return hashlib.sha256(subject.encode("utf-8")).hexdigest()

    @staticmethod
    def _validate_refs(evidence_refs: list[str] | None) -> list[str]:
        refs = evidence_refs or []
        if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise ValueError("Evidence references must be non-empty strings")
        return refs

    @staticmethod
    def _validate_message(message_id: str, recipient_id: str, priority: str,
                          subject: str, body: str) -> None:
        if any(not isinstance(value, str) or not value.strip()
               for value in (message_id, recipient_id, subject, body)):
            raise ValueError("Message identity, recipient, subject and body are required")
        if not isinstance(priority, str) or priority not in PRIORITIES:
            raise ValueError("Invalid message priority")

    def _append(self, db: sqlite3.Connection, *, actor_id: str, event_type: str,
                message_id: str, payload: dict) -> None:
        self.ledger.append_in_transaction(
            db, actor_id=actor_id, actor_version="owner-channel-v2",
            domain="OWNER-COMMUNICATION", event_type=event_type,
            aggregate_id=message_id, correlation_id=message_id, payload=payload,
        )

    def send_to_owner(self, *, message_id: str, sender_id: str, recipient_id: str,
                      priority: str, subject: str, body: str,
                      evidence_refs: list[str] | None = None, session_token: str) -> dict:
        self._validate_message(message_id, recipient_id, priority, subject, body)
        if recipient_id != self.owner_id:
            raise PermissionError("This direct channel is reserved for FGT")
        refs = self._validate_refs(evidence_refs)
        created_at = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, sender_id, "owner_channel.send_to_owner", session_token)
            db.execute("""INSERT INTO owner_messages VALUES(?,?,?,?,?,?,?,?, 'UNREAD', NULL)""",
                       (message_id, sender_id, recipient_id, priority, subject, body,
                        json.dumps(refs), created_at))
            self._append(db, actor_id=sender_id, event_type="owner.message_queued",
                         message_id=message_id,
                         payload={"recipient_id": recipient_id, "priority": priority,
                                  "subject_sha256": self._subject_digest(subject), "evidence_refs": refs})
        return {"message_id": message_id, "sender_id": sender_id,
                "recipient_id": recipient_id, "priority": priority,
                "status": "UNREAD", "created_at": created_at}

    def send_from_owner(self, *, message_id: str, recipient_id: str, priority: str,
                        subject: str, body: str, evidence_refs: list[str] | None = None, session_token: str) -> dict:
        self._validate_message(message_id, recipient_id, priority, subject, body)
        refs = self._validate_refs(evidence_refs)
        created_at = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, self.owner_id, "owner_channel.send_from_owner", session_token)
            db.execute("""INSERT INTO owner_messages VALUES(?,?,?,?,?,?,?,?, 'UNREAD', NULL)""",
                       (message_id, self.owner_id, recipient_id, priority, subject, body,
                        json.dumps(refs), created_at))
            self._append(db, actor_id=self.owner_id, event_type="owner.message_sent_to_agent",
                         message_id=message_id,
                         payload={"recipient_id": recipient_id, "priority": priority,
                                  "subject": subject, "evidence_refs": refs})
        return {"message_id": message_id, "sender_id": self.owner_id,
                "recipient_id": recipient_id, "priority": priority,
                "status": "UNREAD", "created_at": created_at}

    def list_for_agent(self, *, requester_id: str, session_token: str, limit: int = 100) -> list[dict]:
        if not isinstance(requester_id, str) or not requester_id.strip() or requester_id == self.owner_id:
            raise PermissionError("An agent identity is required")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            self._authorize(db, requester_id, "owner_channel.list_for_agent", session_token)
            rows = db.execute("""SELECT message_id,sender_id,priority,subject,body,
                evidence_refs_json,created_at,status,acknowledged_at FROM owner_messages
                WHERE recipient_id=? ORDER BY created_at DESC LIMIT ?""",
                (requester_id, limit)).fetchall()
        results = [dict(row) for row in rows]
        for row in results:
            row["evidence_refs"] = json.loads(row.pop("evidence_refs_json"))
        return results

    def acknowledge_for_agent(self, *, message_id: str, actor_id: str, session_token: str) -> dict:
        if not isinstance(actor_id, str) or not actor_id.strip() or actor_id == self.owner_id:
            raise PermissionError("An agent identity is required")
        acknowledged_at = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, actor_id, "owner_channel.acknowledge_for_agent", session_token)
            cursor = db.execute("""UPDATE owner_messages SET status='ACKNOWLEDGED',
                acknowledged_at=? WHERE message_id=? AND recipient_id=? AND status='UNREAD'""",
                (acknowledged_at, message_id, actor_id))
            if cursor.rowcount == 0:
                row = db.execute("""SELECT status FROM owner_messages
                    WHERE message_id=? AND recipient_id=?""", (message_id, actor_id)).fetchone()
                if row is None:
                    raise PermissionError("Message does not belong to this agent")
                if row[0] == "ACKNOWLEDGED":
                    return {"message_id": message_id, "status": "ACKNOWLEDGED"}
                raise ValueError("Message is not awaiting acknowledgement")
            self._append(db, actor_id=actor_id, event_type="owner.agent_message_acknowledged",
                         message_id=message_id, payload={})
        return {"message_id": message_id, "status": "ACKNOWLEDGED",
                "acknowledged_at": acknowledged_at}

    def list_for_owner(self, *, requester_id: str, session_token: str, limit: int = 100) -> list[dict]:
        if requester_id != self.owner_id:
            raise PermissionError("Only FGT may read the owner inbox")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            self._authorize(db, requester_id, "owner_channel.list_for_owner", session_token)
            rows = db.execute("""SELECT message_id,sender_id,priority,subject,body,
                evidence_refs_json,created_at,status,acknowledged_at FROM owner_messages
                WHERE recipient_id=? ORDER BY created_at DESC LIMIT ?""",
                (self.owner_id, limit)).fetchall()
        results = [dict(row) for row in rows]
        for row in results:
            row["evidence_refs"] = json.loads(row.pop("evidence_refs_json"))
        return results

    def acknowledge(self, *, message_id: str, actor_id: str, session_token: str) -> dict:
        if actor_id != self.owner_id:
            raise PermissionError("Only FGT may acknowledge owner messages")
        acknowledged_at = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, actor_id, "owner_channel.acknowledge", session_token)
            cursor = db.execute("""UPDATE owner_messages SET status='ACKNOWLEDGED',
                acknowledged_at=? WHERE message_id=? AND recipient_id=? AND status='UNREAD'""",
                (acknowledged_at, message_id, self.owner_id))
            if cursor.rowcount == 0:
                row = db.execute("SELECT status FROM owner_messages WHERE message_id=?",
                                 (message_id,)).fetchone()
                if row is None:
                    raise KeyError(message_id)
                if row[0] == "ACKNOWLEDGED":
                    return {"message_id": message_id, "status": "ACKNOWLEDGED",
                            "acknowledged_at": None}
                raise ValueError("Message is not awaiting acknowledgement")
            self._append(db, actor_id=actor_id, event_type="owner.message_acknowledged",
                         message_id=message_id, payload={})
        return {"message_id": message_id, "status": "ACKNOWLEDGED",
                "acknowledged_at": acknowledged_at}
