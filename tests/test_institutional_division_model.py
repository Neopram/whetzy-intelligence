"""Institutional division and venture studio configuration contract tests."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIVISIONS = json.loads((ROOT / "config" / "institutional_divisions.json").read_text(encoding="utf-8"))
STAFFING = json.loads((ROOT / "config" / "venture_studio_staffing.json").read_text(encoding="utf-8"))
DIVISIONS_SCHEMA = json.loads((ROOT / "config" / "institutional_divisions.schema.json").read_text(encoding="utf-8"))
STAFFING_SCHEMA = json.loads((ROOT / "config" / "venture_studio_staffing.schema.json").read_text(encoding="utf-8"))
DEPARTMENTS = json.loads((ROOT / "config" / "departments.json").read_text(encoding="utf-8"))


class InstitutionalDivisionModelTests(unittest.TestCase):
    def test_schema_files_define_canonical_registry_constraints(self):
        self.assertEqual(DIVISIONS_SCHEMA["properties"]["authority"]["const"], "FGT")
        self.assertEqual(DIVISIONS_SCHEMA["properties"]["divisions"]["maxItems"], 2)
        self.assertEqual(STAFFING_SCHEMA["properties"]["division_id"]["const"], "wi-business-ventures-revenue")
        self.assertEqual(STAFFING_SCHEMA["properties"]["studios"]["minItems"], 6)
        self.assertEqual(STAFFING_SCHEMA["properties"]["studios"]["maxItems"], 6)
        self.assertEqual(STAFFING_SCHEMA["properties"]["staffing_policy"]["properties"]["assignments_are_authorized"]["const"], False)

    def test_division_overlay_is_non_authorizing_and_owner_controlled(self):
        self.assertIn("does not create companies, departments, agents, principals, permissions, runtime activation or legal authority", DIVISIONS["purpose"])
        self.assertEqual(DIVISIONS["authority"], "FGT")
        self.assertEqual(DIVISIONS["status"], "TARGET_OPERATING_MODEL_WITH_MACHINE_READABLE_MAPPING")
        self.assertEqual(STAFFING["status"], "STAFFING_BLUEPRINT_NOT_ACTIVATED")
        self.assertFalse(STAFFING["staffing_policy"]["assignments_are_authorized"])
        self.assertEqual(STAFFING["staffing_policy"]["default_budget_eur"], 0)
        self.assertEqual(STAFFING["staffing_policy"]["default_assigned_agent_ids"], [])
        self.assertIsNone(STAFFING["division_lead"]["assigned_agent_id"])
        self.assertEqual(STAFFING["current_assignments"], [])

    def test_two_institutional_divisions_and_six_studios_are_registered(self):
        divisions = {item["id"]: item for item in DIVISIONS["divisions"]}
        self.assertEqual(set(divisions), {"wi-institutional-operations", "wi-business-ventures-revenue"})
        business = divisions["wi-business-ventures-revenue"]
        self.assertEqual(business["studio_registry"], "config/venture_studio_staffing.json")
        self.assertEqual(STAFFING["division_id"], business["id"])
        self.assertEqual(len(STAFFING["studios"]), 6)
        ids = [item["studio_id"] for item in STAFFING["studios"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(item["lead_agent_id"] is None for item in STAFFING["studios"]))
        self.assertTrue(all(item["staffing_state"].startswith("VACANT_") for item in STAFFING["studios"]))

    def test_department_references_are_existing_shared_services_not_new_department_ids(self):
        divisions = {item["id"]: item for item in DIVISIONS["divisions"]}
        valid = {item["id"] for item in DEPARTMENTS["departments"]}
        refs = set()
        for division in DIVISIONS["divisions"]:
            refs.update(division["department_ids"])
            refs.update(division.get("shared_service_department_ids", []))
        for service in DIVISIONS["shared_service_departments"]:
            refs.add(service["department_id"])
        for studio in STAFFING["studios"]:
            refs.update(studio["capability_department_ids"])
        self.assertTrue(refs.issubset(valid), sorted(refs - valid))
        self.assertNotIn("wi-business-ventures-revenue", valid)
        self.assertEqual(divisions["wi-business-ventures-revenue"]["department_ids"], [])

    def test_whetzy_remains_a_separate_owner_gated_portfolio_business(self):
        whetzy = next(x for x in DIVISIONS["portfolio_businesses"] if x["id"] == "whetzy")
        self.assertEqual(whetzy["status"], "INDEPENDENT_PORTFOLIO_BUSINESS")
        self.assertEqual(whetzy["compartment"], "WHETZY")
        self.assertEqual(whetzy["initial_wi_access"], "READ_ONLY_EVIDENCE_LIMITED")
        self.assertEqual(whetzy["production_writes"], "OWNER_APPROVAL_REQUIRED")
        self.assertIn("SEGREGATED", whetzy["revenue_and_customer_data"])

    def test_financial_intelligence_stays_research_only_and_separate(self):
        financial = next(x for x in DEPARTMENTS["departments"] if x["id"] == "financial")
        self.assertEqual(financial["status"], "research_only")
        self.assertIn("paper", financial["purpose"].lower())
        self.assertIn("Financial Intelligence remains research/paper-only", DIVISIONS["invariants"][5])


if __name__ == "__main__":
    unittest.main()
