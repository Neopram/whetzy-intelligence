"""Atomic, allowlisted EventLedger projection for commercial domain events.

Authentication remains the responsibility of the calling service. The helper accepts
only actor metadata obtained after that service verifies its Owner, runtime, or provider
principal on the same SQLite transaction.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from .ledger import EventLedger, LedgerEvent


COMMERCIAL_EVENT_PAYLOAD_FIELDS = {
    "COMMERCIAL_QUOTE_CREATED": frozenset({
        "quote_id", "offer_id", "offer_revision", "currency", "amount_minor",
        "expires_at", "source_sha256", "status",
    }),
    "COMMERCIAL_QUOTE_APPROVED_NOT_SENT": frozenset({
        "quote_id", "approval_evidence_sha256", "status",
    }),
    "COMMERCIAL_ORDER_CREATED": frozenset({
        "order_id", "offer_id", "quote_id", "provider", "provider_order_ref_sha256",
        "currency", "amount_minor", "status",
    }),
    "COMMERCIAL_PAYMENT_EVENT_ACCEPTED": frozenset({
        "provider", "provider_event_ref_sha256", "provider_order_ref_sha256",
        "provider_event_type", "currency", "amount_minor", "raw_body_sha256",
        "previous_status", "next_status",
    }),
    "COMMERCIAL_SETTLEMENT_RECORDED": frozenset({
        "settlement_id", "order_id", "provider", "payout_ref_sha256",
        "currency", "gross_minor", "fee_minor", "net_minor",
        "evidence_ref_sha256", "status", "bank_verified",
    }),
    "COMMERCIAL_FULFILLMENT_INTENT_PREPARED": frozenset({
        "intent_id", "order_id", "offer_id", "fulfillment_type",
        "fulfillment_ref_sha256", "status", "delivered",
    }),
    "COMMERCIAL_BANK_STATEMENT_LINE_RECORDED": frozenset({
        "statement_line_id", "statement_ref_sha256", "source_sha256",
        "bank_account_ref_hash", "bank_account_code", "currency",
        "amount_minor", "direction", "evidence_state",
    }),
    "COMMERCIAL_BANK_STATEMENT_LINE_REVIEWED": frozenset({
        "review_id", "statement_line_id", "reviewer_id",
        "reviewer_runtime_version", "review_state", "rationale_ref_sha256",
        "external_bank_authenticity_verified",
    }),
    "COMMERCIAL_SETTLEMENT_MATCHED": frozenset({
        "reconciliation_id", "settlement_id", "statement_line_id",
        "order_id", "match_state", "bank_verified",
    }),
    "COMMERCIAL_ACCOUNTING_DRAFT_PREPARED": frozenset({
        "reconciliation_id", "settlement_id", "journal_entry_id",
        "bank_account_code", "provider_clearing_account_code",
        "currency", "net_minor", "journal_status",
        "revenue_recognition_performed", "tax_classification_performed",
    }),
    "COMMERCIAL_ACCOUNTING_JOURNAL_POSTED": frozenset({
        "reconciliation_id", "journal_entry_id", "journal_status",
        "accounting_posted", "bank_verified",
        "revenue_recognition_performed", "tax_classification_performed",
    }),
}
_EVENT_KEY = re.compile(r"^commercial:[a-z0-9:_-]{1,220}$")


def canonical_payload(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def ensure_commercial_projection_schema(database: str | Path) -> None:
    """Create an immutable idempotency index in the same canonical SQLite file."""
    path = str(Path(database).resolve())
    with sqlite3.connect(path, timeout=10) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("""CREATE TABLE IF NOT EXISTS commercial_event_projection (
            event_key TEXT PRIMARY KEY,
            content_sha256 TEXT NOT NULL,
            ledger_event_id INTEGER NOT NULL UNIQUE REFERENCES ledger_events(event_id),
            recorded_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_commercial_event_projection_update
            BEFORE UPDATE ON commercial_event_projection
            BEGIN SELECT RAISE(ABORT, 'commercial event projection records are immutable'); END""")
        db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_commercial_event_projection_delete
            BEFORE DELETE ON commercial_event_projection
            BEGIN SELECT RAISE(ABORT, 'commercial event projection records are immutable'); END""")


def append_commercial_event(
    ledger: EventLedger | None,
    db: sqlite3.Connection,
    *,
    event_key: str,
    actor_id: str,
    actor_version: str,
    event_type: str,
    aggregate_id: str,
    correlation_id: str,
    payload: dict[str, Any],
    timestamp_utc: str,
) -> LedgerEvent | None:
    """Append once, atomically with the business mutation, with strict payload allowlists.

    EventLedger enforces same-database and active-transaction requirements. Actor
    authentication is intentionally not delegated to this function.
    """
    if ledger is None:
        return None
    if not db.in_transaction:
        raise RuntimeError("Commercial EventLedger projection requires the active business transaction")
    if not _EVENT_KEY.fullmatch(event_key):
        raise ValueError("Commercial event key is not canonical")
    allowed = COMMERCIAL_EVENT_PAYLOAD_FIELDS.get(event_type)
    if allowed is None or set(payload) != allowed:
        raise ValueError("Commercial event payload does not match its versioned allowlist")
    if not all(isinstance(value, str) and value.strip() for value in
               (actor_id, actor_version, aggregate_id, correlation_id, timestamp_utc)):
        raise ValueError("Commercial event identity and attribution fields must be non-empty strings")
    encoded = canonical_payload(payload)
    digest_material = canonical_payload({
        "event_key":event_key,"actor_id":actor_id,"actor_version":actor_version,
        "event_type":event_type,"aggregate_id":aggregate_id,
        "correlation_id":correlation_id,"payload":payload,"timestamp_utc":timestamp_utc,
    })
    digest = hashlib.sha256(digest_material.encode("utf-8")).hexdigest()
    if db.row_factory is None:
        db.row_factory = sqlite3.Row
    existing = db.execute(
        "SELECT content_sha256,ledger_event_id FROM commercial_event_projection WHERE event_key=?",
        (event_key,),
    ).fetchone()
    if existing is not None:
        if existing[0] != digest:
            raise ValueError("Commercial event key was reused with different canonical content")
        row = db.execute("SELECT * FROM ledger_events WHERE event_id=?", (existing[1],)).fetchone()
        if row is None:
            raise RuntimeError("Commercial projection index references a missing EventLedger event")
        return ledger._row_to_event(row)
    event = ledger.append_in_transaction(
        db, actor_id=actor_id, actor_version=actor_version, domain="commercial",
        event_type=event_type, aggregate_id=aggregate_id, correlation_id=correlation_id,
        payload=payload, timestamp_utc=timestamp_utc,
    )
    db.execute(
        """INSERT INTO commercial_event_projection
           (event_key,content_sha256,ledger_event_id,recorded_at) VALUES(?,?,?,?)""",
        (event_key, digest, event.event_id, timestamp_utc),
    )
    return event
