"""Immutable, evidence-linked product version records.

Records metadata about an artifact that already exists; never creates, executes,
publishes, distributes, or deploys that artifact.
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

from .asset_development import AssetDevelopmentEngine, AssetDevelopmentError
from .asset_registry import AssetRegistry


class ProductLifecycleError(ValueError):
    """Version metadata or product lifecycle evidence is invalid."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


class ProductLifecycle:
    """Append-only product version catalogue with Owner-authenticated intake."""

    VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([0-9A-Za-z.-]+))?$")
    SHA_RE = re.compile(r"^[0-9a-f]{64}$")

    def __init__(self, database: str | Path, *, registry: AssetRegistry,
                 development: AssetDevelopmentEngine, owner_sessions: Any, owner_id: str):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        raw_database = str(database)
        if raw_database == ":memory:":
            raise ValueError("Product lifecycle requires a file-backed database")
        self.database = str(Path(raw_database).resolve())
        authority_database = getattr(owner_sessions, "database", None)
        if (authority_database is None
                or Path(authority_database).resolve() != Path(self.database).resolve()):
            raise ValueError(
                "ProductLifecycle and OwnerSessionAuthority must share one canonical SQLite database"
            )
        for label, dependency in (("AssetRegistry", registry),
                                  ("AssetDevelopmentEngine", development)):
            dependency_database = getattr(dependency, "database", None)
            if (dependency_database is None
                    or Path(dependency_database).resolve() != Path(self.database).resolve()):
                raise ValueError(
                    f"ProductLifecycle and {label} must share one canonical SQLite database"
                )
        self.registry = registry
        self.development = development
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS product_versions (
                    version_id TEXT PRIMARY KEY,
                    asset_id TEXT NOT NULL,
                    product_version TEXT NOT NULL,
                    asset_registry_version INTEGER NOT NULL,
                    development_plan_id TEXT NOT NULL,
                    artifact_ref TEXT NOT NULL,
                    artifact_sha256 TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    metadata_sha256 TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    UNIQUE(asset_id, product_version)
                );
                CREATE INDEX IF NOT EXISTS idx_product_versions_asset
                    ON product_versions(asset_id, recorded_at);
                CREATE TABLE IF NOT EXISTS product_version_events (
                    event_id TEXT PRIMARY KEY,
                    version_id TEXT NOT NULL REFERENCES product_versions(version_id),
                    actor_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS prevent_product_version_update
                BEFORE UPDATE ON product_versions
                BEGIN SELECT RAISE(ABORT, 'product versions are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_product_version_delete
                BEFORE DELETE ON product_versions
                BEGIN SELECT RAISE(ABORT, 'product versions are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_product_version_event_update
                BEFORE UPDATE ON product_version_events
                BEGIN SELECT RAISE(ABORT, 'product version events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_product_version_event_delete
                BEFORE DELETE ON product_version_events
                BEGIN SELECT RAISE(ABORT, 'product version events are append-only'); END;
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
            raise PermissionError("Product lifecycle authorization requires the active caller transaction")
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the configured authenticated Owner can access product versions")
        return identity

    @staticmethod
    def _text(value: Any, field: str, maximum: int = 500) -> str:
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
            raise ProductLifecycleError(f"{field} must be a non-empty string of at most {maximum} characters")
        return value.strip()

    @classmethod
    def _refs(cls, values: Any, field: str, maximum: int = 50) -> list[str]:
        if not isinstance(values, list) or not 1 <= len(values) <= maximum:
            raise ProductLifecycleError(f"{field} must contain 1 to {maximum} references")
        result = [cls._text(value, field) for value in values]
        if len(set(result)) != len(result):
            raise ProductLifecycleError(f"{field} must not contain duplicates")
        return result

    def record_version(
        self, *, owner_session: str, asset_id: str, product_version: str,
        development_plan_id: str, artifact_ref: str, artifact_sha256: str,
        changelog: str, dependency_refs: list[str], license_status: str,
        license_evidence_refs: list[str], provenance_refs: list[str],
        rollback_ref: str,
    ) -> dict[str, Any]:
        match = self.VERSION_RE.fullmatch(product_version) if isinstance(product_version, str) else None
        if not match:
            raise ProductLifecycleError("product_version must use MAJOR.MINOR.PATCH with optional prerelease")
        if not isinstance(artifact_sha256, str) or not self.SHA_RE.fullmatch(artifact_sha256):
            raise ProductLifecycleError("artifact_sha256 must be a lowercase SHA-256 digest")
        asset = self.registry.get(asset_id)
        if asset["owner_id"] != self.owner_id or asset["lifecycle_state"] != "APPROVED":
            raise ProductLifecycleError("Only Owner-owned APPROVED assets can record product versions")
        permissions = asset["metadata"].get("permissions", {})
        if permissions.get("network") is not False or permissions.get("publication") is not False:
            raise ProductLifecycleError("Network and publication permissions must remain disabled")
        if permissions.get("deployment") is not False:
            raise ProductLifecycleError("Deployment permission must explicitly remain disabled")
        plan = self.development.get_plan(owner_session=owner_session, plan_id=development_plan_id)
        plan_data = plan["plan"]
        if plan["asset_id"] != asset_id or plan_data.get("asset_id") != asset_id:
            raise ProductLifecycleError("Development plan does not belong to this asset")
        if plan_data.get("asset_version") != asset["version"]:
            raise ProductLifecycleError("Development plan is stale relative to the current asset registry version")
        plan_raw = _canonical(plan_data)
        if hashlib.sha256(plan_raw.encode("utf-8")).hexdigest() != plan["plan_sha256"]:
            raise ProductLifecycleError("Development plan integrity verification failed")
        if plan["status"] != "PLANNED" or plan_data.get("execution") != "NOT_AUTHORIZED":
            raise ProductLifecycleError("Only an intact, non-executed development plan can be referenced")
        artifact_ref = self._text(artifact_ref, "artifact_ref")
        changelog = self._text(changelog, "changelog", 2000)
        license_status = self._text(license_status, "license_status", 200)
        rollback_ref = self._text(rollback_ref, "rollback_ref")
        dependencies = self._refs(dependency_refs, "dependency_refs")
        license_refs = self._refs(license_evidence_refs, "license_evidence_refs")
        provenance = self._refs(provenance_refs, "provenance_refs")
        version_tuple = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session, _connection=db)
            prior = db.execute(
                "SELECT product_version FROM product_versions WHERE asset_id=?",
                (asset_id,),
            ).fetchall()
            for row in prior:
                prior_match = self.VERSION_RE.fullmatch(row["product_version"])
                if prior_match:
                    prior_tuple = tuple(int(prior_match.group(i)) for i in (1, 2, 3))
                    if version_tuple <= prior_tuple:
                        raise ProductLifecycleError("Product versions must increase monotonically")
            version_id = "pv-" + uuid.uuid4().hex
            metadata = {
                "changelog": changelog, "dependency_refs": dependencies,
                "license_status": license_status, "license_evidence_refs": license_refs,
                "provenance_refs": provenance, "rollback_ref": rollback_ref,
                "release_status": "RECORDED_NOT_RELEASE_APPROVED",
                "publication": False, "deployment": False, "distribution": False,
            }
            metadata_json = _canonical(metadata)
            metadata_hash = hashlib.sha256(metadata_json.encode("utf-8")).hexdigest()
            now = _now()
            db.execute("""INSERT INTO product_versions
                (version_id,asset_id,product_version,asset_registry_version,development_plan_id,
                 artifact_ref,artifact_sha256,metadata_json,metadata_sha256,owner_id,recorded_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (version_id, asset_id, product_version, asset["version"], development_plan_id,
                 artifact_ref, artifact_sha256, metadata_json, metadata_hash, self.owner_id, now))
            payload = {
                "asset_id": asset_id, "product_version": product_version,
                "asset_registry_version": asset["version"], "artifact_sha256": artifact_sha256,
                "metadata_sha256": metadata_hash, "release_status": "RECORDED_NOT_RELEASE_APPROVED",
            }
            payload_json = _canonical(payload)
            db.execute("""INSERT INTO product_version_events
                (event_id,version_id,actor_id,event_type,payload_json,payload_sha256,occurred_at)
                VALUES (?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), version_id, self.owner_id, "PRODUCT_VERSION_RECORDED",
                 payload_json, hashlib.sha256(payload_json.encode("utf-8")).hexdigest(), now))
        return {
            "version_id": version_id, "asset_id": asset_id, "product_version": product_version,
            "asset_registry_version": asset["version"], "development_plan_id": development_plan_id,
            "artifact_ref": artifact_ref, "artifact_sha256": artifact_sha256,
            "metadata": metadata, "metadata_sha256": metadata_hash, "owner_id": self.owner_id,
            "recorded_at": now,
        }

    def get_version(self, *, owner_session: str, version_id: str) -> dict[str, Any]:
        if not isinstance(version_id, str) or not re.fullmatch(r"pv-[0-9a-f]{32}", version_id):
            raise ProductLifecycleError("Invalid product version ID")
        with self._connection() as db:
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            row = db.execute("SELECT * FROM product_versions WHERE version_id=? AND owner_id=?",
                             (version_id, self.owner_id)).fetchone()
        if row is None:
            raise ProductLifecycleError("Unknown product version")
        result = dict(row)
        result["metadata"] = json.loads(result.pop("metadata_json"))
        return result

    def list_versions(self, *, owner_session: str, asset_id: str, limit: int = 100) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ProductLifecycleError("limit must be between 1 and 500")
        with self._connection() as db:
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            rows = db.execute(
                "SELECT * FROM product_versions WHERE asset_id=? AND owner_id=? ORDER BY recorded_at DESC LIMIT ?",
                (asset_id, self.owner_id, limit),
            ).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item["metadata"] = json.loads(item.pop("metadata_json"))
            results.append(item)
        return results

    def verify(self, *, owner_session: str, asset_id: str) -> dict[str, Any]:
        versions = self.list_versions(owner_session=owner_session, asset_id=asset_id, limit=500)
        checked = 0
        for item in versions:
            metadata_json = _canonical(item["metadata"])
            if hashlib.sha256(metadata_json.encode("utf-8")).hexdigest() != item["metadata_sha256"]:
                return {"ok": False, "checked": checked + 1, "invalid_version_id": item["version_id"]}
            if not self.SHA_RE.fullmatch(item["artifact_sha256"]):
                return {"ok": False, "checked": checked + 1, "invalid_version_id": item["version_id"]}
            checked += 1
        return {"ok": True, "checked": checked, "asset_id": asset_id}
