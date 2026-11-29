"""Explicitly polled runtime watchdog; recommendations only, no automatic restart."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .ledger import EventLedger, utc_now


class RuntimeWatchdog:
    def __init__(self, database: str | Path, ledger: EventLedger, lifecycle,
                 *, failure_threshold: int = 3, heartbeat_max_age_seconds: int = 90):
        if Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Watchdog and ledger must share one database")
        if isinstance(failure_threshold, bool) or not 1 <= failure_threshold <= 20:
            raise ValueError("failure_threshold must be between 1 and 20")
        if isinstance(heartbeat_max_age_seconds, bool) or not 10 <= heartbeat_max_age_seconds <= 3600:
            raise ValueError("heartbeat_max_age_seconds must be between 10 and 3600")
        self.database = str(database)
        self.ledger = ledger
        self.lifecycle = lifecycle
        self.failure_threshold = failure_threshold
        self.heartbeat_max_age_seconds = heartbeat_max_age_seconds
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_watchdog_state (
                singleton_id INTEGER PRIMARY KEY CHECK(singleton_id=1),
                consecutive_failures INTEGER NOT NULL, last_status TEXT NOT NULL,
                last_observed_at TEXT NOT NULL, last_reason TEXT NOT NULL)""")
            required = new Set(["singleton_id","consecutive_failures","last_status","last_observed_at","last_reason"])
            actual = {row[1] for row in db.execute("PRAGMA table_info(runtime_watchdog_state)")}
            missing = required - actual
            if missing:
                raise RuntimeError("Legacy runtime_watchdog_state schema is missing required columns: "
                    + ", ".join(sorted(missing)))
            db.execute("""INSERT OR IGNORE INTO runtime_watchdog_state
                VALUES(1,0,'NOT_CHECKED',?, 'not_observed')""", (utc_now(),))

    def evaluate(self, *, expected_workers: bool = False,
                 latest_heartbeat_at: str | None = None,
                 now: datetime | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("Watchdog time must be timezone-aware")
        failures = []
        host = self.lifecycle.status()
        if host.get("state") != "READY":
            failures.append("host_not_ready")
        try:
            with sqlite3.connect(self.database, timeout=2) as db:
                db.execute("SELECT 1").fetchone()
        except sqlite3.Error:
            failures.append("database_unavailable")
        valid, bad_event = self.ledger.verify_chain()
        if not valid:
            return {"status":"DEGRADED","consecutive_failures":None,
                    "recommendation":"OWNER_INTERVENTION_REQUIRED",
                    "reason_codes":["ledger_integrity_failure"],
                    "automatic_restart":False,"process_termination":False,
                    "ledger_bad_event":bad_event}
        if expected_workers:
            if not latest_heartbeat_at:
                failures.append("worker_heartbeat_missing")
            else:
                try:
                    stamp = datetime.fromisoformat(latest_heartbeat_at.replace("Z", "+00:00"))
                    if stamp.tzinfo is None:
                        raise ValueError()
                    age = (now.astimezone(timezone.utc) - stamp.astimezone(timezone.utc)).total_seconds()
                    if age < 0 or age > self.heartbeat_max_age_seconds:
                        failures.append("worker_heartbeat_stale")
                except (ValueError, TypeError):
                    failures.append("worker_heartbeat_invalid")
        with sqlite3.connect(self.database, timeout=5) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT consecutive_failures,last_status FROM runtime_watchdog_state WHERE singleton_id=1").fetchone()
            count = 0 if not failures else int(prior["consecutive_failures"]) + 1
            status = "HEALTHY" if not failures else "DEGRADED"
            recommendation = ("NONE" if not failures else
                "RESTART_RECOMMENDED" if count >= self.failure_threshold else "INVESTIGATE")
            reason = ",".join(failures) if failures else "all_checked_dependencies_healthy"
            db.execute("""UPDATE runtime_watchdog_state SET consecutive_failures=?,
                last_status=?,last_observed_at=?,last_reason=? WHERE singleton_id=1""",
                (count, status, utc_now(), reason))
            self.ledger.append_in_transaction(db, actor_id="WI-WATCHDOG", actor_version="watchdog",
                domain="operations", event_type="runtime.watchdog.observed",
                aggregate_id="runtime-host", correlation_id="runtime-host",
                payload={"status": status, "consecutive_failures": count,
                         "recommendation": recommendation, "reason_codes": failures,
                         "automatic_restart": False, "process_termination": False})
        return {"status": status, "consecutive_failures": count,
                "recommendation": recommendation, "reason_codes": failures,
                "automatic_restart": False, "process_termination": False,
                "ledger_bad_event": bad_event if not valid else None}
