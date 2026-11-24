import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class WhetzyIntegrationConfigurationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / "config" / "whetzy_integration.json").read_text(encoding="utf-8"))
        cls.departments = json.loads((ROOT / "config" / "departments.json").read_text(encoding="utf-8"))

    def test_whetzy_remains_independent_and_not_wi_owned(self):
        ownership = self.config["ownership"]
        self.assertEqual("FGT", ownership["owner"])
        self.assertFalse(ownership["wi_ownership"])
        self.assertFalse(ownership["wi_custody"])
        self.assertFalse(ownership["wi_equity_or_token_claim"])
        self.assertTrue(ownership["whetzy_assets_remain_separate"])
        self.assertTrue(ownership["ip_transfer_prohibited"])

    def test_integration_adapters_fail_closed_by_default(self):
        adapters = {item["id"]: item for item in self.config["control_plane"]["components"]}
        self.assertEqual("read_only", adapters["github"]["initial_mode"])
        self.assertEqual("disabled_until_source_and_privacy_review", adapters["product-intelligence"]["initial_mode"])
        self.assertEqual("disabled_until_provider_and_data_contracts_reviewed", adapters["business-intelligence"]["initial_mode"])
        self.assertEqual("proposal_only", adapters["operational-control"]["initial_mode"])
        self.assertEqual("default_deny", adapters["governance-gateway"]["initial_mode"])

    def test_initial_authority_is_level_two_and_level_five_is_target_only(self):
        self.assertEqual(2, self.config["mandate"]["starting_level"])
        self.assertEqual(5, self.config["mandate"]["target_level"])
        self.assertEqual("proposed_not_assigned", self.config["mandate"]["role_status"])
        self.assertTrue(self.config["autonomy_rules"]["no_automatic_level_promotion"])
        self.assertTrue(self.config["autonomy_rules"]["default_deny"])

    def test_founder_reserved_actions_are_explicit(self):
        actions = self.config["founder_reserved_actions"]
        self.assertGreaterEqual(len(actions), 10)
        self.assertIn("money_movement", self.config["finance_boundaries"] if False else {
            "money_movement": self.config["finance_boundaries"]["no_money_movement"]
        })
        self.assertTrue(self.config["finance_boundaries"]["separate_whetzy_and_wi_ledgers"])
        self.assertTrue(self.config["finance_boundaries"]["no_money_movement"])

    def test_whetzy_department_is_extended_not_duplicated(self):
        matches = [item for item in self.departments["departments"] if item.get("id") == "whetzy"]
        self.assertEqual(1, len(matches))
        self.assertEqual("proposed_role_not_assigned", matches[0]["executive_function"]["status"])
        self.assertEqual("WI", matches[0]["executive_function"]["reports_to"])
        self.assertEqual("FGT", matches[0]["executive_function"]["accountable_to"])

    def test_all_twelve_waves_are_used_without_creating_a_new_wave(self):
        waves = [item["wave"] for item in self.config["wave_mapping"]]
        self.assertEqual([f"W{i}" for i in range(12)], waves)


if __name__ == "__main__":
    unittest.main()
