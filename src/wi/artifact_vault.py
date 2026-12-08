"""Encrypted artifact vault with ACL, retention and verifiable backup.

Encryption is deliberately supplied by an injected provider. There is no plaintext
fallback: writes and reads fail closed until a reviewed encryption adapter is supplied.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
from contextlib import closing
import time
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Protocol, Any

from .ledger import EventLedger, canonical_json, utc_now

_CLASSES = {"PUBLIC": 0, "INTERNAL": 1, "CONFIDENTIAL": 2, "RESTRICTED": 3}


class ArtifactEncryptionProvider(Protocol):
    def encrypt(self, plaintext: bytes) -> bytes: ...
    def decrypt(self, ciphertext: bytes) -> bytes: ...


class ArtifactAccessDenied(PermissionError):
    pass


def _artifact_file_path(root: str | Path, relative_path: str | Path, digest: str,
                        *, create_parent: bool = False) -> Path:
    """Resolve one content-addressed vault file without following symlink components."""
    if (not isinstance(digest, str) or len(digest) != 64
            or any(ch not in "0123456789abcdef" for ch in digest)):
        raise ValueError("Invalid artifact digest")
    relative = Path(relative_path)
    expected = Path(digest[:2]) / (digest[2:] + ".enc")
    if relative.is_absolute() or relative != expected or ".." in relative.parts:
        raise ValueError("Artifact path does not match its content digest")
    base = Path(root).resolve()
    parent = base / digest[:2]
    if parent.is_symlink():
        raise ValueError("Artifact directory must not be a symlink")
    if create_parent:
        parent.mkdir(parents=True, exist_ok=True)
    if parent.exists() and parent.resolve() != parent:
        raise ValueError("Artifact directory escapes its configured root")
    target = parent / (digest[2:] + ".enc")
    if target.is_symlink():
        raise ValueError("Artifact file must not be a symlink")
    if target.exists() and not target.is_file():
        raise ValueError("Artifact path is not a regular file")
    return target


class EncryptedArtifactVault:
    def __init__(self, database: str | Path, root: str | Path, ledger: EventLedger,
                 *, owner_id: str, encryption_provider: ArtifactEncryptionProvider | None = None,
                 resource_budgets=None, storage_scope_id: str = "artifact-vault",
                 owner_sessions=None, runtime_sessions=None):
        if not owner_id or not owner_id.strip():
            raise ValueError("Canonical Owner identity is required")
        if Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Artifact vault and event ledger must share one database")
        for authority_name, authority in (("OwnerSessionAuthority",owner_sessions),
                ("SessionAuthority",runtime_sessions)):
            if authority is not None and Path(authority.database).resolve()!=Path(database).resolve():
                raise ValueError(f"Artifact vault and {authority_name} must share one database")
        self.database = str(database)
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.ledger = ledger
        self.owner_id = owner_id
        self.encryption_provider = encryption_provider
        self.resource_budgets = resource_budgets
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        if not isinstance(storage_scope_id, str) or not storage_scope_id.strip():
            raise ValueError("A storage budget scope identifier is required")
        self.storage_scope_id = storage_scope_id
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS protected_artifacts (
                digest TEXT PRIMARY KEY, relative_path TEXT NOT NULL,
                department TEXT NOT NULL, data_class TEXT NOT NULL,
                allowed_agents_json TEXT NOT NULL, created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL, byte_length INTEGER NOT NULL,
                encryption_state TEXT NOT NULL, enabled INTEGER NOT NULL,
                legal_hold INTEGER NOT NULL DEFAULT 0)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(protected_artifacts)")}
            if "legal_hold" not in columns:
                db.execute("ALTER TABLE protected_artifacts ADD COLUMN legal_hold INTEGER NOT NULL DEFAULT 0")
            db.execute("""CREATE TABLE IF NOT EXISTS artifact_audit_outbox(
                outbox_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, actor_version TEXT NOT NULL,
                domain TEXT NOT NULL, event_type TEXT NOT NULL, aggregate_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL, payload_json TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('PENDING','RECONCILED')),
                created_at TEXT NOT NULL, reconciled_at TEXT, last_error TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS artifact_file_recovery(
                recovery_id TEXT PRIMARY KEY, relative_path TEXT NOT NULL UNIQUE,
                observed_size INTEGER NOT NULL, observed_mtime_ns INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('DISCOVERED','DELETED')),
                created_at TEXT NOT NULL, deleted_at TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS artifact_review_grants(
                grant_id TEXT PRIMARY KEY,digest TEXT NOT NULL,learner_id TEXT NOT NULL,
                assessor_id TEXT NOT NULL,department TEXT NOT NULL,review_case_id TEXT NOT NULL,
                data_class TEXT NOT NULL,expires_at TEXT NOT NULL,granted_by TEXT NOT NULL,
                granted_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS artifact_review_grant_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,grant_id TEXT NOT NULL,
                event_type TEXT NOT NULL CHECK(event_type IN ('GRANTED','REVOKED')),
                actor_id TEXT NOT NULL,reason_ref TEXT NOT NULL,created_at TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS artifact_review_grants_no_update
                BEFORE UPDATE ON artifact_review_grants
                BEGIN SELECT RAISE(ABORT,'review grants are append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS artifact_review_grants_no_delete
                BEFORE DELETE ON artifact_review_grants
                BEGIN SELECT RAISE(ABORT,'review grants are append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS artifact_review_grant_events_no_update
                BEFORE UPDATE ON artifact_review_grant_events
                BEGIN SELECT RAISE(ABORT,'review grant events are append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS artifact_review_grant_events_no_delete
                BEFORE DELETE ON artifact_review_grant_events
                BEGIN SELECT RAISE(ABORT,'review grant events are append-only'); END""")
            required = {
                "protected_artifacts": {"digest","relative_path","department","data_class",
                    "allowed_agents_json","created_at","expires_at","byte_length","encryption_state","enabled","legal_hold"},
                "artifact_audit_outbox": {"outbox_id","actor_id","actor_version","domain","event_type",
                    "aggregate_id","correlation_id","payload_json","status","created_at","reconciled_at","last_error"},
                "artifact_file_recovery": {"recovery_id","relative_path","observed_size","observed_mtime_ns",
                    "status","created_at","deleted_at"},
                "artifact_review_grants": {"grant_id","digest","learner_id","assessor_id","department",
                    "review_case_id","data_class","expires_at","granted_by","granted_at"},
                "artifact_review_grant_events": {"event_id","grant_id","event_type","actor_id","reason_ref","created_at"},
            }
            for table, expected in required.items():
                actual = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
                missing = expected - actual
                if missing:
                    raise RuntimeError(f"Legacy {table} schema is missing required columns: "
                        + ", ".join(sorted(missing)))
            db.execute("CREATE INDEX IF NOT EXISTS idx_artifact_expiry ON protected_artifacts(enabled,expires_at,legal_hold)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_artifact_audit_outbox_status ON artifact_audit_outbox(status,created_at)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_artifact_file_recovery_status ON artifact_file_recovery(status,created_at)")
            db.execute("""CREATE INDEX IF NOT EXISTS idx_artifact_review_grant_lookup
                ON artifact_review_grants(digest,assessor_id,learner_id,review_case_id)""")

    @property
    def protection_ready(self) -> bool:
        return (self.encryption_provider is not None
                and callable(getattr(self.encryption_provider, "encrypt", None))
                and callable(getattr(self.encryption_provider, "decrypt", None)))


    def _verify_owner_admin_session(self, owner_token: str,
                                    db: sqlite3.Connection):
        """Verify canonical Owner authority on the active vault transaction."""
        if self.owner_sessions is None:
            raise ArtifactAccessDenied("Trusted Owner session authority is required")
        if Path(getattr(self.owner_sessions, "database", "")).resolve() != Path(self.database).resolve():
            raise ArtifactAccessDenied("OwnerSessionAuthority must use the vault's canonical database")
        if not isinstance(owner_token, str) or not owner_token:
            raise ArtifactAccessDenied("A live Owner session is required")
        if not db.in_transaction:
            raise RuntimeError("Owner authorization requires the consuming vault transaction")
        try:
            identity = self.owner_sessions.verify(owner_token, _connection=db)
        except Exception:
            raise ArtifactAccessDenied("Invalid, expired, revoked or unknown Owner session") from None
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise ArtifactAccessDenied("Canonical vault Owner session required")
        return identity

    def _verify_owner_read_session(self, owner_token: str,
                                   owner_sessions: Any,
                                   db: sqlite3.Connection):
        """Verify Owner authority from the same or an explicitly attached auth database."""
        if owner_sessions is None:
            raise ArtifactAccessDenied("Trusted Owner session authority is required")
        if not isinstance(owner_token, str) or not owner_token:
            raise ArtifactAccessDenied("A live Owner session is required")
        if not db.in_transaction:
            raise RuntimeError("Owner artifact reads require the caller's active transaction")
        authority_path = Path(getattr(owner_sessions, "database", "")).resolve()
        attached_paths = {
            Path(row[2]).resolve()
            for row in db.execute("PRAGMA database_list").fetchall()
            if isinstance(row[2], str) and row[2]
        }
        if authority_path not in attached_paths:
            raise ArtifactAccessDenied("Owner authority database is not attached to the artifact read transaction")
        try:
            identity = owner_sessions.verify(owner_token, _connection=db)
        except Exception:
            raise ArtifactAccessDenied("Invalid, expired, revoked or unknown Owner session") from None
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise ArtifactAccessDenied("Canonical vault Owner session required")
        return identity

    def put(self, value: dict[str, Any], *, actor_id: str, department: str,
            allowed_agents: list[str], data_class: str = "INTERNAL",
            retention_days: int = 90) -> dict[str, Any]:
        if not self.protection_ready:
            raise RuntimeError("Encrypted artifact writes are disabled: no approved encryption provider is configured")
        if data_class not in _CLASSES:
            raise ValueError("Unsupported artifact data class")
        if (not isinstance(allowed_agents, list) or not allowed_agents
                or any(not isinstance(x, str) or not x.strip() for x in allowed_agents)):
            raise ValueError("A unique non-empty agent allowlist is required")
        if len(set(allowed_agents)) != len(allowed_agents):
            raise ValueError("A unique non-empty agent allowlist is required")
        if isinstance(retention_days, bool) or not isinstance(retention_days, int) or not 1 <= retention_days <= 3650:
            raise ValueError("retention_days must be between 1 and 3650")
        plaintext = canonical_json(value).encode("utf-8")
        if len(plaintext) > 2_000_000:
            raise ValueError("Artifact exceeds 2 MiB")
        digest = hashlib.sha256(plaintext).hexdigest()
        allowed_json = canonical_json(sorted(allowed_agents))
        with closing(sqlite3.connect(self.database)) as db, db:
            existing = db.execute("""SELECT relative_path,department,data_class,allowed_agents_json,
                expires_at,encryption_state,enabled FROM protected_artifacts WHERE digest=?""",
                (digest,)).fetchone()
        if existing:
            if (existing[1] != department or existing[2] != data_class
                    or existing[3] != allowed_json or existing[5] != "ENCRYPTED" or existing[6] != 1):
                raise ArtifactAccessDenied("Content-addressed artifact already exists under a different ACL or state")
            return {"artifact_ref": "sha256:" + digest, "artifact_hash": digest,
                    "encryption_state": "ENCRYPTED", "expires_at": existing[4], "idempotent": True}
        budget_request_id = None
        if self.resource_budgets is not None:
            budget_request_id = "storage:" + hashlib.sha256((actor_id + ":" + digest).encode()).hexdigest()
            self.resource_budgets.reserve_auxiliary(request_id=budget_request_id,
                actor_id=actor_id, dimension="storage", scope_id=self.storage_scope_id,
                correlation_id=digest, period=time.strftime("%Y-%m-%d", time.gmtime()),
                estimated_units=len(plaintext))
        created_file = False
        budget_settled = False
        target = None
        try:
            ciphertext = self.encryption_provider.encrypt(plaintext)
            if not isinstance(ciphertext, bytes) or not ciphertext:
                raise RuntimeError("Encryption provider returned invalid ciphertext")
            folder = self.root / digest[:2]
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / (digest[2:] + ".enc")
            if not target.exists():
                temp = folder / (digest[2:] + "." + os.urandom(8).hex() + ".tmp")
                temp.write_bytes(ciphertext)
                os.replace(temp, target)
                created_file = True
            if budget_request_id is not None:
                self.resource_budgets.settle_auxiliary(request_id=budget_request_id,
                    actor_id=actor_id, actual_units=len(plaintext))
                budget_settled = True
            now = datetime.now(timezone.utc)
            expires = (now + timedelta(days=retention_days)).isoformat(timespec="seconds").replace("+00:00", "Z")
            relative = target.relative_to(self.root).as_posix()
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("""INSERT INTO protected_artifacts
                    (digest,relative_path,department,data_class,allowed_agents_json,created_at,
                     expires_at,byte_length,encryption_state,enabled,legal_hold)
                    VALUES(?,?,?,?,?,?,?,?,?,1,0)""",
                    (digest, relative, department, data_class, allowed_json,
                     now.isoformat(timespec="seconds").replace("+00:00", "Z"), expires,
                     len(plaintext), "ENCRYPTED"))
                self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="artifact-vault",
                    domain=department, event_type="artifact.encrypted.created",
                    aggregate_id=digest, correlation_id=digest,
                    payload={"data_class": data_class, "expires_at": expires,
                             "byte_length": len(plaintext), "allowed_agent_count": len(allowed_agents)})
            return {"artifact_ref": "sha256:" + digest, "artifact_hash": digest,
                    "encryption_state": "ENCRYPTED", "expires_at": expires, "idempotent": False}
        except Exception:
            if budget_request_id is not None and not budget_settled:
                self.resource_budgets.release_auxiliary(request_id=budget_request_id,
                    actor_id=actor_id, reason_code="artifact_write_failed")
            if created_file and target is not None:
                try:
                    target.unlink(missing_ok=True)
                except OSError:
                    pass
            raise

    def put_runtime(self, value: dict[str, Any], *, actor_id: str,
                    department: str, agent_id: str, data_class: str = "PUBLIC") -> tuple[str, str]:
        result = self.put(value, actor_id=actor_id, department=department,
                          allowed_agents=[agent_id], data_class=data_class)
        return result["artifact_ref"], result["artifact_hash"]

    def get_owner(self, artifact_ref: str, *, owner_id: str | None = None,
                  owner_token: str | None = None, owner_sessions: Any = None,
                  _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        """Read a private Owner artifact only under a live Owner-authenticated transaction."""
        if owner_id != self.owner_id:
            raise ArtifactAccessDenied("Explicit canonical Owner identity required for artifact access")
        if not isinstance(artifact_ref, str) or not artifact_ref.startswith("sha256:"):
            raise ArtifactAccessDenied("Invalid artifact reference")
        digest = artifact_ref[7:]
        authority = owner_sessions if owner_sessions is not None else self.owner_sessions
        if _connection is not None:
            if _connection.row_factory is None:
                _connection.row_factory = sqlite3.Row
            identity = self._verify_owner_read_session(owner_token, authority, _connection)
            row = _connection.execute(
                "SELECT department FROM protected_artifacts WHERE digest=? AND enabled=1",
                (digest,)).fetchone()
            if row is None:
                raise ArtifactAccessDenied("Artifact is unavailable")
            return self._get_authorized(artifact_ref=artifact_ref, agent_id=self.owner_id,
                department=row[0], max_data_class="RESTRICTED", owner_id=self.owner_id,
                _owner_identity=identity, _connection=_connection)
        if authority is None or Path(getattr(authority, "database", "")).resolve() != Path(self.database).resolve():
            raise ArtifactAccessDenied("An attached Owner transaction is required for external Owner authority")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = self._verify_owner_read_session(owner_token, authority, db)
            row = db.execute(
                "SELECT department FROM protected_artifacts WHERE digest=? AND enabled=1",
                (digest,)).fetchone()
            if row is None:
                raise ArtifactAccessDenied("Artifact is unavailable")
            return self._get_authorized(artifact_ref=artifact_ref, agent_id=self.owner_id,
                department=row["department"], max_data_class="RESTRICTED", owner_id=self.owner_id,
                _owner_identity=identity, _connection=db)

    def _get_authorized(self, *, artifact_ref: str, agent_id: str, department: str,
            max_data_class: str = "INTERNAL", owner_id: str | None = None,
            review_grant_id: str | None = None, learner_id: str | None = None,
            review_case_id: str | None = None, _owner_identity: Any = None,
            _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        if not self.protection_ready:
            raise RuntimeError("Encrypted artifact reads are disabled: no approved encryption provider is configured")
        if max_data_class not in _CLASSES or not isinstance(artifact_ref, str) or not artifact_ref.startswith("sha256:"):
            raise ArtifactAccessDenied("Invalid artifact reference or data-class ceiling")
        digest = artifact_ref[7:]
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ArtifactAccessDenied("Invalid artifact reference")
        if _connection is not None:
            if not _connection.in_transaction:
                raise RuntimeError("Caller-owned artifact reads require an active transaction")
            row = _connection.execute(
                "SELECT * FROM protected_artifacts WHERE digest=? AND enabled=1",
                (digest,)).fetchone()
        else:
            with closing(sqlite3.connect(self.database)) as db, db:
                db.row_factory = sqlite3.Row
                row = db.execute("SELECT * FROM protected_artifacts WHERE digest=? AND enabled=1",
                                 (digest,)).fetchone()
        if row is None or row["expires_at"] <= utc_now():
            raise ArtifactAccessDenied("Artifact is unavailable or expired")
        owner_access = (getattr(_owner_identity, "owner_id", None) == self.owner_id
                        and agent_id == self.owner_id)
        review_access=False
        if review_grant_id is not None:
            def read_grant(db):
                grant=db.execute("""SELECT digest,learner_id,assessor_id,department,review_case_id,
                    data_class,expires_at FROM artifact_review_grants WHERE grant_id=?""",
                    (review_grant_id,)).fetchone()
                latest=db.execute("""SELECT event_type FROM artifact_review_grant_events
                    WHERE grant_id=? ORDER BY event_id DESC LIMIT 1""",(review_grant_id,)).fetchone()
                return grant,latest
            if _connection is not None:
                grant,latest=read_grant(_connection)
            else:
                with closing(sqlite3.connect(self.database)) as db, db:
                    grant,latest=read_grant(db)
            review_access=bool(grant and latest and latest[0]=="GRANTED"
                and grant[0]==digest and grant[1]==learner_id and grant[2]==agent_id
                and grant[3]==department and grant[4]==review_case_id
                and grant[5]==row["data_class"] and grant[6]>utc_now())
        if (row["department"] != department or
                (not owner_access and agent_id not in json.loads(row["allowed_agents_json"]) and not review_access)
                or _CLASSES[row["data_class"]] > _CLASSES[max_data_class]):
            raise ArtifactAccessDenied("Artifact ACL or data-class policy denied access")
        ciphertext = (self.root / row["relative_path"]).read_bytes()
        plaintext = self.encryption_provider.decrypt(ciphertext)
        if not isinstance(plaintext, bytes) or not hashlib.sha256(plaintext).hexdigest() == digest:
            raise RuntimeError("Artifact integrity verification failed")
        payload={"data_class":row["data_class"],"byte_length":row["byte_length"],
            "review_grant_id":review_grant_id,"review_case_id":review_case_id}
        audit_error=None
        if _connection is not None:
            # Join the caller's write transaction. Opening a second IMMEDIATE
            # transaction here deadlocks when a parent operation already owns
            # the SQLite writer lock; the caller will roll back on audit failure.
            try:
                self.ledger.append_in_transaction(_connection,actor_id=agent_id,actor_version="artifact-vault",
                    domain=department,event_type="artifact.encrypted.read",aggregate_id=digest,
                    correlation_id=digest,payload=payload)
            except Exception as exc:
                audit_error=exc
        else:
            with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                try:
                    self.ledger.append_in_transaction(db,actor_id=agent_id,actor_version="artifact-vault",
                        domain=department,event_type="artifact.encrypted.read",aggregate_id=digest,
                        correlation_id=digest,payload=payload)
                except Exception as exc:
                    db.execute("""INSERT INTO artifact_audit_outbox
                        (outbox_id,actor_id,actor_version,domain,event_type,aggregate_id,
                         correlation_id,payload_json,status,created_at,reconciled_at,last_error)
                        VALUES(?,?,? ,?,'artifact.encrypted.read',?,?,?,'PENDING',?,NULL,?)""",
                        (uuid.uuid4().hex,agent_id,"artifact-vault",department,digest,digest,
                         canonical_json(payload),utc_now(),str(exc)[:500]))
                    audit_error=exc
        # A read is fail-closed when its audit append fails. A caller-owned
        # transaction rolls back its work; standalone reads retain an outbox item.
        if audit_error is not None:
            raise ArtifactAccessDenied("Artifact read audit unavailable; read denied") from audit_error
        return json.loads(plaintext.decode("utf-8"))

    def reconcile_audit_outbox(self, *, owner_token: str, limit: int = 100) -> dict[str, int]:
        if self.owner_sessions is None:
            raise ArtifactAccessDenied("Trusted Owner session authority is required")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be between 1 and 500")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity=self.owner_sessions.verify(owner_token,_connection=db)
            if getattr(identity,"owner_id",None)!=self.owner_id:
                raise ArtifactAccessDenied("Constitutional Owner session required")
            rows=db.execute("""SELECT outbox_id,actor_id,actor_version,domain,event_type,
                aggregate_id,correlation_id,payload_json FROM artifact_audit_outbox
                WHERE status='PENDING' ORDER BY created_at,outbox_id LIMIT ?""",(limit,)).fetchall()
            for item in rows:
                self.ledger.append_in_transaction(db,actor_id=item["actor_id"],
                    actor_version=item["actor_version"],domain=item["domain"],
                    event_type=item["event_type"],aggregate_id=item["aggregate_id"],
                    correlation_id=item["correlation_id"],payload=json.loads(item["payload_json"]))
                db.execute("""UPDATE artifact_audit_outbox SET status='RECONCILED',
                    reconciled_at=?,last_error=NULL WHERE outbox_id=? AND status='PENDING'""",
                    (utc_now(),item["outbox_id"]))
            pending=db.execute("SELECT COUNT(*) FROM artifact_audit_outbox WHERE status='PENDING'").fetchone()[0]
        return {"reconciled":len(rows),"pending":pending}

    def reconcile_orphan_files(self, *, owner_token: str, min_age_seconds: int = 3600,
                               limit: int = 100) -> dict[str, int]:
        """Discover and remove only stale, unreferenced content-addressed ciphertext files.

        Discovery and deletion are separately journaled. A crash after unlink is
        recoverable because DISCOVERED rows are finalized on the next Owner pass.
        Symlinks, temporary files, malformed names and recently modified files are
        deliberately excluded.
        """
        if self.owner_sessions is None:
            raise ArtifactAccessDenied("Trusted Owner session authority is required")
        if isinstance(min_age_seconds, bool) or not isinstance(min_age_seconds, int) or min_age_seconds < 0:
            raise ValueError("min_age_seconds must be a non-negative integer")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        root = self.root.resolve()
        now_epoch = time.time()
        discovered = 0
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = self.owner_sessions.verify(owner_token, _connection=db)
            if getattr(identity, "owner_id", None) != self.owner_id:
                raise ArtifactAccessDenied("Constitutional Owner session required")
            # Disabled, non-held rows are retention tombstones: their files may
            # remain after a crash or filesystem deletion failure and are eligible
            # for the same conservative orphan cleanup after the age threshold.
            referenced = {row[0] for row in db.execute(
                "SELECT relative_path FROM protected_artifacts WHERE enabled=1 OR legal_hold=1")}
            known = {row[0] for row in db.execute(
                "SELECT relative_path FROM artifact_file_recovery WHERE status='DISCOVERED'")}
            candidates = []
            for folder, dirs, files in os.walk(root, followlinks=False):
                dirs[:] = [name for name in dirs if not (Path(folder) / name).is_symlink()]
                for name in files:
                    path = Path(folder) / name
                    if path.is_symlink() or not name.endswith(".enc"):
                        continue
                    relative = path.relative_to(root).as_posix()
                    parts = relative.split("/")
                    if (len(parts) != 2 or len(parts[0]) != 2
                            or len(name) != 66 or not name.endswith(".enc")
                            or any(ch not in "0123456789abcdef" for ch in parts[0] + name[:-4])):
                        continue
                    if relative in referenced or relative in known:
                        continue
                    try:
                        stat = path.lstat()
                    except FileNotFoundError:
                        continue
                    if not path.is_file() or now_epoch - stat.st_mtime < min_age_seconds:
                        continue
                    candidates.append((relative, stat.st_size, stat.st_mtime_ns))
            candidates.sort()
            for relative, size, mtime_ns in candidates[:limit]:
                recovery_id = hashlib.sha256(relative.encode("utf-8")).hexdigest()
                db.execute("""INSERT INTO artifact_file_recovery
                    (recovery_id,relative_path,observed_size,observed_mtime_ns,status,created_at,deleted_at)
                    VALUES(?,?,?,?,'DISCOVERED',?,NULL)
                    ON CONFLICT(relative_path) DO UPDATE SET
                        observed_size=excluded.observed_size,
                        observed_mtime_ns=excluded.observed_mtime_ns,
                        status='DISCOVERED',created_at=excluded.created_at,deleted_at=NULL
                    WHERE artifact_file_recovery.status='DELETED'""",
                    (recovery_id, relative, size, mtime_ns, utc_now()))
                if db.execute("SELECT changes()").fetchone()[0]:
                    self.ledger.append_in_transaction(db, actor_id=self.owner_id,
                        actor_version="owner-session", domain="artifact-vault",
                        event_type="artifact.file.orphan_discovered", aggregate_id=recovery_id,
                        correlation_id=recovery_id,
                        payload={"relative_path": relative, "byte_length": size})
                    discovered += 1
        deleted = 0
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = self.owner_sessions.verify(owner_token, _connection=db)
            if getattr(identity, "owner_id", None) != self.owner_id:
                raise ArtifactAccessDenied("Constitutional Owner session required")
            pending = db.execute("""SELECT * FROM artifact_file_recovery
                WHERE status='DISCOVERED' ORDER BY created_at,recovery_id LIMIT ?""",
                (limit,)).fetchall()
        for item in pending:
            relative = item["relative_path"]
            parts = relative.split("/")
            if (len(parts) != 2 or len(parts[0]) != 2 or len(parts[1]) != 66
                    or any(ch not in "0123456789abcdef" for ch in parts[0] + parts[1][:-4])
                    or not parts[1].endswith(".enc")):
                continue
            target = root / relative
            try:
                resolved_parent = target.parent.resolve()
                if resolved_parent != root / parts[0] or target.parent.is_symlink():
                    continue
                stat = target.lstat()
                if target.is_symlink() or not target.is_file():
                    continue
                if stat.st_size != item["observed_size"] or stat.st_mtime_ns != item["observed_mtime_ns"]:
                    continue
            except FileNotFoundError:
                stat = None
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.row_factory = sqlite3.Row
                db.execute("BEGIN IMMEDIATE")
                identity = self.owner_sessions.verify(owner_token, _connection=db)
                if getattr(identity, "owner_id", None) != self.owner_id:
                    raise ArtifactAccessDenied("Constitutional Owner session required")
                if db.execute("""SELECT 1 FROM protected_artifacts
                    WHERE relative_path=? AND (enabled=1 OR legal_hold=1)""",
                    (relative,)).fetchone():
                    continue
                current = db.execute("""SELECT status,observed_size,observed_mtime_ns
                    FROM artifact_file_recovery WHERE recovery_id=?""",
                    (item["recovery_id"],)).fetchone()
                if current is None or current["status"] != "DISCOVERED":
                    continue
                if stat is not None:
                    try:
                        latest = target.lstat()
                        if (target.is_symlink() or latest.st_size != current["observed_size"]
                                or latest.st_mtime_ns != current["observed_mtime_ns"]):
                            continue
                        target.unlink()
                    except FileNotFoundError:
                        pass
                db.execute("""UPDATE artifact_file_recovery SET status='DELETED',deleted_at=?
                    WHERE recovery_id=? AND status='DISCOVERED'""",
                    (utc_now(), item["recovery_id"]))
                self.ledger.append_in_transaction(db, actor_id=self.owner_id,
                    actor_version="owner-session", domain="artifact-vault",
                    event_type="artifact.file.orphan_deleted", aggregate_id=item["recovery_id"],
                    correlation_id=item["recovery_id"],
                    payload={"relative_path": relative, "file_was_present": stat is not None})
                deleted += 1
        with closing(sqlite3.connect(self.database)) as db, db:
            remaining = db.execute("SELECT COUNT(*) FROM artifact_file_recovery WHERE status='DISCOVERED'").fetchone()[0]
        return {"discovered": discovered, "deleted": deleted, "pending": remaining}

    def grant_review_access(self, *, owner_token: str, artifact_ref: str,
                            learner_id: str, assessor_id: str, department: str,
                            review_case_id: str, reason_ref: str) -> dict[str, Any]:
        """Grant one assessor temporary access to one learner artifact for one review case."""
        if self.owner_sessions is None or self.runtime_sessions is None:
            raise ArtifactAccessDenied("Trusted Owner and runtime session authorities are required")
        identity = self.owner_sessions.verify(owner_token)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise ArtifactAccessDenied("Constitutional Owner session required")
        for value, field, limit in ((learner_id,"learner_id",128),(assessor_id,"assessor_id",128),
                                    (department,"department",128),(review_case_id,"review_case_id",128),
                                    (reason_ref,"reason_ref",512)):
            if not isinstance(value,str) or not value.strip() or len(value)>limit:
                raise ValueError(f"{field} must be a bounded non-empty string")
        if not isinstance(artifact_ref,str) or not artifact_ref.startswith("sha256:"):
            raise ValueError("A content-addressed artifact reference is required")
        digest=artifact_ref[7:]
        if len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("Invalid artifact digest")
        principal=self.runtime_sessions.get_principal(assessor_id)
        if (department not in principal.departments
                or not ({"academy-assessor","review","audit"} & set(principal.skills))):
            raise ArtifactAccessDenied("Assessor must be an enabled, department-scoped Academy reviewer")
        now=datetime.now(timezone.utc)
        grant_id="arg-"+secrets.token_hex(16)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            identity=self.owner_sessions.verify(owner_token,_connection=db)
            if getattr(identity,"owner_id",None)!=self.owner_id:
                raise ArtifactAccessDenied("Constitutional Owner session required")
            row=db.execute("""SELECT department,data_class,allowed_agents_json,expires_at,enabled,encryption_state
                FROM protected_artifacts WHERE digest=?""",(digest,)).fetchone()
            if (row is None or row[0]!=department or row[4]!=1 or row[5]!="ENCRYPTED"
                    or _CLASSES.get(row[1],99)>_CLASSES["INTERNAL"]
                    or learner_id not in json.loads(row[2])):
                raise ArtifactAccessDenied("Artifact is not an enabled encrypted learner artifact in this department")
            try:artifact_expiry=datetime.fromisoformat(row[3].replace("Z","+00:00"))
            except Exception as exc:raise ArtifactAccessDenied("Artifact expiry is invalid") from exc
            if artifact_expiry<=now:raise ArtifactAccessDenied("Artifact is expired")
            expires=min(artifact_expiry,now+timedelta(days=7))
            expires_at=expires.isoformat(timespec="seconds")
            existing=db.execute("""SELECT g.grant_id,g.expires_at,e.event_type
                FROM artifact_review_grants g JOIN artifact_review_grant_events e
                  ON e.event_id=(SELECT MAX(e2.event_id) FROM artifact_review_grant_events e2
                    WHERE e2.grant_id=g.grant_id)
                WHERE g.digest=? AND g.learner_id=? AND g.assessor_id=? AND g.department=?
                  AND g.review_case_id=? ORDER BY g.rowid DESC LIMIT 1""",
                (digest,learner_id,assessor_id,department,review_case_id)).fetchone()
            if existing and existing[2]=="GRANTED" and existing[1]>now.isoformat(timespec="seconds"):
                raise ArtifactAccessDenied("An active grant already exists for this exact review")
            created=now.isoformat(timespec="seconds")
            db.execute("""INSERT INTO artifact_review_grants
                (grant_id,digest,learner_id,assessor_id,department,review_case_id,data_class,
                 expires_at,granted_by,granted_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (grant_id,digest,learner_id,assessor_id,department,review_case_id,row[1],
                 expires_at,self.owner_id,created))
            db.execute("""INSERT INTO artifact_review_grant_events
                (grant_id,event_type,actor_id,reason_ref,created_at) VALUES(?,'GRANTED',?,?,?)""",
                (grant_id,self.owner_id,reason_ref,created))
            self.ledger.append_in_transaction(db,actor_id=self.owner_id,actor_version="owner-session",
                domain=department,event_type="artifact.review_access.granted",aggregate_id=digest,
                correlation_id=grant_id,payload={"grant_id":grant_id,"learner_id":learner_id,
                    "assessor_id":assessor_id,"review_case_id":review_case_id,
                    "data_class":row[1],"expires_at":expires_at})
        return {"grant_id":grant_id,"artifact_ref":artifact_ref,"learner_id":learner_id,
                "assessor_id":assessor_id,"department":department,"review_case_id":review_case_id,
                "expires_at":expires_at,"status":"GRANTED","read_only":True}

    def revoke_review_access(self, *, owner_token: str, grant_id: str, reason_ref: str) -> dict[str, Any]:
        if self.owner_sessions is None:
            raise ArtifactAccessDenied("Trusted Owner session authority is required")
        identity=self.owner_sessions.verify(owner_token)
        if getattr(identity,"owner_id",None)!=self.owner_id:
            raise ArtifactAccessDenied("Constitutional Owner session required")
        if not isinstance(grant_id,str) or not grant_id.startswith("arg-") or len(grant_id)>64:
            raise ValueError("Invalid review grant identifier")
        if not isinstance(reason_ref,str) or not reason_ref.strip() or len(reason_ref)>512:
            raise ValueError("A bounded revocation reason is required")
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            identity=self.owner_sessions.verify(owner_token,_connection=db)
            if getattr(identity,"owner_id",None)!=self.owner_id:
                raise ArtifactAccessDenied("Constitutional Owner session required")
            row=db.execute("SELECT digest,department FROM artifact_review_grants WHERE grant_id=?",
                (grant_id,)).fetchone()
            if row is None:raise KeyError(grant_id)
            latest=db.execute("""SELECT event_type FROM artifact_review_grant_events
                WHERE grant_id=? ORDER BY event_id DESC LIMIT 1""",(grant_id,)).fetchone()
            if latest is None or latest[0]!="GRANTED":
                raise ArtifactAccessDenied("Review grant is not active")
            db.execute("""INSERT INTO artifact_review_grant_events
                (grant_id,event_type,actor_id,reason_ref,created_at) VALUES(?,'REVOKED',?,?,?)""",
                (grant_id,self.owner_id,reason_ref,now))
            self.ledger.append_in_transaction(db,actor_id=self.owner_id,actor_version="owner-session",
                domain=row[1],event_type="artifact.review_access.revoked",aggregate_id=row[0],
                correlation_id=grant_id,payload={"grant_id":grant_id,"reason_ref":reason_ref})
        return {"grant_id":grant_id,"status":"REVOKED","read_only":True}

    def get_for_review(self, *, artifact_ref: str, assessor_id: str, department: str,
                       learner_id: str, review_case_id: str,
                       assessor_token: str | None = None,
                       owner_token: str | None = None) -> dict[str, Any]:
        """Read a delegated review artifact under one live authority/grant transaction.

        An assessor must present their live runtime session. Owner-driven certificate
        revalidation may instead present the canonical Owner session. The grant,
        artifact ACL and read-audit event are checked/appended on the same connection.
        """
        if not all(isinstance(x,str) and x.strip() for x in
                   (artifact_ref,assessor_id,department,learner_id,review_case_id)):
            raise ArtifactAccessDenied("Review access identity is incomplete")
        if (assessor_token is None) == (owner_token is None):
            raise ArtifactAccessDenied("Exactly one live assessor or Owner session is required")
        if self.runtime_sessions is None:
            raise ArtifactAccessDenied("Trusted runtime session authority is required")
        if Path(self.runtime_sessions.database).resolve() != Path(self.database).resolve():
            raise ArtifactAccessDenied("Runtime session authority must use the vault's canonical database")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            if assessor_token is not None:
                try:
                    _,principal=self.runtime_sessions.verify(assessor_token,_connection=db)
                except PermissionError as exc:
                    raise ArtifactAccessDenied("Live assessor runtime session is invalid or revoked") from exc
                if principal.agent_id != assessor_id:
                    raise ArtifactAccessDenied("Live assessor session does not match the requested reviewer")
            else:
                if self.owner_sessions is None:
                    raise ArtifactAccessDenied("Trusted Owner session authority is required")
                if Path(self.owner_sessions.database).resolve() != Path(self.database).resolve():
                    raise ArtifactAccessDenied("Owner session authority must use the vault's canonical database")
                identity=self.owner_sessions.verify(owner_token,_connection=db)
                if getattr(identity,"owner_id",None)!=self.owner_id:
                    raise ArtifactAccessDenied("Constitutional Owner session required")
                principal=self.runtime_sessions.get_principal(assessor_id)
            if (department not in principal.departments
                    or not ({"academy-assessor","review","audit"} & set(principal.skills))):
                raise ArtifactAccessDenied("Assessor is no longer an enabled, qualified reviewer")
            digest=artifact_ref[7:] if artifact_ref.startswith("sha256:") else ""
            rows=db.execute("""SELECT g.grant_id,g.expires_at,e.event_type
                FROM artifact_review_grants g JOIN artifact_review_grant_events e
                  ON e.event_id=(SELECT MAX(e2.event_id) FROM artifact_review_grant_events e2
                    WHERE e2.grant_id=g.grant_id)
                WHERE g.digest=? AND g.assessor_id=? AND g.learner_id=? AND g.department=?
                  AND g.review_case_id=? ORDER BY g.rowid DESC""",
                (digest,assessor_id,learner_id,department,review_case_id)).fetchall()
            # Only the newest grant governs this exact scope; revocation never falls
            # back to an older grant. BEGIN IMMEDIATE prevents a concurrent revoke
            # from committing between this decision and the encrypted artifact read.
            grant=rows[0] if rows else None
            if grant is None or grant[2]!="GRANTED" or grant[1]<=utc_now():
                raise ArtifactAccessDenied("No active Owner-authorized grant exists for this exact review")
            return self._get_authorized(artifact_ref=artifact_ref,agent_id=assessor_id,
                department=department,max_data_class="INTERNAL",
                review_grant_id=grant[0],learner_id=learner_id,
                review_case_id=review_case_id,_connection=db)

    def get(self, artifact_ref: str, agent_id: str | None = None,
            department: str | None = None, max_data_class: str = "INTERNAL",
            owner_id: str | None = None, owner_token: str | None = None,
            owner_sessions: Any = None, agent_token: str | None = None,
            _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        """ACL-checked Agent read, or authenticated Owner read when no Agent is supplied.

        Supplying agent_token binds live runtime authorization, ACL lookup, plaintext
        read and audit append to one caller-owned or vault-owned transaction.
        """
        if agent_id is None and department is None:
            return self.get_owner(artifact_ref, owner_id=owner_id, owner_token=owner_token,
                owner_sessions=owner_sessions, _connection=_connection)
        if not agent_id or not department:
            raise ArtifactAccessDenied("Agent and department must be supplied together")
        if agent_token is None:
            if self.runtime_sessions is not None:
                raise ArtifactAccessDenied("A live runtime session is required for Agent artifact reads")
            return self._get_authorized(artifact_ref=artifact_ref, agent_id=agent_id,
                department=department, max_data_class=max_data_class, owner_id=owner_id,
                _connection=_connection)
        if self.runtime_sessions is None:
            raise ArtifactAccessDenied("Trusted runtime session authority is required for authenticated Agent reads")
        if Path(self.runtime_sessions.database).resolve() != Path(self.database).resolve():
            raise ArtifactAccessDenied("Runtime session authority must use the vault's canonical database")

        def read_with_connection(db):
            if not db.in_transaction:
                raise RuntimeError("Authenticated Agent artifact reads require an active transaction")
            try:
                _,principal=self.runtime_sessions.verify(agent_token,_connection=db)
            except PermissionError as exc:
                raise ArtifactAccessDenied("Live Agent runtime session is invalid or revoked") from exc
            if principal.agent_id!=agent_id or department not in principal.departments:
                raise ArtifactAccessDenied("Live Agent session does not match the requested artifact identity")
            return self._get_authorized(artifact_ref=artifact_ref,agent_id=agent_id,
                department=department,max_data_class=max_data_class,owner_id=owner_id,
                _connection=db)

        if _connection is not None:
            return read_with_connection(_connection)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            return read_with_connection(db)

    def retention_preview(self, *, owner_token: str,
                          now: datetime | None = None, limit: int = 500) -> dict:
        """Owner-authenticated dry run; legal holds are excluded and nothing is changed."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 5000:
            raise ValueError("Artifact retention preview limit must be between 1 and 5000")
        moment = now or datetime.now(timezone.utc)
        if moment.tzinfo is None:
            raise ValueError("Retention preview time must be timezone-aware")
        cutoff = moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            self._verify_owner_admin_session(owner_token, db)
            eligible = db.execute("""SELECT COUNT(*) FROM protected_artifacts
                WHERE enabled=1 AND legal_hold=0 AND julianday(expires_at)<=julianday(?)""",
                (cutoff,)).fetchone()[0]
            held = db.execute("""SELECT COUNT(*) FROM protected_artifacts
                WHERE enabled=1 AND legal_hold=1 AND julianday(expires_at)<=julianday(?)""",
                (cutoff,)).fetchone()[0]
        return {"artifacts_eligible": eligible, "artifacts_in_next_batch": min(eligible, limit),
                "legal_hold_artifacts_excluded": held, "batch_limit": limit,
                "read_only": True, "deletion_performed": False}

    def retention_sweep(self, *, owner_token: str, now: datetime | None = None) -> int:
        """Disable expired artifacts under Owner authority; recheck before deleting ciphertext."""
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("Retention time must be timezone-aware")
        cutoff = now.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        expired_paths = []
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = self._verify_owner_admin_session(owner_token, db)
            rows = db.execute("""SELECT * FROM protected_artifacts
                WHERE enabled=1 AND legal_hold=0 AND julianday(expires_at)<=julianday(?)""",
                (cutoff,)).fetchall()
            for row in rows:
                changed = db.execute("UPDATE protected_artifacts SET enabled=0 WHERE digest=? AND enabled=1 AND legal_hold=0",
                                     (row["digest"],)).rowcount
                if changed != 1:
                    raise RuntimeError("Artifact retention state changed during its transaction")
                self.ledger.append_in_transaction(db, actor_id=identity.owner_id, actor_version="owner-session",
                    domain=row["department"], event_type="artifact.retention.expired",
                    aggregate_id=row["digest"], correlation_id=row["digest"],
                    payload={"expires_at": row["expires_at"], "encryption_state": row["encryption_state"]})
                expired_paths.append(self.root / row["relative_path"])
        # The metadata/audit decision is already committed. Revalidate on a second
        # write transaction before irreversible filesystem deletion. If revocation
        # wins between phases, ciphertext remains inaccessible and orphan cleanup
        # can remove it later under a fresh Owner session.
        if expired_paths:
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                self._verify_owner_admin_session(owner_token, db)
                for path in expired_paths:
                    try:
                        if path.exists() and not path.is_symlink() and path.is_file():
                            path.unlink()
                    except OSError:
                        continue
        return len(expired_paths)

    def set_legal_hold(self, *, owner_token: str, artifact_ref: str,
                       held: bool, reason_code: str) -> dict[str, Any]:
        if not isinstance(held, bool):
            raise ValueError("held must be a boolean")
        if not isinstance(artifact_ref, str) or not artifact_ref.startswith("sha256:"):
            raise ValueError("A content-addressed artifact reference is required")
        digest = artifact_ref[7:]
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ValueError("Artifact reference must contain a SHA-256 digest")
        if not isinstance(reason_code, str) or not reason_code.replace("_", "").replace("-", "").isalnum() or len(reason_code) > 64:
            raise ValueError("A sanitized legal-hold reason code is required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            identity = self._verify_owner_admin_session(owner_token, db)
            row = db.execute("SELECT department,legal_hold FROM protected_artifacts WHERE digest=? AND enabled=1",
                             (digest,)).fetchone()
            if row is None:
                raise KeyError(artifact_ref)
            if bool(row[1]) == held:
                return {"artifact_ref": artifact_ref, "legal_hold": held, "idempotent": True}
            db.execute("UPDATE protected_artifacts SET legal_hold=? WHERE digest=? AND enabled=1",
                       (int(held), digest))
            self.ledger.append_in_transaction(db, actor_id=identity.owner_id, actor_version="owner-session",
                domain=row[0], event_type="artifact.legal_hold.changed",
                aggregate_id=digest, correlation_id=digest,
                payload={"legal_hold": held, "reason_code": reason_code})
        return {"artifact_ref": artifact_ref, "legal_hold": held, "idempotent": False}

    def backup(self, *, owner_token: str, destination: str | Path) -> dict[str, Any]:
        """Copy enabled ciphertext only while a live Owner session is transaction-fenced."""
        if not self.protection_ready:
            raise RuntimeError("Artifact backup is disabled until encryption is configured")
        destination = Path(destination)
        if destination.is_symlink():
            raise ValueError("Backup destination must not be a symlink")
        created_paths: list[Path] = []
        try:
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.row_factory = sqlite3.Row
                db.execute("BEGIN IMMEDIATE")
                identity = self._verify_owner_admin_session(owner_token, db)
                destination.mkdir(parents=True, exist_ok=True)
                if any(destination.iterdir()):
                    raise ValueError("Backup destination must be empty")
                rows = db.execute("SELECT * FROM protected_artifacts WHERE enabled=1 ORDER BY digest").fetchall()
                manifest_rows = []
                for row in rows:
                    source = _artifact_file_path(self.root, row["relative_path"], row["digest"])
                    if not source.is_file() or source.is_symlink():
                        raise FileNotFoundError("Enabled artifact ciphertext is missing or unsafe")
                    payload = source.read_bytes()
                    cipher_hash = hashlib.sha256(payload).hexdigest()
                    target = _artifact_file_path(destination, row["relative_path"], row["digest"],
                                                 create_parent=True)
                    temp = target.with_name(target.name + "." + uuid.uuid4().hex + ".tmp")
                    try:
                        shutil.copy2(source, temp)
                        if hashlib.sha256(temp.read_bytes()).hexdigest() != cipher_hash:
                            raise RuntimeError("Backup ciphertext failed integrity verification")
                        os.replace(temp, target)
                        created_paths.append(target)
                    finally:
                        temp.unlink(missing_ok=True)
                    manifest_rows.append({"digest": row["digest"], "relative_path": row["relative_path"],
                        "ciphertext_sha256": cipher_hash, "department": row["department"],
                        "data_class": row["data_class"], "allowed_agents_json": row["allowed_agents_json"],
                        "created_at": row["created_at"], "expires_at": row["expires_at"],
                        "byte_length": row["byte_length"], "encryption_state": row["encryption_state"],
                        "legal_hold": bool(row["legal_hold"])})
                manifest = {"format": "WI-ENCRYPTED-ARTIFACT-BACKUP-V1", "created_at": utc_now(),
                            "artifacts": manifest_rows}
                encoded = canonical_json(manifest).encode("utf-8")
                manifest_path = destination / "manifest.json"
                if manifest_path.is_symlink() or (manifest_path.exists() and not manifest_path.is_file()):
                    raise ValueError("Backup manifest path must be a regular non-symlink file")
                manifest_temp = destination / ("manifest.json." + uuid.uuid4().hex + ".tmp")
                try:
                    manifest_temp.write_bytes(encoded)
                    os.replace(manifest_temp, manifest_path)
                    created_paths.append(manifest_path)
                finally:
                    manifest_temp.unlink(missing_ok=True)
                manifest_sha = hashlib.sha256(encoded).hexdigest()
                self.ledger.append_in_transaction(db, actor_id=identity.owner_id, actor_version="owner-session",
                    domain="artifact-vault", event_type="artifact.backup.created",
                    aggregate_id=manifest_sha, correlation_id=manifest_sha,
                    payload={"manifest_sha256": manifest_sha, "artifact_count": len(manifest_rows)})
            return {"manifest_sha256": manifest_sha, "artifact_count": len(manifest_rows),
                    "destination": str(destination)}
        except Exception:
            for path in reversed(created_paths):
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise

    def restore_backup(self, *, owner_token: str, source: str | Path) -> dict[str, Any]:
        """Restore verified ciphertext and metadata only under a live Owner transaction."""
        if not self.protection_ready:
            raise RuntimeError("Artifact restore is disabled until encryption is configured")
        source = Path(source)
        restored = 0
        temp_paths: list[Path] = []
        try:
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                identity = self._verify_owner_admin_session(owner_token, db)
                verified = self.verify_backup(source)
                manifest = json.loads((source / "manifest.json").read_text("utf-8"))
                for item in manifest["artifacts"]:
                    digest = item["digest"]
                    src = _artifact_file_path(source, item["relative_path"], digest)
                    target = _artifact_file_path(self.root, item["relative_path"], digest,
                                                 create_parent=True)
                    if not src.is_file() or src.is_symlink():
                        raise FileNotFoundError("Backup artifact ciphertext is missing or unsafe")
                    if not target.exists():
                        temp = target.with_name(target.name + "." + uuid.uuid4().hex + ".tmp")
                        temp_paths.append(temp)
                        shutil.copy2(src, temp)
                        if hashlib.sha256(temp.read_bytes()).hexdigest() != item["ciphertext_sha256"]:
                            raise RuntimeError("Copied restore ciphertext failed integrity verification")
                        os.replace(temp, target)
                        temp_paths.remove(temp)
                    elif target.is_symlink() or hashlib.sha256(target.read_bytes()).hexdigest() != item["ciphertext_sha256"]:
                        raise RuntimeError("Existing vault ciphertext conflicts with verified backup")
                    db.execute("""INSERT INTO protected_artifacts
                        (digest,relative_path,department,data_class,allowed_agents_json,created_at,
                         expires_at,byte_length,encryption_state,enabled,legal_hold)
                        VALUES(?,?,?,?,?,?,?,?,?,1,?)
                        ON CONFLICT(digest) DO UPDATE SET enabled=1,legal_hold=excluded.legal_hold""",
                        (item["digest"], item["relative_path"], item["department"], item["data_class"],
                         item["allowed_agents_json"], item["created_at"], item["expires_at"],
                         item["byte_length"], item["encryption_state"], int(bool(item.get("legal_hold", False)))))
                    self.ledger.append_in_transaction(db, actor_id=identity.owner_id, actor_version="owner-session",
                        domain=item["department"], event_type="artifact.backup.restored",
                        aggregate_id=item["digest"], correlation_id=item["digest"],
                        payload={"backup_manifest_sha256": verified["manifest_sha256"],
                                 "ciphertext_sha256": item["ciphertext_sha256"]})
                    restored += 1
            return {"restored": restored, "manifest_sha256": verified["manifest_sha256"]}
        except Exception:
            # Final ciphertext paths created before a failed metadata/audit commit
            # remain encrypted and unreferenced; the Owner-only orphan reconciler
            # discovers and removes them after its age gate.
            raise
        finally:
            for path in temp_paths:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass

    def verify_backup(self, source: str | Path) -> dict[str, Any]:
        source = Path(source)
        manifest_path = source / "manifest.json"
        manifest = json.loads(manifest_path.read_text("utf-8"))
        if manifest.get("format") != "WI-ENCRYPTED-ARTIFACT-BACKUP-V1":
            raise ValueError("Unsupported artifact backup format")
        artifacts = manifest.get("artifacts")
        if not isinstance(artifacts, list):
            raise ValueError("Backup manifest artifacts must be a list")
        verified = 0
        seen_digests = set()
        for item in artifacts:
            if not isinstance(item, dict):
                raise ValueError("Backup artifact entry must be an object")
            digest = item.get("digest")
            if digest in seen_digests:
                raise ValueError("Backup manifest contains duplicate artifact digests")
            seen_digests.add(digest)
            path = _artifact_file_path(source, item.get("relative_path"), digest)
            if not path.is_file():
                raise FileNotFoundError("Backup artifact ciphertext is missing")
            if hashlib.sha256(path.read_bytes()).hexdigest() != item.get("ciphertext_sha256"):
                raise RuntimeError("Artifact backup ciphertext integrity failure")
            verified += 1
        return {"valid": True, "artifact_count": verified,
                "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest()}
