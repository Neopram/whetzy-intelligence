"""Owner-controlled, release-bound commercial offer catalogue; no channel or payment actions."""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class CommercialCatalogError(ValueError):
    pass


PRODUCT_TYPES = {"SOFTWARE", "SAAS", "COURSE", "LICENSE", "API", "PLUGIN", "DATASET", "REPORT"}
BILLING_INTERVALS = {"ONE_TIME", "MONTHLY", "ANNUAL", "USAGE", "SEAT", "ENTERPRISE", "BUNDLE"}
PRICING_MODELS = {"FIXED", "SUBSCRIPTION", "USAGE_BASED", "SEAT_BASED", "ENTERPRISE_LICENSE", "BUNDLE", "API_METERED"}
FULFILLMENT_TYPES = {"DOWNLOAD", "LICENSE_KEY", "API_ENTITLEMENT", "COURSE_ACCESS", "REPORT_ACCESS"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


class CommercialCatalogService:
    """Append-only offers bound to Founder-approved, unrevised product versions."""

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, *, owner_sessions: Any, owner_id: str):
        if owner_sessions is None or not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("Owner session authority and owner ID are required")
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("CommercialCatalogService requires a file-backed SQLite database")
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS commercial_offers(
                    offer_id TEXT PRIMARY KEY, offer_revision INTEGER NOT NULL,
                    previous_offer_id TEXT, asset_id TEXT NOT NULL, version_id TEXT NOT NULL,
                    release_approval_id TEXT NOT NULL, product_type TEXT NOT NULL,
                    title TEXT NOT NULL, description TEXT NOT NULL, currency TEXT NOT NULL,
                    amount_minor INTEGER NOT NULL, billing_interval TEXT NOT NULL,
                    fulfillment_type TEXT NOT NULL, fulfillment_ref TEXT NOT NULL,
                    terms_ref TEXT NOT NULL, support_policy_ref TEXT NOT NULL,
                    owner_id TEXT NOT NULL, created_at TEXT NOT NULL,
                    UNIQUE(asset_id,version_id,offer_revision)
                );
                CREATE TABLE IF NOT EXISTS commercial_offer_events(
                    event_id TEXT PRIMARY KEY, offer_id TEXT NOT NULL REFERENCES commercial_offers(offer_id),
                    event_type TEXT NOT NULL, actor_id TEXT NOT NULL, evidence_ref TEXT NOT NULL,
                    payload_json TEXT NOT NULL, occurred_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commercial_offer_pricing(
                    offer_id TEXT PRIMARY KEY REFERENCES commercial_offers(offer_id),
                    pricing_model TEXT NOT NULL,
                    pricing_details_json TEXT NOT NULL,
                    territory_codes_json TEXT NOT NULL,
                    entitlement_ref TEXT NOT NULL,
                    tax_treatment TEXT NOT NULL DEFAULT 'UNASSESSED',
                    fee_treatment TEXT NOT NULL DEFAULT 'UNASSESSED',
                    created_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS commercial_offer_pricing_no_update
                BEFORE UPDATE ON commercial_offer_pricing BEGIN SELECT RAISE(ABORT,'offer pricing is immutable; create a new offer revision'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_offer_pricing_no_delete
                BEFORE DELETE ON commercial_offer_pricing BEGIN SELECT RAISE(ABORT,'offer pricing is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_offers_no_update
                BEFORE UPDATE ON commercial_offers BEGIN SELECT RAISE(ABORT,'commercial offers are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_offers_no_delete
                BEFORE DELETE ON commercial_offers BEGIN SELECT RAISE(ABORT,'commercial offers are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_offer_events_no_update
                BEFORE UPDATE ON commercial_offer_events BEGIN SELECT RAISE(ABORT,'offer events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_offer_events_no_delete
                BEFORE DELETE ON commercial_offer_events BEGIN SELECT RAISE(ABORT,'offer events are append-only'); END;
            """)

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None):
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the configured authenticated Owner may manage offers")
        return identity

    def create_offer(self, *, owner_session: str, version_id: str, product_type: str,
                     title: str, description: str, currency: str, amount_minor: int,
                     billing_interval: str, fulfillment_type: str, fulfillment_ref: str,
                     terms_ref: str, support_policy_ref: str,
                     previous_offer_id: str | None = None,
                     pricing_model: str = "FIXED",
                     pricing_details: dict[str, Any] | None = None,
                     territory_codes: list[str] | None = None,
                     entitlement_ref: str | None = None) -> dict[str, Any]:
        identity = self._owner(owner_session)
        if product_type not in PRODUCT_TYPES or billing_interval not in BILLING_INTERVALS or fulfillment_type not in FULFILLMENT_TYPES:
            raise CommercialCatalogError("Unsupported product, billing or fulfillment type")
        if pricing_model not in PRICING_MODELS:
            raise CommercialCatalogError("Unsupported pricing model")
        required_interval = {"FIXED":"ONE_TIME","SUBSCRIPTION":None,"USAGE_BASED":"USAGE",
            "SEAT_BASED":"SEAT","ENTERPRISE_LICENSE":"ENTERPRISE","BUNDLE":"BUNDLE",
            "API_METERED":"USAGE"}[pricing_model]
        if (pricing_model == "SUBSCRIPTION" and billing_interval not in {"MONTHLY","ANNUAL"}) or (required_interval is not None and billing_interval != required_interval):
            raise CommercialCatalogError("Billing interval does not match pricing model")
        details = {} if pricing_details is None else pricing_details
        if not isinstance(details,dict):
            raise CommercialCatalogError("pricing_details must be an object")
        allowed = {
            "FIXED":set(), "SUBSCRIPTION":{"included_units","trial_days"},
            "USAGE_BASED":{"unit","unit_amount_minor","included_units","cap_minor"},
            "SEAT_BASED":{"unit_amount_minor","minimum_seats","maximum_seats"},
            "ENTERPRISE_LICENSE":{"contract_term_months","minimum_commitment_minor","quote_required"},
            "BUNDLE":{"components"},
            "API_METERED":{"unit","unit_amount_minor","included_units","cap_minor"}
        }[pricing_model]
        required = {
            "FIXED":set(), "SUBSCRIPTION":set(),
            "USAGE_BASED":{"unit","unit_amount_minor"},
            "SEAT_BASED":{"unit_amount_minor","minimum_seats"},
            "ENTERPRISE_LICENSE":{"contract_term_months","minimum_commitment_minor","quote_required"},
            "BUNDLE":{"components"}, "API_METERED":{"unit","unit_amount_minor"}
        }[pricing_model]
        if set(details)-allowed or not required.issubset(details):
            raise CommercialCatalogError("Pricing details are unsupported or incomplete")
        for key,value in details.items():
            if key in {"unit"} and (not isinstance(value,str) or not value.strip() or len(value)>80):
                raise CommercialCatalogError("Pricing unit must be a bounded non-empty string")
            if key in {"unit_amount_minor","included_units","cap_minor","minimum_seats","maximum_seats","trial_days","contract_term_months","minimum_commitment_minor"} and (isinstance(value,bool) or not isinstance(value,int) or value<0):
                raise CommercialCatalogError(key+" must be a non-negative integer")
        if "unit_amount_minor" in details and details["unit_amount_minor"] == 0:
            raise CommercialCatalogError("unit_amount_minor must be positive")
        if "minimum_seats" in details and details["minimum_seats"] < 1:
            raise CommercialCatalogError("minimum_seats must be positive")
        if "maximum_seats" in details and details["maximum_seats"] < details.get("minimum_seats",1):
            raise CommercialCatalogError("maximum_seats cannot be below minimum_seats")
        if "quote_required" in details and not isinstance(details["quote_required"],bool):
            raise CommercialCatalogError("quote_required must be boolean")
        if "components" in details:
            components=details["components"]
            if not isinstance(components,list) or not 1<=len(components)<=20 or any(not isinstance(x,str) or not x.strip() or len(x)>200 for x in components) or len(set(components))!=len(components):
                raise CommercialCatalogError("Bundle components must be 1-20 unique bounded references")
        territories=[] if territory_codes is None else territory_codes
        if not isinstance(territories,list) or len(territories)>100 or any(not isinstance(x,str) or len(x)!=2 or not x.isalpha() or x.upper()!=x for x in territories) or len(set(territories))!=len(territories):
            raise CommercialCatalogError("Territories must be unique uppercase two-letter codes")
        if entitlement_ref is None:
            entitlement_ref=fulfillment_ref
        if not isinstance(entitlement_ref,str) or not entitlement_ref.strip() or len(entitlement_ref)>4000:
            raise CommercialCatalogError("entitlement_ref must be a bounded non-empty reference")
        if not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha() or currency.upper() != currency:
            raise CommercialCatalogError("Currency must be an uppercase ISO-style three-letter code")
        if isinstance(amount_minor, bool) or not isinstance(amount_minor, int) or amount_minor <= 0:
            raise CommercialCatalogError("Price must be a positive integer in minor currency units")
        fields = {"title":title,"description":description,"fulfillment_ref":fulfillment_ref,
                  "terms_ref":terms_ref,"support_policy_ref":support_policy_ref}
        for key,value in fields.items():
            if not isinstance(value,str) or not value.strip() or len(value)>4000:
                raise CommercialCatalogError(f"{key} must be a non-empty bounded string")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_identity = self._owner(owner_session, _connection=db)
            if transaction_identity.nonce != identity.nonce:
                raise PermissionError("Owner session changed or was revoked before offer creation commit")
            identity = transaction_identity
            approval = db.execute("""SELECT asset_id,version_id,approval_id FROM owner_release_approvals
                WHERE version_id=? AND owner_id=? AND status='OWNER_RELEASE_APPROVED_NOT_PUBLISHED'""",
                (version_id,self.owner_id)).fetchone()
            if not approval:
                raise CommercialCatalogError("Offer requires a Founder-approved release readiness record")
            previous = None
            revision = 1
            if previous_offer_id:
                previous = db.execute("SELECT asset_id,version_id,offer_revision FROM commercial_offers WHERE offer_id=?",
                                      (previous_offer_id,)).fetchone()
                if not previous or previous[0] != approval[0]:
                    raise CommercialCatalogError("Offer revision must descend from an offer for the same asset")
                revision = previous[2] + 1
            offer_id = "of-" + uuid.uuid4().hex
            created = _now()
            db.execute("""INSERT INTO commercial_offers VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (offer_id,revision,previous_offer_id,approval[0],version_id,approval[2],product_type,
                 title.strip(),description.strip(),currency,amount_minor,billing_interval,
                 fulfillment_type,fulfillment_ref.strip(),terms_ref.strip(),support_policy_ref.strip(),
                 identity.owner_id,created))
            db.execute("""INSERT INTO commercial_offer_pricing
                (offer_id,pricing_model,pricing_details_json,territory_codes_json,
                 entitlement_ref,tax_treatment,fee_treatment,created_at)
                VALUES(?,?,?,?,?,'UNASSESSED','UNASSESSED',?)""",
                (offer_id,pricing_model,_json(details),_json(territories),entitlement_ref.strip(),created))
            payload = {"offer_id":offer_id,"offer_revision":revision,"version_id":version_id,
                       "release_approval_id":approval[2],"product_type":product_type,
                       "currency":currency,"amount_minor":amount_minor,
                       "billing_interval":billing_interval,"pricing_model":pricing_model,
                       "pricing_details":details,"territory_codes":territories,
                       "entitlement_ref":entitlement_ref.strip(),
                       "tax_treatment":"UNASSESSED","fee_treatment":"UNASSESSED","status":"DRAFT"}
            db.execute("INSERT INTO commercial_offer_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),offer_id,"OFFER_CREATED",identity.owner_id,
                 approval[2],_json(payload),created))
        return payload

    def approve_for_channel_configuration(self, *, owner_session: str, offer_id: str,
                                          approval_evidence_ref: str) -> dict[str, Any]:
        identity = self._owner(owner_session)
        if not isinstance(approval_evidence_ref,str) or not approval_evidence_ref.strip():
            raise CommercialCatalogError("Explicit Owner offer approval evidence is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_identity = self._owner(owner_session, _connection=db)
            if transaction_identity.nonce != identity.nonce:
                raise PermissionError("Owner session changed or was revoked before offer approval commit")
            identity = transaction_identity
            offer = db.execute("SELECT offer_id,version_id,release_approval_id FROM commercial_offers WHERE offer_id=? AND owner_id=?",
                               (offer_id,self.owner_id)).fetchone()
            if not offer:
                raise CommercialCatalogError("Unknown commercial offer")
            events = db.execute("SELECT event_type FROM commercial_offer_events WHERE offer_id=?",
                                (offer_id,)).fetchall()
            if any(row[0] == "OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION" for row in events):
                raise CommercialCatalogError("Offer has already received its immutable approval")
            payload = {"offer_id":offer_id,"version_id":offer[1],
                       "release_approval_id":offer[2],
                       "status":"APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED"}
            db.execute("INSERT INTO commercial_offer_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),offer_id,"OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION",
                 identity.owner_id,approval_evidence_ref.strip(),_json(payload),_now()))
        return payload

    def list_offers(self, *, owner_session: str, limit: int = 50) -> list[dict[str, Any]]:
        self._owner(owner_session)
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise CommercialCatalogError("limit must be between 1 and 200")
        with self._connect() as db:
            db.row_factory=sqlite3.Row
            rows=db.execute("SELECT offer_id FROM commercial_offers WHERE owner_id=? ORDER BY created_at DESC LIMIT ?",
                (self.owner_id,limit)).fetchall()
        return [self.get_offer(owner_session=owner_session,offer_id=row["offer_id"]) for row in rows]

    def get_offer(self, *, owner_session: str, offer_id: str) -> dict[str, Any]:
        self._owner(owner_session)
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            offer = db.execute("SELECT * FROM commercial_offers WHERE offer_id=? AND owner_id=?",
                               (offer_id,self.owner_id)).fetchone()
            if not offer:
                raise CommercialCatalogError("Unknown commercial offer")
            events = db.execute("SELECT event_type,evidence_ref,payload_json,occurred_at FROM commercial_offer_events WHERE offer_id=? ORDER BY occurred_at",
                                (offer_id,)).fetchall()
            pricing = db.execute("SELECT pricing_model,pricing_details_json,territory_codes_json,entitlement_ref,tax_treatment,fee_treatment FROM commercial_offer_pricing WHERE offer_id=?",
                                 (offer_id,)).fetchone()
        result = dict(offer)
        if pricing:
            result.update({"pricing_model":pricing[0],"pricing_details":json.loads(pricing[1]),
                "territory_codes":json.loads(pricing[2]),"entitlement_ref":pricing[3],
                "tax_treatment":pricing[4],"fee_treatment":pricing[5]})
        else:
            result.update({"pricing_model":"LEGACY_UNCLASSIFIED","pricing_details":{},
                "territory_codes":[],"tax_treatment":"UNASSESSED","fee_treatment":"UNASSESSED"})
        result["events"] = [{"event_type":row["event_type"],"evidence_ref":row["evidence_ref"],
                             "payload":json.loads(row["payload_json"]),"occurred_at":row["occurred_at"]}
                            for row in events]
        result["status"] = ("APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED"
                            if any(row["event_type"]=="OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION" for row in events)
                            else "DRAFT")
        return result
