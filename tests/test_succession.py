"""Tests for the evidence-gated Agent Succession Engine."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.succession import SuccessionRegistry


class SuccessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.registry = SuccessionRegistry(self.db, self.ledger, owner_id="owner")
        self.registry.create_role(role_id="role:director", title="Division Director",
                                  department="whetzy", incumbent_agent_id="agent:alpha",
                                  criticality="critical", actor_id="owner")
        self.registry.add_candidate(role_id="role:director",
                                    candidate_agent_id="agent:beta", actor_id="owner")

    def tearDown(self):
        self.temp.cleanup()

    def test_candidate_is_not_ready_until_independently_assessed(self):
        with self.assertRaises(ValueError):
            self.registry.appoint_successor(role_id="role:director",
                                            candidate_agent_id="agent:beta",
                                            owner_id="owner", approval_ref="approval:1")
        assessed = self.registry.assess_readiness(
            role_id="role:director", candidate_agent_id="agent:beta",
            evidence_refs=["golden-task:1", "handover:1"], sample_size=2,
            assessor_id="independent-auditor", runtime_version="model:v2",
            result="PASS", actor_id="independent-auditor")
        self.assertEqual(assessed["candidates"][0]["status"], "READY")

    def test_owner_ratification_required_and_permissions_remain_separate(self):
        self.registry.assess_readiness(
            role_id="role:director", candidate_agent_id="agent:beta",
            evidence_refs=["golden-task:1"], sample_size=1,
            assessor_id="independent-auditor", runtime_version="model:v2",
            result="PASS", actor_id="independent-auditor")
        with self.assertRaises(PermissionError):
            self.registry.appoint_successor(role_id="role:director",
                                            candidate_agent_id="agent:beta",
                                            owner_id="agent:alpha", approval_ref="approval:1")
        result = self.registry.appoint_successor(
            role_id="role:director", candidate_agent_id="agent:beta",
            owner_id="owner", approval_ref="approval:1")
        self.assertEqual(result["incumbent_agent_id"], "agent:beta")
        self.assertIn("permissions must be provisioned separately", result["note"])

    def test_standalone_role_write_rolls_back_when_ledger_append_fails(self):
        original=self.ledger.append_in_transaction
        def fail_append(*args,**kwargs):
            raise RuntimeError("injected ledger failure")
        self.ledger.append_in_transaction=fail_append
        with self.assertRaisesRegex(RuntimeError,"injected ledger failure"):
            self.registry.create_role(role_id="role:rollback",title="Rollback",
                department="whetzy",incumbent_agent_id="agent:alpha",
                criticality="high",actor_id="owner")
        self.ledger.append_in_transaction=original
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM succession_roles WHERE role_id='role:rollback'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='succession.role.registered' AND aggregate_id='role:rollback'").fetchone()[0],0)

    def test_transactional_helpers_require_active_transaction_on_registry_database(self):
        other_db=Path(self.temp.name)/"other.sqlite3"
        with sqlite3.connect(self.db) as db:
            with self.assertRaisesRegex(ValueError,"active caller-owned transaction"):
                self.registry.create_role_in_transaction(db,role_id="role:no-tx",
                    title="No Tx",department="whetzy",incumbent_agent_id="agent:alpha",
                    criticality="high",actor_id="owner")
        with sqlite3.connect(other_db) as db:
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaisesRegex(ValueError,"share one database"):
                self.registry.create_role_in_transaction(db,role_id="role:wrong-db",
                    title="Wrong DB",department="whetzy",incumbent_agent_id="agent:alpha",
                    criticality="high",actor_id="owner")
            db.rollback()

    def test_self_assessment_and_missing_evidence_are_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.assess_readiness(
                role_id="role:director", candidate_agent_id="agent:beta",
                evidence_refs=["x"], sample_size=1, assessor_id="agent:beta",
                runtime_version="model:v2", result="PASS", actor_id="agent:beta")
        with self.assertRaises(ValueError):
            self.registry.assess_readiness(
                role_id="role:director", candidate_agent_id="agent:beta",
                evidence_refs=[], sample_size=1, assessor_id="auditor",
                runtime_version="model:v2", result="PASS", actor_id="auditor")


if __name__ == "__main__":
    unittest.main()
