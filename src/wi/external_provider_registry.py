"""Evidence-led external provider and capability dossiers; no external access is granted."""
from __future__ import annotations
import json,re,sqlite3,uuid
from datetime import datetime,timezone
from pathlib import Path
from typing import Any

class ExternalProviderError(ValueError): pass

def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _ref(value,label,limit=256):
 if not isinstance(value,str) or not value.strip() or len(value.strip())>limit: raise ExternalProviderError(f"{label} is required and bounded")
 return value.strip()
def _utc(value,label):
 value=_ref(value,label,64)
 try: parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
 except ValueError as exc: raise ExternalProviderError(f"{label} must be ISO-8601") from exc
 if parsed.tzinfo is None or parsed.utcoffset() is None: raise ExternalProviderError(f"{label} requires an offset")
 parsed=parsed.astimezone(timezone.utc)
 if parsed<=datetime.now(timezone.utc): raise ExternalProviderError(f"{label} must be in the future")
 return parsed.isoformat(timespec="seconds")

class ExternalProviderRegistry:
 DATA_ROLES={"NONE","CONTROLLER","PROCESSOR","SUBPROCESSOR"}
 def _connect(self) -> sqlite3.Connection:
     db = sqlite3.connect(self.database, timeout=10)
     db.execute("PRAGMA foreign_keys = ON")
     db.execute("PRAGMA busy_timeout = 10000")
     return db

 def __init__(self,database:str|Path,*,owner_sessions:Any,runtime_sessions:Any,owner_id:str="FGT"):
  if owner_sessions is None or runtime_sessions is None or owner_id!="FGT": raise ValueError("Constitutional FGT Owner and runtime authorities required")
  self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions;self.owner_id=owner_id
  for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions)):
   authority_database=getattr(authority,"database",None)
   if authority_database is None or Path(authority_database).resolve()!=Path(self.database):
    raise ValueError(f"ExternalProviderRegistry and {label} must share one canonical SQLite database")
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with self._connect() as db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS external_provider_dossiers(provider_id TEXT PRIMARY KEY,display_label TEXT NOT NULL,legal_entity_ref TEXT NOT NULL,accountable_person_ref TEXT NOT NULL,jurisdiction_code TEXT NOT NULL,legal_status_ref TEXT NOT NULL,tax_status_ref TEXT NOT NULL,terms_acceptance_ref TEXT NOT NULL,privacy_review_ref TEXT NOT NULL,data_processing_role TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS external_provider_capabilities(capability_id TEXT PRIMARY KEY,provider_id TEXT NOT NULL REFERENCES external_provider_dossiers(provider_id),capability_name TEXT NOT NULL,version INTEGER NOT NULL,scope_json TEXT NOT NULL,evidence_refs_json TEXT NOT NULL,expires_at TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,UNIQUE(provider_id,capability_name,version));
   CREATE TABLE IF NOT EXISTS external_provider_reviews(review_id TEXT PRIMARY KEY,capability_id TEXT NOT NULL REFERENCES external_provider_capabilities(capability_id),reviewer_agent_id TEXT NOT NULL,decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_ref TEXT NOT NULL,created_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS external_provider_events(event_id TEXT PRIMARY KEY,provider_id TEXT NOT NULL,actor_id TEXT NOT NULL,event_type TEXT NOT NULL,evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS external_provider_events_no_update BEFORE UPDATE ON external_provider_events BEGIN SELECT RAISE(ABORT,'provider events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS external_provider_events_no_delete BEFORE DELETE ON external_provider_events BEGIN SELECT RAISE(ABORT,'provider events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS external_provider_reviews_no_update BEFORE UPDATE ON external_provider_reviews BEGIN SELECT RAISE(ABORT,'provider reviews immutable'); END;
   CREATE TRIGGER IF NOT EXISTS external_provider_reviews_no_delete BEFORE DELETE ON external_provider_reviews BEGIN SELECT RAISE(ABORT,'provider reviews immutable'); END;
   """)
   review_columns={r[1] for r in db.execute("PRAGMA table_info(external_provider_reviews)")}
   if "conflict_of_interest" not in review_columns:
    db.execute("ALTER TABLE external_provider_reviews ADD COLUMN conflict_of_interest INTEGER NOT NULL DEFAULT 1")
   if "conflict_declaration_ref" not in review_columns:
    db.execute("ALTER TABLE external_provider_reviews ADD COLUMN conflict_declaration_ref TEXT NOT NULL DEFAULT 'legacy-unverified'")
 def _owner(self,token,*,_connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Provider Owner authorization requires the consuming transaction")
  ident=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
 def _reviewer(self,token,*,_connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Provider reviewer authorization requires the consuming transaction")
  try: _,principal=self.runtime_sessions.verify(token,_connection=_connection)
  except Exception as exc: raise PermissionError("Verified internal reviewer session required") from exc
  reviewer=getattr(principal,"agent_id",None)
  departments=set(getattr(principal,"departments",()) or ())
  if not isinstance(reviewer,str) or not reviewer:
   raise PermissionError("Reviewer identity unavailable")
  if not departments.intersection({"quality-assurance","security","legal-compliance","global-audit"}):
   raise PermissionError("Reviewer must hold a qualified QA, security, legal-compliance or global-audit department")
  return reviewer
 def register_provider(self,*,owner_session,display_label,legal_entity_ref,accountable_person_ref,jurisdiction_code,legal_status_ref,tax_status_ref,terms_acceptance_ref,privacy_review_ref,data_processing_role):
  label=_ref(display_label,"Provider label",100)
  refs=[_ref(x,n) for x,n in [(legal_entity_ref,"Legal entity evidence"),(accountable_person_ref,"Accountable person evidence"),(legal_status_ref,"Legal status evidence"),(tax_status_ref,"Tax status evidence"),(terms_acceptance_ref,"Terms acceptance evidence"),(privacy_review_ref,"Privacy review evidence")]]
  jurisdiction=_ref(jurisdiction_code,"Jurisdiction",8).upper()
  if not re.fullmatch(r"[A-Z0-9-]{2,8}",jurisdiction): raise ExternalProviderError("Invalid jurisdiction code")
  if not isinstance(data_processing_role,str) or data_processing_role not in self.DATA_ROLES: raise ExternalProviderError("Unsupported data-processing role")
  pid="extp-"+uuid.uuid4().hex;now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   db.execute("INSERT INTO external_provider_dossiers VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(pid,label,*refs[:2],jurisdiction,*refs[2:],data_processing_role,"DOSSIER_RECORDED_NOT_VERIFIED",now,now))
   db.execute("INSERT INTO external_provider_events VALUES(?,?,?,?,?,?,?)",(str(uuid.uuid4()),pid,self.owner_id,"PROVIDER_DOSSIER_RECORDED",terms_acceptance_ref,json.dumps({"status":"DOSSIER_RECORDED_NOT_VERIFIED","jurisdiction":jurisdiction,"data_processing_role":data_processing_role},sort_keys=True),now))
  return {"provider_id":pid,"status":"DOSSIER_RECORDED_NOT_VERIFIED","external_identity_verified":False,"external_account_created":False,"runtime_access":"DENIED","job_authority":"DENIED","payment_rights":"DENIED"}
 def list_providers(self,*,owner_session,limit=50):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise ExternalProviderError("limit must be 1..200")
  with self._connect() as db:
   db.execute("BEGIN")
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row;rows=db.execute("SELECT provider_id,display_label,jurisdiction_code,data_processing_role,status,created_at,updated_at FROM external_provider_dossiers ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
  return [dict(x)|{"internal_agent_identity":"NEVER_ASSIGNED","external_authentication":"NOT_CONFIGURED","runtime_access":"DENIED"} for x in rows]
 def record_capability(self,*,owner_session,provider_id,capability_name,version,scope,evidence_refs,expires_at):
  name=_ref(capability_name,"Capability name",100)
  if isinstance(version,bool) or not isinstance(version,int) or version<1: raise ExternalProviderError("Version must be positive integer")
  if not isinstance(scope,dict) or set(scope)!={"allowed_tools","allowed_data_classes","deliverable_types"}: raise ExternalProviderError("Exact capability scope allowlists required")
  for key in ("allowed_tools","allowed_data_classes","deliverable_types"):
   vals=scope[key]
   if not isinstance(vals,list) or len(vals)>20 or any(not isinstance(v,str) or not v.strip() or len(v)>80 for v in vals):
    raise ExternalProviderError(f"{key} must be a bounded string list")
   if len(set(vals))!=len(vals): raise ExternalProviderError(f"{key} must not contain duplicates")
   if key=="allowed_data_classes":
    if any(v!="PUBLIC" for v in vals): raise ExternalProviderError("External provider capability is restricted to PUBLIC data only")
   elif any(not isinstance(v,str) or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,79}",v) for v in vals):
    raise ExternalProviderError(f"{key} must contain bounded identifiers without wildcards")
  if not isinstance(evidence_refs,list) or not 1<=len(evidence_refs)<=20: raise ExternalProviderError("1..20 evidence references required")
  refs=[_ref(x,"Capability evidence") for x in evidence_refs];expiry=_utc(expires_at,"Capability expiry")
  cid="cap-"+uuid.uuid4().hex;now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   provider=db.execute("SELECT status FROM external_provider_dossiers WHERE provider_id=?",(provider_id,)).fetchone()
   if not provider or provider[0]=="REVOKED": raise ExternalProviderError("Unknown or revoked provider")
   current=db.execute("SELECT MAX(version) FROM external_provider_capabilities WHERE provider_id=? AND capability_name=?",(provider_id,name)).fetchone()[0]
   if current is not None and version<=current: raise ExternalProviderError("Capability versions must increase")
   db.execute("INSERT INTO external_provider_capabilities VALUES(?,?,?,?,?,?,?,?,?,?)",(cid,provider_id,name,version,json.dumps(scope,sort_keys=True),json.dumps(refs),expiry,"DRAFT",now,now))
   db.execute("INSERT INTO external_provider_events VALUES(?,?,?,?,?,?,?)",(str(uuid.uuid4()),provider_id,self.owner_id,"CAPABILITY_DOSSIER_RECORDED",refs[0],json.dumps({"capability_id":cid,"version":version,"status":"DRAFT","expires_at":expiry},sort_keys=True),now))
  return {"capability_id":cid,"provider_id":provider_id,"version":version,"status":"DRAFT","execution_authority":"DENIED"}
 def list_capabilities(self,*,owner_session,limit=100):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise ExternalProviderError("limit must be 1..200")
  now=datetime.now(timezone.utc)
  with self._connect() as db:
   db.execute("BEGIN")
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   rows=db.execute("""SELECT c.capability_id,c.provider_id,p.display_label,c.capability_name,c.version,
     c.scope_json,c.evidence_refs_json,c.expires_at,c.status,c.created_at,c.updated_at
     FROM external_provider_capabilities c JOIN external_provider_dossiers p ON p.provider_id=c.provider_id
     ORDER BY c.created_at DESC LIMIT ?""",(limit,)).fetchall()
   output=[]
   for row in rows:
    status=row["status"]
    if status not in {"REJECTED","REVOKED"} and datetime.fromisoformat(row["expires_at"]).astimezone(timezone.utc)<=now:
     status="EXPIRED_DERIVED"
    reviews=db.execute("""SELECT reviewer_agent_id,decision,rationale,evidence_ref,conflict_of_interest,
      conflict_declaration_ref,created_at FROM external_provider_reviews WHERE capability_id=?""",
      (row["capability_id"],)).fetchall()
    output.append({"capability_id":row["capability_id"],"provider_id":row["provider_id"],
      "provider_label":row["display_label"],"capability_name":row["capability_name"],
      "version":row["version"],"scope":json.loads(row["scope_json"]),
      "evidence_refs":json.loads(row["evidence_refs_json"]),"expires_at":row["expires_at"],
      "status":status,"reviews":[dict(r) for r in reviews],
      "provider_activation":"DISABLED","execution_authority":"DENIED"})
  return output
 def review_capability(self,*,agent_token,capability_id,decision,rationale,evidence_ref,conflict_of_interest,conflict_declaration_ref):
  if not isinstance(decision,str) or decision not in {"APPROVE_DOSSIER","REJECT"}: raise ExternalProviderError("Unsupported review decision")
  if not isinstance(conflict_of_interest,bool): raise ExternalProviderError("Conflict declaration must be boolean")
  conflict_ref=_ref(conflict_declaration_ref,"Conflict-of-interest declaration")
  if conflict_of_interest and decision=="APPROVE_DOSSIER": raise ExternalProviderError("A conflicted reviewer cannot approve a capability")
  rationale=_ref(rationale,"Review rationale",1000);evidence=_ref(evidence_ref,"Review evidence");now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   reviewer=self._reviewer(agent_token,_connection=db)
   row=db.execute("SELECT c.provider_id,c.status,p.status FROM external_provider_capabilities c JOIN external_provider_dossiers p ON p.provider_id=c.provider_id WHERE c.capability_id=?",(capability_id,)).fetchone()
   if not row or row[1]!="DRAFT" or row[2]=="REVOKED": raise ExternalProviderError("Only draft capability of a non-revoked provider can be reviewed")
   db.execute("""INSERT INTO external_provider_reviews
    (review_id,capability_id,reviewer_agent_id,decision,rationale,evidence_ref,created_at,conflict_of_interest,conflict_declaration_ref)
    VALUES(?,?,?,?,?,?,?,?,?)""",(str(uuid.uuid4()),capability_id,reviewer,decision,rationale,evidence,now,int(conflict_of_interest),conflict_ref))
   status="REVIEWED_NOT_OWNER_APPROVED" if decision=="APPROVE_DOSSIER" else "REJECTED"
   db.execute("UPDATE external_provider_capabilities SET status=?,updated_at=? WHERE capability_id=?",(status,now,capability_id))
   db.execute("INSERT INTO external_provider_events VALUES(?,?,?,?,?,?,?)",(str(uuid.uuid4()),row[0],reviewer,"CAPABILITY_INDEPENDENT_REVIEWED",evidence,json.dumps({"capability_id":capability_id,"decision":decision,"status":status,"conflict_of_interest":conflict_of_interest,
    "conflict_declaration_ref":conflict_ref},sort_keys=True),now))
  return {"capability_id":capability_id,"reviewer_agent_id":reviewer,"status":status,"owner_approval_required":decision=="APPROVE_DOSSIER","execution_authority":"DENIED"}
 def approve_capability(self,*,owner_session,capability_id,approval_evidence_ref):
  evidence=_ref(approval_evidence_ref,"Founder approval evidence");now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT provider_id,status,expires_at FROM external_provider_capabilities WHERE capability_id=?",(capability_id,)).fetchone()
   if not row or row[1]!="REVIEWED_NOT_OWNER_APPROVED": raise ExternalProviderError("Independent positive review required")
   if datetime.fromisoformat(row[2]).astimezone(timezone.utc)<=datetime.now(timezone.utc):
    db.execute("UPDATE external_provider_capabilities SET status='EXPIRED',updated_at=? WHERE capability_id=?",(now,capability_id));raise ExternalProviderError("Capability dossier expired")
   status=db.execute("SELECT status FROM external_provider_dossiers WHERE provider_id=?",(row[0],)).fetchone()[0]
   if status!="DOSSIER_RECORDED_NOT_VERIFIED": raise ExternalProviderError("Provider dossier is not in review state")
   db.execute("UPDATE external_provider_capabilities SET status='OWNER_APPROVED_NOT_AUTHORIZED',updated_at=? WHERE capability_id=?",(now,capability_id))
   db.execute("INSERT INTO external_provider_events VALUES(?,?,?,?,?,?,?)",(str(uuid.uuid4()),row[0],self.owner_id,"CAPABILITY_OWNER_APPROVED_NOT_AUTHORIZED",evidence,json.dumps({"capability_id":capability_id,"status":"OWNER_APPROVED_NOT_AUTHORIZED"},sort_keys=True),now))
  return {"capability_id":capability_id,"status":"OWNER_APPROVED_NOT_AUTHORIZED","provider_activation":"DISABLED","job_authority":"DENIED"}
 def revoke_provider(self,*,owner_session,provider_id,evidence_ref,reason):
  evidence=_ref(evidence_ref,"Revocation evidence");reason=_ref(reason,"Revocation reason",500);now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT status FROM external_provider_dossiers WHERE provider_id=?",(provider_id,)).fetchone()
   if not row: raise ExternalProviderError("Unknown provider")
   db.execute("UPDATE external_provider_dossiers SET status='REVOKED',updated_at=? WHERE provider_id=?",(now,provider_id))
   db.execute("UPDATE external_provider_capabilities SET status='REVOKED',updated_at=? WHERE provider_id=? AND status!='REJECTED'",(now,provider_id))
   db.execute("INSERT INTO external_provider_events VALUES(?,?,?,?,?,?,?)",(str(uuid.uuid4()),provider_id,self.owner_id,"PROVIDER_REVOKED",evidence,json.dumps({"reason":reason,"previous_status":row[0]},sort_keys=True),now))
  return {"provider_id":provider_id,"status":"REVOKED","capabilities_revoked":True,"runtime_access":"DENIED","job_authority":"DENIED","payment_rights":"DENIED"}
