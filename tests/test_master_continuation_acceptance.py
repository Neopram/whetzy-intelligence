import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKLIST = ROOT / "config" / "master_continuation_acceptance.json"


class MasterContinuationAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(CHECKLIST.read_text(encoding="utf-8"))

    def test_acceptance_ids_are_unique_and_nonempty(self):
        items = self.registry["items"]
        ids = [item["id"] for item in items]
        self.assertGreaterEqual(len(items), 80)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(isinstance(value, str) and value for value in ids))

    def test_all_master_gates_and_cross_wave_controls_are_represented(self):
        phases = {item["phase"] for item in self.registry["items"]}
        canonical_gates = {f"G{i}" for i in range(10)}
        cross_wave_phases = {"W3", "W4", "W8", "W9", "W10", "G11"}
        self.assertTrue(canonical_gates.issubset(phases))
        self.assertTrue(cross_wave_phases.issubset(phases))
        self.assertTrue(all(isinstance(phase, str) and phase for phase in phases))

    def test_statuses_and_evidence_contract_are_valid(self):
        allowed = set(self.registry["allowed_statuses"])
        for item in self.registry["items"]:
            with self.subTest(acceptance_id=item["id"]):
                self.assertIn(item["status"], allowed)
                self.assertIn("requirement", item)
                self.assertIn("evidence", item)
                self.assertIsInstance(item["evidence"], list)
                if item["status"] == "PASS":
                    self.assertTrue(item["evidence"], "PASS requires evidence references")
                if item["status"] == "WAIVED":
                    self.assertIsNotNone(item["waiver"], "WAIVED requires an explicit waiver record")


    def test_independent_review_requires_trusted_identity_and_provenance(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertIn("trusted live session", items["G6-11"]["requirement"])
        self.assertIn("version-bound provenance", items["G6-12"]["requirement"])
        self.assertIn("distinct category reviewers", items["G6-12"]["requirement"])

    def test_commercial_settlement_and_release_are_separate_gates(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertIn("bank settlement", items["G8-08"]["requirement"])
        self.assertIn("separate explicit Owner authorization", items["G9-11"]["requirement"])


    def test_trusted_review_authorities_are_registered(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertEqual("IN_PROGRESS", items["G6-11"]["status"])
        self.assertEqual("IN_PROGRESS", items["G6-12"]["status"])
        self.assertIn("trusted", items["G6-11"]["requirement"].lower())
        self.assertIn("provenance", items["G6-12"]["requirement"].lower())

    def test_release_readiness_requires_founder_authorization(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertEqual("IN_PROGRESS", items["G9-11"]["status"])
        self.assertIn("separate explicit Owner authorization", items["G9-11"]["requirement"])


    def test_commercial_catalogue_requires_release_and_owner_gate(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertEqual("IN_PROGRESS", items["G6-13"]["status"])
        self.assertIn("Founder-approved releases", items["G6-13"]["requirement"])
        self.assertEqual("IN_PROGRESS", items["G6-14"]["status"])

    def test_payment_integrity_requires_signed_idempotent_events(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertEqual("NOT_STARTED", items["G8-09"]["status"])
        self.assertIn("provider signature verification", items["G8-09"]["requirement"])


    def test_commercial_order_and_payment_integrity_are_tracked(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertEqual("IN_PROGRESS", items["G8-10"]["status"])
        self.assertIn("replay protection", items["G8-10"]["requirement"])

    def test_settlement_precedes_fulfillment(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertEqual("IN_PROGRESS", items["G8-11"]["status"])
        self.assertIn("remain undelivered", items["G8-11"]["requirement"])


    def test_channel_governance_requires_evidence_and_owner_approval(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertEqual("IN_PROGRESS", items["G6-14"]["status"])
        self.assertIn("explicit Owner activation", items["G6-14"]["requirement"])

    def test_reserved_actions_remain_disabled(self):
        controls = self.registry["global_controls"]
        self.assertTrue(controls["owner_reserved_actions"])
        self.assertTrue(controls["default_deny"])
        self.assertFalse(controls["whetzy_repository_writes"])
        self.assertFalse(controls["production_deployments"])
        self.assertFalse(controls["live_trading"])
        self.assertFalse(controls["wallet_signing"])
        self.assertFalse(controls["money_movement"])
        self.assertFalse(controls["paid_fallback"])
        self.assertFalse(controls["private_keys_in_models"])


    def test_g6_venture_governance_and_provider_dossier_ids_are_distinct(self):
        items = {item["id"]: item for item in self.registry["items"]}
        self.assertIn("G6-16", items)
        self.assertIn("G6-20", items)
        self.assertEqual("Venture and product decision governance", items["G6-16"]["title"])
        self.assertEqual("External Provider Identity and Capability Dossiers", items["G6-20"]["title"])
        self.assertNotEqual(items["G6-16"]["requirement"], items["G6-20"]["requirement"])
        self.assertEqual("IN_PROGRESS", items["G6-16"]["status"])
        self.assertIn("institutional resolutions", items["G6-16"]["requirement"])

    def test_blocked_checks_name_the_blocker(self):
        for item in self.registry["items"]:
            if item["status"] == "BLOCKED":
                with self.subTest(acceptance_id=item["id"]):
                    self.assertTrue(item["blocker"])


if __name__ == "__main__":
    unittest.main()
