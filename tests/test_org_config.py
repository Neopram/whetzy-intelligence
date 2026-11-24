"""Structural invariants for the WI organization and capability registries."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"


def load(name):
    return json.loads((CONFIG / name).read_text(encoding="utf-8"))


class OrganizationConfigTests(unittest.TestCase):
    def test_agent_roster_has_unique_ids_and_registered_departments(self):
        agents = load("agents.json")
        departments = {item["id"] for item in load("departments.json")["departments"]}
        ids = [agent["agent_id"] for agent in agents]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(agents), 30)
        for agent in agents:
            self.assertIn(agent["department"], departments)
            self.assertIn("career_seed", agent)
            self.assertEqual(agent["career_seed"]["permissions"], "none_by_default")
            self.assertEqual(agent["profile_version"], 1)
            self.assertIsInstance(agent["observed_dimensions"], dict)
            self.assertEqual(agent["avatar"]["asset_status"], "BRIEF_ONLY_NOT_RENDERED")
            self.assertIn("mentorship", agent)
            self.assertIn("interests", agent)

    def test_every_agent_has_a_valid_department_office(self):
        agents = load("agents.json")
        layout = load("office_layout.json")
        floors = layout["floors"]
        for agent in agents:
            department = agent["department"]
            floor_id = next(key for key, floor in floors.items()
                            if department in floor["departments"])
            room_ids = {room["id"] for room in floors[floor_id]["rooms"]}
            self.assertIn(agent["office_room"], room_ids, agent["agent_id"])

    def test_avatar_registry_keeps_one_hundred_future_slots_reserved(self):
        registry = load("avatar_registry.json")
        agents = load("agents.json")
        asset_ids = {item["asset_id"] for item in registry["avatars"]}
        self.assertGreaterEqual(registry["reserved_slots"], 100)
        self.assertGreaterEqual(registry["capacity"], registry["slots_used"] + registry["reserved_slots"])
        self.assertEqual(registry["slots_used"], len(registry["avatars"]))
        for agent in agents:
            self.assertIn(agent["avatar"]["asset_id"], asset_ids)
        # Briefs are not rendered assets; do not claim artwork exists before creation.
        self.assertTrue(all(item["asset_status"] == "BRIEF_ONLY_NOT_RENDERED"
                            for item in registry["avatars"]))

    def test_financial_division_is_research_only(self):
        coverage = load("market_coverage.json")
        self.assertEqual(coverage["mode"], "research_only")
        self.assertFalse(coverage["live_trading_enabled"])
        self.assertFalse(coverage["order_submission_enabled"])
        self.assertFalse(coverage["withdrawals_enabled"])
        self.assertGreaterEqual(len(coverage["asset_classes"]), 30)
        self.assertGreaterEqual(len(coverage["strategy_families"]), 30)

    def test_vegeta_is_acting_not_falsely_certified_as_expert(self):
        agents = load("agents.json")
        chief = next(agent for agent in agents if agent["agent_id"] == "vegeta")
        self.assertIn("acting", chief["role"])
        self.assertEqual(chief["career_seed"]["proficiency"], "UNASSESSED")
        self.assertEqual(chief["profile"]["evidence_status"], "declared_seed_not_yet_observed")


if __name__ == "__main__":
    unittest.main()
