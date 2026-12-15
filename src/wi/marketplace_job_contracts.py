"""Zero-budget external marketplace job contracts; no job activation or provider execution."""
from __future__ import annotations
import json,re,sqlite3,uuid
from datetime import datetime,timezone
from pathlib import Path
from typing import Any

class MarketplaceJobError(ValueError): pass
def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _ref(v,label,limit=500):
 if not isinstance(v,str) or not v.strip() or len(v.strip())>limit: raise MarketplaceJobError(f"{label} is required and bounded")
 if re.search(r"(?i)\\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,}\\b",v) or re.search(r"(?<!\\w)(?:\\+?\\d[\\d .()/-]{6,}\\d)(?!\\w)",v):
  raise MarketplaceJobError(f"{label} must not contain direct contact data")
 return v.strip()

class MarketplaceJobContracts:
 def _connect(self) -> sqlite3.Connection:
     db = sqlite3.connect(self.database, timeout=10)
     db.execute("PRAGMA foreign_keys = ON")
     db.execute("PRAGMA busy_timeout = 10000")
     return db

 def __init__(self,database:str|Path,*,owner_sessions:Any,provider_registry:Any,owner_id:str="FGT"):
  if owner_sessions is None or provider_registry is None or owner_id!="FGT": raise ValueError("FGT Owner and provider registry required")
  self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions;self.providers=provider_registry;self.owner_id=owner_id
  owner_database=getattr(owner_sessions,"database",None)
  provider_database=getattr(provider_registry,"database",None)
  if owner_database is None or Path(owner_database).resolve()!=Path(self.database):
   raise ValueError("MarketplaceJobContracts and OwnerSessionAuthority must share one canonical SQLite database")
  if provider_database is None or Path(provider_database).resolve()!=Path(self.database):
   raise ValueError("MarketplaceJobContracts and ExternalProviderRegistry must share one canonical SQLite database")
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with self._connect() as db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS marketplace_job_contracts(
    job_id TEXT PRIMARY KEY,provider_id TEXT NOT NULL,capability_id TEXT NOT NULL,capability_version INTEGER NOT NULL,
    title TEXT NOT NULL,task_scope_json TEXT NOT NULL,deliverable_types_json TEXT NOT NULL,
    acceptance_criteria_json TEXT NOT NULL,allowed_tools_json TEXT NOT NULL,allowed_data_classes_json TEXT NOT NULL,
    deadline TEXT NOT NULL,budget_minor INTEGER NOT NULL CHECK(budget_minor=0),currency TEXT NOT NULL CHECK(currency='EUR'),
    confidentiality_ref TEXT NOT NULL,ip_license_ref TEXT NOT NULL,cancellation_ref TEXT NOT NULL,
    stop_rights INTEGER NOT NULL CHECK(stop_rights=1),status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS marketplace_job_events(
    event_id TEXT PRIMARY KEY,job_id TEXT NOT NULL REFERENCES marketplace_job_contracts(job_id),
    actor_id TEXT NOT NULL,event_type TEXT NOT NULL,evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS marketplace_job_events_no_update BEFORE UPDATE ON marketplace_job_events BEGIN SELECT RAISE(ABORT,'job events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS marketplace_job_events_no_delete BEFORE DELETE ON marketplace_job_events BEGIN SELECT RAISE(ABORT,'job events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS marketplace_job_contracts_scope_immutable
   BEFORE UPDATE OF provider_id,capability_id,capability_version,title,task_scope_json,deliverable_types_json,
    acceptance_criteria_json,allowed_tools_json,allowed_data_classes_json,deadline,budget_minor,currency,
    confidentiality_ref,ip_license_ref,cancellation_ref,stop_rights
   ON marketplace_job_contracts BEGIN SELECT RAISE(ABORT,'job contract terms are immutable'); END;
   """)
 def _owner(self,token,*,_connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Marketplace job Owner authorization requires the consuming transaction")
  ident=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
 def create_draft(self,*,owner_session,provider_id,capability_id,title,task_scope,deliverable_types,
  acceptance_criteria,deadline,budget_minor,currency,confidentiality_ref,ip_license_ref,cancellation_ref):
  title=_ref(title,"Job title",120);scope=_ref(task_scope,"Task scope",2000)
  if currency!="EUR" or isinstance(budget_minor,bool) or budget_minor!=0: raise MarketplaceJobError("Only EUR 0 job drafts are permitted")
  if not isinstance(deliverable_types,list) or not 1<=len(deliverable_types)<=10: raise MarketplaceJobError("1..10 deliverable types required")
  if any(not isinstance(x,str) or not x.strip() or len(x)>100 for x in deliverable_types) or len(set(deliverable_types))!=len(deliverable_types): raise MarketplaceJobError("Deliverable types must be bounded and unique")
  if not isinstance(acceptance_criteria,list) or not 1<=len(acceptance_criteria)<=20: raise MarketplaceJobError("1..20 acceptance criteria required")
  criteria=[_ref(x,"Acceptance criterion",500) for x in acceptance_criteria]
  try: due=datetime.fromisoformat(_ref(deadline,"Deadline",64).replace("Z","+00:00"))
  except ValueError as exc: raise MarketplaceJobError("Deadline must be ISO-8601") from exc
  if due.tzinfo is None or due.astimezone(timezone.utc)<=datetime.now(timezone.utc): raise MarketplaceJobError("Deadline must be future and offset-aware")
  confidentiality=_ref(confidentiality_ref,"Confidentiality terms reference")
  ip_terms=_ref(ip_license_ref,"IP/license terms reference")
  cancellation=_ref(cancellation_ref,"Cancellation/stop terms reference")
  job_id="job-"+uuid.uuid4().hex;now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   cap=db.execute("""SELECT c.version,c.scope_json,c.status,c.expires_at,p.status
    FROM external_provider_capabilities c JOIN external_provider_dossiers p ON p.provider_id=c.provider_id
    WHERE c.capability_id=? AND c.provider_id=?""",(capability_id,provider_id)).fetchone()
   if not cap or cap[2]!="OWNER_APPROVED_NOT_AUTHORIZED" or cap[4]!="DOSSIER_RECORDED_NOT_VERIFIED":
    raise MarketplaceJobError("Capability/provider dossier is not in the required FGT-reviewed state")
   if datetime.fromisoformat(cap[3]).astimezone(timezone.utc)<=datetime.now(timezone.utc):
    raise MarketplaceJobError("Capability dossier has expired")
   cap_scope=json.loads(cap[1])
   if not set(deliverable_types).issubset(set(cap_scope["deliverable_types"])):
    raise MarketplaceJobError("Deliverables exceed the capability dossier")
   db.execute("""INSERT INTO marketplace_job_contracts VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
    (job_id,provider_id,capability_id,cap[0],title,scope,json.dumps(deliverable_types),
     json.dumps(criteria),json.dumps(cap_scope["allowed_tools"]),json.dumps(cap_scope["allowed_data_classes"]),
     due.astimezone(timezone.utc).isoformat(timespec="seconds"),0,"EUR",confidentiality,ip_terms,cancellation,1,
     "DRAFT_NOT_AUTHORIZED",now,now))
   db.execute("INSERT INTO marketplace_job_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),job_id,self.owner_id,"JOB_DRAFT_RECORDED",confidentiality,
     json.dumps({"status":"DRAFT_NOT_AUTHORIZED","budget_minor":0,"execution":"DISABLED"},sort_keys=True),now))
  return {"job_id":job_id,"status":"DRAFT_NOT_AUTHORIZED","budget_eur":0,"execution":"DISABLED","provider_contact":"DISABLED"}
 def approve_draft(self,*,owner_session,job_id,approval_evidence_ref):
  evidence=_ref(approval_evidence_ref,"Founder approval evidence");now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT provider_id,capability_id,status FROM marketplace_job_contracts WHERE job_id=?",(job_id,)).fetchone()
   if not row or row[2]!="DRAFT_NOT_AUTHORIZED": raise MarketplaceJobError("Only draft jobs may be approved")
   cap=db.execute("""SELECT c.status,c.expires_at,p.status FROM external_provider_capabilities c
    JOIN external_provider_dossiers p ON p.provider_id=c.provider_id WHERE c.capability_id=? AND c.provider_id=?""",(row[1],row[0])).fetchone()
   if not cap or cap[0]!="OWNER_APPROVED_NOT_AUTHORIZED" or cap[2]!="DOSSIER_RECORDED_NOT_VERIFIED" or datetime.fromisoformat(cap[1]).astimezone(timezone.utc)<=datetime.now(timezone.utc):
    raise MarketplaceJobError("Capability/provider dossier is expired, revoked or invalid")
   db.execute("UPDATE marketplace_job_contracts SET status='OWNER_APPROVED_NOT_ACTIVATED',updated_at=? WHERE job_id=?",(now,job_id))
   db.execute("INSERT INTO marketplace_job_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),job_id,self.owner_id,"JOB_DRAFT_OWNER_APPROVED_NOT_ACTIVATED",evidence,
     json.dumps({"status":"OWNER_APPROVED_NOT_ACTIVATED","activation":"DISABLED"},sort_keys=True),now))
  return {"job_id":job_id,"status":"OWNER_APPROVED_NOT_ACTIVATED","activation":"DISABLED","external_contact":"DISABLED"}
 def list_jobs(self,*,owner_session,limit=50):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise MarketplaceJobError("limit must be 1..200")
  with self._connect() as db:
   db.execute("BEGIN")
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   rows=db.execute("""SELECT job_id,provider_id,capability_id,capability_version,title,task_scope_json,
    deliverable_types_json,acceptance_criteria_json,allowed_tools_json,allowed_data_classes_json,
    deadline,budget_minor,currency,status,created_at,updated_at FROM marketplace_job_contracts
    ORDER BY created_at DESC LIMIT ?""",(limit,)).fetchall()
   result=[]
   for row in rows:
    events=db.execute("SELECT actor_id,event_type,evidence_ref,payload_json,occurred_at FROM marketplace_job_events WHERE job_id=? ORDER BY occurred_at",(row["job_id"],)).fetchall()
    item=dict(row);item["task_scope"]=item.pop("task_scope_json");item["deliverable_types"]=json.loads(item.pop("deliverable_types_json"))
    item["acceptance_criteria"]=json.loads(item.pop("acceptance_criteria_json"));item["allowed_tools"]=json.loads(item.pop("allowed_tools_json"))
    item["allowed_data_classes"]=json.loads(item.pop("allowed_data_classes_json"));item["events"]=[dict(x) for x in events]
    item.update({"budget_eur":0,"execution":"DISABLED","provider_contact":"DISABLED","payments":"DISABLED"})
    result.append(item)
  return result
 def cancel_draft(self,*,owner_session,job_id,evidence_ref,reason):
  evidence=_ref(evidence_ref,"Cancellation evidence");reason=_ref(reason,"Cancellation reason",500);now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT status FROM marketplace_job_contracts WHERE job_id=?",(job_id,)).fetchone()
   if not row or row[0] not in {"DRAFT_NOT_AUTHORIZED","OWNER_APPROVED_NOT_ACTIVATED"}: raise MarketplaceJobError("Only unactivated job drafts can be cancelled")
   db.execute("UPDATE marketplace_job_contracts SET status='CANCELLED',updated_at=? WHERE job_id=?",(now,job_id))
   db.execute("INSERT INTO marketplace_job_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),job_id,self.owner_id,"JOB_DRAFT_CANCELLED",evidence,json.dumps({"reason":reason},sort_keys=True),now))
  return {"job_id":job_id,"status":"CANCELLED","execution":"NEVER_ACTIVATED"}
