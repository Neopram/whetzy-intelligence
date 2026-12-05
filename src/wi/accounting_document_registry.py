"""Evidence-only invoice/expense register; no issuance, tax determination or payment."""
from __future__ import annotations
import hashlib,json,re,sqlite3,uuid
from datetime import date,datetime,timezone
from pathlib import Path
from typing import Any

class AccountingDocumentError(ValueError): pass
def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _ref(v,label,limit=256):
 if not isinstance(v,str) or not v.strip() or len(v.strip())>limit: raise AccountingDocumentError(f"{label} is required and bounded")
 return v.strip()
def _date(v,label):
 v=_ref(v,label,10)
 try: date.fromisoformat(v)
 except ValueError as exc: raise AccountingDocumentError(f"{label} must be YYYY-MM-DD") from exc
 return v
def _hash(v,label):
 if not isinstance(v,str) or not re.fullmatch(r"[0-9a-f]{64}",v): raise AccountingDocumentError(f"{label} must be lowercase SHA-256")
 return v
def _amount(v,label,zero=True):
 if isinstance(v,bool) or not isinstance(v,int) or v<(0 if zero else 1) or v>(1<<63)-1: raise AccountingDocumentError(f"{label} must be bounded integer minor units")
 return v

class AccountingDocumentRegistry:
 TYPES={"SUPPLIER_INVOICE","CUSTOMER_INVOICE_EVIDENCE","EXPENSE_RECEIPT"}
 CATEGORIES={"SOFTWARE","CLOUD","LEGAL","ACCOUNTING","CONTRACTOR","TRAVEL","EQUIPMENT","OFFICE","OTHER"}
 REVIEW_DEPARTMENTS={"accounting","finance-operations","financial-intelligence","audit","global-audit"}
 def _connect(self) -> sqlite3.Connection:
     db = sqlite3.connect(self.database, timeout=10)
     db.execute("PRAGMA foreign_keys = ON")
     db.execute("PRAGMA busy_timeout = 10000")
     return db

 def __init__(self,database:str|Path,*,owner_sessions:Any,runtime_sessions:Any,owner_id:str="FGT"):
  if owner_sessions is None or runtime_sessions is None or owner_id!="FGT": raise ValueError("FGT Owner and runtime authorities required")
  self.database=str(Path(database).resolve())
  for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions)):
   authority_database=getattr(authority,"database",None)
   if authority_database is None or Path(authority_database).resolve()!=Path(self.database).resolve():
    raise ValueError(f"AccountingDocumentRegistry and {label} must share one canonical SQLite database")
  self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions;self.owner_id=owner_id
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with self._connect() as db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS accounting_documents(
    document_id TEXT PRIMARY KEY,entity_key TEXT NOT NULL CHECK(entity_key='WI_OPERATING'),
    document_type TEXT NOT NULL,counterparty_ref_hash TEXT NOT NULL,
    document_reference TEXT NOT NULL,document_date TEXT NOT NULL,due_date TEXT,
    currency TEXT NOT NULL,source_stated_gross_minor INTEGER NOT NULL,
    source_stated_tax_minor INTEGER,expense_category TEXT,
    source_evidence_ref TEXT NOT NULL,source_document_sha256 TEXT NOT NULL UNIQUE,
    tax_treatment TEXT NOT NULL CHECK(tax_treatment='UNASSESSED'),
    accounting_treatment TEXT NOT NULL CHECK(accounting_treatment='UNASSESSED'),
    status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS accounting_document_reviews(
    review_id TEXT PRIMARY KEY,document_id TEXT NOT NULL,reviewer_agent_id TEXT NOT NULL,
    decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_ref TEXT NOT NULL,
    conflict_of_interest INTEGER NOT NULL,conflict_declaration_ref TEXT NOT NULL,created_at TEXT NOT NULL,
    UNIQUE(document_id,reviewer_agent_id));
   CREATE TABLE IF NOT EXISTS accounting_document_events(
    event_id TEXT PRIMARY KEY,document_id TEXT NOT NULL,actor_id TEXT NOT NULL,event_type TEXT NOT NULL,
    evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS accounting_document_payment_evidence(
    payment_evidence_id TEXT PRIMARY KEY,document_id TEXT NOT NULL REFERENCES accounting_documents(document_id),
    payment_direction TEXT NOT NULL CHECK(payment_direction IN ('SUPPLIER_PAYMENT','CUSTOMER_RECEIPT')),
    payment_date TEXT NOT NULL,currency TEXT NOT NULL,amount_minor INTEGER NOT NULL CHECK(amount_minor>0),
    source_evidence_ref TEXT NOT NULL,source_document_sha256 TEXT NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,status TEXT NOT NULL CHECK(status='RECORDED_NOT_BANK_VERIFIED'),
    actor_id TEXT NOT NULL,created_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS accounting_document_payment_no_update
   BEFORE UPDATE ON accounting_document_payment_evidence BEGIN SELECT RAISE(ABORT,'payment evidence immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_document_payment_no_delete
   BEFORE DELETE ON accounting_document_payment_evidence BEGIN SELECT RAISE(ABORT,'payment evidence immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_documents_source_immutable
   BEFORE UPDATE OF entity_key,document_type,counterparty_ref_hash,document_reference,document_date,due_date,
    currency,source_stated_gross_minor,source_stated_tax_minor,expense_category,source_evidence_ref,source_document_sha256
   ON accounting_documents BEGIN SELECT RAISE(ABORT,'accounting document source immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_document_reviews_no_update
   BEFORE UPDATE ON accounting_document_reviews BEGIN SELECT RAISE(ABORT,'document reviews immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_document_reviews_no_delete
   BEFORE DELETE ON accounting_document_reviews BEGIN SELECT RAISE(ABORT,'document reviews immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_document_events_no_update
   BEFORE UPDATE ON accounting_document_events BEGIN SELECT RAISE(ABORT,'document events immutable'); END;
   CREATE TRIGGER IF NOT EXISTS accounting_document_events_no_delete
   BEFORE DELETE ON accounting_document_events BEGIN SELECT RAISE(ABORT,'document events immutable'); END;
   """)
 def _owner(self,token,*,_connection:sqlite3.Connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Accounting document Owner authorization requires the consuming transaction")
  ident=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
 def _reviewer(self,token,*,_connection:sqlite3.Connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Accounting document reviewer authorization requires the consuming transaction")
  try: _,principal=self.runtime_sessions.verify(token,_connection=_connection)
  except Exception as exc: raise PermissionError("Verified accounting reviewer session required") from exc
  reviewer=getattr(principal,"agent_id",None);departments=set(getattr(principal,"departments",()) or ())
  if not isinstance(reviewer,str) or not reviewer or not departments.intersection(self.REVIEW_DEPARTMENTS):
   raise PermissionError("Qualified accounting/finance/audit reviewer required")
  return reviewer
 def record_document(self,*,owner_session,entity_key,document_type,counterparty_ref_hash,document_reference,document_date,due_date,currency,source_stated_gross_minor,source_stated_tax_minor,expense_category,source_evidence_ref,source_document_sha256):
  if entity_key!="WI_OPERATING": raise AccountingDocumentError("Only WI_OPERATING documents may enter this register; Whetzy and Founder-personal records are excluded")
  if not isinstance(document_type,str) or document_type not in self.TYPES: raise AccountingDocumentError("Unsupported document type")
  counterparty=_hash(counterparty_ref_hash,"Counterparty pseudonym")
  reference=_ref(document_reference,"Document reference",128);issued=_date(document_date,"Document date")
  due=_date(due_date,"Due date") if due_date else None
  if due and due<issued: raise AccountingDocumentError("Due date cannot precede document date")
  if not isinstance(currency,str) or not re.fullmatch(r"[A-Za-z]{3}",currency): raise AccountingDocumentError("Currency must be 3 letters")
  gross=_amount(source_stated_gross_minor,"Source-stated gross",zero=False)
  tax=_amount(source_stated_tax_minor,"Source-stated tax") if source_stated_tax_minor is not None else None
  if tax is not None and tax>gross: raise AccountingDocumentError("Source-stated tax cannot exceed source-stated gross")
  if document_type=="EXPENSE_RECEIPT":
   if not isinstance(expense_category,str) or expense_category not in self.CATEGORIES: raise AccountingDocumentError("Expense category required")
  elif expense_category is not None: raise AccountingDocumentError("Expense category is only valid for expense receipts")
  evidence=_ref(source_evidence_ref,"Source evidence reference");digest=_hash(source_document_sha256,"Source document digest")
  did="fin-doc-"+uuid.uuid4().hex;now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   db.execute("""INSERT INTO accounting_documents VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
    (did,entity_key,document_type,counterparty,reference,issued,due,currency.upper(),gross,tax,
     expense_category,evidence,digest,"UNASSESSED","UNASSESSED","RECORDED_UNCLASSIFIED",now,now))
   db.execute("INSERT INTO accounting_document_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),did,self.owner_id,"SOURCE_DOCUMENT_RECORDED",evidence,
     json.dumps({"status":"RECORDED_UNCLASSIFIED","tax_treatment":"UNASSESSED","accounting_treatment":"UNASSESSED"},sort_keys=True),now))
  return {"document_id":did,"status":"RECORDED_UNCLASSIFIED","tax_treatment":"UNASSESSED",
   "accounting_treatment":"UNASSESSED","journal_posted":False,"payment":"DISABLED","invoice_issued_or_sent":False}
 def review_document(self,*,agent_token,document_id,decision,rationale,evidence_ref,conflict_of_interest,conflict_declaration_ref):
  if not isinstance(decision,str) or decision not in {"REVIEW_SOURCE","REJECT_SOURCE"}: raise AccountingDocumentError("Unsupported document review decision")
  if not isinstance(conflict_of_interest,bool): raise AccountingDocumentError("Conflict declaration must be boolean")
  conflict_ref=_ref(conflict_declaration_ref,"Conflict declaration")
  if conflict_of_interest and decision=="REVIEW_SOURCE": raise AccountingDocumentError("Conflicted reviewer cannot approve document evidence")
  rationale=_ref(rationale,"Review rationale",1000);evidence=_ref(evidence_ref,"Review evidence");now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   reviewer=self._reviewer(agent_token,_connection=db)
   row=db.execute("SELECT status FROM accounting_documents WHERE document_id=?",(document_id,)).fetchone()
   if not row or row[0]!="RECORDED_UNCLASSIFIED": raise AccountingDocumentError("Only unclassified documents may be reviewed")
   db.execute("INSERT INTO accounting_document_reviews VALUES(?,?,?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),document_id,reviewer,decision,rationale,evidence,int(conflict_of_interest),conflict_ref,now))
   status="REVIEWED_NOT_FGT_APPROVED" if decision=="REVIEW_SOURCE" else "REJECTED"
   db.execute("UPDATE accounting_documents SET status=?,updated_at=? WHERE document_id=?",(status,now,document_id))
   db.execute("INSERT INTO accounting_document_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),document_id,reviewer,"DOCUMENT_SOURCE_INDEPENDENTLY_REVIEWED",evidence,
     json.dumps({"decision":decision,"status":status,"conflict_of_interest":conflict_of_interest},sort_keys=True),now))
  return {"document_id":document_id,"status":status,"journal_posted":False}
 def approve_for_bookkeeping(self,*,owner_session,document_id,approval_evidence_ref):
  evidence=_ref(approval_evidence_ref,"FGT approval evidence");now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT status FROM accounting_documents WHERE document_id=?",(document_id,)).fetchone()
   if not row or row[0]!="REVIEWED_NOT_FGT_APPROVED": raise AccountingDocumentError("Independent positive review required")
   db.execute("UPDATE accounting_documents SET status='APPROVED_FOR_INTERNAL_BOOKKEEPING_NOT_POSTED',updated_at=? WHERE document_id=?",(now,document_id))
   db.execute("INSERT INTO accounting_document_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),document_id,self.owner_id,"DOCUMENT_APPROVED_FOR_BOOKKEEPING_NOT_POSTED",evidence,
     json.dumps({"status":"APPROVED_FOR_INTERNAL_BOOKKEEPING_NOT_POSTED","journal_posted":False},sort_keys=True),now))
  return {"document_id":document_id,"status":"APPROVED_FOR_INTERNAL_BOOKKEEPING_NOT_POSTED","journal_posted":False,"tax_treatment":"UNASSESSED","payment":"DISABLED"}
 def record_payment_evidence(self,*,owner_session,document_id,payment_direction,payment_date,currency,
                            amount_minor,source_evidence_ref,source_document_sha256,idempotency_key):
  if payment_direction not in {"SUPPLIER_PAYMENT","CUSTOMER_RECEIPT"}: raise AccountingDocumentError("Unsupported payment evidence direction")
  paid_on=_date(payment_date,"Payment evidence date");curr=_ref(currency,"Currency",3).upper()
  if not re.fullmatch(r"[A-Z]{3}",curr): raise AccountingDocumentError("Currency must be three letters")
  amount=_amount(amount_minor,"Payment evidence amount",zero=False)
  evidence=_ref(source_evidence_ref,"Payment source evidence");digest=_hash(source_document_sha256,"Payment document digest")
  key=_ref(idempotency_key,"Payment evidence idempotency key",160);now=_now()
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   doc=db.execute("SELECT document_type,currency,source_stated_gross_minor,status FROM accounting_documents WHERE document_id=?",(document_id,)).fetchone()
   if not doc or doc[3]!="APPROVED_FOR_INTERNAL_BOOKKEEPING_NOT_POSTED":
    raise AccountingDocumentError("Payment evidence requires an FGT-approved bookkeeping document")
   expected_direction="CUSTOMER_RECEIPT" if doc[0]=="CUSTOMER_INVOICE_EVIDENCE" else "SUPPLIER_PAYMENT"
   if payment_direction!=expected_direction: raise AccountingDocumentError("Payment evidence direction does not match document type")
   if doc[1]!=curr: raise AccountingDocumentError("Payment evidence currency must match source document")
   prior=db.execute("SELECT payment_evidence_id,document_id,payment_direction,payment_date,currency,amount_minor,source_evidence_ref,source_document_sha256,status FROM accounting_document_payment_evidence WHERE idempotency_key=?",(key,)).fetchone()
   if prior:
    expected=(document_id,payment_direction,paid_on,curr,amount,evidence,digest,"RECORDED_NOT_BANK_VERIFIED")
    if tuple(prior[1:])!=expected: raise AccountingDocumentError("Idempotency key belongs to different payment evidence")
    return {"payment_evidence_id":prior[0],"status":prior[8],"idempotent":True,"bank_verified":False}
   total=db.execute("SELECT COALESCE(SUM(amount_minor),0) FROM accounting_document_payment_evidence WHERE document_id=?",(document_id,)).fetchone()[0]
   if total+amount>doc[2]: raise AccountingDocumentError("Cumulative payment evidence cannot exceed source-stated gross")
   pid="fin-pay-"+uuid.uuid4().hex
   db.execute("INSERT INTO accounting_document_payment_evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
    (pid,document_id,payment_direction,paid_on,curr,amount,evidence,digest,key,
     "RECORDED_NOT_BANK_VERIFIED",self.owner_id,now))
   db.execute("INSERT INTO accounting_document_events VALUES(?,?,?,?,?,?,?)",
    (str(uuid.uuid4()),document_id,self.owner_id,"PAYMENT_EVIDENCE_RECORDED",evidence,
     json.dumps({"payment_evidence_id":pid,"direction":payment_direction,"amount_minor":amount,
      "currency":curr,"status":"RECORDED_NOT_BANK_VERIFIED","bank_verified":False},sort_keys=True),now))
  return {"payment_evidence_id":pid,"status":"RECORDED_NOT_BANK_VERIFIED","bank_verified":False,
   "cash_movement":"NONE","accounting_journal":"NOT_CREATED"}

 def list_documents(self,*,owner_session,limit=100):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise AccountingDocumentError("limit must be 1..200")
  with self._connect() as db:
   db.execute("BEGIN")
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   rows=db.execute("""SELECT document_id,entity_key,document_type,document_reference,document_date,due_date,
    currency,source_stated_gross_minor,source_stated_tax_minor,expense_category,source_document_sha256,
    tax_treatment,accounting_treatment,status,created_at,updated_at FROM accounting_documents
    ORDER BY created_at DESC LIMIT ?""",(limit,)).fetchall()
   result=[]
   for row in rows:
    payments=db.execute("SELECT payment_evidence_id,payment_direction,payment_date,currency,amount_minor,source_evidence_ref,source_document_sha256,status FROM accounting_document_payment_evidence WHERE document_id=? ORDER BY created_at",(row["document_id"],)).fetchall()
    result.append(dict(row)|{"counterparty_identity":"PSEUDONYMOUS_REFERENCE_NOT_EXPOSED",
     "journal_posted":False,"payment_execution":"DISABLED",
     "payment_evidence":[dict(p) for p in payments],"bank_verified":False})
  return result
