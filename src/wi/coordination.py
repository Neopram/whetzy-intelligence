"""Authenticated, durable agent-to-agent coordination fabric.

Message bodies are retained locally; the append-only ledger receives metadata only.
This is a service primitive, not an exposed network transport. The trusted host must
supply a token verifier that returns {actor_id, role, departments, compartments}.
"""
from __future__ import annotations
import json,re,sqlite3
from pathlib import Path
from typing import Any,Callable
from .ledger import EventLedger,utc_now

_ID=re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._:@/-]{0,127}$")
_PRIORITIES={"LOW","NORMAL","HIGH","URGENT","CRITICAL"}
_TYPES={"MESSAGE","TASK_REQUEST","TASK_UPDATE","DECISION_REQUEST","DECISION","DISSENT","HANDOFF","ALERT","LEARNING_PROPOSAL"}

class CoordinationDenied(PermissionError):pass

class CoordinationFabric:
    def __init__(self,database:str|Path,ledger:EventLedger,*,verify_token:Callable[[str],dict[str,Any]],
                 agent_directory:Callable[[],dict[str,dict[str,Any]]],owner_id:str="owner",
                 max_body_chars:int=12000,retention_days:int=90):
        if not owner_id.strip() or not 256<=max_body_chars<=24000 or not 1<=retention_days<=3650:
            raise ValueError("Invalid coordination policy")
        self.database=str(database);self.ledger=ledger;self.verify_token=verify_token
        self.agent_directory=agent_directory;self.owner_id=owner_id
        self.max_body_chars=max_body_chars;self.retention_days=retention_days
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS coordination_messages(
              message_id TEXT PRIMARY KEY,correlation_id TEXT NOT NULL,sender_id TEXT NOT NULL,
              recipient_id TEXT NOT NULL,message_type TEXT NOT NULL,priority TEXT NOT NULL,
              subject TEXT NOT NULL,body TEXT NOT NULL,evidence_json TEXT NOT NULL,
              created_at TEXT NOT NULL,status TEXT NOT NULL,acknowledged_at TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_coord_inbox ON coordination_messages(recipient_id,status,created_at)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_coord_thread ON coordination_messages(correlation_id,created_at)")
    def _principal(self,token:str)->dict[str,Any]:
        try:p=self.verify_token(token)
        except Exception as exc:raise CoordinationDenied("Invalid or expired coordination session") from exc
        if not isinstance(p,dict) or not isinstance(p.get("actor_id"),str) or p.get("role") not in {"AGENT","OWNER","DEPUTY"}:
            raise CoordinationDenied("Session has no recognized WI principal")
        return p
    def _can_reach(self,principal:dict[str,Any],recipient:str,directory:dict[str,dict[str,Any]])->bool:
        if principal["role"] in {"OWNER","DEPUTY"}:return True
        if recipient==self.owner_id:return True
        target=directory.get(recipient)
        if not target:return False
        src=set(principal.get("compartments",[]));dst=set(target.get("compartments",[]))
        return not src or not dst or bool(src&dst) or bool(principal.get("cross_department_messaging") is True)
    def send(self,*,token:str,message_id:str,recipient_id:str,message_type:str,priority:str,
             subject:str,body:str,correlation_id:str|None=None,evidence_refs:list[str]|None=None)->dict[str,Any]:
        p=self._principal(token);sender=p["actor_id"]
        if not _ID.fullmatch(message_id) or not _ID.fullmatch(recipient_id):raise ValueError("Invalid message identity")
        if correlation_id is not None and not _ID.fullmatch(correlation_id):raise ValueError("Invalid correlation ID")
        if message_type not in _TYPES or priority not in _PRIORITIES:raise ValueError("Invalid message type or priority")
        if not isinstance(subject,str) or not subject.strip() or len(subject)>240 or not isinstance(body,str) or not body.strip() or len(body)>self.max_body_chars:
            raise ValueError("Message subject/body is empty or exceeds policy limits")
        refs=evidence_refs or []
        if len(refs)>30 or any(not isinstance(x,str) or not x.strip() or len(x)>500 for x in refs):
            raise ValueError("Invalid evidence references")
        directory=self.agent_directory()
        if recipient_id!=self.owner_id and recipient_id not in directory:raise ValueError("Unknown recipient")
        if not self._can_reach(p,recipient_id,directory):raise CoordinationDenied("Recipient is outside this principal's communication compartments")
        now=utc_now();thread=correlation_id or message_id
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO coordination_messages VALUES(?,?,?,?,?,?,?,?,?,?,'UNREAD',NULL)",
                (message_id,thread,sender,recipient_id,message_type,priority,subject,body,json.dumps(refs),now))
        self.ledger.append(actor_id=sender,actor_version="coordination-v1",domain="coordination",
            event_type="coordination.message_sent",aggregate_id=message_id,correlation_id=thread,
            payload={"recipient_id":recipient_id,"message_type":message_type,"priority":priority,
                     "subject":subject,"evidence_count":len(refs)})
        return {"message_id":message_id,"correlation_id":thread,"sender_id":sender,
                "recipient_id":recipient_id,"message_type":message_type,"priority":priority,
                "status":"UNREAD","created_at":now}
    def inbox(self,*,token:str,limit:int=100)->list[dict[str,Any]]:
        p=self._principal(token)
        if not 1<=limit<=200:raise ValueError("limit must be 1–200")
        with sqlite3.connect(self.database) as db:
            db.row_factory=sqlite3.Row
            rows=db.execute("""SELECT * FROM coordination_messages WHERE recipient_id=?
                ORDER BY CASE priority WHEN 'CRITICAL' THEN 0 WHEN 'URGENT' THEN 1 WHEN 'HIGH' THEN 2 WHEN 'NORMAL' THEN 3 ELSE 4 END,
                created_at DESC LIMIT ?""",(p["actor_id"],limit)).fetchall()
        result=[]
        for row in rows:
            item=dict(row);item["evidence_refs"]=json.loads(item.pop("evidence_json"));result.append(item)
        return result
    def thread(self,*,token:str,correlation_id:str,limit:int=100)->list[dict[str,Any]]:
        p=self._principal(token)
        if not _ID.fullmatch(correlation_id) or not 1<=limit<=200:raise ValueError("Invalid thread query")
        directory=self.agent_directory();allowed={p["actor_id"],self.owner_id}
        allowed.update(aid for aid,meta in directory.items() if self._can_reach(p,aid,directory))
        with sqlite3.connect(self.database) as db:
            db.row_factory=sqlite3.Row
            rows=db.execute("SELECT * FROM coordination_messages WHERE correlation_id=? ORDER BY created_at LIMIT ?",
                            (correlation_id,limit)).fetchall()
        out=[]
        for row in rows:
            item=dict(row)
            if item["sender_id"] not in allowed or item["recipient_id"] not in allowed:continue
            item["evidence_refs"]=json.loads(item.pop("evidence_json"));out.append(item)
        return out
    def acknowledge(self,*,token:str,message_id:str)->dict[str,str]:
        p=self._principal(token);now=utc_now()
        with sqlite3.connect(self.database) as db:
            cur=db.execute("""UPDATE coordination_messages SET status='ACKNOWLEDGED',acknowledged_at=?
                WHERE message_id=? AND recipient_id=? AND status='UNREAD'""",(now,message_id,p["actor_id"]))
            if cur.rowcount==0:
                row=db.execute("SELECT status FROM coordination_messages WHERE message_id=? AND recipient_id=?",
                               (message_id,p["actor_id"])).fetchone()
                if not row:raise CoordinationDenied("Message is not addressed to this principal")
                if row[0]=="ACKNOWLEDGED":return {"message_id":message_id,"status":"ACKNOWLEDGED"}
                raise ValueError("Message cannot be acknowledged")
        self.ledger.append(actor_id=p["actor_id"],actor_version="coordination-v1",domain="coordination",
            event_type="coordination.message_acknowledged",aggregate_id=message_id,
            correlation_id=message_id,payload={})
        return {"message_id":message_id,"status":"ACKNOWLEDGED","acknowledged_at":now}
    def summary(self)->dict[str,int|str]:
        with sqlite3.connect(self.database) as db:
            total=db.execute("SELECT COUNT(*) FROM coordination_messages").fetchone()[0]
            unread=db.execute("SELECT COUNT(*) FROM coordination_messages WHERE status='UNREAD'").fetchone()[0]
            threads=db.execute("SELECT COUNT(DISTINCT correlation_id) FROM coordination_messages").fetchone()[0]
        return {"service":"AVAILABLE_IN_CODE","transport":"NOT_ATTACHED","messages":total,
                "unread":unread,"threads":threads,"retention_days":self.retention_days}
