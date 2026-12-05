"""Append-only, hash-chained event ledger using only the Python standard library."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .communication_contract import validate_communication_envelope


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


_SENSITIVE_KEYS = {"api_key", "apikey", "access_token", "refresh_token", "token", "password",
                   "secret", "client_secret", "private_key", "authorization", "cookie", "set_cookie"}

def _reject_secret_fields(value: Any, path: str = "payload") -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            normalized = str(key).strip().lower().replace("-", "_")
            if normalized in _SENSITIVE_KEYS:
                raise ValueError(f"Sensitive field is not allowed in the event ledger: {path}.{key}")
            _reject_secret_fields(nested, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, nested in enumerate(value):
            _reject_secret_fields(nested, f"{path}[{index}]")


@dataclass(frozen=True)
class LedgerEvent:
    event_id: int
    timestamp_utc: str
    actor_id: str
    actor_version: str
    domain: str
    event_type: str
    aggregate_id: str
    correlation_id: str
    payload: dict[str, Any]
    previous_hash: str
    event_hash: str


class EventLedger:
    """SQLite ledger. Corrections are new events; existing events are never updated."""

    def __init__(self, database: str | Path):
        raw_database = str(database)
        if raw_database == ":memory:":
            raise ValueError("EventLedger requires a file-backed SQLite database; :memory: is not supported with its multi-connection lifecycle")
        self.database = str(Path(raw_database).resolve())
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def _require_same_database(self, db: sqlite3.Connection) -> None:
        """Reject caller connections whose main database is not this ledger's file."""
        rows = db.execute("PRAGMA database_list").fetchall()
        main_path = next((str(row[2]) for row in rows if row[1] == "main"), "")
        if not main_path or Path(main_path).resolve() != Path(self.database).resolve():
            raise ValueError("Caller transaction must use the EventLedger canonical database")

    def _initialize(self) -> None:
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS ledger_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                actor_id TEXT NOT NULL,
                actor_version TEXT NOT NULL,
                domain TEXT NOT NULL,
                event_type TEXT NOT NULL,
                aggregate_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                event_hash TEXT NOT NULL UNIQUE
            )""")
            required = {"event_id","timestamp_utc","actor_id","actor_version","domain",
                "event_type","aggregate_id","correlation_id","payload_json","previous_hash","event_hash"}
            actual = {row[1] for row in db.execute("PRAGMA table_info(ledger_events)")}
            missing = required - actual
            if missing:
                raise RuntimeError("Legacy ledger_events schema is missing required columns: "
                    + ", ".join(sorted(missing)))
            db.execute("CREATE INDEX IF NOT EXISTS idx_events_aggregate ON ledger_events(aggregate_id, event_id)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_events_type ON ledger_events(event_type, event_id)")
            db.execute("""CREATE TABLE IF NOT EXISTS communication_event_idempotency (
                event_id TEXT PRIMARY KEY,
                idempotency_key TEXT NOT NULL UNIQUE,
                content_hash TEXT NOT NULL,
                ledger_event_id INTEGER NOT NULL UNIQUE REFERENCES ledger_events(event_id),
                recorded_at TEXT NOT NULL
            )""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_communication_idempotency_update
                BEFORE UPDATE ON communication_event_idempotency
                BEGIN SELECT RAISE(ABORT, 'communication idempotency records are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_communication_idempotency_delete
                BEFORE DELETE ON communication_event_idempotency
                BEGIN SELECT RAISE(ABORT, 'communication idempotency records are immutable'); END""")

    def append_in_transaction(self, db: sqlite3.Connection, *, actor_id: str, actor_version: str,
                              domain: str, event_type: str, aggregate_id: str,
                              correlation_id: str, payload: dict[str, Any],
                              timestamp_utc: str | None = None) -> LedgerEvent:
        """Append using the caller's active transaction for atomic domain+audit commits.

        The connection must target this EventLedger's canonical database and already
        hold an active transaction. actor_id and actor_version are attribution supplied
        by the calling service; they are NOT authenticated by EventLedger. The service
        must verify its Owner/runtime/system principal on this same connection before
        mutating domain state and appending the event.
        """
        self._require_same_database(db)
        if not db.in_transaction:
            raise RuntimeError("append_in_transaction requires an active caller-owned transaction")
        if not all(isinstance(v, str) and v.strip() for v in
                   (actor_id, actor_version, domain, event_type, aggregate_id, correlation_id)):
            raise ValueError("Event identity fields must be non-empty strings")
        if not isinstance(payload, dict):
            raise ValueError("Event payload must be a dictionary")
        _reject_secret_fields(payload)
        timestamp = timestamp_utc or utc_now()
        payload_json = canonical_json(payload)
        previous = db.execute("SELECT event_hash FROM ledger_events ORDER BY event_id DESC LIMIT 1").fetchone()
        previous_hash = previous[0] if previous else "GENESIS"
        material = canonical_json({
            "timestamp_utc": timestamp, "actor_id": actor_id, "actor_version": actor_version,
            "domain": domain, "event_type": event_type, "aggregate_id": aggregate_id,
            "correlation_id": correlation_id, "payload_json": payload_json,
            "previous_hash": previous_hash,
        })
        event_hash = hashlib.sha256(material.encode("utf-8")).hexdigest()
        cursor = db.execute("""INSERT INTO ledger_events
            (timestamp_utc, actor_id, actor_version, domain, event_type, aggregate_id,
             correlation_id, payload_json, previous_hash, event_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (timestamp, actor_id, actor_version, domain, event_type, aggregate_id,
             correlation_id, payload_json, previous_hash, event_hash))
        return LedgerEvent(int(cursor.lastrowid), timestamp, actor_id, actor_version, domain,
                           event_type, aggregate_id, correlation_id, payload, previous_hash, event_hash)

    def append(self, *, actor_id: str, actor_version: str, domain: str,
               event_type: str, aggregate_id: str, correlation_id: str,
               payload: dict[str, Any], timestamp_utc: str | None = None) -> LedgerEvent:
        """Append caller-attributed metadata in a ledger-owned transaction.

        actor_id and actor_version are not authentication credentials. This convenience
        method cannot prove who the caller is and must not be used as an authorization
        boundary for Owner, runtime-agent or privileged service actions.
        """
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            return self.append_in_transaction(db, actor_id=actor_id, actor_version=actor_version,
                domain=domain, event_type=event_type, aggregate_id=aggregate_id,
                correlation_id=correlation_id, payload=payload, timestamp_utc=timestamp_utc)

    def append_communication_event(self, envelope: dict[str, Any]) -> LedgerEvent:
        """Append a canonical envelope in a ledger-owned transaction.

        The caller must authenticate and authorize envelope.actor_id before calling.
        This method guarantees contract integrity and idempotency, not authentication.
        """
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            return self.append_communication_event_in_transaction(db, envelope)

    def append_communication_event_in_transaction(
        self, db: sqlite3.Connection, envelope: dict[str, Any]
    ) -> LedgerEvent:
        """Append a canonical envelope inside the caller's domain transaction.

        The connection must target this ledger's canonical database and already hold
        an active transaction. The caller must authenticate/authorize actor_id before
        changing domain state. The envelope is retained in the canonical hash chain;
        the side table is only a uniqueness index.
        """
        self._require_same_database(db)
        if not db.in_transaction:
            raise RuntimeError("append_communication_event_in_transaction requires an active transaction")
        if db.row_factory is None:
            db.row_factory = sqlite3.Row
        normalized = validate_communication_envelope(envelope)
        existing = db.execute("""SELECT event_id,idempotency_key,content_hash,ledger_event_id
            FROM communication_event_idempotency
            WHERE event_id=? OR idempotency_key=?""",
            (normalized["event_id"], normalized["idempotency_key"])).fetchone()
        if existing is not None:
            if (existing["event_id"] != normalized["event_id"]
                    or existing["idempotency_key"] != normalized["idempotency_key"]
                    or existing["content_hash"] != normalized["content_hash"]):
                raise ValueError("Communication event identity or idempotency key was reused with different content")
            row = db.execute("SELECT * FROM ledger_events WHERE event_id=?",
                             (existing["ledger_event_id"],)).fetchone()
            if row is None:
                raise RuntimeError("Communication idempotency index references a missing ledger event")
            return self._row_to_event(row)
        event = self.append_in_transaction(
            db,
            actor_id=normalized["actor_id"],
            actor_version=normalized["actor_runtime_version"],
            domain="communication",
            event_type=normalized["event_type"],
            aggregate_id=normalized["mission_id"],
            correlation_id=normalized["correlation_id"],
            payload={"communication_envelope": normalized},
            timestamp_utc=normalized["recorded_at"],
        )
        db.execute("""INSERT INTO communication_event_idempotency
            (event_id,idempotency_key,content_hash,ledger_event_id,recorded_at)
            VALUES(?,?,?,?,?)""",
            (normalized["event_id"], normalized["idempotency_key"],
             normalized["content_hash"], event.event_id, normalized["recorded_at"]))
        return event

    def list_events(self, *, aggregate_id: str | None = None, limit: int = 100, latest: bool = False) -> list[LedgerEvent]:
        """Unauthenticated internal audit projection; callers must enforce their own access.

        This is not a departmental, agent or public API. It returns event payloads and
        actor metadata and must remain behind an authenticated service facade.
        """
        if not 1 <= limit <= 10000:
            raise ValueError("limit must be between 1 and 10000")
        with closing(self._connect()) as db, db:
            return self.list_events_in_transaction(db, aggregate_id=aggregate_id, limit=limit, latest=latest)

    def list_events_in_transaction(self, db: sqlite3.Connection, *, aggregate_id: str | None = None,
                                   limit: int = 100, latest: bool = False) -> list[LedgerEvent]:
        """Internal projection through a caller-owned transaction.

        The caller is responsible for authenticating and authorizing the principal on this
        same connection before reading; this method itself does not establish identity.
        """
        if not 1 <= limit <= 10000:
            raise ValueError("limit must be between 1 and 10000")
        if db.row_factory is None:
            db.row_factory = sqlite3.Row
        order = "DESC" if latest else "ASC"
        if aggregate_id is None:
            rows = db.execute(f"SELECT * FROM ledger_events ORDER BY event_id {order} LIMIT ?", (limit,)).fetchall()
        else:
            rows = db.execute(f"SELECT * FROM ledger_events WHERE aggregate_id=? ORDER BY event_id {order} LIMIT ?",
                              (aggregate_id, limit)).fetchall()
        return [self._row_to_event(row) for row in rows]

    @staticmethod
    def _row_to_event(row: sqlite3.Row) -> LedgerEvent:
        return LedgerEvent(row["event_id"], row["timestamp_utc"], row["actor_id"], row["actor_version"],
                           row["domain"], row["event_type"], row["aggregate_id"], row["correlation_id"],
                           json.loads(row["payload_json"]), row["previous_hash"], row["event_hash"])

    def verify_chain(self) -> tuple[bool, int | None]:
        """Return (valid, first_bad_event_id); hash chain is tamper-evident, not immutable storage."""
        with closing(self._connect()) as db, db:
            return self.verify_chain_in_transaction(db)

    def verify_chain_in_transaction(self, db: sqlite3.Connection) -> tuple[bool, int | None]:
        """Verify the complete chain using the caller's read/write snapshot."""
        if db.row_factory is None:
            db.row_factory = sqlite3.Row
        rows = db.execute("SELECT * FROM ledger_events ORDER BY event_id").fetchall()
        previous_hash = "GENESIS"
        for row in rows:
            if row["previous_hash"] != previous_hash:
                return False, int(row["event_id"])
            material = canonical_json({
                "timestamp_utc": row["timestamp_utc"], "actor_id": row["actor_id"],
                "actor_version": row["actor_version"], "domain": row["domain"],
                "event_type": row["event_type"], "aggregate_id": row["aggregate_id"],
                "correlation_id": row["correlation_id"], "payload_json": row["payload_json"],
                "previous_hash": previous_hash,
            })
            expected = hashlib.sha256(material.encode("utf-8")).hexdigest()
            if expected != row["event_hash"]:
                return False, int(row["event_id"])
            previous_hash = expected
        return True, None

    def verify_communication_event_index(self) -> dict[str, Any]:
        """Audit canonical communication envelopes against their immutable idempotency index.

        This is a read-only reconciliation report. It checks envelope integrity,
        ledger-column agreement, index coverage, and index content bindings; it does
        not repair or mutate either source.
        """
        with closing(self._connect()) as db:
            ledger_rows = db.execute(
                """SELECT event_id,timestamp_utc,actor_id,actor_version,domain,event_type,
                          aggregate_id,correlation_id,payload_json
                   FROM ledger_events
                   WHERE domain='communication' ORDER BY event_id"""
            ).fetchall()
            index_rows = db.execute(
                """SELECT event_id,idempotency_key,content_hash,ledger_event_id,recorded_at
                   FROM communication_event_idempotency ORDER BY ledger_event_id"""
            ).fetchall()

            index_by_ledger_id = {int(row["ledger_event_id"]): row for row in index_rows}
            communication_ledger_ids = {int(row["event_id"]) for row in ledger_rows}
            seen_event_ids: set[str] = set()
            causation_refs: list[tuple[int, str, str]] = []
            errors: list[dict[str, Any]] = []
            for row in ledger_rows:
                ledger_id = int(row["event_id"])
                try:
                    payload = json.loads(row["payload_json"])
                    envelope = payload.get("communication_envelope") if isinstance(payload, dict) else None
                    normalized = validate_communication_envelope(envelope)
                except Exception as exc:
                    errors.append({"ledger_event_id": ledger_id,
                                   "code": "INVALID_OR_MISSING_ENVELOPE",
                                   "detail": type(exc).__name__})
                    continue

                event_id = normalized["event_id"]
                if event_id in seen_event_ids:
                    errors.append({"ledger_event_id": ledger_id,
                                   "event_id": event_id,
                                   "code": "DUPLICATE_ENVELOPE_EVENT_ID"})
                seen_event_ids.add(event_id)
                if normalized["causation_id"] is not None:
                    causation_refs.append((ledger_id, event_id, normalized["causation_id"]))
                if (normalized["recorded_at"] != row["timestamp_utc"]
                        or normalized["actor_id"] != row["actor_id"]
                        or normalized["actor_runtime_version"] != row["actor_version"]
                        or normalized["event_type"] != row["event_type"]
                        or normalized["mission_id"] != row["aggregate_id"]
                        or normalized["correlation_id"] != row["correlation_id"]):
                    errors.append({"ledger_event_id": ledger_id,
                                   "event_id": event_id,
                                   "code": "LEDGER_COLUMN_MISMATCH"})
                index = index_by_ledger_id.get(ledger_id)
                if index is None:
                    errors.append({"ledger_event_id": ledger_id,
                                   "event_id": event_id,
                                   "code": "MISSING_IDEMPOTENCY_INDEX"})
                elif (index["event_id"] != event_id
                      or index["idempotency_key"] != normalized["idempotency_key"]
                      or index["content_hash"] != normalized["content_hash"]
                      or index["recorded_at"] != normalized["recorded_at"]):
                    errors.append({"ledger_event_id": ledger_id,
                                   "event_id": event_id,
                                   "code": "IDEMPOTENCY_INDEX_MISMATCH"})

            for ledger_id, event_id, causation_id in causation_refs:
                if causation_id not in seen_event_ids:
                    errors.append({"ledger_event_id": ledger_id,
                                   "event_id": event_id,
                                   "code": "MISSING_CAUSATION_EVENT",
                                   "causation_id": causation_id})

            for row in index_rows:
                ledger_id = int(row["ledger_event_id"])
                if ledger_id not in communication_ledger_ids:
                    errors.append({"ledger_event_id": ledger_id,
                                   "event_id": row["event_id"],
                                   "code": "ORPHAN_IDEMPOTENCY_INDEX"})

            return {
                "status": "PASS" if not errors else "FAIL",
                "communication_ledger_events": len(ledger_rows),
                "idempotency_index_rows": len(index_rows),
                "errors": errors,
                "read_only": True,
            }
