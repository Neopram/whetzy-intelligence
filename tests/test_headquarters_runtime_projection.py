from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class HeadquartersRuntimeProjectionTests(unittest.TestCase):
    def test_room_inspector_uses_persisted_tasks_missions_and_presence(self):
        js=(ROOT/"ui"/"app.js").read_text(encoding="utf-8")
        self.assertIn("function renderRoomInspector(room)",js)
        self.assertIn("state.tasks.filter",js)
        self.assertIn("state.missions.filter",js)
        self.assertIn("Object.values(state.presence)",js)
        self.assertIn("presenceFresh(p)",js)
        self.assertIn("EXPLICIT ROOM PRESENCE",js)
        self.assertIn("LINKED DURABLE WORK",js)

    def test_room_projection_distinguishes_profiles_from_live_occupancy(self):
        js=(ROOT/"ui"/"app.js").read_text(encoding="utf-8")
        self.assertIn("REGISTERED PROFILES · NOT OCCUPANCY",js)
        self.assertIn("Only authenticated, fresh ledger presence events count as live.",js)
        self.assertIn("No room action starts work.",js)

    def test_room_projection_does_not_add_execution_or_mutation_calls(self):
        js=(ROOT/"ui"/"app.js").read_text(encoding="utf-8")
        start=js.index("function renderRoomInspector(room)")
        end=js.index("\nasync function openModal",start)
        room=js[start:end]
        self.assertNotIn("ownerRequest(",room)
        self.assertNotIn("fetch(",room)
        self.assertNotIn("runtimeControl(",room)

if __name__=="__main__":
    unittest.main()
