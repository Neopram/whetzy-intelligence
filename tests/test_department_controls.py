"""Departmental and research-lab audit-control coverage invariants."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "config"


class DepartmentControlTests(unittest.TestCase):
    def test_every_department_and_research_lab_has_independent_audit_coverage(self):
        org = json.loads((ROOT / "departments.json").read_text(encoding="utf-8"))
        controls = json.loads((ROOT / "department_controls.json").read_text(encoding="utf-8"))["departments"]
        agents = {
            item["agent_id"]: item
            for item in json.loads((ROOT / "agents.json").read_text(encoding="utf-8"))
        }
        department_ids = {item["id"] for item in org["departments"]}
        research_labs = {
            lab["id"]: lab
            for department in org["departments"]
            for lab in department.get("research_labs", [])
        }
        expected_units = department_ids | set(research_labs)
        mapped = {item["department_id"]: item for item in controls}

        self.assertEqual(len(mapped), len(controls), "Duplicate audit-control entries exist")
        self.assertEqual(set(mapped), expected_units)
        self.assertEqual(len(department_ids), 22)
        self.assertIn("aqil", research_labs)
        self.assertEqual(research_labs["aqil"]["audit_owner"], mapped["aqil"]["audit_owner"])

        for unit_id, control in mapped.items():
            with self.subTest(org_unit=unit_id):
                self.assertIn(control["audit_owner"], agents)
                self.assertIn(control["audit_backup"], agents)
                self.assertNotEqual(control["audit_owner"], control["audit_backup"])
                self.assertNotEqual(agents[control["audit_owner"]]["department"], unit_id)
                self.assertNotEqual(agents[control["audit_backup"]]["department"], unit_id)
                self.assertIn("scope", control)
                self.assertTrue(control["scope"])
                self.assertIn("review_modes", control)
                self.assertTrue(control["review_modes"])
                self.assertNotEqual(control["status"], "RUNNING")


if __name__ == "__main__":
    unittest.main()
