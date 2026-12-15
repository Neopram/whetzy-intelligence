"""Idempotent order and payment-event ledger; provider verification is mandatory and injectable."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from .commercial_event_ledger import append_commercial_event, ensure_commercial_projection_schema


class OrderServiceUnavailable(RuntimeError):
    pass


class OrderAuthorizationDenied(OrderServiceUnavailable):
    """The commercial order Owner session is missing, invalid, revoked or non-constitutional."""


class OrderIntegrityError(ValueError):
    pass


class PaymentEventVerifier(Protocol):
    def verify(self, *, provider: str, raw_body: bytes, signature: str,
               headers: dict[str, str]) -> dict[str, Any]: ...


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


class CommercialOrderService:
    """Records orders and verified provider events without initiating charges or refunds."""

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, *, payment_verifier: PaymentEventVerifier | None = None,
                 owner_sessions: Any = None, owner_id: str = "FGT", ledger: Any = None):
        raw_database = str(database)
        if raw_database == ":memory:":
            raise ValueError("CommercialOrderService requires a file-backed SQLite database")
        self.database = str(Path(raw_database).resolve())
        self.payment_verifier = payment_verifier
        self.ledger = ledger
        if payment_verifier is not None and ledger is None:
            raise ValueError("Verified payment-event ingestion requires the canonical EventLedger")
        if ledger is not None:
            ledger_database = getattr(ledger, "database", None)
            if ledger_database is None or Path(ledger_database).resolve() != Path(self.database).resolve():
                raise ValueError("CommercialOrderService and EventLedger must share one canonical SQLite database")
            ensure_commercial_projection_schema(self.database)
        if owner_sessions is not None:
            authority_database=getattr(owner_sessions,"database",None)
            if authority_database is None or Path(authority_database).resolve()!=Path(self.database).resolve():
                raise ValueError("CommercialOrderService and OwnerSessionAuthority must share one canonical SQLite database")
            if ledger is None:
                raise ValueError("Authenticated CommercialOrderService requires the canonical EventLedger")
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS commercial_orders(
                    order_id TEXT PRIMARY KEY, offer_id TEXT NOT NULL,
                    offer_revision INTEGER NOT NULL, asset_id TEXT NOT NULL, version_id TEXT NOT NULL,
                    provider TEXT NOT NULL, provider_order_ref TEXT NOT NULL,
                    buyer_ref_hash TEXT NOT NULL, currency TEXT NOT NULL, amount_minor INTEGER NOT NULL,
                    status TEXT NOT NULL CHECK(status IN (
                        'PENDING_PAYMENT','PAID_UNSETTLED','SETTLED','REFUND_PENDING',
                        'REFUNDED','CHARGEBACK','FULFILLMENT_PENDING','FULFILLED',
                        'CANCELLED','DISPUTED')),
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                    quote_id TEXT,
                    UNIQUE(provider,provider_order_ref)
                );
                CREATE TABLE IF NOT EXISTS commercial_quotes(
                    quote_id TEXT PRIMARY KEY,
                    offer_id TEXT NOT NULL,
                    offer_revision INTEGER NOT NULL,
                    buyer_ref_hash TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    amount_minor INTEGER NOT NULL CHECK(amount_minor>=0),
                    expires_at TEXT NOT NULL,
                    source_evidence_ref TEXT NOT NULL,
                    source_sha256 TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commercial_quote_events(
                    quote_event_id TEXT PRIMARY KEY,
                    quote_id TEXT NOT NULL REFERENCES commercial_quotes(quote_id),
                    event_type TEXT NOT NULL CHECK(event_type IN ('DRAFT_RECORDED','OWNER_APPROVED_NOT_SENT')),
                    evidence_ref TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS commercial_quotes_no_update
                BEFORE UPDATE ON commercial_quotes BEGIN SELECT RAISE(ABORT,'quotes are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_quotes_no_delete
                BEFORE DELETE ON commercial_quotes BEGIN SELECT RAISE(ABORT,'quotes are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_quote_events_no_update
                BEFORE UPDATE ON commercial_quote_events BEGIN SELECT RAISE(ABORT,'quote events are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_quote_events_no_delete
                BEFORE DELETE ON commercial_quote_events BEGIN SELECT RAISE(ABORT,'quote events are immutable'); END;
                CREATE TABLE IF NOT EXISTS commercial_payment_events(
                    event_id TEXT PRIMARY KEY, provider TEXT NOT NULL, provider_event_ref TEXT NOT NULL,
                    order_id TEXT NOT NULL REFERENCES commercial_orders(order_id),
                    event_type TEXT NOT NULL, payload_sha256 TEXT NOT NULL,
                    payload_json TEXT NOT NULL, received_at TEXT NOT NULL,
                    UNIQUE(provider,provider_event_ref)
                );
                CREATE TABLE IF NOT EXISTS commercial_settlements(
                    settlement_id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES commercial_orders(order_id),
                    provider TEXT NOT NULL, payout_ref TEXT NOT NULL, currency TEXT NOT NULL,
                    gross_minor INTEGER NOT NULL, fee_minor INTEGER NOT NULL, net_minor INTEGER NOT NULL,
                    evidence_ref TEXT NOT NULL, reconciled_at TEXT NOT NULL,
                    UNIQUE(provider,payout_ref,order_id)
                );
                CREATE TABLE IF NOT EXISTS commercial_fulfillment_intents(
                    intent_id TEXT PRIMARY KEY, order_id TEXT NOT NULL UNIQUE REFERENCES commercial_orders(order_id),
                    offer_id TEXT NOT NULL, fulfillment_type TEXT NOT NULL, fulfillment_ref TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('PENDING_OWNER_APPROVED_ADAPTER','FULFILLED','FAILED')),
                    evidence_ref TEXT, created_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS commercial_orders_no_delete
                BEFORE DELETE ON commercial_orders BEGIN SELECT RAISE(ABORT,'orders are retained append-only'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_payment_events_no_update
                BEFORE UPDATE ON commercial_payment_events BEGIN SELECT RAISE(ABORT,'payment events are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_payment_events_no_delete
                BEFORE DELETE ON commercial_payment_events BEGIN SELECT RAISE(ABORT,'payment events are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_settlements_no_update
                BEFORE UPDATE ON commercial_settlements BEGIN SELECT RAISE(ABORT,'settlements are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_settlements_no_delete
                BEFORE DELETE ON commercial_settlements BEGIN SELECT RAISE(ABORT,'settlements are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_fulfillment_no_update
                BEFORE UPDATE ON commercial_fulfillment_intents BEGIN SELECT RAISE(ABORT,'fulfillment intents are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_fulfillment_no_delete
                BEFORE DELETE ON commercial_fulfillment_intents BEGIN SELECT RAISE(ABORT,'fulfillment intents are immutable'); END;
            """)
            columns = {row[1] for row in db.execute("PRAGMA table_info(commercial_orders)")}
            if "quote_id" not in columns:
                db.execute("ALTER TABLE commercial_orders ADD COLUMN quote_id TEXT")
            db.execute("""CREATE TRIGGER IF NOT EXISTS commercial_orders_terms_immutable
                BEFORE UPDATE ON commercial_orders
                WHEN OLD.order_id IS NOT NEW.order_id
                  OR OLD.offer_id IS NOT NEW.offer_id
                  OR OLD.offer_revision IS NOT NEW.offer_revision
                  OR OLD.asset_id IS NOT NEW.asset_id
                  OR OLD.version_id IS NOT NEW.version_id
                  OR OLD.provider IS NOT NEW.provider
                  OR OLD.provider_order_ref IS NOT NEW.provider_order_ref
                  OR OLD.buyer_ref_hash IS NOT NEW.buyer_ref_hash
                  OR OLD.currency IS NOT NEW.currency
                  OR OLD.amount_minor IS NOT NEW.amount_minor
                  OR OLD.created_at IS NOT NEW.created_at
                  OR OLD.quote_id IS NOT NEW.quote_id
                BEGIN SELECT RAISE(ABORT,'commercial order terms and quote binding are immutable'); END""")

    def _owner(self, owner_token: str, *, _connection: sqlite3.Connection) -> str:
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise OrderServiceUnavailable("Commercial-order Owner authorization requires the consuming transaction")
        if self.owner_sessions is None:
            raise OrderServiceUnavailable("Authenticated FGT Owner authority is not configured")
        if not isinstance(owner_token, str) or not owner_token:
            raise OrderAuthorizationDenied("A valid FGT Owner session is required")
        try:
            identity = self.owner_sessions.verify(owner_token,_connection=_connection)
        except Exception as exc:
            raise OrderAuthorizationDenied("A valid FGT Owner session is required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id or self.owner_id != "FGT":
            raise OrderAuthorizationDenied("Only constitutional Owner FGT may manage commercial orders")
        return identity.owner_id

    @staticmethod
    def _timestamp(value: Any, field: str) -> str:
        if not isinstance(value, str):
            raise OrderIntegrityError(f"{field} must be an ISO-8601 timestamp")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise OrderIntegrityError(f"{field} must be an ISO-8601 timestamp") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise OrderIntegrityError(f"{field} must include a timezone offset")
        return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")

    def list_orders(self, *, owner_token: str, limit: int = 50) -> list[dict[str, Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise OrderIntegrityError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            db.row_factory=sqlite3.Row
            rows=db.execute("""SELECT order_id,offer_id,offer_revision,asset_id,version_id,
                provider,currency,amount_minor,status,created_at,updated_at,quote_id
                FROM commercial_orders ORDER BY created_at DESC LIMIT ?""",(limit,)).fetchall()
        return [dict(row) for row in rows]

    def list_quotes(self, *, owner_token: str, limit: int = 50) -> list[dict[str, Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise OrderIntegrityError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            db.row_factory=sqlite3.Row
            rows=db.execute("""SELECT quote_id,offer_id,offer_revision,currency,amount_minor,
                expires_at,source_evidence_ref,source_sha256,created_by,created_at
                FROM commercial_quotes ORDER BY created_at DESC LIMIT ?""",(limit,)).fetchall()
            result=[]
            for row in rows:
                events=db.execute("SELECT event_type,evidence_ref,occurred_at FROM commercial_quote_events WHERE quote_id=? ORDER BY occurred_at",
                    (row["quote_id"],)).fetchall()
                result.append(dict(row)|{"events":[dict(event) for event in events],
                    "buyer_identity":"PSEUDONYMOUS_REFERENCE_NOT_EXPOSED"})
        return result

    def create_quote(self, *, owner_token: str, offer_id: str, buyer_ref_hash: str,
                     source_evidence_ref: str, source_sha256: str,
                     expires_at: str) -> dict[str, Any]:
        if not isinstance(offer_id, str) or not offer_id.strip():
            raise OrderIntegrityError("An approved offer is required")
        if not isinstance(buyer_ref_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", buyer_ref_hash):
            raise OrderIntegrityError("Buyer reference must be a SHA-256 pseudonym")
        if not isinstance(source_evidence_ref, str) or not source_evidence_ref.strip() or len(source_evidence_ref) > 512:
            raise OrderIntegrityError("Quote source evidence reference is required")
        if not isinstance(source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", source_sha256):
            raise OrderIntegrityError("Quote source evidence requires a lowercase SHA-256 digest")
        expiry = self._timestamp(expires_at, "expires_at")
        now = datetime.now(timezone.utc)
        if datetime.fromisoformat(expiry) <= now:
            raise OrderIntegrityError("Quote expiry must be in the future")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_token,_connection=db)
            offer = db.execute("""SELECT offer_revision,currency,amount_minor FROM commercial_offers
                WHERE offer_id=?""", (offer_id,)).fetchone()
            approved = db.execute("""SELECT 1 FROM commercial_offer_events WHERE offer_id=?
                AND event_type='OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION'""", (offer_id,)).fetchone()
            if offer is None or approved is None:
                raise OrderIntegrityError("Quote requires an existing Owner-approved immutable offer")
            if (not isinstance(offer[2], int) or isinstance(offer[2], bool)
                    or offer[2] < 0 or offer[2] > (1 << 63) - 1
                    or not isinstance(offer[1], str) or not re.fullmatch(r"[A-Z]{3}", offer[1])):
                raise OrderIntegrityError("Approved offer must have a bounded integer amount and uppercase currency")
            quote_id = "quote-" + uuid.uuid4().hex
            created = _now()
            db.execute("INSERT INTO commercial_quotes VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (quote_id, offer_id, offer[0], buyer_ref_hash, offer[1], offer[2],
                 expiry, source_evidence_ref.strip(), source_sha256, actor, created))
            db.execute("INSERT INTO commercial_quote_events VALUES(?,?,?,?,?,?)",
                ("qe-" + uuid.uuid4().hex, quote_id, "DRAFT_RECORDED",
                 source_evidence_ref.strip(), actor, created))
            append_commercial_event(self.ledger, db,
                event_key=f"commercial:quote:{quote_id}:created", actor_id=actor,
                actor_version="owner-session-authority-contract-v1",
                event_type="COMMERCIAL_QUOTE_CREATED", aggregate_id=quote_id,
                correlation_id=offer_id,
                payload={"quote_id":quote_id,"offer_id":offer_id,"offer_revision":offer[0],
                    "currency":offer[1],"amount_minor":offer[2],"expires_at":expiry,
                    "source_sha256":source_sha256,"status":"DRAFT_NOT_SENT"},
                timestamp_utc=created)
        return {"quote_id": quote_id, "offer_id": offer_id, "buyer_ref_hash": buyer_ref_hash,
                "currency": offer[1], "amount_minor": offer[2], "expires_at": expiry,
                "status": "DRAFT_NOT_SENT", "external_contact_performed": False}

    def approve_quote_not_sent(self, *, owner_token: str, quote_id: str,
                               approval_evidence_ref: str) -> dict[str, Any]:
        if not isinstance(approval_evidence_ref, str) or not approval_evidence_ref.strip() or len(approval_evidence_ref) > 512:
            raise OrderIntegrityError("Owner quote-approval evidence reference is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_token,_connection=db)
            quote = db.execute("SELECT expires_at FROM commercial_quotes WHERE quote_id=?",
                               (quote_id,)).fetchone()
            if quote is None:
                raise OrderIntegrityError("Unknown quote")
            if datetime.fromisoformat(quote[0]) <= datetime.now(timezone.utc):
                raise OrderIntegrityError("Expired quotes cannot be approved")
            events = db.execute("SELECT event_type FROM commercial_quote_events WHERE quote_id=? ORDER BY occurred_at",
                                (quote_id,)).fetchall()
            if not any(row[0] == "OWNER_APPROVED_NOT_SENT" for row in events):
                approved_at = _now()
                db.execute("INSERT INTO commercial_quote_events VALUES(?,?,?,?,?,?)",
                    ("qe-" + uuid.uuid4().hex, quote_id, "OWNER_APPROVED_NOT_SENT",
                     approval_evidence_ref.strip(), actor, approved_at))
                append_commercial_event(self.ledger, db,
                    event_key=f"commercial:quote:{quote_id}:approved", actor_id=actor,
                    actor_version="owner-session-authority-contract-v1",
                    event_type="COMMERCIAL_QUOTE_APPROVED_NOT_SENT", aggregate_id=quote_id,
                    correlation_id=quote_id,
                    payload={"quote_id":quote_id,
                        "approval_evidence_sha256":hashlib.sha256(approval_evidence_ref.strip().encode("utf-8")).hexdigest(),
                        "status":"OWNER_APPROVED_NOT_SENT"},
                    timestamp_utc=approved_at)
        return self.get_quote(owner_token=owner_token, quote_id=quote_id)

    def get_quote(self, *, owner_token: str, quote_id: str) -> dict[str, Any]:
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            db.row_factory = sqlite3.Row
            quote = db.execute("SELECT * FROM commercial_quotes WHERE quote_id=?", (quote_id,)).fetchone()
            events = db.execute("""SELECT event_type,evidence_ref,actor_id,occurred_at
                FROM commercial_quote_events WHERE quote_id=? ORDER BY occurred_at,quote_event_id""",
                (quote_id,)).fetchall()
        if quote is None:
            raise OrderIntegrityError("Unknown quote")
        if datetime.fromisoformat(quote["expires_at"]) <= datetime.now(timezone.utc):
            status = "EXPIRED"
        else:
            status = "OWNER_APPROVED_NOT_SENT" if any(row["event_type"] == "OWNER_APPROVED_NOT_SENT" for row in events) else "DRAFT_NOT_SENT"
        return dict(quote) | {"status": status, "events": [dict(row) for row in events],
                              "external_contact_performed": False}

    def create_order(self, *, owner_token: str, offer_id: str, provider: str,
                     provider_order_ref: str, buyer_ref_hash: str,
                     quote_id: str) -> dict[str, Any]:
        if not isinstance(quote_id, str) or not quote_id.strip():
            raise OrderIntegrityError("Every commercial order must reference an Owner-approved quote")
        if not all(isinstance(x,str) and x.strip() for x in
                   (offer_id,provider,provider_order_ref,buyer_ref_hash)):
            raise OrderIntegrityError("Order references must be non-empty strings")
        if len(buyer_ref_hash) != 64 or any(c not in "0123456789abcdef" for c in buyer_ref_hash):
            raise OrderIntegrityError("Buyer reference must be a SHA-256 hash; raw personal data is not accepted")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token,_connection=db)
            quote = db.execute("""SELECT offer_id,offer_revision,buyer_ref_hash,currency,amount_minor,expires_at
                FROM commercial_quotes WHERE quote_id=?""", (quote_id,)).fetchone()
            approved_quote = db.execute("""SELECT 1 FROM commercial_quote_events
                WHERE quote_id=? AND event_type='OWNER_APPROVED_NOT_SENT'""", (quote_id,)).fetchone()
            if (quote is None or approved_quote is None or quote[0] != offer_id
                    or quote[2] != buyer_ref_hash or datetime.fromisoformat(quote[5]) <= datetime.now(timezone.utc)):
                raise OrderIntegrityError("Order quote must be Owner-approved, unexpired and bound to the same offer and buyer")
            offer = db.execute("""SELECT offer_revision,asset_id,version_id,currency,amount_minor,
                fulfillment_type,fulfillment_ref FROM commercial_offers WHERE offer_id=?""",(offer_id,)).fetchone()
            if not offer:
                raise OrderIntegrityError("Unknown commercial offer")
            approved = db.execute("""SELECT 1 FROM commercial_offer_events WHERE offer_id=?
                AND event_type='OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION'""",(offer_id,)).fetchone()
            if not approved:
                raise OrderIntegrityError("Order requires an Owner-approved commercial offer")
            order_id = "ord-" + uuid.uuid4().hex
            created = _now()
            if quote[1] != offer[0] or quote[3] != offer[3] or quote[4] != offer[4]:
                raise OrderIntegrityError("Order offer revision, currency and amount must match the approved quote")
            db.execute("""INSERT INTO commercial_orders
                (order_id,offer_id,offer_revision,asset_id,version_id,provider,provider_order_ref,
                 buyer_ref_hash,currency,amount_minor,status,created_at,updated_at,quote_id)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (order_id,offer_id,offer[0],offer[1],offer[2],provider,provider_order_ref,
                 buyer_ref_hash,offer[3],offer[4],"PENDING_PAYMENT",created,created,quote_id))
            append_commercial_event(self.ledger, db,
                event_key=f"commercial:order:{order_id}:created", actor_id=actor,
                actor_version="owner-session-authority-contract-v1",
                event_type="COMMERCIAL_ORDER_CREATED", aggregate_id=order_id,
                correlation_id=quote_id,
                payload={"order_id":order_id,"offer_id":offer_id,"quote_id":quote_id,
                    "provider":provider,
                    "provider_order_ref_sha256":hashlib.sha256(provider_order_ref.encode("utf-8")).hexdigest(),
                    "currency":offer[3],"amount_minor":offer[4],"status":"PENDING_PAYMENT"},
                timestamp_utc=created)
        return {"order_id":order_id,"offer_id":offer_id,"quote_id":quote_id,
                "currency":offer[3],"amount_minor":offer[4],"status":"PENDING_PAYMENT"}

    def receive_payment_event(self, *, provider: str, raw_body: bytes, signature: str,
                              headers: dict[str,str]) -> dict[str, Any]:
        if self.payment_verifier is None:
            raise OrderServiceUnavailable("No verified payment-provider adapter is configured")
        if not isinstance(raw_body,bytes) or not raw_body or len(raw_body)>1_000_000:
            raise OrderIntegrityError("Payment event body must be 1 byte to 1 MB")
        verified = self.payment_verifier.verify(provider=provider,raw_body=raw_body,
                                                 signature=signature,headers=headers)
        required={"provider_event_ref","provider_order_ref","event_type","currency","amount_minor"}
        if not isinstance(verified,dict) or not required <= set(verified):
            raise OrderIntegrityError("Verified provider event is missing required canonical fields")
        if (not isinstance(provider, str) or not provider or provider != provider.strip()
                or len(provider) > 128 or any(ord(ch) < 32 or ord(ch) == 127 for ch in provider)):
            raise OrderIntegrityError("Provider identifier must be canonical bounded text")
        text_bounds = {
            "provider_event_ref": 512,
            "provider_order_ref": 512,
            "event_type": 64,
            "currency": 3,
        }
        for key, maximum in text_bounds.items():
            value = verified[key]
            if (not isinstance(value, str) or not value or value != value.strip()
                    or len(value) > maximum or any(ord(ch) < 32 or ord(ch) == 127 for ch in value)):
                raise OrderIntegrityError(f"Verified provider field {key} must be canonical bounded text")
        if not re.fullmatch(r"[A-Z]{3}", verified["currency"]):
            raise OrderIntegrityError("Verified provider currency must be a three-letter uppercase code")
        if verified["event_type"] not in {"PAYMENT_AUTHORIZED","PAYMENT_CAPTURED","PAYMENT_FAILED",
            "PAYMENT_REFUNDED","CHARGEBACK_OPENED","PAYMENT_DISPUTED"}:
            raise OrderIntegrityError("Unsupported payment event type")
        if (not isinstance(verified["amount_minor"],int) or isinstance(verified["amount_minor"],bool)
                or verified["amount_minor"] < 0 or verified["amount_minor"] > (1 << 63) - 1):
            raise OrderIntegrityError("Provider amount must be a bounded non-negative integer")
        canonical_event = {
            "provider_event_ref": verified["provider_event_ref"],
            "provider_order_ref": verified["provider_order_ref"],
            "event_type": verified["event_type"],
            "currency": verified["currency"],
            "amount_minor": verified["amount_minor"],
        }
        digest=hashlib.sha256(raw_body).hexdigest()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            order=db.execute("""SELECT order_id,currency,amount_minor,status FROM commercial_orders
                WHERE provider=? AND provider_order_ref=?""",(provider,canonical_event["provider_order_ref"])).fetchone()
            if not order:
                raise OrderIntegrityError("Payment event does not match a known order")
            if order[1] != canonical_event["currency"] or order[2] != canonical_event["amount_minor"]:
                raise OrderIntegrityError("Provider amount or currency does not match the immutable order")
            event_id="pe-"+uuid.uuid4().hex
            try:
                db.execute("INSERT INTO commercial_payment_events VALUES(?,?,?,?,?,?,?,?)",
                    (event_id,provider,canonical_event["provider_event_ref"],order[0],
                     canonical_event["event_type"],digest,_canonical(canonical_event),_now()))
            except sqlite3.IntegrityError:
                existing=db.execute("""SELECT payload_sha256,order_id,payload_json FROM commercial_payment_events
                    WHERE provider=? AND provider_event_ref=?""",
                    (provider,canonical_event["provider_event_ref"])).fetchone()
                if (existing and existing[0] == digest and existing[1] == order[0]
                        and existing[2] == _canonical(canonical_event)):
                    return {"order_id": order[0], "status": order[3], "duplicate": True}
                raise OrderIntegrityError("Provider event reference replayed with different content, canonical payload or order")
            transitions={
                "PAYMENT_AUTHORIZED":{"PENDING_PAYMENT":"PENDING_PAYMENT"},
                "PAYMENT_CAPTURED":{"PENDING_PAYMENT":"PAID_UNSETTLED"},
                "PAYMENT_FAILED":{"PENDING_PAYMENT":"CANCELLED"},
                "PAYMENT_REFUNDED":{"PAID_UNSETTLED":"REFUNDED","SETTLED":"REFUNDED"},
                "CHARGEBACK_OPENED":{"PAID_UNSETTLED":"CHARGEBACK","SETTLED":"CHARGEBACK"},
                "PAYMENT_DISPUTED":{"PAID_UNSETTLED":"DISPUTED","SETTLED":"DISPUTED"}}
            next_status=transitions[canonical_event["event_type"]].get(order[3])
            if next_status is None:
                raise OrderIntegrityError("Payment event is invalid for the current order state")
            changed_at = _now()
            db.execute("UPDATE commercial_orders SET status=?,updated_at=? WHERE order_id=?",
                       (next_status,changed_at,order[0]))
            provider_event_hash = hashlib.sha256(canonical_event["provider_event_ref"].encode("utf-8")).hexdigest()
            append_commercial_event(self.ledger, db,
                event_key=f"commercial:payment:{hashlib.sha256((provider + ':' + canonical_event['provider_event_ref']).encode('utf-8')).hexdigest()}",
                actor_id=f"provider:{provider}", actor_version="payment-event-verifier-contract-v1",
                event_type="COMMERCIAL_PAYMENT_EVENT_ACCEPTED", aggregate_id=order[0],
                correlation_id=order[0],
                payload={"provider":provider,"provider_event_ref_sha256":provider_event_hash,
                    "provider_order_ref_sha256":hashlib.sha256(canonical_event["provider_order_ref"].encode("utf-8")).hexdigest(),
                    "provider_event_type":canonical_event["event_type"],"currency":canonical_event["currency"],
                    "amount_minor":canonical_event["amount_minor"],"raw_body_sha256":digest,
                    "previous_status":order[3],"next_status":next_status},
                timestamp_utc=changed_at)
        return {"order_id":order[0],"status":next_status,"duplicate":False}

    def reconcile_settlement(self, *, owner_token: str, order_id: str, provider: str,
                             payout_ref: str, currency: str, gross_minor: int,
                             fee_minor: int, net_minor: int, evidence_ref: str) -> dict[str, Any]:
        if not all(isinstance(x,str) and x.strip() for x in
                   (order_id,provider,payout_ref,currency,evidence_ref)):
            raise OrderIntegrityError("Settlement evidence references are required")
        if any(isinstance(x,bool) or not isinstance(x,int) or x<0 for x in
               (gross_minor,fee_minor,net_minor)) or gross_minor-fee_minor!=net_minor:
            raise OrderIntegrityError("Settlement gross minus fee must equal net")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token,_connection=db)
            order=db.execute("SELECT provider,currency,amount_minor,status FROM commercial_orders WHERE order_id=?",
                             (order_id,)).fetchone()
            if not order or order[0] != provider or order[1] != currency:
                raise OrderIntegrityError("Settlement provider and currency must match a known order")
            existing = db.execute("""SELECT settlement_id,currency,gross_minor,fee_minor,net_minor,evidence_ref
                FROM commercial_settlements WHERE provider=? AND payout_ref=? AND order_id=?""",
                (provider, payout_ref, order_id)).fetchone()
            if existing is not None:
                if (existing["currency"] == currency and existing["gross_minor"] == gross_minor
                        and existing["fee_minor"] == fee_minor and existing["net_minor"] == net_minor
                        and existing["evidence_ref"] == evidence_ref):
                    return {"settlement_id": existing["settlement_id"], "order_id": order_id,
                        "gross_minor": gross_minor, "fee_minor": fee_minor, "net_minor": net_minor,
                        "status": "PAYOUT_EVIDENCE_RECORDED_NOT_BANK_VERIFIED",
                        "bank_verified": False, "duplicate": True}
                raise OrderIntegrityError("Provider payout reference replayed with different settlement content")
            if order[3] != "PAID_UNSETTLED":
                raise OrderIntegrityError("Only a captured, unsettled order can record a new settlement")
            if gross_minor!=order[2]:
                raise OrderIntegrityError("Settlement gross must match the captured order amount")
            settlement_id="st-"+uuid.uuid4().hex
            db.execute("INSERT INTO commercial_settlements VALUES(?,?,?,?,?,?,?,?,?,?)",
                (settlement_id,order_id,provider,payout_ref,currency,gross_minor,fee_minor,
                 net_minor,evidence_ref,_now()))
            settled_at = _now()
            db.execute("UPDATE commercial_orders SET status='SETTLED',updated_at=? WHERE order_id=?",
                       (settled_at,order_id))
            append_commercial_event(self.ledger, db,
                event_key=f"commercial:settlement:{settlement_id}:recorded", actor_id=actor,
                actor_version="owner-session-authority-contract-v1",
                event_type="COMMERCIAL_SETTLEMENT_RECORDED", aggregate_id=order_id,
                correlation_id=order_id,
                payload={"settlement_id":settlement_id,"order_id":order_id,"provider":provider,
                    "payout_ref_sha256":hashlib.sha256(payout_ref.encode("utf-8")).hexdigest(),
                    "currency":currency,"gross_minor":gross_minor,"fee_minor":fee_minor,"net_minor":net_minor,
                    "evidence_ref_sha256":hashlib.sha256(evidence_ref.encode("utf-8")).hexdigest(),
                    "status":"PAYOUT_EVIDENCE_RECORDED_NOT_BANK_VERIFIED","bank_verified":False},
                timestamp_utc=settled_at)
        return {"settlement_id":settlement_id,"order_id":order_id,
                "gross_minor":gross_minor,"fee_minor":fee_minor,"net_minor":net_minor,
                "status":"PAYOUT_EVIDENCE_RECORDED_NOT_BANK_VERIFIED",
                "bank_verified":False,"duplicate":False}

    def prepare_fulfillment_intent(self, *, owner_token: str, order_id: str) -> dict[str, Any]:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token,_connection=db)
            order=db.execute("SELECT offer_id,status FROM commercial_orders WHERE order_id=?",
                             (order_id,)).fetchone()
            if not order:
                raise OrderIntegrityError("Fulfillment requires a known order")
            if order[1] == "FULFILLMENT_PENDING":
                existing=db.execute("""SELECT intent_id,offer_id,fulfillment_type,fulfillment_ref,status
                    FROM commercial_fulfillment_intents WHERE order_id=?""",(order_id,)).fetchone()
                if (existing is None or existing[1] != order[0]
                        or existing[4] != "PENDING_OWNER_APPROVED_ADAPTER"):
                    raise OrderIntegrityError("Pending fulfillment state has no recoverable matching intent")
                offer=db.execute("SELECT fulfillment_type,fulfillment_ref FROM commercial_offers WHERE offer_id=?",
                                 (order[0],)).fetchone()
                if offer is None or existing[2] != offer[0] or existing[3] != offer[1]:
                    raise OrderIntegrityError("Pending fulfillment intent no longer matches immutable offer terms")
                return {"intent_id":existing[0],"order_id":order_id,
                        "status":"PENDING_OWNER_APPROVED_ADAPTER_NOT_DELIVERED","duplicate":True}
            if order[1] != "SETTLED":
                raise OrderIntegrityError("Fulfillment requires reconciled settlement")
            offer=db.execute("SELECT fulfillment_type,fulfillment_ref FROM commercial_offers WHERE offer_id=?",
                             (order[0],)).fetchone()
            if offer is None:
                raise OrderIntegrityError("Fulfillment requires an existing immutable offer")
            intent="fi-"+uuid.uuid4().hex
            db.execute("INSERT INTO commercial_fulfillment_intents VALUES(?,?,?,?,?,?,?,?)",
                (intent,order_id,order[0],offer[0],offer[1],"PENDING_OWNER_APPROVED_ADAPTER",None,_now()))
            prepared_at = _now()
            db.execute("UPDATE commercial_orders SET status='FULFILLMENT_PENDING',updated_at=? WHERE order_id=?",
                       (prepared_at,order_id))
            append_commercial_event(self.ledger, db,
                event_key=f"commercial:fulfillment:{intent}:prepared", actor_id=actor,
                actor_version="owner-session-authority-contract-v1",
                event_type="COMMERCIAL_FULFILLMENT_INTENT_PREPARED", aggregate_id=order_id,
                correlation_id=order_id,
                payload={"intent_id":intent,"order_id":order_id,"offer_id":order[0],
                    "fulfillment_type":offer[0],
                    "fulfillment_ref_sha256":hashlib.sha256(offer[1].encode("utf-8")).hexdigest(),
                    "status":"PENDING_OWNER_APPROVED_ADAPTER","delivered":False},
                timestamp_utc=prepared_at)
        return {"intent_id":intent,"order_id":order_id,
                "status":"PENDING_OWNER_APPROVED_ADAPTER_NOT_DELIVERED","duplicate":False}
