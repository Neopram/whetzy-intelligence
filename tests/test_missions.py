import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.missions import MissionStore

class MissionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); root=Path(self.temp.name)
        self.store=MissionStore(root/"missions.db",EventLedger(root/"events.db"))
        self.store.create(mission_id="m1",title="Audit architecture",department="core",
            acceptance=["report with evidence"],created_by="owner")
    def tearDown(self): self.temp.cleanup()
    def test_approval_gate(self):
        self.store.transition("m1","PLANNED",actor_id="owner")
        self.store.transition("m1","AWAITING_APPROVAL",actor_id="director")
        with self.assertRaises(PermissionError): self.store.transition("m1","QUEUED",actor_id="director")
        queued=self.store.transition("m1","QUEUED",actor_id="owner",approval_ref="approval:42")
        self.assertEqual(queued.status,"QUEUED")
    def test_invalid_transition(self):
        with self.assertRaises(ValueError): self.store.transition("m1","RUNNING",actor_id="agent")
    def test_terminal_state(self):
        self.store.transition("m1","CANCELLED",actor_id="owner")
        with self.assertRaises(ValueError): self.store.transition("m1","QUEUED",actor_id="owner",approval_ref="ok")

if __name__ == "__main__": unittest.main()
