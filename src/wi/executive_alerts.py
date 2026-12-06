"""Durable, evidence-backed executive alert queue; internal-only and Owner-governed."""
from __future__ import annotations
import hashlib
import json
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from .ledger import EventLedger, canonical_json, utc_now
from contextlib import closing

_ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@/-]{0,127}$")
_SEVERITIES={"INFO","NOTICE","WARNING","HIGH","CRITICAL"}
_STATUSES={"OPEN","ACKNOWLEDGED","RESOLVED","EXPIRED"}

def _time(value:str)->datetime:
    if not isinstance(value,str) or not value.strip():raise ValueError("Timezone-aware timestamp is required")
    parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    if parsed.tzinfo is None:raise ValueError("Timestamp must include timezone")
    return parsed.astimezone(timezone.utc)

def _stamp(value:datetime)->str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")

class ExecutiveAlertQueue:
    """Single durable alert registry with append-only lifecycle history."""
    def __init__(self,database:str|Path,*,owner_sessions:Any,ledger:EventLedger,owner_id:str="FGT"):
        if owner_sessions is None or not callable(getattr(owner_sessions,"verify",None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if owner_id!="FGT":raise ValueError("Executive alerts are bound to constitutional Owner FGT")
        self.database=str(database);self.owner_sessions=owner_sessions;self.ledger=ledger;self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS executive_alerts(
                alert_id TEXT PRIMARY KEY,dedupe_key TEXT NOT NULL UNIQUE,alert_type TEXT NOT NULL,
                severity TEXT NOT NULL,title TEXT NOT NULL,summary TEXT NOT NULL,
                source_id TEXT NOT NULL,source_ref TEXT NOT NULL,evidence_refs_json TEXT NOT NULL,
                evidence_observed_at TEXT NOT NULL,evidence_expires_at TEXT NOT NULL,
                status TEXT NOT NULL,assigned_to TEXT NOT NULL,created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,expires_at TEXT NOT NULL,escalation_due_at TEXT,
                escalation_level INTEGER NOT NULL DEFAULT 0,acknowledged_by TEXT,
                acknowledged_at TEXT,resolved_at TEXT,resolution_ref TEXT,last_seen_at TEXT NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_executive_alert_queue ON executive_alerts(status,severity,updated_at)")
            db.execute("""CREATE TABLE IF NOT EXISTS executive_alert_history(
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,alert_id TEXT NOT NULL,
                event_type TEXT NOT NULL,actor_id TEXT NOT NULL,at TEXT NOT NULL,details_json TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS executive_alert_history_no_update BEFORE UPDATE ON executive_alert_history
                BEGIN SELECT RAISE(ABORT,'executive alert history is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS executive_alert_history_no_delete BEFORE DELETE ON executive_alert_history
                BEGIN SELECT RAISE(ABORT,'executive alert history is append-only'); END""")

    def _owner(self,token:str,*,_connection:sqlite3.Connection|None=None)->str:
        identity=self.owner_sessions.verify(token,_connection=_connection)
        if identity.owner_id!=self.owner_id:raise PermissionError("Only constitutional Owner FGT may administer executive alerts")
        return identity.owner_id

    def _history(self,db,*,alert_id:str,event_type:str,actor_id:str,details:dict,at:str)->None:
        db.execute("""INSERT INTO executive_alert_history(alert_id,event_type,actor_id,at,details_json)
            VALUES(?,?,?,?,?)""",(alert_id,event_type,actor_id,at,canonical_json(details)))
        self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="executive-alert-v1",
            domain="executive-alerts",event_type="executive_alert."+event_type.lower(),
            aggregate_id=alert_id,correlation_id=alert_id,payload=details)

    def publish(self,*,source_id:str,source_ref:str,alert_type:str,severity:str,title:str,
                summary:str,evidence_refs:list[str],evidence_observed_at:str,
                evidence_expires_at:str,expires_at:str,
                escalation_due_at:str|None=None,assigned_to:str="FGT")->dict:
        """Trusted in-process publisher. No HTTP publish endpoint is exposed."""
        for value,name in ((source_id,"source_id"),(source_ref,"source_ref"),(alert_type,"alert_type"),
                           (title,"title"),(summary,"summary")):
            if not isinstance(value,str) or not value.strip():raise ValueError(f"{name} is required")
        if not _ID.fullmatch(source_id) or not _ID.fullmatch(source_ref):raise ValueError("Invalid source identity")
        if severity not in _SEVERITIES:raise ValueError("Invalid alert severity")
        if assigned_to not in {"FGT","JARVIS"}:raise ValueError("Alert assignment must be FGT or JARVIS")
        if len(title)>240 or len(summary)>4000:raise ValueError("Alert title or summary exceeds policy limits")
        if not isinstance(evidence_refs,list) or not evidence_refs or len(evidence_refs)>30 or any(
            not isinstance(x,str) or not x.strip() or len(x)>500 for x in evidence_refs):
            raise ValueError("At least one bounded evidence reference is required")
        now_dt=datetime.now(timezone.utc);now=_stamp(now_dt)
        observed=_time(evidence_observed_at);evidence_expiry=_time(evidence_expires_at)
        alert_expiry=_time(expires_at)
        if observed>now_dt or evidence_expiry<=now_dt:
            raise ValueError("Alert evidence must be observed and currently fresh")
        if alert_expiry<=now_dt:raise ValueError("Alert expiry must be in the future")
        escalation=_time(escalation_due_at) if escalation_due_at else None
        if escalation and escalation<=now_dt:raise ValueError("Escalation deadline must be in the future")
        dedupe=hashlib.sha256(canonical_json([source_id,source_ref,alert_type]).encode()).hexdigest()
        alert_id="al-"+secrets.token_hex(16)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing=db.execute("""SELECT alert_id,status,created_at,escalation_level FROM executive_alerts
                WHERE dedupe_key=?""",(dedupe,)).fetchone()
            if existing:
                if existing[1] in {"OPEN","ACKNOWLEDGED"}:
                    db.execute("""UPDATE executive_alerts SET title=?,summary=?,severity=?,
                        evidence_refs_json=?,evidence_observed_at=?,evidence_expires_at=?,
                        last_seen_at=?,updated_at=? WHERE alert_id=?""",
                        (title.strip(),summary.strip(),severity,canonical_json(evidence_refs),
                         _stamp(observed),_stamp(evidence_expiry),now,now,existing[0]))
                else:
                    db.execute("UPDATE executive_alerts SET last_seen_at=?,updated_at=? WHERE alert_id=?",
                        (now,now,existing[0]))
                self._history(db,alert_id=existing[0],event_type="DUPLICATE_OBSERVED",
                    actor_id=source_id,details={"source_ref":source_ref,"status":existing[1],
                        "severity":severity,"evidence_refs":evidence_refs,
                        "evidence_observed_at":_stamp(observed),"evidence_expires_at":_stamp(evidence_expiry)},at=now)
                return {"alert_id":existing[0],"status":existing[1],"deduplicated":True,
                        "created_at":existing[2],"escalation_level":existing[3]}
            db.execute("""INSERT INTO executive_alerts(
                alert_id,dedupe_key,alert_type,severity,title,summary,source_id,source_ref,
                evidence_refs_json,evidence_observed_at,evidence_expires_at,status,assigned_to,
                created_at,updated_at,expires_at,escalation_due_at,escalation_level,
                acknowledged_by,acknowledged_at,resolved_at,resolution_ref,last_seen_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,'OPEN',?,?,?,?,?,0,NULL,NULL,NULL,NULL,?)""",
                (alert_id,dedupe,alert_type,severity,title.strip(),summary.strip(),source_id,source_ref,
                 canonical_json(evidence_refs),_stamp(observed),_stamp(evidence_expiry),assigned_to,
                 now,now,_stamp(alert_expiry),_stamp(escalation) if escalation else None,now))
            self._history(db,alert_id=alert_id,event_type="CREATED",actor_id=source_id,
                details={"severity":severity,"source_ref":source_ref,"evidence_refs":evidence_refs,
                         "evidence_observed_at":_stamp(observed),"evidence_expires_at":_stamp(evidence_expiry)},
                at=now)
        return {"alert_id":alert_id,"status":"OPEN","deduplicated":False,
                "created_at":now,"escalation_level":0}

    def list(self,*,owner_token:str,status:str|None=None,severity:str|None=None,limit:int=100,
             now:datetime|None=None)->list[dict]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:raise ValueError("Alert limit must be 1–200")
        if status is not None and status not in _STATUSES:raise ValueError("Invalid alert status")
        if severity is not None and severity not in _SEVERITIES:raise ValueError("Invalid alert severity")
        clauses=[];params=[]
        if status:clauses.append("status=?");params.append(status)
        if severity:clauses.append("severity=?");params.append(severity)
        where=(" WHERE "+" AND ".join(clauses)) if clauses else ""
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            db.row_factory=sqlite3.Row
            rows=db.execute("SELECT * FROM executive_alerts"+where+
                " ORDER BY CASE severity WHEN 'CRITICAL' THEN 0 WHEN 'HIGH' THEN 1 WHEN 'WARNING' THEN 2 WHEN 'NOTICE' THEN 3 ELSE 4 END,created_at DESC LIMIT ?",
                (*params,limit)).fetchall()
        moment=now or datetime.now(timezone.utc)
        if moment.tzinfo is None:raise ValueError("Alert list time must be timezone-aware")
        result=[]
        for row in rows:
            item=dict(row);item["evidence_refs"]=json.loads(item.pop("evidence_refs_json"))
            item["evidence_status"]="VERIFIED" if _time(item["evidence_expires_at"])>moment.astimezone(timezone.utc) else "STALE"
            item["external_delivery"]="DISABLED";result.append(item)
        return result

    def acknowledge(self,*,owner_token:str,alert_id:str)->dict:
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_token,_connection=db)
            row=db.execute("SELECT status FROM executive_alerts WHERE alert_id=?",(alert_id,)).fetchone()
            if not row:raise KeyError(alert_id)
            if row[0]=="ACKNOWLEDGED":return {"alert_id":alert_id,"status":"ACKNOWLEDGED","idempotent":True}
            if row[0]!="OPEN":raise ValueError("Only open alerts can be acknowledged")
            db.execute("""UPDATE executive_alerts SET status='ACKNOWLEDGED',acknowledged_by=?,
                acknowledged_at=?,updated_at=? WHERE alert_id=?""",(actor,now,now,alert_id))
            self._history(db,alert_id=alert_id,event_type="ACKNOWLEDGED",actor_id=actor,details={},at=now)
        return {"alert_id":alert_id,"status":"ACKNOWLEDGED","acknowledged_at":now}

    def assign(self,*,owner_token:str,alert_id:str,assigned_to:str)->dict:
        if assigned_to not in {"FGT","JARVIS"}:raise ValueError("Alert assignment must be FGT or JARVIS")
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_token,_connection=db)
            row=db.execute("SELECT status,assigned_to FROM executive_alerts WHERE alert_id=?",(alert_id,)).fetchone()
            if not row:raise KeyError(alert_id)
            if row[0] in {"RESOLVED","EXPIRED"}:raise ValueError("Closed alerts cannot be reassigned")
            db.execute("UPDATE executive_alerts SET assigned_to=?,updated_at=? WHERE alert_id=?",
                (assigned_to,now,alert_id))
            self._history(db,alert_id=alert_id,event_type="ASSIGNED",actor_id=actor,
                details={"from":row[1],"to":assigned_to},at=now)
        return {"alert_id":alert_id,"assigned_to":assigned_to,"status":row[0]}

    def resolve(self,*,owner_token:str,alert_id:str,resolution_ref:str)->dict:
        if not isinstance(resolution_ref,str) or not resolution_ref.strip():raise ValueError("Resolution evidence is required")
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_token,_connection=db)
            row=db.execute("SELECT status FROM executive_alerts WHERE alert_id=?",(alert_id,)).fetchone()
            if not row:raise KeyError(alert_id)
            if row[0]=="RESOLVED":return {"alert_id":alert_id,"status":"RESOLVED","idempotent":True}
            if row[0] not in {"OPEN","ACKNOWLEDGED"}:raise ValueError("Expired alerts cannot be resolved")
            db.execute("""UPDATE executive_alerts SET status='RESOLVED',resolved_at=?,
                resolution_ref=?,updated_at=? WHERE alert_id=?""",(now,resolution_ref,now,alert_id))
            self._history(db,alert_id=alert_id,event_type="RESOLVED",actor_id=actor,
                details={"resolution_ref":resolution_ref},at=now)
        return {"alert_id":alert_id,"status":"RESOLVED","resolved_at":now}

    def evaluate_lifecycle(self,*,owner_token:str,now:datetime|None=None)->dict:
        moment=now or datetime.now(timezone.utc)
        if moment.tzinfo is None:raise ValueError("Lifecycle time must be timezone-aware")
        stamp=_stamp(moment);escalated=expired=0
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_token,_connection=db)
            rows=db.execute("""SELECT alert_id,status,expires_at,escalation_due_at,escalation_level,severity
                FROM executive_alerts WHERE status IN ('OPEN','ACKNOWLEDGED')""").fetchall()
            for alert_id,status,expiry,due,level,severity in rows:
                if _time(expiry)<=moment.astimezone(timezone.utc):
                    db.execute("UPDATE executive_alerts SET status='EXPIRED',updated_at=? WHERE alert_id=?",
                        (stamp,alert_id))
                    self._history(db,alert_id=alert_id,event_type="EXPIRED",actor_id=actor,
                        details={"prior_status":status},at=stamp);expired+=1
                elif due and _time(due)<=moment.astimezone(timezone.utc) and level<3:
                    next_due=_stamp(moment.astimezone(timezone.utc)+timedelta(minutes=60))
                    db.execute("""UPDATE executive_alerts SET escalation_level=?,escalation_due_at=?,updated_at=?
                        WHERE alert_id=?""",(level+1,next_due,stamp,alert_id))
                    self._history(db,alert_id=alert_id,event_type="ESCALATED",actor_id=actor,
                        details={"severity":severity,"escalation_level":level+1,
                                 "external_delivery":"DISABLED"},at=stamp);escalated+=1
        return {"observed_at":stamp,"escalated":escalated,"expired":expired,
                "external_delivery":"DISABLED","background_polling":False}

    def summary(self,*,owner_token:str)->dict:
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            rows=db.execute("SELECT status,severity,COUNT(*) FROM executive_alerts GROUP BY status,severity").fetchall()
        counts={status:{severity:0 for severity in _SEVERITIES} for status in _STATUSES}
        for status,severity,count in rows:counts[status][severity]=count
        return {"counts":counts,"total":sum(sum(v.values()) for v in counts.values()),
                "external_delivery":"DISABLED","background_polling":False}
