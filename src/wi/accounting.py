"""Evidence-linked, immutable double-entry accounting core.

This is an internal bookkeeping primitive, not tax advice, a filing system,
custodian, payment processor or substitute for a qualified accountant.
Amounts are integer minor units; floating-point arithmetic is never used.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from contextlib import contextmanager, nullcontext
from pathlib import Path
from typing import Any, Iterable


class AccountingError(ValueError):
    """A journal or account violates an accounting invariant."""


class IdempotencyConflict(AccountingError):
    """An idempotency key was reused for a different payload."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _currency(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z]{3}", value):
        raise AccountingError("Currency must be a three-letter ISO-style code")
    return value.upper()


def _sha256(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise AccountingError("Source hash must be a lowercase SHA-256 digest")
    return value


class DoubleEntryBook:
    """SQLite-backed journal with per-currency balance and posted-entry immutability."""

    SCHEMA_VERSION = 2
    MAX_MINOR_UNITS = (1 << 63) - 1
    ACCOUNT_TYPES = {"ASSET", "LIABILITY", "EQUITY", "REVENUE", "EXPENSE"}
    SIDES = {"DEBIT", "CREDIT"}

    def __init__(self, database: str | Path):
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("A file-backed database is required for per-operation connections")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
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

    def _initialize(self) -> None:
        with self._connection() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1, self.SCHEMA_VERSION):
                raise AccountingError(f"Unsupported accounting schema version: {version}")
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS accounts (
                    account_code TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    account_type TEXT NOT NULL CHECK(account_type IN
                      ('ASSET','LIABILITY','EQUITY','REVENUE','EXPENSE')),
                    normal_balance TEXT NOT NULL CHECK(normal_balance IN ('DEBIT','CREDIT')),
                    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS journal_entries (
                    entry_id TEXT PRIMARY KEY,
                    currency TEXT NOT NULL CHECK(length(currency)=3),
                    description TEXT NOT NULL,
                    source_reference TEXT NOT NULL,
                    source_sha256 TEXT,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    payload_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('DRAFT','POSTED')),
                    created_at TEXT NOT NULL,
                    effective_date TEXT,
                    posted_at TEXT,
                    reversal_of TEXT UNIQUE REFERENCES journal_entries(entry_id)
                );
                CREATE TABLE IF NOT EXISTS journal_lines (
                    line_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_id TEXT NOT NULL REFERENCES journal_entries(entry_id),
                    line_number INTEGER NOT NULL,
                    account_code TEXT NOT NULL REFERENCES accounts(account_code),
                    side TEXT NOT NULL CHECK(side IN ('DEBIT','CREDIT')),
                    amount_minor INTEGER NOT NULL CHECK(amount_minor > 0),
                    memo TEXT NOT NULL DEFAULT '',
                    UNIQUE(entry_id, line_number)
                );
                CREATE INDEX IF NOT EXISTS idx_journal_entries_posted
                  ON journal_entries(status, posted_at);
                CREATE INDEX IF NOT EXISTS idx_journal_lines_account
                  ON journal_lines(account_code, entry_id);
                CREATE TRIGGER IF NOT EXISTS prevent_posted_entry_update
                BEFORE UPDATE ON journal_entries
                WHEN OLD.status = 'POSTED'
                BEGIN SELECT RAISE(ABORT, 'posted journal entries are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_posted_entry_delete
                BEFORE DELETE ON journal_entries
                WHEN OLD.status = 'POSTED'
                BEGIN SELECT RAISE(ABORT, 'posted journal entries cannot be deleted'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_posted_line_insert
                BEFORE INSERT ON journal_lines
                WHEN (SELECT status FROM journal_entries WHERE entry_id=NEW.entry_id) = 'POSTED'
                BEGIN SELECT RAISE(ABORT, 'cannot add lines to a posted entry'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_posted_line_update
                BEFORE UPDATE ON journal_lines
                WHEN (SELECT status FROM journal_entries WHERE entry_id=OLD.entry_id) = 'POSTED'
                BEGIN SELECT RAISE(ABORT, 'posted journal lines are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_posted_line_delete
                BEFORE DELETE ON journal_lines
                WHEN (SELECT status FROM journal_entries WHERE entry_id=OLD.entry_id) = 'POSTED'
                BEGIN SELECT RAISE(ABORT, 'posted journal lines cannot be deleted'); END;
            """)
            columns = {row[1] for row in db.execute("PRAGMA table_info(journal_entries)")}
            if "effective_date" not in columns:
                db.execute("ALTER TABLE journal_entries ADD COLUMN effective_date TEXT")
            db.execute("UPDATE journal_entries SET effective_date=substr(created_at,1,10) WHERE effective_date IS NULL")
            db.execute(f"PRAGMA user_version = {self.SCHEMA_VERSION}")

    def create_account(
        self, account_code: str, name: str, account_type: str,
        normal_balance: str | None = None,
    ) -> None:
        code = str(account_code).strip()
        title = str(name).strip()
        kind = str(account_type).upper()
        if not code or len(code) > 32 or not title or len(title) > 160:
            raise AccountingError("Account code/name is missing or too long")
        if kind not in self.ACCOUNT_TYPES:
            raise AccountingError("Unsupported account type")
        expected = "DEBIT" if kind in {"ASSET", "EXPENSE"} else "CREDIT"
        normal = (normal_balance or expected).upper()
        if normal not in self.SIDES:
            raise AccountingError("Normal balance must be DEBIT or CREDIT")
        if normal != expected:
            raise AccountingError("Normal balance must match the account type")
        with self._connection() as db:
            try:
                db.execute(
                    "INSERT INTO accounts VALUES (?,?,?,?,1,?)",
                    (code, title, kind, normal, _now()),
                )
            except sqlite3.IntegrityError as exc:
                raise AccountingError("Account code already exists or is invalid") from exc

    def set_account_active(self, account_code: str, active: bool) -> None:
        if not isinstance(active, bool):
            raise AccountingError("active must be boolean")
        with self._connection() as db:
            cur = db.execute(
                "UPDATE accounts SET active=? WHERE account_code=?",
                (int(active), account_code),
            )
            if cur.rowcount != 1:
                raise AccountingError("Unknown account code")

    def create_journal(
        self, *, currency: str, description: str, source_reference: str,
        idempotency_key: str, lines: Iterable[dict[str, Any]],
        source_sha256: str | None = None, reversal_of: str | None = None,
        effective_date: str | None = None,
        _connection: sqlite3.Connection | None = None,
    ) -> str:
        curr = _currency(currency)
        desc = str(description).strip()
        source = str(source_reference).strip()
        key = str(idempotency_key).strip()
        if not desc or len(desc) > 500 or not source or len(source) > 500:
            raise AccountingError("Description and source reference are required and bounded")
        if not key or len(key) > 160:
            raise AccountingError("A bounded idempotency key is required")
        digest = _sha256(source_sha256) if source_sha256 is not None else None
        effective = effective_date or _now()[:10]
        if not isinstance(effective, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", effective):
            raise AccountingError("effective_date must use YYYY-MM-DD")
        try:
            datetime.strptime(effective, "%Y-%m-%d")
        except ValueError as exc:
            raise AccountingError("effective_date is invalid") from exc
        normalized = []
        for number, line in enumerate(lines, start=1):
            if not isinstance(line, dict):
                raise AccountingError("Each journal line must be an object")
            account = str(line.get("account_code", "")).strip()
            side = str(line.get("side", "")).upper()
            amount = line.get("amount_minor")
            memo = str(line.get("memo", ""))
            if not account or side not in self.SIDES:
                raise AccountingError("Each line needs an account and DEBIT/CREDIT side")
            if (isinstance(amount, bool) or not isinstance(amount, int)
                    or amount <= 0 or amount > self.MAX_MINOR_UNITS):
                raise AccountingError("amount_minor must be a positive signed-64-bit integer")
            if len(memo) > 500:
                raise AccountingError("Line memo is too long")
            normalized.append({
                "line_number": number, "account_code": account, "side": side,
                "amount_minor": amount, "memo": memo,
            })
        if len(normalized) < 2 or len(normalized) > 200:
            raise AccountingError("A journal must contain between 2 and 200 lines")
        for side in self.SIDES:
            side_total = sum(line["amount_minor"] for line in normalized if line["side"] == side)
            if side_total > self.MAX_MINOR_UNITS:
                raise AccountingError("Journal side total exceeds SQLite signed 64-bit integer range")
        payload = {
            "currency": curr, "description": desc, "source_reference": source,
            "source_sha256": digest, "effective_date": effective,
            "lines": normalized, "reversal_of": reversal_of,
        }
        payload_hash = hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()
        entry_id = str(uuid.uuid4())
        try:
            if _connection is not None and (
                not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction
            ):
                raise AccountingError("Shared journal creation requires an active caller transaction")
            with (self._connection() if _connection is None else nullcontext(_connection)) as db:
                if _connection is None:
                    db.execute("BEGIN IMMEDIATE")
                existing = db.execute(
                    "SELECT entry_id,payload_sha256 FROM journal_entries WHERE idempotency_key=?",
                    (key,),
                ).fetchone()
                if existing:
                    if existing["payload_sha256"] != payload_hash:
                        raise IdempotencyConflict("Idempotency key already belongs to a different journal payload")
                    return str(existing["entry_id"])
                lock_table = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='accounting_period_locks'").fetchone()
                if lock_table:
                    lock = db.execute("SELECT status FROM accounting_period_locks WHERE period=?", (effective[:7],)).fetchone()
                    if lock and lock["status"] == "CLOSED":
                        raise AccountingError("Cannot create a journal in a closed accounting period")
                for line in normalized:
                    account_row = db.execute(
                        "SELECT active FROM accounts WHERE account_code=?",
                        (line["account_code"],),
                    ).fetchone()
                    if account_row is None or account_row["active"] != 1:
                        raise AccountingError(f"Unknown or inactive account: {line['account_code']}")
                if reversal_of is not None:
                    original = db.execute(
                        "SELECT status,currency FROM journal_entries WHERE entry_id=?",
                        (reversal_of,),
                    ).fetchone()
                    if original is None or original["status"] != "POSTED" or original["currency"] != curr:
                        raise AccountingError("A reversal must reference a posted entry in the same currency")
                db.execute(
                    """INSERT INTO journal_entries
                    (entry_id,currency,description,source_reference,source_sha256,
                     idempotency_key,payload_sha256,status,created_at,effective_date,reversal_of)
                    VALUES (?,?,?,?,?,?,?,'DRAFT',?,?,?)""",
                    (entry_id, curr, desc, source, digest, key, payload_hash, _now(), effective, reversal_of),
                )
                db.executemany(
                    """INSERT INTO journal_lines
                    (entry_id,line_number,account_code,side,amount_minor,memo)
                    VALUES (?,?,?,?,?,?)""",
                    [(entry_id, x["line_number"], x["account_code"], x["side"],
                      x["amount_minor"], x["memo"]) for x in normalized],
                )
                return entry_id
        except sqlite3.IntegrityError as exc:
            raise AccountingError("Journal violates a database integrity constraint") from exc

    def post_journal(self, entry_id: str, *,
                     _connection: sqlite3.Connection | None = None) -> None:
        if _connection is not None and (
            not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction
        ):
            raise AccountingError("Shared journal posting requires an active caller transaction")
        with (self._connection() if _connection is None else nullcontext(_connection)) as db:
            if _connection is None:
                db.execute("BEGIN IMMEDIATE")
            entry = db.execute(
                "SELECT status,effective_date,created_at FROM journal_entries WHERE entry_id=?", (entry_id,)
            ).fetchone()
            if entry is None:
                raise AccountingError("Unknown journal entry")
            if entry["status"] == "POSTED":
                return
            effective = entry["effective_date"] or str(entry["created_at"])[:10]
            lock_table = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='accounting_period_locks'").fetchone()
            if lock_table:
                lock = db.execute("SELECT status FROM accounting_period_locks WHERE period=?", (effective[:7],)).fetchone()
                if lock and lock["status"] == "CLOSED":
                    raise AccountingError("Cannot post a journal into a closed accounting period")
            lines = db.execute(
                """SELECT l.side,l.amount_minor,a.active,a.account_code
                   FROM journal_lines l JOIN accounts a ON a.account_code=l.account_code
                   WHERE l.entry_id=?""",
                (entry_id,),
            ).fetchall()
            if any(line["active"] != 1 for line in lines):
                raise AccountingError("A draft journal cannot be posted with an inactive account")
            debits = sum(int(line["amount_minor"]) for line in lines if line["side"] == "DEBIT")
            credits = sum(int(line["amount_minor"]) for line in lines if line["side"] == "CREDIT")
            if (len(lines) < 2 or debits <= 0 or debits != credits
                    or debits > self.MAX_MINOR_UNITS or credits > self.MAX_MINOR_UNITS):
                raise AccountingError("Journal is not balanced or exceeds the supported signed-64-bit total")
            db.execute(
                "UPDATE journal_entries SET status='POSTED',posted_at=? WHERE entry_id=?",
                (_now(), entry_id),
            )

    def reverse_journal(self, entry_id: str, *, source_reference: str,
                       idempotency_key: str, source_sha256: str | None = None,
                       effective_date: str | None = None) -> str:
        with self._connection() as db:
            entry = db.execute(
                "SELECT currency,status,effective_date,created_at FROM journal_entries WHERE entry_id=?", (entry_id,)
            ).fetchone()
            if entry is None or entry["status"] != "POSTED":
                raise AccountingError("Only a posted journal can be reversed")
            rows = db.execute(
                "SELECT account_code,side,amount_minor,memo FROM journal_lines WHERE entry_id=? ORDER BY line_number",
                (entry_id,),
            ).fetchall()
        lines = [{
            "account_code": row["account_code"],
            "side": "CREDIT" if row["side"] == "DEBIT" else "DEBIT",
            "amount_minor": row["amount_minor"],
            "memo": f"Reversal: {row['memo']}"[:500],
        } for row in rows]
        return self.create_journal(
            currency=entry["currency"], description=f"Reversal of {entry_id}",
            source_reference=source_reference, idempotency_key=idempotency_key,
            lines=lines, source_sha256=source_sha256, reversal_of=entry_id,
            effective_date=effective_date or _now()[:10],
        )

    def get_journal(self, entry_id: str, *,
                    _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        if _connection is not None and (
            not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction
        ):
            raise AccountingError("Shared journal reads require an active caller transaction")
        with (self._connection() if _connection is None else nullcontext(_connection)) as db:
            entry = db.execute(
                "SELECT * FROM journal_entries WHERE entry_id=?", (entry_id,)
            ).fetchone()
            if entry is None:
                raise AccountingError("Unknown journal entry")
            lines = db.execute(
                """SELECT line_number,account_code,side,amount_minor,memo
                   FROM journal_lines WHERE entry_id=? ORDER BY line_number""",
                (entry_id,),
            ).fetchall()
        result = dict(entry)
        result["lines"] = [dict(line) for line in lines]
        return result

    def trial_balance(self, *, currency: str,
                      _connection: sqlite3.Connection | None = None) -> list[dict[str, Any]]:
        """Return posted balances; optionally reuse a caller-owned consistent read transaction."""
        curr = _currency(currency)
        if _connection is not None:
            if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
                raise AccountingError("Shared trial-balance reads require an active caller transaction")
            accounts = _connection.execute(
                """SELECT account_code,name,account_type,normal_balance,active
                   FROM accounts ORDER BY account_code"""
            ).fetchall()
            lines = _connection.execute(
                """SELECT l.account_code,l.side,l.amount_minor
                   FROM journal_lines l
                   JOIN journal_entries e ON e.entry_id=l.entry_id
                   WHERE e.status='POSTED' AND e.currency=?
                   ORDER BY l.account_code,l.line_number""",
                (curr,),
            ).fetchall()
        else:
            with self._connection() as db:
                accounts = db.execute(
                    """SELECT account_code,name,account_type,normal_balance,active
                       FROM accounts ORDER BY account_code"""
                ).fetchall()
                lines = db.execute(
                    """SELECT l.account_code,l.side,l.amount_minor
                       FROM journal_lines l
                       JOIN journal_entries e ON e.entry_id=l.entry_id
                       WHERE e.status='POSTED' AND e.currency=?
                       ORDER BY l.account_code,l.line_number""",
                    (curr,),
                ).fetchall()
        totals: dict[str, dict[str, int]] = {}
        for line in lines:
            bucket = totals.setdefault(line["account_code"], {"debits": 0, "credits": 0})
            key = "debits" if line["side"] == "DEBIT" else "credits"
            bucket[key] += int(line["amount_minor"])
        result = []
        for account in accounts:
            bucket = totals.get(account["account_code"], {"debits": 0, "credits": 0})
            debit, credit = bucket["debits"], bucket["credits"]
            if debit > self.MAX_MINOR_UNITS or credit > self.MAX_MINOR_UNITS:
                raise AccountingError(f"Account balance exceeds supported integer range: {account['account_code']}")
            net = debit - credit if account["normal_balance"] == "DEBIT" else credit - debit
            result.append({
                "account_code": account["account_code"], "name": account["name"],
                "account_type": account["account_type"], "currency": curr,
                "active": bool(account["active"]),
                "debits_minor": debit, "credits_minor": credit,
                "normal_balance_minor": net,
            })
        return result

    def verify(self, *, _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        """Return structural integrity and posted-entry checks on an optional caller snapshot."""
        if _connection is not None and (
            not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction
        ):
            raise AccountingError("Shared accounting verification requires an active caller transaction")
        with (self._connection() if _connection is None else nullcontext(_connection)) as db:
            integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
            entries = db.execute(
                "SELECT entry_id FROM journal_entries WHERE status='POSTED' ORDER BY entry_id"
            ).fetchall()
            invalid_entries = []
            for entry in entries:
                lines = db.execute(
                    "SELECT side,amount_minor FROM journal_lines WHERE entry_id=?",
                    (entry["entry_id"],),
                ).fetchall()
                debits = sum(int(line["amount_minor"]) for line in lines if line["side"] == "DEBIT")
                credits = sum(int(line["amount_minor"]) for line in lines if line["side"] == "CREDIT")
                if (len(lines) < 2 or debits <= 0 or debits != credits
                        or debits > self.MAX_MINOR_UNITS or credits > self.MAX_MINOR_UNITS):
                    invalid_entries.append(entry["entry_id"])
            foreign_key_errors = db.execute("PRAGMA foreign_key_check").fetchall()
        return {
            "integrity_check": integrity,
            "posted_entries_balanced": len(invalid_entries) == 0,
            "unbalanced_entry_ids": invalid_entries,
            "foreign_key_errors": len(foreign_key_errors),
            "ok": integrity == "ok" and not invalid_entries and not foreign_key_errors,
        }
