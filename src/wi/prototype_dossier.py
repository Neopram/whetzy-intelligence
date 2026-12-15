"""Immutable, evidence-bound prototype dossiers for the canonical Venture Foundry.

This module records provenance and isolation claims only. It never executes code,
connects networks, deploys prototypes, accesses production/customer data, or spends.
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

from .ledger import EventLedger


class PrototypeDossierError(ValueError):
    """Prototype dossier input or venture lifecycle is invalid."""


class PrototypeDossierDenied(PermissionError):
    """A prototype dossier operation failed its authenticated authority boundary."""


class PrototypeDossierService:
    AGENT_DEPARTMENTS = {"research-ventures", "venture-foundry", "research", "engineering"}
    AGENT_SKILLS = {
        "python", "testing", "architecture", "source-evaluation",
        "supply-chain-security", "application-security",
    }
    HASH_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
    SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
    ISOLATION_KEYS = {
        "isolated_sandbox", "production_data", "customer_data", "secrets_present",
        "outbound_network", "paid_services", "production_credentials",
        "deployment", "code_execution_by_wi",
    }

    def __init__(self, database: str | Path, *, foundry: Any, ledger: EventLedger,
                 owner_sessions: Any, runtime_sessions: Any, owner_id: str = "FGT"):
        if owner_id != "FGT":
            raise ValueError("Prototype dossier authority must be bound to constitutional Owner FGT")
        if not callable(getattr(foundry, "get", None)):
            raise ValueError("Canonical VentureFoundry is required")
        if Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Prototype dossiers and EventLedger must share one database")
        if not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if not callable(getattr(runtime_sessions, "verify", None)):
            raise ValueError("Trusted runtime SessionAuthority is required")
        canonical_database = str(Path(database).resolve())
        if Path(owner_sessions.database).resolve() != Path(canonical_database).resolve():
            raise ValueError("PrototypeDossierService and OwnerSessionAuthority must share one canonical database")
        if Path(runtime_sessions.database).resolve() != Path(canonical_database).resolve():
            raise ValueError("PrototypeDossierService and RuntimeSessionAuthority must share one canonical database")
        self.database = canonical_database
        self.foundry = foundry
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS venture_prototype_dossiers (
                    dossier_id TEXT PRIMARY KEY,
                    venture_id TEXT NOT NULL REFERENCES ventures(venture_id),
                    version INTEGER NOT NULL CHECK(version>=1),
                    source_commit_sha TEXT NOT NULL,
                    artifact_sha256 TEXT NOT NULL,
                    manifest_json TEXT NOT NULL,
                    manifest_sha256 TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(venture_id,version),
                    UNIQUE(venture_id,artifact_sha256)
                );
                CREATE INDEX IF NOT EXISTS idx_prototype_dossiers_venture
                    ON venture_prototype_dossiers(venture_id,version);
                CREATE TRIGGER IF NOT EXISTS prototype_dossiers_no_update
                    BEFORE UPDATE ON venture_prototype_dossiers
                    BEGIN SELECT RAISE(ABORT,'prototype dossiers are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS prototype_dossiers_no_delete
                    BEFORE DELETE ON venture_prototype_dossiers
                    BEGIN SELECT RAISE(ABORT,'prototype dossiers are immutable'); END;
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

    def _actor(self, *, owner_token: str | None, agent_token: str | None,
               _connection: sqlite3.Connection) -> str:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PrototypeDossierDenied("Prototype dossier authorization requires the consuming transaction")
        if bool(owner_token) == bool(agent_token):
            raise PrototypeDossierDenied("Supply exactly one authenticated Owner or agent session")
        if owner_token:
            try:
                identity = self.owner_sessions.verify(owner_token, _connection=_connection)
            except Exception as exc:
                raise PrototypeDossierDenied("Authenticated FGT Owner session required") from exc
            if getattr(identity, "owner_id", None) != self.owner_id:
                raise PrototypeDossierDenied("Only constitutional Owner FGT may act as Owner")
            return identity.owner_id
        try:
            _, principal = self.runtime_sessions.verify(agent_token, _connection=_connection)
        except Exception as exc:
            raise PrototypeDossierDenied("Valid runtime agent session required") from exc
        if not (set(principal.departments) & self.AGENT_DEPARTMENTS):
            raise PrototypeDossierDenied("Agent is outside authorized venture/prototype departments")
        if not (set(principal.skills) & self.AGENT_SKILLS):
            raise PrototypeDossierDenied("Agent lacks an approved engineering/research competency")
        return principal.agent_id

    @staticmethod
    def _text(value: Any, field: str, maximum: int = 512) -> str:
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
            raise PrototypeDossierError(f"{field} must be a non-empty bounded string")
        return value.strip()

    @classmethod
    def _refs(cls, value: Any, field: str, *, maximum: int = 30) -> list[str]:
        if not isinstance(value, list) or not 1 <= len(value) <= maximum:
            raise PrototypeDossierError(f"{field} must contain 1 to {maximum} references")
        refs = [cls._text(item, field, 512) for item in value]
        if len(set(refs)) != len(refs):
            raise PrototypeDossierError(f"{field} must not contain duplicate references")
        return refs

    def record_dossier(self, *, venture_id: str, source_repository: str,
                       source_commit_sha: str, artifact_sha256: str,
                       dependency_inventory: list[dict[str, Any]],
                       test_evidence_refs: list[str], evaluation_evidence_refs: list[str],
                       isolation_evidence_refs: list[str], data_class: str,
                       isolation: dict[str, Any],
                       owner_token: str | None = None, agent_token: str | None = None) -> dict[str, Any]:
        if not isinstance(venture_id, str) or not venture_id.strip():
            raise PrototypeDossierError("A canonical venture identifier is required")
        if (not isinstance(source_repository, str)
                or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}", source_repository)):
            raise PrototypeDossierError("Source repository must be a canonical owner/name reference")
        if not isinstance(source_commit_sha, str) or not self.HASH_RE.fullmatch(source_commit_sha):
            raise PrototypeDossierError("Source commit must be a full lowercase Git SHA")
        if not isinstance(artifact_sha256, str) or not self.SHA256_RE.fullmatch(artifact_sha256):
            raise PrototypeDossierError("Artifact requires a lowercase SHA-256 digest")
        artifact_ref = "sha256:" + artifact_sha256
        if not isinstance(data_class, str) or data_class not in {"PUBLIC", "INTERNAL"}:
            raise PrototypeDossierError("Prototype dossiers may contain PUBLIC or INTERNAL data only")
        if not isinstance(dependency_inventory, list) or not 1 <= len(dependency_inventory) <= 100:
            raise PrototypeDossierError("Dependency inventory must contain 1 to 100 entries")
        dependencies = []
        for item in dependency_inventory:
            if not isinstance(item, dict) or set(item) != {
                "name", "version", "license", "license_evidence_ref", "package_sha256"
            }:
                raise PrototypeDossierError("Each dependency requires name, version, license, license evidence and package digest")
            dep = {
                "name": self._text(item["name"], "dependency name", 200),
                "version": self._text(item["version"], "dependency version", 100),
                "license": self._text(item["license"], "dependency license", 100),
                "license_evidence_ref": self._text(item["license_evidence_ref"], "license evidence ref", 512),
                "package_sha256": item["package_sha256"],
            }
            if not isinstance(dep["package_sha256"], str) or not self.SHA256_RE.fullmatch(dep["package_sha256"]):
                raise PrototypeDossierError("Every dependency requires a lowercase SHA-256 package digest")
            dependencies.append(dep)
        if len({item["name"].casefold() for item in dependencies}) != len(dependencies):
            raise PrototypeDossierError("Dependency names must be unique")
        tests = self._refs(test_evidence_refs, "test_evidence_refs")
        evaluations = self._refs(evaluation_evidence_refs, "evaluation_evidence_refs")
        isolation_refs = self._refs(isolation_evidence_refs, "isolation_evidence_refs")
        if not isinstance(isolation, dict) or set(isolation) != self.ISOLATION_KEYS:
            raise PrototypeDossierError("Isolation attestation must include every required boundary")
        if any(type(value) is not bool for value in isolation.values()):
            raise PrototypeDossierError("Isolation attestation values must be booleans")
        if isolation["isolated_sandbox"] is not True:
            raise PrototypeDossierError("Prototype must attest an isolated sandbox")
        prohibited = self.ISOLATION_KEYS - {"isolated_sandbox"}
        if any(isolation[key] is not False for key in prohibited):
            raise PrototypeDossierError("Production/customer data, secrets, outbound network, paid services, production credentials, deployment and WI code execution are prohibited")
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._actor(owner_token=owner_token, agent_token=agent_token, _connection=db)
            venture = db.execute("SELECT stage,cost_ceiling_eur,prototype_ref FROM ventures WHERE venture_id=?",
                                 (venture_id,)).fetchone()
            if venture is None:
                raise PrototypeDossierError("Unknown canonical VentureFoundry venture")
            if venture["stage"] != "SANDBOX_PROTOTYPE":
                raise PrototypeDossierError("Prototype dossier requires the canonical SANDBOX_PROTOTYPE venture stage")
            if venture["cost_ceiling_eur"] != 0:
                raise PrototypeDossierError("Prototype dossier is blocked unless the venture budget ceiling is EUR 0")
            if venture["prototype_ref"] != artifact_ref:
                raise PrototypeDossierError("Dossier artifact must match the prototype artifact already recorded by VentureFoundry")
            version = db.execute("SELECT COALESCE(MAX(version),0)+1 FROM venture_prototype_dossiers WHERE venture_id=?",
                                 (venture_id,)).fetchone()[0]
            dossier_id = "proto-" + uuid.uuid4().hex
            manifest = {
                "dossier_id": dossier_id, "venture_id": venture_id, "version": version,
                "source_repository": source_repository, "source_commit_sha": source_commit_sha,
                "artifact_ref": artifact_ref,
                "artifact_sha256": artifact_sha256, "dependency_inventory": dependencies,
                "test_evidence_refs": tests, "evaluation_evidence_refs": evaluations,
                "isolation_evidence_refs": isolation_refs, "data_class": data_class,
                "isolation": dict(isolation), "dependency_license_inventory_state": "RECORDED_NOT_INDEPENDENTLY_VERIFIED",
                "test_evaluation_evidence_state": "RECORDED_NOT_INDEPENDENTLY_VERIFIED",
                "evidence_state": "RECORDED_NOT_INDEPENDENTLY_VERIFIED",
                "execution_performed_by_wi": False, "deployment_performed": False,
                "external_actions_enabled": False, "budget_ceiling_eur": 0,
            }
            raw = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
            digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            db.execute("INSERT INTO venture_prototype_dossiers VALUES(?,?,?,?,?,?,?,?,?)",
                (dossier_id, venture_id, version, source_commit_sha, artifact_sha256,
                 raw, digest, actor, now))
            self.ledger.append_in_transaction(db, actor_id=actor, actor_version="authenticated-session",
                domain="venture-foundry", event_type="venture.prototype.dossier.recorded",
                aggregate_id=venture_id, correlation_id=dossier_id,
                payload={"dossier_id": dossier_id, "version": version,
                         "manifest_sha256": digest, "artifact_sha256": artifact_sha256,
                         "evidence_state": "RECORDED_NOT_INDEPENDENTLY_VERIFIED"})
        return manifest | {"manifest_sha256": digest, "created_by": actor, "created_at": now}

    def get_dossier(self, *, dossier_id: str,
                    owner_token: str | None = None, agent_token: str | None = None) -> dict[str, Any]:
        with self._connection() as db:
            db.execute("BEGIN")
            actor = self._actor(owner_token=owner_token, agent_token=agent_token, _connection=db)
            row = db.execute("SELECT * FROM venture_prototype_dossiers WHERE dossier_id=?",
                             (dossier_id,)).fetchone()
        if row is None:
            raise PrototypeDossierError("Unknown prototype dossier")
        if actor != self.owner_id and row["created_by"] != actor:
            raise PrototypeDossierDenied("Agents may inspect only their own prototype dossiers")
        manifest = json.loads(row["manifest_json"])
        actual = hashlib.sha256(row["manifest_json"].encode("utf-8")).hexdigest()
        if actual != row["manifest_sha256"]:
            raise PrototypeDossierError("Prototype dossier manifest integrity check failed")
        return manifest | {"manifest_sha256": actual, "created_by": row["created_by"],
                           "created_at": row["created_at"]}
