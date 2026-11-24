import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from wi.ledger import EventLedger
from wi.missions import MissionStore
from wi.scheduler import TaskScheduler
from wi.schedule_registry import ScheduleRegistry


class ScheduleRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.registry = ScheduleRegistry(self.db, self.ledger)

    def tearDown(self):
        self.tmp.cleanup()

    def test_daily_occurrence_is_timezone_aware_and_deduplicated(self):
        self.registry.register_daily(schedule_id="daily", owner_id="FGT",
            department="operations", local_time="09:30",
            timezone_name="Europe/Athens", misfire_policy="SKIP")
        now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc)
        first = self.registry.materialize_due(now=now)
        second = self.registry.materialize_due(now=now)
        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])
        self.assertEqual(first[0]["scheduled_local"], "2026-11-24T10:30")

    def test_skip_policy_does_not_replay_missed_days(self):
        self.registry.register_daily(schedule_id="skip", owner_id="FGT",
            department="operations", local_time="09:00",
            timezone_name="UTC", misfire_policy="SKIP")
        now = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)
        self.assertEqual(len(self.registry.materialize_due(now=now)), 1)

    def test_catch_up_once_coalesces_backlog(self):
        self.registry.register_daily(schedule_id="catchup", owner_id="FGT",
            department="operations", local_time="09:00",
            timezone_name="UTC", misfire_policy="CATCH_UP_ONCE")
        now = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)
        rows = self.registry.materialize_due(now=now, max_lookback_days=5)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["scheduled_local"], "2026-11-24T09:00")

    def test_nonexistent_dst_wall_time_is_not_materialized(self):
        self.registry.register_daily(schedule_id="dst", owner_id="FGT",
            department="operations", local_time="03:30",
            timezone_name="Europe/Athens", misfire_policy="SKIP")
        now = datetime(2026, 3, 29, 5, 0, tzinfo=timezone.utc)
        self.assertEqual(self.registry.materialize_due(now=now), [])

    def test_dispatch_requires_queued_mission_and_is_idempotent(self):
        missions = MissionStore(self.db, self.ledger, owner_id="FGT")
        missions.create(mission_id="mission-1", title="Approved scheduled work",
            department="operations", acceptance=["independent review"],
            created_by="FGT", owner_approval_required=False)
        missions.transition("mission-1", "PLANNED", actor_id="FGT")
        missions.transition("mission-1", "QUEUED", actor_id="FGT")
        scheduler = TaskScheduler(self.db, self.ledger, missions, owner_id="FGT")
        registry = ScheduleRegistry(self.db, self.ledger, missions=missions, scheduler=scheduler)
        registry.register_daily(schedule_id="dispatch", owner_id="FGT",
            department="operations", local_time="09:00", timezone_name="UTC")
        occurrence = registry.materialize_due(
            now=datetime(2026, 11, 24, 10, 0, tzinfo=timezone.utc))[0]
        kwargs = dict(owner_id="FGT", occurrence_id=occurrence["occurrence_id"],
            mission_id="mission-1", title="Scheduled task", assigned_agent_id="agent-a",
            required_skill="operations", payload={"objective":"perform approved work"})
        first = registry.dispatch_occurrence(**kwargs)
        second = registry.dispatch_occurrence(**kwargs)
        self.assertEqual(first["task_id"], second["task_id"])
        self.assertEqual(second["mission_id"], "mission-1")
        self.assertEqual(second["status"], "QUEUED")

    def test_dispatch_rejects_unqueued_mission(self):
        missions = MissionStore(self.db, self.ledger, owner_id="FGT")
        missions.create(mission_id="mission-draft", title="Draft",
            department="operations", acceptance=["review"],
            created_by="FGT", owner_approval_required=False)
        scheduler = TaskScheduler(self.db, self.ledger, missions, owner_id="FGT")
        registry = ScheduleRegistry(self.db, self.ledger, missions=missions, scheduler=scheduler)
        registry.register_daily(schedule_id="dispatch-draft", owner_id="FGT",
            department="operations", local_time="09:00", timezone_name="UTC")
        occurrence = registry.materialize_due(
            now=datetime(2026, 11, 24, 10, 0, tzinfo=timezone.utc))[0]
        with self.assertRaises(PermissionError):
            registry.dispatch_occurrence(owner_id="FGT", occurrence_id=occurrence["occurrence_id"],
                mission_id="mission-draft", title="No", assigned_agent_id="agent-a",
                required_skill="operations", payload={})

    def test_rejects_naive_now_and_invalid_timezone(self):
        with self.assertRaises(ValueError):
            self.registry.register_daily(schedule_id="bad", owner_id="FGT",
                department="operations", local_time="09:00",
                timezone_name="Mars/Olympus", misfire_policy="SKIP")
        with self.assertRaises(ValueError):
            self.registry.materialize_due(now=datetime(2026, 11, 24, 12, 0))


if __name__ == "__main__":
    unittest.main()
