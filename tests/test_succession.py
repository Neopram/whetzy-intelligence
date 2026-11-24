"""Tests for the evidence-gated Agent Succession Engine."""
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
