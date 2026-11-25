import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.resource_budgets import ResourceBudgetDenied, ResourceBudgetLedger


class ResourceBudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.budgets = ResourceBudgetLedger(self.db, self.ledger, owner_id="FGT")
        self.scopes = {"provider":"local-model", "task":"task-1",
                       "agent":"agent-1", "department":"research"}

    def tearDown(self):
        self.tmp.cleanup()

    def configure(self, limit=100, period="2026-11-24"):
        for dimension, scope_id in self.scopes.items():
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


if __name__ == "__main__":
    unittest.main()
