import tempfile
import sqlite3
import unittest
import threading
import multiprocessing
import os
from pathlib import Path
from wi.ledger import EventLedger
from wi.resource_budgets import ResourceBudgetDenied, ResourceBudgetLedger


def _reserve_budget_in_process(database, barrier, result_queue, index):
    """Spawn-safe worker used to exercise SQLite locking across OS processes."""
    try:
        ledger = EventLedger(database)
        budgets = ResourceBudgetLedger(database, ledger, owner_id="FGT")
        barrier.wait(timeout=20)
        result = budgets.reserve(
            request_id=f"process-reservation-{index}", actor_id="agent-1",
            provider="local-model", task_id="task-1", agent_id="agent-1",
            department="research", period="2026-11-24", estimated_units=30)
        result_queue.put(("RESERVED", index, result["request_id"]))
    except ResourceBudgetDenied:
        result_queue.put(("DENIED", index, None))
    except BaseException as exc:
        result_queue.put(("ERROR", index, repr(exc)))


def _crash_during_budget_reservation(database, request_id, crash_point):
    """Terminate without Python cleanup at a selected point inside reserve()."""
    ledger = EventLedger(database)
    budgets = ResourceBudgetLedger(database, ledger, owner_id="FGT")
    original = ledger.append_in_transaction

    def terminate_at_boundary(db, **kwargs):
        if kwargs.get("event_type") == "resource_budget.reserved":
            if crash_point == "before_audit_append":
                os._exit(73)
            original(db, **kwargs)
            if crash_point == "after_audit_append_before_commit":
                os._exit(74)
        else:
            original(db, **kwargs)

    ledger.append_in_transaction = terminate_at_boundary
    budgets.reserve(request_id=request_id, actor_id="agent-1",
        provider="local-model", task_id="task-1", agent_id="agent-1",
        department="research", period="2026-11-24", estimated_units=30)

class ResourceBudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.budgets = ResourceBudgetLedger(self.db, self.ledger, owner_id="FGT")
        self.scopes = {"provider":"local-model", "task_id":"task-1",
                       "agent_id":"agent-1", "department":"research"}

    def tearDown(self):
        self.tmp.cleanup()

    def configure(self, limit=100, period="2026-11-24"):
        for dimension, scope_id in self.scopes.items():
            dimension = {"task_id": "task", "agent_id": "agent"}.get(dimension, dimension)
            self.budgets.set_limit(owner_id="FGT", dimension=dimension,
                scope_id=scope_id, period=period, max_units=limit)

    def reserve(self, request_id="request-1", units=40):
        return self.budgets.reserve(request_id=request_id, actor_id="agent-1",
            **self.scopes, period="2026-11-24", estimated_units=units)

    def test_budget_periods_are_iso_daily_or_monthly_and_unit_labels_are_explicit(self):
        self.configure()
        with self.assertRaises(ValueError):
            self.budgets.set_limit(owner_id="FGT",dimension="tool",scope_id="echo",
                period="forever",max_units=10)
        with self.assertRaises(ValueError):
            self.budgets.reserve_auxiliary(request_id="bad-period",actor_id="agent-1",
                dimension="tool",scope_id="echo",correlation_id="task-1",
                period="2026-W48",estimated_units=1)
        summary=self.budgets.summary(owner_id="FGT",period="2026-11-24")
        self.assertTrue(all(row["unit"]=="inference_tokens" for row in summary["primary_scopes"]))
        self.assertEqual(self.budgets.DIMENSION_UNITS["storage"],"plaintext_bytes")
        self.assertEqual(self.budgets.DIMENSION_UNITS["tool"],"owner_defined_operation_units")

    def test_missing_scope_limit_fails_closed(self):
        with self.assertRaises(ResourceBudgetDenied):
            self.reserve()

    def test_all_four_scope_limits_are_required_and_reservation_is_idempotent(self):
        self.configure()
        first = self.reserve()
        second = self.reserve()
        self.assertEqual(first["request_id"], second["request_id"])
        self.assertEqual(first["status"], "RESERVED")

    def test_idempotency_key_cannot_be_reused_with_different_reservation(self):
        self.configure()
        self.reserve()
        with self.assertRaises(ResourceBudgetDenied):
            self.reserve(units=41)

    def test_budget_limit_blocks_excess_reservation(self):
        self.configure(limit=50)
        self.reserve(units=40)
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.reserve(request_id="request-2", actor_id="agent-1",
                **self.scopes, period="2026-11-24", estimated_units=11)

    def test_settlement_is_immutable_and_overrun_is_recorded(self):
        self.configure()
        self.reserve(units=20)
        result = self.budgets.settle(request_id="request-1",
            actor_id="agent-1", actual_units=25)
        self.assertTrue(result["overrun"])
        self.assertEqual(result["status"], "SETTLED")
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.settle(request_id="request-1",
                actor_id="agent-1", actual_units=24)

    def test_release_returns_reserved_capacity(self):
        self.configure(limit=50)
        self.reserve(units=40)
        self.budgets.release(request_id="request-1", actor_id="agent-1",
            reason_code="provider_not_called")
        self.assertEqual(self.reserve(request_id="request-2", units=40)["status"], "RESERVED")


    def test_auxiliary_tool_compute_storage_budgets_are_explicit_and_enforced(self):
        for dimension, scope in (("tool","web-search"),("compute","cpu-pool"),("storage","artifact-store")):
            self.budgets.set_limit(owner_id="FGT",dimension=dimension,scope_id=scope,
                period="2026-11-25",max_units=10)
            self.budgets.reserve_auxiliary(request_id="aux-"+dimension,actor_id="agent-1",
                dimension=dimension,scope_id=scope,correlation_id="task-aux",
                period="2026-11-25",estimated_units=7)
            with self.assertRaises(ResourceBudgetDenied):
                self.budgets.reserve_auxiliary(request_id="aux-over-"+dimension,actor_id="agent-1",
                    dimension=dimension,scope_id=scope,correlation_id="task-aux",
                    period="2026-11-25",estimated_units=4)

    def test_auxiliary_reservation_is_idempotent_and_settlement_immutable(self):
        self.budgets.set_limit(owner_id="FGT",dimension="compute",scope_id="cpu",
            period="2026-11-25",max_units=20)
        first=self.budgets.reserve_auxiliary(request_id="compute-1",actor_id="agent-1",
            dimension="compute",scope_id="cpu",correlation_id="task-1",
            period="2026-11-25",estimated_units=8)
        second=self.budgets.reserve_auxiliary(request_id="compute-1",actor_id="agent-1",
            dimension="compute",scope_id="cpu",correlation_id="task-1",
            period="2026-11-25",estimated_units=8)
        self.assertEqual(first["request_id"],second["request_id"])
        settled=self.budgets.settle_auxiliary(request_id="compute-1",actor_id="agent-1",actual_units=9)
        self.assertTrue(settled["overrun"])
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.settle_auxiliary(request_id="compute-1",actor_id="agent-1",actual_units=10)

    def test_auxiliary_reservation_cannot_be_released_by_another_actor(self):
        self.budgets.set_limit(owner_id="FGT",dimension="storage",scope_id="vault",
            period="2026-11-25",max_units=20)
        self.budgets.reserve_auxiliary(request_id="storage-1",actor_id="agent-1",
            dimension="storage",scope_id="vault",correlation_id="task-1",
            period="2026-11-25",estimated_units=8)
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.release_auxiliary(request_id="storage-1",actor_id="agent-2",
                reason_code="operation_cancelled")

    def test_auxiliary_budget_requires_known_dimension_and_explicit_limit(self):
        with self.assertRaises(ValueError):
            self.budgets.reserve_auxiliary(request_id="bad",actor_id="agent-1",
                dimension="network",scope_id="egress",correlation_id="task-1",
                period="2026-11-25",estimated_units=1)
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.reserve_auxiliary(request_id="no-limit",actor_id="agent-1",
                dimension="tool",scope_id="browser",correlation_id="task-1",
                period="2026-11-25",estimated_units=1)


    def test_owner_summary_reconciles_primary_and_auxiliary_dimensions(self):
        self.configure(limit=100)
        self.reserve(request_id="summary-primary",units=20)
        self.budgets.settle(request_id="summary-primary",actor_id="agent-1",actual_units=25)
        self.budgets.set_limit(owner_id="FGT",dimension="storage",scope_id="vault",
            period="2026-11-24",max_units=100)
        self.budgets.reserve_auxiliary(request_id="summary-storage",actor_id="agent-1",
            dimension="storage",scope_id="vault",correlation_id="task-1",
            period="2026-11-24",estimated_units=30)
        summary=self.budgets.summary(owner_id="FGT",period="2026-11-24")
        self.assertEqual(summary["scope_count"],2)
        self.assertEqual(summary["primary_scopes"][0]["settled_units"],25)
        self.assertEqual(summary["primary_scopes"][0]["overrun_count"],1)
        self.assertEqual(summary["auxiliary_scopes"][0]["outstanding_units"],30)

    def test_aggregate_budget_summary_is_owner_only(self):
        with self.assertRaises(PermissionError):
            self.budgets.summary(owner_id="agent-1")

    def test_non_owner_cannot_change_limits(self):
        with self.assertRaises(PermissionError):
            self.budgets.set_limit(owner_id="agent-1", dimension="agent",
                scope_id="agent-1", period="2026-11-24", max_units=100)


    def test_owner_can_archive_provider_usage_evidence_and_read_calibration(self):
        digest="a"*64
        result=self.budgets.record_provider_usage_evidence(owner_id="FGT",
            evidence_id="usage-001",provider="local-model",model_id="model-v1",
            evidence_ref="provider-export:001",evidence_sha256=digest,
            estimated_input_tokens=100,estimated_output_tokens=40,
            reported_input_tokens=110,reported_output_tokens=30,
            observed_at="2026-11-25T10:00:00Z")
        self.assertEqual(result["estimated_total_tokens"],140)
        self.assertEqual(result["reported_total_tokens"],140)
        report=self.budgets.provider_usage_calibration(owner_id="FGT",
            provider="local-model",model_id="model-v1")
        self.assertEqual(report["sample_count"],1)
        self.assertEqual(report["samples"][0]["absolute_error_tokens"],0)
        self.assertEqual(report["policy_effect"],"NONE; calibration evidence never changes limits or runtime estimates")
        events=self.ledger.list_events(limit=20)
        self.assertTrue(any(e.event_type=="resource_budget.provider_usage_evidence_recorded"
            and e.aggregate_id=="usage-001" for e in events))

    def test_provider_calibration_rejects_non_owner_and_unverifiable_evidence(self):
        args=dict(evidence_id="usage-002",provider="local-model",model_id="model-v1",
            evidence_ref="provider-export:002",evidence_sha256="b"*64,
            estimated_input_tokens=10,estimated_output_tokens=5,
            reported_input_tokens=11,reported_output_tokens=4,
            observed_at="2026-11-25T10:00:00+00:00")
        with self.assertRaises(PermissionError):
            self.budgets.record_provider_usage_evidence(owner_id="agent-1",**args)
        bad=dict(args);bad["evidence_sha256"]="not-a-digest"
        with self.assertRaises(ValueError):
            self.budgets.record_provider_usage_evidence(owner_id="FGT",**bad)
        bad=dict(args);bad["observed_at"]="2026-11-25T10:00:00"
        with self.assertRaises(ValueError):
            self.budgets.record_provider_usage_evidence(owner_id="FGT",**bad)

    def test_provider_calibration_is_append_only_and_evidence_ids_are_unique(self):
        args=dict(owner_id="FGT",evidence_id="usage-003",provider="local-model",
            model_id="model-v1",evidence_ref="provider-export:003",evidence_sha256="c"*64,
            estimated_input_tokens=10,estimated_output_tokens=5,
            reported_input_tokens=12,reported_output_tokens=5,
            observed_at="2026-11-25T10:00:00Z")
        self.budgets.record_provider_usage_evidence(**args)
        with self.assertRaises(sqlite3.IntegrityError):
            self.budgets.record_provider_usage_evidence(**args)
        report=self.budgets.provider_usage_calibration(owner_id="FGT")
        self.assertEqual(report["sample_count"],1)
        self.assertEqual(report["samples"][0]["absolute_error_tokens"],2)

    def test_provider_calibration_is_not_used_to_adjust_budget_limits(self):
        self.budgets.set_limit(owner_id="FGT",dimension="provider",scope_id="local-model",
            period="2026-11-25",max_units=100)
        self.budgets.record_provider_usage_evidence(owner_id="FGT",
            evidence_id="usage-004",provider="local-model",model_id="model-v1",
            evidence_ref="provider-export:004",evidence_sha256="d"*64,
            estimated_input_tokens=10,estimated_output_tokens=5,
            reported_input_tokens=90,reported_output_tokens=10,
            observed_at="2026-11-25T10:00:00Z")
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT max_units FROM resource_budget_limits WHERE dimension='provider' AND scope_id='local-model' AND period='2026-11-25'").fetchone()
        self.assertEqual(row[0],100)


    def test_concurrent_reservations_cannot_oversubscribe_shared_budget(self):
        self.configure(limit=100)
        barrier = threading.Barrier(8)
        outcomes = []
        outcome_lock = threading.Lock()

        def reserve(index):
            barrier.wait(timeout=10)
            try:
                result = self.budgets.reserve(request_id=f"parallel-{index}",
                    actor_id="agent-1", **self.scopes, period="2026-11-24",
                    estimated_units=30)
                outcome = ("reserved", result["request_id"])
            except ResourceBudgetDenied:
                outcome = ("denied", index)
            with outcome_lock:
                outcomes.append(outcome)

        threads = [threading.Thread(target=reserve, args=(i,)) for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=15)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(kind == "reserved" for kind, _ in outcomes), 3)
        self.assertEqual(sum(kind == "denied" for kind, _ in outcomes), 5)
        with sqlite3.connect(self.db) as db:
            rows = db.execute("""SELECT COUNT(*),SUM(reserved_units)
                FROM resource_budget_reservations
                WHERE period='2026-11-24' AND status='RESERVED'""").fetchone()
            events = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='resource_budget.reserved'""").fetchone()[0]
        self.assertEqual(rows, (3, 90))
        self.assertEqual(events, 3)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_multiprocess_reservations_cannot_oversubscribe_shared_budget(self):
        self.configure(limit=100)
        context = multiprocessing.get_context("spawn")
        process_count = 6
        barrier = context.Barrier(process_count)
        results = context.Queue()
        processes = [context.Process(target=_reserve_budget_in_process,
            args=(str(self.db), barrier, results, index)) for index in range(process_count)]
        try:
            for process in processes:
                process.start()
            for process in processes:
                process.join(timeout=30)
            alive = [process for process in processes if process.is_alive()]
            for process in alive:
                process.terminate()
            for process in alive:
                process.join(timeout=5)
            self.assertEqual(alive, [], "a reservation process did not terminate")
            self.assertEqual([process.exitcode for process in processes], [0] * process_count)
            outcomes = [results.get(timeout=5) for _ in range(process_count)]
        finally:
            for process in processes:
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=5)
            results.close()
            results.join_thread()
        self.assertFalse(any(item[0] == "ERROR" for item in outcomes), outcomes)
        self.assertEqual(sum(item[0] == "RESERVED" for item in outcomes), 3, outcomes)
        self.assertEqual(sum(item[0] == "DENIED" for item in outcomes), 3, outcomes)
        with sqlite3.connect(self.db) as db:
            row = db.execute("""SELECT COUNT(*), SUM(reserved_units)
                FROM resource_budget_reservations WHERE period='2026-11-24'
                AND status='RESERVED'""").fetchone()
            events = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='resource_budget.reserved'""").fetchone()[0]
        self.assertEqual(row, (3, 90))
        self.assertEqual(events, 3)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_process_termination_recovers_budget_transaction_at_audit_boundaries(self):
        self.configure(limit=100)
        context = multiprocessing.get_context("spawn")
        crash_points = (("before_audit_append", 73),
                        ("after_audit_append_before_commit", 74))
        for crash_point, expected_exit in crash_points:
            request_id = "crash-" + crash_point
            process = context.Process(target=_crash_during_budget_reservation,
                args=(str(self.db), request_id, crash_point))
            process.start()
            process.join(timeout=20)
            if process.is_alive():
                process.terminate()
                process.join(timeout=5)
                self.fail(f"crash-injection child did not terminate at {crash_point}")
            self.assertEqual(process.exitcode, expected_exit, crash_point)
            # Reopening forces SQLite WAL/journal recovery after abrupt process exit.
            with sqlite3.connect(self.db, timeout=10) as db:
                integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
                reservation_count = db.execute("""SELECT COUNT(*) FROM resource_budget_reservations
                    WHERE request_id=?""", (request_id,)).fetchone()[0]
                event_count = db.execute("""SELECT COUNT(*) FROM ledger_events
                    WHERE event_type='resource_budget.reserved' AND aggregate_id=?""",
                    (request_id,)).fetchone()[0]
            self.assertEqual(integrity, "ok", crash_point)
            self.assertEqual(reservation_count, 0, crash_point)
            self.assertEqual(event_count, 0, crash_point)
            self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_reservation_and_ledger_event_roll_back_together_when_audit_append_fails(self):
        self.configure(limit=100)
        original = self.ledger.append_in_transaction

        def fail_reservation_event(db, **kwargs):
            if kwargs.get("event_type") == "resource_budget.reserved":
                raise OSError("injected ledger write failure")
            return original(db, **kwargs)

        self.ledger.append_in_transaction = fail_reservation_event
        with self.assertRaisesRegex(OSError, "injected ledger write failure"):
            self.reserve(request_id="audit-failure-reservation", units=30)
        self.ledger.append_in_transaction = original
        with sqlite3.connect(self.db) as db:
            reservation_count = db.execute("""SELECT COUNT(*) FROM resource_budget_reservations
                WHERE request_id='audit-failure-reservation'""").fetchone()[0]
            event_count = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='resource_budget.reserved'
                AND aggregate_id='audit-failure-reservation'""").fetchone()[0]
        self.assertEqual(reservation_count, 0)
        self.assertEqual(event_count, 0)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_concurrent_same_idempotency_key_creates_one_reservation_and_one_event(self):
        self.configure(limit=100)
        barrier = threading.Barrier(8)
        outcomes = []
        errors = []
        lock = threading.Lock()

        def reserve():
            try:
                barrier.wait(timeout=10)
                result = self.reserve(request_id="parallel-idempotent", units=30)
                with lock:
                    outcomes.append(result["status"])
            except Exception as exc:
                with lock:
                    errors.append(exc)

        threads = [threading.Thread(target=reserve) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=15)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(errors, [])
        self.assertEqual(outcomes, ["RESERVED"] * 8)
        with sqlite3.connect(self.db) as db:
            reservations = db.execute("""SELECT COUNT(*) FROM resource_budget_reservations
                WHERE request_id='parallel-idempotent'""").fetchone()[0]
            events = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='resource_budget.reserved'
                AND aggregate_id='parallel-idempotent'""").fetchone()[0]
        self.assertEqual(reservations, 1)
        self.assertEqual(events, 1)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_concurrent_legacy_budget_schema_upgrade_is_serialized(self):
        with sqlite3.connect(self.db) as db:
            db.execute("DROP TABLE resource_budget_reservations")
            db.execute("DROP TABLE resource_dimension_reservations")
            db.execute("""CREATE TABLE resource_budget_reservations (
                request_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, task_id TEXT NOT NULL,
                agent_id TEXT NOT NULL, provider TEXT NOT NULL, department TEXT NOT NULL,
                period TEXT NOT NULL, dimensions_json TEXT NOT NULL, reserved_units INTEGER NOT NULL,
                actual_units INTEGER, status TEXT NOT NULL, overrun INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL, settled_at TEXT)""")
            db.execute("""CREATE TABLE resource_dimension_reservations (
                request_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, dimension TEXT NOT NULL,
                scope_id TEXT NOT NULL, correlation_id TEXT NOT NULL, period TEXT NOT NULL,
                reserved_units INTEGER NOT NULL, actual_units INTEGER,
                status TEXT NOT NULL CHECK(status IN ('RESERVED','SETTLED','RELEASED')),
                overrun INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, settled_at TEXT)""")
        barrier = threading.Barrier(6)
        errors = []
        lock = threading.Lock()

        def initialize():
            try:
                barrier.wait(timeout=10)
                ResourceBudgetLedger(self.db, self.ledger, owner_id="FGT")
            except Exception as exc:
                with lock:
                    errors.append(exc)

        threads = [threading.Thread(target=initialize) for _ in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=15)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(errors, [])
        with sqlite3.connect(self.db) as db:
            primary = {row[1] for row in db.execute("PRAGMA table_info(resource_budget_reservations)")}
            auxiliary = {row[1] for row in db.execute("PRAGMA table_info(resource_dimension_reservations)")}
        self.assertIn("actual_is_estimate", primary)
        self.assertIn("actual_is_estimate", auxiliary)

    def test_sqlite_wal_backup_restore_preserves_budget_state_and_ledger_chain(self):
        self.configure(limit=100)
        self.reserve(request_id="backup-reservation", units=37)
        backup_path = Path(self.tmp.name) / "wi-backup.sqlite3"
        restored_path = Path(self.tmp.name) / "wi-restored.sqlite3"

        # sqlite3.Connection.backup includes committed pages from the live WAL.
        with sqlite3.connect(self.db) as source, sqlite3.connect(backup_path) as backup:
            source.backup(backup)
        with sqlite3.connect(backup_path) as backup, sqlite3.connect(restored_path) as restored:
            backup.backup(restored)

        restored_ledger = EventLedger(restored_path)
        self.assertEqual(restored_ledger.verify_chain(), (True, None))
        with sqlite3.connect(restored_path) as db:
            integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
            reservation = db.execute("""SELECT status,reserved_units,actual_units
                FROM resource_budget_reservations WHERE request_id=?""",
                ("backup-reservation",)).fetchone()
            event_count = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE aggregate_id='backup-reservation'
                AND event_type='resource_budget.reserved'""").fetchone()[0]
        self.assertEqual(integrity, "ok")
        self.assertEqual(reservation, ("RESERVED", 37, None))
        self.assertEqual(event_count, 1)
        restored_budgets = ResourceBudgetLedger(restored_path, restored_ledger, owner_id="FGT")
        outstanding = restored_budgets.list_outstanding(owner_id="FGT")
        self.assertEqual(outstanding["count"], 1)
        self.assertEqual(outstanding["reservations"][0]["request_id"], "backup-reservation")

    def test_owner_configured_budget_alert_thresholds_evaluate_utilization(self):
        self.configure(limit=100)
        self.budgets.set_alert_policy(owner_id="FGT",dimension="provider",
            scope_id="local-model",period="2026-11-24",
            warning_percent=70,critical_percent=90)
        self.reserve(units=75)
        report=self.budgets.evaluate_alerts(owner_id="FGT",period="2026-11-24")
        alert=next(item for item in report["alerts"] if item["dimension"]=="provider")
        self.assertEqual(alert["level"],"WARNING")
        self.assertEqual(alert["used_units"],75)
        self.assertEqual(alert["unit"],"inference_tokens")
        self.assertTrue(report["unconfigured_scopes_are_silent"])

    def test_alert_policy_requires_owner_existing_limit_and_ordered_thresholds(self):
        with self.assertRaises(PermissionError):
            self.budgets.set_alert_policy(owner_id="agent-1",dimension="provider",
                scope_id="local-model",period="2026-11-24",
                warning_percent=70,critical_percent=90)
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.set_alert_policy(owner_id="FGT",dimension="provider",
                scope_id="missing",period="2026-11-24",
                warning_percent=70,critical_percent=90)
        self.configure(limit=100)
        with self.assertRaises(ValueError):
            self.budgets.set_alert_policy(owner_id="FGT",dimension="provider",
                scope_id="local-model",period="2026-11-24",
                warning_percent=90,critical_percent=70)

    def test_critical_alert_uses_settled_usage_and_releases_do_not_count(self):
        self.configure(limit=100)
        self.budgets.set_alert_policy(owner_id="FGT",dimension="agent",
            scope_id="agent-1",period="2026-11-24",
            warning_percent=50,critical_percent=80)
        self.reserve(units=90)
        self.budgets.settle(request_id="request-1",actor_id="agent-1",actual_units=85)
        report=self.budgets.evaluate_alerts(owner_id="FGT",period="2026-11-24")
        alert=next(item for item in report["alerts"] if item["dimension"]=="agent")
        self.assertEqual(alert["level"],"CRITICAL")
        self.assertEqual(alert["used_units"],85)

    def test_compute_budget_unit_is_not_mislabeled_as_inference_tokens(self):
        self.assertEqual(self.budgets.DIMENSION_UNITS["compute"], "inference_token_equivalents")
        self.assertEqual(self.budgets.DIMENSION_UNITS["tool"], "owner_defined_operation_units")
        self.assertEqual(self.budgets.DIMENSION_UNITS["storage"], "plaintext_bytes")


    def test_primary_settlement_and_release_are_bound_to_reserving_actor(self):
        self.configure()
        self.reserve()
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.settle(request_id="request-1", actor_id="agent-2", actual_units=10)
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.release(request_id="request-1", actor_id="agent-2",
                reason_code="not_owner")
        self.assertEqual(self.budgets.summary(owner_id="FGT",period="2026-11-24")
            ["primary_scopes"][0]["outstanding_units"],40)

    def test_owner_can_reconcile_estimate_but_keeps_it_visible_until_measured_usage(self):
        self.configure()
        self.reserve(request_id="interrupted-primary",units=37)
        with self.assertRaises(PermissionError):
            self.budgets.list_outstanding(owner_id="agent-1")
        pending=self.budgets.list_outstanding(owner_id="FGT",period="2026-11-24")
        self.assertEqual(pending["count"],1)
        self.assertEqual(pending["reservations"][0]["request_id"],"interrupted-primary")
        result=self.budgets.reconcile_reservation(owner_id="FGT",
            reservation_type="PRIMARY",request_id="interrupted-primary",
            disposition="SETTLE_AT_RESERVED_ESTIMATE",evidence_ref="incident:runtime-crash-01")
        self.assertEqual(result["status"],"SETTLED")
        self.assertTrue(result["accounted_units_are_estimated"])
        self.assertEqual(result["accounted_units"],37)
        # A reservation settled only at its estimate is accounted, but remains visible
        # as unresolved until measured usage or confirmed non-use is evidenced.
        outstanding=self.budgets.list_outstanding(owner_id="FGT")
        self.assertEqual(outstanding["count"],1)
        self.assertEqual(outstanding["reservations"][0]["status"],"SETTLED")
        self.assertTrue(outstanding["reservations"][0]["actual_is_estimate"])
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT status,actual_units,actual_is_estimate FROM resource_budget_reservations WHERE request_id=?",
                ("interrupted-primary",)).fetchone()
        self.assertEqual(row,("SETTLED",37,1))
        repeated=self.budgets.reconcile_reservation(owner_id="FGT",
            reservation_type="PRIMARY",request_id="interrupted-primary",
            disposition="SETTLE_AT_RESERVED_ESTIMATE",evidence_ref="incident:runtime-crash-01")
        self.assertEqual(repeated["status"],"RECONCILED")
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.reconcile_reservation(owner_id="FGT",
                reservation_type="PRIMARY",request_id="interrupted-primary",
                disposition="RELEASE_CONFIRMED_UNUSED",evidence_ref="incident:runtime-crash-01")

    def test_reconciliation_rolls_back_reservation_and_audit_on_ledger_failure(self):
        self.configure()
        self.reserve(request_id="reconcile-rollback",units=19)
        original=self.ledger.append_in_transaction
        def fail_reconciliation_event(db, **kwargs):
            if kwargs.get("event_type") == "resource_budget.reservation_reconciled":
                raise OSError("ledger unavailable")
            return original(db, **kwargs)
        self.ledger.append_in_transaction=fail_reconciliation_event
        with self.assertRaises(OSError):
            self.budgets.reconcile_reservation(owner_id="FGT",
                reservation_type="PRIMARY",request_id="reconcile-rollback",
                disposition="SETTLE_AT_RESERVED_ESTIMATE",evidence_ref="incident:rollback-test")
        self.ledger.append_in_transaction=original
        with sqlite3.connect(self.db) as db:
            reservation=db.execute("SELECT status,actual_units FROM resource_budget_reservations WHERE request_id=?",
                ("reconcile-rollback",)).fetchone()
            reconciliations=db.execute("SELECT COUNT(*) FROM resource_budget_reconciliations WHERE request_id=?",
                ("reconcile-rollback",)).fetchone()[0]
        self.assertEqual(reservation,("RESERVED",None))
        self.assertEqual(reconciliations,0)

    def test_reconciliation_replay_rejects_reservation_state_drift(self):
        self.configure()
        self.reserve(request_id="reconcile-state-drift",units=23)
        self.budgets.reconcile_reservation(owner_id="FGT",reservation_type="PRIMARY",
            request_id="reconcile-state-drift",disposition="SETTLE_AT_RESERVED_ESTIMATE",
            evidence_ref="incident:state-drift")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_budget_reservations SET actual_units=22 WHERE request_id=?",
                ("reconcile-state-drift",))
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.reconcile_reservation(owner_id="FGT",reservation_type="PRIMARY",
                request_id="reconcile-state-drift",disposition="SETTLE_AT_RESERVED_ESTIMATE",
                evidence_ref="incident:state-drift")

    def test_owner_can_release_auxiliary_reservation_only_with_evidence(self):
        self.budgets.set_limit(owner_id="FGT",dimension="tool",scope_id="browser",
            period="2026-11-25",max_units=10)
        self.budgets.reserve_auxiliary(request_id="interrupted-tool",actor_id="agent-1",
            dimension="tool",scope_id="browser",correlation_id="mission-1",
            period="2026-11-25",estimated_units=4)
        with self.assertRaises(ValueError):
            self.budgets.reconcile_reservation(owner_id="FGT",reservation_type="AUXILIARY",
                request_id="interrupted-tool",disposition="RELEASE_CONFIRMED_UNUSED",evidence_ref="")
        result=self.budgets.reconcile_reservation(owner_id="FGT",reservation_type="AUXILIARY",
            request_id="interrupted-tool",disposition="RELEASE_CONFIRMED_UNUSED",
            evidence_ref="provider-audit:request-never-dispatched")
        self.assertEqual(result["status"],"RELEASED")
        self.assertEqual(self.budgets.list_outstanding(owner_id="FGT")["count"],0)

    def test_evidenced_usage_reconciliation_requires_units_and_is_immutable(self):
        self.budgets.set_limit(owner_id="FGT",dimension="compute",scope_id="cpu",
            period="2026-11-25",max_units=20)
        self.budgets.reserve_auxiliary(request_id="compute-interrupted",actor_id="agent-1",
            dimension="compute",scope_id="cpu",correlation_id="task-1",
            period="2026-11-25",estimated_units=8)
        with self.assertRaises(ValueError):
            self.budgets.reconcile_reservation(owner_id="FGT",reservation_type="AUXILIARY",
                request_id="compute-interrupted",disposition="SETTLE_EVIDENCED_USAGE",
                evidence_ref="provider-usage:77")
        result=self.budgets.reconcile_reservation(owner_id="FGT",reservation_type="AUXILIARY",
            request_id="compute-interrupted",disposition="SETTLE_EVIDENCED_USAGE",
            evidence_ref="provider-usage:77",accounted_units=6)
        self.assertEqual(result["status"],"SETTLED")
        self.assertFalse(result["accounted_units_are_estimated"])
        with self.assertRaises(ResourceBudgetDenied):
            self.budgets.reconcile_reservation(owner_id="FGT",reservation_type="AUXILIARY",
                request_id="compute-interrupted",disposition="SETTLE_EVIDENCED_USAGE",
                evidence_ref="provider-usage:77",accounted_units=7)


    def test_owner_can_correct_only_estimated_settlements_after_provider_interruption(self):
        self.configure()
        self.reserve(request_id="provider-estimate-release",units=29)
        self.budgets.settle(request_id="provider-estimate-release",actor_id="agent-1",
            actual_units=29,estimated=True)
        recoverable=self.budgets.list_outstanding(owner_id="FGT",period="2026-11-24")
        self.assertEqual(recoverable["count"],1)
        self.assertEqual(recoverable["reservations"][0]["status"],"SETTLED")
        self.assertTrue(recoverable["reservations"][0]["actual_is_estimate"])
        released=self.budgets.reconcile_reservation(owner_id="FGT",
            reservation_type="PRIMARY",request_id="provider-estimate-release",
            disposition="RELEASE_CONFIRMED_UNUSED",evidence_ref="provider-audit:no-request")
        self.assertEqual(released["status"],"RELEASED")
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT status,actual_units,actual_is_estimate FROM resource_budget_reservations WHERE request_id=?",
                ("provider-estimate-release",)).fetchone()
        self.assertEqual(row,("RELEASED",None,0))

        self.budgets.set_limit(owner_id="FGT",dimension="compute",scope_id="provider",
            period="2026-11-25",max_units=100)
        self.budgets.reserve_auxiliary(request_id="provider-estimate-correct",actor_id="agent-1",
            dimension="compute",scope_id="provider",correlation_id="task-estimate",
            period="2026-11-25",estimated_units=40)
        self.budgets.settle_auxiliary(request_id="provider-estimate-correct",actor_id="agent-1",
            actual_units=40,estimated=True)
        corrected=self.budgets.reconcile_reservation(owner_id="FGT",
            reservation_type="AUXILIARY",request_id="provider-estimate-correct",
            disposition="SETTLE_EVIDENCED_USAGE",evidence_ref="provider-usage:actual-17",
            accounted_units=17)
        self.assertEqual(corrected["status"],"SETTLED")
        self.assertFalse(corrected["accounted_units_are_estimated"])
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT actual_units,actual_is_estimate FROM resource_dimension_reservations WHERE request_id=?",
                ("provider-estimate-correct",)).fetchone()
        self.assertEqual(row,(17,0))


    def test_authenticated_reconciliation_binds_owner_verification_to_write_transaction(self):
        from wi.owner_auth import OwnerSessionAuthority,OwnerAuthenticationError
        auth=OwnerSessionAuthority(b"resource-budget-owner-auth-secret-32-bytes",
            self.db,owner_id="FGT",ttl_seconds=300)
        token=auth.issue()
        self.configure()
        self.reserve(request_id="authenticated-reconcile",units=21)
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        result=self.budgets.reconcile_reservation_authenticated(owner_sessions=auth,
            owner_session=token,reservation_type="PRIMARY",request_id="authenticated-reconcile",
            disposition="SETTLE_AT_RESERVED_ESTIMATE",evidence_ref="incident:owner-auth")
        self.assertEqual(result["status"],"SETTLED")
        self.assertEqual(observed,[True])
        revoked=auth.issue()
        auth.revoke(revoked)
        with self.assertRaises(OwnerAuthenticationError):
            self.budgets.reconcile_reservation_authenticated(owner_sessions=auth,
                owner_session=revoked,reservation_type="PRIMARY",request_id="another-reservation",
                disposition="RELEASE_CONFIRMED_UNUSED",evidence_ref="incident:revoked")



    def test_owner_budget_configuration_and_evidence_use_transaction_bound_sessions(self):
        from wi.owner_auth import OwnerAuthenticationError,OwnerSessionAuthority
        auth=OwnerSessionAuthority(b"resource-budget-owner-auth-secret-32-bytes",
            self.db,owner_id="FGT",ttl_seconds=300)
        token=auth.issue()
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        self.budgets.set_limit_authenticated(owner_sessions=auth,owner_session=token,
            dimension="tool",scope_id="auth-tool",period="2026-11-25",max_units=20)
        self.budgets.set_alert_policy_authenticated(owner_sessions=auth,owner_session=token,
            dimension="tool",scope_id="auth-tool",period="2026-11-25",
            warning_percent=70,critical_percent=90)
        self.budgets.record_provider_usage_evidence_authenticated(
            owner_sessions=auth,owner_session=token,evidence_id="auth-usage-01",
            provider="local-model",model_id="model-v1",evidence_ref="provider-export:auth-01",
            evidence_sha256="e"*64,estimated_input_tokens=10,estimated_output_tokens=5,
            reported_input_tokens=11,reported_output_tokens=4,
            observed_at="2026-11-25T10:00:00Z")
        self.assertEqual(observed,[True,True,True])
        revoked=auth.issue()
        auth.revoke(revoked)
        with self.assertRaises(OwnerAuthenticationError):
            self.budgets.set_limit_authenticated(owner_sessions=auth,owner_session=revoked,
                dimension="tool",scope_id="revoked-scope",period="2026-11-25",max_units=10)
        with sqlite3.connect(self.db) as db:
            exists=db.execute("SELECT 1 FROM resource_budget_limits WHERE dimension='tool' AND scope_id='revoked-scope'").fetchone()
        self.assertIsNone(exists)



    def test_authenticated_summary_verifies_owner_inside_read_transaction(self):
        from wi.owner_auth import OwnerAuthenticationError,OwnerSessionAuthority
        auth=OwnerSessionAuthority(b"resource-budget-owner-auth-secret-32-bytes",
            self.db,owner_id="FGT",ttl_seconds=300)
        token=auth.issue()
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        result=self.budgets.summary_authenticated(owner_sessions=auth,owner_session=token)
        self.assertIn("scope_count",result)
        self.assertEqual(observed,[True])
        revoked=auth.issue()
        auth.revoke(revoked)
        with self.assertRaises(OwnerAuthenticationError):
            self.budgets.summary_authenticated(owner_sessions=auth,owner_session=revoked)

    def test_owner_budget_read_projections_revalidate_session_inside_read_transactions(self):
        from wi.owner_auth import OwnerAuthenticationError,OwnerSessionAuthority
        auth=OwnerSessionAuthority(b"resource-budget-owner-auth-secret-32-bytes",
            self.db,owner_id="FGT",ttl_seconds=300)
        token=auth.issue()
        self.configure(limit=100)
        self.reserve(request_id="read-projection-reservation",units=40)
        self.budgets.set_alert_policy_authenticated(owner_sessions=auth,owner_session=token,
            dimension="provider",scope_id="local-model",period="2026-11-24",
            warning_percent=30,critical_percent=80)
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        outstanding=self.budgets.list_outstanding_authenticated(
            owner_sessions=auth,owner_session=token,period="2026-11-24")
        alerts=self.budgets.evaluate_alerts_authenticated(
            owner_sessions=auth,owner_session=token,period="2026-11-24")
        self.assertEqual(outstanding["count"],1)
        self.assertEqual(alerts["alerts"][0]["level"],"WARNING")
        self.assertEqual(observed,[True,True])
        revoked=auth.issue()
        auth.revoke(revoked)
        with self.assertRaises(OwnerAuthenticationError):
            self.budgets.list_outstanding_authenticated(owner_sessions=auth,
                owner_session=revoked,period="2026-11-24")
        with self.assertRaises(OwnerAuthenticationError):
            self.budgets.evaluate_alerts_authenticated(owner_sessions=auth,
                owner_session=revoked,period="2026-11-24")


    def test_owner_mutation_and_read_authorities_cannot_cross_database_boundaries(self):
        from wi.owner_auth import OwnerSessionAuthority
        other_db=Path(self.tmp.name)/"other-owner.sqlite3"
        other=OwnerSessionAuthority(b"resource-budget-owner-auth-secret-32-bytes",
            other_db,owner_id="FGT",ttl_seconds=300)
        token=other.issue()
        calls=[
            lambda:self.budgets.set_limit_authenticated(owner_sessions=other,owner_session=token,
                dimension="tool",scope_id="foreign",period="2026-11-25",max_units=10),
            lambda:self.budgets.set_alert_policy_authenticated(owner_sessions=other,owner_session=token,
                dimension="tool",scope_id="foreign",period="2026-11-25",
                warning_percent=70,critical_percent=90),
            lambda:self.budgets.record_provider_usage_evidence_authenticated(
                owner_sessions=other,owner_session=token,evidence_id="foreign-evidence",
                provider="local-model",model_id="model-v1",evidence_ref="provider-export:foreign",
                evidence_sha256="f"*64,estimated_input_tokens=1,estimated_output_tokens=1,
                reported_input_tokens=1,reported_output_tokens=1,observed_at="2026-11-25T10:00:00Z"),
            lambda:self.budgets.summary_authenticated(owner_sessions=other,owner_session=token),
            lambda:self.budgets.list_outstanding_authenticated(owner_sessions=other,owner_session=token),
            lambda:self.budgets.evaluate_alerts_authenticated(owner_sessions=other,owner_session=token,
                period="2026-11-25"),
            lambda:self.budgets.reconcile_reservation_authenticated(owner_sessions=other,
                owner_session=token,reservation_type="PRIMARY",request_id="foreign",
                disposition="RELEASE_CONFIRMED_UNUSED",evidence_ref="incident:foreign"),
        ]
        for invoke in calls:
            with self.subTest(call=invoke),self.assertRaisesRegex(ValueError,"share one database"):
                invoke()


if __name__ == "__main__":
    unittest.main()
