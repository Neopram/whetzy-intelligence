"""Owner-gated two-phase runtime signing-key rollover coordinator.

No secret manager or process manager is configured by default. The coordinator never
generates, logs, stores or transmits key material itself; it delegates staging and
activation to injected adapters and records only opaque version references.
"""
from __future__ import annotations
from contextlib import closing

import json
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
        self.database = str(Path(database).resolve())
        for component_name, component in (("OwnerSessionAuthority", owner_sessions),
                ("SessionAuthority", runtime_sessions)):
            component_database = getattr(component, "database", None)
            if component_database is None or Path(component_database).resolve() != Path(self.database):
                raise ValueError(
                    f"RuntimeKeyRotationCoordinator and {component_name} must share one SQLite database")
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        self.secret_manager = secret_manager
        self.process_manager = process_manager
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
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
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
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
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                changed = db.execute("""UPDATE runtime_key_rotation_operations
                    SET status='STAGE_OUTCOME_UNCERTAIN',completed_at=?
                    WHERE operation_id=? AND status='STAGING'""",
                    (utc_now(), operation_id)).rowcount
                if changed == 1:
                    self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                        domain="security", event_type="runtime.key_rotation.stage_outcome_uncertain",
                        aggregate_id=operation_id, correlation_id=operation_id,
                        payload={"error_type": type(exc).__name__, "secret_material_logged": False,
                            "automatic_retry": False})
            raise

        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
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
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE runtime_key_rotation_operations
                SET status='ACTIVATING' WHERE operation_id=? AND status='STAGED'""",
                (operation_id,)).rowcount
            if changed != 1:
                raise RuntimeKeyRotationUnavailable("Activation claim changed; Owner reconciliation required")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.activation_started",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": version, "automatic_replay": False})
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
                "ACTIVATION_FAILED_ROLLED_BACK" if activated else "ACTIVATION_OUTCOME_UNCERTAIN")
            failure_event = ("runtime.key_rotation.rollback_failed" if rollback_failed else
                "runtime.key_rotation.activation_failed" if activated else
                "runtime.key_rotation.activation_outcome_uncertain")
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                changed = db.execute("""UPDATE runtime_key_rotation_operations
                    SET status=?,completed_at=?
                    WHERE operation_id=? AND status='ACTIVATING'""",
                    (failure_status, utc_now(), operation_id)).rowcount
                if changed == 1:
                    self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                        domain="security", event_type=failure_event,
                        aggregate_id=operation_id, correlation_id=operation_id,
                        payload={"secret_version": version, "error_type": type(exc).__name__,
                            "rollback_attempted": activated, "rollback_succeeded": activated and not rollback_failed,
                            "manual_intervention_required": rollback_failed})
            raise
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE runtime_key_rotation_operations SET status='KEY_ROTATED',
                completed_at=?,revoked_session_count=? WHERE operation_id=? AND status='ACTIVATING'""",
                (utc_now(), revoked, operation_id)).rowcount
            if changed != 1:
                raise RuntimeKeyRotationUnavailable(
                    "Key rotation state changed unexpectedly after activation; manual reconciliation required")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.completed",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": version, "revoked_session_count": revoked,
                         "all_previous_sessions_revoked": True})
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE runtime_key_rotation_operations
                SET status='RESTARTING' WHERE operation_id=? AND status='KEY_ROTATED'""",
                (operation_id,)).rowcount
            if changed != 1:
                raise RuntimeKeyRotationUnavailable("Restart claim changed; Owner reconciliation required")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.restart_started",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": version, "automatic_replay": False})
        restart_error = False
        try:
            raw_restart = self.process_manager.request_restart(reason_code="runtime_signing_key_rotated",
                                                               timeout_seconds=timeout_seconds)
            if not isinstance(raw_restart, dict) or not isinstance(raw_restart.get("accepted"), bool):
                raise RuntimeError("Process manager returned an invalid restart result")
            restart = {"accepted": raw_restart["accepted"],
                       "manager": str(raw_restart.get("manager", "unknown"))[:64]}
        except Exception as exc:
            restart_error = True
            restart = {"accepted": None, "manager": "adapter_error",
                       "error_type": type(exc).__name__}
        final_status = ("RESTART_OUTCOME_UNCERTAIN" if restart_error else
            "RESTART_REQUESTED" if restart["accepted"] else "RESTART_PENDING")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE runtime_key_rotation_operations SET status=?,
                restart_result_json=? WHERE operation_id=? AND status='RESTARTING'""",
                (final_status, json.dumps(restart, sort_keys=True), operation_id)).rowcount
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




    def reconcile_interrupted_activation(self, *, owner_session: str, operation_id: str,
                                          observed_outcome: str,
                                          evidence_refs: list[str]) -> dict[str, Any]:
        """Record external activation evidence; never infer or replay a partial rotation."""
        if observed_outcome not in {"ACTIVATED", "NOT_ACTIVATED", "UNKNOWN"}:
            raise ValueError("observed_outcome must be ACTIVATED, NOT_ACTIVATED or UNKNOWN")
        if (not isinstance(evidence_refs, list) or not evidence_refs or len(evidence_refs) > 32
                or any(not isinstance(ref, str) or not ref.strip() or len(ref) > 1024
                    or any(ord(ch) < 32 for ch in ref) for ref in evidence_refs)
                or len(set(evidence_refs)) != len(evidence_refs)):
            raise ValueError("One to 32 unique reconciliation evidence references are required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = self.owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Canonical Owner identity required")
            row = db.execute("""SELECT secret_version,status,restart_result_json
                FROM runtime_key_rotation_operations WHERE operation_id=?""", (operation_id,)).fetchone()
            if row is None:
                raise KeyError(operation_id)
            terminal = {"ACTIVATION_CONFIRMED_ACTIVE_REQUIRES_RECOVERY",
                "ACTIVATION_CONFIRMED_INACTIVE_REQUIRES_RECOVERY", "ACTIVATION_OUTCOME_UNCERTAIN"}
            if row["status"] in terminal:
                prior = json.loads(row["restart_result_json"] or "{}")
                if prior.get("activation_reconciled_outcome") is not None:
                    same = (prior.get("activation_reconciled_outcome") == observed_outcome
                        and prior.get("evidence_refs") == evidence_refs)
                    if same:
                        return {"operation_id": operation_id, "status": row["status"],
                            "observed_outcome": observed_outcome, "automatic_retry": False,
                            "idempotent_replay": True}
                    raise ValueError("Activation reconciliation is immutable; evidence differs")
                if row["status"] != "ACTIVATION_OUTCOME_UNCERTAIN":
                    raise ValueError("Activation outcome already reconciled")
            if row["status"] not in {"ACTIVATING", "ACTIVATION_OUTCOME_UNCERTAIN"}:
                raise ValueError("Only an interrupted or uncertain activation can be reconciled")
            status = {"ACTIVATED": "ACTIVATION_CONFIRMED_ACTIVE_REQUIRES_RECOVERY",
                "NOT_ACTIVATED": "ACTIVATION_CONFIRMED_INACTIVE_REQUIRES_RECOVERY",
                "UNKNOWN": "ACTIVATION_OUTCOME_UNCERTAIN"}[observed_outcome]
            result = {"activation_reconciled_outcome": observed_outcome,
                "evidence_refs": evidence_refs, "automatic_retry": False,
                "runtime_key_sync_confirmed": False}
            changed = db.execute("""UPDATE runtime_key_rotation_operations
                SET status=?,restart_result_json=?,completed_at=?
                WHERE operation_id=? AND status=?""",
                (status, json.dumps(result, sort_keys=True), utc_now(), operation_id,
                 row["status"])).rowcount
            if changed != 1:
                raise RuntimeError("Activation state changed during Owner reconciliation")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.activation_reconciled",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": row["secret_version"],
                    "observed_outcome": observed_outcome, "evidence_refs": evidence_refs,
                    "resulting_status": status, "automatic_retry": False,
                    "runtime_key_sync_confirmed": False})
        return {"operation_id": operation_id, "status": status,
            "observed_outcome": observed_outcome, "automatic_retry": False,
            "idempotent_replay": False}


    def reconcile_interrupted_stage(self, *, owner_session: str, operation_id: str,
                                    observed_outcome: str, evidence_refs: list[str],
                                    secret_version: str | None = None) -> dict[str, Any]:
        """Owner-reconcile uncertain external secret staging without activating/replaying it."""
        if observed_outcome not in {"FOUND", "NOT_FOUND", "UNKNOWN"}:
            raise ValueError("observed_outcome must be FOUND, NOT_FOUND or UNKNOWN")
        if (not isinstance(evidence_refs, list) or not evidence_refs or len(evidence_refs) > 32
                or any(not isinstance(ref, str) or not ref.strip() or len(ref) > 1024
                    or any(ord(ch) < 32 for ch in ref) for ref in evidence_refs)
                or len(set(evidence_refs)) != len(evidence_refs)):
            raise ValueError("One to 32 unique reconciliation evidence references are required")
        if observed_outcome == "FOUND":
            if (not isinstance(secret_version, str) or not secret_version.strip()
                    or len(secret_version) > 256 or any(ord(ch) < 32 for ch in secret_version)):
                raise ValueError("FOUND requires the opaque staged secret version")
        elif secret_version is not None:
            raise ValueError("secret_version is only accepted when the staged secret is FOUND")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = self.owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Canonical Owner identity required")
            row = db.execute("""SELECT secret_version,status,restart_result_json
                FROM runtime_key_rotation_operations WHERE operation_id=?""", (operation_id,)).fetchone()
            if row is None:
                raise KeyError(operation_id)
            terminal = {"STAGE_FAILED", "STAGE_OUTCOME_UNCERTAIN", "STAGED_SECRET_RECOVERY_REQUIRED"}
            if row["status"] in terminal:
                prior = json.loads(row["restart_result_json"] or "{}")
                if prior.get("stage_reconciled_outcome") is not None:
                    same = (prior.get("stage_reconciled_outcome") == observed_outcome
                        and prior.get("evidence_refs") == evidence_refs
                        and prior.get("secret_version") == secret_version)
                    if same:
                        return {"operation_id": operation_id, "status": row["status"],
                            "observed_outcome": observed_outcome, "automatic_retry": False,
                            "idempotent_replay": True}
                    raise ValueError("Stage reconciliation is immutable; existing outcome or evidence differs")
                if row["status"] != "STAGE_OUTCOME_UNCERTAIN":
                    raise ValueError("Stage outcome already reconciled")
            if row["status"] not in {"STAGING", "STAGE_OUTCOME_UNCERTAIN"}:
                raise ValueError("Only an interrupted or uncertain STAGING operation can be reconciled")
            status = {"FOUND": "STAGED_SECRET_RECOVERY_REQUIRED",
                "NOT_FOUND": "STAGE_FAILED", "UNKNOWN": "STAGE_OUTCOME_UNCERTAIN"}[observed_outcome]
            result = {"stage_reconciled_outcome": observed_outcome, "secret_version": secret_version,
                "evidence_refs": evidence_refs, "automatic_retry": False,
                "activation_performed": False}
            changed = db.execute("""UPDATE runtime_key_rotation_operations
                SET status=?,secret_version=?,restart_result_json=?,completed_at=?
                WHERE operation_id=? AND status=?""",
                (status, secret_version if secret_version is not None else "PENDING",
                 json.dumps(result, sort_keys=True), utc_now(), operation_id, row["status"])).rowcount
            if changed != 1:
                raise RuntimeError("Stage state changed during Owner reconciliation")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.stage_reconciled",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"observed_outcome": observed_outcome, "secret_version": secret_version,
                    "evidence_refs": evidence_refs, "resulting_status": status,
                    "automatic_retry": False, "activation_performed": False})
        return {"operation_id": operation_id, "status": status,
            "observed_outcome": observed_outcome, "automatic_retry": False,
            "idempotent_replay": False}


    def reconcile_interrupted_restart(self, *, owner_session: str, operation_id: str,
                                       observed_outcome: str,
                                       evidence_refs: list[str]) -> dict[str, Any]:
        """Owner-reconcile a restart call interrupted after claim; never replay uncertainty."""
        if observed_outcome not in {"ACCEPTED", "NOT_ACCEPTED", "UNKNOWN"}:
            raise ValueError("observed_outcome must be ACCEPTED, NOT_ACCEPTED or UNKNOWN")
        if (not isinstance(evidence_refs, list) or not evidence_refs
                or len(evidence_refs) > 32
                or any(not isinstance(ref, str) or not ref.strip() or len(ref) > 1024
                       or any(ord(ch) < 32 for ch in ref) for ref in evidence_refs)
                or len(set(evidence_refs)) != len(evidence_refs)):
            raise ValueError("One to 32 unique reconciliation evidence references are required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = self.owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Canonical Owner identity required")
            row = db.execute("""SELECT secret_version,status,restart_result_json
                FROM runtime_key_rotation_operations WHERE operation_id=?""",
                (operation_id,)).fetchone()
            if row is None:
                raise KeyError(operation_id)
            if row["status"] in {"RESTART_REQUESTED", "RESTART_PENDING", "RESTART_OUTCOME_UNCERTAIN"}:
                prior = json.loads(row["restart_result_json"] or "{}")
                if prior.get("reconciled_outcome") is not None:
                    same = (prior.get("reconciled_outcome") == observed_outcome
                        and prior.get("evidence_refs") == evidence_refs)
                    if same:
                        return {"operation_id": operation_id, "status": row["status"],
                            "observed_outcome": observed_outcome, "evidence_refs": evidence_refs,
                            "automatic_retry": False, "idempotent_replay": True}
                    raise ValueError("Restart reconciliation is immutable; existing outcome or evidence differs")
                if row["status"] != "RESTART_OUTCOME_UNCERTAIN":
                    raise ValueError("Only an interrupted or uncertain restart can be reconciled")
            if row["status"] not in {"RESTARTING", "RESTART_OUTCOME_UNCERTAIN"}:
                raise ValueError("Only an interrupted or uncertain restart can be reconciled")
            status = {"ACCEPTED": "RESTART_REQUESTED",
                      "NOT_ACCEPTED": "RESTART_PENDING",
                      "UNKNOWN": "RESTART_OUTCOME_UNCERTAIN"}[observed_outcome]
            result = {"accepted": (True if observed_outcome == "ACCEPTED" else
                    False if observed_outcome == "NOT_ACCEPTED" else None),
                "manager": "owner_reconciled", "reconciled_outcome": observed_outcome,
                "evidence_refs": evidence_refs, "automatic_retry": False}
            changed = db.execute("""UPDATE runtime_key_rotation_operations
                SET status=?,restart_result_json=?
                WHERE operation_id=? AND status=?""",
                (status, json.dumps(result, sort_keys=True), operation_id, row["status"])).rowcount
            if changed != 1:
                raise RuntimeError("Interrupted restart state changed during Owner reconciliation")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.restart_reconciled",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": row["secret_version"],
                    "observed_outcome": observed_outcome, "evidence_refs": evidence_refs,
                    "resulting_status": status, "automatic_retry": False})
        return {"operation_id": operation_id, "status": status,
            "observed_outcome": observed_outcome, "evidence_refs": evidence_refs,
            "automatic_retry": False, "idempotent_replay": False}

    def retry_pending_restart(self, *, owner_session: str, operation_id: str,
                              timeout_seconds: int = 120) -> dict[str, Any]:
        if not self.configured:
            raise RuntimeKeyRotationUnavailable("Approved secret and process manager adapters are required")
        if isinstance(timeout_seconds, bool) or not 10 <= timeout_seconds <= 600:
            raise ValueError("timeout_seconds must be between 10 and 600")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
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
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.restart_retry_started",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": version, "automatic_replay": False,
                    "retry_authorized_by_owner": True})
        restart_error = False
        try:
            raw = self.process_manager.request_restart(reason_code="runtime_signing_key_rotated",
                                                       timeout_seconds=timeout_seconds)
            if not isinstance(raw, dict) or not isinstance(raw.get("accepted"), bool):
                raise RuntimeError("Invalid process manager response")
            result = {"accepted": raw["accepted"],
                      "manager": str(raw.get("manager", "unknown"))[:64]}
        except Exception as exc:
            restart_error = True
            result = {"accepted": None, "manager": "adapter_error",
                      "error_type": type(exc).__name__}
        status = ("RESTART_OUTCOME_UNCERTAIN" if restart_error else
            "RESTART_REQUESTED" if result["accepted"] else "RESTART_PENDING")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE runtime_key_rotation_operations SET status=?,restart_result_json=?
                WHERE operation_id=? AND status='RESTARTING'""",
                (status, json.dumps(result, sort_keys=True), operation_id)).rowcount
            if changed != 1:
                raise RuntimeKeyRotationUnavailable("Restart retry outcome could not be committed; reconcile manually")
            self.ledger.append_in_transaction(db, actor_id=self.owner_id, actor_version="owner",
                domain="security", event_type="runtime.key_rotation.restart_retry",
                aggregate_id=operation_id, correlation_id=operation_id,
                payload={"secret_version": version, "restart_accepted": result["accepted"],
                         "manager": result["manager"]})
        return {"operation_id": operation_id, "secret_version": version,
                "status": status, "restart": result}
