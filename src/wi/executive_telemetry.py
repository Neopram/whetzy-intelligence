"""Read-only executive telemetry projections with explicit provenance and freshness."""
from __future__ import annotations
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from .ledger import EventLedger
from contextlib import closing

class ExecutiveTelemetry:
    """Build bounded, source-labelled projections; never polls or mutates services."""
    FRESHNESS_SECONDS = 60
    def __init__(self, database: str, *, ledger: EventLedger,
                 owner_sessions: Any, runtime_host: dict | None = None,
                 owner_id: str = "FGT"):
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if owner_id != "FGT":
            raise ValueError("Executive telemetry must be bound to constitutional Owner FGT")
        self.database = str(Path(database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("Executive telemetry and EventLedger must share one database")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("Executive telemetry and OwnerSessionAuthority must share one database")
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.runtime_host = runtime_host or {}
        self.owner_id = owner_id

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None) -> str:
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if identity.owner_id != self.owner_id:
            raise PermissionError("Authenticated session is not constitutional Owner FGT")
        return identity.owner_id

    @staticmethod
    def _stamp(value: datetime) -> str:
        return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

    def _value(self, *, source: str, value: Any, status: str,
               observed_at: str, detail: str | None = None) -> dict:
        observed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        expires = self._stamp(observed + timedelta(seconds=self.FRESHNESS_SECONDS))
        result = {"source": source, "value": value, "status": status,
                  "observed_at": observed_at, "expires_at": expires,
                  "freshness_seconds": self.FRESHNESS_SECONDS}
        if detail:
            result["detail"] = detail
        return result

    def _unavailable(self, source: str, now: str, reason: str) -> dict:
        return self._value(source=source, value=None, status="UNAVAILABLE",
                           observed_at=now, detail=reason)

    def snapshot(self, *, owner_token: str) -> dict:
        now_dt = datetime.now(timezone.utc)
        now = self._stamp(now_dt)
        telemetry = {}

        # Owner identity, ledger verification and core SQLite projections share one
        # read transaction so revocation cannot race the protected database snapshot.
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            owner = self._owner(owner_token, _connection=db)
            chain_valid, first_bad = self.ledger.verify_chain_in_transaction(db)
            events = self.ledger.list_events_in_transaction(db, limit=1, latest=True)
            event_count = db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0]
            telemetry["ledger"] = self._value(
                source="EventLedger.verify_chain+ledger_events",
                value={"chain_valid": chain_valid, "event_count": event_count,
                       "latest_event_at": events[0].timestamp_utc if events else None,
                       "first_bad_event_id": first_bad},
                status="VERIFIED" if chain_valid else "STALE", observed_at=now,
                detail="Hash-chain integrity is tamper-evident, not immutable against a database administrator."
            )
            try:
                total = db.execute("SELECT COUNT(*) FROM missions").fetchone()[0]
                rows = db.execute("SELECT status,COUNT(*) FROM missions GROUP BY status").fetchall()
                telemetry["missions"] = self._value(
                    source="SQLite.missions", value={"total": total, "by_status": {r[0]: r[1] for r in rows}},
                    status="VERIFIED", observed_at=now)
            except sqlite3.OperationalError:
                telemetry["missions"] = self._value(
                    source="SQLite.missions", value=None, status="MISSING", observed_at=now,
                    detail="Canonical missions table is not present in this database.")

        lifecycle = self.runtime_host.get("lifecycle")
        if lifecycle is None:
            telemetry["runtime"] = self._unavailable("runtime_host.lifecycle", now, "Runtime lifecycle is not attached.")
        else:
            try:
                telemetry["runtime"] = self._value(source="RuntimeHostLifecycle.status",
                    value=lifecycle.status(), status="VERIFIED", observed_at=now)
            except Exception:
                telemetry["runtime"] = self._unavailable("RuntimeHostLifecycle.status", now, "Lifecycle status read failed.")

        workers = self.runtime_host.get("worker_supervisor")
        if workers is None:
            telemetry["workers"] = self._unavailable("runtime_host.worker_supervisor", now, "No worker supervisor is attached.")
        else:
            try:
                telemetry["workers"] = self._value(source="WorkerSupervisor.status",
                    value=workers.status(), status="VERIFIED", observed_at=now)
            except Exception:
                telemetry["workers"] = self._unavailable("WorkerSupervisor.status", now, "Worker status read failed.")

        schedules = self.runtime_host.get("schedule_registry")
        if schedules is None:
            telemetry["scheduler"] = self._unavailable("runtime_host.schedule_registry", now, "Schedule registry is not attached.")
        else:
            try:
                telemetry["scheduler"] = self._value(source="ScheduleRegistry.metrics",
                    value=schedules.metrics_authenticated(owner_sessions=self.owner_sessions,
                        owner_session=owner_token,now=now_dt), status="VERIFIED", observed_at=now)
            except Exception:
                telemetry["scheduler"] = self._unavailable("ScheduleRegistry.metrics", now, "Scheduler metrics read failed.")

        budgets = self.runtime_host.get("resource_budgets")
        if budgets is None:
            telemetry["resource_budgets"] = self._unavailable("runtime_host.resource_budgets", now, "Resource budget ledger is not attached.")
        else:
            try:
                telemetry["resource_budgets"] = self._value(source="ResourceBudgetLedger.summary",
                    value=budgets.summary_authenticated(owner_sessions=self.owner_sessions,
                        owner_session=owner_token), status="VERIFIED", observed_at=now)
            except Exception:
                telemetry["resource_budgets"] = self._unavailable("ResourceBudgetLedger.summary", now, "Resource budget summary read failed.")

        telemetry["provider_adapters"] = self._value(
            source="runtime_host.provider_execution_ready+model_adapters",
            value={"configured_ready": self.runtime_host.get("provider_execution_ready"),
                   "adapter_ids": self.runtime_host.get("model_adapters")},
            status="VERIFIED" if "provider_execution_ready" in self.runtime_host else "UNAVAILABLE",
            observed_at=now,
            detail="Configuration/readiness evidence only; this is not a live provider health probe."
        )
        telemetry["security_findings"] = self._unavailable(
            "security_findings_registry", now, "No canonical security-findings projection is attached.")
        telemetry["business_finance"] = self._unavailable(
            "business_finance_registry", now, "No reconciled business/finance telemetry adapter is attached.")

        return {"principal_id": "JARVIS", "owner_id": owner, "observed_at": now,
                "freshness_seconds": self.FRESHNESS_SECONDS, "read_only": True,
                "polling_performed": False, "external_calls_performed": False,
                "sources": telemetry}
