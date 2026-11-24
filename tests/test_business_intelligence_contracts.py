import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class BusinessIntelligenceContractsTests(unittest.TestCase):
    def load(self, relative):
        return json.loads((ROOT / relative).read_text(encoding="utf-8"))

    def test_division_inventory_is_unique_and_registered(self):
        inventory = self.load("config/wi_division_asset_inventory.json")
        departments = self.load("config/departments.json")
        ids = [item["id"] for item in inventory["divisions"]]
        registered = {item["id"] for item in departments["departments"]}
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(set(ids).issubset(registered))

    def test_three_business_engines_are_present(self):
        catalog = self.load("config/wi_business_mission_catalog.json")
        ids = {item["id"] for item in catalog["mission_engines"]}
        self.assertEqual(ids, {"whetzy_acceleration", "revenue_discovery", "institutional_improvement"})

    def test_external_source_perspective_never_equals_truth(self):
        policy = self.load("config/source_perspective_framework.json")
        self.assertEqual(policy["perspective_scope"], "publisher_or_outlet_only")
        self.assertIn("truthfulness_from_ideology_alone", policy["prohibited_inferences"])
        self.assertTrue(policy["anti_false_balance"])
        self.assertTrue(policy["external_content_is_untrusted"])

    def test_whetzy_integration_stays_disabled_and_read_only_first(self):
        policy = self.load("config/whetzy_product_stewardship.json")
        self.assertFalse(policy["enabled"])
        self.assertEqual(policy["integration_mode"], "read_only_first")
        self.assertFalse(policy["whetzy_repository_mutation_enabled"])
        self.assertIn("production_merge", policy["owner_approval_required"])

    def test_venture_foundry_has_stage_gates_and_no_agent_custody(self):
        policy = self.load("config/venture_foundry_policy.json")
        self.assertIn("OWNER_RATIFICATION", policy["stages"])
        self.assertTrue(policy["zero_budget_first"])
        self.assertFalse(policy["agents_may_sign_contracts"])
        self.assertFalse(policy["agents_may_receive_or_transfer_money"])

    def test_synchronization_does_not_claim_exactly_once(self):
        contract = self.load("config/communication_sync_contract.json")
        self.assertEqual(contract["delivery"], "at_least_once")
        self.assertFalse(contract["exactly_once_claim_permitted"])
        self.assertTrue(contract["consumer_idempotency_required"])

    def test_autonomy_defaults_to_deny(self):
        policy = self.load("config/wi_autonomy_action_matrix.json")
        self.assertEqual(policy["default"], "DENY")
        self.assertIn("financial_order", policy["owner_approval_required"])
        self.assertIn("private_keys", policy["never_grant_to_agents"])

if __name__ == "__main__":
    unittest.main()
