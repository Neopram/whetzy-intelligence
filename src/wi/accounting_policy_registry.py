"""Versioned accounting policy evidence; never a tax opinion or statutory certification."""
from __future__ import annotations
import json,sqlite3,uuid,re
from contextlib import closing
from datetime import datetime,timezone
from pathlib import Path
from typing import Any

class AccountingPolicyError(ValueError): pass
def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _ref(v,label,limit=256):
 if not isinstance(v,str) or not v.strip() or len(v.strip())>limit: raise AccountingPolicyError(f"{label} is required and bounded")
 return v.strip()

class AccountingPolicyRegistry:
 REVIEW_DEPARTMENTS={"accounting","finance-operations","financial-intelligence","audit","global-audit"}
 ACCOUNTING_BASES={"ACCRUAL","CASH","UNASSESSED"}
 def __init__(self,database:str|Path,*,owner_sessions:Any,runtime_sessions:Any,owner_id:str="FGT"):
  if owner_sessions is None or runtime_sessions is None or owner_id!="FGT": raise ValueError("FGT Owner and runtime authorities required")
  self.database=str(Path(database).resolve())
  for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions)):
   authority_database=getattr(authority,"database",None)
   if authority_database is None or Path(authority_database).resolve()!=Path(self.database).resolve():
    raise ValueError(f"AccountingPolicyRegistry and {label} must share one canonical SQLite database")
  self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions;self.owner_id=owner_id
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with closing(sqlite3.connect(self.database)) as db, db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS accounting_entity_policies(
    policy_id TEXT PRIMARY KEY,entity_key TEXT NOT NULL,version INTEGER NOT NULL,
    legal_entity_evidence_ref TEXT NOT NULL,jurisdiction_code TEXT NOT NULL,
    fiscal_year_start TEXT NOT NULL,accounting_basis TEXT NOT NULL,
    functional_currency TEXT NOT NULL,reporting_currency TEXT NOT NULL,
    accountant_review_ref TEXT,tax_adviser_review_ref TEXT,
    status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,
    UNIQUE(entity_key,version));
   CREATE TABLE IF NOT EXISTS accounting_policy_reviews(
    review_id TEXT PRIMARY KEY,policy_id TEXT NOT NULL,reviewer_agent_id TEXT NOT NULL,
    decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_ref TEXT NOT NULL,
    conflict_of_interest INTEGER NOT NULL,conflict_declaration_ref TEXT NOT NULL,created_at TEXT NOT NULL,
    UNIQUE(policy_id,reviewer_agent_id));
   CREATE TABLE IF NOT EXISTS accounting_policy_events(
    event_id TEXT PRIMARY KEY,policy_id TEXT NOT NULL,actor_id TEXT NOT NULL,event_type TEXT NOT NULL,
    evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS accounting_policy_terms_immutable
   BEFORE UPDATE OF entity_key,version,legal_entity_evidence_ref,jurisdiction_code,fiscal_year_start,
    accounting_basis,functional_currency,reporting_currency,accountant_review_ref,tax_adviser_review_ref
   ON accounting_entity_policies BEGIN SELECT RAISE(ABORT,'accounting policy terms immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_policy_reviews_no_update
   BEFORE UPDATE ON accounting_policy_reviews BEGIN SELECT RAISE(ABORT,'accounting policy reviews immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_policy_reviews_no_delete
   BEFORE DELETE ON accounting_policy_reviews BEGIN SELECT RAISE(ABORT,'accounting policy reviews immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_policy_events_no_update
   BEFORE UPDATE ON accounting_policy_events BEGIN SELECT RAISE(ABORT,'accounting policy events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_policy_events_no_delete
   BEFORE DELETE ON accounting_policy_events BEGIN SELECT RAISE(ABORT,'accounting policy events immutable'); END;
   """)
 def _owner(self,token,*,_connection:sqlite3.Connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Accounting policy Owner authorization requires the consuming transaction")
  ident=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
 def _reviewer(self,token,*,_connection:sqlite3.Connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Accounting policy reviewer authorization requires the consuming transaction")
  try: _,principal=self.runtime_sessions.verify(token,_connection=_connection)
  except Exception as exc: raise PermissionError("Verified accounting reviewer session required") from exc
  reviewer=getattr(principal,"agent_id",None);departments=set(getattr(principal,"departments",()) or ())
  if not isinstance(reviewer,str) or not reviewer or not departments.intersection(self.REVIEW_DEPARTMENTS):
   raise PermissionError("Qualified accounting/finance/audit reviewer required")
  return reviewer
 def create_policy(self,*,owner_session,entity_key,version,legal_entity_evidence_ref,jurisdiction_code,fiscal_year_start,accounting_basis,functional_currency,reporting_currency,accountant_review_ref=None,tax_adviser_review_ref=None):
  key=_ref(entity_key,"Entity compartment key",80)
  if key!="WI_OPERATING": raise AccountingPolicyError("W8 accounting policy can only be drafted for WI_OPERATING; Whetzy and personal compartments are isolated")
  if isinstance(version,bool) or not isinstance(version,int) or version<1: raise AccountingPolicyError("Policy version must be positive")
  legal=_ref(legal_entity_evidence_ref,"Legal entity evidence")
  jurisdiction=_ref(jurisdiction_code,"Jurisdiction code",8).upper()
  if not re.fullmatch(r"[A-Z0-9-]{2,8}",jurisdiction): raise AccountingPolicyError("Jurisdiction code invalid")
  if not isinstance(fiscal_year_start,str) or not re.fullmatch(r"\d{2}-\d{2}",fiscal_year_start): raise AccountingPolicyError("Fiscal year start must be MM-DD")
  if not isinstance(accounting_basis,str) or accounting_basis not in self.ACCOUNTING_BASES: raise AccountingPolicyError("Unsupported accounting basis")
  for code,label in [(functional_currency,"Functional currency"),(reporting_currency,"Reporting currency")]:
   if not isinstance(code,str) or not re.fullmatch(r"[A-Za-z]{3}",code): raise AccountingPolicyError(f"{label} must be a 3-letter code")
  accountant=_ref(accountant_review_ref,"Accountant review reference") if accountant_review_ref else None
  tax_adviser=_ref(tax_adviser_review_ref,"Tax adviser review reference") if tax_adviser_review_ref else None
  pid="acp-"+uuid.uuid4().hex;now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   current=db.execute("SELECT MAX(version) FROM accounting_entity_policies WHERE entity_key=?",(key,)).fetchone()[0]
   if current is not None and version<=current: raise AccountingPolicyError("Accounting policy versions must increase monotonically")
   db.execute("INSERT INTO accounting_entity_policies VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
    (pid,key,version,legal,jurisdiction,fiscal_year_start,accounting_basis,functional_currency.upper(),
     reporting_currency.upper(),accountant,tax_adviser,"DRAFT_UNASSESSED",now,now))
   db.execute("INSERT INTO accounting_policy_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),pid,self.owner_id,"ACCOUNTING_POLICY_DRAFT_RECORDED",legal,
     json.dumps({"status":"DRAFT_UNASSESSED","entity_key":key,"accounting_basis":accounting_basis},sort_keys=True),now))
  return {"policy_id":pid,"status":"DRAFT_UNASSESSED","entity_key":key,
   "statutory_accounting":"NOT_CERTIFIED","tax_treatment":"UNASSESSED","posting_enabled":False}
 def review_policy(self,*,agent_token,policy_id,decision,rationale,evidence_ref,conflict_of_interest,conflict_declaration_ref):
  if not isinstance(decision,str) or decision not in {"APPROVE_POLICY_DRAFT","REJECT"}: raise AccountingPolicyError("Unsupported policy review decision")
  if not isinstance(conflict_of_interest,bool): raise AccountingPolicyError("Conflict declaration must be boolean")
  conflict_ref=_ref(conflict_declaration_ref,"Conflict declaration")
  if conflict_of_interest and decision=="APPROVE_POLICY_DRAFT": raise AccountingPolicyError("Conflicted reviewer cannot approve policy")
  rationale=_ref(rationale,"Review rationale",1000);evidence=_ref(evidence_ref,"Review evidence");now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   reviewer=self._reviewer(agent_token,_connection=db)
   row=db.execute("SELECT status FROM accounting_entity_policies WHERE policy_id=?",(policy_id,)).fetchone()
   if not row or row[0]!="DRAFT_UNASSESSED": raise AccountingPolicyError("Only draft accounting policies may be reviewed")
   db.execute("INSERT INTO accounting_policy_reviews VALUES(?,?,?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),policy_id,reviewer,decision,rationale,evidence,int(conflict_of_interest),conflict_ref,now))
   status="REVIEWED_NOT_FGT_APPROVED" if decision=="APPROVE_POLICY_DRAFT" else "REJECTED"
   db.execute("UPDATE accounting_entity_policies SET status=?,updated_at=? WHERE policy_id=?",(status,now,policy_id))
   db.execute("INSERT INTO accounting_policy_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),policy_id,reviewer,"ACCOUNTING_POLICY_INDEPENDENTLY_REVIEWED",evidence,
     json.dumps({"decision":decision,"status":status,"conflict_of_interest":conflict_of_interest},sort_keys=True),now))
  return {"policy_id":policy_id,"status":status,"reviewer_agent_id":reviewer}
 def approve_internal_bookkeeping(self,*,owner_session,policy_id,approval_evidence_ref):
  evidence=_ref(approval_evidence_ref,"FGT approval evidence");now=_now()
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT status,accountant_review_ref,tax_adviser_review_ref,accounting_basis FROM accounting_entity_policies WHERE policy_id=?",(policy_id,)).fetchone()
   if not row or row[0]!="REVIEWED_NOT_FGT_APPROVED": raise AccountingPolicyError("Independent positive policy review required")
   if not row[1] or not row[2]: raise AccountingPolicyError("Qualified accountant and tax adviser review references are required")
   if row[3]=="UNASSESSED": raise AccountingPolicyError("Accounting basis must be reviewed before internal bookkeeping approval")
   db.execute("UPDATE accounting_entity_policies SET status='APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY',updated_at=? WHERE policy_id=?",(now,policy_id))
   db.execute("INSERT INTO accounting_policy_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),policy_id,self.owner_id,"POLICY_APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY",evidence,
     json.dumps({"status":"APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY","statutory_accounting":"NOT_CERTIFIED"},sort_keys=True),now))
  return {"policy_id":policy_id,"status":"APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY",
   "posting_enabled":False,"statutory_accounting":"NOT_CERTIFIED","tax_filing":"DISABLED"}
 def list_policies(self,*,owner_session,limit=50):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise AccountingPolicyError("limit must be 1..200")
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN")
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   rows=db.execute("SELECT policy_id,entity_key,version,jurisdiction_code,fiscal_year_start,accounting_basis,functional_currency,reporting_currency,status,created_at,updated_at FROM accounting_entity_policies ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
  return [dict(x)|{"statutory_accounting":"NOT_CERTIFIED","tax_treatment":"UNASSESSED","posting_enabled":False} for x in rows]

 def get_policy(self,*,owner_session,policy_id):
  """Return one policy's non-secret projection to the authenticated Owner."""
  policy_id=_ref(policy_id,"Accounting policy ID",160)
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("BEGIN")
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   row=db.execute("""SELECT policy_id,entity_key,version,legal_entity_evidence_ref,
    jurisdiction_code,fiscal_year_start,accounting_basis,functional_currency,
    reporting_currency,accountant_review_ref,tax_adviser_review_ref,status,
    created_at,updated_at FROM accounting_entity_policies WHERE policy_id=?""",
    (policy_id,)).fetchone()
  if row is None: raise AccountingPolicyError("Unknown accounting policy")
  return dict(row)|{"statutory_accounting":"NOT_CERTIFIED",
   "tax_treatment":"UNASSESSED","posting_enabled":False,"tax_filing":"DISABLED"}
