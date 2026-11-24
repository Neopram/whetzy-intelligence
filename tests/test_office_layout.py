"""Structural checks for the declarative, versioned WI office layout."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class OfficeLayoutTests(unittest.TestCase):
    def setUp(self):
        self.layout = json.loads((ROOT / "config" / "office_layout.json").read_text(encoding="utf-8"))
        self.schema = json.loads((ROOT / "config" / "office_layout.schema.json").read_text(encoding="utf-8"))

    def test_schema_and_layout_versions_are_aligned(self):
        self.assertEqual(self.layout["schema_version"], self.schema["properties"]["schema_version"]["const"])

    def test_required_corporate_floors_exist(self):
        self.assertEqual(set(self.layout["floors"]), {"whetzy", "financial", "core"})

    def test_room_ids_are_unique_per_floor_and_geometry_is_bounded(self):
        for floor_id, floor in self.layout["floors"].items():
            room_ids = [room["id"] for room in floor["rooms"]]
            self.assertEqual(len(room_ids), len(set(room_ids)), floor_id)
            for room in floor["rooms"]:
                with self.subTest(floor=floor_id, room=room["id"]):
                    self.assertGreaterEqual(room["x"], 0)
                    self.assertGreaterEqual(room["y"], 0)
                    self.assertGreaterEqual(room["w"], 80)
                    self.assertGreaterEqual(room["h"], 70)
                    self.assertLessEqual(room["x"] + room["w"], 1000)
                    self.assertLessEqual(room["y"] + room["h"], 610)
                    self.assertTrue(room["dept"])
                    self.assertIn(room["kind"], {"executive", "lab", "studio", "meeting", "library", "operations"})

    def test_rooms_do_not_overlap_on_each_floor(self):
        for floor_id, floor in self.layout["floors"].items():
            rooms = floor["rooms"]
            for index, first in enumerate(rooms):
                for second in rooms[index + 1:]:
                    overlap_x = first["x"] < second["x"] + second["w"] and second["x"] < first["x"] + first["w"]
                    overlap_y = first["y"] < second["y"] + second["h"] and second["y"] < first["y"] + first["h"]
                    self.assertFalse(overlap_x and overlap_y,
                        f"{floor_id}: {first['id']} overlaps {second['id']}")

    def test_division_floor_names_are_present(self):
        self.assertIn("WHETZY", self.layout["floors"]["whetzy"]["title"])
        self.assertIn("FINANCIAL", self.layout["floors"]["financial"]["title"])
        self.assertIn("WI CORE", self.layout["floors"]["core"]["title"])


if __name__ == "__main__":
    unittest.main()
