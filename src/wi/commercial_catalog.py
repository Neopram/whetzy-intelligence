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
BILLING_INTERVALS = {"ONE_TIME", "MONTHLY", "ANNUAL"}
FULFILLMENT_TYPES = {"DOWNLOAD", "LICENSE_KEY", "API_ENTITLEMENT", "COURSE_ACCESS", "REPORT_ACCESS"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


class CommercialCatalogService:
    """Append-only offers bound to Founder-approved, unrevised product versions."""

    def __init__(self, database: str | Path, *, owner_sessions: Any, owner_id: str):
        if owner_sessions is None or not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("Owner session authority and owner ID are required")
        self.database = str(database)
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.executescript("""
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
                CREATE TRIGGER IF NOT EXISTS commercial_offers_no_update
                BEFORE UPDATE ON commercial_offers BEGIN SELECT RAISE(ABORT,'commercial offers are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_offers_no_delete
                BEFORE DELETE ON commercial_offers BEGIN SELECT RAISE(ABORT,'commercial offers are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_offer_events_no_update
                BEFORE UPDATE ON commercial_offer_events BEGIN SELECT RAISE(ABORT,'offer events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS commercial_offer_events_no_delete
                BEFORE DELETE ON commercial_offer_events BEGIN SELECT RAISE(ABORT,'offer events are append-only'); END;
            """)

    def _owner(self, token: str):
        identity = self.owner_sessions.verify(token)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the configured authenticated Owner may manage offers")
        return identity

    def create_offer(self, *, owner_session: str, version_id: str, product_type: str,
                     title: str, description: str, currency: str, amount_minor: int,
                     billing_interval: str, fulfillment_type: str, fulfillment_ref: str,
                     terms_ref: str, support_policy_ref: str,
                     previous_offer_id: str | None = None) -> dict[str, Any]:
        self._owner(owner_session)
        if product_type not in PRODUCT_TYPES or billing_interval not in BILLING_INTERVALS or fulfillment_type not in FULFILLMENT_TYPES:
            raise CommercialCatalogError("Unsupported product, billing or fulfillment type")
        if not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha() or currency.upper() != currency:
            raise CommercialCatalogError("Currency must be an uppercase ISO-style three-letter code")
        if isinstance(amount_minor, bool) or not isinstance(amount_minor, int) or amount_minor <= 0:
            raise CommercialCatalogError("Price must be a positive integer in minor currency units")
        fields = {"title":title,"description":description,"fulfillment_ref":fulfillment_ref,
                  "terms_ref":terms_ref,"support_policy_ref":support_policy_ref}
        for key,value in fields.items():
            if not isinstance(value,str) or not value.strip() or len(value)>4000:
                raise CommercialCatalogError(f"{key} must be a non-empty bounded string")
        with sqlite3.connect(self.database) as db:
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
            db.execute("""INSERT INTO commercial_offers VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (offer_id,revision,previous_offer_id,approval[0],version_id,approval[2],product_type,
                 title.strip(),description.strip(),currency,amount_minor,billing_interval,
                 fulfillment_type,fulfillment_ref.strip(),terms_ref.strip(),support_policy_ref.strip(),
                 self.owner_id,created))
            payload = {"offer_id":offer_id,"offer_revision":revision,"version_id":version_id,
                       "release_approval_id":approval[2],"product_type":product_type,
                       "currency":currency,"amount_minor":amount_minor,
                       "billing_interval":billing_interval,"status":"DRAFT"}
            db.execute("INSERT INTO commercial_offer_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),offer_id,"OFFER_CREATED",self.owner_id,
                 approval[2],_json(payload),created))
        return payload

    def approve_for_channel_configuration(self, *, owner_session: str, offer_id: str,
                                          approval_evidence_ref: str) -> dict[str, Any]:
        self._owner(owner_session)
        if not isinstance(approval_evidence_ref,str) or not approval_evidence_ref.strip():
            raise CommercialCatalogError("Explicit Owner offer approval evidence is required")
        with sqlite3.connect(self.database) as db:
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
                 self.owner_id,approval_evidence_ref.strip(),_json(payload),_now()))
        return payload

    def get_offer(self, *, owner_session: str, offer_id: str) -> dict[str, Any]:
        self._owner(owner_session)
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            offer = db.execute("SELECT * FROM commercial_offers WHERE offer_id=? AND owner_id=?",
                               (offer_id,self.owner_id)).fetchone()
            if not offer:
                raise CommercialCatalogError("Unknown commercial offer")
            events = db.execute("SELECT event_type,evidence_ref,payload_json,occurred_at FROM commercial_offer_events WHERE offer_id=? ORDER BY occurred_at",
                                (offer_id,)).fetchall()
        result = dict(offer)
        result["events"] = [{"event_type":row["event_type"],"evidence_ref":row["evidence_ref"],
                             "payload":json.loads(row["payload_json"]),"occurred_at":row["occurred_at"]}
                            for row in events]
        result["status"] = ("APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED"
                            if any(row["event_type"]=="OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION" for row in events)
                            else "DRAFT")
        return result
