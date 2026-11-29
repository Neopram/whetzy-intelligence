"""Tests for owner-only, evidence-backed action reconciliation."""
import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.reconciliation import ActionReconciler, ReconciliationError
from wi.ledger import EventLedger
from wi.resource_budgets import ResourceBudgetLedger


class ActionReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.db"
        with sqlite3.connect(self.db) as conn:
            conn.execute("""CREATE TABLE runtime_action_requests(
                agent_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,
                mission_id TEXT,status TEXT NOT NULL,result_json TEXT,created_at TEXT NOT NULL,
                completed_at TEXT,PRIMARY KEY(agent_id,idempotency_key))""")
            conn.execute("""INSERT INTO runtime_action_requests
                (agent_id,idempotency_key,request_hash,mission_id,status,created_at)
                VALUES('agent-a','action-key-0001','hash','mission-a','UNCERTAIN','now')""")
            conn.execute("""INSERT INTO runtime_action_requests
                (agent_id,idempotency_key,request_hash,mission_id,status,created_at)
                VALUES('agent-a','action-key-0002','hash-2','mission-a','IN_PROGRESS','now')""")
        self.ledger = EventLedger(self.db)
        self.budgets = ResourceBudgetLedger(self.db,self.ledger,owner_id="owner")
        self.budgets.set_limit(owner_id="owner",dimension="tool",scope_id="test-tool",
            period="2026-11-27",max_units=100)
        for key in ("action-key-0001","action-key-0002"):
            request_id="tool:"+hashlib.sha256(("agent-a:"+key).encode("utf-8")).hexdigest()
            self.budgets.reserve_auxiliary(request_id=request_id,actor_id="agent-a",
                dimension="tool",scope_id="test-tool",correlation_id="mission-a",
                period="2026-11-27",estimated_units=5)
        self.reconciler = ActionReconciler(self.db, owner_id="owner",ledger=self.ledger)

    def tearDown(self):
        self.temp.cleanup()

    def test_authenticated_owner_session_can_reconcile(self):
        from wi.owner_auth import OwnerSessionAuthority
        auth = OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            self.db, owner_id="owner", ttl_seconds=300)
        result = self.reconciler.resolve_authenticated(owner_sessions=auth,
            owner_session=auth.issue(), agent_id="agent-a", idempotency_key="action-key-0001",
            decision="CONFIRMED_COMPLETED", evidence_ref="provider:verified-receipt")
        self.assertEqual(result["status"], "RECONCILED_COMPLETED")

    def test_authenticated_reconciliation_verifies_owner_inside_write_transaction(self):
        from wi.owner_auth import OwnerSessionAuthority
        auth = OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            self.db, owner_id="owner", ttl_seconds=300)
        token = auth.issue()
        original_verify = auth.verify
        observed = []

        def verify_in_transaction(value, *, _connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original_verify(value, _connection=_connection)

        auth.verify = verify_in_transaction
        result = self.reconciler.resolve_authenticated(owner_sessions=auth,
            owner_session=token, agent_id="agent-a", idempotency_key="action-key-0001",
            decision="CONFIRMED_COMPLETED", evidence_ref="provider:transaction-bound-receipt")
        self.assertEqual(result["status"], "RECONCILED_COMPLETED")
        self.assertEqual(observed, [True])

    def test_revoked_owner_session_cannot_reconcile(self):
        from wi.owner_auth import OwnerSessionAuthority, OwnerAuthenticationError
        auth = OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            self.db, owner_id="owner", ttl_seconds=300)
        token = auth.issue()
        auth.revoke(token)
        with self.assertRaises(OwnerAuthenticationError):
            self.reconciler.resolve_authenticated(owner_sessions=auth, owner_session=token,
                agent_id="agent-a", idempotency_key="action-key-0001",
                decision="CONFIRMED_COMPLETED", evidence_ref="provider:receipt")

    def test_only_owner_can_reconcile(self):
        with self.assertRaises(PermissionError):
            self.reconciler.resolve(agent_id="agent-a", idempotency_key="action-key-0001",
                decision="CONFIRMED_COMPLETED", evidence_ref="provider:receipt-1", owner_id="agent-a")

    def test_confirmed_completed_is_terminal_and_never_replayed(self):
        result = self.reconciler.resolve(agent_id="agent-a", idempotency_key="action-key-0001",
            decision="CONFIRMED_COMPLETED", evidence_ref="provider:receipt-1", owner_id="owner")
        self.assertEqual(result["status"], "RECONCILED_COMPLETED")
        self.assertEqual(result["budget_disposition"], "SETTLED")
        self.assertFalse(result["automatic_replay"])
        request_id="tool:"+hashlib.sha256(b"agent-a:action-key-0001").hexdigest()
        with sqlite3.connect(self.db) as db:
            budget=db.execute("SELECT status,actual_units,actual_is_estimate FROM resource_dimension_reservations WHERE request_id=?",
                (request_id,)).fetchone()
        self.assertEqual(budget,("SETTLED",5,1))
        with self.assertRaises(ReconciliationError):
            self.reconciler.resolve(agent_id="agent-a", idempotency_key="action-key-0001",
                decision="CONFIRMED_NOT_EXECUTED", evidence_ref="provider:receipt-2", owner_id="owner")

    def test_confirmed_not_executed_does_not_queue_or_replay(self):
        request_id="tool:"+hashlib.sha256(b"agent-a:action-key-0001").hexdigest()
        self.budgets.settle_auxiliary(request_id=request_id,actor_id="agent-a",
            actual_units=5,estimated=True)
        result = self.reconciler.resolve(agent_id="agent-a", idempotency_key="action-key-0001",
            decision="CONFIRMED_NOT_EXECUTED", evidence_ref="provider:status-not-found", owner_id="owner")
        self.assertEqual(result["status"], "RECONCILED_NOT_EXECUTED")
        self.assertEqual(result["budget_disposition"], "RELEASED")
        self.assertFalse(result["automatic_replay"])
        request_id="tool:"+hashlib.sha256(b"agent-a:action-key-0001").hexdigest()
        with sqlite3.connect(self.db) as db:
            budget=db.execute("SELECT status FROM resource_dimension_reservations WHERE request_id=?",
                (request_id,)).fetchone()
        self.assertEqual(budget,("RELEASED",))

    def test_in_progress_can_only_be_marked_unresolved(self):
        with self.assertRaises(ReconciliationError):
            self.reconciler.resolve(agent_id="agent-a", idempotency_key="action-key-0002",
                decision="CONFIRMED_COMPLETED", evidence_ref="evidence:1", owner_id="owner")
        result = self.reconciler.resolve(agent_id="agent-a", idempotency_key="action-key-0002",
            decision="UNRESOLVED", evidence_ref="investigation:open", owner_id="owner")
        self.assertEqual(result["status"], "UNCERTAIN")
        resolved=self.reconciler.resolve(agent_id="agent-a",idempotency_key="action-key-0002",
            decision="CONFIRMED_COMPLETED",evidence_ref="provider:receipt-after-investigation",
            owner_id="owner")
        self.assertEqual(resolved["status"],"RECONCILED_COMPLETED")
        self.assertEqual(resolved["budget_disposition"],"SETTLED")

    def test_unresolved_history_is_append_only_and_can_later_be_resolved(self):
        self.reconciler.resolve(agent_id="agent-a", idempotency_key="action-key-0001",
            decision="UNRESOLVED", evidence_ref="case:opened", owner_id="owner")
        self.reconciler.resolve(agent_id="agent-a", idempotency_key="action-key-0001",
            decision="CONFIRMED_COMPLETED", evidence_ref="provider:receipt-1", owner_id="owner")
        history = self.reconciler.history(agent_id="agent-a", idempotency_key="action-key-0001",
            owner_id="owner")
        self.assertEqual([row["decision"] for row in history],
            ["UNRESOLVED", "CONFIRMED_COMPLETED"])

    def test_unknown_action_and_missing_evidence_are_rejected(self):
        with self.assertRaises(KeyError):
            self.reconciler.resolve(agent_id="agent-a", idempotency_key="missing-key-01",
                decision="UNRESOLVED", evidence_ref="case:1", owner_id="owner")
        with self.assertRaises(ValueError):
            self.reconciler.resolve(agent_id="agent-a", idempotency_key="action-key-0001",
                decision="UNRESOLVED", evidence_ref=" ", owner_id="owner")

    def test_non_owner_cannot_read_history(self):
        with self.assertRaises(PermissionError):
            self.reconciler.history(agent_id="agent-a", idempotency_key="action-key-0001",
                owner_id="agent-a")


    def test_action_resolution_fails_closed_without_shared_event_ledger(self):
        reconciler=ActionReconciler(self.db,owner_id="owner",ledger=None)
        with self.assertRaises(ReconciliationError):
            reconciler.resolve(agent_id="agent-a",idempotency_key="action-key-0001",
                decision="CONFIRMED_COMPLETED",evidence_ref="provider:receipt",
                owner_id="owner")
        with sqlite3.connect(self.db) as db:
            action=db.execute("SELECT status FROM runtime_action_requests WHERE idempotency_key=?",
                ("action-key-0001",)).fetchone()
            budget_id="tool:"+hashlib.sha256(b"agent-a:action-key-0001").hexdigest()
            budget=db.execute("SELECT status FROM resource_dimension_reservations WHERE request_id=?",
                (budget_id,)).fetchone()
            audit=db.execute("SELECT COUNT(*) FROM runtime_reconciliation_audit WHERE idempotency_key=?",
                ("action-key-0001",)).fetchone()[0]
        self.assertEqual(action,("UNCERTAIN",))
        self.assertEqual(budget,("RESERVED",))
        self.assertEqual(audit,0)


    def test_owner_inventory_lists_only_in_progress_or_uncertain_actions(self):
        rows=self.reconciler.list_unresolved(owner_id="owner")
        self.assertEqual({row["idempotency_key"] for row in rows},
            {"action-key-0001","action-key-0002"})
        with self.assertRaises(PermissionError):
            self.reconciler.list_unresolved(owner_id="agent-a")


    def test_confirmed_non_execution_preserves_measured_tool_resource_usage(self):
        request_id="tool:"+hashlib.sha256(b"agent-a:action-key-0002").hexdigest()
        self.budgets.settle_auxiliary(request_id=request_id,actor_id="agent-a",
            actual_units=3,estimated=False)
        self.reconciler.resolve(agent_id="agent-a",idempotency_key="action-key-0002",
            decision="UNRESOLVED",evidence_ref="investigation:started",owner_id="owner")
        result=self.reconciler.resolve(agent_id="agent-a",idempotency_key="action-key-0002",
            decision="CONFIRMED_NOT_EXECUTED",evidence_ref="provider-audit:no-side-effect",
            owner_id="owner")
        self.assertEqual(result["status"],"RECONCILED_NOT_EXECUTED")
        self.assertEqual(result["budget_disposition"],"SETTLED")
        with sqlite3.connect(self.db) as db:
            budget=db.execute("SELECT status,actual_units,actual_is_estimate FROM resource_dimension_reservations WHERE request_id=?",
                (request_id,)).fetchone()
        self.assertEqual(budget,("SETTLED",3,0))


    def test_action_and_tool_budget_reconciliation_roll_back_together_on_ledger_failure(self):
        original=self.ledger.append_in_transaction
        def fail_reconciliation_event(db,**kwargs):
            if kwargs.get("event_type") in {"runtime.action.reconciled","resource_budget.reservation_reconciled"}:
                raise OSError("ledger unavailable")
            return original(db,**kwargs)
        self.ledger.append_in_transaction=fail_reconciliation_event
        with self.assertRaises(OSError):
            self.reconciler.resolve(agent_id="agent-a",idempotency_key="action-key-0001",
                decision="CONFIRMED_COMPLETED",evidence_ref="provider:receipt-rollback",
                owner_id="owner")
        with sqlite3.connect(self.db) as db:
            action=db.execute("SELECT status FROM runtime_action_requests WHERE idempotency_key=?",
                ("action-key-0001",)).fetchone()
            budget_id="tool:"+hashlib.sha256(b"agent-a:action-key-0001").hexdigest()
            budget=db.execute("SELECT status FROM resource_dimension_reservations WHERE request_id=?",
                (budget_id,)).fetchone()
            audit=db.execute("SELECT COUNT(*) FROM runtime_reconciliation_audit WHERE idempotency_key=?",
                ("action-key-0001",)).fetchone()[0]
            reconciliations=db.execute("SELECT COUNT(*) FROM resource_budget_reconciliations WHERE request_id=?",
                (budget_id,)).fetchone()[0]
        self.assertEqual(action,("UNCERTAIN",))
        self.assertEqual(budget,("RESERVED",))
        self.assertEqual(audit,0)
        self.assertEqual(reconciliations,0)


    def test_authenticated_history_and_inventory_verify_inside_read_transaction(self):
        from wi.owner_auth import OwnerSessionAuthority
        auth=OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            self.db,owner_id="owner",ttl_seconds=300)
        token=auth.issue()
        observed=[]
        original=auth.verify
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        self.reconciler.resolve(agent_id="agent-a",idempotency_key="action-key-0001",
            decision="UNRESOLVED",evidence_ref="case:opened",owner_id="owner")
        history=self.reconciler.history_authenticated(owner_sessions=auth,
            owner_session=token,agent_id="agent-a",idempotency_key="action-key-0001")
        unresolved=self.reconciler.list_unresolved_authenticated(owner_sessions=auth,
            owner_session=token)
        self.assertEqual(len(history),1)
        self.assertIn("action-key-0001",[row["idempotency_key"] for row in unresolved])
        self.assertEqual(observed,[True,True])

    def test_revoked_owner_session_cannot_read_action_inventory_or_history(self):
        from wi.owner_auth import OwnerSessionAuthority,OwnerAuthenticationError
        auth=OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            self.db,owner_id="owner",ttl_seconds=300)
        token=auth.issue()
        auth.revoke(token)
        with self.assertRaises(OwnerAuthenticationError):
            self.reconciler.list_unresolved_authenticated(owner_sessions=auth,owner_session=token)
        with self.assertRaises(OwnerAuthenticationError):
            self.reconciler.history_authenticated(owner_sessions=auth,owner_session=token,
                agent_id="agent-a",idempotency_key="action-key-0001")



if __name__ == "__main__":
    unittest.main()
