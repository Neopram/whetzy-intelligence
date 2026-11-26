"""Tests for the independent, non-financial WI Merit Engine."""
import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.merit import MeritEngine


class MeritEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.rubric = Path(self.temp.name) / "rubric.json"
        self.rubric.write_text(
            '{"schema_version":"1.0.0","weights":{"correctness":0.3,"reproducibility":0.2,'
            '"robustness":0.2,"error_detection":0.15,"collaboration":0.1,"efficiency":0.05},'
            '"tiers":{"RECOGNIZED":0,"BRONZE":0.7,"SILVER":0.8,"GOLD":0.9,"DIAMOND":0.95},'
            '"invalidating_flags":["fabricated_evidence"],"non_financial_only":true,'
            '"never_grants_permissions":true}',
            encoding="utf-8")
        self.engine = MeritEngine(self.ledger, self.rubric)
        self.dimensions = {"correctness": 1, "reproducibility": 1, "robustness": 1,
                           "error_detection": 1, "collaboration": 1, "efficiency": 1}

    def tearDown(self):
        self.temp.cleanup()

    def test_high_quality_evidence_gets_non_financial_recognition(self):
        result = self.engine.assess(agent_id="agent-a", evaluator_id="auditor",
                                    actor_version="model:v1", department="core",
                                    evidence_refs=["test-report:1"], sample_size=10,
                                    dimensions=self.dimensions)
        self.assertEqual(result["tier"], "DIAMOND")
        self.assertEqual(result["non_financial_points"], 100)
        self.assertFalse(result["permissions_changed"])

    def test_self_assessment_is_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.assess(agent_id="agent-a", evaluator_id="agent-a",
                               actor_version="model:v1", department="core",
                               evidence_refs=["test-report:1"], sample_size=1,
                               dimensions=self.dimensions)

    def test_integrity_violation_voids_recognition(self):
        result = self.engine.assess(agent_id="agent-a", evaluator_id="auditor",
                                    actor_version="model:v1", department="core",
                                    evidence_refs=["test-report:1"], sample_size=10,
                                    dimensions=self.dimensions,
                                    integrity_flags=["fabricated_evidence"])
        self.assertEqual(result["tier"], "VOID")
        self.assertEqual(result["non_financial_points"], 0)

    def test_every_dimension_and_evidence_are_required(self):
        with self.assertRaises(ValueError):
            self.engine.assess(agent_id="agent-a", evaluator_id="auditor",
                               actor_version="model:v1", department="core",
                               evidence_refs=[], sample_size=1, dimensions=self.dimensions)
        with self.assertRaises(ValueError):
            self.engine.assess(agent_id="agent-a", evaluator_id="auditor",
                               actor_version="model:v1", department="core",
                               evidence_refs=["evidence:1"], sample_size=1,
                               dimensions={"correctness": 1})


if __name__ == "__main__":
    unittest.main()
