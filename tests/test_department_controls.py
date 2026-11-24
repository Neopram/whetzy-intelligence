"""Departmental control coverage invariants."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "config"


class DepartmentControlTests(unittest.TestCase):
    def test_every_department_has_an_independent_audit_owner_and_backup(self):
        departments = json.loads((ROOT / "departments.json").read_text(encoding="utf-8"))["departments"]
        controls = json.loads((ROOT / "department_controls.json").read_text(encoding="utf-8"))["departments"]
        agents = {item["agent_id"]: item for item in json.loads((ROOT / "agents.json").read_text(encoding="utf-8"))}
        mapped = {item["department_id"]: item for item in controls}
        self.assertEqual(set(mapped), {item["id"] for item in departments})
        for department_id, control in mapped.items():
            with self.subTest(department=department_id):
                self.assertIn(control["audit_owner"], agents)
                self.assertIn(control["audit_backup"], agents)
                self.assertNotEqual(control["audit_owner"], control["audit_backup"])
                self.assertNotEqual(agents[control["audit_owner"]]["department"], department_id)
                self.assertNotEqual(agents[control["audit_backup"]]["department"], department_id)
                self.assertIn("scope", control)
                self.assertFalse(control["status"] == "RUNNING")


if __name__ == "__main__":
    unittest.main()
