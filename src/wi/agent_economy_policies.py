"""Versioned, FGT-controlled policy registry for non-financial recognition simulations."""
from __future__ import annotations
import json,sqlite3,uuid
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from contextlib import closing

class AgentEconomyPolicyError(ValueError): pass
def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _ref(v,label):
 if not isinstance(v,str) or not v.strip() or len(v.strip())>256: raise AgentEconomyPolicyError(f"{label} is required and bounded")
 return v.strip()

class AgentEconomyPolicyRegistry:
 def __init__(self,database:str|Path,*,owner_sessions:Any,owner_id:str="FGT"):
  if owner_sessions is None or owner_id!="FGT": raise ValueError("FGT Owner authority required")
  self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions;self.owner_id=owner_id
  authority_database=getattr(owner_sessions,"database",None)
  if (authority_database is None or Path(authority_database).resolve()!=Path(self.database).resolve()
      or getattr(owner_sessions,"owner_id",None)!=owner_id):
   raise ValueError("AgentEconomyPolicyRegistry and canonical FGT OwnerSessionAuthority must share one database and identity")
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with closing(sqlite3.connect(self.database)) as db, db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS agent_economy_policies(
    policy_id TEXT PRIMARY KEY,policy_name TEXT NOT NULL,version INTEGER NOT NULL,
    max_agent_share_percent INTEGER NOT NULL,min_assessments INTEGER NOT NULL,
    minimum_sample_size INTEGER NOT NULL,policy_evidence_ref TEXT NOT NULL,
    supersedes_policy_id TEXT,recognition_type TEXT NOT NULL CHECK(recognition_type='NON_FINANCIAL_RECOGNITION_ONLY'),
    transferable INTEGER NOT NULL CHECK(transferable=0),tokenization INTEGER NOT NULL CHECK(tokenization=0),
    financial_value_minor INTEGER NOT NULL CHECK(financial_value_minor=0),
    permission_grants INTEGER NOT NULL CHECK(permission_grants=0),
    status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,
    UNIQUE(policy_name,version));
   CREATE TABLE IF NOT EXISTS agent_economy_policy_events(
    event_id TEXT PRIMARY KEY,policy_id TEXT NOT NULL,actor_id TEXT NOT NULL,event_type TEXT NOT NULL,
    evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS agent_economy_policy_terms_immutable
   BEFORE UPDATE OF policy_name,version,max_agent_share_percent,min_assessments,minimum_sample_size,
    policy_evidence_ref,supersedes_policy_id,recognition_type,transferable,tokenization,
    financial_value_minor,permission_grants ON agent_economy_policies
   BEGIN SELECT RAISE(ABORT,'economy policy terms immutable'); END;
   CREATE TRIGGER IF NOT EXISTS agent_economy_policy_events_no_update
   BEFORE UPDATE ON agent_economy_policy_events BEGIN SELECT RAISE(ABORT,'policy events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS agent_economy_policy_events_no_delete
   BEFORE DELETE ON agent_economy_policy_events BEGIN SELECT RAISE(ABORT,'policy events immutable'); END;
   """)
 def _owner(self,token,*,_connection=None):
  if _connection is not None and not _connection.in_transaction:
   raise PermissionError("Owner authorization must use the active caller transaction")
  ident=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
  return ident
 def create_policy(self,*,owner_session,policy_name,version,max_agent_share_percent,min_assessments,minimum_sample_size,policy_evidence_ref,supersedes_policy_id=None):
  identity=self._owner(owner_session);name=_ref(policy_name,"Policy name");evidence=_ref(policy_evidence_ref,"Policy evidence")
  for value,label,low,high in [(version,"version",1,10000),(max_agent_share_percent,"max share",10,100),(min_assessments,"minimum assessments",1,1000),(minimum_sample_size,"minimum sample size",1,10000)]:
   if isinstance(value,bool) or not isinstance(value,int) or not low<=value<=high: raise AgentEconomyPolicyError(f"{label} out of bounds")
  supersedes=_ref(supersedes_policy_id,"Superseded policy ID") if supersedes_policy_id else None
  pid="aep-"+uuid.uuid4().hex;now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   transaction_identity=self._owner(owner_session,_connection=db)
   if transaction_identity.nonce!=identity.nonce: raise PermissionError("Owner session changed or was revoked before economy policy creation commit")
   identity=transaction_identity
   current=db.execute("SELECT MAX(version) FROM agent_economy_policies WHERE policy_name=?",(name,)).fetchone()[0]
   if current is not None and version<=current: raise AgentEconomyPolicyError("Policy versions must increase monotonically")
   if supersedes:
    prior=db.execute("SELECT policy_name,version FROM agent_economy_policies WHERE policy_id=?",(supersedes,)).fetchone()
    if not prior or prior[0]!=name or prior[1]>=version: raise AgentEconomyPolicyError("Superseded policy must be an earlier version of the same policy")
   db.execute("INSERT INTO agent_economy_policies VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
    (pid,name,version,max_agent_share_percent,min_assessments,minimum_sample_size,evidence,supersedes,
     "NON_FINANCIAL_RECOGNITION_ONLY",0,0,0,0,"DRAFT",now,now))
   db.execute("INSERT INTO agent_economy_policy_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),pid,self.owner_id,"POLICY_DRAFT_RECORDED",evidence,
     json.dumps({"version":version,"status":"DRAFT","financial_value_minor":0,"transferable":False},sort_keys=True),now))
  return {"policy_id":pid,"policy_name":name,"version":version,"status":"DRAFT",
   "recognition_type":"NON_FINANCIAL_RECOGNITION_ONLY","financial_value":None,"transferable":False}
 def approve_for_simulation(self,*,owner_session,policy_id,approval_evidence_ref):
  identity=self._owner(owner_session);evidence=_ref(approval_evidence_ref,"Founder approval evidence");now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   transaction_identity=self._owner(owner_session,_connection=db)
   if transaction_identity.nonce!=identity.nonce: raise PermissionError("Owner session changed or was revoked before economy policy approval commit")
   identity=transaction_identity
   row=db.execute("SELECT policy_name,version,status FROM agent_economy_policies WHERE policy_id=?",(policy_id,)).fetchone()
   if not row or row[2]!="DRAFT": raise AgentEconomyPolicyError("Only draft policies can be approved")
   db.execute("UPDATE agent_economy_policies SET status='APPROVED_FOR_SIMULATION_ONLY',updated_at=? WHERE policy_id=?",(now,policy_id))
   db.execute("INSERT INTO agent_economy_policy_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),policy_id,self.owner_id,"POLICY_APPROVED_FOR_SIMULATION_ONLY",evidence,
     json.dumps({"status":"APPROVED_FOR_SIMULATION_ONLY","applies_to":"SIMULATION_ONLY"},sort_keys=True),now))
  return {"policy_id":policy_id,"status":"APPROVED_FOR_SIMULATION_ONLY","award_execution":"DISABLED"}
 def suspend_policy(self,*,owner_session,policy_id,evidence_ref,reason):
  identity=self._owner(owner_session);evidence=_ref(evidence_ref,"Suspension evidence");reason=_ref(reason,"Suspension reason");now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   transaction_identity=self._owner(owner_session,_connection=db)
   if transaction_identity.nonce!=identity.nonce: raise PermissionError("Owner session changed or was revoked before economy policy suspension commit")
   identity=transaction_identity
   row=db.execute("SELECT status FROM agent_economy_policies WHERE policy_id=?",(policy_id,)).fetchone()
   if not row or row[0] not in {"DRAFT","APPROVED_FOR_SIMULATION_ONLY"}: raise AgentEconomyPolicyError("Policy cannot be suspended from its current state")
   db.execute("UPDATE agent_economy_policies SET status='SUSPENDED',updated_at=? WHERE policy_id=?",(now,policy_id))
   db.execute("INSERT INTO agent_economy_policy_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),policy_id,self.owner_id,"POLICY_SUSPENDED",evidence,json.dumps({"reason":reason},sort_keys=True),now))
  return {"policy_id":policy_id,"status":"SUSPENDED","award_execution":"DISABLED"}
 def get_policy(self,*,owner_session,policy_id):
  identity=self._owner(owner_session)
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.row_factory=sqlite3.Row
   db.execute("BEGIN IMMEDIATE")
   transaction_identity=self._owner(owner_session,_connection=db)
   if transaction_identity.nonce!=identity.nonce: raise PermissionError("Owner session changed or was revoked before economy policy read")
   row=db.execute("SELECT * FROM agent_economy_policies WHERE policy_id=?",(policy_id,)).fetchone()
   if not row: raise AgentEconomyPolicyError("Unknown economy policy")
   events=db.execute("SELECT actor_id,event_type,evidence_ref,payload_json,occurred_at FROM agent_economy_policy_events WHERE policy_id=? ORDER BY occurred_at",(policy_id,)).fetchall()
  return dict(row)|{"events":[dict(x) for x in events],"award_execution":"DISABLED"}
 def list_policies(self,*,owner_session,limit=100):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise AgentEconomyPolicyError("limit must be 1..200")
  identity=self._owner(owner_session)
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.row_factory=sqlite3.Row
   db.execute("BEGIN IMMEDIATE")
   transaction_identity=self._owner(owner_session,_connection=db)
   if transaction_identity.nonce!=identity.nonce: raise PermissionError("Owner session changed or was revoked before economy policy listing")
   rows=db.execute("SELECT policy_id,policy_name,version,max_agent_share_percent,min_assessments,minimum_sample_size,supersedes_policy_id,status,created_at,updated_at FROM agent_economy_policies ORDER BY policy_name,version DESC LIMIT ?",(limit,)).fetchall()
  return [dict(x)|{"recognition_type":"NON_FINANCIAL_RECOGNITION_ONLY","transferable":False,"financial_value":None,"award_execution":"DISABLED"} for x in rows]
