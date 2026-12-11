"""Evidence-only WI tax/VAT and statutory-obligation register.

This module tracks deadlines and source references only. It never determines tax,
calculates filings, issues returns, makes payments or provides legal/tax advice.
"""
from __future__ import annotations
import hashlib, json, re, sqlite3, uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from contextlib import closing


class TaxObligationError(ValueError): pass


def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _ref(v,label,limit=256):
    if not isinstance(v,str) or not v.strip() or len(v.strip())>limit:
        raise TaxObligationError(f"{label} is required and bounded")
    return v.strip()
def _iso(v,label):
    value=_ref(v,label,10)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",value):
        raise TaxObligationError(f"{label} must use YYYY-MM-DD")
    try: date.fromisoformat(value)
    except ValueError as exc: raise TaxObligationError(f"{label} must use YYYY-MM-DD") from exc
    return value
def _digest(v):
    if not isinstance(v,str) or not re.fullmatch(r"[0-9a-f]{64}",v):
        raise TaxObligationError("Source document SHA-256 is required")
    return v


class TaxObligationRegistry:
    TYPES={"VAT_RETURN","CORPORATE_TAX","PAYROLL_TAX","SOCIAL_SECURITY","CONTRACTOR_OBLIGATION","WITHHOLDING","OTHER"}
    REVIEW_DEPARTMENTS={"accounting","finance-operations","legal-compliance","audit","global-audit"}
    def __init__(self,database: str|Path,*,owner_sessions:Any,runtime_sessions:Any,policy_registry:Any,owner_id="FGT"):
        if owner_sessions is None or runtime_sessions is None or policy_registry is None or owner_id!="FGT":
            raise ValueError("FGT Owner, runtime and accounting policy authorities required")
        self.database=str(Path(database).resolve())
        for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions),
                                ("AccountingPolicyRegistry",policy_registry)):
            authority_database=getattr(authority,"database",None)
            if authority_database is None or Path(authority_database).resolve()!=Path(self.database):
                raise ValueError(f"TaxObligationRegistry and {label} must share one canonical SQLite database")
        self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions
        self.policies=policy_registry;self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS tax_obligations(
              obligation_id TEXT PRIMARY KEY,policy_id TEXT NOT NULL,entity_key TEXT NOT NULL CHECK(entity_key='WI_OPERATING'),
              obligation_type TEXT NOT NULL,jurisdiction_code TEXT NOT NULL,period_ref TEXT NOT NULL,
              due_date TEXT NOT NULL,currency TEXT NOT NULL,source_stated_amount_minor INTEGER,
              counterparty_ref_hash TEXT,source_evidence_ref TEXT NOT NULL,source_document_sha256 TEXT NOT NULL,
              adviser_review_ref TEXT,status TEXT NOT NULL,tax_treatment TEXT NOT NULL CHECK(tax_treatment='UNASSESSED'),
              created_at TEXT NOT NULL,updated_at TEXT NOT NULL,idempotency_key TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS tax_obligation_reviews(
              review_id TEXT PRIMARY KEY,obligation_id TEXT NOT NULL,reviewer_agent_id TEXT NOT NULL,
              decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_ref TEXT NOT NULL,
              conflict_of_interest INTEGER NOT NULL,conflict_declaration_ref TEXT NOT NULL,created_at TEXT NOT NULL,
              UNIQUE(obligation_id,reviewer_agent_id));
            CREATE TABLE IF NOT EXISTS tax_obligation_events(
              event_id TEXT PRIMARY KEY,obligation_id TEXT NOT NULL,actor_id TEXT NOT NULL,
              event_type TEXT NOT NULL,evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS tax_obligation_terms_immutable
              BEFORE UPDATE OF policy_id,entity_key,obligation_type,jurisdiction_code,period_ref,due_date,
                currency,source_stated_amount_minor,counterparty_ref_hash,source_evidence_ref,
                source_document_sha256,idempotency_key
              ON tax_obligations BEGIN SELECT RAISE(ABORT,'tax obligation source terms immutable'); END;
            CREATE TRIGGER IF NOT EXISTS tax_obligation_reviews_no_update
              BEFORE UPDATE ON tax_obligation_reviews BEGIN SELECT RAISE(ABORT,'tax reviews immutable'); END;
            CREATE TRIGGER IF NOT EXISTS tax_obligation_reviews_no_delete
              BEFORE DELETE ON tax_obligation_reviews BEGIN SELECT RAISE(ABORT,'tax reviews immutable'); END;
            CREATE TRIGGER IF NOT EXISTS tax_obligation_events_no_update
              BEFORE UPDATE ON tax_obligation_events BEGIN SELECT RAISE(ABORT,'tax events immutable'); END;
            CREATE TRIGGER IF NOT EXISTS tax_obligation_events_no_delete
              BEFORE DELETE ON tax_obligation_events BEGIN SELECT RAISE(ABORT,'tax events immutable'); END;
            """)
    def _owner(self,token,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Tax-obligation Owner authorization requires the consuming transaction")
        ident=self.owner_sessions.verify(token,_connection=_connection)
        if getattr(ident,"owner_id",None)!=self.owner_id:
            raise PermissionError("FGT Owner authorization required")
    def _reviewer(self,token,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Tax-obligation reviewer authorization requires the consuming transaction")
        try: _,principal=self.runtime_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Verified qualified adviser/reviewer session required") from exc
        reviewer=getattr(principal,"agent_id",None)
        departments=set(getattr(principal,"departments",()) or ())
        if not isinstance(reviewer,str) or not reviewer or not departments.intersection(self.REVIEW_DEPARTMENTS):
            raise PermissionError("Qualified accounting/legal/audit reviewer required")
        return reviewer
    def create_draft(self,*,owner_session,policy_id,obligation_type,jurisdiction_code,period_ref,due_date,
                     currency,source_stated_amount_minor,counterparty_ref_hash,source_evidence_ref,
                     source_document_sha256,adviser_review_ref,idempotency_key):
        if obligation_type not in self.TYPES: raise TaxObligationError("Unsupported obligation type")
        jurisdiction=_ref(jurisdiction_code,"Jurisdiction",8).upper()
        period=_ref(period_ref,"Obligation period",32);due=_iso(due_date,"Due date")
        curr=_ref(currency,"Currency",3).upper()
        if not re.fullmatch(r"[A-Z]{3}",curr): raise TaxObligationError("Currency must be three letters")
        amount=source_stated_amount_minor
        if amount is not None and (isinstance(amount,bool) or not isinstance(amount,int) or amount<0 or amount>(1<<63)-1):
            raise TaxObligationError("Source-stated amount must be non-negative integer minor units")
        if counterparty_ref_hash is not None and (not isinstance(counterparty_ref_hash,str) or not re.fullmatch(r"[0-9a-f]{64}",counterparty_ref_hash)):
            raise TaxObligationError("Counterparty reference must be a SHA-256 pseudonym")
        source=_ref(source_evidence_ref,"Source evidence");digest=_digest(source_document_sha256)
        adviser=_ref(adviser_review_ref,"Qualified adviser review reference")
        key=_ref(idempotency_key,"Idempotency key",160);now=_now()
        oid="tax-ob-"+uuid.uuid4().hex
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            policy=db.execute("""SELECT entity_key,jurisdiction_code,status
                FROM accounting_entity_policies WHERE policy_id=?""",(policy_id,)).fetchone()
            if not policy or policy[0]!="WI_OPERATING" or policy[2]!="APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY":
                raise TaxObligationError("Approved WI_OPERATING accounting policy required")
            if jurisdiction!=policy[1]:
                raise TaxObligationError("Obligation jurisdiction must match the approved WI policy")
            existing=db.execute("SELECT obligation_id,status,tax_treatment,policy_id,obligation_type,jurisdiction_code,period_ref,due_date,currency,source_stated_amount_minor,counterparty_ref_hash,source_evidence_ref,source_document_sha256,adviser_review_ref FROM tax_obligations WHERE idempotency_key=?",(key,)).fetchone()
            expected=(policy_id,obligation_type,jurisdiction,period,due,curr,amount,counterparty_ref_hash,source,digest,adviser)
            if existing:
                if tuple(existing[3:])!=expected: raise TaxObligationError("Idempotency key belongs to a different obligation payload")
                return {"obligation_id":existing[0],"status":existing[1],"tax_treatment":existing[2],
                    "idempotent":True,"filing":"DISABLED","payment":"DISABLED"}
            db.execute("INSERT INTO tax_obligations VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,'DRAFT_UNASSESSED','UNASSESSED',?,?,?)",
                (oid,policy_id,"WI_OPERATING",obligation_type,jurisdiction,period,due,curr,amount,counterparty_ref_hash,source,digest,adviser,now,now,key))
            db.execute("INSERT INTO tax_obligation_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),oid,self.owner_id,"TAX_OBLIGATION_DRAFT_RECORDED",source,
                 json.dumps({"status":"DRAFT_UNASSESSED","tax_treatment":"UNASSESSED","filing":"DISABLED","payment":"DISABLED"},sort_keys=True),now))
        return {"obligation_id":oid,"status":"DRAFT_UNASSESSED","tax_treatment":"UNASSESSED","filing":"DISABLED","payment":"DISABLED"}
    def review(self,*,agent_token,obligation_id,decision,rationale,evidence_ref,conflict_of_interest,conflict_declaration_ref):
        if decision not in {"ACKNOWLEDGE_SOURCE","REJECT_SOURCE"} or not isinstance(conflict_of_interest,bool):
            raise TaxObligationError("Invalid obligation review decision")
        if conflict_of_interest and decision=="ACKNOWLEDGE_SOURCE": raise TaxObligationError("Conflicted reviewer cannot acknowledge source")
        rationale=_ref(rationale,"Review rationale",1000);evidence=_ref(evidence_ref,"Review evidence")
        conflict_ref=_ref(conflict_declaration_ref,"Conflict declaration");now=_now()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            reviewer=self._reviewer(agent_token,_connection=db)
            row=db.execute("SELECT status FROM tax_obligations WHERE obligation_id=?",(obligation_id,)).fetchone()
            if not row or row[0]!="DRAFT_UNASSESSED": raise TaxObligationError("Only draft obligations may be reviewed")
            db.execute("INSERT INTO tax_obligation_reviews VALUES(?,?,?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),obligation_id,reviewer,decision,rationale,evidence,int(conflict_of_interest),conflict_ref,now))
            status="REVIEWED_NOT_FGT_APPROVED" if decision=="ACKNOWLEDGE_SOURCE" else "REJECTED"
            db.execute("UPDATE tax_obligations SET status=?,updated_at=? WHERE obligation_id=?",(status,now,obligation_id))
            db.execute("INSERT INTO tax_obligation_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),obligation_id,reviewer,"TAX_OBLIGATION_SOURCE_REVIEWED",evidence,
                 json.dumps({"decision":decision,"status":status,"tax_treatment":"UNASSESSED"},sort_keys=True),now))
        return {"obligation_id":obligation_id,"status":status,"tax_treatment":"UNASSESSED"}
    def approve_tracking(self,*,owner_session,obligation_id,approval_evidence_ref):
        evidence=_ref(approval_evidence_ref,"FGT approval evidence");now=_now()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            row=db.execute("SELECT status FROM tax_obligations WHERE obligation_id=?",(obligation_id,)).fetchone()
            if not row or row[0]!="REVIEWED_NOT_FGT_APPROVED": raise TaxObligationError("Independent source review required")
            db.execute("UPDATE tax_obligations SET status='APPROVED_FOR_TRACKING_ONLY',updated_at=? WHERE obligation_id=?",(now,obligation_id))
            db.execute("INSERT INTO tax_obligation_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),obligation_id,self.owner_id,"TAX_OBLIGATION_APPROVED_FOR_TRACKING",evidence,
                 json.dumps({"status":"APPROVED_FOR_TRACKING_ONLY","tax_treatment":"UNASSESSED","filing":"DISABLED","payment":"DISABLED"},sort_keys=True),now))
        return {"obligation_id":obligation_id,"status":"APPROVED_FOR_TRACKING_ONLY",
            "tax_treatment":"UNASSESSED","filing":"DISABLED","payment":"DISABLED"}
    def list_obligations(self,*,owner_session,limit=100):
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise TaxObligationError("limit must be 1..200")
        today=datetime.now(timezone.utc).date().isoformat()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            rows=db.execute("SELECT obligation_id,policy_id,obligation_type,jurisdiction_code,period_ref,due_date,currency,source_stated_amount_minor,source_evidence_ref,source_document_sha256,adviser_review_ref,status,tax_treatment,created_at,updated_at FROM tax_obligations ORDER BY due_date LIMIT ?",(limit,)).fetchall()
        return [dict(x)|{"counterparty_identity":"PSEUDONYMOUS_REFERENCE_NOT_EXPOSED",
            "deadline_state":"OVERDUE" if x["due_date"]<today else "UPCOMING",
            "filing":"DISABLED","payment":"DISABLED"} for x in rows]
