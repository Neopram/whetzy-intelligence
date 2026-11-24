import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from wi.ledger import EventLedger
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
        now = datetime(2026, 11, 24, 8, 0, tzinfo=timezone.utc)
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

    def test_rejects_naive_now_and_invalid_timezone(self):
        with self.assertRaises(ValueError):
            self.registry.register_daily(schedule_id="bad", owner_id="FGT",
                department="operations", local_time="09:00",
                timezone_name="Mars/Olympus", misfire_policy="SKIP")
        with self.assertRaises(ValueError):
            self.registry.materialize_due(now=datetime(2026, 11, 24, 12, 0))


if __name__ == "__main__":
    unittest.main()
