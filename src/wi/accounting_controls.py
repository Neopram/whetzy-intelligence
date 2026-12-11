"""FGT-controlled chart application, opening balances and accounting period locks.

This service orchestrates the canonical DoubleEntryBook; it is not a bank,
statutory accounting system, tax engine or authority to move funds.
"""
from __future__ import annotations
import hashlib, json, re, sqlite3, uuid
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from .accounting import DoubleEntryBook, AccountingError
from .accounting_chart_templates import AccountingChartTemplateRegistry
from .accounting_policy_registry import AccountingPolicyRegistry
from contextlib import closing


class AccountingControlError(ValueError): pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ref(value: str, label: str, limit: int = 256) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise AccountingControlError(f"{label} is required and bounded")
    return value.strip()


def _month(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}", value):
        raise AccountingControlError("Accounting period must use YYYY-MM")
    year, month = map(int, value.split("-"))
    if not 1 <= month <= 12 or year < 2000 or year > 2200:
        raise AccountingControlError("Accounting period is invalid")
    return value


class AccountingControlService:
    REVIEW_DEPARTMENTS = {"accounting", "finance-operations", "financial-intelligence", "audit", "global-audit"}

    def __init__(self, database: str | Path, *, owner_sessions: Any, runtime_sessions: Any,
                 accounting: DoubleEntryBook, chart_templates: AccountingChartTemplateRegistry,
                 policy_registry: AccountingPolicyRegistry, owner_id: str = "FGT"):
        if owner_sessions is None or runtime_sessions is None or accounting is None or chart_templates is None or policy_registry is None or owner_id != "FGT":
            raise ValueError("FGT Owner, runtime, accounting, chart and policy services are required")
        canonical_database = str(Path(database).resolve())
        for label,authority in (("OwnerSessionAuthority",owner_sessions),
                                ("RuntimeSessionAuthority",runtime_sessions),
                                ("DoubleEntryBook",accounting),
                                ("AccountingChartTemplateRegistry",chart_templates),
                                ("AccountingPolicyRegistry",policy_registry)):
            authority_database = getattr(authority,"database",None)
            if authority_database is None or Path(authority_database).resolve()!=Path(canonical_database).resolve():
                raise ValueError(f"AccountingControlService and {label} must share one canonical SQLite database")
        self.database = canonical_database
        self.owner_sessions, self.runtime_sessions = owner_sessions, runtime_sessions
        self.accounting, self.charts, self.policies, self.owner_id = accounting, chart_templates, policy_registry, owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS accounting_applied_charts(
              template_id TEXT PRIMARY KEY, policy_id TEXT NOT NULL, applied_by TEXT NOT NULL,
              evidence_ref TEXT NOT NULL, applied_at TEXT NOT NULL, account_count INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS accounting_opening_balances(
              opening_id TEXT PRIMARY KEY, policy_id TEXT NOT NULL, template_id TEXT NOT NULL,
              effective_date TEXT NOT NULL, currency TEXT NOT NULL, lines_json TEXT NOT NULL,
              source_evidence_ref TEXT NOT NULL, source_sha256 TEXT NOT NULL,
              idempotency_key TEXT NOT NULL UNIQUE, status TEXT NOT NULL,
              created_by TEXT NOT NULL, created_at TEXT NOT NULL, journal_id TEXT,
              reviewed_by TEXT, review_evidence_ref TEXT, fgt_evidence_ref TEXT, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS accounting_opening_events(
              event_id TEXT PRIMARY KEY, opening_id TEXT NOT NULL, actor_id TEXT NOT NULL,
              event_type TEXT NOT NULL, evidence_ref TEXT NOT NULL, payload_json TEXT NOT NULL,
              occurred_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS accounting_period_locks(
              period TEXT PRIMARY KEY, status TEXT NOT NULL CHECK(status IN ('CLOSED','REOPENED')),
              evidence_ref TEXT NOT NULL, actor_id TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS accounting_control_events(
              event_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, event_type TEXT NOT NULL,
              subject_ref TEXT NOT NULL, evidence_ref TEXT NOT NULL, payload_json TEXT NOT NULL,
              occurred_at TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS accounting_opening_terms_immutable
              BEFORE UPDATE OF policy_id,template_id,effective_date,currency,lines_json,
                source_evidence_ref,source_sha256,idempotency_key,created_by,created_at
              ON accounting_opening_balances BEGIN SELECT RAISE(ABORT,'opening balance terms immutable'); END;
            CREATE TRIGGER IF NOT EXISTS accounting_opening_events_no_update
              BEFORE UPDATE ON accounting_opening_events BEGIN SELECT RAISE(ABORT,'opening events immutable'); END;
            CREATE TRIGGER IF NOT EXISTS accounting_opening_events_no_delete
              BEFORE DELETE ON accounting_opening_events BEGIN SELECT RAISE(ABORT,'opening events immutable'); END;
            CREATE TRIGGER IF NOT EXISTS accounting_control_events_no_update
              BEFORE UPDATE ON accounting_control_events BEGIN SELECT RAISE(ABORT,'accounting control events immutable'); END;
            CREATE TRIGGER IF NOT EXISTS accounting_control_events_no_delete
              BEFORE DELETE ON accounting_control_events BEGIN SELECT RAISE(ABORT,'accounting control events immutable'); END;
            """)

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> None:
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Accounting Owner authorization requires the consuming transaction")
        ident = self.owner_sessions.verify(token,_connection=_connection)
        if getattr(ident, "owner_id", None) != self.owner_id:
            raise PermissionError("Constitutional FGT Owner authorization required")

    def _reviewer(self, token: str, *, _connection: sqlite3.Connection) -> str:
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Accounting reviewer authorization requires the consuming transaction")
        try:
            _,principal=self.runtime_sessions.verify(token,_connection=_connection)
        except Exception as exc:
            raise PermissionError("Verified accounting reviewer session required") from exc
        reviewer=getattr(principal,"agent_id",None)
        departments=set(getattr(principal,"departments",()) or ())
        if not isinstance(reviewer,str) or not reviewer or not departments.intersection(self.REVIEW_DEPARTMENTS):
            raise PermissionError("Qualified accounting/finance/audit reviewer required")
        return reviewer

    def apply_chart(self, *, owner_session: str, template_id: str, evidence_ref: str) -> dict[str, Any]:
        evidence = _ref(evidence_ref, "Chart application evidence")
        now = _now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            template=db.execute("""SELECT policy_id,accounts_json,status FROM accounting_chart_templates
                WHERE template_id=?""",(template_id,)).fetchone()
            prior=db.execute("SELECT account_count FROM accounting_applied_charts WHERE template_id=?",
                             (template_id,)).fetchone()
            if prior:
                return {"template_id":template_id,"status":"APPLIED_IDEMPOTENT","account_count":prior[0]}
            if not template or template[2]!="APPROVED_TEMPLATE_NOT_APPLIED":
                raise AccountingControlError("Only an FGT-approved, unapplied chart template can be applied")
            policy=db.execute("SELECT entity_key,status FROM accounting_entity_policies WHERE policy_id=?",
                              (template[0],)).fetchone()
            if not policy or policy[0]!="WI_OPERATING" or policy[1]!="APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY":
                raise AccountingControlError("Approved WI_OPERATING accounting policy required")
            accounts=json.loads(template[1])
            for account in accounts:
                existing=db.execute("SELECT name,account_type,normal_balance FROM accounts WHERE account_code=?",
                                    (account["account_code"],)).fetchone()
                expected=(account["name"],account["account_type"],account["normal_balance"])
                if existing and tuple(existing)!=expected:
                    raise AccountingControlError("An existing account code conflicts with the approved chart template")
                if not existing:
                    db.execute("INSERT INTO accounts VALUES(?,?,?,?,1,?)",
                               (account["account_code"],account["name"],account["account_type"],account["normal_balance"],now))
            db.execute("INSERT INTO accounting_applied_charts VALUES(?,?,?,?,?,?)",
                       (template_id,template[0],self.owner_id,evidence,now,len(accounts)))
            db.execute("INSERT INTO accounting_control_events VALUES(?,?,?,?,?,?,?)",
                       (str(uuid.uuid4()),self.owner_id,"APPROVED_CHART_APPLIED",template_id,evidence,
                        json.dumps({"account_count":len(accounts),"policy_id":template[0]},sort_keys=True),now))
        return {"template_id":template_id,"status":"APPLIED_NO_OPENING_BALANCES","account_count":len(accounts)}

    def create_opening_balance(self, *, owner_session: str, policy_id: str, template_id: str,
                               effective_date: str, currency: str, lines: list[dict[str, Any]],
                               source_evidence_ref: str, source_sha256: str,
                               idempotency_key: str) -> dict[str, Any]:
        date = _ref(effective_date, "Effective date", 10)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            raise AccountingControlError("Effective date must use YYYY-MM-DD")
        try: datetime.strptime(date, "%Y-%m-%d")
        except ValueError as exc: raise AccountingControlError("Effective date is invalid") from exc
        curr = _ref(currency, "Currency", 3).upper()
        if not re.fullmatch(r"[A-Z]{3}", curr): raise AccountingControlError("Currency must be three letters")
        source = _ref(source_evidence_ref, "Opening balance source evidence")
        if not isinstance(source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", source_sha256):
            raise AccountingControlError("Source document SHA-256 is required")
        key = _ref(idempotency_key, "Idempotency key", 160)
        if not isinstance(lines, list) or not 2 <= len(lines) <= 200:
            raise AccountingControlError("Opening balance requires 2..200 journal lines")
        clean=[];debits=credits=0
        for item in lines:
            if not isinstance(item, dict) or set(item)!={"account_code","side","amount_minor","memo"}:
                raise AccountingControlError("Opening line has missing or unknown fields")
            code=_ref(item["account_code"],"Account code",32);side=item["side"];amount=item["amount_minor"]
            if side not in {"DEBIT","CREDIT"} or isinstance(amount,bool) or not isinstance(amount,int) or amount<=0 or amount>DoubleEntryBook.MAX_MINOR_UNITS:
                raise AccountingControlError("Opening line side/amount is invalid")
            memo=item["memo"]
            if not isinstance(memo,str) or len(memo)>500: raise AccountingControlError("Opening line memo is invalid")
            clean.append({"account_code":code,"side":side,"amount_minor":amount,"memo":memo})
            if side=="DEBIT": debits+=amount
            else: credits+=amount
        if debits<=0 or debits!=credits or debits>DoubleEntryBook.MAX_MINOR_UNITS:
            raise AccountingControlError("Opening balance must balance exactly in one currency")
        opening_id="ob-"+uuid.uuid4().hex;now=_now()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            template=db.execute("""SELECT policy_id,accounts_json,status FROM accounting_chart_templates
                WHERE template_id=?""",(template_id,)).fetchone()
            if not template or template[0]!=policy_id or template[2]!="APPROVED_TEMPLATE_NOT_APPLIED":
                raise AccountingControlError("Opening balances require the canonical approved chart template")
            applied=db.execute("SELECT 1 FROM accounting_applied_charts WHERE template_id=? AND policy_id=?",
                               (template_id,policy_id)).fetchone()
            if not applied:
                raise AccountingControlError("Opening balances require the approved chart template to be applied")
            policy=db.execute("SELECT entity_key,status FROM accounting_entity_policies WHERE policy_id=?",
                              (policy_id,)).fetchone()
            if not policy or policy[0]!="WI_OPERATING" or policy[1]!="APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY":
                raise AccountingControlError("Approved WI_OPERATING policy required")
            allowed={x["account_code"] for x in json.loads(template[1])}
            if any(x["account_code"] not in allowed for x in clean):
                raise AccountingControlError("Opening balance references an account outside the approved chart")
            existing=db.execute("SELECT opening_id,policy_id,template_id,effective_date,currency,lines_json,source_evidence_ref,source_sha256,status FROM accounting_opening_balances WHERE idempotency_key=?",(key,)).fetchone()
            if existing:
                expected=(policy_id,template_id,date,curr,json.dumps(clean,sort_keys=True),source,source_sha256)
                if tuple(existing[1:8])!=expected:
                    raise AccountingControlError("Idempotency key already belongs to a different opening-balance payload")
                return {"opening_id":existing[0],"status":existing[8],"idempotent":True}
            locked=db.execute("SELECT status FROM accounting_period_locks WHERE period=?",(date[:7],)).fetchone()
            if locked and locked[0]=="CLOSED": raise AccountingControlError("Accounting period is closed")
            applied=db.execute("SELECT 1 FROM accounting_applied_charts WHERE template_id=? AND policy_id=?",(template_id,policy_id)).fetchone()
            if not applied: raise AccountingControlError("Approved chart must be applied before opening balances")
            db.execute("INSERT INTO accounting_opening_balances VALUES(?,?,?,?,?,?,?,?,?,'DRAFT',?,?,NULL,NULL,NULL,NULL,?)",
                       (opening_id,policy_id,template_id,date,curr,json.dumps(clean,sort_keys=True),source,source_sha256,key,self.owner_id,now,now))
            db.execute("INSERT INTO accounting_opening_events VALUES(?,?,?,?,?,?,?)",
                       (str(uuid.uuid4()),opening_id,self.owner_id,"OPENING_BALANCE_DRAFT_RECORDED",source,
                        json.dumps({"currency":curr,"effective_date":date,"line_count":len(clean),"status":"DRAFT"},sort_keys=True),now))
        return {"opening_id":opening_id,"status":"DRAFT","journal_id":None,"posted":False}

    def review_opening_balance(self, *, agent_token: str, opening_id: str, decision: str,
                               rationale: str, evidence_ref: str, conflict_of_interest: bool,
                               conflict_declaration_ref: str) -> dict[str, Any]:
        if decision not in {"APPROVE_OPENING_BALANCE","REJECT"} or not isinstance(conflict_of_interest,bool):
            raise AccountingControlError("Review decision or conflict declaration is invalid")
        if conflict_of_interest and decision=="APPROVE_OPENING_BALANCE":
            raise AccountingControlError("Conflicted reviewer cannot approve opening balances")
        rationale=_ref(rationale,"Review rationale",1000);evidence=_ref(evidence_ref,"Review evidence")
        conflict_ref=_ref(conflict_declaration_ref,"Conflict declaration");now=_now()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            reviewer=self._reviewer(agent_token,_connection=db)
            row=db.execute("SELECT status,created_by,effective_date FROM accounting_opening_balances WHERE opening_id=?",(opening_id,)).fetchone()
            if not row or row[0]!="DRAFT": raise AccountingControlError("Only draft opening balances may be reviewed")
            if row[1]==reviewer: raise AccountingControlError("Opening balance creator cannot independently review")
            if decision=="REJECT": status="REJECTED"
            else: status="REVIEWED_NOT_FGT_APPROVED"
            db.execute("UPDATE accounting_opening_balances SET status=?,reviewed_by=?,review_evidence_ref=?,updated_at=? WHERE opening_id=?",
                       (status,reviewer,evidence,now,opening_id))
            db.execute("INSERT INTO accounting_opening_events VALUES(?,?,?,?,?,?,?)",
                       (str(uuid.uuid4()),opening_id,reviewer,"OPENING_BALANCE_REVIEWED",evidence,
                        json.dumps({"decision":decision,"status":status,"rationale":rationale,
                                    "conflict_of_interest":conflict_of_interest,"conflict_declaration_ref":conflict_ref},sort_keys=True),now))
        return {"opening_id":opening_id,"status":status,"reviewer_agent_id":reviewer}

    def approve_and_post_opening_balance(self, *, owner_session: str, opening_id: str,
                                         approval_evidence_ref: str) -> dict[str, Any]:
        evidence=_ref(approval_evidence_ref,"FGT approval evidence")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.row_factory=sqlite3.Row
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            row=db.execute("""SELECT policy_id,template_id,effective_date,currency,lines_json,
                source_evidence_ref,source_sha256,idempotency_key,status,reviewed_by,journal_id
                FROM accounting_opening_balances WHERE opening_id=?""",(opening_id,)).fetchone()
            if not row:
                raise AccountingControlError("Unknown opening-balance record")
            if row[8]=="POSTED":
                return {"opening_id":opening_id,"status":"POSTED","journal_id":row[10],
                        "posted":True,"idempotent":True,
                        "bank_verification":"NOT_CLAIMED","statutory_accounting":"NOT_CERTIFIED"}
            if row[8]!="REVIEWED_NOT_FGT_APPROVED":
                raise AccountingControlError("Independent positive review is required")
            if row[9] is None:
                raise AccountingControlError("Independent reviewer identity is missing")
            template=db.execute("SELECT policy_id,status FROM accounting_chart_templates WHERE template_id=?",
                                (row[1],)).fetchone()
            policy=db.execute("SELECT entity_key,status FROM accounting_entity_policies WHERE policy_id=?",
                              (row[0],)).fetchone()
            applied=db.execute("SELECT 1 FROM accounting_applied_charts WHERE template_id=? AND policy_id=?",
                               (row[1],row[0])).fetchone()
            if (not template or template[0]!=row[0] or template[1]!="APPROVED_TEMPLATE_NOT_APPLIED"
                    or not policy or policy[0]!="WI_OPERATING"
                    or policy[1]!="APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY" or not applied):
                raise AccountingControlError("Approved policy and applied chart must remain current before posting")
            lock=db.execute("SELECT status FROM accounting_period_locks WHERE period=?",
                            (row[2][:7],)).fetchone()
            if lock and lock[0]=="CLOSED":
                raise AccountingControlError("Accounting period is closed")
            journal_id=self.accounting.create_journal(
                currency=row[3],description=f"Opening balance as at {row[2]}",
                source_reference=row[5],source_sha256=row[6],
                idempotency_key="opening:"+row[7],lines=json.loads(row[4]),
                effective_date=row[2],_connection=db,
            )
            self.accounting.post_journal(journal_id,_connection=db)
            now=_now()
            db.execute("""UPDATE accounting_opening_balances
                SET status='POSTED',journal_id=?,fgt_evidence_ref=?,updated_at=?
                WHERE opening_id=? AND status='REVIEWED_NOT_FGT_APPROVED'""",
                (journal_id,evidence,now,opening_id))
            db.execute("INSERT INTO accounting_opening_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),opening_id,self.owner_id,
                 "OPENING_BALANCE_FGT_APPROVED_AND_POSTED",evidence,
                 json.dumps({"journal_id":journal_id,"status":"POSTED",
                             "bank_verification":"NOT_CLAIMED"},sort_keys=True),now))
        return {"opening_id":opening_id,"status":"POSTED","journal_id":journal_id,
                "posted":True,"bank_verification":"NOT_CLAIMED",
                "statutory_accounting":"NOT_CERTIFIED"}

    def set_period_lock(self, *, owner_session: str, period: str, closed: bool,
                        evidence_ref: str,
                        _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        p=_month(period);evidence=_ref(evidence_ref,"Period lock evidence")
        if not isinstance(closed,bool):
            raise AccountingControlError("closed must be boolean")
        if _connection is not None and (
            not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction
        ):
            raise AccountingControlError("Shared period-lock mutation requires an active caller transaction")
        status="CLOSED" if closed else "REOPENED";now=_now()
        context=sqlite3.connect(self.database) if _connection is None else nullcontext(_connection)
        with context as db:
            if _connection is None:
                db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            prior=db.execute("SELECT status FROM accounting_period_locks WHERE period=?",(p,)).fetchone()
            if closed:
                pending=db.execute("SELECT COUNT(*) FROM accounting_opening_balances WHERE substr(effective_date,1,7)=? AND status IN ('DRAFT','REVIEWED_NOT_FGT_APPROVED')",(p,)).fetchone()[0]
                if pending:
                    raise AccountingControlError("Period cannot close while opening-balance drafts or reviews remain pending")
            db.execute("INSERT INTO accounting_period_locks VALUES(?,?,?,?,?) ON CONFLICT(period) DO UPDATE SET status=excluded.status,evidence_ref=excluded.evidence_ref,actor_id=excluded.actor_id,updated_at=excluded.updated_at",
                       (p,status,evidence,self.owner_id,now))
            db.execute("INSERT INTO accounting_control_events VALUES(?,?,?,?,?,?,?)",
                       (str(uuid.uuid4()),self.owner_id,"ACCOUNTING_PERIOD_LOCK_CHANGED",p,evidence,
                        json.dumps({"from":prior[0] if prior else "OPEN","to":status},sort_keys=True),now))
        return {"period":p,"status":status,"journal_posting_policy":"CLOSED_PERIOD_BLOCKED"}

    def list_openings(self, *, owner_session: str, limit: int = 50) -> list[dict[str, Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise AccountingControlError("limit must be 1..200")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            rows=db.execute("SELECT opening_id,policy_id,template_id,effective_date,currency,source_evidence_ref,source_sha256,status,created_by,created_at,journal_id,reviewed_by,review_evidence_ref,fgt_evidence_ref FROM accounting_opening_balances ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
            result=[]
            for row in rows:
                item=dict(row);item["lines"]=json.loads(db.execute("SELECT lines_json FROM accounting_opening_balances WHERE opening_id=?",(row["opening_id"],)).fetchone()[0])
                item["events"]=[dict(x) for x in db.execute("SELECT actor_id,event_type,evidence_ref,payload_json,occurred_at FROM accounting_opening_events WHERE opening_id=? ORDER BY occurred_at",(row["opening_id"],)).fetchall()]
                result.append(item)
        return result

    def list_periods(self, *, owner_session: str, limit: int = 60) -> list[dict[str, Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise AccountingControlError("limit must be 1..200")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            return [dict(x) for x in db.execute(
                "SELECT period,status,evidence_ref,actor_id,updated_at FROM accounting_period_locks ORDER BY period DESC LIMIT ?",
                (limit,),
            ).fetchall()]
