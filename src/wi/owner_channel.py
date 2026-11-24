"""Persistent local owner channel between WI/agents and FGT.

This is a storage/service primitive, not a live chat transport. A production API must
authenticate both sender and FGT, enforce compartment visibility, rate-limit senders,
and redact secrets before exposing message bodies. The event ledger stores metadata
only; message bodies remain in the local owner-channel database.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .ledger import EventLedger, utc_now


PRIORITIES = {"INFO", "NORMAL", "IMPORTANT", "URGENT", "CRITICAL"}


class OwnerChannel:
    """Persist direct messages and owner acknowledgements without external delivery."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str = "FGT"):
        if not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS owner_messages(
                message_id TEXT PRIMARY KEY, sender_id TEXT NOT NULL, recipient_id TEXT NOT NULL,
                priority TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL,
                evidence_refs_json TEXT NOT NULL, created_at TEXT NOT NULL,
                status TEXT NOT NULL, acknowledged_at TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_owner_messages ON owner_messages(recipient_id,status,created_at)")

    def send_to_owner(self, *, message_id: str, sender_id: str, recipient_id: str,
                      priority: str, subject: str, body: str,
                      evidence_refs: list[str] | None = None) -> dict:
        """Queue an internal message for FGT; never sends email or external notifications."""
        fields = (message_id, sender_id, recipient_id, subject, body)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("Message identity, subject and body are required")
        if recipient_id != self.owner_id:
            raise PermissionError("This direct channel is reserved for FGT")
        if priority not in PRIORITIES:
            raise ValueError("Invalid message priority")
        refs = evidence_refs or []
        if any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise ValueError("Evidence references must be non-empty strings")
        created_at = utc_now()
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO owner_messages VALUES(?,?,?,?,?,?,?,?, 'UNREAD', NULL)",
                       (message_id, sender_id, recipient_id, priority, subject, body,
                        json.dumps(refs), created_at))
        self.ledger.append(actor_id=sender_id, actor_version="owner-channel-v1",
            domain="OWNER-COMMUNICATION", event_type="owner.message_queued",
            aggregate_id=message_id, correlation_id=message_id,
            payload={"recipient_id": recipient_id, "priority": priority,
                     "subject": subject, "evidence_refs": refs})
        return {"message_id": message_id, "sender_id": sender_id,
                "recipient_id": recipient_id, "priority": priority,
                "status": "UNREAD", "created_at": created_at}


    def send_from_owner(self, *, message_id: str, recipient_id: str, priority: str,
                        subject: str, body: str, evidence_refs: list[str] | None = None) -> dict:
        """Queue an internal FGT instruction or reply for one agent; no external delivery."""
        fields = (message_id, recipient_id, subject, body)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("Message identity, recipient, subject and body are required")
        if priority not in PRIORITIES:
            raise ValueError("Invalid message priority")
        refs = evidence_refs or []
        if any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise ValueError("Evidence references must be non-empty strings")
        created_at = utc_now()
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO owner_messages VALUES(?,?,?,?,?,?,?,?, 'UNREAD', NULL)",
                       (message_id, self.owner_id, recipient_id, priority, subject, body,
                        json.dumps(refs), created_at))
        self.ledger.append(actor_id=self.owner_id, actor_version="owner-channel-v1",
            domain="OWNER-COMMUNICATION", event_type="owner.message_sent_to_agent",
            aggregate_id=message_id, correlation_id=message_id,
            payload={"recipient_id": recipient_id, "priority": priority,
                     "subject": subject, "evidence_refs": refs})
        return {"message_id": message_id, "sender_id": self.owner_id,
                "recipient_id": recipient_id, "priority": priority,
                "status": "UNREAD", "created_at": created_at}

    def list_for_agent(self, *, requester_id: str, limit: int = 100) -> list[dict]:
        """Return messages addressed to the authenticated agent identity."""
        if not requester_id.strip() or requester_id == self.owner_id:
            raise PermissionError("An agent identity is required")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT message_id,sender_id,priority,subject,body,
                evidence_refs_json,created_at,status,acknowledged_at
                FROM owner_messages WHERE recipient_id=? ORDER BY created_at DESC LIMIT ?""",
                (requester_id, limit)).fetchall()
        results = [dict(row) for row in rows]
        for row in results:
            row["evidence_refs"] = json.loads(row.pop("evidence_refs_json"))
        return results

    def acknowledge_for_agent(self, *, message_id: str, actor_id: str) -> dict:
        """Allow only the addressed agent to acknowledge its own owner message."""
        if not actor_id.strip() or actor_id == self.owner_id:
            raise PermissionError("An agent identity is required")
        acknowledged_at = utc_now()
        with sqlite3.connect(self.database) as db:
            cursor = db.execute("""UPDATE owner_messages SET status='ACKNOWLEDGED',
                acknowledged_at=? WHERE message_id=? AND recipient_id=? AND status='UNREAD'""",
                (acknowledged_at, message_id, actor_id))
            if cursor.rowcount == 0:
                row = db.execute("SELECT status FROM owner_messages WHERE message_id=? AND recipient_id=?",
                                 (message_id, actor_id)).fetchone()
                if row is None:
                    raise PermissionError("Message does not belong to this agent")
                if row[0] == "ACKNOWLEDGED":
                    return {"message_id": message_id, "status": "ACKNOWLEDGED"}
                raise ValueError("Message is not awaiting acknowledgement")
        self.ledger.append(actor_id=actor_id, actor_version="owner-channel-v1",
            domain="OWNER-COMMUNICATION", event_type="owner.agent_message_acknowledged",
            aggregate_id=message_id, correlation_id=message_id, payload={})
        return {"message_id": message_id, "status": "ACKNOWLEDGED",
                "acknowledged_at": acknowledged_at}

    def list_for_owner(self, *, requester_id: str, limit: int = 100) -> list[dict]:
        """Return owner messages only to the configured owner principal."""
        if requester_id != self.owner_id:
            raise PermissionError("Only FGT may read the owner inbox")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT message_id,sender_id,priority,subject,body,
                evidence_refs_json,created_at,status,acknowledged_at
                FROM owner_messages WHERE recipient_id=? ORDER BY created_at DESC LIMIT ?""",
                (self.owner_id, limit)).fetchall()
        results = [dict(row) for row in rows]
        for row in results:
            row["evidence_refs"] = json.loads(row.pop("evidence_refs_json"))
        return results

    def acknowledge(self, *, message_id: str, actor_id: str) -> dict:
        """Acknowledge an owner message; agents cannot mark their own messages read."""
        if actor_id != self.owner_id:
            raise PermissionError("Only FGT may acknowledge owner messages")
        acknowledged_at = utc_now()
        with sqlite3.connect(self.database) as db:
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
        self.ledger.append(actor_id=actor_id, actor_version="owner-channel-v1",
            domain="OWNER-COMMUNICATION", event_type="owner.message_acknowledged",
            aggregate_id=message_id, correlation_id=message_id, payload={})
        return {"message_id": message_id, "status": "ACKNOWLEDGED",
                "acknowledged_at": acknowledged_at}
