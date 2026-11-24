import unittest

from wi.whetzy_integration_status import whetzy_integration_status


class WhetzyIntegrationStatusTests(unittest.TestCase):
    def test_missing_runtime_is_explicitly_not_connected(self):
        result = whetzy_integration_status(None)
        self.assertEqual("not_connected", result["status"])
        self.assertFalse(result["live_connectivity_verified"])
        self.assertIsNone(result["business_metrics"])
        self.assertIsNone(result["active_whetzy_agents"])

    def test_gateway_without_reader_is_authorization_only(self):
        result = whetzy_integration_status({"whetzy_governance_gateway": object()})
        self.assertEqual("authorization_gateway_ready", result["status"])
        self.assertTrue(result["authorization_gateway_available"])
        self.assertFalse(result["github_reader_injected"])
        self.assertFalse(result["write_access_enabled"])

    def test_injected_reader_is_not_misreported_as_verified_connection(self):
        result = whetzy_integration_status({
            "whetzy_governance_gateway": object(),
            "whetzy_github_reader": object(),
        })
        self.assertEqual("client_injected_unverified", result["status"])
        self.assertTrue(result["github_reader_injected"])
        self.assertFalse(result["live_connectivity_verified"])
        self.assertFalse(result["live_whetzy_data_available"])

    def test_effective_autonomy_remains_observer_until_real_delegation(self):
        result = whetzy_integration_status({
            "whetzy_governance_gateway": object(),
            "whetzy_github_reader": object(),
        })
        self.assertEqual(1, result["effective_autonomy_level"])
        self.assertEqual(2, result["initial_target_autonomy_level"])
        self.assertEqual(5, result["long_term_target_autonomy_level"])
        self.assertTrue(result["owner_approval_required"])

    def test_reserved_surfaces_remain_disabled(self):
        result = whetzy_integration_status(None)
        for key in (
            "write_access_enabled", "production_access_enabled",
            "financial_access_enabled", "model_ingestion_enabled",
        ):
            self.assertFalse(result[key])


if __name__ == "__main__":
    unittest.main()
