"""Evidence-gated institutional asset registry.

The registry records products, services, tools, providers, datasets, technology
resources and divisions. It never connects or provisions assets. A record's lifecycle
state is a governance assertion backed by evidence, not a live health guarantee.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class AssetRegistryError(ValueError):
    """Asset metadata or lifecycle transition violates registry policy."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class AssetRegistry:
    ASSET_TYPES = {"PRODUCT", "SERVICE", "TOOL", "PROVIDER", "DATASET", "TECH_RESOURCE", "DIVISION"}
    STATES = {"PROPOSED", "UNDER_REVIEW", "APPROVED", "CONNECTED", "HEALTHY", "DEGRADED", "DISABLED", "RETIRED"}
    DATA_CLASSES = {"PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED"}
    RISK_LEVELS = {"R0", "R1", "R2", "R3", "R4"}
    TRANSITIONS = {
        "PROPOSED": {"UNDER_REVIEW"},
        "UNDER_REVIEW": {"PROPOSED", "APPROVED"},
        "APPROVED": {"CONNECTED", "DISABLED"},
        "CONNECTED": {"HEALTHY", "DEGRADED", "DISABLED"},
        "HEALTHY": {"DEGRADED", "DISABLED"},
        "DEGRADED": {"HEALTHY", "DISABLED"},
        "DISABLED": {"APPROVED", "RETIRED"},
        "RETIRED": set(),
    }

    def __init__(self, database: str | Path, *, owner_id: str = "owner",
                 owner_sessions: Any | None = None, runtime_sessions: Any | None = None):
        raw_database = str(database)
        if raw_database == ":memory:":
            raise ValueError("Asset registry requires a file-backed database")
        self.database = str(Path(raw_database).resolve())
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id must be non-empty")
        self.owner_id = owner_id
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        if runtime_sessions is not None:
            authority_database = getattr(runtime_sessions, "database", None)
            if (authority_database is None
                    or Path(authority_database).resolve() != Path(self.database).resolve()):
                raise ValueError(
                    "AssetRegistry and RuntimeSessionAuthority must share one canonical SQLite database"
                )
        if owner_sessions is not None:
            authority_database = getattr(owner_sessions, "database", None)
            if (authority_database is None
                    or Path(authority_database).resolve() != Path(self.database).resolve()):
                raise ValueError(
                    "AssetRegistry and OwnerSessionAuthority must share one canonical SQLite database"
                )
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS institutional_assets (
                    asset_id TEXT PRIMARY KEY,
                    asset_type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    purpose TEXT NOT NULL,
                    lifecycle_state TEXT NOT NULL CHECK(lifecycle_state IN
                      ('PROPOSED','UNDER_REVIEW','APPROVED','CONNECTED','HEALTHY','DEGRADED','DISABLED','RETIRED')),
                    metadata_json TEXT NOT NULL,
                    metadata_sha256 TEXT NOT NULL,
                    approval_ref TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_verified_at TEXT,
                    version INTEGER NOT NULL DEFAULT 1
                );
                CREATE INDEX IF NOT EXISTS idx_assets_type_state
                  ON institutional_assets(asset_type,lifecycle_state);
                CREATE INDEX IF NOT EXISTS idx_assets_owner
                  ON institutional_assets(owner_id,lifecycle_state);
                CREATE TABLE IF NOT EXISTS institutional_asset_events (
                    event_id TEXT PRIMARY KEY,
                    asset_id TEXT NOT NULL REFERENCES institutional_assets(asset_id),
                    actor_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    from_state TEXT,
                    to_state TEXT,
                    evidence_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_asset_events_asset
                  ON institutional_asset_events(asset_id,occurred_at);
                CREATE TRIGGER IF NOT EXISTS prevent_asset_event_update
                BEFORE UPDATE ON institutional_asset_events
                BEGIN SELECT RAISE(ABORT, 'asset events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_asset_event_delete
                BEFORE DELETE ON institutional_asset_events
                BEGIN SELECT RAISE(ABORT, 'asset events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_asset_delete
                BEFORE DELETE ON institutional_assets
                BEGIN SELECT RAISE(ABORT, 'asset records cannot be deleted; retire them'); END;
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
        if self.owner_sessions is None:
            raise PermissionError("Asset registry mutation requires OwnerSessionAuthority")
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Asset registry authorization requires the active caller transaction")
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the configured authenticated Owner may mutate institutional assets")
        return identity

    @staticmethod
    def _refs(value: Any, field: str) -> list[str]:
        if not isinstance(value, list) or len(value) > 100:
            raise AssetRegistryError(f"{field} must be a list of at most 100 references")
        if any(not isinstance(item, str) or not item.strip() or len(item) > 500 for item in value):
            raise AssetRegistryError(f"{field} contains an invalid reference")
        return list(dict.fromkeys(item.strip() for item in value))

    @staticmethod
    def _record_event(
        db: sqlite3.Connection, *, asset_id: str, actor_id: str, event_type: str,
        from_state: str | None, to_state: str | None, evidence_refs: list[str],
        payload: dict[str, Any],
    ) -> None:
        digest = _hash(_json(payload))
        db.execute(
            """INSERT INTO institutional_asset_events
               (event_id,asset_id,actor_id,event_type,from_state,to_state,
                evidence_json,payload_sha256,occurred_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()), asset_id, actor_id, event_type, from_state, to_state,
             _json(evidence_refs), digest, _now()),
        )

    def register(
        self, *, actor_id: str, owner_session: str, asset_id: str,
        asset_type: str, name: str, owner_id: str, purpose: str,
        license: str, cost_model: str,
        quota: dict[str, Any], data_class: str, permissions: dict[str, Any],
        dependencies: list[str], sla: dict[str, Any], risk_level: str,
        evidence_refs: list[str], rollback_plan: str,
        _connection: sqlite3.Connection | None = None,
    ) -> dict[str, Any]:
        kind = str(asset_type).upper()
        classification = str(data_class).upper()
        risk = str(risk_level).upper()
        if kind not in self.ASSET_TYPES or classification not in self.DATA_CLASSES or risk not in self.RISK_LEVELS:
            raise AssetRegistryError("Unsupported asset type, data class or risk level")
        fields = {
            "asset_id": asset_id, "name": name, "owner_id": owner_id, "purpose": purpose,
            "license": license, "cost_model": cost_model, "rollback_plan": rollback_plan,
        }
        for key, value in fields.items():
            if not isinstance(value, str) or not value.strip() or len(value) > 1000:
                raise AssetRegistryError(f"{key} must be a non-empty string of at most 1000 characters")
        if not isinstance(quota, dict) or not isinstance(permissions, dict) or not isinstance(sla, dict):
            raise AssetRegistryError("quota, permissions and SLA must be JSON objects")
        deps = self._refs(dependencies, "dependencies")
        refs = self._refs(evidence_refs, "evidence_refs")
        if asset_id.strip() != asset_id or len(asset_id) > 128:
            raise AssetRegistryError("asset_id must be a trimmed identifier of at most 128 characters")
        metadata = {
            "license": license.strip(), "cost_model": cost_model.strip(), "quota": quota,
            "data_class": classification, "permissions": permissions,
            "dependencies": deps, "sla": sla, "risk_level": risk,
            "evidence_refs": refs, "rollback_plan": rollback_plan.strip(),
        }
        metadata_json = _json(metadata)
        now = _now()
        if _connection is None:
            with self._connection() as db:
                db.execute("BEGIN IMMEDIATE")
                return self.register(
                    actor_id=actor_id, owner_session=owner_session, asset_id=asset_id,
                    asset_type=asset_type, name=name, owner_id=owner_id, purpose=purpose,
                    license=license, cost_model=cost_model, quota=quota, data_class=data_class,
                    permissions=permissions, dependencies=dependencies, sla=sla,
                    risk_level=risk_level, evidence_refs=evidence_refs,
                    rollback_plan=rollback_plan, _connection=db)
        identity = self._owner(owner_session, _connection=_connection)
        if actor_id != identity.owner_id:
            raise PermissionError("Asset event actor must match the authenticated Owner")
        _connection.row_factory = sqlite3.Row
        try:
            _connection.execute(
                """INSERT INTO institutional_assets
                (asset_id,asset_type,name,owner_id,purpose,lifecycle_state,metadata_json,
                 metadata_sha256,approval_ref,created_at,updated_at,last_verified_at,version)
                VALUES (?,?,?,?,?,'PROPOSED',?,?,NULL,?,?,NULL,1)""",
                (asset_id, kind, name.strip(), owner_id.strip(), purpose.strip(),
                 metadata_json, _hash(metadata_json), now, now),
            )
        except sqlite3.IntegrityError as exc:
            raise AssetRegistryError("Asset ID already exists or violates a registry constraint") from exc
        self._record_event(
            _connection, asset_id=asset_id, actor_id=actor_id, event_type="ASSET_REGISTERED",
            from_state=None, to_state="PROPOSED", evidence_refs=refs,
            payload={"asset_type": kind, "metadata_sha256": _hash(metadata_json)},
        )
        return self._get(_connection, asset_id)

    @staticmethod
    def _get(db: sqlite3.Connection, asset_id: str) -> dict[str, Any]:
        row = db.execute("SELECT * FROM institutional_assets WHERE asset_id=?", (asset_id,)).fetchone()
        if row is None:
            raise AssetRegistryError("Unknown asset")
        result = dict(row)
        result["metadata"] = json.loads(result.pop("metadata_json"))
        return result

    def get(self, asset_id: str) -> dict[str, Any]:
        with self._connection() as db:
            return self._get(db, asset_id)

    def transition(
        self, *, actor_id: str, owner_session: str, asset_id: str, to_state: str,
        evidence_refs: list[str], approval_ref: str | None = None,
    ) -> dict[str, Any]:
        target = str(to_state).upper()
        refs = self._refs(evidence_refs, "evidence_refs")
        if target not in self.STATES:
            raise AssetRegistryError("Unknown lifecycle state")
        if target in {"APPROVED", "CONNECTED"}:
            if not isinstance(approval_ref, str) or not approval_ref.strip():
                raise AssetRegistryError("APPROVED and CONNECTED require an Owner approval reference")
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            identity = self._owner(owner_session, _connection=db)
            if actor_id != identity.owner_id:
                raise PermissionError("Asset event actor must match the authenticated Owner")
            row = db.execute(
                "SELECT lifecycle_state FROM institutional_assets WHERE asset_id=?",
                (asset_id,),
            ).fetchone()
            if row is None:
                raise AssetRegistryError("Unknown asset")
            current = row["lifecycle_state"]
            if target not in self.TRANSITIONS[current]:
                raise AssetRegistryError(f"Invalid asset lifecycle transition: {current} -> {target}")
            if target in {"APPROVED", "CONNECTED"} and not refs:
                raise AssetRegistryError("Approval and connection transitions require evidence references")
            db.execute(
                """UPDATE institutional_assets SET lifecycle_state=?,approval_ref=COALESCE(?,approval_ref),
                   updated_at=?,version=version+1 WHERE asset_id=?""",
                (target, approval_ref.strip() if approval_ref else None, _now(), asset_id),
            )
            self._record_event(
                db, asset_id=asset_id, actor_id=actor_id, event_type="ASSET_STATE_CHANGED",
                from_state=current, to_state=target, evidence_refs=refs,
                payload={"approval_ref": approval_ref, "evidence_refs": refs},
            )
            return self._get(db, asset_id)

    def _health_monitor(self, token: str, *, _connection: sqlite3.Connection) -> str:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Health-monitor authorization requires the active asset transaction")
        if self.runtime_sessions is None:
            raise PermissionError("A dedicated Runtime SessionAuthority is required for health-monitor writes")
        if not isinstance(token, str) or not token:
            raise PermissionError("A signed health-monitor session is required")
        try:
            _, principal = self.runtime_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise PermissionError("Invalid, expired, revoked or unknown health-monitor session") from exc
        if (not getattr(principal, "enabled", False)
                or principal.agent_id != "system:health-monitor"
                or set(principal.departments) != {"enterprise-operations"}
                or set(principal.skills) != {"service-management"}
                or principal.clearance_level != "C2"
                or set(principal.compartments) != {"OPERATIONS"}):
            raise PermissionError("Health monitor requires its exact least-privilege principal, department, skill and clearance")
        return principal.agent_id

    def record_health_check(
        self, *, actor_id: str, asset_id: str, success: bool, evidence_ref: str,
        detail_code: str, owner_session: str | None = None,
        monitor_session: str | None = None,
    ) -> dict[str, Any]:
        owner_action = actor_id == self.owner_id
        monitor_action = actor_id == "system:health-monitor"
        if owner_action == monitor_action:
            raise PermissionError("Health checks require exactly one configured Owner or dedicated health-monitor identity")
        if owner_action and monitor_session is not None:
            raise PermissionError("Owner health checks cannot carry a monitor session")
        if monitor_action and owner_session is not None:
            raise PermissionError("Health-monitor checks cannot carry an Owner session")
        if not isinstance(success, bool):
            raise AssetRegistryError("success must be boolean")
        if not isinstance(evidence_ref, str) or not evidence_ref.strip() or len(evidence_ref) > 500:
            raise AssetRegistryError("A health evidence reference is required")
        if not isinstance(detail_code, str) or not detail_code.strip() or len(detail_code) > 100:
            raise AssetRegistryError("A bounded health detail code is required")
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if owner_action:
                identity = self._owner(owner_session or "", _connection=db)
                if actor_id != identity.owner_id:
                    raise PermissionError("Health-check actor must match the authenticated Owner")
            else:
                self._health_monitor(monitor_session or "", _connection=db)
            row = db.execute(
                "SELECT lifecycle_state FROM institutional_assets WHERE asset_id=?",
                (asset_id,),
            ).fetchone()
            if row is None:
                raise AssetRegistryError("Unknown asset")
            current = row["lifecycle_state"]
            if current not in {"CONNECTED", "HEALTHY", "DEGRADED"}:
                raise AssetRegistryError("Health checks require a connected asset")
            target = ("HEALTHY" if success else "DEGRADED")
            if target != current and target not in self.TRANSITIONS[current]:
                raise AssetRegistryError(f"Invalid health transition: {current} -> {target}")
            now = _now()
            db.execute(
                """UPDATE institutional_assets SET lifecycle_state=?,updated_at=?,
                   last_verified_at=?,version=version+1 WHERE asset_id=?""",
                (target, now, now, asset_id),
            )
            self._record_event(
                db, asset_id=asset_id, actor_id=actor_id, event_type="ASSET_HEALTH_CHECK",
                from_state=current, to_state=target, evidence_refs=[evidence_ref],
                payload={"success": success, "detail_code": detail_code},
            )
            return self._get(db, asset_id)

    def list_assets(
        self, *, asset_type: str | None = None, lifecycle_state: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise AssetRegistryError("limit must be between 1 and 500")
        clauses = []
        params: list[Any] = []
        if asset_type is not None:
            kind = asset_type.upper()
            if kind not in self.ASSET_TYPES:
                raise AssetRegistryError("Unknown asset type")
            clauses.append("asset_type=?")
            params.append(kind)
        if lifecycle_state is not None:
            state = lifecycle_state.upper()
            if state not in self.STATES:
                raise AssetRegistryError("Unknown lifecycle state")
            clauses.append("lifecycle_state=?")
            params.append(state)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        with self._connection() as db:
            rows = db.execute(
                "SELECT asset_id FROM institutional_assets" + where + " ORDER BY asset_type,name LIMIT ?",
                (*params, limit),
            ).fetchall()
            return [self._get(db, row["asset_id"]) for row in rows]

    def events(self, asset_id: str, *, limit: int = 100) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise AssetRegistryError("limit must be between 1 and 500")
        with self._connection() as db:
            rows = db.execute(
                """SELECT event_id,asset_id,actor_id,event_type,from_state,to_state,
                   evidence_json,payload_sha256,occurred_at
                   FROM institutional_asset_events WHERE asset_id=?
                   ORDER BY occurred_at,event_id LIMIT ?""",
                (asset_id, limit),
            ).fetchall()
        return [{
            **{key: row[key] for key in row.keys() if key != "evidence_json"},
            "evidence_refs": json.loads(row["evidence_json"]),
        } for row in rows]

    def verify(self) -> dict[str, Any]:
        with self._connection() as db:
            integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
            rows = db.execute(
                "SELECT asset_id,metadata_json,metadata_sha256 FROM institutional_assets"
            ).fetchall()
            bad_hashes = [
                row["asset_id"] for row in rows
                if _hash(row["metadata_json"]) != row["metadata_sha256"]
            ]
            foreign_keys = db.execute("PRAGMA foreign_key_check").fetchall()
            event_count = db.execute("SELECT COUNT(*) FROM institutional_asset_events").fetchone()[0]
        return {
            "integrity_check": integrity, "metadata_hashes_valid": not bad_hashes,
            "invalid_asset_ids": bad_hashes, "foreign_key_errors": len(foreign_keys),
            "event_count": event_count,
            "ok": integrity == "ok" and not bad_hashes and not foreign_keys,
        }
