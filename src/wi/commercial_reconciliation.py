"""Owner-controlled commercial payout-to-bank evidence reconciliation.

This records evidence references and a reviewer decision; it cannot authenticate a
bank statement, connect to a bank, move funds, or certify statutory accounting.
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .accounting import DoubleEntryBook
from .commercial_event_ledger import append_commercial_event, ensure_commercial_projection_schema


class CommercialReconciliationError(ValueError):
    """A payout/bank evidence match violates the commercial reconciliation contract."""


class CommercialReconciliationDenied(PermissionError):
    """The caller is outside the authenticated commercial reconciliation boundary."""


class CommercialSettlementReconciliation:
    REVIEW_DEPARTMENTS = frozenset({
        "finance-operations", "financial-intelligence", "accounting", "audit",
        "research-ventures", "research",
    })
    REVIEW_SKILLS = frozenset({"accounting", "finance", "reconciliation", "audit", "review"})
    SHA256 = re.compile(r"^[0-9a-f]{64}$")
    MAX_MINOR_UNITS = (1 << 63) - 1

    def __init__(self, database: str | Path, *, accounting: DoubleEntryBook,
                 owner_sessions: Any, runtime_sessions: Any, owner_id: str = "FGT",
                 ledger: Any = None):
        if owner_id != "FGT":
            raise ValueError("Commercial reconciliation authority must be bound to FGT")
        canonical_database = Path(database).resolve()
        for label, authority in (
            ("DoubleEntryBook", accounting),
            ("OwnerSessionAuthority", owner_sessions),
            ("RuntimeSessionAuthority", runtime_sessions),
        ):
            authority_database = getattr(authority, "database", None)
            if (authority_database is None
                    or Path(authority_database).resolve() != canonical_database):
                raise ValueError(
                    f"CommercialSettlementReconciliation and {label} must share one canonical SQLite database"
                )
        if not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if not callable(getattr(runtime_sessions, "verify", None)):
            raise ValueError("Trusted runtime SessionAuthority is required")
        if ledger is None:
            raise ValueError("Authenticated CommercialSettlementReconciliation requires the canonical EventLedger")
        self.database = str(canonical_database)
        self.accounting = accounting
        self.ledger = ledger
        if ledger is not None:
            ledger_database = getattr(ledger, "database", None)
            if ledger_database is None or Path(ledger_database).resolve() != canonical_database:
                raise ValueError("CommercialSettlementReconciliation and EventLedger must share one canonical SQLite database")
            ensure_commercial_projection_schema(self.database)
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS commercial_bank_statement_lines(
                    statement_line_id TEXT PRIMARY KEY,
                    statement_ref TEXT NOT NULL,
                    source_sha256 TEXT NOT NULL,
                    bank_account_ref_hash TEXT NOT NULL,
                    bank_account_code TEXT NOT NULL,
                    line_ref TEXT NOT NULL,
                    external_reference TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    amount_minor INTEGER NOT NULL CHECK(amount_minor>0),
                    direction TEXT NOT NULL CHECK(direction='CREDIT'),
                    booked_at TEXT NOT NULL,
                    recorded_by TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    UNIQUE(statement_ref,line_ref)
                );
                CREATE TABLE IF NOT EXISTS commercial_bank_statement_reviews(
                    review_id TEXT PRIMARY KEY,
                    statement_line_id TEXT NOT NULL REFERENCES commercial_bank_statement_lines(statement_line_id),
                    reviewer_id TEXT NOT NULL,
                    reviewer_runtime_version TEXT NOT NULL,
                    review_state TEXT NOT NULL CHECK(review_state IN ('APPROVED','NEEDS_MORE_EVIDENCE','REJECTED')),
                    rationale_ref TEXT NOT NULL,
                    reviewed_at TEXT NOT NULL,
                    UNIQUE(statement_line_id,reviewer_id)
                );
                CREATE TABLE IF NOT EXISTS commercial_settlement_reconciliations(
                    reconciliation_id TEXT PRIMARY KEY,
                    settlement_id TEXT NOT NULL UNIQUE REFERENCES commercial_settlements(settlement_id),
                    statement_line_id TEXT NOT NULL UNIQUE REFERENCES commercial_bank_statement_lines(statement_line_id),
                    owner_id TEXT NOT NULL,
                    matched_at TEXT NOT NULL,
                    match_state TEXT NOT NULL CHECK(match_state='OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED')
                );
                CREATE TABLE IF NOT EXISTS commercial_settlement_accounting_drafts(
                    reconciliation_id TEXT PRIMARY KEY REFERENCES commercial_settlement_reconciliations(reconciliation_id),
                    journal_entry_id TEXT NOT NULL UNIQUE REFERENCES journal_entries(entry_id),
                    bank_account_code TEXT NOT NULL,
                    provider_clearing_account_code TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    net_minor INTEGER NOT NULL CHECK(net_minor>0),
                    source_sha256 TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commercial_settlement_accounting_events(
                    event_id TEXT PRIMARY KEY,
                    reconciliation_id TEXT NOT NULL REFERENCES commercial_settlement_reconciliations(reconciliation_id),
                    event_type TEXT NOT NULL CHECK(event_type IN ('DRAFT_CREATED','JOURNAL_POSTED')),
                    journal_entry_id TEXT NOT NULL REFERENCES journal_entries(entry_id),
                    actor_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(reconciliation_id,event_type),
                    UNIQUE(journal_entry_id,event_type)
                );
                CREATE TRIGGER IF NOT EXISTS bank_statement_lines_no_update
                    BEFORE UPDATE ON commercial_bank_statement_lines
                    BEGIN SELECT RAISE(ABORT,'bank statement evidence is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS bank_statement_lines_no_delete
                    BEFORE DELETE ON commercial_bank_statement_lines
                    BEGIN SELECT RAISE(ABORT,'bank statement evidence is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS bank_statement_reviews_no_update
                    BEFORE UPDATE ON commercial_bank_statement_reviews
                    BEGIN SELECT RAISE(ABORT,'bank statement reviews are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS bank_statement_reviews_no_delete
                    BEFORE DELETE ON commercial_bank_statement_reviews
                    BEGIN SELECT RAISE(ABORT,'bank statement reviews are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS settlement_reconciliations_no_update
                    BEFORE UPDATE ON commercial_settlement_reconciliations
                    BEGIN SELECT RAISE(ABORT,'commercial reconciliations are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS settlement_reconciliations_no_delete
                    BEFORE DELETE ON commercial_settlement_reconciliations
                    BEGIN SELECT RAISE(ABORT,'commercial reconciliations are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS settlement_accounting_drafts_no_update
                    BEFORE UPDATE ON commercial_settlement_accounting_drafts
                    BEGIN SELECT RAISE(ABORT,'accounting draft links are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS settlement_accounting_drafts_no_delete
                    BEFORE DELETE ON commercial_settlement_accounting_drafts
                    BEGIN SELECT RAISE(ABORT,'accounting draft links are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS settlement_accounting_events_no_update
                    BEFORE UPDATE ON commercial_settlement_accounting_events
                    BEGIN SELECT RAISE(ABORT,'accounting linkage events are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS settlement_accounting_events_no_delete
                    BEFORE DELETE ON commercial_settlement_accounting_events
                    BEGIN SELECT RAISE(ABORT,'accounting linkage events are immutable'); END;
            """)
            columns = {row[1] for row in db.execute("PRAGMA table_info(commercial_bank_statement_lines)")}
            if "bank_account_code" not in columns:
                db.execute("ALTER TABLE commercial_bank_statement_lines ADD COLUMN bank_account_code TEXT")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        return db

    @contextmanager
    def _connection(self):
        db = self._connect()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None):
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise CommercialReconciliationDenied("A valid FGT Owner session is required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise CommercialReconciliationDenied("Only FGT may record statement evidence or approve matches")
        return identity

    def _reviewer(self, token: str, *, _connection: sqlite3.Connection | None = None):
        try:
            _, principal = self.runtime_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise CommercialReconciliationDenied("A valid independent runtime reviewer session is required") from exc
        if not (set(principal.departments) & self.REVIEW_DEPARTMENTS):
            raise CommercialReconciliationDenied("Reviewer is outside the approved finance/review departments")
        if not (set(principal.skills) & self.REVIEW_SKILLS):
            raise CommercialReconciliationDenied("Reviewer lacks an accounting, finance, reconciliation or audit competency")
        return principal

    @staticmethod
    def _text(value: Any, field: str, maximum: int = 512) -> str:
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
            raise CommercialReconciliationError(f"{field} must be a non-empty bounded string")
        if any(ord(char) < 32 for char in value):
            raise CommercialReconciliationError(f"{field} contains control characters")
        return value.strip()

    @staticmethod
    def _timestamp(value: Any, field: str) -> str:
        if not isinstance(value, str):
            raise CommercialReconciliationError(f"{field} must be an ISO-8601 timestamp")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise CommercialReconciliationError(f"{field} must be an ISO-8601 timestamp") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise CommercialReconciliationError(f"{field} must include a timezone offset")
        return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds")

    def record_statement_line(self, *, owner_token: str, statement_ref: str,
                              source_sha256: str, bank_account_ref_hash: str,
                              bank_account_code: str, line_ref: str,
                              external_reference: str, currency: str,
                              amount_minor: int, booked_at: str) -> dict[str, Any]:
        owner = self._owner(owner_token)
        statement_ref = self._text(statement_ref, "statement_ref")
        line_ref = self._text(line_ref, "line_ref")
        external_reference = self._text(external_reference, "external_reference")
        if not isinstance(source_sha256, str) or not self.SHA256.fullmatch(source_sha256):
            raise CommercialReconciliationError("Statement source requires a lowercase SHA-256 digest")
        if not isinstance(bank_account_ref_hash, str) or not self.SHA256.fullmatch(bank_account_ref_hash):
            raise CommercialReconciliationError("Bank account identity must be pseudonymized with SHA-256")
        if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
            raise CommercialReconciliationError("Currency must be a three-letter uppercase code")
        if (isinstance(amount_minor, bool) or not isinstance(amount_minor, int)
                or amount_minor <= 0 or amount_minor > self.MAX_MINOR_UNITS):
            raise CommercialReconciliationError("Statement amount must be a positive signed-64-bit integer")
        bank_code = self._text(bank_account_code, "bank_account_code", 32)
        booked = self._timestamp(booked_at, "booked_at")
        recorded = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        statement_line_id = "bankline-" + uuid.uuid4().hex
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner = self._owner(owner_token, _connection=db)
            if transaction_owner.nonce != owner.nonce:
                raise CommercialReconciliationDenied("Owner session changed or was revoked before statement recording")
            owner = transaction_owner
            account = db.execute("SELECT account_type,active FROM accounts WHERE account_code=?",
                                 (bank_code,)).fetchone()
            if account is None or account["account_type"] != "ASSET" or account["active"] != 1:
                raise CommercialReconciliationError("Statement line must map to an existing active Bank ASSET account")
            db.execute("""INSERT INTO commercial_bank_statement_lines
                (statement_line_id,statement_ref,source_sha256,bank_account_ref_hash,bank_account_code,
                 line_ref,external_reference,currency,amount_minor,direction,booked_at,recorded_by,recorded_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (statement_line_id, statement_ref, source_sha256, bank_account_ref_hash,
                 bank_code, line_ref, external_reference, currency, amount_minor, "CREDIT",
                 booked, owner.owner_id, recorded))
            append_commercial_event(self.ledger, db,
                event_key=f"commercial:statement-line:{statement_line_id}:recorded",
                actor_id=owner.owner_id, actor_version="owner-session-authority-contract-v1",
                event_type="COMMERCIAL_BANK_STATEMENT_LINE_RECORDED",
                aggregate_id=statement_line_id, correlation_id=statement_line_id,
                payload={"statement_line_id":statement_line_id,
                    "statement_ref_sha256":hashlib.sha256(statement_ref.encode("utf-8")).hexdigest(),
                    "source_sha256":source_sha256,"bank_account_ref_hash":bank_account_ref_hash,
                    "bank_account_code":bank_code,"currency":currency,"amount_minor":amount_minor,
                    "direction":"CREDIT","evidence_state":"OWNER_RECORDED_NOT_BANK_VERIFIED"},
                timestamp_utc=recorded)
        return {"statement_line_id": statement_line_id, "currency": currency,
                "amount_minor": amount_minor, "direction": "CREDIT",
                "evidence_state": "OWNER_RECORDED_NOT_BANK_VERIFIED"}

    def get_statement_line_for_review(self, *, agent_token: str,
                                       statement_line_id: str) -> dict[str, Any]:
        reviewer = self._reviewer(agent_token)
        with self._connection() as db:
            # Linearize this privileged read against session revocation and keep
            # identity verification plus evidence access on one canonical connection.
            db.execute("BEGIN IMMEDIATE")
            transaction_reviewer = self._reviewer(agent_token, _connection=db)
            if (transaction_reviewer.agent_id != reviewer.agent_id
                    or transaction_reviewer.runtime_version != reviewer.runtime_version):
                raise CommercialReconciliationDenied(
                    "Reviewer session changed or was revoked before statement evidence read"
                )
            reviewer = transaction_reviewer
            row = db.execute("""SELECT statement_line_id,statement_ref,source_sha256,
                bank_account_ref_hash,bank_account_code,line_ref,external_reference,currency,amount_minor,
                direction,booked_at,recorded_by,recorded_at
                FROM commercial_bank_statement_lines WHERE statement_line_id=?""",
                (statement_line_id,)).fetchone()
            if row is None:
                raise CommercialReconciliationError("Unknown bank statement line")
            if row["recorded_by"] == reviewer.agent_id:
                raise CommercialReconciliationDenied("Evidence authors cannot independently review their own statement line")
        return dict(row) | {
            "review_scope": "RECORDED_REFERENCE_AND_METADATA_ONLY",
            "source_bytes_available": False,
            "external_bank_authenticity_verified": False,
        }

    def review_statement_line(self, *, agent_token: str, statement_line_id: str,
                              review_state: str, rationale_ref: str) -> dict[str, Any]:
        reviewer = self._reviewer(agent_token)
        if not isinstance(review_state, str) or review_state not in {"APPROVED", "NEEDS_MORE_EVIDENCE", "REJECTED"}:
            raise CommercialReconciliationError("Unsupported independent review state")
        rationale = self._text(rationale_ref, "rationale_ref")
        review_id = "bankreview-" + uuid.uuid4().hex
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_reviewer = self._reviewer(agent_token, _connection=db)
            if (transaction_reviewer.agent_id != reviewer.agent_id
                    or transaction_reviewer.runtime_version != reviewer.runtime_version):
                raise CommercialReconciliationDenied("Reviewer session changed or was revoked before review commit")
            reviewer = transaction_reviewer
            line = db.execute("SELECT recorded_by FROM commercial_bank_statement_lines WHERE statement_line_id=?",
                              (statement_line_id,)).fetchone()
            if line is None:
                raise CommercialReconciliationError("Unknown bank statement line")
            if line["recorded_by"] == reviewer.agent_id:
                raise CommercialReconciliationDenied("The evidence author cannot independently review the same statement line")
            reviewed_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
            db.execute("INSERT INTO commercial_bank_statement_reviews VALUES(?,?,?,?,?,?,?)",
                (review_id, statement_line_id, reviewer.agent_id, reviewer.runtime_version,
                 review_state, rationale, reviewed_at))
            append_commercial_event(self.ledger, db,
                event_key=f"commercial:statement-review:{review_id}:recorded",
                actor_id=reviewer.agent_id, actor_version=reviewer.runtime_version,
                event_type="COMMERCIAL_BANK_STATEMENT_LINE_REVIEWED",
                aggregate_id=statement_line_id, correlation_id=statement_line_id,
                payload={"review_id":review_id,"statement_line_id":statement_line_id,
                    "reviewer_id":reviewer.agent_id,"reviewer_runtime_version":reviewer.runtime_version,
                    "review_state":review_state,
                    "rationale_ref_sha256":hashlib.sha256(rationale.encode("utf-8")).hexdigest(),
                    "external_bank_authenticity_verified":False},
                timestamp_utc=reviewed_at)
        return {"review_id": review_id, "statement_line_id": statement_line_id,
                "review_state": review_state,
                "external_bank_authenticity_verified": False}

    def approve_match(self, *, owner_token: str, settlement_id: str,
                      statement_line_id: str) -> dict[str, Any]:
        owner = self._owner(owner_token)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner = self._owner(owner_token, _connection=db)
            if transaction_owner.nonce != owner.nonce:
                raise CommercialReconciliationDenied("Owner session changed or was revoked before settlement matching")
            owner = transaction_owner
            actor = owner.owner_id
            settlement = db.execute("""SELECT s.settlement_id,s.order_id,s.provider,s.payout_ref,s.currency,
                s.gross_minor,s.fee_minor,s.net_minor,s.evidence_ref,s.reconciled_at,o.status AS order_status
                FROM commercial_settlements s JOIN commercial_orders o ON o.order_id=s.order_id
                WHERE s.settlement_id=?""", (settlement_id,)).fetchone()
            line = db.execute("""SELECT statement_line_id,external_reference,currency,
                amount_minor,booked_at FROM commercial_bank_statement_lines
                WHERE statement_line_id=?""", (statement_line_id,)).fetchone()
            review = db.execute("""SELECT review_state FROM commercial_bank_statement_reviews
                WHERE statement_line_id=? ORDER BY reviewed_at DESC LIMIT 1""", (statement_line_id,)).fetchone()
            if settlement is None or line is None:
                raise CommercialReconciliationError("Unknown settlement or statement line")
            if settlement["order_status"] != "SETTLED":
                raise CommercialReconciliationError("The canonical order must remain in SETTLED state before bank matching")
            if review is None or review["review_state"] != "APPROVED":
                raise CommercialReconciliationError("An independent APPROVED statement-reference review is required")
            if (settlement["currency"] != line["currency"]
                    or settlement["net_minor"] != line["amount_minor"]
                    or settlement["payout_ref"] != line["external_reference"]):
                raise CommercialReconciliationError("Payout reference, currency and net amount must exactly match the reviewed bank statement line")
            booked = datetime.fromisoformat(line["booked_at"])
            if booked.tzinfo is None or booked.utcoffset() is None:
                raise CommercialReconciliationError("Bank statement booking timestamp must include a timezone")
            reconciliation_id = "commercial-recon-" + uuid.uuid4().hex
            matched_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
            db.execute("INSERT INTO commercial_settlement_reconciliations VALUES(?,?,?,?,?,?)",
                (reconciliation_id, settlement_id, statement_line_id, actor,
                 matched_at, "OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED"))
            append_commercial_event(self.ledger, db,
                event_key=f"commercial:reconciliation:{reconciliation_id}:matched",
                actor_id=actor, actor_version="owner-session-authority-contract-v1",
                event_type="COMMERCIAL_SETTLEMENT_MATCHED",
                aggregate_id=reconciliation_id, correlation_id=settlement["order_id"],
                payload={"reconciliation_id":reconciliation_id,"settlement_id":settlement_id,
                    "statement_line_id":statement_line_id,"order_id":settlement["order_id"],
                    "match_state":"OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED",
                    "bank_verified":False},
                timestamp_utc=matched_at)
        return {"reconciliation_id": reconciliation_id, "settlement_id": settlement_id,
                "statement_line_id": statement_line_id,
                "status": "OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED",
                "bank_verified": False}

    def prepare_accounting_draft(self, *, owner_token: str, reconciliation_id: str,
                                 provider_clearing_account_code: str) -> dict[str, Any]:
        owner = self._owner(owner_token)
        clearing_code = self._text(provider_clearing_account_code, "provider_clearing_account_code", 32)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner = self._owner(owner_token, _connection=db)
            if transaction_owner.nonce != owner.nonce:
                raise CommercialReconciliationDenied("Owner session changed or was revoked before accounting draft creation")
            owner = transaction_owner
            match = db.execute("""SELECT r.reconciliation_id,s.settlement_id,s.order_id,s.currency,s.net_minor,
                l.source_sha256,l.statement_ref,l.line_ref,l.bank_account_code,o.status AS order_status,
                (SELECT review_state FROM commercial_bank_statement_reviews
                 WHERE statement_line_id=r.statement_line_id ORDER BY reviewed_at DESC LIMIT 1) AS review_state
                FROM commercial_settlement_reconciliations r
                JOIN commercial_settlements s ON s.settlement_id=r.settlement_id
                JOIN commercial_orders o ON o.order_id=s.order_id
                JOIN commercial_bank_statement_lines l ON l.statement_line_id=r.statement_line_id
                WHERE r.reconciliation_id=?""", (reconciliation_id,)).fetchone()
            if match is None or match["order_status"] != "SETTLED" or match["review_state"] != "APPROVED":
                raise CommercialReconciliationError("A current Owner match and independent APPROVED review are required")
            bank_code = match["bank_account_code"]
            if bank_code == clearing_code:
                raise CommercialReconciliationError("Bank and provider-clearing accounts must be distinct")
            accounts = db.execute("""SELECT account_code,account_type,active FROM accounts
                WHERE account_code IN (?,?)""", (bank_code, clearing_code)).fetchall()
            account_map = {row["account_code"]: row for row in accounts}
            if set(account_map) != {bank_code, clearing_code}:
                raise CommercialReconciliationError("Both configured accounting accounts must exist")
            if any(row["account_type"] != "ASSET" or row["active"] != 1 for row in account_map.values()):
                raise CommercialReconciliationError("Bank and provider-clearing accounts must be active ASSET accounts")
            settlement_id = match["settlement_id"]
            journal_id = self.accounting.create_journal(
                currency=match["currency"],
                description=f"Provider payout transfer for {settlement_id}",
                source_reference=f"commercial-reconciliation:{reconciliation_id}",
                source_sha256=match["source_sha256"],
                idempotency_key=f"commercial-payout-transfer:{settlement_id}",
                lines=[
                    {"account_code": bank_code, "side": "DEBIT", "amount_minor": match["net_minor"],
                     "memo": "Payout matched to Owner-recorded bank statement reference"},
                    {"account_code": clearing_code, "side": "CREDIT", "amount_minor": match["net_minor"],
                     "memo": "Reduce provider clearing receivable"},
                ],
                _connection=db,
            )
            draft_recorded_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
            draft_cursor = db.execute("INSERT OR IGNORE INTO commercial_settlement_accounting_drafts VALUES(?,?,?,?,?,?,?,?,?)",
                (reconciliation_id, journal_id, bank_code, clearing_code, match["currency"],
                 match["net_minor"], match["source_sha256"], owner.owner_id, draft_recorded_at))
            db.execute("INSERT OR IGNORE INTO commercial_settlement_accounting_events VALUES(?,?,?,?,?,?)",
                ("acctlink-" + uuid.uuid4().hex, reconciliation_id, "DRAFT_CREATED",
                 journal_id, owner.owner_id, draft_recorded_at))
            journal_status = self.accounting.get_journal(journal_id, _connection=db)["status"]
            if draft_cursor.rowcount > 0:
                append_commercial_event(self.ledger, db,
                    event_key=f"commercial:accounting:{reconciliation_id}:draft",
                    actor_id=owner.owner_id, actor_version="owner-session-authority-contract-v1",
                    event_type="COMMERCIAL_ACCOUNTING_DRAFT_PREPARED",
                    aggregate_id=reconciliation_id, correlation_id=match["order_id"],
                    payload={"reconciliation_id":reconciliation_id,"settlement_id":settlement_id,
                        "journal_entry_id":journal_id,"bank_account_code":bank_code,
                        "provider_clearing_account_code":clearing_code,"currency":match["currency"],
                        "net_minor":match["net_minor"],"journal_status":journal_status,
                        "revenue_recognition_performed":False,"tax_classification_performed":False},
                    timestamp_utc=draft_recorded_at)
        return {"reconciliation_id": reconciliation_id, "journal_entry_id": journal_id,
                "journal_status": journal_status,
                "accounting_effect": "BANK_ASSET_DEBIT_PROVIDER_CLEARING_ASSET_CREDIT",
                "revenue_recognition_performed": False, "tax_classification_performed": False}

    def post_accounting_draft(self, *, owner_token: str, reconciliation_id: str) -> dict[str, Any]:
        owner = self._owner(owner_token)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner = self._owner(owner_token, _connection=db)
            if transaction_owner.nonce != owner.nonce:
                raise CommercialReconciliationDenied("Owner session changed or was revoked before accounting posting")
            owner = transaction_owner
            link = db.execute("""SELECT d.journal_entry_id,d.net_minor,d.currency,s.order_id,
                d.source_sha256,d.bank_account_code,d.provider_clearing_account_code,
                (SELECT review_state FROM commercial_bank_statement_reviews
                 WHERE statement_line_id=r.statement_line_id ORDER BY reviewed_at DESC LIMIT 1) AS review_state,
                o.status AS order_status
                FROM commercial_settlement_accounting_drafts d
                JOIN commercial_settlement_reconciliations r ON r.reconciliation_id=d.reconciliation_id
                JOIN commercial_settlements s ON s.settlement_id=r.settlement_id
                JOIN commercial_orders o ON o.order_id=s.order_id
                JOIN commercial_bank_statement_lines l ON l.statement_line_id=r.statement_line_id
                WHERE d.reconciliation_id=?""", (reconciliation_id,)).fetchone()
            if link is None or link["review_state"] != "APPROVED" or link["order_status"] != "SETTLED":
                raise CommercialReconciliationError("A current Owner match, reviewed evidence and prepared accounting draft are required")
            journal = self.accounting.get_journal(link["journal_entry_id"], _connection=db)
            if (journal["currency"] != link["currency"]
                    or journal["source_sha256"] != link["source_sha256"]
                    or journal["source_reference"] != f"commercial-reconciliation:{reconciliation_id}"
                    or journal["status"] not in {"DRAFT", "POSTED"}
                    or journal["reversal_of"] is not None):
                raise CommercialReconciliationError("Accounting draft no longer matches the reviewed settlement evidence")
            debits = [line for line in journal["lines"] if line["side"] == "DEBIT"]
            credits = [line for line in journal["lines"] if line["side"] == "CREDIT"]
            if (len(journal["lines"]) != 2 or len(debits) != 1 or len(credits) != 1
                    or debits[0]["amount_minor"] != link["net_minor"]
                    or credits[0]["amount_minor"] != link["net_minor"]
                    or debits[0]["account_code"] != link["bank_account_code"]
                    or credits[0]["account_code"] != link["provider_clearing_account_code"]):
                raise CommercialReconciliationError("Accounting journal does not match the reconciled payout net")
            journal_was_draft = journal["status"] == "DRAFT"
            if journal_was_draft:
                self.accounting.post_journal(link["journal_entry_id"], _connection=db)
            posted_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
            db.execute("INSERT OR IGNORE INTO commercial_settlement_accounting_events VALUES(?,?,?,?,?,?)",
                ("acctlink-" + uuid.uuid4().hex, reconciliation_id, "JOURNAL_POSTED",
                 link["journal_entry_id"], owner.owner_id, posted_at))
            if journal_was_draft:
                append_commercial_event(self.ledger, db,
                    event_key=f"commercial:accounting:{reconciliation_id}:posted",
                    actor_id=owner.owner_id, actor_version="owner-session-authority-contract-v1",
                    event_type="COMMERCIAL_ACCOUNTING_JOURNAL_POSTED",
                    aggregate_id=reconciliation_id, correlation_id=link["order_id"],
                    payload={"reconciliation_id":reconciliation_id,
                        "journal_entry_id":link["journal_entry_id"],"journal_status":"POSTED",
                        "accounting_posted":True,"bank_verified":False,
                        "revenue_recognition_performed":False,"tax_classification_performed":False},
                    timestamp_utc=posted_at)
        return {"reconciliation_id": reconciliation_id, "journal_entry_id": link["journal_entry_id"],
                "journal_status": "POSTED", "accounting_posted": True,
                "bank_verified": False, "revenue_recognition_performed": False,
                "tax_classification_performed": False}

    def get_reconciliation(self, *, owner_token: str, reconciliation_id: str) -> dict[str, Any]:
        owner = self._owner(owner_token)
        with self._connection() as db:
            # Keep privileged reconciliation metadata behind a revocation-fenced
            # transaction, just like the write and approval paths.
            db.execute("BEGIN IMMEDIATE")
            transaction_owner = self._owner(owner_token, _connection=db)
            if transaction_owner.nonce != owner.nonce:
                raise CommercialReconciliationDenied(
                    "Owner session changed or was revoked before reconciliation read"
                )
            row = db.execute("""SELECT r.reconciliation_id,r.settlement_id,r.statement_line_id,
                r.match_state,l.statement_ref,l.line_ref,l.currency,l.amount_minor,l.booked_at,
                l.source_sha256,
                (SELECT review_state FROM commercial_bank_statement_reviews
                 WHERE statement_line_id=r.statement_line_id ORDER BY reviewed_at DESC LIMIT 1) AS review_state,
                CASE WHEN EXISTS(SELECT 1 FROM commercial_settlement_accounting_events
                    WHERE reconciliation_id=r.reconciliation_id AND event_type='JOURNAL_POSTED')
                    THEN 'JOURNAL_POSTED'
                    WHEN EXISTS(SELECT 1 FROM commercial_settlement_accounting_events
                    WHERE reconciliation_id=r.reconciliation_id AND event_type='DRAFT_CREATED')
                    THEN 'DRAFT_CREATED' ELSE 'NOT_LINKED' END AS accounting_state,
                (SELECT journal_entry_id FROM commercial_settlement_accounting_events
                 WHERE reconciliation_id=r.reconciliation_id AND event_type='DRAFT_CREATED') AS journal_entry_id
                FROM commercial_settlement_reconciliations r
                JOIN commercial_bank_statement_lines l ON l.statement_line_id=r.statement_line_id
                WHERE r.reconciliation_id=?""", (reconciliation_id,)).fetchone()
        if row is None:
            raise CommercialReconciliationError("Unknown reconciliation")
        return dict(row) | {"bank_verified": False,
            "limitations": ["Statement bytes and bank authenticity are not independently verified",
                            "No bank connection or cash movement is performed",
                            "Journal represents payout transfer only, not revenue recognition or tax treatment"]}
