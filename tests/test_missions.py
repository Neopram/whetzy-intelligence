import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

from wi.ledger import EventLedger
from wi.missions import MissionStore


class MissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.db"
        self.ledger = EventLedger(self.db)
        self.store = MissionStore(self.db, self.ledger, owner_id="owner")
        self.store.create(mission_id="m1", title="Audit architecture", department="core",
            acceptance=["report with evidence"], created_by="owner")

    def tearDown(self):
        self.temp.cleanup()

    def _event_count(self, event_type, aggregate_id="m1"):
        return len([event for event in self.ledger.list_events(aggregate_id=aggregate_id, limit=1000)
                    if event.event_type == event_type])

    def test_authenticated_owner_session_can_approve_mission(self):
        from wi.owner_auth import OwnerSessionAuthority
        auth = OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            self.db, owner_id="owner", ttl_seconds=300)
        self.store.transition("m1", "PLANNED", actor_id="owner")
        self.store.record_owner_approval_authenticated(owner_sessions=auth,
            owner_session=auth.issue(), mission_id="m1", approval_ref="approval:session",
            action_digest="sha256:exact-action")
        self.assertEqual(self._event_count("mission.owner_approved"), 1)

    def test_authenticated_approval_verifies_owner_inside_shared_write_transaction(self):
        authority = SimpleNamespace(database=str(self.db.resolve()), owner_id="owner")
        def verify(token, *, _connection=None):
            self.assertEqual(token, "owner-token")
            self.assertIsNotNone(_connection)
            self.assertTrue(_connection.in_transaction)
            return SimpleNamespace(owner_id="owner")
        authority.verify = verify
        self.store.transition("m1", "PLANNED", actor_id="owner")
        self.store.record_owner_approval_authenticated(owner_sessions=authority,
            owner_session="owner-token", mission_id="m1", approval_ref="approval:tx",
            action_digest="sha256:tx")
        self.assertEqual(self._event_count("mission.owner_approved"), 1)

    def test_authenticated_approval_rejects_separate_owner_session_database(self):
        from wi.owner_auth import OwnerSessionAuthority
        auth = OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            Path(self.temp.name) / "separate-auth.db", owner_id="owner", ttl_seconds=300)
        with self.assertRaisesRegex(ValueError, "same SQLite database"):
            self.store.record_owner_approval_authenticated(owner_sessions=auth,
                owner_session=auth.issue(), mission_id="m1", approval_ref="approval:separate",
                action_digest="sha256:separate")

    def test_revoked_owner_session_cannot_record_approval(self):
        from wi.owner_auth import OwnerSessionAuthority, OwnerAuthenticationError
        auth = OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            self.db, owner_id="owner", ttl_seconds=300)
        token = auth.issue()
        auth.revoke(token)
        self.store.transition("m1", "PLANNED", actor_id="owner")
        with self.assertRaises(OwnerAuthenticationError):
            self.store.record_owner_approval_authenticated(owner_sessions=auth,
                owner_session=token, mission_id="m1", approval_ref="approval:revoked",
                action_digest="sha256:revoked")
        self.assertEqual(self._event_count("mission.owner_approved"), 0)

    def test_approval_gate_binds_owner_mission_and_action(self):
        self.store.transition("m1", "PLANNED", actor_id="owner")
        self.store.transition("m1", "AWAITING_APPROVAL", actor_id="director")
        with self.assertRaises(PermissionError):
            self.store.transition("m1", "QUEUED", actor_id="director",
                approval_ref="approval:42", action_digest="sha256:exact")
        with self.assertRaises(PermissionError):
            self.store.record_owner_approval(mission_id="m1", approval_ref="wrong",
                owner_id="agent", action_digest="sha256:exact")
        self.store.record_owner_approval(mission_id="m1", approval_ref="approval:42",
            owner_id="owner", action_digest="sha256:exact")
        with self.assertRaises(PermissionError):
            self.store.transition("m1", "QUEUED", actor_id="director",
                approval_ref="approval:42", action_digest="sha256:other")
        queued = self.store.transition("m1", "QUEUED", actor_id="director",
            approval_ref="approval:42", action_digest="sha256:exact")
        self.assertEqual(queued.status, "QUEUED")

    def test_create_rolls_back_ledger_event_when_mission_insert_fails(self):
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TRIGGER reject_mission_insert BEFORE INSERT ON missions
                WHEN NEW.mission_id='fail-create' BEGIN SELECT RAISE(ABORT,'injected insert failure'); END""")
        before = self._event_count("mission.created", "fail-create")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.create(mission_id="fail-create", title="Injected failure",
                department="core", acceptance=["x"], created_by="owner")
        self.assertEqual(self._event_count("mission.created", "fail-create"), before)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_approval_rolls_back_ledger_event_when_approval_insert_fails(self):
        self.store.transition("m1", "PLANNED", actor_id="owner")
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TRIGGER reject_mission_approval BEFORE INSERT ON mission_approvals
                BEGIN SELECT RAISE(ABORT,'injected approval failure'); END""")
        before = self._event_count("mission.owner_approved")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.record_owner_approval(mission_id="m1", approval_ref="approval:fail",
                owner_id="owner", action_digest="sha256:fail")
        self.assertEqual(self._event_count("mission.owner_approved"), before)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_transition_rolls_back_ledger_event_when_mission_update_fails(self):
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TRIGGER reject_mission_update BEFORE UPDATE ON missions
                WHEN NEW.mission_id='m1' BEGIN SELECT RAISE(ABORT,'injected update failure'); END""")
        before = self._event_count("mission.status_changed")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.transition("m1", "PLANNED", actor_id="owner")
        self.assertEqual(self.store.get("m1").status, "DRAFT")
        self.assertEqual(self._event_count("mission.status_changed"), before)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_mission_store_rejects_ledger_on_a_different_database(self):
        other_ledger = EventLedger(Path(self.temp.name) / "other.db")
        with self.assertRaisesRegex(ValueError, "same SQLite database"):
            MissionStore(self.db, other_ledger, owner_id="owner")

    def test_concurrent_same_mission_transition_commits_one_state_change_and_one_event(self):
        barrier = threading.Barrier(2)
        def attempt():
            barrier.wait(timeout=5)
            try:
                self.store.transition("m1", "PLANNED", actor_id="owner")
                return "committed"
            except ValueError:
                return "rejected"
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: attempt(), range(2)))
        self.assertEqual(sorted(outcomes), ["committed", "rejected"])
        self.assertEqual(self.store.get("m1").status, "PLANNED")
        self.assertEqual(self._event_count("mission.status_changed"), 1)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_concurrent_duplicate_mission_creation_commits_one_row_and_one_event(self):
        barrier = threading.Barrier(2)
        def attempt():
            barrier.wait(timeout=5)
            try:
                self.store.create(mission_id="concurrent-create", title="Concurrent",
                    department="core", acceptance=["x"], created_by="owner")
                return "committed"
            except ValueError:
                return "rejected"
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: attempt(), range(2)))
        self.assertEqual(sorted(outcomes), ["committed", "rejected"])
        with sqlite3.connect(self.db) as db:
            row_count = db.execute("SELECT COUNT(*) FROM missions WHERE mission_id=?",
                ("concurrent-create",)).fetchone()[0]
        self.assertEqual(row_count, 1)
        self.assertEqual(self._event_count("mission.created", "concurrent-create"), 1)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_invalid_transition(self):
        with self.assertRaises(ValueError):
            self.store.transition("m1", "RUNNING", actor_id="agent")

    def test_terminal_state(self):
        self.store.transition("m1", "CANCELLED", actor_id="owner")
        with self.assertRaises(ValueError):
            self.store.transition("m1", "QUEUED", actor_id="owner",
                approval_ref="ok", action_digest="sha256:ok")

    def test_duplicate_mission_rejected(self):
        with self.assertRaises(ValueError):
            self.store.create(mission_id="m1", title="duplicate", department="core",
                acceptance=["x"], created_by="owner")



    def test_legacy_mission_schema_migrates_additively_and_preserves_rows(self):
        legacy_db = Path(self.temp.name) / "legacy-missions.sqlite3"
        legacy_ledger = EventLedger(legacy_db)
        with sqlite3.connect(legacy_db) as db:
            db.execute("""CREATE TABLE missions(
                mission_id TEXT PRIMARY KEY,title TEXT NOT NULL,department TEXT NOT NULL,
                status TEXT NOT NULL,acceptance_json TEXT NOT NULL,created_by TEXT NOT NULL)""")
            db.execute("INSERT INTO missions VALUES(?,?,?,?,?,?)",
                ("legacy-1","Legacy mission","core","PLANNED",'["review"]',"owner"))
            db.execute("""CREATE TABLE mission_approvals(
                approval_ref TEXT PRIMARY KEY,mission_id TEXT NOT NULL,
                approved_by TEXT NOT NULL,approved_at TEXT NOT NULL)""")
            db.execute("INSERT INTO mission_approvals VALUES(?,?,?,?)",
                ("legacy-approval","legacy-1","owner","2026-01-01T00:00:00Z"))
        migrated = MissionStore(legacy_db, legacy_ledger, owner_id="owner")
        mission = migrated.get("legacy-1")
        self.assertEqual(mission.status,"PLANNED")
        self.assertTrue(mission.owner_approval_required)
        self.assertIsNone(mission.approval_ref)
        with sqlite3.connect(legacy_db) as db:
            legacy_approval = db.execute("""SELECT mission_id,approved_by,action_digest,approved_at
                FROM mission_approvals WHERE approval_ref='legacy-approval'""").fetchone()
            columns = {row[1] for row in db.execute("PRAGMA table_info(missions)")}
        self.assertEqual(legacy_approval,("legacy-1","owner","","2026-01-01T00:00:00Z"))
        self.assertTrue({"owner_approval_required","approval_ref","updated_at"} <= columns)
        migrated.record_owner_approval(mission_id="legacy-1",approval_ref="new-approval",
            owner_id="owner",action_digest="sha256:exact-action")
        queued = migrated.transition("legacy-1","QUEUED",actor_id="owner",
            approval_ref="new-approval",action_digest="sha256:exact-action")
        self.assertEqual(queued.status,"QUEUED")
        self.assertTrue(legacy_ledger.verify_chain()[0])



if __name__ == "__main__":
    unittest.main()
