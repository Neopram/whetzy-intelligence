"""W10.2 Owner-only encrypted intake for Founder personal portfolio snapshots.

Raw source payloads are stored only as encrypted artifacts in a dedicated database
and artifact root, separate from WI_OPERATING. Metadata is intentionally minimal.
"""
from __future__ import annotations

import hashlib
from contextlib import closing
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class FounderPortfolioIntakeError(ValueError):
    pass


def _canonical(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise FounderPortfolioIntakeError("Source payload must be finite JSON data") from exc


def _timestamp(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 64:
        raise FounderPortfolioIntakeError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise FounderPortfolioIntakeError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise FounderPortfolioIntakeError(f"{field} must include a timezone offset")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class FounderPortfolioSnapshotRegistry:
    OWNER_ID = "FGT"
    DEPARTMENT = "founder-personal-portfolio"
    MAX_SOURCE_BYTES = 1_850_000

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        return db

    def _authorized_connection(self, *, write: bool) -> sqlite3.Connection:
        """Attach WI_OPERATING and fence Owner verification to this personal-data transaction."""
        db = self._connect()
        try:
            db.execute("ATTACH DATABASE ? AS wi_owner_auth", (self.operational_database,))
            shadow = db.execute(
                "SELECT name FROM main.sqlite_master WHERE type IN ('table','view') "
                "AND name IN ('owner_sessions','owner_session_key_states')"
            ).fetchall()
            if shadow:
                raise RuntimeError("Personal database cannot shadow WI_OPERATING Owner authority tables")
            auth_tables = {row[0] for row in db.execute(
                "SELECT name FROM wi_owner_auth.sqlite_master WHERE type='table' "
                "AND name IN ('owner_sessions','owner_session_key_states')"
            )}
            if auth_tables != {"owner_sessions", "owner_session_key_states"}:
                raise RuntimeError("Canonical WI_OPERATING Owner authority schema is unavailable")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            return db
        except Exception:
            db.close()
            raise

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> None:
        if not _connection.in_transaction:
            raise RuntimeError("Owner authorization requires the consuming personal-data transaction")
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if getattr(identity, "owner_id", None) != self.OWNER_ID:
            raise PermissionError("Constitutional FGT Owner authorization required")

    def __init__(self, database: str | Path, *, operational_database: str | Path,
                 owner_sessions: Any, artifact_vault: Any, owner_id: str = "FGT"):
        personal_path = Path(database).resolve()
        operational_path = Path(operational_database).resolve()
        if personal_path == operational_path:
            raise ValueError("Founder personal portfolio database must be separate from WI_OPERATING")
        if owner_sessions is None or artifact_vault is None or owner_id != self.OWNER_ID:
            raise ValueError("FGT Owner sessions and a dedicated encrypted artifact vault are required")
        if Path(getattr(owner_sessions, "database", "")).resolve() != operational_path:
            raise ValueError("Founder portfolio Owner authority must use canonical WI_OPERATING")
        if Path(artifact_vault.database).resolve() != personal_path:
            raise ValueError("Founder personal artifact vault must use the dedicated personal database")
        if getattr(artifact_vault, "owner_id", None) != self.OWNER_ID:
            raise ValueError("Founder personal artifact vault must be FGT-owned")
        self.database = str(personal_path)
        self.operational_database = str(operational_path)
        self.owner_sessions = owner_sessions
        self.vault = artifact_vault
        self.owner_id = owner_id
        personal_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS founder_portfolio_snapshots(
                snapshot_id TEXT PRIMARY KEY,
                artifact_ref TEXT NOT NULL UNIQUE,
                source_sha256 TEXT NOT NULL,
                captured_at TEXT NOT NULL,
                source_as_of TEXT NOT NULL,
                currency TEXT NOT NULL,
                account_pseudonym_sha256 TEXT NOT NULL,
                retention_expires_at TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status='ENCRYPTED_OWNER_ONLY_SNAPSHOT'),
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS founder_portfolio_events(
                event_id TEXT PRIMARY KEY,
                snapshot_id TEXT NOT NULL REFERENCES founder_portfolio_snapshots(snapshot_id),
                actor_id TEXT NOT NULL CHECK(actor_id='FGT'),
                event_type TEXT NOT NULL CHECK(event_type='FOUNDER_PORTFOLIO_SNAPSHOT_ENCRYPTED'),
                evidence_sha256 TEXT NOT NULL,
                occurred_at TEXT NOT NULL
            );
            CREATE TRIGGER IF NOT EXISTS founder_portfolio_snapshots_no_update
            BEFORE UPDATE ON founder_portfolio_snapshots
            BEGIN SELECT RAISE(ABORT,'Founder portfolio snapshots are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS founder_portfolio_snapshots_no_delete
            BEFORE DELETE ON founder_portfolio_snapshots
            BEGIN SELECT RAISE(ABORT,'Founder portfolio snapshots are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS founder_portfolio_events_no_update
            BEFORE UPDATE ON founder_portfolio_events
            BEGIN SELECT RAISE(ABORT,'Founder portfolio events are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS founder_portfolio_events_no_delete
            BEFORE DELETE ON founder_portfolio_events
            BEGIN SELECT RAISE(ABORT,'Founder portfolio events are immutable'); END;
            """)

    def _owner(self, token: str) -> None:
        identity = self.owner_sessions.verify(token)
        if getattr(identity, "owner_id", None) != self.OWNER_ID:
            raise PermissionError("Constitutional FGT Owner authorization required")

    def create_snapshot(self, *, owner_session: str, source_payload: dict[str, Any],
                        source_as_of: str, currency: str, account_pseudonym: str,
                        retention_days: int = 365) -> dict[str, Any]:
        # Phase 1: serialize against Owner revocation before preparing the encrypted artifact.
        with closing(self._authorized_connection(write=True)) as auth_db, auth_db:
            self._owner(owner_session, _connection=auth_db)
        if not self.vault.protection_ready:
            return {"status": "DISABLED_NO_APPROVED_ENCRYPTION_PROVIDER",
                    "snapshot_created": False, "plaintext_fallback": "FORBIDDEN"}
        if not isinstance(source_payload, dict) or not source_payload:
            raise FounderPortfolioIntakeError("source_payload must be a non-empty JSON object")
        source_json = _canonical(source_payload)
        source_bytes = source_json.encode("utf-8")
        if len(source_bytes) > self.MAX_SOURCE_BYTES:
            raise FounderPortfolioIntakeError("Source payload exceeds the bounded intake size")
        if not isinstance(currency, str) or not re.fullmatch(r"[A-Za-z]{3}", currency):
            raise FounderPortfolioIntakeError("currency must be a three-letter ISO-style code")
        if not isinstance(account_pseudonym, str) or not 1 <= len(account_pseudonym.strip()) <= 128:
            raise FounderPortfolioIntakeError("A bounded account pseudonym is required; do not supply a real account identifier")
        if isinstance(retention_days, bool) or not isinstance(retention_days, int) or not 30 <= retention_days <= 3650:
            raise FounderPortfolioIntakeError("retention_days must be between 30 and 3650")
        as_of = _timestamp(source_as_of, "source_as_of")
        captured_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        source_digest = hashlib.sha256(source_bytes).hexdigest()
        pseudonym_digest = hashlib.sha256(account_pseudonym.strip().encode("utf-8")).hexdigest()
        encrypted_payload = {
            "format": "WI_FOUNDER_PORTFOLIO_SNAPSHOT_V1",
            "source_payload": source_payload,
            "source_sha256": source_digest,
            "captured_at": captured_at,
            "source_as_of": as_of,
            "currency": currency.upper(),
            "account_pseudonym_sha256": pseudonym_digest,
            "data_class": "RESTRICTED_FOUNDER_PERSONAL",
        }
        artifact = self.vault.put(encrypted_payload, actor_id=self.OWNER_ID,
            department=self.DEPARTMENT, allowed_agents=[self.OWNER_ID],
            data_class="RESTRICTED", retention_days=retention_days)
        snapshot_id = "founder-snapshot-" + uuid.uuid4().hex
        now = captured_at
        # Phase 2: vault writes use their own connection, so never hold the attached
        # WI_OPERATING write lock across EncryptedArtifactVault.put().
        with closing(self._authorized_connection(write=True)) as db, db:
            self._owner(owner_session, _connection=db)
            db.execute("""INSERT INTO founder_portfolio_snapshots VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (snapshot_id, artifact["artifact_ref"], source_digest, captured_at, as_of,
                 currency.upper(), pseudonym_digest, artifact["expires_at"],
                 "ENCRYPTED_OWNER_ONLY_SNAPSHOT", now))
            db.execute("INSERT INTO founder_portfolio_events VALUES(?,?,?,?,?,?)",
                (str(uuid.uuid4()), snapshot_id, self.OWNER_ID,
                 "FOUNDER_PORTFOLIO_SNAPSHOT_ENCRYPTED", source_digest, now))
        return {"snapshot_id": snapshot_id, "status": "ENCRYPTED_OWNER_ONLY_SNAPSHOT",
            "source_sha256": source_digest, "captured_at": captured_at,
            "source_as_of": as_of, "currency": currency.upper(),
            "account_pseudonym_sha256": pseudonym_digest,
            "retention_expires_at": artifact["expires_at"],
            "encryption_state": artifact["encryption_state"],
            "agent_access": "DENIED", "plaintext_fallback": "FORBIDDEN"}

    def list_snapshots(self, *, owner_session: str, limit: int = 100) -> dict[str, Any]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise FounderPortfolioIntakeError("limit must be between 1 and 200")
        with closing(self._authorized_connection(write=False)) as db, db:
            self._owner(owner_session, db=db)
            db.row_factory = sqlite3.Row
            rows = [dict(row) for row in db.execute(
                """SELECT snapshot_id,source_sha256,captured_at,source_as_of,currency,
                          account_pseudonym_sha256,retention_expires_at,status
                   FROM founder_portfolio_snapshots ORDER BY created_at DESC LIMIT ?""",
                (limit,)).fetchall()]
        return {"compartment": "FOUNDER_PERSONAL", "read_only": True,
                "snapshots": rows, "raw_source_included": False}

    def read_snapshot(self, *, owner_session: str, snapshot_id: str) -> dict[str, Any]:
        if not isinstance(snapshot_id, str) or not snapshot_id.startswith("founder-snapshot-"):
            raise FounderPortfolioIntakeError("Invalid snapshot identifier")
        with closing(self._authorized_connection(write=False)) as db, db:
            self._owner(owner_session, db=db)
            row = db.execute("SELECT artifact_ref,source_sha256 FROM founder_portfolio_snapshots WHERE snapshot_id=?",
                             (snapshot_id,)).fetchone()
            if row is None:
                raise FounderPortfolioIntakeError("Founder portfolio snapshot is unavailable")
            # Keep the authorization snapshot open through the encrypted artifact read.
            payload = self.vault.get_owner(row[0])
            if payload.get("format") != "WI_FOUNDER_PORTFOLIO_SNAPSHOT_V1":
                raise FounderPortfolioIntakeError("Snapshot artifact format is invalid")
            source_json = _canonical(payload.get("source_payload"))
            if hashlib.sha256(source_json.encode("utf-8")).hexdigest() != row[1] or payload.get("source_sha256") != row[1]:
                raise FounderPortfolioIntakeError("Snapshot source integrity check failed")
            return payload
