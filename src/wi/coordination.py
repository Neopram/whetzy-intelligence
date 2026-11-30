"""Authenticated, durable agent-to-agent coordination fabric.

Message bodies are retained locally; the append-only ledger receives metadata only.
This is a service primitive, not an exposed network transport. The trusted host must
supply a token verifier that returns {actor_id, role, departments, compartments}.
"""
from __future__ import annotations
import hashlib,json,re,sqlite3
from pathlib import Path
from typing import Any,Callable
from .ledger import EventLedger,canonical_json,utc_now

_ID=re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._:@/-]{0,127}$")
_PRIORITIES={"LOW","NORMAL","HIGH","URGENT","CRITICAL"}
_TYPES={"MESSAGE","TASK_REQUEST","TASK_UPDATE","DECISION_REQUEST","DECISION","DISSENT","HANDOFF","ALERT","LEARNING_PROPOSAL"}

class CoordinationDenied(PermissionError):pass

class CoordinationFabric:
    def __init__(self,database:str|Path,ledger:EventLedger,*,verify_token:Callable[[str],dict[str,Any]],
                 agent_directory:Callable[[],dict[str,dict[str,Any]]],owner_id:str="FGT",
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
            columns={row[1] for row in db.execute("PRAGMA table_info(coordination_messages)").fetchall()}
            if "payload_digest" not in columns:
                db.execute("ALTER TABLE coordination_messages ADD COLUMN payload_digest TEXT")
            if "delivery_status" not in columns:
                db.execute("ALTER TABLE coordination_messages ADD COLUMN delivery_status TEXT NOT NULL DEFAULT 'QUEUED'")
            if "delivered_at" not in columns:
                db.execute("ALTER TABLE coordination_messages ADD COLUMN delivered_at TEXT")
            db.execute("""UPDATE coordination_messages SET delivery_status='ACKNOWLEDGED',
                delivered_at=COALESCE(delivered_at,acknowledged_at)
                WHERE status='ACKNOWLEDGED' AND delivery_status='QUEUED'""")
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
        return bool(src and dst and src&dst) or bool(principal.get("cross_department_messaging") is True)
    def send(self,*,token:str,message_id:str,recipient_id:str,message_type:str,priority:str,
             subject:str,body:str,correlation_id:str|None=None,evidence_refs:list[str]|None=None)->dict[str,Any]:
        p=self._principal(token);sender=p["actor_id"]
        if not _ID.fullmatch(message_id) or not _ID.fullmatch(recipient_id):raise ValueError("Invalid message identity")
        if correlation_id is not None and not _ID.fullmatch(correlation_id):raise ValueError("Invalid correlation ID")
        if message_type not in _TYPES or priority not in _PRIORITIES:raise ValueError("Invalid message type or priority")
        if not isinstance(subject,str) or not subject.strip() or len(subject)>240 or not isinstance(body,str) or not body.strip() or len(body)>self.max_body_chars:
            raise ValueError("Message subject/body is empty or exceeds policy limits")
        refs=evidence_refs or []
        if not isinstance(refs,list) or len(refs)>30 or any(not isinstance(x,str) or not x.strip() or len(x)>500 for x in refs):
            raise ValueError("Invalid evidence references")
        directory=self.agent_directory()
        if recipient_id=="JARVIS":
            # JARVIS is a virtual Founder Direct Line endpoint, not an agent profile
            # or worker. Only the constitutional FGT Owner may create its
            # digest-bound source request; no agent inbox or runtime session is implied.
            if self.owner_id!="FGT" or p.get("role")!="OWNER" or sender!="FGT":
                raise CoordinationDenied("Only constitutional FGT Owner may address JARVIS")
            if message_type!="MESSAGE" or (correlation_id is not None and correlation_id!=message_id):
                raise ValueError("JARVIS accepts only isolated Founder Direct Line MESSAGE records")
        else:
            if recipient_id!=self.owner_id and recipient_id not in directory:raise ValueError("Unknown recipient")
            if not self._can_reach(p,recipient_id,directory):raise CoordinationDenied("Recipient is outside this principal's communication compartments")
        thread=correlation_id or message_id
        payload={"correlation_id":thread,"sender_id":sender,"recipient_id":recipient_id,
            "message_type":message_type,"priority":priority,"subject":subject,"body":body,
            "evidence_refs":refs}
        digest=hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
        now=utc_now()
        with sqlite3.connect(self.database,timeout=10) as db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            existing=db.execute("""SELECT correlation_id,sender_id,recipient_id,message_type,priority,
                subject,body,evidence_json,created_at,status,payload_digest,delivery_status
                FROM coordination_messages WHERE message_id=?""",(message_id,)).fetchone()
            if existing is not None:
                persisted=db.execute(
                    "SELECT * FROM coordination_messages WHERE message_id=?", (message_id,)
                ).fetchone()
                self._verify_message_integrity(db, persisted)
                old_payload={"correlation_id":existing[0],"sender_id":existing[1],
                    "recipient_id":existing[2],"message_type":existing[3],"priority":existing[4],
                    "subject":existing[5],"body":existing[6],"evidence_refs":json.loads(existing[7])}
                old_digest=existing[10] or hashlib.sha256(canonical_json(old_payload).encode("utf-8")).hexdigest()
                if old_digest!=digest:
                    raise CoordinationDenied("Message ID replayed with different content or destination")
                return {"message_id":message_id,"correlation_id":existing[0],"sender_id":existing[1],
                    "recipient_id":existing[2],"message_type":existing[3],"priority":existing[4],
                    "status":existing[9],"delivery_status":existing[11],"created_at":existing[8],
                    "replayed":True}
            db.execute("""INSERT INTO coordination_messages
                (message_id,correlation_id,sender_id,recipient_id,message_type,priority,subject,
                 body,evidence_json,created_at,status,acknowledged_at,payload_digest,delivery_status,delivered_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,'UNREAD',NULL,?,'QUEUED',NULL)""",
                (message_id,thread,sender,recipient_id,message_type,priority,subject,body,
                 json.dumps(refs),now,digest))
            self.ledger.append_in_transaction(db,actor_id=sender,actor_version="coordination-v1",
                domain="coordination",event_type="coordination.message_sent",
                aggregate_id=message_id,correlation_id=thread,
                payload={"recipient_id":recipient_id,"message_type":message_type,
                         "priority":priority,"subject":subject,"evidence_count":len(refs),
                         "payload_digest":digest})
        return {"message_id":message_id,"correlation_id":thread,"sender_id":sender,
                "recipient_id":recipient_id,"message_type":message_type,"priority":priority,
                "status":"UNREAD","delivery_status":"QUEUED","created_at":now,"replayed":False}
    @staticmethod
    def _verify_message_integrity(db: sqlite3.Connection, row: sqlite3.Row) -> None:
        """Fail closed if a stored message no longer matches its send-event evidence."""
        try:
            evidence_refs = json.loads(row["evidence_json"])
            payload = {
                "correlation_id": row["correlation_id"],
                "sender_id": row["sender_id"],
                "recipient_id": row["recipient_id"],
                "message_type": row["message_type"],
                "priority": row["priority"],
                "subject": row["subject"],
                "body": row["body"],
                "evidence_refs": evidence_refs,
            }
            calculated = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
            stored = row["payload_digest"] or calculated
            if stored != calculated:
                raise ValueError("stored message digest mismatch")
            events = db.execute(
                """SELECT actor_id,correlation_id,payload_json FROM ledger_events
                   WHERE aggregate_id=? AND event_type='coordination.message_sent'""",
                (row["message_id"],),
            ).fetchall()
            if len(events) != 1:
                raise ValueError("message send-event evidence is missing or ambiguous")
            event_payload = json.loads(events[0]["payload_json"])
            if (
                events[0]["actor_id"] != row["sender_id"]
                or events[0]["correlation_id"] != row["correlation_id"]
                or not isinstance(event_payload, dict)
                or event_payload.get("payload_digest") != calculated
            ):
                raise ValueError("message does not match its send-event evidence")
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise CoordinationDenied("Stored coordination message failed integrity verification") from exc

    def inbox(self,*,token:str,limit:int=100)->list[dict[str,Any]]:
        p=self._principal(token)
        if not 1<=limit<=200:raise ValueError("limit must be 1–200")
        now=utc_now()
        with sqlite3.connect(self.database,timeout=10) as db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            pending=db.execute("""SELECT message_id,correlation_id FROM coordination_messages
                WHERE recipient_id=? AND delivery_status='QUEUED'
                ORDER BY created_at LIMIT ?""",(p["actor_id"],limit)).fetchall()
            for row in pending:
                changed=db.execute("""UPDATE coordination_messages SET delivery_status='DELIVERED',
                    delivered_at=? WHERE message_id=? AND delivery_status='QUEUED'""",
                    (now,row["message_id"])).rowcount
                if changed:
                    self.ledger.append_in_transaction(db,actor_id=p["actor_id"],
                        actor_version="coordination-v1",domain="coordination",
                        event_type="coordination.message_delivered",
                        aggregate_id=row["message_id"],correlation_id=row["correlation_id"],
                        payload={"recipient_id":p["actor_id"]})
            rows=db.execute("""SELECT * FROM coordination_messages WHERE recipient_id=?
                ORDER BY CASE priority WHEN 'CRITICAL' THEN 0 WHEN 'URGENT' THEN 1 WHEN 'HIGH' THEN 2 WHEN 'NORMAL' THEN 3 ELSE 4 END,
                created_at DESC LIMIT ?""",(p["actor_id"],limit)).fetchall()
            for row in rows:
                self._verify_message_integrity(db, row)
        result=[]
        for row in rows:
            item=dict(row);item["evidence_refs"]=json.loads(item.pop("evidence_json"));result.append(item)
        return result
    def thread(self,*,token:str,correlation_id:str,limit:int=100)->list[dict[str,Any]]:
        p=self._principal(token)
        if not _ID.fullmatch(correlation_id) or not 1<=limit<=200:raise ValueError("Invalid thread query")
        # Compartment reachability permits sending, not reading another agent's
        # conversation. A thread is visible only to principals who actually sent
        # or received at least one message in that correlation.
        with sqlite3.connect(self.database) as db:
            db.row_factory=sqlite3.Row
            rows=db.execute("""SELECT * FROM coordination_messages
                WHERE correlation_id=? AND (sender_id=? OR recipient_id=?)
                ORDER BY created_at LIMIT ?""",
                (correlation_id,p["actor_id"],p["actor_id"],limit)).fetchall()
            for row in rows:
                self._verify_message_integrity(db, row)
        out=[]
        for row in rows:
            item=dict(row)
            item["evidence_refs"]=json.loads(item.pop("evidence_json"));out.append(item)
        return out
    def acknowledge(self,*,token:str,message_id:str)->dict[str,str]:
        p=self._principal(token);now=utc_now()
        with sqlite3.connect(self.database,timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("""SELECT correlation_id,status,delivery_status FROM coordination_messages
                WHERE message_id=? AND recipient_id=?""",(message_id,p["actor_id"])).fetchone()
            if not row:raise CoordinationDenied("Message is not addressed to this principal")
            if row[1]=="ACKNOWLEDGED":
                return {"message_id":message_id,"status":"ACKNOWLEDGED","delivery_status":"ACKNOWLEDGED"}
            changed=db.execute("""UPDATE coordination_messages SET status='ACKNOWLEDGED',
                delivery_status='ACKNOWLEDGED',delivered_at=COALESCE(delivered_at,?),
                acknowledged_at=? WHERE message_id=? AND recipient_id=? AND status='UNREAD'""",
                (now,now,message_id,p["actor_id"])).rowcount
            if changed!=1:raise ValueError("Message cannot be acknowledged")
            self.ledger.append_in_transaction(db,actor_id=p["actor_id"],actor_version="coordination-v1",
                domain="coordination",event_type="coordination.message_acknowledged",
                aggregate_id=message_id,correlation_id=row[0],payload={})
        return {"message_id":message_id,"status":"ACKNOWLEDGED",
                "delivery_status":"ACKNOWLEDGED","acknowledged_at":now}
    def summary(self)->dict[str,int|str]:
        with sqlite3.connect(self.database) as db:
            total=db.execute("SELECT COUNT(*) FROM coordination_messages").fetchone()[0]
            unread=db.execute("SELECT COUNT(*) FROM coordination_messages WHERE status='UNREAD'").fetchone()[0]
            threads=db.execute("SELECT COUNT(DISTINCT correlation_id) FROM coordination_messages").fetchone()[0]
        return {"service":"AVAILABLE_IN_CODE","transport":"NOT_ATTACHED","messages":total,
                "unread":unread,"threads":threads,"retention_days":self.retention_days}
