from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "config" / "venture_studio_mission_templates.json"
STAFFING = ROOT / "config" / "venture_studio_staffing.json"


class VentureStudioMissionTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads(TEMPLATES.read_text(encoding="utf-8"))
        cls.staffing = json.loads(STAFFING.read_text(encoding="utf-8"))

    def test_exactly_one_draft_mission_exists_per_studio(self):
        studio_ids = {x["studio_id"] for x in self.staffing["studios"]}
        template_ids = [x["studio_id"] for x in self.catalog["mission_templates"]]
        self.assertEqual(len(template_ids), 6)
        self.assertEqual(set(template_ids), studio_ids)
        self.assertEqual(len(template_ids), len(set(template_ids)))

    def test_all_missions_are_zero_budget_and_non_activating(self):
        controls = self.catalog["global_controls"]
        self.assertEqual(self.catalog["default_budget_eur"], 0)
        self.assertFalse(controls["customer_contact_enabled"])
        self.assertFalse(controls["external_publication_enabled"])
        self.assertFalse(controls["paid_spend_enabled"])
        self.assertFalse(controls["contract_commitment_enabled"])
        self.assertFalse(controls["production_deployment_enabled"])
        self.assertFalse(controls["whetzy_data_access_enabled"])
        self.assertFalse(controls["whetzy_production_write_enabled"])
        for template in self.catalog["mission_templates"]:
            with self.subTest(template=template["mission_template_id"]):
                self.assertEqual(template["status"], "DRAFT_PROPOSAL")
                self.assertEqual(template["budget_eur"], 0)
                for key in ("customer_contact","external_publication","paid_spend",
                            "contract_commitment","production_deployment"):
                    self.assertFalse(template["controls"][key])
                self.assertEqual(template["controls"]["whetzy_access"], "NONE")
                self.assertTrue(template["deliverables"])
                self.assertTrue(template["evidence_requirements"])
                self.assertTrue(template["acceptance_criteria"])
                self.assertTrue(template["success_metrics"])


if __name__ == "__main__":
    unittest.main()
