"""Explicitly activated runtime operations loop for watchdog, schedules and retention.

Construction is dormant. A trusted service runner must start a READY host's
operations supervisor. No provider, agent or external side effect is activated
by importing this module or building the runtime host.
"""
from __future__ import annotations
from contextlib import closing

import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from .ledger import utc_now


class RuntimeOperationsError(RuntimeError):
    pass


class RuntimeOperationsSupervisor:
    def __init__(self, *, database, ledger, lifecycle, watchdog, schedule_poller,
                 mailbox, artifact_vault, context_registry=None, owner_id: str = "FGT",
                 owner_sessions=None, owner_session_issuer=None,
                 watchdog_interval_seconds: int = 30,
                 retention_interval_seconds: int = 86400):
        if not 5 <= watchdog_interval_seconds <= 3600:
            raise ValueError("watchdog interval must be between 5 and 3600 seconds")
        if not 3600 <= retention_interval_seconds <= 31 * 86400:
            raise ValueError("retention interval must be between one hour and 31 days")
        if owner_id != "FGT":
            raise ValueError("Runtime operations require canonical Owner identity FGT")
        self.database = str(database)
        self.ledger = ledger
        self.lifecycle = lifecycle
        self.watchdog = watchdog
        self.schedule_poller = schedule_poller
        self.mailbox = mailbox
        self.artifact_vault = artifact_vault
        self.context_registry = context_registry
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required for runtime retention")
        if getattr(owner_sessions, "owner_id", None) != owner_id:
            raise ValueError("Runtime retention Owner authority does not match canonical Owner")
        if Path(getattr(owner_sessions, "database", "")).resolve() != Path(self.database).resolve():
            raise ValueError("Runtime retention Owner authority must use the canonical runtime database")
        if not callable(owner_session_issuer):
            raise ValueError("Trusted Owner session issuer is required for scheduled retention")
        issuer_owner = getattr(owner_session_issuer, "__self__", None)
        issuer_name = getattr(owner_session_issuer, "__name__", None)
        if issuer_owner is not owner_sessions or issuer_name != "issue":
            raise ValueError("Runtime retention issuer must be the configured OwnerSessionAuthority.issue method")
        self.owner_sessions = owner_sessions
        self.owner_session_issuer = owner_session_issuer
        self.owner_id = owner_id
        self.watchdog_interval_seconds = watchdog_interval_seconds
        self.retention_interval_seconds = retention_interval_seconds
        self._stop = threading.Event()
        self._thread = None
        self._lock = threading.RLock()
        self._started_once = False
        self._state = "PREPARED_NOT_STARTED"
        self._last_watchdog = None
        self._last_retention = None
        self._last_error = None
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_maintenance_state (
                maintenance_id TEXT PRIMARY KEY, last_success_at TEXT,
                last_status TEXT NOT NULL, last_mailbox_erased INTEGER NOT NULL DEFAULT 0,
                last_artifacts_expired INTEGER NOT NULL DEFAULT 0,
                last_contexts_expired INTEGER NOT NULL DEFAULT 0)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(runtime_maintenance_state)")}
            if "last_contexts_expired" not in columns:
                db.execute("ALTER TABLE runtime_maintenance_state ADD COLUMN last_contexts_expired INTEGER NOT NULL DEFAULT 0")
            db.execute("""INSERT OR IGNORE INTO runtime_maintenance_state
                (maintenance_id,last_success_at,last_status)
                VALUES('daily-retention',NULL,'NEVER_RUN')""")
            required = {"maintenance_id","last_success_at","last_status",
                "last_mailbox_erased","last_artifacts_expired","last_contexts_expired"}
            actual = {row[1] for row in db.execute("PRAGMA table_info(runtime_maintenance_state)")}
            missing = required - actual
            if missing:
                raise RuntimeError("Legacy runtime_maintenance_state schema is missing required columns: "
                    + ", ".join(sorted(missing)))

    def status(self) -> dict:
        with closing(sqlite3.connect(self.database)) as db, db:
            row = db.execute("""SELECT last_success_at,last_status,
                last_mailbox_erased,last_artifacts_expired,last_contexts_expired FROM runtime_maintenance_state
                WHERE maintenance_id='daily-retention'""").fetchone()
        return {
            "state": self._state,
            "started": self._thread is not None and self._thread.is_alive(),
            "watchdog_interval_seconds": self.watchdog_interval_seconds,
            "retention_interval_seconds": self.retention_interval_seconds,
            "last_watchdog": self._last_watchdog,
            "retention": {"last_success_at": row[0], "status": row[1],
                          "mailbox_payloads_erased": row[2],
                          "artifacts_expired": row[3],
                          "contexts_expired": row[4]},
            "last_error_code": self._last_error,
            "schedule_poller": self.schedule_poller.status(),
            "external_effects_enabled": False,
        }

    def retention_preview(self, *, owner_session: str,
                          now: datetime | None = None, limit: int = 500) -> dict:
        """Read-only Owner preview; every store independently verifies the same live session."""
        if not isinstance(owner_session, str) or not owner_session:
            raise PermissionError("A live authenticated Owner session is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 5000:
            raise ValueError("Retention preview limit must be between 1 and 5000")
        moment = now or datetime.now(timezone.utc)
        if moment.tzinfo is None:
            raise ValueError("Retention preview timestamp must be timezone-aware")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            try:
                identity = self.owner_sessions.verify(owner_session, _connection=db)
            except Exception:
                raise PermissionError("Invalid, expired, revoked or unknown Owner session") from None
            if identity.owner_id != self.owner_id:
                raise PermissionError("Authenticated session is not the canonical Owner")
        if (not getattr(self.mailbox, "protection_ready", False)
                or not getattr(self.artifact_vault, "protection_ready", False)
                or (self.context_registry is not None and not getattr(self.context_registry, "protection_ready", False))):
            return {"status": "BLOCKED_PROTECTION_NOT_READY", "read_only": True,
                    "mutations_performed": False}
        mailbox = self.mailbox.retention_preview_authenticated(
            owner_sessions=self.owner_sessions, owner_session=owner_session,
            now=moment, limit=limit)
        artifacts = self.artifact_vault.retention_preview(
            owner_token=owner_session, now=moment, limit=limit)
        contexts = (self.context_registry.retention_preview_authenticated(
                        owner_sessions=self.owner_sessions, owner_session=owner_session,
                        now=moment, limit=limit)
                    if self.context_registry is not None else
                    {"contexts_eligible": 0, "contexts_in_next_batch": 0,
                     "read_only": True, "disablement_performed": False})
        return {"status": "READY", "observed_at": moment.astimezone(timezone.utc).isoformat(),
                "mailbox": mailbox, "artifacts": artifacts, "contexts": contexts,
                "read_only": True, "mutations_performed": False}

    def run_once(self, *, now: datetime | None = None) -> dict:
        moment = now or datetime.now(timezone.utc)
        if moment.tzinfo is None:
            raise ValueError("Operations timestamp must be timezone-aware")
        if self.lifecycle.status().get("state") != "READY":
            raise RuntimeOperationsError("Runtime host must be READY before operations can run")
        watchdog_result = self.watchdog.evaluate(now=moment)
        schedule_result = self.schedule_poller.status()
        retention_result = self._retention_if_due(moment)
        self._last_watchdog = moment.astimezone(timezone.utc).isoformat()
        return {"watchdog": watchdog_result, "schedule": schedule_result,
                "retention": retention_result}

    def _retention_if_due(self, now: datetime) -> dict:
        if (not getattr(self.mailbox, "protection_ready", False)
                or not getattr(self.artifact_vault, "protection_ready", False)
                or (self.context_registry is not None and not getattr(self.context_registry, "protection_ready", False))):
            return {"status": "BLOCKED_PROTECTION_NOT_READY",
                    "mailbox": "NOT_RUN", "artifacts": "NOT_RUN"}
        with closing(sqlite3.connect(self.database)) as db, db:
            row = db.execute("""SELECT last_success_at FROM runtime_maintenance_state
                WHERE maintenance_id='daily-retention'""").fetchone()
        if row and row[0]:
            last = datetime.fromisoformat(row[0].replace("Z", "+00:00"))
            if (now.astimezone(timezone.utc) - last.astimezone(timezone.utc)).total_seconds() < self.retention_interval_seconds:
                return {"status": "NOT_DUE", "mailbox": 0, "artifacts": 0}

        owner_session = self.owner_session_issuer()
        if not isinstance(owner_session, str) or not owner_session:
            raise RuntimeOperationsError("Trusted Owner session issuer returned an invalid session")
        try:
            mailbox_erased = self.mailbox.retention_sweep_authenticated(
                owner_sessions=self.owner_sessions, owner_session=owner_session, now=now)
            artifacts_expired = self.artifact_vault.retention_sweep(
                owner_token=owner_session, now=now)
            contexts_expired = (self.context_registry.retention_sweep_authenticated(
                owner_sessions=self.owner_sessions, owner_session=owner_session, now=now)
                if self.context_registry is not None else 0)
            stamp = now.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                try:
                    identity = self.owner_sessions.verify(owner_session, _connection=db)
                except Exception as exc:
                    raise RuntimeOperationsError(
                        "Owner session was revoked before retention completion could be recorded"
                    ) from exc
                if identity.owner_id != self.owner_id:
                    raise RuntimeOperationsError("Retention completion requires the canonical Owner identity")
                db.execute("""UPDATE runtime_maintenance_state SET last_success_at=?,
                    last_status='SUCCEEDED',last_mailbox_erased=?,last_artifacts_expired=?,
                    last_contexts_expired=? WHERE maintenance_id='daily-retention'""",
                    (stamp, mailbox_erased, artifacts_expired, contexts_expired))
                self.ledger.append_in_transaction(db, actor_id="WI-RETENTION",
                    actor_version="runtime-operations", domain="operations",
                    event_type="runtime.retention.sweep.completed",
                    aggregate_id="daily-retention", correlation_id="daily-retention",
                    payload={"mailbox_payloads_erased": mailbox_erased,
                             "artifacts_expired": artifacts_expired,
                             "contexts_expired": contexts_expired,
                             "interval_seconds": self.retention_interval_seconds})
            self._last_retention = stamp
            return {"status": "SUCCEEDED", "mailbox": mailbox_erased,
                    "artifacts": artifacts_expired, "contexts": contexts_expired}
        finally:
            try:
                self.owner_sessions.revoke(owner_session)
            except Exception:
                # The session is short-lived and scoped to this in-process maintenance
                # operation; a failed explicit revoke must not hide a sweep failure.
                pass

    def start(self) -> dict:
        with self._lock:
            if self._started_once or self._stop.is_set():
                raise RuntimeOperationsError("Operations supervisor instances are single-use or already stopped")
            if self.lifecycle.status().get("state") != "READY":
                raise RuntimeOperationsError("Start requires a READY runtime host")
            if self not in getattr(self.lifecycle, "managed_services", []):
                raise RuntimeOperationsError("Operations supervisor must be attached to host shutdown before start")
            self._started_once = True
            self._state = "STARTING"
            self.schedule_poller.start()
            self._thread = threading.Thread(target=self._run,
                name="wi-runtime-operations", daemon=True)
            self._thread.start()
            self._state = "RUNNING"
        return self.status()

    def _run(self) -> None:
        try:
            while not self._stop.is_set() and not self.lifecycle.shutdown_event.is_set():
                try:
                    result = self.run_once()
                    self._last_error = None
                    self._state = ("DEGRADED" if result["watchdog"].get("status") != "HEALTHY"
                                   else "RUNNING")
                except Exception as exc:
                    self._last_error = type(exc).__name__[:64]
                    self._state = "DEGRADED"
                if self._stop.wait(self.watchdog_interval_seconds):
                    break
        finally:
            self.schedule_poller.stop()
            self.schedule_poller.wait_stopped(timeout_seconds=30)
            self._state = "STOPPED"

    def stop(self) -> dict:
        self._stop.set()
        if self._thread is None:
            self.schedule_poller.stop()
            self._state = "STOPPED"
        elif self._thread.is_alive():
            self._state = "STOPPING"
        return self.status()

    def wait_stopped(self, *, timeout_seconds: float = 30.0) -> bool:
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 0 <= timeout_seconds <= 300:
            raise ValueError("timeout_seconds must be between 0 and 300")
        if self._thread is None:
            return self._state == "STOPPED"
        deadline = time.monotonic() + timeout_seconds
        self._thread.join(timeout_seconds)
        if self._thread.is_alive():
            return False
        remaining = max(0.0, deadline - time.monotonic())
        return self.schedule_poller.wait_stopped(timeout_seconds=remaining)
