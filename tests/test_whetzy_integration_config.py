import json
import unittest
from pathlib import Path

from wi.whetzy_gateway import WhetzyGovernanceGateway


ROOT = Path(__file__).resolve().parents[1]


class WhetzyIntegrationConfigurationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / "config" / "whetzy_integration.json").read_text(encoding="utf-8"))
        cls.departments = json.loads((ROOT / "config" / "departments.json").read_text(encoding="utf-8"))
        cls.manifest = json.loads((ROOT / "config" / "whetzy_integration_manifest.json").read_text(encoding="utf-8"))
        cls.manifest_schema = json.loads((ROOT / "config" / "whetzy_integration_manifest.schema.json").read_text(encoding="utf-8"))
        cls.github_app = json.loads((ROOT / "config" / "whetzy_github_app.json").read_text(encoding="utf-8"))
        cls.github_app_schema = json.loads((ROOT / "config" / "whetzy_github_app.schema.json").read_text(encoding="utf-8"))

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

    def test_observer_only_start_and_level_two_initial_target_are_explicit(self):
        self.assertEqual(1, self.config["mandate"]["starting_level"])
        self.assertEqual(1, self.config["mandate"]["effective_level"])
        self.assertEqual(2, self.config["mandate"]["initial_target_level"])
        self.assertEqual(5, self.config["mandate"]["target_level"])
        self.assertEqual("proposed_not_assigned", self.config["mandate"]["role_status"])
        self.assertTrue(self.config["autonomy_rules"]["no_automatic_level_promotion"])
        self.assertTrue(self.config["autonomy_rules"]["default_deny"])

    def test_founder_reserved_actions_are_explicit(self):
        actions = self.config["founder_reserved_actions"]
        self.assertGreaterEqual(len(actions), 10)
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

    def test_manifest_allowed_scopes_match_only_the_implemented_gateway(self):
        expected = {f"{resource}:read" for resource in WhetzyGovernanceGateway.ALLOWED_RESOURCES}
        self.assertEqual(expected, set(self.manifest["allowed_scopes"]))
        self.assertFalse(self.manifest["enabled"])
        self.assertIn("improvement_proposals:draft_write", self.manifest["deferred_mutation_scopes"])
        self.assertNotIn("improvement_proposals:draft_write", self.manifest["allowed_scopes"])
        self.assertTrue(set(self.manifest["allowed_scopes"]).isdisjoint(self.manifest["future_scopes"]))
        self.assertTrue(set(self.manifest["allowed_scopes"]).isdisjoint(self.manifest["forbidden_scopes"]))


    def test_github_app_profile_is_disabled_and_has_no_secret_material(self):
        profile = self.github_app
        self.assertFalse(profile["enabled"])
        self.assertEqual("NOT_CONFIGURED", profile["status"])
        self.assertIsNone(profile["app_client_id"])
        self.assertIsNone(profile["installation_id"])
        self.assertEqual("Neopram/whetzy", profile["repository"])
        self.assertEqual(["whetzy"], profile["token_request"]["repositories"])
        self.assertEqual({"contents": "read", "metadata": "read"}, profile["token_request"]["permissions"])
        self.assertEqual(3600, profile["token_request"]["maximum_lifetime_seconds"])
        self.assertEqual(120, profile["token_request"]["expiry_tolerance_seconds"])
        self.assertFalse(profile["credential_vault"]["secret_material_in_repository"])

    def test_github_app_profile_schema_requires_exact_read_only_setup_states(self):
        self.assertEqual("1.0.0", self.github_app_schema["properties"]["schema_version"]["const"])
        self.assertEqual(
            {"NOT_CONFIGURED", "CONFIGURED_DISABLED", "READY_TO_CONNECT"},
            set(self.github_app_schema["properties"]["status"]["enum"]),
        )
        self.assertEqual(
            {"contents": "read", "metadata": "read"},
            self.github_app_schema["properties"]["token_request"]["properties"]["permissions"]["const"],
        )

    def test_manifest_schema_is_aligned_with_the_scoped_read_only_contract(self):
        self.assertEqual("1.1.0", self.manifest["schema_version"])
        self.assertEqual(self.manifest["schema_version"], self.manifest_schema["properties"]["schema_version"]["const"])
        self.assertEqual(
            {"github.repository.metadata:read", "github.repository.source:read"},
            set(self.manifest_schema["properties"]["allowed_scopes"]["items"]["enum"]),
        )
        self.assertTrue(self.manifest["synthetic_learner_tenant_required"])
        self.assertTrue(self.manifest["owner_2fa_mutations_remain_owner_only"])


if __name__ == "__main__":
    unittest.main()
