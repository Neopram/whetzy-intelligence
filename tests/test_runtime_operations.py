import sqlite3
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path

from wi.ledger import EventLedger
from wi.runtime_operations import RuntimeOperationsError, RuntimeOperationsSupervisor


class FakeLifecycle:
    def __init__(self, state="READY"):
        self.state = state
        self.managed_services = []
        self.shutdown_event = threading.Event()

    def status(self):
        return {"state": self.state}


class FakeWatchdog:
    def __init__(self):
        self.calls = 0

    def evaluate(self, **kwargs):
        self.calls += 1
        return {"status": "HEALTHY", "recommendation": "NONE"}


class FakePoller:
    def __init__(self):
        self.started = False
        self.stopped = False

    def start(self):
        if self.started:
            raise RuntimeError("single use")
        self.started = True
        return self.status()

    def stop(self):
        self.stopped = True
        return self.status()

    def wait_stopped(self, *, timeout_seconds=30):
        return self.stopped

    def status(self):
        return {"background_loop_started": self.started and not self.stopped}


class FakeMailbox:
    protection_ready = True

    def __init__(self):
        self.calls = 0

    def retention_sweep(self, *, now=None):
        self.calls += 1
        return 2

    def retention_preview(self, *, owner_id, now=None, limit=500):
        if owner_id != "FGT": raise PermissionError()
        return {"payloads_eligible": 2, "read_only": True, "erasure_performed": False}


class FakeVault:
    protection_ready = True

    def __init__(self):
        self.calls = 0

    def retention_sweep(self, *, owner_id, now=None):
        if owner_id != "FGT":
            raise PermissionError()
        self.calls += 1
        return 3

    def retention_preview(self, *, owner_id, now=None, limit=500):
        if owner_id != "FGT": raise PermissionError()
        return {"artifacts_eligible": 3, "legal_hold_artifacts_excluded": 1, "read_only": True}



class FakeContextRegistry:
    protection_ready = True

    def __init__(self):
        self.calls = 0

    def retention_sweep(self, *, owner_id, now=None):
        if owner_id != "FGT":
            raise PermissionError()
        self.calls += 1
        return 4


class RuntimeOperationsSupervisorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.lifecycle = FakeLifecycle()
        self.watchdog = FakeWatchdog()
        self.poller = FakePoller()
        self.mailbox = FakeMailbox()
        self.vault = FakeVault()
        self.operations = RuntimeOperationsSupervisor(
            database=self.db, ledger=self.ledger, lifecycle=self.lifecycle,
            watchdog=self.watchdog, schedule_poller=self.poller,
            mailbox=self.mailbox, artifact_vault=self.vault, owner_id="FGT",
            watchdog_interval_seconds=30, retention_interval_seconds=3600)

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_once_runs_watchdog_and_due_retention(self):
        now = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
        result = self.operations.run_once(now=now)
        self.assertEqual(result["watchdog"]["status"], "HEALTHY")
        self.assertEqual(result["retention"], {
            "status": "SUCCEEDED", "mailbox": 2, "artifacts": 3, "contexts": 0})
        self.assertEqual(self.mailbox.calls, 1)
        self.assertEqual(self.vault.calls, 1)
        with sqlite3.connect(self.db) as db:
            row = db.execute("""SELECT last_status,last_mailbox_erased,last_artifacts_expired
                FROM runtime_maintenance_state WHERE maintenance_id='daily-retention'""").fetchone()
        self.assertEqual(row, ("SUCCEEDED", 2, 3))


    def test_context_registry_is_included_in_daily_retention_and_status(self):
        context = FakeContextRegistry()
        operations = RuntimeOperationsSupervisor(
            database=self.db, ledger=self.ledger, lifecycle=self.lifecycle,
            watchdog=self.watchdog, schedule_poller=self.poller,
            mailbox=self.mailbox, artifact_vault=self.vault,
            context_registry=context, owner_id="FGT",
            watchdog_interval_seconds=30, retention_interval_seconds=3600)
        result = operations.run_once(now=datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc))
        self.assertEqual(result["retention"]["contexts"], 4)
        self.assertEqual(context.calls, 1)
        self.assertEqual(operations.status()["retention"]["contexts_expired"], 4)

    def test_retention_is_not_repeated_before_configured_interval(self):
        first = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
        self.operations.run_once(now=first)
        second = datetime(2026, 11, 25, 12, 30, tzinfo=timezone.utc)
        result = self.operations.run_once(now=second)
        self.assertEqual(result["retention"]["status"], "NOT_DUE")
        self.assertEqual(self.mailbox.calls, 1)
        self.assertEqual(self.vault.calls, 1)

    def test_retention_fails_closed_when_encryption_is_unavailable(self):
        self.vault.protection_ready = False
        result = self.operations.run_once(now=datetime.now(timezone.utc))
        self.assertEqual(result["retention"]["status"], "BLOCKED_PROTECTION_NOT_READY")
        self.assertEqual(self.mailbox.calls, 0)
        self.assertEqual(self.vault.calls, 0)

    def test_run_once_requires_ready_host(self):
        self.lifecycle.state = "DEGRADED"
        with self.assertRaises(RuntimeOperationsError):
            self.operations.run_once()

    def test_start_requires_lifecycle_attachment(self):
        with self.assertRaises(RuntimeOperationsError):
            self.operations.start()
        self.assertFalse(self.poller.started)

    def test_attached_supervisor_starts_and_stops_cooperatively(self):
        self.lifecycle.managed_services.append(self.operations)
        result = self.operations.start()
        self.assertEqual(result["state"], "RUNNING")
        self.assertTrue(self.poller.started)
        self.operations.stop()
        self.assertTrue(self.operations.wait_stopped(timeout_seconds=5))
        self.assertTrue(self.poller.stopped)


    def test_operations_supervisor_cannot_restart_after_stop_before_start(self):
        self.operations.stop()
        self.assertTrue(self.operations.wait_stopped(timeout_seconds=0))
        self.lifecycle.managed_services.append(self.operations)
        with self.assertRaisesRegex(RuntimeOperationsError,"single-use"):
            self.operations.start()
        self.assertFalse(self.poller.started)

    def test_retention_preview_aggregates_without_mutating_stores(self):
        now=datetime(2026,11,25,12,0,tzinfo=timezone.utc)
        preview=self.operations.retention_preview(owner_id="FGT",now=now,limit=10)
        self.assertEqual(preview["status"],"READY")
        self.assertEqual(preview["mailbox"]["payloads_eligible"],2)
        self.assertEqual(preview["artifacts"]["artifacts_eligible"],3)
        self.assertTrue(preview["read_only"])
        self.assertFalse(preview["mutations_performed"])
        self.assertEqual(self.mailbox.calls,0)
        self.assertEqual(self.vault.calls,0)
        with self.assertRaises(PermissionError):
            self.operations.retention_preview(owner_id="not-owner",now=now)

if __name__ == "__main__":
    unittest.main()
