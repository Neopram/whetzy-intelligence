import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.runtime_host import RuntimeHostLifecycle
from wi.runtime_service_runner import RuntimeServiceRunner, RuntimeServiceRunnerError


class FakeOperations:
    def __init__(self, waits=None):
        self.started = False
        self.stop_calls = 0
        self.waits = list(waits or [True])

    def start(self):
        self.started = True
        return self.status()

    def status(self):
        return {"state": "RUNNING" if self.started else "PREPARED"}

    def stop(self):
        self.stop_calls += 1
        self.started = False

    def wait_stopped(self, *, timeout_seconds=30):
        return self.waits.pop(0) if self.waits else True


class RuntimeServiceRunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.database)
        self.lifecycle = RuntimeHostLifecycle(database=self.database, ledger=self.ledger)
        self.operations = FakeOperations()
        self.runner = RuntimeServiceRunner(runtime_host={
            "lifecycle": self.lifecycle, "operations": self.operations})

    def tearDown(self):
        self.tmp.cleanup()

    def test_runner_starts_ready_host_and_managed_operations_then_stops(self):
        result = self.runner.start()
        self.assertTrue(result["started"])
        self.assertEqual(result["lifecycle"]["state"], "READY")
        self.assertTrue(self.operations.started)
        stopped = self.runner.shutdown(timeout_seconds=5)
        self.assertEqual(stopped["state"], "STOPPED")
        self.assertFalse(self.runner.status()["started"])
        self.assertEqual(self.operations.stop_calls, 1)

    def test_runner_preserves_running_state_when_bounded_drain_is_not_confirmed(self):
        self.operations.waits = [False, True]
        self.runner.start()
        first = self.runner.shutdown(timeout_seconds=0)
        self.assertEqual(first["state"], "STOPPING")
        self.assertTrue(self.runner.status()["started"])
        second = self.runner.shutdown(timeout_seconds=5)
        self.assertEqual(second["state"], "STOPPED")
        self.assertFalse(self.runner.status()["started"])

    def test_runner_is_single_use_and_requires_start_before_wait(self):
        with self.assertRaises(RuntimeServiceRunnerError):
            self.runner.wait_for_shutdown(timeout_seconds=0)
        self.runner.start()
        self.runner.shutdown()
        with self.assertRaises(RuntimeServiceRunnerError):
            self.runner.start()


    def test_worker_pool_requires_explicit_opt_in_and_is_drained_by_host(self):
        class FakeWorkerPool:
            def __init__(self):
                self.running = False
                self.stop_calls = 0
            def start(self):
                self.running = True
                return self.status()
            def status(self):
                return {"supervisor": "RUNNING" if self.running else "STOPPED"}
            def stop(self):
                self.stop_calls += 1
                self.running = False
            def wait_stopped(self, *, timeout_seconds=30):
                return not self.running
        pool = FakeWorkerPool()
        host = {"lifecycle": self.lifecycle, "operations": self.operations,
                "worker_supervisor": pool}
        runner = RuntimeServiceRunner(runtime_host=host, start_workers=True)
        result = runner.start()
        self.assertTrue(result["workers_started"])
        self.assertTrue(result["providers_may_be_called"])
        stopped = runner.shutdown(timeout_seconds=5)
        self.assertEqual(stopped["state"], "STOPPED")
        self.assertEqual(pool.stop_calls, 1)
        self.assertFalse(runner.status()["workers_started"])

    def test_worker_start_is_rejected_when_no_pool_is_provisioned(self):
        with self.assertRaises(RuntimeServiceRunnerError):
            RuntimeServiceRunner(runtime_host={"lifecycle": self.lifecycle,
                "operations": self.operations}, start_workers=True)

if __name__ == "__main__":
    unittest.main()
