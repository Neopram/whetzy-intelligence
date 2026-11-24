import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from wi.ledger import EventLedger
from wi.runtime_watchdog import RuntimeWatchdog


class FakeLifecycle:
    def __init__(self, state="READY"):
        self.state = state

    def status(self):
        return {"state": self.state}


class RuntimeWatchdogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.lifecycle = FakeLifecycle()
        self.watchdog = RuntimeWatchdog(self.db, self.ledger, self.lifecycle,
            failure_threshold=2, heartbeat_max_age_seconds=60)

    def tearDown(self):
        self.tmp.cleanup()

    def test_healthy_host_is_reported_without_restart(self):
        result = self.watchdog.evaluate()
        self.assertEqual(result["status"], "HEALTHY")
        self.assertEqual(result["recommendation"], "NONE")
        self.assertFalse(result["automatic_restart"])

    def test_stale_worker_heartbeat_recommends_investigation_then_restart(self):
        stale = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        first = self.watchdog.evaluate(expected_workers=True, latest_heartbeat_at=stale)
        second = self.watchdog.evaluate(expected_workers=True, latest_heartbeat_at=stale)
        self.assertEqual(first["recommendation"], "INVESTIGATE")
        self.assertEqual(second["recommendation"], "RESTART_RECOMMENDED")
        self.assertFalse(second["process_termination"])

    def test_host_not_ready_is_degraded(self):
        self.lifecycle.state = "DEGRADED"
        result = self.watchdog.evaluate()
        self.assertEqual(result["status"], "DEGRADED")
        self.assertIn("host_not_ready", result["reason_codes"])

    def test_corrupt_ledger_requires_owner_intervention_without_appending(self):
        self.ledger.verify_chain = lambda: (False, 4)
        before = self.ledger.latest_event_id()
        result = self.watchdog.evaluate()
        self.assertEqual(result["recommendation"], "OWNER_INTERVENTION_REQUIRED")
        self.assertEqual(self.ledger.latest_event_id(), before)


if __name__ == "__main__":
    unittest.main()
