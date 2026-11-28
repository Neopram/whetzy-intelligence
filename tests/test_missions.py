import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.missions import MissionStore

class MissionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); root=Path(self.temp.name)
        self.ledger=EventLedger(root/"events.db")
        self.store=MissionStore(root/"missions.db",self.ledger,owner_id="owner")
        self.store.create(mission_id="m1",title="Audit architecture",department="core",
            acceptance=["report with evidence"],created_by="owner")
    def tearDown(self): self.temp.cleanup()
    def test_authenticated_owner_session_can_approve_mission(self):
        import tempfile
        from pathlib import Path
        from wi.owner_auth import OwnerSessionAuthority
        auth = OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            Path(self.temp.name) / "owner-auth.db", owner_id="owner", ttl_seconds=300)
        self.store.transition("m1", "PLANNED", actor_id="owner")
        self.store.record_owner_approval_authenticated(owner_sessions=auth,
            owner_session=auth.issue(), mission_id="m1", approval_ref="approval:session",
            action_digest="sha256:exact-action")
        self.assertIsNotNone(self.store.get("m1"))

    def test_approval_gate_binds_owner_mission_and_action(self):
        self.store.transition("m1","PLANNED",actor_id="owner")
        self.store.transition("m1","AWAITING_APPROVAL",actor_id="director")
        with self.assertRaises(PermissionError):
            self.store.transition("m1","QUEUED",actor_id="director",approval_ref="approval:42",action_digest="sha256:exact")
        with self.assertRaises(PermissionError):
            self.store.record_owner_approval(mission_id="m1",approval_ref="wrong",owner_id="agent",action_digest="sha256:exact")
        self.store.record_owner_approval(mission_id="m1",approval_ref="approval:42",owner_id="owner",action_digest="sha256:exact")
        with self.assertRaises(PermissionError):
            self.store.transition("m1","QUEUED",actor_id="director",approval_ref="approval:42",action_digest="sha256:other")
        queued=self.store.transition("m1","QUEUED",actor_id="director",approval_ref="approval:42",action_digest="sha256:exact")
        self.assertEqual(queued.status,"QUEUED")
    def test_invalid_transition(self):
        with self.assertRaises(ValueError): self.store.transition("m1","RUNNING",actor_id="agent")
    def test_terminal_state(self):
        self.store.transition("m1","CANCELLED",actor_id="owner")
        with self.assertRaises(ValueError): self.store.transition("m1","QUEUED",actor_id="owner",approval_ref="ok",action_digest="sha256:ok")
    def test_duplicate_mission_rejected(self):
        with self.assertRaises(ValueError):
            self.store.create(mission_id="m1",title="duplicate",department="core",acceptance=["x"],created_by="owner")

if __name__ == "__main__": unittest.main()
