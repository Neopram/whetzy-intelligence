import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "config" / "quant_lab_policy.json"


class QuantLabPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))

    def test_lab_is_registered_as_research_only(self):
        self.assertEqual(self.policy["id"], "aqil")
        self.assertEqual(self.policy["parent_department_id"], "financial")
        self.assertEqual(self.policy["operating_mode"], "private_research_simulation_paper_only")

    def test_no_live_market_or_broker_execution(self):
        self.assertFalse(self.policy["live_market_data_assumed"])
        self.assertFalse(self.policy["broker_connectivity"])
        self.assertFalse(self.policy["live_execution"])
        self.assertFalse(self.policy["paid_fallback"])

    def test_no_rank_or_xp_based_authority(self):
        self.assertFalse(self.policy["permissions_from_rank_or_xp"])
        self.assertTrue(self.policy["owner_reserved_actions_require_exact_approval"])

    def test_prohibited_financial_actions_are_explicit(self):
        prohibited = set(self.policy["prohibited"])
        for action in (
            "brokerage_login", "order_placement", "order_cancellation",
            "deposits", "withdrawals", "custody", "wallet_signing",
            "private_key_access", "transfers", "paid_data_subscriptions",
        ):
            self.assertIn(action, prohibited)

    def test_strategy_promotion_requires_independent_evidence(self):
        gates = set(self.policy["promotion_gates"])
        for gate in (
            "preregistered_hypothesis", "point_in_time_data_provenance",
            "leakage_and_survivorship_tests", "multiple_testing_controls",
            "net_of_costs_results", "independent_clean_room_reproduction",
            "risk_review", "financial_independent_audit",
        ):
            self.assertIn(gate, gates)

    def test_crypto_cfd_policy_is_separate_and_research_only(self):
        cfd = json.loads((ROOT / "config" / "crypto_cfd_signal_policy.json").read_text(encoding="utf-8"))
        self.assertEqual(cfd["parent_lab"], "aqil")
        self.assertFalse(cfd["live_market_data_enabled"])
        self.assertFalse(cfd["broker_connectivity"])
        self.assertFalse(cfd["order_submission"])
        self.assertFalse(cfd["leverage_enabled"])
        self.assertFalse(cfd["position_sizing"])
        self.assertTrue(cfd["human_approval_required_for_external_distribution"])

    def test_every_team_has_a_mandate(self):
        self.assertGreaterEqual(len(self.policy["teams"]), 10)
        self.assertEqual(len({team["id"] for team in self.policy["teams"]}), len(self.policy["teams"]))
        for team in self.policy["teams"]:
            self.assertTrue(team["mandate"].strip())


if __name__ == "__main__":
    unittest.main()
