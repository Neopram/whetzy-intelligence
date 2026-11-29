import json
import unittest
from pathlib import Path

REGISTRY = Path(__file__).parents[1] / "config" / "wi_2_0_transformation_acceptance.json"
ALLOWED = {
    "NOT_STARTED", "IN_PROGRESS", "IMPLEMENTED", "TESTED",
    "VERIFIED", "BLOCKED", "APPROVAL_REQUIRED", "PRODUCTION_READY",
}


class WI20TransformationAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(REGISTRY.read_text(encoding="utf-8"))

    def test_wave_sequence_is_complete_and_ordered(self):
        waves = self.data["waves"]
        self.assertEqual([f"W{i}" for i in range(12)], [wave["id"] for wave in waves])
        self.assertEqual(len({wave["name"] for wave in waves}), 12)

    def test_eighteen_capability_domains_have_unique_ids(self):
        caps = self.data["capabilities"]
        self.assertEqual(18, len(caps))
        self.assertEqual(18, self.data["total_capabilities"])
        ids = [cap["id"] for cap in caps]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual({f"CAP-{i:02d}" for i in range(1, 19)}, set(ids))

    def test_founder_owned_revenue_engine_is_cross_cutting_not_a_new_wave(self):
        cap = next(item for item in self.data["capabilities"] if item["id"] == "CAP-15")
        self.assertEqual("Founder-Owned Autonomous Wealth & Revenue Engine", cap["name"])
        self.assertEqual("W5", cap["wave"])
        self.assertEqual("IN_PROGRESS", cap["status"])
        self.assertGreaterEqual(len(cap["acceptance"]), 8)
        self.assertEqual(12, len(self.data["waves"]))

    def test_institutional_architecture_is_cross_cutting_not_a_new_wave(self):
        cap = next(item for item in self.data["capabilities"] if item["id"] == "CAP-16")
        self.assertEqual("W0", cap["wave"])
        self.assertEqual([f"W{i}" for i in range(12)], cap["cross_cutting_waves"])
        self.assertEqual("IN_PROGRESS", cap["status"])
        self.assertGreaterEqual(len(cap["acceptance"]), 20)
        self.assertEqual(12, len(self.data["waves"]))


    def test_autonomous_commerce_is_cross_cutting_not_a_new_wave(self):
        cap = next(item for item in self.data["capabilities"] if item["id"] == "CAP-17")
        self.assertEqual("W6", cap["wave"])
        self.assertEqual(["W5", "W6", "W8", "W11"], cap["cross_cutting_waves"])
        self.assertEqual("IN_PROGRESS", cap["status"])
        self.assertGreaterEqual(len(cap["acceptance"]), 20)
        self.assertEqual(12, len(self.data["waves"]))

    def test_adaptive_institution_is_cross_cutting_not_a_new_wave(self):
        cap = next(item for item in self.data["capabilities"] if item["id"] == "CAP-18")
        self.assertEqual("W4", cap["wave"])
        self.assertEqual([f"W{i}" for i in range(12)], cap["cross_cutting_waves"])
        self.assertEqual("IN_PROGRESS", cap["status"])
        self.assertGreaterEqual(len(cap["acceptance"]), 15)
        self.assertEqual(12, len(self.data["waves"]))

    def test_statuses_and_wave_references_are_valid(self):
        wave_ids = {wave["id"] for wave in self.data["waves"]}
        for item in [*self.data["waves"], *self.data["capabilities"]]:
            self.assertIn(item["status"], ALLOWED)
        for cap in self.data["capabilities"]:
            self.assertIn(cap["wave"], wave_ids)
            self.assertTrue(cap["acceptance"])

    def test_no_capability_is_claimed_verified_without_evidence(self):
        for cap in self.data["capabilities"]:
            if cap["status"] in {"VERIFIED", "PRODUCTION_READY"}:
                self.assertTrue(cap.get("evidence"))
        self.assertEqual(0, self.data["accepted_capabilities"])

    def test_zero_budget_and_reserved_actions_remain_disabled(self):
        policy = self.data["policy"]
        self.assertEqual(0, policy["new_spend_eur"])
        for key in (
            "main_branch_writes", "merge_without_owner_approval", "whetzy_repo_access",
            "live_trading", "token_issuance", "external_money_movement", "production_deploy",
        ):
            self.assertIs(policy[key], False)

    def test_wave_status_rolls_up_from_capability_statuses(self):
        caps_by_wave = {}
        for cap in self.data["capabilities"]:
            caps_by_wave.setdefault(cap["wave"], []).append(cap["status"])
        for wave in self.data["waves"]:
            statuses = caps_by_wave.get(wave["id"], [])
            if not statuses:
                continue
            expected = (
                "BLOCKED" if "BLOCKED" in statuses
                else "IN_PROGRESS" if any(s != "NOT_STARTED" for s in statuses)
                else "NOT_STARTED"
            )
            self.assertEqual(expected, wave["status"], wave["id"])

    def test_financial_operations_precede_token_readiness(self):
        waves = {wave["id"]: index for index, wave in enumerate(self.data["waves"])}
        financial = next(cap for cap in self.data["capabilities"] if cap["id"] == "CAP-10")
        token = next(cap for cap in self.data["capabilities"] if cap["id"] == "CAP-09")
        self.assertLess(waves[financial["wave"]], waves[token["wave"]])
        self.assertEqual("W8", financial["wave"])
        self.assertEqual("W9", token["wave"])

    def test_token_allocation_and_profit_inputs_are_design_only(self):
        econ = self.data["economic_design_inputs"]
        self.assertEqual(100, sum(econ["token_allocation_percent"].values()))
        self.assertEqual(100, sum(econ["proposed_distributable_profit_percent"].values()))
        self.assertIn("DESIGN_ONLY", econ["legal_effect"])


if __name__ == "__main__":
    unittest.main()
