import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.read_only_pilot import ReadOnlyPilot


class ReadOnlyPilotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.pilot = ReadOnlyPilot(self.db, self.ledger, owner_id="FGT")
        self.scope = {"capabilities":["runtime.status.read","context.read"],
                      "external_effects":False,"financial_actions":False}

    def tearDown(self):
        self.tmp.cleanup()

    def test_prepares_bounded_two_to_four_principal_pilot(self):
        result = self.pilot.prepare(owner_id="FGT", pilot_id="pilot-01",
            principal_ids=["agent-a","agent-b"], approval_ref="approval:owner:1",
            scope=self.scope)
        self.assertEqual(result["status"], "PREPARED")
        self.assertEqual(len(result["principal_ids"]), 2)

    def test_rejects_too_few_or_too_many_principals(self):
        for principals in [[], ["agent-a"], ["a","b","c","d","e"]]:
            with self.assertRaises(ValueError):
                self.pilot.prepare(owner_id="FGT", pilot_id="pilot-02",
                    principal_ids=principals, approval_ref="approval:1", scope=self.scope)

    def test_rejects_mutating_or_financial_capabilities(self):
        for scope in [
            {"capabilities":["runtime.task.execute"],"external_effects":False,"financial_actions":False},
            {"capabilities":["context.read"],"external_effects":True,"financial_actions":False},
            {"capabilities":["context.read"],"external_effects":False,"financial_actions":True},
        ]:
            with self.assertRaises(PermissionError):
                self.pilot.prepare(owner_id="FGT", pilot_id="pilot-03",
                    principal_ids=["a","b"], approval_ref="approval:1", scope=scope)

    def test_independent_pass_requires_evidence_and_is_single_transition(self):
        self.pilot.prepare(owner_id="FGT", pilot_id="pilot-04",
            principal_ids=["a","b"], approval_ref="approval:1", scope=self.scope)
        result = self.pilot.record_independent_pass(owner_id="FGT", pilot_id="pilot-04",
            reviewer_id="independent-reviewer", evidence_refs=["evidence:1","evidence:2"])
        self.assertEqual(result["status"], "INDEPENDENT_PASS")
        with self.assertRaises(ValueError):
            self.pilot.record_independent_pass(owner_id="FGT", pilot_id="pilot-04",
                reviewer_id="independent-reviewer", evidence_refs=["evidence:1"])

    def test_only_owner_can_prepare_or_accept(self):
        with self.assertRaises(PermissionError):
            self.pilot.prepare(owner_id="agent-a", pilot_id="pilot-05",
                principal_ids=["a","b"], approval_ref="approval:1", scope=self.scope)


if __name__ == "__main__":
    unittest.main()
\n    def test_owner_can_inspect_and_list_pilots_without_executing_them(self):\n        self.pilot.prepare(owner_id="FGT", pilot_id="pilot-inspect",\n            principal_ids=["a","b"], approval_ref="approval:inspect", scope=self.scope)\n        record=self.pilot.get_pilot(owner_id="FGT", pilot_id="pilot-inspect")\n        self.assertEqual(record["status"], "PREPARED")\n        self.assertEqual(record["scope"], self.scope)\n        self.assertEqual([x["pilot_id"] for x in self.pilot.list_pilots(owner_id="FGT")],\n                         ["pilot-inspect"])\n        with self.assertRaises(PermissionError):\n            self.pilot.get_pilot(owner_id="not-owner", pilot_id="pilot-inspect")\n        with self.assertRaises(ValueError):\n            self.pilot.list_pilots(owner_id="FGT", limit=0)\n