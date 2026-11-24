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

    def test_non_owner_cannot_change_limits(self):
        with self.assertRaises(PermissionError):
            self.budgets.set_limit(owner_id="agent-1", dimension="agent",
                scope_id="agent-1", period="2026-11-24", max_units=100)


if __name__ == "__main__":
    unittest.main()
