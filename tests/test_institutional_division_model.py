"""Non-authorizing institutional division overlay contract tests."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = json.loads((ROOT / "config" / "wi_institutional_division_model.json").read_text(encoding="utf-8"))
DEPARTMENTS = json.loads((ROOT / "config" / "departments.json").read_text(encoding="utf-8"))


class InstitutionalDivisionModelTests(unittest.TestCase):
    def test_overlay_is_non_authorizing_and_zero_budget(self):
        self.assertEqual(MODEL["authorization_effect"], "NONE")
        self.assertEqual(MODEL["runtime_activation"], "DISABLED")
        self.assertEqual(MODEL["staffing_status"], "NOT_ATTESTED")
        self.assertEqual(MODEL["initial_budget_eur"], 0)
        self.assertFalse(MODEL["legal_entity_creation"])

    def test_two_institutional_divisions_and_six_studios_are_registered(self):
        divisions = {item["id"]: item for item in MODEL["divisions"]}
        self.assertEqual(set(divisions), {"institutional-operations", "business-ventures-revenue"})
        self.assertEqual(len(MODEL["studios"]), 6)
        business = divisions["business-ventures-revenue"]
        self.assertEqual(set(business["studios"]), {item["id"] for item in MODEL["studios"]})
        self.assertTrue(all(item["status"] == "DEFINED_NOT_STAFFED" for item in MODEL["studios"]))

    def test_every_department_reference_exists_without_creating_new_department_ids(self):
        valid = {item["id"] for item in DEPARTMENTS["departments"]}
        refs = set()
        for division in MODEL["divisions"]:
            refs.update(division["department_ids"])
        for studio in MODEL["studios"]:
            refs.update(studio["department_ids"])
        for service in MODEL["shared_services"]:
            refs.update(service["department_ids"])
        for business in MODEL["portfolio_businesses"]:
            refs.add(business["department_id"])
        self.assertTrue(refs.issubset(valid), sorted(refs - valid))
        self.assertNotIn("business-ventures-revenue", valid)

    def test_whetzy_remains_a_separate_owner_gated_portfolio_business(self):
        whetzy = next(x for x in MODEL["portfolio_businesses"] if x["id"] == "whetzy")
        self.assertEqual(whetzy["status"], "INDEPENDENT_PORTFOLIO_BUSINESS")
        self.assertEqual(whetzy["security_compartment"], "WHETZY")
        self.assertEqual(whetzy["read_access"], "OWNER_APPROVED_READ_ONLY")
        self.assertEqual(whetzy["write_access"], "EXPLICIT_OWNER_APPROVAL_REQUIRED")
        self.assertTrue(whetzy["revenue_separation"])
        self.assertTrue(whetzy["customer_data_separation"])
        self.assertTrue(whetzy["credentials_separation"])

    def test_financial_intelligence_stays_research_only(self):
        boundary = MODEL["financial_intelligence_boundary"]
        self.assertFalse(boundary["live_trading_enabled"])
        self.assertFalse(boundary["wallet_signing_enabled"])
        self.assertFalse(boundary["custody_enabled"])
        self.assertFalse(boundary["money_movement_enabled"])
        self.assertFalse(boundary["agent_private_key_access"])


if __name__ == "__main__":
    unittest.main()
