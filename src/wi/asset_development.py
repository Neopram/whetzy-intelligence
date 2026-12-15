"""Owner-gated development planning for approved institutional assets.

This module creates auditable plans only. It does not execute code, assign runtime
workers, provision infrastructure, publish, deploy, contact third parties, or spend.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .asset_registry import AssetRegistry


class AssetDevelopmentError(ValueError):
    """Development plan violates asset lifecycle or governance policy."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class AssetDevelopmentEngine:
    """Create versioned, zero-budget development plans for approved owned assets."""

    def __init__(self, database: str | Path, *, registry: AssetRegistry,
                 owner_sessions: Any, owner_id: str):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        raw_database = str(database)
        if raw_database == ":memory:":
            raise ValueError("Development plans require a file-backed database")
        self.database = str(Path(raw_database).resolve())
        authority_database = getattr(owner_sessions, "database", None)
        if (authority_database is None
                or Path(authority_database).resolve() != Path(self.database).resolve()):
            raise ValueError(
                "AssetDevelopmentEngine and OwnerSessionAuthority must share one canonical SQLite database"
            )
        registry_database = getattr(registry, "database", None)
        if (registry_database is None
                or Path(registry_database).resolve() != Path(self.database).resolve()):
            raise ValueError(
                "AssetDevelopmentEngine and AssetRegistry must share one canonical SQLite database"
            )
        self.registry = registry
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS asset_development_plans (
                    plan_id TEXT PRIMARY KEY,
                    asset_id TEXT NOT NULL,
                    asset_version INTEGER NOT NULL,
                    owner_id TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('PLANNED','BLOCKED','CANCELLED')),
                    plan_json TEXT NOT NULL,
                    plan_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_asset_development_asset
                    ON asset_development_plans(asset_id, created_at);
                CREATE TRIGGER IF NOT EXISTS prevent_development_plan_update
                BEFORE UPDATE ON asset_development_plans
                BEGIN SELECT RAISE(ABORT, 'development plans are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_development_plan_delete
                BEFORE DELETE ON asset_development_plans
                BEGIN SELECT RAISE(ABORT, 'development plans are immutable'); END;
                CREATE TABLE IF NOT EXISTS asset_development_events (
                    event_id TEXT PRIMARY KEY,
                    plan_id TEXT NOT NULL REFERENCES asset_development_plans(plan_id),
                    actor_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS prevent_development_event_update
                BEFORE UPDATE ON asset_development_events
                BEGIN SELECT RAISE(ABORT, 'development events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_development_event_delete
                BEFORE DELETE ON asset_development_events
                BEGIN SELECT RAISE(ABORT, 'development events are append-only'); END;
            """)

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

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> Any:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Development-plan authorization requires the active caller transaction")
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the authenticated configured Owner can access development plans")
        return identity

    @staticmethod
    def _bounded_text(value: Any, field: str, maximum: int = 1000) -> str:
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
            raise AssetDevelopmentError(f"{field} must be a non-empty string of at most {maximum} characters")
        return value.strip()

    def create_plan(self, *, owner_session: str, asset_id: str, objective: str,
                    scope: list[str], acceptance_criteria: list[str],
                    evidence_refs: list[str]) -> dict[str, Any]:
        asset = self.registry.get(asset_id)
        if asset["owner_id"] != self.owner_id or asset["lifecycle_state"] != "APPROVED":
            raise AssetDevelopmentError("Only an Owner-owned APPROVED asset can receive a development plan")
        if asset["metadata"]["permissions"].get("network") is not False:
            raise AssetDevelopmentError("Development planning requires network permission to remain disabled")
        if asset["metadata"]["permissions"].get("publication") is not False:
            raise AssetDevelopmentError("Development planning requires publication permission to remain disabled")
        objective = self._bounded_text(objective, "objective")
        def items(values: Any, field: str, maximum: int) -> list[str]:
            if not isinstance(values, list) or not 1 <= len(values) <= maximum:
                raise AssetDevelopmentError(f"{field} must contain 1 to {maximum} entries")
            result = [self._bounded_text(item, field, 500) for item in values]
            if len(set(result)) != len(result):
                raise AssetDevelopmentError(f"{field} must not contain duplicates")
            return result
        scope_items = items(scope, "scope", 30)
        criteria = items(acceptance_criteria, "acceptance_criteria", 30)
        refs = items(evidence_refs, "evidence_refs", 50)
        plan_id = "dev-" + uuid.uuid4().hex
        plan = {
            "plan_id": plan_id, "asset_id": asset_id, "asset_version": asset["version"],
            "objective": objective, "scope": scope_items, "acceptance_criteria": criteria,
            "evidence_refs": refs, "budget_eur": 0, "network": False,
            "publication": False, "deployment": False, "execution": "NOT_AUTHORIZED",
            "worker_assignment": "NOT_ASSIGNED", "review_required": True,
            "reviewer_must_differ_from_author": True,
        }
        raw = _canonical(plan)
        now = _now()
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session, _connection=db)
            db.execute("""INSERT INTO asset_development_plans
                (plan_id,asset_id,asset_version,owner_id,status,plan_json,plan_sha256,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (plan_id, asset_id, asset["version"], self.owner_id, "PLANNED", raw,
                 hashlib.sha256(raw.encode()).hexdigest(), now, now))
            payload = {"asset_id": asset_id, "asset_version": asset["version"],
                       "plan_sha256": hashlib.sha256(raw.encode()).hexdigest(),
                       "execution": "NOT_AUTHORIZED", "budget_eur": 0}
            payload_json = _canonical(payload)
            db.execute("""INSERT INTO asset_development_events
                (event_id,plan_id,actor_id,event_type,payload_json,payload_sha256,occurred_at)
                VALUES (?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), plan_id, self.owner_id, "DEVELOPMENT_PLAN_CREATED",
                 payload_json, hashlib.sha256(payload_json.encode()).hexdigest(), now))
        return {**plan, "status": "PLANNED", "plan_sha256": hashlib.sha256(raw.encode()).hexdigest(),
                "created_at": now}

    def get_plan(self, *, owner_session: str, plan_id: str) -> dict[str, Any]:
        if not isinstance(plan_id, str) or not re.fullmatch(r"dev-[0-9a-f]{32}", plan_id):
            raise AssetDevelopmentError("Invalid development plan ID")
        with self._connection() as db:
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            row = db.execute("SELECT * FROM asset_development_plans WHERE plan_id=? AND owner_id=?",
                             (plan_id, self.owner_id)).fetchone()
        if row is None:
            raise AssetDevelopmentError("Unknown development plan")
        result = dict(row)
        result["plan"] = json.loads(result.pop("plan_json"))
        return result
