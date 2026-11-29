"""Owner-gated two-phase runtime signing-key rollover coordinator.

No secret manager or process manager is configured by default. The coordinator never
generates, logs, stores or transmits key material itself; it delegates staging and
activation to injected adapters and records only opaque version references.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Protocol, Any

from .ledger import EventLedger, utc_now


class SecretManagerAdapter(Protocol):
    def stage_rotation(self) -> tuple[str, bytes]: ...
    def activate_version(self, version: str) -> None: ...
    def rollback_activation(self, version: str) -> None: ...


class ProcessManagerAdapter(Protocol):
    def request_restart(self, *, reason_code: str, timeout_seconds: int) -> dict[str, Any]: ...


class RuntimeKeyRotationUnavailable(RuntimeError):
    pass


class RuntimeKeyRotationCoordinator:
    def __init__(self, database: str | Path, ledger: EventLedger, *,
                 owner_sessions, runtime_sessions, owner_id: str,
                 secret_manager: SecretManagerAdapter | None = None,
                 process_manager: ProcessManagerAdapter | None = None):
        if Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Key rotation coordinator and ledger must share one database")
        if not owner_id or not owner_id.strip():
            raise ValueError("Canonical Owner identity is required")
        self.database = str(database)
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        self.secret_manager = secret_manager
        self.process_manager = process_manager
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_key_rotation_operations (
                operation_id TEXT PRIMARY KEY, secret_version TEXT NOT NULL,
                status TEXT NOT NULL, created_at TEXT NOT NULL, completed_at TEXT,
                revoked_session_count INTEGER, restart_result_json TEXT)""")
            required = {"operation_id","secret_version","status","created_at","completed_at",
                "revoked_session_count","restart_result_json"}
            actual = {row[1] for row in db.execute("PRAGMA table_info(runtime_key_rotation_operations)")}
            missing = required - actual
            if missing:
                raise RuntimeError("Legacy runtime_key_rotation_operations schema is missing required columns: "
                    + ", ".join(sorted(missing)))

    @property
    def configured(self) -> bool:
        return (self.owner_sessions is not None and self.secret_manager is not None
                and self.process_manager is not None
                and callable(getattr(self.secret_manager, "stage_rotation", None))
                and callable(getattr(self.secret_manager, "activate_version", None))
                and callable(getattr(self.secret_manager, "rollback_activation", None))
                and callable(getattr(self.process_manager, "request_restart", None)))

    def rotate(self, *, owner_session: str, operation_id: str,
               timeout_seconds: int = 120) -> dict[str, Any]:
        if not self.configured:
            raise RuntimeKeyRotationUnavailable(
                "Signing-key rollover requires an approved secret manager and process manager adapter")
        if (not isinstance(operation_id, str) or not operation_id.strip()
                or len(operation_id) > 128
                or any(ord(ch) < 33 or ord(ch) > 126 for ch in operation_id)):
            raise ValueError("A bounded printable rotation operation ID is required")
        if isinstance(timeout_seconds, bool) or not 10 <= timeout_seconds <= 600:
            raise ValueError("timeout_seconds must be between 10 and 600")

        # Claim the operation ID before invoking the external secret manager. This
        # makes duplicate/concurrent requests fail closed without staging orphan keys.
        try:
            with sqlite3.connect(self.database, timeout=10) as db:
                db.execute("BEGIN IMMEDIATE")
                identity = self.owner_sessions.verify(owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Canonical Owner identity required for signing-key rollover")
                db.execute("""INSERT INTO runtime_key_rotation_operations
                    (operation_id,secret_version,status,created_at,completed_at,
                     revoked_session_count,restart_result_json)
                    VALUES(?,'PENDING','STAGING',?,NULL,NULL,NULL)""",
                    (operation_id, utc_now()))
                self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                    domain="security", event_type="runtime.key_rotation.requested",
                    aggregate_id=operation_id, correlation_id=operation_id,
                    payload={"operation_claimed": True, "secret_material_logged": False})
        except sqlite3.IntegrityError as exc:
            raise ValueError("Rotation operation IDs are single-use; inspect the recorded operation") from exc

        try:
            version, new_secret = self.secret_manager.stage_rotation()
            if (not isinstance(version, str) or not version.strip() or len(version) > 256
                    or not isinstance(new_secret, bytes) or len(new_secret) < 32):
                raise RuntimeKeyRotationUnavailable(
                    "Secret manager returned an invalid staged key version")
        except Exception as exc:
            with sqlite3.connect(self.database, timeout=10) as db:
                db.execute("BEGIN IMMEDIATE")
                changed = db.execute("""UPDATE runtime_key_rotation_operations
                    SET status='STAGE_FAILED',completed_at=?
                    WHERE operation_id=? AND status='STAGING'""",
                    (utc_now(), operation_id)).rowcount
                if changed == 1:
                    self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                        domain="security", event_type="runtime.key_rotation.stage_failed",
                        aggregate_id=operation_id, correlation_id=operation_id,
                        payload={"error_type": type(exc).__name__, "secret_material_logged": False})
            raise

        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE runtime_key_rotation_operations
                SET secret_version=?,status='STAGED'
                WHERE operation_id=? AND status='STAGING'""",
                (version, operation_id)).rowcount
            if changed != 1:
                raise RuntimeKeyRotationUnavailable(
                    "Rotation staging claim changed unexpectedly; manual reconciliation required")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.staged",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": version, "secret_material_logged": False})
        activated = False
        try:
            self.secret_manager.activate_version(version)
            activated = True
            revoked = self.runtime_sessions.rotate_secret(new_secret)
        except Exception as exc:
            rollback_failed = False
            if activated:
                try:
                    self.secret_manager.rollback_activation(version)
                except Exception:
                    rollback_failed = True
            failure_status = ("OWNER_INTERVENTION_REQUIRED" if rollback_failed else
                "ACTIVATION_FAILED_ROLLED_BACK" if activated else "ACTIVATION_FAILED")
            failure_event = ("runtime.key_rotation.rollback_failed" if rollback_failed else
                "runtime.key_rotation.activation_failed")
            with sqlite3.connect(self.database, timeout=10) as db:
                db.execute("BEGIN IMMEDIATE")
                changed = db.execute("""UPDATE runtime_key_rotation_operations
                    SET status=?,completed_at=?
                    WHERE operation_id=? AND status='STAGED'""",
                    (failure_status, utc_now(), operation_id)).rowcount
                if changed == 1:
                    self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                        domain="security", event_type=failure_event,
                        aggregate_id=operation_id, correlation_id=operation_id,
                        payload={"secret_version": version, "error_type": type(exc).__name__,
                            "rollback_attempted": activated, "rollback_succeeded": activated and not rollback_failed,
                            "manual_intervention_required": rollback_failed})
            raise
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE runtime_key_rotation_operations SET status='KEY_ROTATED',
                completed_at=?,revoked_session_count=? WHERE operation_id=? AND status='STAGED'""",
                (utc_now(), revoked, operation_id)).rowcount
            if changed != 1:
                raise RuntimeKeyRotationUnavailable(
                    "Key rotation state changed unexpectedly after activation; manual reconciliation required")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.completed",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": version, "revoked_session_count": revoked,
                         "all_previous_sessions_revoked": True})
        try:
            raw_restart = self.process_manager.request_restart(reason_code="runtime_signing_key_rotated",
                                                               timeout_seconds=timeout_seconds)
            if not isinstance(raw_restart, dict):
                raise RuntimeError("Process manager returned an invalid restart result")
            restart = {"accepted": raw_restart.get("accepted") is True,
                       "manager": str(raw_restart.get("manager", "unknown"))[:64]}
        except Exception:
            restart = {"accepted": False, "manager": "adapter_error"}
        final_status = "RESTART_REQUESTED" if restart["accepted"] else "RESTART_PENDING"
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE runtime_key_rotation_operations SET status=?,
                restart_result_json=? WHERE operation_id=? AND status='KEY_ROTATED'""",
                (final_status, __import__("json").dumps(restart, sort_keys=True), operation_id)).rowcount
            if changed != 1:
                raise RuntimeKeyRotationUnavailable(
                    "Restart result could not be committed; owner reconciliation required")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.restart_result",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": version, "restart_accepted": restart["accepted"],
                         "manager": restart["manager"]})
        return {"operation_id": operation_id, "secret_version": version,
                "status": final_status, "revoked_session_count": revoked,
                "restart": restart, "secret_material_logged": False}

    def retry_pending_restart(self, *, owner_session: str, operation_id: str,
                              timeout_seconds: int = 120) -> dict[str, Any]:
        if not self.configured:
            raise RuntimeKeyRotationUnavailable("Approved secret and process manager adapters are required")
        if isinstance(timeout_seconds, bool) or not 10 <= timeout_seconds <= 600:
            raise ValueError("timeout_seconds must be between 10 and 600")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = self.owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Canonical Owner identity required")
            row = db.execute("SELECT secret_version,status FROM runtime_key_rotation_operations WHERE operation_id=?",
                             (operation_id,)).fetchone()
            if row is None:
                raise KeyError(operation_id)
            if row["status"] == "RESTART_REQUESTED":
                return {"operation_id": operation_id, "secret_version": row["secret_version"],
                        "status": "RESTART_REQUESTED",
                        "restart": {"accepted": True, "manager": "previously_accepted"}}
            if row["status"] not in {"KEY_ROTATED", "RESTART_PENDING"}:
                raise ValueError("Only a key-rotated operation with no accepted restart can be retried")
            changed = db.execute("""UPDATE runtime_key_rotation_operations SET status='RESTARTING'
                WHERE operation_id=? AND status=?""", (operation_id, row["status"])).rowcount
            if changed != 1:
                raise ValueError("Restart retry was claimed concurrently")
            version = row["secret_version"]
        try:
            raw = self.process_manager.request_restart(reason_code="runtime_signing_key_rotated",
                                                       timeout_seconds=timeout_seconds)
            if not isinstance(raw, dict):
                raise RuntimeError("Invalid process manager response")
            result = {"accepted": raw.get("accepted") is True,
                      "manager": str(raw.get("manager", "unknown"))[:64]}
        except Exception:
            result = {"accepted": False, "manager": "adapter_error"}
        status = "RESTART_REQUESTED" if result["accepted"] else "RESTART_PENDING"
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""UPDATE runtime_key_rotation_operations SET status=?,restart_result_json=?
                WHERE operation_id=? AND status='RESTARTING'""",
                (status, __import__("json").dumps(result, sort_keys=True), operation_id))
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.restart_retry",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": version, "restart_accepted": result["accepted"],
                         "manager": result["manager"]})
        return {"operation_id": operation_id, "secret_version": version,
                "status": status, "restart": result}
