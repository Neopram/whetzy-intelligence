"""Tests for the versioned event producer behind WI office presence."""
import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.presence import PresenceService


class PresenceServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.service = PresenceService(self.ledger)

    def tearDown(self):
        self.temp.cleanup()

    def test_records_versioned_room_presence(self):
        result = self.service.record(agent_id="agent-a", runtime_version="model:v1",
                                     session_ref="session:opaque-1", floor_id="whetzy",
                                     location_id="engineering", status="WORKING",
                                     mission_id="mission:1")
        event = self.ledger.list_events(limit=1, latest=True)[0]
        self.assertEqual(result["event_id"], event.event_id)
        self.assertEqual(event.event_type, "agent.location.changed")
        self.assertEqual(event.actor_id, "agent-a")
        self.assertEqual(event.payload["schema_version"], "1.0.0")
        self.assertEqual(event.payload["session_ref"], "session:opaque-1")

    def test_unknown_room_and_status_are_rejected(self):
        with self.assertRaises(ValueError):
            self.service.record(agent_id="agent-a", runtime_version="model:v1",
                                session_ref="session:1", floor_id="whetzy",
                                location_id="unknown-room", status="WORKING")
        with self.assertRaises(ValueError):
            self.service.record(agent_id="agent-a", runtime_version="model:v1",
                                session_ref="session:1", floor_id="whetzy",
                                location_id="engineering", status="PLAYING")


    def test_unassigned_runtime_generation_cannot_emit_presence(self):
        with self.assertRaises(ValueError):
            self.service.record(agent_id="agent-a", runtime_version="unassigned",
                                session_ref="session:1", floor_id="whetzy",
                                location_id="engineering", status="IDLE")
\n    def test_session_reference_is_required_and_not_a_bearer_secret(self):
        with self.assertRaises(ValueError):
            self.service.record(agent_id="agent-a", runtime_version="model:v1",
                                session_ref="", floor_id="whetzy",
                                location_id="engineering", status="IDLE")


if __name__ == "__main__":
    unittest.main()
