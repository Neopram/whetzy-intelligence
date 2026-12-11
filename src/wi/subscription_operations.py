"""Evidence-led subscription lifecycle projection; never charges or cancels at a provider."""
from __future__ import annotations
import hashlib, json, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

class SubscriptionError(ValueError): pass
class SubscriptionUnavailable(RuntimeError): pass
class SubscriptionEventVerifier(Protocol):
    def verify(self, *, provider: str, raw_body: bytes, signature: str,
               headers: dict[str,str]) -> dict[str,Any]: ...

def _now(): return datetime.now(timezone.utc).isoformat(timespec="microseconds")
def _json(v): return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)

def _event_text(value: Any, label: str, limit: int = 256) -> str:
    if (not isinstance(value, str) or not value or value != value.strip()
            or len(value) > limit or any(ord(char) < 32 or ord(char) == 127 for char in value)):
        raise SubscriptionError(f"{label} must be a bounded, canonical text identifier")
    return value


class SubscriptionOperations:
    """Stores recurring entitlement state from verified provider events only."""
    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self,database: str|Path,*,owner_sessions: Any,owner_id: str,event_verifier: SubscriptionEventVerifier|None=None):
        if owner_sessions is None or not isinstance(owner_id,str) or not owner_id.strip(): raise ValueError("Owner session authority and Owner ID are required")
        self.database=str(Path(database).resolve())
        authority_database=getattr(owner_sessions,"database",None)
        if authority_database is None or Path(authority_database).resolve()!=Path(self.database).resolve():
            raise ValueError("SubscriptionOperations and OwnerSessionAuthority must share one canonical SQLite database")
        self.event_verifier=event_verifier; self.owner_sessions=owner_sessions; self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS commercial_subscriptions(
              subscription_id TEXT PRIMARY KEY, order_id TEXT NOT NULL UNIQUE,
              provider TEXT NOT NULL, provider_subscription_ref TEXT NOT NULL,
              offer_id TEXT NOT NULL, currency TEXT NOT NULL, amount_minor INTEGER NOT NULL,
              interval TEXT NOT NULL CHECK(interval IN ('MONTHLY','ANNUAL')),
              status TEXT NOT NULL CHECK(status IN ('PENDING_PROVIDER','ACTIVE','PAST_DUE','CANCEL_AT_PERIOD_END','CANCELED','SUSPENDED')),
              current_period_end TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
              UNIQUE(provider,provider_subscription_ref));
            CREATE TABLE IF NOT EXISTS subscription_events(
              event_id TEXT PRIMARY KEY, provider TEXT NOT NULL, provider_event_ref TEXT NOT NULL,
              subscription_id TEXT NOT NULL REFERENCES commercial_subscriptions(subscription_id),
              event_type TEXT NOT NULL, payload_sha256 TEXT NOT NULL, payload_json TEXT NOT NULL,
              received_at TEXT NOT NULL, UNIQUE(provider,provider_event_ref));
            CREATE TRIGGER IF NOT EXISTS subscription_events_no_update BEFORE UPDATE ON subscription_events
              BEGIN SELECT RAISE(ABORT,'subscription events are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS subscription_events_no_delete BEFORE DELETE ON subscription_events
              BEGIN SELECT RAISE(ABORT,'subscription events are immutable'); END;
            CREATE TABLE IF NOT EXISTS subscription_owner_decisions(
              decision_id TEXT PRIMARY KEY,
              subscription_id TEXT NOT NULL REFERENCES commercial_subscriptions(subscription_id),
              owner_id TEXT NOT NULL,
              decision_type TEXT NOT NULL CHECK(decision_type IN ('CANCEL_AT_PERIOD_END_REQUESTED')),
              evidence_ref TEXT NOT NULL,
              payload_sha256 TEXT NOT NULL,
              created_at TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_subscription_owner_decisions
              ON subscription_owner_decisions(subscription_id,created_at);
            CREATE TRIGGER IF NOT EXISTS subscription_owner_decisions_no_update
              BEFORE UPDATE ON subscription_owner_decisions
              BEGIN SELECT RAISE(ABORT,'subscription owner decisions are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS subscription_owner_decisions_no_delete
              BEFORE DELETE ON subscription_owner_decisions
              BEGIN SELECT RAISE(ABORT,'subscription owner decisions are immutable'); END;
            """)
    def _owner(self,token,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Subscription Owner authorization requires the consuming transaction")
        identity=self.owner_sessions.verify(token,_connection=_connection)
        if getattr(identity,"owner_id",None)!=self.owner_id:
            raise PermissionError("Only the configured Owner may register or cancel subscriptions")
        return identity
    def register_from_settled_order(self,*,owner_session:str,order_id:str,provider_subscription_ref:str,current_period_end:str)->dict[str,Any]:
        if not all(isinstance(x,str) and x.strip() for x in (order_id,provider_subscription_ref,current_period_end)):
            raise SubscriptionError("Order, provider subscription and period-end references are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            row=db.execute("""SELECT o.provider,o.offer_id,o.currency,o.amount_minor,c.billing_interval
                FROM commercial_orders o JOIN commercial_offers c ON c.offer_id=o.offer_id
                WHERE o.order_id=? AND o.status IN ('SETTLED','FULFILLMENT_PENDING','FULFILLED')""",(order_id,)).fetchone()
            if not row: raise SubscriptionError("Subscription requires a settled order")
            if row[4] not in ("MONTHLY","ANNUAL"): raise SubscriptionError("Offer is not recurring")
            sid="sub-"+uuid.uuid4().hex; now=_now()
            db.execute("INSERT INTO commercial_subscriptions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
              (sid,order_id,row[0],provider_subscription_ref,row[1],row[2],row[3],row[4],
               "PENDING_PROVIDER",current_period_end,now,now))
        return {"subscription_id":sid,"status":"PENDING_PROVIDER","billing_interval":row[4]}
    def receive_event(self,*,provider:str,raw_body:bytes,signature:str,headers:dict[str,str])->dict[str,Any]:
        if self.event_verifier is None: raise SubscriptionUnavailable("No verified subscription provider adapter is configured")
        if not isinstance(raw_body,bytes) or not raw_body or len(raw_body)>1_000_000: raise SubscriptionError("Event body must be 1 byte to 1 MB")
        provider = _event_text(provider, "Provider", 128)
        event=self.event_verifier.verify(provider=provider,raw_body=raw_body,signature=signature,headers=headers)
        required={"provider_event_ref","provider_subscription_ref","event_type","currency","amount_minor"}
        if not isinstance(event,dict) or not required<=set(event): raise SubscriptionError("Verified event is missing canonical fields")
        provider_event_ref = _event_text(event["provider_event_ref"], "Provider event reference")
        provider_subscription_ref = _event_text(event["provider_subscription_ref"], "Provider subscription reference")
        event_type = _event_text(event["event_type"], "Subscription event type", 64)
        if event_type not in {"SUBSCRIPTION_ACTIVATED","RENEWAL_PAID","PAYMENT_FAILED","CANCEL_SCHEDULED","SUBSCRIPTION_CANCELED","SUBSCRIPTION_SUSPENDED"}:
            raise SubscriptionError("Unsupported subscription event")
        currency = event["currency"]
        if (not isinstance(currency, str) or len(currency) != 3
                or any(char < "A" or char > "Z" for char in currency)):
            raise SubscriptionError("Event currency must be a three-letter uppercase code")
        amount = event["amount_minor"]
        if (not isinstance(amount, int) or isinstance(amount, bool)
                or amount < 0 or amount > (1 << 63) - 1):
            raise SubscriptionError("Invalid amount")
        # Provider payloads may contain customer PII, credentials or opaque fields.
        # Only the five fields used by the subscription state machine are persisted;
        # the complete raw body is represented by its SHA-256 digest only.
        canonical_event = {
            "provider_event_ref": provider_event_ref,
            "provider_subscription_ref": provider_subscription_ref,
            "event_type": event_type,
            "currency": currency,
            "amount_minor": amount,
        }
        digest=hashlib.sha256(raw_body).hexdigest()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("""SELECT subscription_id,status,currency,amount_minor FROM commercial_subscriptions
                WHERE provider=? AND provider_subscription_ref=?""",(provider,provider_subscription_ref)).fetchone()
            if not row: raise SubscriptionError("Unknown provider subscription")
            if row[2]!=currency or row[3]!=amount: raise SubscriptionError("Event amount/currency mismatch")
            try:
                db.execute("INSERT INTO subscription_events VALUES(?,?,?,?,?,?,?,?)",
                  ("se-"+uuid.uuid4().hex,provider,event["provider_event_ref"],row[0],event["event_type"],digest,_json(event),_now()))
            except sqlite3.IntegrityError:
                old=db.execute("SELECT payload_sha256 FROM subscription_events WHERE provider=? AND provider_event_ref=?",
                               (provider,event["provider_event_ref"])).fetchone()
                if old and old[0]==digest: return {"subscription_id":row[0],"status":row[1],"duplicate":True}
                raise SubscriptionError("Provider event replayed with different content")
            transitions={
              "SUBSCRIPTION_ACTIVATED":{"PENDING_PROVIDER":"ACTIVE","PAST_DUE":"ACTIVE"},
              "RENEWAL_PAID":{"ACTIVE":"ACTIVE","PAST_DUE":"ACTIVE","CANCEL_AT_PERIOD_END":"CANCEL_AT_PERIOD_END"},
              "PAYMENT_FAILED":{"ACTIVE":"PAST_DUE","CANCEL_AT_PERIOD_END":"PAST_DUE"},
              "CANCEL_SCHEDULED":{"ACTIVE":"CANCEL_AT_PERIOD_END","PAST_DUE":"CANCEL_AT_PERIOD_END"},
              "SUBSCRIPTION_CANCELED":{"ACTIVE":"CANCELED","PAST_DUE":"CANCELED","CANCEL_AT_PERIOD_END":"CANCELED"},
              "SUBSCRIPTION_SUSPENDED":{"ACTIVE":"SUSPENDED","PAST_DUE":"SUSPENDED"}}
            new=transitions[event_type].get(row[1])
            if new is None: raise SubscriptionError("Invalid subscription state transition")
            db.execute("UPDATE commercial_subscriptions SET status=?,updated_at=? WHERE subscription_id=?",(new,_now(),row[0]))
        return {"subscription_id":row[0],"status":new,"duplicate":False}
    def verify_owner_decisions(self) -> dict[str, Any]:
        """Recompute every immutable Owner decision digest; report the first corrupt row."""
        checked = 0
        with self._connect() as db:
            rows = db.execute("""SELECT decision_id,subscription_id,owner_id,decision_type,
                evidence_ref,payload_sha256 FROM subscription_owner_decisions
                ORDER BY created_at,decision_id""").fetchall()
            for row in rows:
                decision_id, subscription_id, owner_id, decision_type, evidence_ref, stored = row
                if (not all(isinstance(value, str) and value.strip()
                            for value in (decision_id, subscription_id, owner_id,
                                          decision_type, evidence_ref, stored))
                        or decision_type != "CANCEL_AT_PERIOD_END_REQUESTED"
                        or len(stored) != 64):
                    return {"valid": False, "checked": checked,
                            "first_invalid_decision_id": decision_id}
                payload = {"subscription_id": subscription_id, "owner_id": owner_id,
                           "decision_type": decision_type, "evidence_ref": evidence_ref}
                expected = hashlib.sha256(_json(payload).encode("utf-8")).hexdigest()
                if expected != stored:
                    return {"valid": False, "checked": checked,
                            "first_invalid_decision_id": decision_id}
                checked += 1
        return {"valid": True, "checked": checked, "first_invalid_decision_id": None}

    def request_cancellation(self,*,owner_session:str,subscription_id:str,owner_decision_ref:str)->dict[str,Any]:
        """Records a cancellation request only; provider-side cancellation is not invoked."""
        if not isinstance(owner_decision_ref,str) or not owner_decision_ref.strip() or len(owner_decision_ref)>1000:
            raise SubscriptionError("Owner decision evidence must be a non-empty reference of at most 1000 characters")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            identity=self._owner(owner_session,_connection=db)
            row=db.execute("SELECT status FROM commercial_subscriptions WHERE subscription_id=?",(subscription_id,)).fetchone()
            if not row or row[0] not in ("ACTIVE","PAST_DUE"): raise SubscriptionError("Subscription is not cancellable in its current state")
            db.execute("UPDATE commercial_subscriptions SET status='CANCEL_AT_PERIOD_END',updated_at=? WHERE subscription_id=?",
                       (_now(),subscription_id))
            decision_id="sd-"+uuid.uuid4().hex
            decision_payload={"subscription_id":subscription_id,"owner_id":identity.owner_id,
              "decision_type":"CANCEL_AT_PERIOD_END_REQUESTED","evidence_ref":owner_decision_ref}
            db.execute("INSERT INTO subscription_owner_decisions VALUES(?,?,?,?,?,?,?)",
              (decision_id,subscription_id,identity.owner_id,"CANCEL_AT_PERIOD_END_REQUESTED",
               owner_decision_ref,hashlib.sha256(_json(decision_payload).encode("utf-8")).hexdigest(),_now()))
        return {"subscription_id":subscription_id,"status":"CANCEL_AT_PERIOD_END_REQUEST_RECORDED_NOT_SENT",
          "decision_id":decision_id,"evidence_ref":owner_decision_ref}
