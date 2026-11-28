"""Tests for WI's static agent roster, Academy and venture-staffing audit."""
from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "wi_institutional_roster_audit.py"
SPEC = importlib.util.spec_from_file_location("wi_institutional_roster_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class InstitutionalRosterAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        shutil.copytree(ROOT / "config", self.root / "config")

    def tearDown(self):
        self.tmp.cleanup()

    def load(self, path):
        return json.loads((self.root / path).read_text(encoding="utf-8"))

    def save(self, path, value):
        (self.root / path).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")

    def test_current_institutional_registry_is_consistent(self):
        report = MODULE.audit(self.root)
        self.assertEqual(report["errors"], [], report["errors"])
        self.assertEqual(report["summary"]["agents"], 39)
        self.assertEqual(report["summary"]["academy_paths"], 39)
        self.assertEqual(report["summary"]["studios"], 6)
        self.assertEqual(report["summary"]["mission_templates"], 6)
        self.assertEqual(report["summary"]["runtime_principals"], 0)
        self.assertEqual(report["summary"]["headquarters_presence_assignments"], 0)

    def test_missing_agent_learning_path_is_rejected(self):
        value = self.load("config/agent_academy_learning_paths.json")
        value["agent_paths"].pop()
        self.save("config/agent_academy_learning_paths.json", value)
        report = MODULE.audit(self.root)
        self.assertTrue(any("cover the roster exactly" in item for item in report["errors"]))

    def test_unknown_studio_candidate_is_rejected(self):
        value = self.load("config/venture_studio_staffing.json")
        value["studios"][0]["talent_pool_profile_ids"].append("ghost-agent")
        self.save("config/venture_studio_staffing.json", value)
        report = MODULE.audit(self.root)
        self.assertTrue(any("unknown talent-pool profile ghost-agent" in item for item in report["errors"]))

    def test_runtime_principal_cannot_appear_in_unactivated_candidate(self):
        value = self.load("config/runtime_principals.json")
        value["principals"].append({"agent_id": "mission-orchestrator"})
        self.save("config/runtime_principals.json", value)
        report = MODULE.audit(self.root)
        self.assertTrue(any("Runtime principals are non-empty" in item for item in report["errors"]))

    def test_commercial_mission_budget_or_external_action_flag_is_rejected(self):
        value = self.load("config/venture_studio_mission_templates.json")
        value["mission_templates"][0]["budget_eur"] = 1
        self.save("config/venture_studio_mission_templates.json", value)
        report = MODULE.audit(self.root)
        self.assertTrue(any("zero-budget DRAFT_PROPOSAL" in item for item in report["errors"]))

    def test_department_mismatch_is_rejected(self):
        value = self.load("config/agent_academy_learning_paths.json")
        value["agent_paths"][0]["home_department"] = "financial"
        self.save("config/agent_academy_learning_paths.json", value)
        report = MODULE.audit(self.root)
        self.assertTrue(any("department mismatch" in item for item in report["errors"]))


if __name__ == "__main__":
    unittest.main()
