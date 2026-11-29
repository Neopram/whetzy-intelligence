"""W10.9 independent internal capital/model-risk review and FGT decision journal."""
from __future__ import annotations
import hashlib,json,sqlite3,uuid,re
from datetime import datetime,timezone
from typing import Any
from pathlib import Path

class AQILRiskGovernanceError(ValueError):pass
_SHA=re.compile(r"[0-9a-f]{64}")
_REVIEW_RULES={
 "DATA_LINEAGE":{"global-audit","financial-audit"},
 "MODEL_RISK":{"global-audit","financial-audit"},
 "PORTFOLIO_RISK":{"financial-audit","global-audit"},
 "OPERATIONAL_RISK":{"compliance","global-audit"},
 "PRIVACY":{"compliance","global-audit"},
 "PAPER_EXECUTION":{"financial-audit","global-audit"},
}

class AQILRiskGovernance:
 OWNER_ID="FGT"
 def __init__(self,database:str,*,owner_sessions:Any,runtime_sessions:Any,owner_id="FGT"):
  if owner_sessions is None or runtime_sessions is None or owner_id!=self.OWNER_ID:
   raise ValueError("FGT Owner and Agent session authorities are required")
  self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions
  with sqlite3.connect(self.database) as db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS aqil_risk_reviews(
    review_id TEXT PRIMARY KEY,subject_type TEXT NOT NULL,subject_id TEXT NOT NULL,
    subject_sha256 TEXT NOT NULL,review_scope TEXT NOT NULL,decision TEXT NOT NULL,
    rationale TEXT NOT NULL,evidence_sha256 TEXT NOT NULL,conflict_of_interest INTEGER NOT NULL,
    conflict_declaration_sha256 TEXT NOT NULL,reviewer_agent_id TEXT NOT NULL,
    reviewer_department TEXT NOT NULL,reviewed_at TEXT NOT NULL,
    UNIQUE(subject_type,subject_id,review_scope,reviewer_agent_id));
   CREATE TABLE IF NOT EXISTS aqil_owner_risk_decisions(
    decision_id TEXT PRIMARY KEY,subject_type TEXT NOT NULL,subject_id TEXT NOT NULL,
    decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_sha256 TEXT NOT NULL,
    risk_veto_present INTEGER NOT NULL,created_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS aqil_risk_reviews_no_update BEFORE UPDATE ON aqil_risk_reviews
    BEGIN SELECT RAISE(ABORT,'AQIL risk reviews are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS aqil_risk_reviews_no_delete BEFORE DELETE ON aqil_risk_reviews
    BEGIN SELECT RAISE(ABORT,'AQIL risk reviews are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS aqil_owner_risk_decisions_no_update BEFORE UPDATE ON aqil_owner_risk_decisions
    BEGIN SELECT RAISE(ABORT,'AQIL owner risk decisions are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS aqil_owner_risk_decisions_no_delete BEFORE DELETE ON aqil_owner_risk_decisions
    BEGIN SELECT RAISE(ABORT,'AQIL owner risk decisions are immutable'); END;
   """)
 def _owner(self,token):
  identity=self.owner_sessions.verify(token)
  if getattr(identity,"owner_id",None)!=self.OWNER_ID:raise PermissionError("Constitutional FGT Owner authorization required")
 def _subject_digest(self,subject_type,subject_id):
  tables={"EXPERIMENT":("aqil_experiment_manifests","experiment_id","manifest_sha256"),
   "RUN_PLAN":("aqil_research_run_plans","run_id","run_manifest_sha256"),
   "DATASET":("aqil_dataset_manifests","dataset_id","data_sha256")}
  if subject_type not in tables:raise AQILRiskGovernanceError("Unsupported review subject_type")
  table,key,digest=tables[subject_type]
  with sqlite3.connect(self.database) as db:
   row=db.execute(f"SELECT {digest} FROM {table} WHERE {key}=?",(subject_id,)).fetchone()
  if row is None:raise AQILRiskGovernanceError("Review subject is unavailable")
  return row[0]
 def review(self,*,agent_token,subject_type,subject_id,subject_sha256,review_scope,
  decision,rationale,evidence_sha256,conflict_of_interest,conflict_declaration_sha256):
  try:_,principal=self.runtime_sessions.verify(agent_token)
  except Exception as exc:raise PermissionError("Verified internal Agent session required") from exc
  reviewer=getattr(principal,"agent_id",None);departments=set(getattr(principal,"departments",()) or ())
  if not isinstance(reviewer,str) or not reviewer:raise PermissionError("Verified reviewer identity unavailable")
  if not isinstance(review_scope,str):raise AQILRiskGovernanceError("review_scope must be text")
  if review_scope=="LEGAL_RIGHTS":raise PermissionError("Legal/license clearance requires qualified external counsel, not an internal Agent")
  required=_REVIEW_RULES.get(review_scope)
  if required is None:raise AQILRiskGovernanceError("Unsupported risk review scope")
  if not departments.intersection(required):raise PermissionError("Agent department is not qualified for this risk review scope")
  if not isinstance(conflict_of_interest,bool):raise AQILRiskGovernanceError("conflict_of_interest must be boolean")
  if not isinstance(decision,str):raise AQILRiskGovernanceError("decision must be text")
  if conflict_of_interest and decision!="RECUSAL":raise PermissionError("Conflicted reviewers must recuse; no approval or veto recorded")
  if not conflict_of_interest and decision not in {"APPROVE","VETO","REQUEST_CHANGES"}:
   raise AQILRiskGovernanceError("Unsupported review decision")
  if conflict_of_interest and decision=="RECUSAL":pass
  if not isinstance(subject_type,str) or not isinstance(subject_id,str) or not subject_id:
   raise AQILRiskGovernanceError("Review subject is invalid")
  for value,name in ((subject_sha256,"subject_sha256"),(evidence_sha256,"evidence_sha256"),(conflict_declaration_sha256,"conflict_declaration_sha256")):
   if not isinstance(value,str) or not _SHA.fullmatch(value):raise AQILRiskGovernanceError(name+" must be lowercase SHA-256")
  actual=self._subject_digest(subject_type,subject_id)
  if actual!=subject_sha256:raise AQILRiskGovernanceError("Review digest does not match the immutable subject")
  if not isinstance(rationale,str) or not rationale.strip() or len(rationale)>1600:
   raise AQILRiskGovernanceError("Review rationale is required and bounded")
  now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
  rid="aqil-risk-review-"+uuid.uuid4().hex
  department=sorted(departments.intersection(required))[0]
  with sqlite3.connect(self.database) as db:
   try:
    db.execute("INSERT INTO aqil_risk_reviews VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
     (rid,subject_type,subject_id,subject_sha256,review_scope,decision,rationale.strip(),
      evidence_sha256,int(conflict_of_interest),conflict_declaration_sha256,reviewer,department,now))
   except sqlite3.IntegrityError as exc:raise AQILRiskGovernanceError("Reviewer already reviewed this subject and scope") from exc
  return {"review_id":rid,"decision":decision,"review_scope":review_scope,
   "reviewer_agent_id":reviewer,"review_status":"INTERNAL_AGENT_REVIEW_ONLY",
   "external_legal_clearance":"NOT_PROVIDED","external_security_audit":"NOT_PROVIDED",
   "promotion_authority":"FGT_DECISION_REQUIRED","trading_authority":"NONE"}
 def review_summary(self,*,owner_session,subject_type,subject_id):
  self._owner(owner_session)
  with sqlite3.connect(self.database) as db:
   rows=db.execute("SELECT review_scope,decision,reviewer_agent_id,reviewer_department,conflict_of_interest,reviewed_at FROM aqil_risk_reviews WHERE subject_type=? AND subject_id=? ORDER BY reviewed_at",
    (subject_type,subject_id)).fetchall()
  veto=any(x[1]=="VETO" for x in rows);changes=any(x[1]=="REQUEST_CHANGES" for x in rows)
  return {"subject_type":subject_type,"subject_id":subject_id,
   "reviews":[{"scope":x[0],"decision":x[1],"reviewer":x[2],"department":x[3],
    "conflict_of_interest":bool(x[4]),"reviewed_at":x[5]} for x in rows],
   "status":"BLOCKED_BY_RISK_VETO" if veto else ("REMEDIATION_REQUIRED" if changes else "INTERNAL_REVIEWS_ONLY"),
   "risk_veto":veto,"external_legal_clearance":"NOT_PROVIDED",
   "external_security_audit":"NOT_PROVIDED","promotion":"NOT_AUTHORIZED"}
 def owner_decide(self,*,owner_session,subject_type,subject_id,decision,rationale,evidence_sha256):
  self._owner(owner_session)
  if not isinstance(decision,str) or decision not in {"STOP","DEFER","REMEDIATE","RECOMMEND_FOR_EXTERNAL_REVIEW"}:
   raise AQILRiskGovernanceError("Owner decision must be STOP, DEFER, REMEDIATE or RECOMMEND_FOR_EXTERNAL_REVIEW")
  if not isinstance(rationale,str) or not rationale.strip() or len(rationale)>1600:
   raise AQILRiskGovernanceError("Owner rationale is required and bounded")
  if not isinstance(evidence_sha256,str) or not _SHA.fullmatch(evidence_sha256):
   raise AQILRiskGovernanceError("evidence_sha256 must be lowercase SHA-256")
  self._subject_digest(subject_type,subject_id)
  summary=self.review_summary(owner_session=owner_session,subject_type=subject_type,subject_id=subject_id)
  if summary["risk_veto"] and decision=="RECOMMEND_FOR_EXTERNAL_REVIEW":
   raise PermissionError("A risk veto blocks promotion; FGT may only stop, defer or remediate")
  if decision=="RECOMMEND_FOR_EXTERNAL_REVIEW":
   approvals={x["scope"] for x in summary["reviews"] if x["decision"]=="APPROVE"}
   reviewers={x["reviewer"] for x in summary["reviews"] if x["decision"]=="APPROVE"}
   departments={x["department"] for x in summary["reviews"] if x["decision"]=="APPROVE"}
   if len(approvals)<2 or len(reviewers)<2 or len(departments)<2:raise PermissionError("At least two distinct review scopes, reviewers and departments are required before external-review recommendation")
  now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
  did="aqil-owner-risk-decision-"+uuid.uuid4().hex
  with sqlite3.connect(self.database) as db:
   db.execute("INSERT INTO aqil_owner_risk_decisions VALUES(?,?,?,?,?,?,?,?)",
    (did,subject_type,subject_id,decision,rationale.strip(),evidence_sha256,int(summary["risk_veto"]),now))
  return {"decision_id":did,"decision":decision,"risk_veto_present":summary["risk_veto"],
   "external_review":"RECOMMENDED_NOT_PERFORMED" if decision=="RECOMMEND_FOR_EXTERNAL_REVIEW" else "NOT_REQUESTED",
   "research_promotion":"NOT_AUTHORIZED","live_execution":"DISABLED"}
 def snapshot(self,*,owner_session,limit=100):
  self._owner(owner_session)
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=300:raise AQILRiskGovernanceError("limit must be between 1 and 300")
  with sqlite3.connect(self.database) as db:
   db.row_factory=sqlite3.Row
   reviews=[dict(x) for x in db.execute("SELECT review_id,subject_type,subject_id,subject_sha256,review_scope,decision,reviewer_agent_id,reviewer_department,conflict_of_interest,reviewed_at FROM aqil_risk_reviews ORDER BY reviewed_at DESC LIMIT ?",(limit,)).fetchall()]
   decisions=[dict(x) for x in db.execute("SELECT decision_id,subject_type,subject_id,decision,risk_veto_present,created_at FROM aqil_owner_risk_decisions ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]
  return {"compartment":"WI_INSTITUTIONAL_RESEARCH","read_only":True,"reviews":reviews,"owner_decisions":decisions,
   "external_legal_clearance":"NOT_PROVIDED","external_security_audit":"NOT_PROVIDED",
   "risk_veto_blocks_promotion":True,"live_execution":"DISABLED"}
