import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.whetzy_integration_status import whetzy_integration_status


class WhetzyIntegrationStatusTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.ledger = EventLedger(Path(self.temp.name) / "wi.sqlite3")

    def tearDown(self):
        self.temp.cleanup()

    def test_missing_runtime_is_explicitly_not_connected(self):
        result = whetzy_integration_status(None, self.ledger)
        self.assertEqual("not_connected", result["status"])
        self.assertFalse(result["current_connectivity_verified"])
        self.assertIsNone(result["business_metrics"])
        self.assertIsNone(result["active_whetzy_agents"])
        self.assertFalse(result["successful_source_read_observed"])

    def test_gateway_without_reader_is_authorization_only(self):
        result = whetzy_integration_status({"whetzy_governance_gateway": object()}, self.ledger)
        self.assertEqual("authorization_gateway_ready", result["status"])
        self.assertTrue(result["authorization_gateway_available"])
        self.assertFalse(result["github_reader_injected"])
        self.assertFalse(result["write_access_enabled"])

    def test_injected_reader_is_not_misreported_as_verified_connection(self):
        result = whetzy_integration_status({
            "whetzy_governance_gateway": object(), "whetzy_github_reader": object()
        }, self.ledger)
        self.assertEqual("client_injected_unverified", result["status"])
        self.assertTrue(result["github_reader_injected"])
        self.assertFalse(result["current_connectivity_verified"])
        self.assertFalse(result["live_whetzy_data_available"])

    def test_successful_read_is_reported_only_from_ledger_evidence(self):
        self.ledger.append(
            actor_id="agent-a", actor_version="v1", domain="whetzy-access",
            event_type="whetzy.source_read_completed", aggregate_id="grant-1",
            correlation_id="request-1",
            payload={"path":"backend/app/main.py","target_repository":"Neopram/whetzy"},
        )
        result = whetzy_integration_status({
            "whetzy_governance_gateway": object(), "whetzy_github_reader": object()
        }, self.ledger)
        self.assertEqual("read_observed_current_connectivity_unverified", result["status"])
        self.assertTrue(result["successful_source_read_observed"])
        self.assertEqual("backend/app/main.py", result["last_successful_source_read_path"])
        self.assertFalse(result["current_connectivity_verified"])

    def test_effective_autonomy_remains_observer_until_real_delegation(self):
        result = whetzy_integration_status({
            "whetzy_governance_gateway": object(), "whetzy_github_reader": object()
        }, self.ledger)
        self.assertEqual(1, result["effective_autonomy_level"])
        self.assertEqual(2, result["initial_target_autonomy_level"])
        self.assertEqual(5, result["long_term_target_autonomy_level"])
        self.assertTrue(result["owner_approval_required"])

    def test_reserved_surfaces_remain_disabled(self):
        result = whetzy_integration_status(None, self.ledger)
        for key in (
            "write_access_enabled", "production_access_enabled",
            "financial_access_enabled", "model_ingestion_enabled",
        ):
            self.assertFalse(result[key])


if __name__ == "__main__":
    unittest.main()
