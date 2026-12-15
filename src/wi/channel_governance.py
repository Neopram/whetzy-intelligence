"""Owner-governed channel registry and listing preparation; no external publishing."""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ChannelGovernanceError(ValueError):
    pass


CHANNEL_TYPES={"OWN_STOREFRONT","MARKETPLACE","DIRECT_B2B","API_DIRECTORY","APP_DIRECTORY"}
REQUIRED_EVIDENCE={"provider_terms","fee_schedule","privacy_terms","data_processing_terms",
                   "refund_policy","consumer_rights_review","jurisdiction_review","security_review"}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json(value: Any):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)


class ChannelGovernanceService:
    """Stores approved channel configurations and listing drafts, never publishes."""

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self,database: str|Path,*,owner_sessions: Any,owner_id: str):
        if owner_sessions is None or not isinstance(owner_id,str) or not owner_id.strip():
            raise ValueError("Owner session authority and Owner ID are required")
        self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions;self.owner_id=owner_id
        authority_database=getattr(owner_sessions,"database",None)
        if authority_database is None or Path(authority_database).resolve()!=Path(self.database).resolve():
            raise ValueError("ChannelGovernance and OwnerSessionAuthority must share one canonical SQLite database")
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS commercial_channels(
                    channel_id TEXT PRIMARY KEY, channel_type TEXT NOT NULL, provider_name TEXT NOT NULL,
                    legal_entity_ref TEXT NOT NULL, jurisdiction TEXT NOT NULL, currency TEXT NOT NULL,
                    evidence_json TEXT NOT NULL, owner_id TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commercial_channel_events(
                    event_id TEXT PRIMARY KEY, channel_id TEXT NOT NULL REFERENCES commercial_channels(channel_id),
                    event_type TEXT NOT NULL, evidence_ref TEXT NOT NULL, payload_json TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commercial_channel_listings(
                    listing_id TEXT PRIMARY KEY, channel_id TEXT NOT NULL REFERENCES commercial_channels(channel_id),
                    offer_id TEXT NOT NULL, offer_revision INTEGER NOT NULL, status TEXT NOT NULL
                    CHECK(status='LISTING_READY_NOT_PUBLISHED'), owner_id TEXT NOT NULL, created_at TEXT NOT NULL,
                    UNIQUE(channel_id,offer_id,offer_revision)
                );
                CREATE TRIGGER IF NOT EXISTS channels_no_update BEFORE UPDATE ON commercial_channels
                BEGIN SELECT RAISE(ABORT,'channel configurations are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS channels_no_delete BEFORE DELETE ON commercial_channels
                BEGIN SELECT RAISE(ABORT,'channel configurations are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS channel_events_no_update BEFORE UPDATE ON commercial_channel_events
                BEGIN SELECT RAISE(ABORT,'channel events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS channel_events_no_delete BEFORE DELETE ON commercial_channel_events
                BEGIN SELECT RAISE(ABORT,'channel events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS channel_listings_no_update BEFORE UPDATE ON commercial_channel_listings
                BEGIN SELECT RAISE(ABORT,'channel listing drafts are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS channel_listings_no_delete BEFORE DELETE ON commercial_channel_listings
                BEGIN SELECT RAISE(ABORT,'channel listing drafts are immutable'); END;
            """)

    def _owner(self,token,*,_connection: sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Channel governance authorization requires the active caller transaction")
        identity=self.owner_sessions.verify(token,_connection=_connection)
        if getattr(identity,"owner_id",None)!=self.owner_id:
            raise PermissionError("Only the configured authenticated Owner may govern channels")
        return identity

    def list_channels(self,*,owner_session: str,limit: int=50) -> list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise ChannelGovernanceError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            rows=db.execute("SELECT * FROM commercial_channels WHERE owner_id=? ORDER BY created_at DESC LIMIT ?",
                (self.owner_id,limit)).fetchall()
            result=[]
            for row in rows:
                events=db.execute("SELECT event_type,evidence_ref,payload_json,occurred_at FROM commercial_channel_events WHERE channel_id=? ORDER BY occurred_at",
                    (row["channel_id"],)).fetchall()
                listings=db.execute("SELECT listing_id,offer_id,offer_revision,status,created_at FROM commercial_channel_listings WHERE channel_id=? ORDER BY created_at DESC",
                    (row["channel_id"],)).fetchall()
                approved=any(event["event_type"]=="CHANNEL_CONFIGURATION_APPROVED" for event in events)
                result.append({"channel_id":row["channel_id"],"channel_type":row["channel_type"],
                    "provider_name":row["provider_name"],"jurisdiction":row["jurisdiction"],
                    "currency":row["currency"],"status":"CHANNEL_CONFIGURATION_APPROVED_NOT_CONNECTED" if approved else "DRAFT_NOT_CONNECTED",
                    "evidence_refs":json.loads(row["evidence_json"]),
                    "events":[dict(event) for event in events],
                    "listings":[dict(item) for item in listings],
                    "external_connection":"DISABLED","publication":"DISABLED"})
        return result

    def register_channel(self,*,owner_session: str,channel_type: str,provider_name: str,
                         legal_entity_ref: str,jurisdiction: str,currency: str,
                         evidence_refs: dict[str,str]) -> dict[str,Any]:
        if channel_type not in CHANNEL_TYPES:
            raise ChannelGovernanceError("Unsupported channel type")
        for key,value in {"provider_name":provider_name,"legal_entity_ref":legal_entity_ref,
                          "jurisdiction":jurisdiction}.items():
            if not isinstance(value,str) or not value.strip():
                raise ChannelGovernanceError(f"{key} is required")
        if not isinstance(currency,str) or len(currency)!=3 or currency!=currency.upper():
            raise ChannelGovernanceError("Currency must be a three-letter uppercase code")
        if not isinstance(evidence_refs,dict) or set(evidence_refs)!=REQUIRED_EVIDENCE:
            raise ChannelGovernanceError("All legal, privacy, fee, refund, jurisdiction and security evidence is required")
        if any(not isinstance(v,str) or not v.strip() for v in evidence_refs.values()):
            raise ChannelGovernanceError("Every channel evidence reference must be non-empty")
        channel_id="ch-"+uuid.uuid4().hex;created=_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            identity=self._owner(owner_session,_connection=db)
            db.execute("INSERT INTO commercial_channels VALUES(?,?,?,?,?,?,?,?,?)",
                (channel_id,channel_type,provider_name.strip(),legal_entity_ref.strip(),
                 jurisdiction.strip(),currency,_json(evidence_refs),self.owner_id,created))
            db.execute("INSERT INTO commercial_channel_events VALUES(?,?,?,?,?,?)",
                (str(uuid.uuid4()),channel_id,"CHANNEL_REGISTERED",legal_entity_ref.strip(),
                 _json({"status":"DRAFT_NOT_CONNECTED","owner_session_nonce":identity.nonce}),created))
        return {"channel_id":channel_id,"status":"DRAFT_NOT_CONNECTED"}

    def approve_configuration(self,*,owner_session: str,channel_id: str,
                              owner_decision_ref: str) -> dict[str,Any]:
        if not isinstance(owner_decision_ref,str) or not owner_decision_ref.strip():
            raise ChannelGovernanceError("Explicit Owner decision evidence is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            identity=self._owner(owner_session,_connection=db)
            channel=db.execute("SELECT channel_id FROM commercial_channels WHERE channel_id=? AND owner_id=?",
                               (channel_id,self.owner_id)).fetchone()
            if not channel:
                raise ChannelGovernanceError("Unknown channel")
            events=db.execute("SELECT event_type FROM commercial_channel_events WHERE channel_id=?",
                              (channel_id,)).fetchall()
            if any(x[0]=="CHANNEL_CONFIGURATION_APPROVED" for x in events):
                raise ChannelGovernanceError("Channel configuration approval is immutable and already exists")
            db.execute("INSERT INTO commercial_channel_events VALUES(?,?,?,?,?,?)",
                (str(uuid.uuid4()),channel_id,"CHANNEL_CONFIGURATION_APPROVED",
                 owner_decision_ref.strip(),_json({"status":"CHANNEL_CONFIGURATION_APPROVED_NOT_CONNECTED","owner_session_nonce":identity.nonce}),_now()))
        return {"channel_id":channel_id,"status":"CHANNEL_CONFIGURATION_APPROVED_NOT_CONNECTED"}

    def prepare_listing(self,*,owner_session: str,channel_id: str,offer_id: str) -> dict[str,Any]:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            channel=db.execute("""SELECT 1 FROM commercial_channels c JOIN commercial_channel_events e
                ON e.channel_id=c.channel_id WHERE c.channel_id=? AND c.owner_id=?
                AND e.event_type='CHANNEL_CONFIGURATION_APPROVED'""",(channel_id,self.owner_id)).fetchone()
            if not channel:
                raise ChannelGovernanceError("Listing requires Owner-approved channel configuration")
            offer=db.execute("""SELECT o.offer_revision FROM commercial_offers o
                JOIN commercial_offer_events e ON e.offer_id=o.offer_id
                WHERE o.offer_id=? AND e.event_type='OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION'""",
                (offer_id,)).fetchone()
            if not offer:
                raise ChannelGovernanceError("Listing requires Owner-approved commercial offer")
            listing_id="li-"+uuid.uuid4().hex
            db.execute("INSERT INTO commercial_channel_listings VALUES(?,?,?,?,?,?,?)",
                (listing_id,channel_id,offer_id,offer[0],"LISTING_READY_NOT_PUBLISHED",self.owner_id,_now()))
        return {"listing_id":listing_id,"channel_id":channel_id,"offer_id":offer_id,
                "status":"LISTING_READY_NOT_PUBLISHED"}
