"""Deterministic, immutable daily executive briefing from canonical WI records."""
from __future__ import annotations
import hashlib
import json
import sqlite3
from contextlib import closing
import secrets
from datetime import date,datetime,timezone
from pathlib import Path
from typing import Any
from .ledger import EventLedger,canonical_json,utc_now

class ExecutiveBriefing:
    def __init__(self,database:str|Path,*,owner_sessions:Any,ledger:EventLedger,
                 telemetry:Any,alerts:Any,owner_id:str="FGT"):
        if owner_sessions is None or not callable(getattr(owner_sessions,"verify",None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if owner_id!="FGT":raise ValueError("Executive briefing is bound to constitutional Owner FGT")
        if telemetry is None or alerts is None:raise ValueError("Canonical telemetry and alert services are required")
        self.database=str(Path(database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("Executive briefing and EventLedger must share one database")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("Executive briefing and OwnerSessionAuthority must share one database")
        self.owner_sessions=owner_sessions;self.ledger=ledger
        self.telemetry=telemetry;self.alerts=alerts;self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS executive_briefings(
                briefing_id TEXT PRIMARY KEY,briefing_date TEXT NOT NULL UNIQUE,
                generated_at TEXT NOT NULL,generated_by TEXT NOT NULL,
                content_json TEXT NOT NULL,content_digest TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS executive_briefings_no_update BEFORE UPDATE ON executive_briefings
                BEGIN SELECT RAISE(ABORT,'executive briefings are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS executive_briefings_no_delete BEFORE DELETE ON executive_briefings
                BEGIN SELECT RAISE(ABORT,'executive briefings are immutable'); END""")

    def _owner(self,token:str,*,_connection:sqlite3.Connection|None=None)->str:
        identity=self.owner_sessions.verify(token,_connection=_connection)
        if identity.owner_id!=self.owner_id:raise PermissionError("Only constitutional Owner FGT may access briefings")
        return identity.owner_id

    @staticmethod
    def _day(value:str|None)->str:
        if value is None:return datetime.now(timezone.utc).date().isoformat()
        try:return date.fromisoformat(value).isoformat()
        except (TypeError,ValueError) as exc:raise ValueError("briefing_date must be YYYY-MM-DD") from exc

    def _stored(self,day:str,*,owner_token:str)->dict|None:
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            row=db.execute("SELECT briefing_id,briefing_date,generated_at,content_json,content_digest FROM executive_briefings WHERE briefing_date=?",
                (day,)).fetchone()
        if not row:return None
        return {"briefing_id":row[0],"briefing_date":row[1],"generated_at":row[2],
                "content":json.loads(row[3]),"content_digest":row[4],"reused_existing":True}

    def generate(self,*,owner_token:str,briefing_date:str|None=None)->dict:
        owner=self.owner_id;day=self._day(briefing_date)
        existing=self._stored(day,owner_token=owner_token)
        if existing:return existing
        generated=utc_now()
        telemetry=self.telemetry.snapshot(owner_token=owner_token)
        open_alerts=self.alerts.list(owner_token=owner_token,status="OPEN",limit=200)
        acknowledged_alerts=self.alerts.list(owner_token=owner_token,status="ACKNOWLEDGED",limit=200)
        alerts=open_alerts+acknowledged_alerts
        sources=telemetry.get("sources",{})
        verified=[];stale=[];missing=[];unavailable=[];blocked=[];estimated=[]
        for name,item in sorted(sources.items()):
            status=item.get("status")
            entry={"source":name,"source_ref":item.get("source"),"observed_at":item.get("observed_at"),
                   "expires_at":item.get("expires_at"),"detail":item.get("detail")}
            if status=="VERIFIED":verified.append(entry)
            elif status=="STALE":stale.append(entry)
            elif status=="MISSING":missing.append(entry)
            elif status=="UNAVAILABLE":unavailable.append(entry)
            elif status=="ESTIMATED":estimated.append(entry)
            else:blocked.append({**entry,"status":status or "UNKNOWN"})

        for alert in alerts:
            if alert.get("evidence_status")=="STALE":
                stale.append({"source":"executive_alerts","source_ref":alert["alert_id"],
                    "observed_at":alert.get("evidence_observed_at"),"expires_at":alert.get("evidence_expires_at"),
                    "detail":"Alert evidence has expired."})
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            try:
                mission_rows=db.execute("""SELECT mission_id,title,department,status,owner_approval_required
                    FROM missions WHERE status IN ('AWAITING_OWNER_REVIEW','AWAITING_REVIEW')
                    ORDER BY updated_at DESC LIMIT 100""").fetchall()
            except sqlite3.OperationalError:
                mission_rows=[]
            try:
                pending_approvals=db.execute("""SELECT approval_ref,mission_id,agent_id,resource,operation,
                    target_id,scope,expires_at FROM action_approvals
                    WHERE consumed_at IS NULL AND action_digest IS NOT NULL AND expires_at>?
                    ORDER BY expires_at LIMIT 100""",(generated,)).fetchall()
            except sqlite3.OperationalError:
                pending_approvals=[]

        owner_required=[]
        for mission_id,title,department,status,approval_required in mission_rows:
            owner_required.append({"type":"MISSION_REVIEW","id":mission_id,"title":title,
                "department":department,"status":status,"owner_approval_required":bool(approval_required)})
        for approval_ref,mission_id,agent_id,resource,operation,target_id,scope,expires_at in pending_approvals:
            owner_required.append({"type":"EXACT_ACTION_APPROVAL","id":approval_ref,
                "mission_id":mission_id,"agent_id":agent_id,"action":f"{resource}:{operation}",
                "target_id":target_id,"scope":scope,"expires_at":expires_at})
        for alert in alerts:
            if alert.get("severity") in {"HIGH","CRITICAL"}:
                owner_required.append({"type":"EXECUTIVE_ALERT","id":alert["alert_id"],
                    "severity":alert["severity"],"title":alert["title"],"status":alert["status"],
                    "evidence_status":alert.get("evidence_status")})

        ledger_events=self.ledger.list_events(limit=20,latest=True)
        material_changes=[{"event_id":event.event_id,"at":event.timestamp_utc,
            "actor_id":event.actor_id,"domain":event.domain,"event_type":event.event_type,
            "aggregate_id":event.aggregate_id} for event in reversed(ledger_events)]
        recommendations=[]
        if any(x.get("severity")=="CRITICAL" for x in alerts):
            recommendations.append("Review CRITICAL executive alerts before lower-priority work.")
        if any(x.get("severity")=="HIGH" for x in alerts):
            recommendations.append("Review HIGH alerts and confirm accountable ownership.")
        if owner_required:
            recommendations.append("Review the listed Owner-required decisions and approvals.")
        if stale or missing or unavailable:
            recommendations.append("Treat stale, missing and unavailable sources as unknown; restore or refresh evidence before relying on them.")
        if not recommendations:
            recommendations.append("No deterministic Owner-required action was found in the available canonical records.")

        content={
            "schema_version":"1.0.0","briefing_date":day,"generated_at":generated,
            "principal_id":"JARVIS","owner_id":owner,
            "source_state":{"verified":verified,"stale":stale,"missing":missing,
                "unavailable":unavailable,"blocked":blocked,"estimated":estimated},
            "material_changes":material_changes,
            "alerts":[{"alert_id":a["alert_id"],"severity":a["severity"],"title":a["title"],
                "status":a["status"],"evidence_status":a.get("evidence_status"),
                "assigned_to":a["assigned_to"]} for a in alerts],
            "owner_required":owner_required,
            "recommendations":recommendations,
            "revenue":{"status":"NOT_INCLUDED","projected_as_collected":False,
                "note":"No revenue forecast or uncollected amount is represented as collected income."},
            "external_notifications":"DISABLED","execution_performed":False,
            "sources_read_only":True
        }
        content_json=canonical_json(content)
        digest=hashlib.sha256(content_json.encode("utf-8")).hexdigest()
        briefing_id="br-"+secrets.token_hex(16)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            existing=db.execute("SELECT briefing_id,briefing_date,generated_at,content_json,content_digest FROM executive_briefings WHERE briefing_date=?",
                (day,)).fetchone()
            if existing:
                return {"briefing_id":existing[0],"briefing_date":existing[1],"generated_at":existing[2],
                    "content":json.loads(existing[3]),"content_digest":existing[4],"reused_existing":True}
            db.execute("INSERT INTO executive_briefings VALUES(?,?,?,?,?,?)",
                (briefing_id,day,generated,owner,content_json,digest))
            self.ledger.append_in_transaction(db,actor_id=owner,actor_version="owner-session",
                domain="executive-briefing",event_type="executive_briefing.generated",
                aggregate_id=briefing_id,correlation_id=day,
                payload={"briefing_date":day,"content_digest":digest,
                         "verified_sources":len(verified),"stale_sources":len(stale),
                         "owner_required_count":len(owner_required)})
        return {"briefing_id":briefing_id,"briefing_date":day,"generated_at":generated,
                "content":content,"content_digest":digest,"reused_existing":False}

    def get(self,*,owner_token:str,briefing_date:str|None=None)->dict|None:
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            if briefing_date is not None:
                row=db.execute("SELECT briefing_id,briefing_date,generated_at,content_json,content_digest FROM executive_briefings WHERE briefing_date=?",
                    (self._day(briefing_date),)).fetchone()
            else:
                row=db.execute("""SELECT briefing_id,briefing_date,generated_at,content_json,content_digest
                    FROM executive_briefings ORDER BY briefing_date DESC LIMIT 1""").fetchone()
        if not row:return None
        return {"briefing_id":row[0],"briefing_date":row[1],"generated_at":row[2],
            "content":json.loads(row[3]),"content_digest":row[4],"reused_existing":True}
