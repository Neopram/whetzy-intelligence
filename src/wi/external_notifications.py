"""Default-deny external notification policy; this module intentionally has no send adapter."""
from __future__ import annotations
import hashlib
import json
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any
from .ledger import EventLedger,canonical_json,utc_now

CHANNELS=("EMAIL","SMS","PUSH","THIRD_PARTY_CHAT","WEBHOOK")
CLASSIFICATIONS={"PUBLIC","INTERNAL","CONFIDENTIAL","RESTRICTED"}

class ExternalNotificationPolicy:
    def __init__(self,database:str|Path,*,owner_sessions:Any,ledger:EventLedger,
                 config_path:str|Path,owner_id:str="FGT"):
        if owner_sessions is None or not callable(getattr(owner_sessions,"verify",None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if owner_id!="FGT":raise ValueError("External notification policy is bound to FGT")
        self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions;self.ledger=ledger;self.owner_id=owner_id
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("External notification policy and EventLedger must share one canonical database")
        self.config_path=Path(config_path)
        self.config=json.loads(self.config_path.read_text(encoding="utf-8"))
        if self.config.get("schema_version")!="1.0.0" or self.config.get("owner_id")!="FGT":
            raise ValueError("External notification policy identity/schema is invalid")
        channels=self.config.get("channels")
        if not isinstance(channels,dict) or set(channels)!=set(CHANNELS):
            raise ValueError("External notification channels must be explicitly enumerated")
        if any(channels[channel].get("enabled") is not False for channel in CHANNELS):
            raise ValueError("External notification adapters must remain disabled in W2")
        if any(channels[channel].get("destination_allowlist") != [] for channel in CHANNELS):
            raise ValueError("External notification destination allowlists must remain empty in W2")
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS external_notification_attempts(
                attempt_id TEXT PRIMARY KEY,at TEXT NOT NULL,actor_id TEXT NOT NULL,
                channel TEXT NOT NULL,destination_digest TEXT NOT NULL,
                content_digest TEXT NOT NULL,classification TEXT NOT NULL,
                decision TEXT NOT NULL,reason TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS external_notification_attempts_no_update
                BEFORE UPDATE ON external_notification_attempts
                BEGIN SELECT RAISE(ABORT,'external notification attempts are append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS external_notification_attempts_no_delete
                BEFORE DELETE ON external_notification_attempts
                BEGIN SELECT RAISE(ABORT,'external notification attempts are append-only'); END""")

    def _owner(self,token:str,*,_connection:sqlite3.Connection|None=None)->str:
        identity=self.owner_sessions.verify(token,_connection=_connection)
        if identity.owner_id!=self.owner_id:raise PermissionError("Only constitutional Owner FGT may inspect notification policy")
        return identity.owner_id

    def snapshot(self,*,owner_token:str)->dict:
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            owner=self._owner(owner_token,_connection=db)
            attempts=db.execute("SELECT COUNT(*) FROM external_notification_attempts").fetchone()[0]
        return {"owner_id":owner,"policy_version":self.config["schema_version"],
            "mode":"DISABLED_IN_W2","channels":self.config["channels"],
            "destination_allowlists_empty":True,"content_redaction_required":True,
            "classification_required":True,"exact_action_approval_required_for_future":True,
            "explicit_fgt_approval_required_for_future":True,
            "independent_security_review_required_for_future":True,
            "send_adapter_present":False,"external_delivery_enabled":False,
            "attempts_audited":attempts}

    def evaluate_attempt(self,*,owner_token:str,channel:str,destination:str,
                         content:str,classification:str)->dict:
        """Audit a denied attempt without retaining destination or message content."""
        channel_key=channel.strip().upper() if isinstance(channel,str) else ""
        if channel_key not in CHANNELS:raise ValueError("Unsupported external notification channel")
        if not isinstance(destination,str) or not destination.strip():raise ValueError("Destination is required")
        if not isinstance(content,str) or not content.strip():raise ValueError("Content is required")
        if classification not in CLASSIFICATIONS:raise ValueError("Content classification is required")
        destination_digest=hashlib.sha256(destination.strip().encode("utf-8")).hexdigest()
        content_digest=hashlib.sha256(content.encode("utf-8")).hexdigest()
        at=utc_now();attempt_id="na-"+secrets.token_hex(16)
        reason="EXTERNAL_DELIVERY_DISABLED_IN_W2"
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_token,_connection=db)
            db.execute("""INSERT INTO external_notification_attempts
                (attempt_id,at,actor_id,channel,destination_digest,content_digest,
                 classification,decision,reason) VALUES(?,?,?,?,?,?,?,?,?)""",
                (attempt_id,at,actor,channel_key,destination_digest,content_digest,
                 classification,"DENY",reason))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="owner-session",
                domain="external-notifications",event_type="external_notification.denied",
                aggregate_id=attempt_id,correlation_id=attempt_id,
                payload={"channel":channel_key,"destination_digest":destination_digest,
                    "content_digest":content_digest,"classification":classification,
                    "decision":"DENY","reason":reason})
        return {"attempt_id":attempt_id,"decision":"DENY","reason":reason,
                "external_effect_performed":False,"content_retained":False,
                "destination_retained":False}
