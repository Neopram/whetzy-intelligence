"""Durable timezone-aware daily schedule registry.

This component materializes schedule occurrences only. It never starts workers, invokes
providers, or bypasses MissionStore approvals. Occurrence identity is unique and every
state transition is committed atomically with the event ledger.
"""
from __future__ import annotations

import sqlite3
import threading
import time as monotonic_time
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from typing import Any

from .ledger import EventLedger, utc_now


class ScheduleRegistry:
    MISFIRE_POLICIES = {"SKIP", "CATCH_UP_ONCE"}

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, ledger: EventLedger, *, missions=None, scheduler=None, owner_id: str = "FGT"):
        if not isinstance(owner_id,str) or not owner_id.strip():
            raise ValueError("A configured schedule Owner identity is required")
        self.owner_id = owner_id
        self.database = str(database)
        self.ledger = ledger
        self.missions = missions
        self.scheduler = scheduler
        if Path(self.ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("Schedule registry and event ledger must share one database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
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
            db.execute("""CREATE TABLE IF NOT EXISTS schedule_recovery_policy (
                policy_id TEXT PRIMARY KEY CHECK(policy_id='default'),
                owner_id TEXT NOT NULL, max_lookback_days INTEGER NOT NULL,
                reason_code TEXT NOT NULL, approval_ref TEXT NOT NULL, updated_at TEXT NOT NULL)""")

    def _authorize_owner(self, db: sqlite3.Connection, owner_id: str,
                         owner_sessions: Any, owner_session: str | None) -> Any:
        """Verify the canonical Owner session inside the active schedule transaction."""
        if owner_id != self.owner_id:
            raise PermissionError("Schedule operation is restricted to the configured Owner")
        if owner_sessions is None or not isinstance(owner_session, str) or not owner_session.strip():
            raise PermissionError("A canonical Owner session is required")
        if not db.in_transaction:
            raise PermissionError("Owner authorization must occur inside the schedule transaction")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise PermissionError("Schedule registry and Owner session authority must share one database")
        verify = getattr(owner_sessions, "verify", None)
        if not callable(verify):
            raise PermissionError("Trusted Owner SessionAuthority is required")
        identity = verify(owner_session, _connection=db)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Owner session principal does not match the configured Owner")
        return identity


    def set_recovery_policy_authenticated(self, *, owner_sessions: Any, owner_session: str,
            max_lookback_days: int, reason_code: str, approval_ref: str) -> dict:
        return self.set_recovery_policy(owner_id=self.owner_id,
            max_lookback_days=max_lookback_days,reason_code=reason_code,
            approval_ref=approval_ref,_owner_sessions=owner_sessions,
            _owner_session=owner_session)

    def set_recovery_policy(self, *, owner_id: str, max_lookback_days: int,
                            reason_code: str, approval_ref: str,
                            _owner_sessions: Any = None,
                            _owner_session: str | None = None) -> dict:
        """Owner-approved bounded outage lookback; no implicit expansion beyond 366 days."""
        import re
        if owner_id != "FGT":
            raise PermissionError("Only canonical Owner FGT may extend schedule recovery lookback")
        if isinstance(max_lookback_days,bool) or not isinstance(max_lookback_days,int) or not 1<=max_lookback_days<=3650:
            raise ValueError("max_lookback_days must be between 1 and 3650")
        if not isinstance(reason_code,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",reason_code):
            raise ValueError("A sanitized recovery reason code is required")
        if not isinstance(approval_ref,str) or not approval_ref.strip() or len(approval_ref)>200:
            raise ValueError("An explicit Owner approval reference is required")
        now=utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity=_owner_sessions.verify(_owner_session,_connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                owner_id=identity.owner_id
            db.execute("""INSERT INTO schedule_recovery_policy
                (policy_id,owner_id,max_lookback_days,reason_code,approval_ref,updated_at)
                VALUES('default',?,?,?,?,?) ON CONFLICT(policy_id) DO UPDATE SET
                owner_id=excluded.owner_id,max_lookback_days=excluded.max_lookback_days,
                reason_code=excluded.reason_code,approval_ref=excluded.approval_ref,
                updated_at=excluded.updated_at""",
                (owner_id,max_lookback_days,reason_code,approval_ref,now))
            self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner",
                domain="operations",event_type="schedule.recovery_policy_set",
                aggregate_id="default",correlation_id="default",
                payload={"max_lookback_days":max_lookback_days,"reason_code":reason_code,
                    "approval_ref":approval_ref,"default_lookback_days":366})
        return self.get_recovery_policy()

    def get_recovery_policy(self) -> dict:
        with self._connect() as db:
            db.row_factory=sqlite3.Row
            row=db.execute("SELECT * FROM schedule_recovery_policy WHERE policy_id='default'").fetchone()
        if row is None:
            return {"max_lookback_days":366,"source":"SAFE_DEFAULT",
                "owner_approved":False,"approval_ref":None}
        return {"max_lookback_days":row["max_lookback_days"],"source":"OWNER_APPROVED",
            "owner_approved":True,"owner_id":row["owner_id"],"reason_code":row["reason_code"],
            "approval_ref":row["approval_ref"],"updated_at":row["updated_at"]}

    def register_daily_authenticated(self, *, owner_sessions: Any, owner_session: str,
            schedule_id: str, department: str, local_time: str,
            timezone_name: str, misfire_policy: str = "SKIP") -> dict:
        return self.register_daily(schedule_id=schedule_id,owner_id=self.owner_id,
            department=department,local_time=local_time,timezone_name=timezone_name,
            misfire_policy=misfire_policy,_owner_sessions=owner_sessions,
            _owner_session=owner_session)

    def register_daily(self, *, schedule_id: str, owner_id: str, department: str,
                       local_time: str, timezone_name: str,
                       misfire_policy: str = "SKIP",
                       _owner_sessions: Any = None,
                       _owner_session: str | None = None) -> dict:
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
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity=_owner_sessions.verify(_owner_session,_connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                owner_id=identity.owner_id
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
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM scheduled_jobs WHERE schedule_id=?",
                             (schedule_id,)).fetchone()
        if row is None:
            raise KeyError(schedule_id)
        return dict(row)

    def dispatch_occurrence_authenticated(self, *, owner_sessions: Any, owner_session: str,
            occurrence_id: str, mission_id: str, title: str,
            assigned_agent_id: str, required_skill: str, payload: dict,
            max_attempts: int = 3) -> dict:
        return self.dispatch_occurrence(owner_id=self.owner_id,occurrence_id=occurrence_id,
            mission_id=mission_id,title=title,assigned_agent_id=assigned_agent_id,
            required_skill=required_skill,payload=payload,max_attempts=max_attempts,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def dispatch_occurrence(self, *, owner_id: str, occurrence_id: str,
                            mission_id: str, title: str, assigned_agent_id: str,
                            required_skill: str, payload: dict,
                            max_attempts: int = 3,
                            _owner_sessions: Any = None,
                            _owner_session: str | None = None) -> dict:
        """Explicitly dispatch one occurrence only into an already-approved queued mission."""
        if self.missions is None or self.scheduler is None:
            raise RuntimeError("MissionStore and TaskScheduler must be injected for schedule dispatch")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity=_owner_sessions.verify(_owner_session,_connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                owner_id=identity.owner_id
            db.row_factory = sqlite3.Row
            row = db.execute("""SELECT o.*,j.owner_id,j.department FROM schedule_occurrences o
                JOIN scheduled_jobs j ON j.schedule_id=o.schedule_id
                WHERE o.occurrence_id=?""", (occurrence_id,)).fetchone()
        if row is None:
            raise KeyError(occurrence_id)
        if owner_id != row["owner_id"]:
            raise PermissionError("Only the schedule's configured Owner may dispatch an occurrence")
        if row["status"] == "DISPATCHED":
            task_id = "sched-" + __import__("hashlib").sha256(occurrence_id.encode()).hexdigest()[:32]
            return self.scheduler.get(task_id)
        if row["status"] != "MATERIALIZED":
            raise ValueError("Only a materialized occurrence can be dispatched")
        mission = self.missions.get(mission_id)
        if mission.status != "QUEUED" or mission.department != row["department"]:
            raise PermissionError("Dispatch requires an already-approved queued mission in the schedule department")
        task_id = "sched-" + __import__("hashlib").sha256(occurrence_id.encode()).hexdigest()[:32]
        if _owner_sessions is not None:
            with self._connect() as auth_db:
                auth_db.execute("BEGIN IMMEDIATE")
                identity=_owner_sessions.verify(_owner_session,_connection=auth_db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
        try:
            task = self.scheduler.enqueue(task_id=task_id, mission_id=mission_id,
                title=title, department=row["department"], assigned_agent_id=assigned_agent_id,
                required_skill=required_skill, payload=payload, max_attempts=max_attempts,
                actor_id=owner_id, actor_version="owner")
        except sqlite3.IntegrityError:
            # A crash may occur after task enqueue but before occurrence status commit.
            # Reuse only the deterministic task if its immutable binding matches exactly.
            task = self.scheduler.get(task_id)
            if (task["mission_id"] != mission_id or task["assigned_agent_id"] != assigned_agent_id
                    or task["required_skill"] != required_skill or task["payload"] != payload):
                raise RuntimeError("Deterministic scheduled task ID is bound to different task data")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE schedule_occurrences SET status='DISPATCHED'
                WHERE occurrence_id=? AND status='MATERIALIZED'""", (occurrence_id,)).rowcount
            if changed:
                self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                    domain=row["department"], event_type="schedule.occurrence.dispatched",
                    aggregate_id=occurrence_id, correlation_id=mission_id,
                    payload={"task_id": task_id, "mission_id": mission_id,
                             "automatic_execution": False})
        return task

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
        if isinstance(max_lookback_days, bool) or not isinstance(max_lookback_days, int) or not 1 <= max_lookback_days <= 3650:
            raise ValueError("max_lookback_days must be between 1 and 3650")
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        now_utc = now.astimezone(timezone.utc)
        with self._connect() as db:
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
                with self._connect() as db:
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



    def metrics_authenticated(self, *, owner_sessions: Any, owner_session: str,
                              now: datetime | None = None) -> dict:
        """Read schedule health after verifying Owner identity in the read transaction."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and ScheduleRegistry must share one database")
        return self.metrics(now=now, _owner_sessions=owner_sessions, _owner_session=owner_session)

    def metrics(self, *, now: datetime | None = None,
                _owner_sessions: Any = None, _owner_session: str | None = None) -> dict:
        """Read-only per-schedule occurrence health; never dispatches or replays work."""
        moment = now or datetime.now(timezone.utc)
        if moment.tzinfo is None:
            raise ValueError("Schedule metrics time must be timezone-aware")
        stamp = moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        with self._connect() as db:
            db.execute("BEGIN")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT j.schedule_id,j.enabled,
                COUNT(o.occurrence_id) AS total_occurrences,
                SUM(CASE WHEN o.status='MATERIALIZED' THEN 1 ELSE 0 END) AS materialized,
                SUM(CASE WHEN o.status='DISPATCHED' THEN 1 ELSE 0 END) AS dispatched,
                SUM(CASE WHEN o.status='MATERIALIZED' AND o.scheduled_utc<=? THEN 1 ELSE 0 END) AS overdue_materialized_count,
                MIN(CASE WHEN o.status='MATERIALIZED' THEN o.scheduled_utc END) AS oldest_materialized_utc,
                MAX(o.materialized_at) AS last_materialized_at
                FROM scheduled_jobs j LEFT JOIN schedule_occurrences o ON o.schedule_id=j.schedule_id
                GROUP BY j.schedule_id,j.enabled ORDER BY j.schedule_id LIMIT 1000""", (stamp,)).fetchall()
        schedules=[]
        for row in rows:
            oldest=row["oldest_materialized_utc"]
            overdue_seconds=None
            if oldest:
                due=datetime.fromisoformat(oldest.replace("Z", "+00:00"))
                overdue_seconds=max(0,int((moment.astimezone(timezone.utc)-due).total_seconds()))
            schedules.append({"schedule_id":row["schedule_id"],"enabled":bool(row["enabled"]),
                "total_occurrences":row["total_occurrences"],"materialized":row["materialized"] or 0,
                "dispatched":row["dispatched"] or 0,"overdue_materialized_count":row["overdue_materialized_count"] or 0,
                "oldest_materialized_utc":oldest,
                "oldest_materialized_age_seconds":overdue_seconds,
                "last_materialized_at":row["last_materialized_at"]})
        return {"observed_at":stamp,"schedule_count":len(schedules),"schedules":schedules,
            "read_only":True,"automatic_dispatch":False,"automatic_replay":False}


class SchedulePoller:
    """Durable bounded poller; construction is dormant and background start is explicit."""
    def __init__(self, registry: ScheduleRegistry, *, min_interval_seconds: int = 15,
                 max_lookback_days: int = 366):
        if isinstance(min_interval_seconds, bool) or not isinstance(min_interval_seconds, int) or not 5 <= min_interval_seconds <= 3600:
            raise ValueError("min_interval_seconds must be between 5 and 3600")
        if isinstance(max_lookback_days, bool) or not isinstance(max_lookback_days, int) or not 1 <= max_lookback_days <= 3650:
            raise ValueError("max_lookback_days must be between 1 and 3650")
        self.registry = registry
        self.database = registry.database
        self.ledger = registry.ledger
        self.min_interval_seconds = min_interval_seconds
        self.max_lookback_days = max_lookback_days
        self._stop_event = threading.Event()
        self._finished_event = threading.Event()
        self._thread = None
        self._started_once = False
        self._loop_state = "PREPARED"
        self._last_error_code = None
        self._lock = threading.Lock()
        with self.registry._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS schedule_poller_state (
                poller_id TEXT PRIMARY KEY, last_poll_at TEXT, last_status TEXT NOT NULL,
                last_materialized_count INTEGER NOT NULL DEFAULT 0,
                poll_count INTEGER NOT NULL DEFAULT 0,
                throttled_count INTEGER NOT NULL DEFAULT 0,
                failure_count INTEGER NOT NULL DEFAULT 0,
                total_materialized_count INTEGER NOT NULL DEFAULT 0,
                last_duration_ms INTEGER NOT NULL DEFAULT 0,
                max_duration_ms INTEGER NOT NULL DEFAULT 0,
                last_error_code TEXT)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(schedule_poller_state)")}
            migrations = {
                "poll_count": "INTEGER NOT NULL DEFAULT 0",
                "throttled_count": "INTEGER NOT NULL DEFAULT 0",
                "failure_count": "INTEGER NOT NULL DEFAULT 0",
                "total_materialized_count": "INTEGER NOT NULL DEFAULT 0",
                "last_duration_ms": "INTEGER NOT NULL DEFAULT 0",
                "max_duration_ms": "INTEGER NOT NULL DEFAULT 0",
                "last_error_code": "TEXT",
            }
            for name, declaration in migrations.items():
                if name not in columns:
                    db.execute(f"ALTER TABLE schedule_poller_state ADD COLUMN {name} {declaration}")
            db.execute("""INSERT OR IGNORE INTO schedule_poller_state
                (poller_id,last_poll_at,last_status,last_materialized_count)
                VALUES('daily-schedules',NULL,'NEVER_POLLED',0)""")

    def status(self) -> dict:
        recovery_policy=self.registry.get_recovery_policy()
        effective_lookback=(recovery_policy["max_lookback_days"] if recovery_policy["owner_approved"] else self.max_lookback_days)
        with self.registry._connect() as db:
            row = db.execute("""SELECT last_poll_at,last_status,last_materialized_count,
                poll_count,throttled_count,failure_count,total_materialized_count,
                last_duration_ms,max_duration_ms,last_error_code
                FROM schedule_poller_state WHERE poller_id='daily-schedules'""").fetchone()
        return {"last_poll_at": row[0], "last_status": row[1],
                "last_materialized_count": row[2],
                "metrics": {"poll_count": row[3], "throttled_count": row[4],
                    "failure_count": row[5], "total_materialized_count": row[6],
                    "last_duration_ms": row[7], "max_duration_ms": row[8]},
                "persisted_last_error_code": row[9],
                "min_interval_seconds": self.min_interval_seconds,
                "max_lookback_days": effective_lookback,
                "recovery_policy": recovery_policy,
                "background_loop_started": self._thread is not None and self._thread.is_alive(),
                "supervisor": self._loop_state, "last_error_code": self._last_error_code,
                "schedule_metrics": self.registry.metrics(), "metrics_are_read_only": True}

    def start(self) -> dict:
        with self._lock:
            if self._started_once:
                raise RuntimeError("Schedule poller instances are single-use")
            self._started_once = True
            self._loop_state = "RUNNING"
            self._thread = threading.Thread(target=self._run, name="wi-schedule-poller", daemon=True)
            self._thread.start()
        return self.status()

    def _run(self) -> None:
        try:
            while not self._stop_event.is_set():
                try:
                    self.poll_once()
                    self._last_error_code = None
                except Exception as exc:
                    self._last_error_code = type(exc).__name__[:64]
                    self._loop_state = "ERROR_BACKOFF"
                    if self._stop_event.wait(min(60, self.min_interval_seconds * 4)):
                        break
                if self._stop_event.wait(self.min_interval_seconds):
                    break
        finally:
            self._loop_state = "STOPPED"
            self._finished_event.set()

    def stop(self) -> dict:
        self._stop_event.set()
        if self._thread is None:
            self._loop_state = "STOPPED"
            self._finished_event.set()
        elif self._thread.is_alive():
            self._loop_state = "STOPPING"
        return self.status()

    def wait_stopped(self, *, timeout_seconds: float = 30.0) -> bool:
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 0 <= timeout_seconds <= 300:
            raise ValueError("timeout_seconds must be between 0 and 300")
        if self._thread is None:
            return self._finished_event.is_set()
        self._thread.join(timeout_seconds)
        return self._finished_event.is_set()

    def poll_once_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                now: datetime | None = None) -> dict:
        return self.poll_once(now=now,_owner_sessions=owner_sessions,
            _owner_session=owner_session)

    def poll_once(self, *, now: datetime | None = None,
                  _owner_sessions: Any = None,
                  _owner_session: str | None = None) -> dict:
        started = monotonic_time.monotonic()
        moment = now or datetime.now(timezone.utc)
        if moment.tzinfo is None:
            raise ValueError("Schedule poll time must be timezone-aware")
        stamp = moment.astimezone(timezone.utc).isoformat(timespec="microseconds")
        retry_after = None
        with self.registry._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                self.registry._authorize_owner(db,self.registry.owner_id,
                    _owner_sessions,_owner_session)
            row = db.execute("SELECT last_poll_at FROM schedule_poller_state WHERE poller_id='daily-schedules'").fetchone()
            if row is None:
                raise RuntimeError("Schedule poller state is missing")
            if row[0]:
                previous = datetime.fromisoformat(row[0])
                elapsed = (moment.astimezone(timezone.utc) - previous.astimezone(timezone.utc)).total_seconds()
                if elapsed < self.min_interval_seconds:
                    retry_after = max(0, int(self.min_interval_seconds - elapsed))
            if retry_after is None and _owner_sessions is not None:
                self.registry.ledger.append_in_transaction(db,actor_id=self.registry.owner_id,
                    actor_version="owner-session",domain="operations",
                    event_type="schedule.poll.owner_requested",
                    aggregate_id="daily-schedules",correlation_id="daily-schedules",
                    payload={"max_lookback_days":self.max_lookback_days})
        if retry_after is not None:
            with self.registry._connect() as db:
                db.execute("UPDATE schedule_poller_state SET throttled_count=throttled_count+1,last_status='THROTTLED' WHERE poller_id='daily-schedules'")
            return {"status": "THROTTLED", "retry_after_seconds": retry_after,
                    "materialized": [], "poller": self.status()}
        recovery_policy=self.registry.get_recovery_policy()
        effective_lookback=(recovery_policy["max_lookback_days"] if recovery_policy["owner_approved"] else self.max_lookback_days)
        # Occurrence IDs are deterministic and unique. If this process stops after
        # materialization but before poll-state commit, a retry cannot duplicate work.
        try:
            created = self.registry.materialize_due(now=moment,
                max_lookback_days=effective_lookback)
        except Exception as exc:
            duration_ms = max(0, int((monotonic_time.monotonic() - started) * 1000))
            error_code = type(exc).__name__[:64]
            with self.registry._connect() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("""UPDATE schedule_poller_state SET last_status='FAILED',
                    failure_count=failure_count+1,last_duration_ms=?,
                    max_duration_ms=MAX(max_duration_ms,?),last_error_code=?
                    WHERE poller_id='daily-schedules'""", (duration_ms, duration_ms, error_code))
                self.ledger.append_in_transaction(db, actor_id="WI-SCHEDULER",
                    actor_version="schedule-poller", domain="operations",
                    event_type="schedule.poll.failed", aggregate_id="daily-schedules",
                    correlation_id="daily-schedules",
                    payload={"error_code": error_code, "duration_ms": duration_ms,
                             "max_lookback_days": effective_lookback})
            self._last_error_code = error_code
            raise
        with self.registry._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            duration_ms = max(0, int((monotonic_time.monotonic() - started) * 1000))
            db.execute("""UPDATE schedule_poller_state SET last_poll_at=?,
                last_status='POLLED',last_materialized_count=?,
                poll_count=poll_count+1,total_materialized_count=total_materialized_count+?,
                last_duration_ms=?,max_duration_ms=MAX(max_duration_ms,?),last_error_code=NULL
                WHERE poller_id='daily-schedules'""",
                (stamp, len(created), len(created), duration_ms, duration_ms))
            self.ledger.append_in_transaction(db, actor_id="WI-SCHEDULER",
                actor_version="schedule-poller", domain="operations",
                event_type="schedule.poll.completed", aggregate_id="daily-schedules",
                correlation_id="daily-schedules",
                payload={"materialized_count": len(created),
                         "min_interval_seconds": self.min_interval_seconds,
                         "max_lookback_days": effective_lookback,
                         "recovery_policy_owner_approved": recovery_policy["owner_approved"],
                         "duration_ms": duration_ms})
        return {"status": "POLLED", "materialized": created, "poller": self.status()}

