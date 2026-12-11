"""Evidence-bound accounting period close and audit package workflow."""
from __future__ import annotations
import hashlib,json,re,sqlite3,uuid
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from .accounting import DoubleEntryBook
from .accounting_controls import AccountingControlService
from contextlib import closing


class PeriodCloseError(ValueError): pass


def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _ref(v,label,limit=256):
    if not isinstance(v,str) or not v.strip() or len(v.strip())>limit: raise PeriodCloseError(f"{label} is required and bounded")
    return v.strip()
def _period(v):
    if not isinstance(v,str) or not re.fullmatch(r"\d{4}-\d{2}",v): raise PeriodCloseError("Period must use YYYY-MM")
    y,m=map(int,v.split("-"))
    if y<2000 or y>2200 or not 1<=m<=12: raise PeriodCloseError("Invalid accounting period")
    return v


class AccountingPeriodCloseService:
    REVIEW_DEPARTMENTS={"accounting","finance-operations","financial-intelligence","audit","global-audit"}
    def __init__(self,database: str|Path,*,owner_sessions:Any,runtime_sessions:Any,
                 accounting:DoubleEntryBook,accounting_controls:AccountingControlService,owner_id="FGT"):
        if owner_sessions is None or runtime_sessions is None or accounting is None or accounting_controls is None or owner_id!="FGT":
            raise ValueError("FGT Owner, runtime and accounting services required")
        canonical_database=str(Path(database).resolve())
        for label,authority in (("OwnerSessionAuthority",owner_sessions),
                                ("RuntimeSessionAuthority",runtime_sessions),
                                ("DoubleEntryBook",accounting),
                                ("AccountingControlService",accounting_controls)):
            authority_database=getattr(authority,"database",None)
            if authority_database is None or Path(authority_database).resolve()!=Path(canonical_database).resolve():
                raise ValueError(f"AccountingPeriodCloseService and {label} must share one canonical SQLite database")
        self.database=canonical_database;self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions
        self.accounting=accounting;self.controls=accounting_controls;self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS accounting_period_close_packages(
              package_id TEXT PRIMARY KEY,period TEXT NOT NULL,version INTEGER NOT NULL,
              snapshot_json TEXT NOT NULL,snapshot_sha256 TEXT NOT NULL,source_evidence_ref TEXT NOT NULL,
              status TEXT NOT NULL,created_by TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,
              reviewed_by TEXT,review_evidence_ref TEXT,approval_evidence_ref TEXT,
              UNIQUE(period,version));
            CREATE TABLE IF NOT EXISTS accounting_period_close_reviews(
              review_id TEXT PRIMARY KEY,package_id TEXT NOT NULL,reviewer_agent_id TEXT NOT NULL,
              decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_ref TEXT NOT NULL,
              conflict_of_interest INTEGER NOT NULL,conflict_declaration_ref TEXT NOT NULL,created_at TEXT NOT NULL,
              UNIQUE(package_id,reviewer_agent_id));
            CREATE TABLE IF NOT EXISTS accounting_period_close_events(
              event_id TEXT PRIMARY KEY,package_id TEXT NOT NULL,actor_id TEXT NOT NULL,
              event_type TEXT NOT NULL,evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS period_close_snapshot_immutable
              BEFORE UPDATE OF period,version,snapshot_json,snapshot_sha256,source_evidence_ref,created_by,created_at
              ON accounting_period_close_packages BEGIN SELECT RAISE(ABORT,'period close snapshots immutable'); END;
            CREATE TRIGGER IF NOT EXISTS period_close_reviews_no_update
              BEFORE UPDATE ON accounting_period_close_reviews BEGIN SELECT RAISE(ABORT,'period close reviews immutable'); END;
            CREATE TRIGGER IF NOT EXISTS period_close_reviews_no_delete
              BEFORE DELETE ON accounting_period_close_reviews BEGIN SELECT RAISE(ABORT,'period close reviews immutable'); END;
            CREATE TRIGGER IF NOT EXISTS period_close_events_no_update
              BEFORE UPDATE ON accounting_period_close_events BEGIN SELECT RAISE(ABORT,'period close events immutable'); END;
            CREATE TRIGGER IF NOT EXISTS period_close_events_no_delete
              BEFORE DELETE ON accounting_period_close_events BEGIN SELECT RAISE(ABORT,'period close events immutable'); END;
            """)
    def _owner(self,token,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Period-close Owner authorization requires the consuming transaction")
        ident=self.owner_sessions.verify(token,_connection=_connection)
        if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
    def _reviewer(self,token,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Period-close reviewer authorization requires the consuming transaction")
        try: _,principal=self.runtime_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Verified independent accounting reviewer required") from exc
        reviewer=getattr(principal,"agent_id",None);departments=set(getattr(principal,"departments",()) or ())
        if not isinstance(reviewer,str) or not reviewer or not departments.intersection(self.REVIEW_DEPARTMENTS):
            raise PermissionError("Qualified accounting/finance/audit reviewer required")
        return reviewer
    def _snapshot(self,period,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PeriodCloseError("Period-close snapshot requires an active caller transaction")
        verification=self.accounting.verify(_connection=_connection)
        db=_connection
        db.row_factory=sqlite3.Row
        journal_rows=db.execute("SELECT currency,status,COUNT(*) AS count FROM journal_entries WHERE substr(effective_date,1,7)=? GROUP BY currency,status ORDER BY currency,status",(period,)).fetchall()
        period_totals=db.execute("""SELECT e.currency,l.side,SUM(l.amount_minor) AS amount_minor
            FROM journal_entries e JOIN journal_lines l ON l.entry_id=e.entry_id
            WHERE substr(e.effective_date,1,7)=? AND e.status='POSTED'
            GROUP BY e.currency,l.side ORDER BY e.currency,l.side""",(period,)).fetchall()
        docs=db.execute("SELECT status,COUNT(*) AS count,COALESCE(SUM(source_stated_gross_minor),0) AS gross_minor FROM accounting_documents WHERE substr(document_date,1,7)=? GROUP BY status",(period,)).fetchall() if self._exists(db,"accounting_documents") else []
        payment_count=db.execute("SELECT COUNT(*) FROM accounting_document_payment_evidence WHERE substr(payment_date,1,7)=?",(period,)).fetchone()[0] if self._exists(db,"accounting_document_payment_evidence") else 0
        settlements=db.execute("SELECT currency,COUNT(*) AS count,SUM(gross_minor) AS gross_minor,SUM(fee_minor) AS fee_minor,SUM(net_minor) AS net_minor FROM commercial_settlements WHERE substr(reconciled_at,1,7)=? GROUP BY currency",(period,)).fetchall() if self._exists(db,"commercial_settlements") else []
        bank_lines=db.execute("SELECT COUNT(*) FROM commercial_bank_statement_lines WHERE substr(booked_at,1,7)=?",(period,)).fetchone()[0] if self._exists(db,"commercial_bank_statement_lines") else 0
        bank_reviews=db.execute("SELECT COUNT(*) FROM commercial_bank_statement_reviews WHERE substr(reviewed_at,1,7)=?",(period,)).fetchone()[0] if self._exists(db,"commercial_bank_statement_reviews") else 0
        pending_openings=db.execute("SELECT COUNT(*) FROM accounting_opening_balances WHERE substr(effective_date,1,7)=? AND status IN ('DRAFT','REVIEWED_NOT_FGT_APPROVED')",(period,)).fetchone()[0] if self._exists(db,"accounting_opening_balances") else 0
        obligations=db.execute("SELECT status,COUNT(*) AS count FROM tax_obligations WHERE substr(due_date,1,7)=? GROUP BY status",(period,)).fetchall() if self._exists(db,"tax_obligations") else []
        drafts=db.execute("SELECT COUNT(*) FROM journal_entries WHERE substr(effective_date,1,7)=? AND status='DRAFT'",(period,)).fetchone()[0]
        unreviewed_docs=db.execute("SELECT COUNT(*) FROM accounting_documents WHERE substr(document_date,1,7)=? AND status='RECORDED_UNCLASSIFIED'",(period,)).fetchone()[0] if self._exists(db,"accounting_documents") else 0
        critical=[]
        warnings=[]
        if not verification["ok"]: critical.append("ACCOUNTING_LEDGER_INTEGRITY_FAILURE")
        if drafts: critical.append("UNPOSTED_JOURNAL_DRAFTS")
        if pending_openings: critical.append("PENDING_OPENING_BALANCE_DRAFTS")
        if unreviewed_docs: warnings.append("UNREVIEWED_SOURCE_DOCUMENTS")
        if bank_lines and bank_reviews<bank_lines: warnings.append("BANK_STATEMENT_LINES_WITHOUT_REVIEW_RECORD")
        if obligations: warnings.append("TAX_OBLIGATIONS_REMAIN_UNASSESSED_OR_TRACKING_ONLY")
        return {"period":period,"generated_at":_now(),"accounting_verification":verification,
            "journal_counts":[dict(x) for x in journal_rows],
            "posted_journal_totals_by_currency_and_side":[dict(x) for x in period_totals],
            "document_status_totals":[dict(x) for x in docs],"payment_evidence_count":payment_count,
            "settlement_totals":[dict(x) for x in settlements],"bank_statement_line_count":bank_lines,
            "bank_statement_review_count":bank_reviews,"pending_opening_balance_count":pending_openings,
            "tax_obligation_status_totals":[dict(x) for x in obligations],
            "exceptions":{"critical":critical,"warnings":warnings},
            "bank_authenticity":"NOT_VERIFIED","tax_vat":"UNASSESSED",
            "statutory_accounting":"NOT_CERTIFIED","cash_movement":"DISABLED"}
    @staticmethod
    def _exists(db,table):
        return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone() is not None
    @staticmethod
    def _fingerprint(snapshot):
        payload=dict(snapshot)
        payload.pop("generated_at",None)
        raw=json.dumps(payload,sort_keys=True,separators=(",",":"))
        return hashlib.sha256(raw.encode()).hexdigest()
    def prepare_close(self,*,owner_session,period,source_evidence_ref):
        p=_period(period);evidence=_ref(source_evidence_ref,"Period close source evidence")
        now=_now();pid="close-"+uuid.uuid4().hex
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            snapshot=self._snapshot(p,_connection=db)
            raw=json.dumps(snapshot,sort_keys=True,separators=(",",":"))
            digest=self._fingerprint(snapshot)
            lock=db.execute("SELECT status FROM accounting_period_locks WHERE period=?",(p,)).fetchone()
            if lock and lock[0]=="CLOSED": raise PeriodCloseError("Accounting period is already closed")
            version=db.execute("SELECT COALESCE(MAX(version),0)+1 FROM accounting_period_close_packages WHERE period=?",(p,)).fetchone()[0]
            db.execute("INSERT INTO accounting_period_close_packages VALUES(?,?,?,?,?,?,'DRAFT',?,?,?,NULL,NULL,NULL)",
                (pid,p,version,raw,digest,evidence,self.owner_id,now,now))
            db.execute("INSERT INTO accounting_period_close_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),pid,self.owner_id,"PERIOD_CLOSE_SNAPSHOT_PREPARED",evidence,
                 json.dumps({"version":version,"snapshot_sha256":digest,"critical_exceptions":len(snapshot["exceptions"]["critical"]),
                  "warning_exceptions":len(snapshot["exceptions"]["warnings"])},sort_keys=True),now))
        return {"package_id":pid,"period":p,"version":version,"status":"DRAFT",
            "snapshot_sha256":digest,"critical_exceptions":snapshot["exceptions"]["critical"],
            "warnings":snapshot["exceptions"]["warnings"],"close_authorized":False}
    def review(self,*,agent_token,package_id,decision,rationale,evidence_ref,conflict_of_interest,conflict_declaration_ref):
        if decision not in {"APPROVE_CLOSE_PACKAGE","REJECT"} or not isinstance(conflict_of_interest,bool):
            raise PeriodCloseError("Invalid close review decision")
        if conflict_of_interest and decision=="APPROVE_CLOSE_PACKAGE": raise PeriodCloseError("Conflicted reviewer cannot approve close package")
        rationale=_ref(rationale,"Review rationale",1000);evidence=_ref(evidence_ref,"Review evidence")
        conflict_ref=_ref(conflict_declaration_ref,"Conflict declaration");now=_now()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            reviewer=self._reviewer(agent_token,_connection=db)
            row=db.execute("SELECT snapshot_json,status FROM accounting_period_close_packages WHERE package_id=?",(package_id,)).fetchone()
            if not row or row[1]!="DRAFT": raise PeriodCloseError("Only draft close packages may be reviewed")
            snapshot=json.loads(row[0])
            if decision=="APPROVE_CLOSE_PACKAGE" and snapshot["exceptions"]["critical"]:
                raise PeriodCloseError("Critical close exceptions must be resolved before positive review")
            db.execute("INSERT INTO accounting_period_close_reviews VALUES(?,?,?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),package_id,reviewer,decision,rationale,evidence,int(conflict_of_interest),conflict_ref,now))
            status="REVIEWED_NOT_FGT_APPROVED" if decision=="APPROVE_CLOSE_PACKAGE" else "REJECTED"
            db.execute("UPDATE accounting_period_close_packages SET status=?,reviewed_by=?,review_evidence_ref=?,updated_at=? WHERE package_id=?",
                (status,reviewer,evidence,now,package_id))
            db.execute("INSERT INTO accounting_period_close_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),package_id,reviewer,"PERIOD_CLOSE_PACKAGE_REVIEWED",evidence,
                 json.dumps({"decision":decision,"status":status,"critical_exceptions":len(snapshot["exceptions"]["critical"]),
                  "warnings_acknowledged":len(snapshot["exceptions"]["warnings"])},sort_keys=True),now))
        return {"package_id":package_id,"status":status,"warnings":len(snapshot["exceptions"]["warnings"])}
    def approve_close(self,*,owner_session,package_id,approval_evidence_ref):
        evidence=_ref(approval_evidence_ref,"FGT period close approval evidence")
        now=_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.row_factory=sqlite3.Row
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            row=db.execute("SELECT period,snapshot_json,status,reviewed_by FROM accounting_period_close_packages WHERE package_id=?",
                           (package_id,)).fetchone()
            if not row or row["status"]!="REVIEWED_NOT_FGT_APPROVED" or not row["reviewed_by"]:
                raise PeriodCloseError("Independent positive close review required")
            snapshot=json.loads(row["snapshot_json"])
            if snapshot["exceptions"]["critical"]:
                raise PeriodCloseError("Critical close exceptions block period close")
            self.controls.set_period_lock(owner_session=owner_session,period=row["period"],
                closed=True,evidence_ref=evidence,_connection=db)
            fresh=self._snapshot(row["period"],_connection=db)
            if fresh["exceptions"]["critical"] or self._fingerprint(fresh)!=self._fingerprint(snapshot):
                raise PeriodCloseError("Ledger changed after the immutable close snapshot; prepare a new close package")
            db.execute("UPDATE accounting_period_close_packages SET status='CLOSED',approval_evidence_ref=?,updated_at=? WHERE package_id=?",
                (evidence,now,package_id))
            db.execute("INSERT INTO accounting_period_close_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),package_id,self.owner_id,"ACCOUNTING_PERIOD_CLOSED",evidence,
                 json.dumps({"status":"CLOSED","snapshot_sha256":self._fingerprint(snapshot),
                  "bank_authenticity":"NOT_VERIFIED","tax_vat":"UNASSESSED"},sort_keys=True),now))
        return {"package_id":package_id,"period":row["period"],"status":"CLOSED","period_lock":"CLOSED",
            "bank_authenticity":"NOT_VERIFIED","statutory_accounting":"NOT_CERTIFIED"}
    def list_packages(self,*,owner_session,limit=50):
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise PeriodCloseError("limit must be 1..200")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            rows=db.execute("SELECT package_id,period,version,snapshot_sha256,source_evidence_ref,status,created_at,updated_at,reviewed_by,review_evidence_ref,approval_evidence_ref FROM accounting_period_close_packages ORDER BY period DESC,version DESC LIMIT ?",(limit,)).fetchall()
        return [dict(x) for x in rows]
    def get_package(self,*,owner_session,package_id):
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            row=db.execute("SELECT * FROM accounting_period_close_packages WHERE package_id=?",(package_id,)).fetchone()
            if not row: raise PeriodCloseError("Unknown period close package")
            events=db.execute("SELECT actor_id,event_type,evidence_ref,payload_json,occurred_at FROM accounting_period_close_events WHERE package_id=? ORDER BY occurred_at",(package_id,)).fetchall()
            return dict(row)|{"snapshot":json.loads(row["snapshot_json"]),"events":[dict(x) for x in events]}
