"""Independent deliverable assurance and dispute records; no work is dispatched or paid."""
from __future__ import annotations
import hashlib,json,sqlite3,uuid
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from contextlib import closing

class MarketplaceAssuranceError(ValueError): pass
def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _ref(v,label,limit=500):
 if not isinstance(v,str) or not v.strip() or len(v.strip())>limit: raise MarketplaceAssuranceError(f"{label} is required and bounded")
 return v.strip()

class MarketplaceDeliverableAssurance:
 def __init__(self,database:str|Path,*,owner_sessions:Any,runtime_sessions:Any,owner_id:str="FGT"):
  if owner_sessions is None or runtime_sessions is None or owner_id!="FGT": raise ValueError("FGT Owner and runtime authorities required")
  self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions;self.owner_id=owner_id
  for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions)):
   authority_database=getattr(authority,"database",None)
   if authority_database is None or Path(authority_database).resolve()!=Path(self.database):
    raise ValueError(f"MarketplaceDeliverableAssurance and {label} must share one canonical SQLite database")
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with closing(sqlite3.connect(self.database)) as db, db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS marketplace_submissions(
    submission_id TEXT PRIMARY KEY,job_id TEXT NOT NULL,provider_id TEXT NOT NULL,capability_id TEXT NOT NULL,
    submission_ref TEXT NOT NULL,artifact_sha256 TEXT NOT NULL,evidence_refs_json TEXT NOT NULL,
    status TEXT NOT NULL,recorded_by TEXT NOT NULL,recorded_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS marketplace_deliverable_reviews(
    review_id TEXT PRIMARY KEY,submission_id TEXT NOT NULL,reviewer_agent_id TEXT NOT NULL,
    decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_ref TEXT NOT NULL,
    conflict_of_interest INTEGER NOT NULL,conflict_declaration_ref TEXT NOT NULL,created_at TEXT NOT NULL,
    UNIQUE(submission_id,reviewer_agent_id));
   CREATE TABLE IF NOT EXISTS marketplace_disputes(
    dispute_id TEXT PRIMARY KEY,submission_id TEXT NOT NULL,category TEXT NOT NULL,
    reason TEXT NOT NULL,evidence_ref TEXT NOT NULL,status TEXT NOT NULL,
    resolution TEXT,resolution_evidence_ref TEXT,resolved_by TEXT,created_at TEXT NOT NULL,resolved_at TEXT);
   CREATE TABLE IF NOT EXISTS marketplace_assurance_events(
    event_id TEXT PRIMARY KEY,aggregate_id TEXT NOT NULL,actor_id TEXT NOT NULL,event_type TEXT NOT NULL,
    evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS marketplace_submissions_no_update BEFORE UPDATE ON marketplace_submissions BEGIN SELECT RAISE(ABORT,'submissions immutable'); END;
   CREATE TRIGGER IF NOT EXISTS marketplace_submissions_no_delete BEFORE DELETE ON marketplace_submissions BEGIN SELECT RAISE(ABORT,'submissions immutable'); END;
   CREATE TRIGGER IF NOT EXISTS marketplace_reviews_no_update BEFORE UPDATE ON marketplace_deliverable_reviews BEGIN SELECT RAISE(ABORT,'reviews immutable'); END;
   CREATE TRIGGER IF NOT EXISTS marketplace_reviews_no_delete BEFORE DELETE ON marketplace_deliverable_reviews BEGIN SELECT RAISE(ABORT,'reviews immutable'); END;
   CREATE TRIGGER IF NOT EXISTS marketplace_assurance_events_no_update BEFORE UPDATE ON marketplace_assurance_events BEGIN SELECT RAISE(ABORT,'assurance events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS marketplace_assurance_events_no_delete BEFORE DELETE ON marketplace_assurance_events BEGIN SELECT RAISE(ABORT,'assurance events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS marketplace_disputes_core_immutable
   BEFORE UPDATE OF submission_id,category,reason,evidence_ref,created_at ON marketplace_disputes
   BEGIN SELECT RAISE(ABORT,'dispute evidence immutable'); END;
   CREATE TRIGGER IF NOT EXISTS marketplace_disputes_no_delete
   BEFORE DELETE ON marketplace_disputes BEGIN SELECT RAISE(ABORT,'disputes immutable'); END;
   """)
 def _owner(self,token,*,_connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Marketplace assurance Owner authorization requires the consuming transaction")
  ident=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
 def _reviewer(self,token,*,_connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Marketplace assurance reviewer authorization requires the consuming transaction")
  try: _,principal=self.runtime_sessions.verify(token,_connection=_connection)
  except Exception as exc: raise PermissionError("Verified reviewer session required") from exc
  reviewer=getattr(principal,"agent_id",None);departments=set(getattr(principal,"departments",()) or ())
  if not isinstance(reviewer,str) or not reviewer or not departments.intersection({"quality-assurance","security","legal-compliance","global-audit"}):
   raise PermissionError("Qualified independent reviewer required")
  return reviewer
 def list_assurance(self,*,owner_session,limit=50):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise MarketplaceAssuranceError("limit must be 1..200")
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN")
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   submissions=db.execute("SELECT submission_id,job_id,provider_id,capability_id,submission_ref,artifact_sha256,evidence_refs_json,status,recorded_by,recorded_at FROM marketplace_submissions ORDER BY recorded_at DESC LIMIT ?",(limit,)).fetchall()
   result=[]
   for row in submissions:
    item=dict(row);item["evidence_refs"]=json.loads(item.pop("evidence_refs_json"))
    item["reviews"]=[dict(x) for x in db.execute("SELECT reviewer_agent_id,decision,rationale,evidence_ref,conflict_of_interest,conflict_declaration_ref,created_at FROM marketplace_deliverable_reviews WHERE submission_id=? ORDER BY created_at",(row["submission_id"],)).fetchall()]
    item["disputes"]=[dict(x) for x in db.execute("SELECT dispute_id,category,reason,evidence_ref,status,resolution,resolution_evidence_ref,resolved_by,created_at,resolved_at FROM marketplace_disputes WHERE submission_id=? ORDER BY created_at",(row["submission_id"],)).fetchall()]
    result.append(item)
  return {"submissions":result,"acceptance":"NOT_GRANTED_BY_REVIEW_ALONE","payments":"DISABLED"}
 def record_submission(self,*,owner_session,job_id,submission_ref,artifact_sha256,evidence_refs):
  submission_ref=_ref(submission_ref,"Submission evidence reference")
  if not isinstance(artifact_sha256,str) or len(artifact_sha256)!=64 or any(c not in "0123456789abcdef" for c in artifact_sha256):
   raise MarketplaceAssuranceError("Artifact digest must be lowercase SHA-256")
  if not isinstance(evidence_refs,list) or not 1<=len(evidence_refs)<=20: raise MarketplaceAssuranceError("1..20 submission evidence references required")
  refs=[_ref(x,"Submission evidence") for x in evidence_refs]
  sid="sub-"+uuid.uuid4().hex;now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   job=db.execute("SELECT provider_id,capability_id,status FROM marketplace_job_contracts WHERE job_id=?",(job_id,)).fetchone()
   if not job: raise MarketplaceAssuranceError("Unknown marketplace job")
   if job[2]!="ACTIVE": raise MarketplaceAssuranceError("Submission blocked: marketplace job is not ACTIVE; no provider work has been authorized")
   db.execute("INSERT INTO marketplace_submissions VALUES(?,?,?,?,?,?,?,?,?,?)",
    (sid,job_id,job[0],job[1],submission_ref,artifact_sha256,json.dumps(refs),"SUBMITTED_NOT_ACCEPTED",self.owner_id,now))
   db.execute("INSERT INTO marketplace_assurance_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),sid,self.owner_id,"DELIVERABLE_SUBMISSION_RECORDED",submission_ref,
     json.dumps({"artifact_sha256":artifact_sha256,"status":"SUBMITTED_NOT_ACCEPTED"},sort_keys=True),now))
  return {"submission_id":sid,"status":"SUBMITTED_NOT_ACCEPTED","acceptance":"NOT_GRANTED"}
 def review_submission(self,*,agent_token,submission_id,decision,rationale,evidence_ref,conflict_of_interest,conflict_declaration_ref):
  if not isinstance(decision,str) or decision not in {"ACCEPT","REJECT","REQUEST_CHANGES"}: raise MarketplaceAssuranceError("Unsupported deliverable decision")
  if not isinstance(conflict_of_interest,bool): raise MarketplaceAssuranceError("Conflict declaration must be boolean")
  conflict_ref=_ref(conflict_declaration_ref,"Conflict declaration");rationale=_ref(rationale,"Review rationale");evidence=_ref(evidence_ref,"Review evidence")
  if conflict_of_interest and decision=="ACCEPT": raise MarketplaceAssuranceError("Conflicted reviewer cannot accept deliverables")
  now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   reviewer=self._reviewer(agent_token,_connection=db)
   row=db.execute("""SELECT s.job_id,s.capability_id,s.status,j.provider_id
    FROM marketplace_submissions s JOIN marketplace_job_contracts j ON j.job_id=s.job_id
    WHERE s.submission_id=?""",(submission_id,)).fetchone()
   if not row or row[2]!="SUBMITTED_NOT_ACCEPTED": raise MarketplaceAssuranceError("Submission is unknown or already reviewed")
   capability_review=db.execute("""SELECT 1 FROM external_provider_reviews
    WHERE capability_id=? AND reviewer_agent_id=?""",(row[1],reviewer)).fetchone()
   if capability_review: raise MarketplaceAssuranceError("Capability reviewer cannot review the same provider's deliverable")
   db.execute("INSERT INTO marketplace_deliverable_reviews VALUES(?,?,?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),submission_id,reviewer,decision,rationale,evidence,int(conflict_of_interest),conflict_ref,now))
   db.execute("INSERT INTO marketplace_assurance_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),submission_id,reviewer,"DELIVERABLE_INDEPENDENTLY_REVIEWED",evidence,
     json.dumps({"decision":decision,"conflict_of_interest":conflict_of_interest,
     "conflict_declaration_ref":conflict_ref},sort_keys=True),now))
  return {"submission_id":submission_id,"reviewer_agent_id":reviewer,"decision":decision,
   "acceptance":"NOT_GRANTED","payment":"DISABLED"}
 def open_dispute(self,*,owner_session,submission_id,category,reason,evidence_ref):
  if not isinstance(category,str) or category not in {"QUALITY","SCOPE","IP_RIGHTS","PRIVACY","INTEGRITY","DEADLINE","OTHER"}:
   raise MarketplaceAssuranceError("Unsupported dispute category")
  reason=_ref(reason,"Dispute reason");evidence=_ref(evidence_ref,"Dispute evidence");did="dis-"+uuid.uuid4().hex;now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT status FROM marketplace_submissions WHERE submission_id=?",(submission_id,)).fetchone()
   if not row: raise MarketplaceAssuranceError("Unknown submission")
   db.execute("INSERT INTO marketplace_disputes VALUES(?,?,?,?,?,'OPEN',NULL,NULL,NULL,?,NULL)",
    (did,submission_id,category,reason,evidence,now))
   db.execute("INSERT INTO marketplace_assurance_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),did,self.owner_id,"DISPUTE_OPENED",evidence,json.dumps({"submission_id":submission_id,"category":category},sort_keys=True),now))
  return {"dispute_id":did,"status":"OPEN","resolution":"PENDING_FGT_DECISION"}
 def resolve_dispute(self,*,owner_session,dispute_id,resolution,evidence_ref,rationale):
  if not isinstance(resolution,str) or resolution not in {"UPHOLD","REJECT","REQUIRE_REWORK","CLOSE_NO_FINDING"}:
   raise MarketplaceAssuranceError("Unsupported dispute resolution")
  evidence=_ref(evidence_ref,"Resolution evidence");rationale=_ref(rationale,"Resolution rationale");now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT status FROM marketplace_disputes WHERE dispute_id=?",(dispute_id,)).fetchone()
   if not row or row[0]!="OPEN": raise MarketplaceAssuranceError("Dispute is unknown or already resolved")
   db.execute("UPDATE marketplace_disputes SET status='RESOLVED',resolution=?,resolution_evidence_ref=?,resolved_by=?,resolved_at=? WHERE dispute_id=?",
    (resolution,evidence,self.owner_id,now,dispute_id))
   db.execute("INSERT INTO marketplace_assurance_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),dispute_id,self.owner_id,"DISPUTE_RESOLVED",evidence,
     json.dumps({"resolution":resolution,"rationale":rationale},sort_keys=True),now))
  return {"dispute_id":dispute_id,"status":"RESOLVED","resolution":resolution,"actor":self.owner_id}
