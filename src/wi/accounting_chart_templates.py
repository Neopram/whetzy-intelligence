"""Versioned chart-of-accounts templates; approval never seeds live ledger accounts."""
from __future__ import annotations
import json,sqlite3,uuid
from pathlib import Path
from typing import Any
from .accounting import DoubleEntryBook
from .accounting_policy_registry import AccountingPolicyRegistry

class ChartTemplateError(ValueError): pass
def _now():
 from datetime import datetime,timezone
 return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _ref(v,label,limit=256):
 if not isinstance(v,str) or not v.strip() or len(v.strip())>limit: raise ChartTemplateError(f"{label} is required and bounded")
 return v.strip()

class AccountingChartTemplateRegistry:
 TYPES={"ASSET":"DEBIT","EXPENSE":"DEBIT","LIABILITY":"CREDIT","EQUITY":"CREDIT","REVENUE":"CREDIT"}
 REVIEW_DEPARTMENTS={"accounting","finance-operations","financial-intelligence","audit","global-audit"}
 def __init__(self,database:str|Path,*,owner_sessions:Any,runtime_sessions:Any,accounting:DoubleEntryBook,policy_registry:AccountingPolicyRegistry,owner_id:str="FGT"):
  if owner_sessions is None or runtime_sessions is None or accounting is None or policy_registry is None or owner_id!="FGT": raise ValueError("FGT Owner, runtime, accounting and policy services required")
  canonical_database=str(Path(database).resolve())
  for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions),
                          ("DoubleEntryBook",accounting),("AccountingPolicyRegistry",policy_registry)):
   authority_database=getattr(authority,"database",None)
   if authority_database is None or Path(authority_database).resolve()!=Path(canonical_database).resolve():
    raise ValueError(f"AccountingChartTemplateRegistry and {label} must share one canonical SQLite database")
  self.database=canonical_database;self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions;self.accounting=accounting;self.policies=policy_registry;self.owner_id=owner_id
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with sqlite3.connect(self.database) as db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS accounting_chart_templates(
    template_id TEXT PRIMARY KEY,policy_id TEXT NOT NULL,template_name TEXT NOT NULL,version INTEGER NOT NULL,
    accounts_json TEXT NOT NULL,source_evidence_ref TEXT NOT NULL,status TEXT NOT NULL,
    created_at TEXT NOT NULL,updated_at TEXT NOT NULL,UNIQUE(policy_id,template_name,version));
   CREATE TABLE IF NOT EXISTS accounting_chart_reviews(
    review_id TEXT PRIMARY KEY,template_id TEXT NOT NULL,reviewer_agent_id TEXT NOT NULL,
    decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_ref TEXT NOT NULL,
    conflict_of_interest INTEGER NOT NULL,conflict_declaration_ref TEXT NOT NULL,created_at TEXT NOT NULL,
    UNIQUE(template_id,reviewer_agent_id));
   CREATE TABLE IF NOT EXISTS accounting_chart_events(
    event_id TEXT PRIMARY KEY,template_id TEXT NOT NULL,actor_id TEXT NOT NULL,event_type TEXT NOT NULL,
    evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS accounting_chart_terms_immutable
   BEFORE UPDATE OF policy_id,template_name,version,accounts_json,source_evidence_ref
   ON accounting_chart_templates BEGIN SELECT RAISE(ABORT,'chart template terms immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_chart_reviews_no_update
   BEFORE UPDATE ON accounting_chart_reviews BEGIN SELECT RAISE(ABORT,'chart reviews immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_chart_reviews_no_delete
   BEFORE DELETE ON accounting_chart_reviews BEGIN SELECT RAISE(ABORT,'chart reviews immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_chart_events_no_update
   BEFORE UPDATE ON accounting_chart_events BEGIN SELECT RAISE(ABORT,'chart events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_chart_events_no_delete
   BEFORE DELETE ON accounting_chart_events BEGIN SELECT RAISE(ABORT,'chart events immutable'); END;
   """)
 def _owner(self,token,*,_connection:sqlite3.Connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Chart-template Owner authorization requires the consuming transaction")
  ident=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
 def _reviewer(self,token,*,_connection:sqlite3.Connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Chart-template reviewer authorization requires the consuming transaction")
  try: _,principal=self.runtime_sessions.verify(token,_connection=_connection)
  except Exception as exc: raise PermissionError("Verified accounting reviewer required") from exc
  reviewer=getattr(principal,"agent_id",None);departments=set(getattr(principal,"departments",()) or ())
  if not isinstance(reviewer,str) or not reviewer or not departments.intersection(self.REVIEW_DEPARTMENTS):
   raise PermissionError("Qualified accounting/audit reviewer required")
  return reviewer
 def create_draft(self,*,owner_session,policy_id,template_name,version,accounts,source_evidence_ref):
  name=_ref(template_name,"Chart template name",100);source=_ref(source_evidence_ref,"Chart source evidence")
  if isinstance(version,bool) or not isinstance(version,int) or version<1: raise ChartTemplateError("Version must be positive")
  if not isinstance(accounts,list) or not 2<=len(accounts)<=200: raise ChartTemplateError("Chart requires 2..200 accounts")
  clean=[];codes=set()
  for account in accounts:
   if not isinstance(account,dict) or set(account)!={"account_code","name","account_type","normal_balance"}: raise ChartTemplateError("Account definition has missing or unknown fields")
   code=_ref(account["account_code"],"Account code",32);title=_ref(account["name"],"Account name",160)
   kind=account["account_type"];normal=account["normal_balance"]
   if not isinstance(kind,str) or kind not in self.TYPES or not isinstance(normal,str) or normal!=self.TYPES[kind]: raise ChartTemplateError("Account normal balance must match its account type")
   if code in codes: raise ChartTemplateError("Duplicate account codes are not permitted")
   codes.add(code);clean.append({"account_code":code,"name":title,"account_type":kind,"normal_balance":normal})
  now=_now();tid="coa-"+uuid.uuid4().hex
  with sqlite3.connect(self.database) as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   policy=db.execute("SELECT entity_key,status FROM accounting_entity_policies WHERE policy_id=?",(policy_id,)).fetchone()
   if not policy or policy[0]!="WI_OPERATING" or policy[1]!="APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY":
    raise ChartTemplateError("Only FGT-approved WI_OPERATING policies may receive chart templates")
   current=db.execute("SELECT MAX(version) FROM accounting_chart_templates WHERE policy_id=? AND template_name=?",(policy_id,name)).fetchone()[0]
   if current is not None and version<=current: raise ChartTemplateError("Chart template versions must increase")
   db.execute("INSERT INTO accounting_chart_templates VALUES(?,?,?,?,?,?,?,?,?)",
    (tid,policy_id,name,version,json.dumps(clean,sort_keys=True),source,"DRAFT",now,now))
   db.execute("INSERT INTO accounting_chart_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),tid,self.owner_id,"CHART_TEMPLATE_DRAFT_RECORDED",source,
     json.dumps({"version":version,"account_count":len(clean),"status":"DRAFT"},sort_keys=True),now))
  return {"template_id":tid,"status":"DRAFT","account_count":len(clean),"accounts_seeded":False}
 def review(self,*,agent_token,template_id,decision,rationale,evidence_ref,conflict_of_interest,conflict_declaration_ref):
  if not isinstance(decision,str) or decision not in {"APPROVE_TEMPLATE","REJECT"}: raise ChartTemplateError("Unsupported chart review decision")
  if not isinstance(conflict_of_interest,bool): raise ChartTemplateError("Conflict declaration must be boolean")
  conflict_ref=_ref(conflict_declaration_ref,"Conflict declaration")
  if conflict_of_interest and decision=="APPROVE_TEMPLATE": raise ChartTemplateError("Conflicted reviewer cannot approve chart")
  rationale=_ref(rationale,"Review rationale",1000);evidence=_ref(evidence_ref,"Review evidence");now=_now()
  with sqlite3.connect(self.database) as db:
   db.execute("BEGIN IMMEDIATE")
   reviewer=self._reviewer(agent_token,_connection=db)
   row=db.execute("SELECT status FROM accounting_chart_templates WHERE template_id=?",(template_id,)).fetchone()
   if not row or row[0]!="DRAFT": raise ChartTemplateError("Only draft chart templates may be reviewed")
   db.execute("INSERT INTO accounting_chart_reviews VALUES(?,?,?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),template_id,reviewer,decision,rationale,evidence,int(conflict_of_interest),conflict_ref,now))
   status="REVIEWED_NOT_FGT_APPROVED" if decision=="APPROVE_TEMPLATE" else "REJECTED"
   db.execute("UPDATE accounting_chart_templates SET status=?,updated_at=? WHERE template_id=?",(status,now,template_id))
   db.execute("INSERT INTO accounting_chart_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),template_id,reviewer,"CHART_TEMPLATE_INDEPENDENTLY_REVIEWED",evidence,
     json.dumps({"decision":decision,"status":status,"conflict_of_interest":conflict_of_interest},sort_keys=True),now))
  return {"template_id":template_id,"status":status}
 def approve_template(self,*,owner_session,template_id,approval_evidence_ref):
  evidence=_ref(approval_evidence_ref,"FGT approval evidence");now=_now()
  with sqlite3.connect(self.database) as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT policy_id,status FROM accounting_chart_templates WHERE template_id=?",(template_id,)).fetchone()
   if not row or row[1]!="REVIEWED_NOT_FGT_APPROVED": raise ChartTemplateError("Independent positive review required")
   policy=db.execute("SELECT status,entity_key FROM accounting_entity_policies WHERE policy_id=?",(row[0],)).fetchone()
   if not policy or policy[0]!="APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY" or policy[1]!="WI_OPERATING": raise ChartTemplateError("Accounting policy must be FGT-approved for WI internal bookkeeping")
   db.execute("UPDATE accounting_chart_templates SET status='APPROVED_TEMPLATE_NOT_APPLIED',updated_at=? WHERE template_id=?",(now,template_id))
   db.execute("INSERT INTO accounting_chart_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),template_id,self.owner_id,"CHART_TEMPLATE_OWNER_APPROVED_NOT_APPLIED",evidence,
     json.dumps({"status":"APPROVED_TEMPLATE_NOT_APPLIED","accounts_seeded":False},sort_keys=True),now))
  return {"template_id":template_id,"status":"APPROVED_TEMPLATE_NOT_APPLIED","accounts_seeded":False,"opening_balances":"NOT_CREATED"}
 def list_templates(self,*,owner_session,limit=50):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise ChartTemplateError("limit must be 1..200")
  with sqlite3.connect(self.database) as db:
   db.execute("BEGIN")
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   rows=db.execute("SELECT template_id,policy_id,template_name,version,accounts_json,status,created_at,updated_at FROM accounting_chart_templates ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
   applied_table=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='accounting_applied_charts'").fetchone()
   result=[]
   for row in rows:
    applied=db.execute("SELECT account_count,applied_at FROM accounting_applied_charts WHERE template_id=?",(row["template_id"],)).fetchone() if applied_table else None
    result.append(dict(row)|{"accounts":json.loads(row["accounts_json"]),
     "accounts_seeded":bool(applied),"applied_account_count":applied["account_count"] if applied else 0,
     "applied_at":applied["applied_at"] if applied else None,
     "opening_balances":"RECORDED_SEPARATELY"})
  return result
