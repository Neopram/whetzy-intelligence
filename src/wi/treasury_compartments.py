"""Read-only treasury compartment classifications and risk-limit proposals.

These records classify WI_OPERATING accounting accounts; they do not represent
custody, balances held, investment mandates, wallet access or transfer authority.
"""
from __future__ import annotations
import json, re, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from contextlib import closing


class TreasuryCompartmentError(ValueError): pass


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ref(value, label, limit=256):
    if not isinstance(value,str) or not value.strip() or len(value.strip())>limit:
        raise TreasuryCompartmentError(f"{label} is required and bounded")
    return value.strip()


class TreasuryCompartmentRegistry:
    COMPARTMENTS={"OWNER_RESERVE","OPERATIONAL","RESEARCH","TRADING","DEFI_EXPOSURE","REWARDS"}
    REVIEW_DEPARTMENTS={"accounting","finance-operations","financial-intelligence","audit","global-audit"}
    def __init__(self,database: str|Path,*,owner_sessions:Any,runtime_sessions:Any,owner_id="FGT"):
        if owner_sessions is None or runtime_sessions is None or owner_id!="FGT":
            raise ValueError("FGT Owner and runtime authorities required")
        self.database=str(Path(database).resolve())
        for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions)):
            authority_database=getattr(authority,"database",None)
            if authority_database is None or Path(authority_database).resolve()!=Path(self.database).resolve():
                raise ValueError(f"TreasuryCompartmentRegistry and {label} must share one canonical SQLite database")
        self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions;self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS treasury_compartment_versions(
              compartment_id TEXT PRIMARY KEY,compartment TEXT NOT NULL,version INTEGER NOT NULL,
              currency TEXT NOT NULL,account_codes_json TEXT NOT NULL,max_exposure_minor INTEGER NOT NULL,
              risk_limit_evidence_ref TEXT NOT NULL,classification_evidence_ref TEXT NOT NULL,
              risk_notes TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,
              UNIQUE(compartment,version));
            CREATE TABLE IF NOT EXISTS treasury_compartment_reviews(
              review_id TEXT PRIMARY KEY,compartment_id TEXT NOT NULL,reviewer_agent_id TEXT NOT NULL,
              decision TEXT NOT NULL,rationale TEXT NOT NULL,evidence_ref TEXT NOT NULL,
              conflict_of_interest INTEGER NOT NULL,conflict_declaration_ref TEXT NOT NULL,created_at TEXT NOT NULL,
              UNIQUE(compartment_id,reviewer_agent_id));
            CREATE TABLE IF NOT EXISTS treasury_compartment_events(
              event_id TEXT PRIMARY KEY,compartment_id TEXT NOT NULL,actor_id TEXT NOT NULL,
              event_type TEXT NOT NULL,evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS treasury_compartment_terms_immutable
              BEFORE UPDATE OF compartment,version,currency,account_codes_json,max_exposure_minor,
                risk_limit_evidence_ref,classification_evidence_ref,risk_notes
              ON treasury_compartment_versions BEGIN SELECT RAISE(ABORT,'treasury compartment terms immutable'); END;
            CREATE TRIGGER IF NOT EXISTS treasury_compartment_reviews_no_update
              BEFORE UPDATE ON treasury_compartment_reviews BEGIN SELECT RAISE(ABORT,'treasury reviews immutable'); END;
            CREATE TRIGGER IF NOT EXISTS treasury_compartment_reviews_no_delete
              BEFORE DELETE ON treasury_compartment_reviews BEGIN SELECT RAISE(ABORT,'treasury reviews immutable'); END;
            CREATE TRIGGER IF NOT EXISTS treasury_compartment_events_no_update
              BEFORE UPDATE ON treasury_compartment_events BEGIN SELECT RAISE(ABORT,'treasury events immutable'); END;
            CREATE TRIGGER IF NOT EXISTS treasury_compartment_events_no_delete
              BEFORE DELETE ON treasury_compartment_events BEGIN SELECT RAISE(ABORT,'treasury events immutable'); END;
            """)
    def _owner(self,token,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Treasury Owner authorization requires the consuming transaction")
        ident=self.owner_sessions.verify(token,_connection=_connection)
        if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
    def _reviewer(self,token,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Treasury reviewer authorization requires the consuming transaction")
        try: _,principal=self.runtime_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Verified treasury reviewer session required") from exc
        reviewer=getattr(principal,"agent_id",None);departments=set(getattr(principal,"departments",()) or ())
        if not isinstance(reviewer,str) or not reviewer or not departments.intersection(self.REVIEW_DEPARTMENTS):
            raise PermissionError("Qualified accounting/finance/audit reviewer required")
        return reviewer
    def create_draft(self,*,owner_session,compartment,version,currency,account_codes,
                     max_exposure_minor,risk_limit_evidence_ref,classification_evidence_ref,risk_notes):
        if compartment not in self.COMPARTMENTS: raise TreasuryCompartmentError("Unknown treasury compartment")
        if isinstance(version,bool) or not isinstance(version,int) or version<1: raise TreasuryCompartmentError("Version must be positive")
        if not isinstance(currency,str) or not re.fullmatch(r"[A-Za-z]{3}",currency): raise TreasuryCompartmentError("Currency must be a three-letter code")
        if isinstance(max_exposure_minor,bool) or not isinstance(max_exposure_minor,int) or not 0<=max_exposure_minor<=(1<<63)-1:
            raise TreasuryCompartmentError("Risk limit must be bounded non-negative integer minor units")
        if compartment in {"TRADING","DEFI_EXPOSURE","REWARDS"} and max_exposure_minor!=0:
            raise TreasuryCompartmentError("Trading, DeFi and Rewards exposure limits must remain zero until a separate legal and financial authorization")
        if not isinstance(account_codes,list) or not 1<=len(account_codes)<=30:
            raise TreasuryCompartmentError("One to thirty canonical account codes are required")
        clean=[]
        for code in account_codes:
            code=_ref(code,"Account code",32)
            if code in clean: raise TreasuryCompartmentError("Duplicate account codes are not permitted")
            clean.append(code)
        limit_ref=_ref(risk_limit_evidence_ref,"Risk-limit evidence")
        class_ref=_ref(classification_evidence_ref,"Classification evidence")
        notes=_ref(risk_notes,"Risk notes",1000)
        now=_now();cid="treasury-"+uuid.uuid4().hex
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            applied_codes=set()
            for (raw_accounts,) in db.execute("""SELECT t.accounts_json FROM accounting_chart_templates t
                JOIN accounting_applied_charts a ON a.template_id=t.template_id""").fetchall():
                applied_codes.update(item["account_code"] for item in json.loads(raw_accounts))
            for code in clean:
                row=db.execute("SELECT account_type,active FROM accounts WHERE account_code=?",(code,)).fetchone()
                if not row or row[0]!="ASSET" or row[1]!=1 or code not in applied_codes:
                    raise TreasuryCompartmentError("Treasury classifications may reference only active ASSET accounts in an applied approved chart")
            current=db.execute("SELECT MAX(version) FROM treasury_compartment_versions WHERE compartment=?",(compartment,)).fetchone()[0]
            if current is not None and version<=current: raise TreasuryCompartmentError("Compartment versions must increase monotonically")
            db.execute("INSERT INTO treasury_compartment_versions VALUES(?,?,?,?,?,?,?,?,?,'DRAFT',?,?)",
                (cid,compartment,version,currency.upper(),json.dumps(clean),max_exposure_minor,limit_ref,class_ref,notes,now,now))
            db.execute("INSERT INTO treasury_compartment_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),cid,self.owner_id,"TREASURY_COMPARTMENT_DRAFT_RECORDED",class_ref,
                 json.dumps({"compartment":compartment,"version":version,"max_exposure_minor":max_exposure_minor,"execution":"DISABLED"},sort_keys=True),now))
        return {"compartment_id":cid,"status":"DRAFT","execution":"DISABLED","custody":"DISABLED"}
    def review(self,*,agent_token,compartment_id,decision,rationale,evidence_ref,conflict_of_interest,conflict_declaration_ref):
        if decision not in {"APPROVE_CLASSIFICATION","REJECT"} or not isinstance(conflict_of_interest,bool):
            raise TreasuryCompartmentError("Invalid review decision or conflict declaration")
        if conflict_of_interest and decision=="APPROVE_CLASSIFICATION": raise TreasuryCompartmentError("Conflicted reviewer cannot approve")
        rationale=_ref(rationale,"Review rationale",1000);evidence=_ref(evidence_ref,"Review evidence")
        conflict_ref=_ref(conflict_declaration_ref,"Conflict declaration");now=_now()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            reviewer=self._reviewer(agent_token,_connection=db)
            row=db.execute("SELECT status FROM treasury_compartment_versions WHERE compartment_id=?",(compartment_id,)).fetchone()
            if not row or row[0]!="DRAFT": raise TreasuryCompartmentError("Only draft compartment versions may be reviewed")
            db.execute("INSERT INTO treasury_compartment_reviews VALUES(?,?,?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),compartment_id,reviewer,decision,rationale,evidence,int(conflict_of_interest),conflict_ref,now))
            status="REVIEWED_NOT_FGT_APPROVED" if decision=="APPROVE_CLASSIFICATION" else "REJECTED"
            db.execute("UPDATE treasury_compartment_versions SET status=?,updated_at=? WHERE compartment_id=?",(status,now,compartment_id))
            db.execute("INSERT INTO treasury_compartment_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),compartment_id,reviewer,"TREASURY_COMPARTMENT_REVIEWED",evidence,
                 json.dumps({"decision":decision,"status":status,"conflict_of_interest":conflict_of_interest},sort_keys=True),now))
        return {"compartment_id":compartment_id,"status":status,"reviewer_agent_id":reviewer}
    def approve(self,*,owner_session,compartment_id,approval_evidence_ref):
        evidence=_ref(approval_evidence_ref,"FGT approval evidence");now=_now()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            row=db.execute("SELECT compartment,status,account_codes_json,max_exposure_minor FROM treasury_compartment_versions WHERE compartment_id=?",(compartment_id,)).fetchone()
            if not row or row[1]!="REVIEWED_NOT_FGT_APPROVED": raise TreasuryCompartmentError("Independent positive review required")
            codes=json.loads(row[2])
            active=db.execute("SELECT compartment,account_codes_json FROM treasury_compartment_versions WHERE status='APPROVED_READ_ONLY_CLASSIFICATION'").fetchall()
            used={code for item in active if item[0]!=row[0] for code in json.loads(item[1])}
            if any(code in used for code in codes): raise TreasuryCompartmentError("An ASSET account cannot be assigned to multiple active treasury compartments")
            superseded=db.execute("""SELECT compartment_id,version FROM treasury_compartment_versions
                WHERE compartment=? AND status='APPROVED_READ_ONLY_CLASSIFICATION'""",(row[0],)).fetchall()
            db.execute("UPDATE treasury_compartment_versions SET status='SUPERSEDED',updated_at=? WHERE compartment=? AND status='APPROVED_READ_ONLY_CLASSIFICATION'",(now,row[0]))
            for previous_id,previous_version in superseded:
                db.execute("INSERT INTO treasury_compartment_events VALUES(?,?,?,?,?,?,?)",
                    (str(uuid.uuid4()),previous_id,self.owner_id,"TREASURY_COMPARTMENT_SUPERSEDED",evidence,
                     json.dumps({"status":"SUPERSEDED","version":previous_version,
                         "superseded_by_compartment_id":compartment_id,
                         "execution":"DISABLED"},sort_keys=True),now))
            db.execute("UPDATE treasury_compartment_versions SET status='APPROVED_READ_ONLY_CLASSIFICATION',updated_at=? WHERE compartment_id=?",(now,compartment_id))
            db.execute("INSERT INTO treasury_compartment_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),compartment_id,self.owner_id,"TREASURY_COMPARTMENT_APPROVED_READ_ONLY",evidence,
                 json.dumps({"status":"APPROVED_READ_ONLY_CLASSIFICATION","max_exposure_minor":row[3],
                  "execution":"DISABLED","custody":"DISABLED","withdrawals":"DISABLED"},sort_keys=True),now))
        return {"compartment_id":compartment_id,"status":"APPROVED_READ_ONLY_CLASSIFICATION",
                "execution":"DISABLED","custody":"DISABLED","withdrawals":"DISABLED"}
    def suspend(self,*,owner_session,compartment_id,evidence_ref,reason):
        evidence=_ref(evidence_ref,"Suspension evidence");note=_ref(reason,"Suspension reason",500);now=_now()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            row=db.execute("SELECT status FROM treasury_compartment_versions WHERE compartment_id=?",(compartment_id,)).fetchone()
            if not row or row[0]!="APPROVED_READ_ONLY_CLASSIFICATION": raise TreasuryCompartmentError("Only approved classifications may be suspended")
            db.execute("UPDATE treasury_compartment_versions SET status='SUSPENDED',updated_at=? WHERE compartment_id=?",(now,compartment_id))
            db.execute("INSERT INTO treasury_compartment_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),compartment_id,self.owner_id,"TREASURY_COMPARTMENT_SUSPENDED",evidence,
                 json.dumps({"reason":note,"status":"SUSPENDED"},sort_keys=True),now))
        return {"compartment_id":compartment_id,"status":"SUSPENDED"}
    def list_compartments(self,*,owner_session,limit=100,
                          _connection:sqlite3.Connection|None=None):
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200: raise TreasuryCompartmentError("limit must be 1..200")
        if _connection is not None:
            if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
                raise PermissionError("Shared treasury reads require an active caller transaction")
            self._owner(owner_session,_connection=_connection)
            cursor=_connection.execute("SELECT compartment_id,compartment,version,currency,account_codes_json,max_exposure_minor,risk_limit_evidence_ref,classification_evidence_ref,risk_notes,status,created_at,updated_at FROM treasury_compartment_versions ORDER BY created_at DESC LIMIT ?",(limit,))
            columns=[column[0] for column in cursor.description]
            rows=[dict(zip(columns,row)) for row in cursor.fetchall()]
        else:
            with closing(sqlite3.connect(self.database)) as db, db:
                db.execute("BEGIN")
                self._owner(owner_session,_connection=db)
                db.row_factory=sqlite3.Row
                rows=db.execute("SELECT compartment_id,compartment,version,currency,account_codes_json,max_exposure_minor,risk_limit_evidence_ref,classification_evidence_ref,risk_notes,status,created_at,updated_at FROM treasury_compartment_versions ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        return [dict(x)|{"account_codes":json.loads(x["account_codes_json"]),
            "execution":"DISABLED","custody":"DISABLED","withdrawals":"DISABLED",
            "actual_balance":"NOT_COMPUTED","actual_exposure":"NOT_VERIFIED"} for x in rows]
