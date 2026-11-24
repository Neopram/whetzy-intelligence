"""Durable timezone-aware daily schedule registry.

This component materializes schedule occurrences only. It never starts workers, invokes
providers, or bypasses MissionStore approvals. Occurrence identity is unique and every
state transition is committed atomically with the event ledger.
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .ledger import EventLedger, utc_now


class ScheduleRegistry:
    MISFIRE_POLICIES = {"SKIP", "CATCH_UP_ONCE"}

    def __init__(self, database: str | Path, ledger: EventLedger):
        self.database = str(database)
        self.ledger = ledger
        if Path(self.ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("Schedule registry and event ledger must share one database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS scheduled_jobs (
                schedule_id TEXT PRIMARY KEY, owner_id TEXT NOT NULL,
                department TEXT NOT NULL, local_time TEXT NOT NULL,
                timezone_name TEXT NOT NULL, misfire_policy TEXT NOT NULL,
                enabled INTEGER NOT NULL, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS schedule_occurrences (
                occurrence_id TEXT PRIMARY KEY, schedule_id TEXT NOT NULL,
                scheduled_local TEXT NOT NULL, scheduled_utc TEXT NOT NULL,
                status TEXT NOT NULL, materialized_at TEXT NOT NULL,
                UNIQUE(schedule_id, scheduled_local),
                FOREIGN KEY(schedule_id) REFERENCES scheduled_jobs(schedule_id))""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_schedule_occurrences_status ON schedule_occurrences(status, scheduled_utc)")

    def register_daily(self, *, schedule_id: str, owner_id: str, department: str,
                       local_time: str, timezone_name: str,
                       misfire_policy: str = "SKIP") -> dict:
        if not all(isinstance(x, str) and x.strip() for x in
                   (schedule_id, owner_id, department, local_time, timezone_name)):
            raise ValueError("Schedule identity fields are required")
        try:
            parsed_time = time.fromisoformat(local_time)
            ZoneInfo(timezone_name)
        except (ValueError, ZoneInfoNotFoundError) as exc:
            raise ValueError("A valid local HH:MM time and IANA timezone are required") from exc
        if parsed_time.second or parsed_time.microsecond or parsed_time.tzinfo:
            raise ValueError("Daily local time must be HH:MM without an offset")
        if misfire_policy not in self.MISFIRE_POLICIES:
            raise ValueError("Unsupported misfire policy")
        now = utc_now()
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO scheduled_jobs
                (schedule_id,owner_id,department,local_time,timezone_name,misfire_policy,enabled,created_at)
                VALUES(?,?,?,?,?,?,1,?)""",
                (schedule_id, owner_id, department, parsed_time.strftime("%H:%M"),
                 timezone_name, misfire_policy, now))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain=department, event_type="schedule.daily.registered",
                aggregate_id=schedule_id, correlation_id=schedule_id,
                payload={"local_time": parsed_time.strftime("%H:%M"),
                         "timezone": timezone_name, "misfire_policy": misfire_policy})
        return self.get(schedule_id)

    def get(self, schedule_id: str) -> dict:
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM scheduled_jobs WHERE schedule_id=?",
                             (schedule_id,)).fetchone()
        if row is None:
            raise KeyError(schedule_id)
        return dict(row)

    @staticmethod
    def _resolve_local(day: date, local_time: time, zone: ZoneInfo) -> datetime | None:
        naive = datetime.combine(day, local_time)
        # fold=0 is the documented deterministic choice for repeated DST wall times.
        candidate = naive.replace(tzinfo=zone, fold=0)
        # Round-trip rejects nonexistent wall times during a spring-forward gap.
        if candidate.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) != naive:
            return None
        return candidate

    def materialize_due(self, *, now: datetime | None = None,
                        max_lookback_days: int = 366) -> list[dict]:
        if isinstance(max_lookback_days, bool) or not isinstance(max_lookback_days, int) or not 1 <= max_lookback_days <= 366:
            raise ValueError("max_lookback_days must be between 1 and 366")
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        now_utc = now.astimezone(timezone.utc)
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            jobs = db.execute("SELECT * FROM scheduled_jobs WHERE enabled=1 ORDER BY schedule_id").fetchall()
        created = []
        for job in jobs:
            zone = ZoneInfo(job["timezone_name"])
            hh, mm = map(int, job["local_time"].split(":"))
            local_now = now_utc.astimezone(zone)
            first_day = local_now.date() - timedelta(days=max_lookback_days - 1)
            due = []
            day = first_day
            while day <= local_now.date():
                local_dt = self._resolve_local(day, time(hh, mm), zone)
                if local_dt is not None and local_dt.astimezone(timezone.utc) <= now_utc:
                    due.append(local_dt)
                day += timedelta(days=1)
            if not due:
                continue
            if job["misfire_policy"] == "SKIP":
                # Only today's occurrence is eligible; older missed occurrences are intentionally dropped.
                due = [item for item in due if item.date() == local_now.date()]
            else:
                # Coalesce any backlog into the most recent due occurrence, never a burst.
                due = [due[-1]]
            for local_dt in due:
                local_key = local_dt.replace(tzinfo=None).isoformat(timespec="minutes")
                occurrence_id = f"{job['schedule_id']}:{local_key}"
                scheduled_utc = local_dt.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
                with sqlite3.connect(self.database, timeout=10) as db:
                    db.execute("BEGIN IMMEDIATE")
                    inserted = db.execute("""INSERT OR IGNORE INTO schedule_occurrences
                        (occurrence_id,schedule_id,scheduled_local,scheduled_utc,status,materialized_at)
                        VALUES(?,?,?,?,?,?)""",
                        (occurrence_id, job["schedule_id"], local_key, scheduled_utc,
                         "MATERIALIZED", utc_now())).rowcount
                    if not inserted:
                        continue
                    event = self.ledger.append_in_transaction(db, actor_id="WI-SCHEDULER",
                        actor_version="schedule-registry", domain=job["department"],
                        event_type="schedule.occurrence.materialized",
                        aggregate_id=occurrence_id, correlation_id=job["schedule_id"],
                        payload={"scheduled_local": local_key, "scheduled_utc": scheduled_utc,
                                 "timezone": job["timezone_name"],
                                 "misfire_policy": job["misfire_policy"],
                                 "execution_started": False})
                created.append({"occurrence_id": occurrence_id, "schedule_id": job["schedule_id"],
                                "scheduled_local": local_key, "scheduled_utc": scheduled_utc,
                                "status": "MATERIALIZED", "event_id": event.event_id})
        return created
