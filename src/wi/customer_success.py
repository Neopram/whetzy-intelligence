"""Privacy-minimizing support case ledger with explicit human escalation."""
from __future__ import annotations
import json,sqlite3,uuid
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
class CustomerSuccessError(ValueError): pass
def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
class CustomerSuccessService:
 def __init__(self,database:str|Path,*,owner_sessions:Any,owner_id:str):
  if owner_sessions is None or not isinstance(owner_id,str) or not owner_id.strip(): raise ValueError("Owner authority required")
  self.database=str(database);self.sessions=owner_sessions;self.owner_id=owner_id
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with sqlite3.connect(self.database) as db:
   db.executescript("""
   CREATE TABLE IF NOT EXISTS support_cases(case_id TEXT PRIMARY KEY,customer_ref_hash TEXT NOT NULL,order_id TEXT,category TEXT NOT NULL,severity TEXT NOT NULL,status TEXT NOT NULL,summary TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS support_case_events(event_id TEXT PRIMARY KEY,case_id TEXT NOT NULL REFERENCES support_cases(case_id),actor_id TEXT NOT NULL,event_type TEXT NOT NULL,evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS support_events_no_update BEFORE UPDATE ON support_case_events BEGIN SELECT RAISE(ABORT,'support events are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS support_events_no_delete BEFORE DELETE ON support_case_events BEGIN SELECT RAISE(ABORT,'support events are immutable'); END;
   """)
 def _owner(self,token):
  ident=self.sessions.verify(token)
  if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("Owner authorization required")
  return ident
 def open_case(self,*,customer_ref_hash:str,category:str,severity:str,summary:str,order_id:str|None=None)->dict[str,Any]:
  if not isinstance(customer_ref_hash,str) or len(customer_ref_hash)!=64 or any(c not in "0123456789abcdef" for c in customer_ref_hash): raise CustomerSuccessError("Customer reference must be a SHA-256 pseudonym")
  if category not in {"BILLING","DELIVERY","PRODUCT","ACCOUNT","PRIVACY","COMPLAINT","OTHER"}: raise CustomerSuccessError("Unsupported case category")
  if severity not in {"LOW","NORMAL","HIGH","CRITICAL"}: raise CustomerSuccessError("Unsupported severity")
  if not isinstance(summary,str) or not summary.strip() or len(summary)>2000: raise CustomerSuccessError("Summary must be bounded and non-empty")
  cid="cs-"+uuid.uuid4().hex;now=_now()
  with sqlite3.connect(self.database) as db:
   db.execute("INSERT INTO support_cases VALUES(?,?,?,?,?,?,?,?,?)",(cid,customer_ref_hash,order_id,category,severity,"OPEN",summary.strip(),now,now))
   db.execute("INSERT INTO support_case_events VALUES(?,?,?,?,?,?,?)",(str(uuid.uuid4()),cid,"SYSTEM","CASE_OPENED","intake",json.dumps({"status":"OPEN"},sort_keys=True),now))
  return {"case_id":cid,"status":"OPEN","escalation_required":severity in {"HIGH","CRITICAL"} or category in {"PRIVACY","COMPLAINT"}}
 def update_case(self,*,owner_session:str,case_id:str,status:str,evidence_ref:str,decision_note:str)->dict[str,Any]:
  ident=self._owner(owner_session)
  if status not in {"IN_PROGRESS","WAITING_CUSTOMER","RESOLVED","CLOSED","ESCALATED"}: raise CustomerSuccessError("Unsupported case status")
  if not all(isinstance(x,str) and x.strip() for x in (evidence_ref,decision_note)): raise CustomerSuccessError("Decision evidence and note required")
  with sqlite3.connect(self.database) as db:
   row=db.execute("SELECT status FROM support_cases WHERE case_id=?",(case_id,)).fetchone()
   if not row: raise CustomerSuccessError("Unknown support case")
   if row[0] in {"CLOSED","RESOLVED"}: raise CustomerSuccessError("Terminal case cannot be reopened or changed")
   db.execute("UPDATE support_cases SET status=?,updated_at=? WHERE case_id=?",(status,_now(),case_id))
   db.execute("INSERT INTO support_case_events VALUES(?,?,?,?,?,?,?)",(str(uuid.uuid4()),case_id,self.owner_id,"CASE_STATUS_CHANGED",evidence_ref,json.dumps({"from":row[0],"to":status,"note":decision_note},sort_keys=True),_now()))
  return {"case_id":case_id,"status":status,"actor":self.owner_id}
