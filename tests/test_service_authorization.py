"""Focused policy tests for request-scoped privileged-service authorization."""
import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.service_authorization import build_service_authorizer


class ServiceAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.owner = OwnerSessionAuthority(
            b"owner-session-test-secret-32-bytes-minimum!!", self.db, owner_id="FGT"
        )
        self.runtime = SessionAuthority(
            b"runtime-session-test-secret-32-bytes-minimum!!",
            [AgentPrincipal("agent-a", "v1", ("research",), ("analysis",), clearance_level="C4", compartments=("COUNCIL-SECRET",)),
             AgentPrincipal("agent-low", "v1", ("research",), ("analysis",), clearance_level="C3", compartments=("GLOBAL",))],
            self.db,
        )
        self.owner_token = self.owner.issue()
        self.agent_token = self.runtime.issue("agent-a")
        self.low_clearance_token = self.runtime.issue("agent-low")
        self.authorize = build_service_authorizer(
            owner_sessions=self.owner, runtime_sessions=self.runtime,
            owner_id="FGT", database=str(self.db),
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_owner_session_only_authorizes_owner_actions(self):
        import sqlite3
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN")
            self.authorize(db, "FGT", "governance.add_member", self.owner_token)
            with self.assertRaises(PermissionError):
                self.authorize(db, "FGT", "governance.vote", self.owner_token)

    def test_agent_session_only_authorizes_agent_actions(self):
        import sqlite3
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN")
            self.authorize(db, "agent-a", "governance.vote", self.agent_token)
            with self.assertRaises(PermissionError):
                self.authorize(db, "FGT", "governance.vote", self.agent_token)

    def test_council_vote_requires_c4_and_council_secret(self):
        import sqlite3
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN")
            with self.assertRaises(PermissionError):
                self.authorize(db, "agent-low", "governance.vote", self.low_clearance_token)

    def test_forged_actor_and_unknown_action_are_denied(self):
        import sqlite3
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN")
            with self.assertRaises(PermissionError):
                self.authorize(db, "other-agent", "governance.vote", self.agent_token)
            with self.assertRaises(PermissionError):
                self.authorize(db, "FGT", "governance.drop_database", self.owner_token)

    def test_revoked_sessions_are_denied(self):
        import sqlite3
        self.owner.revoke(self.owner_token)
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN")
            with self.assertRaises(PermissionError):
                self.authorize(db, "FGT", "governance.add_member", self.owner_token)

    def test_revoked_agent_session_is_denied(self):
        import sqlite3
        self.runtime.revoke_session(self.agent_token)
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN")
            with self.assertRaises(PermissionError):
                self.authorize(db, "agent-a", "governance.vote", self.agent_token)

    def test_authorities_must_share_canonical_database(self):
        other = Path(self.temp.name) / "other.sqlite3"
        with self.assertRaises(ValueError):
            build_service_authorizer(
                owner_sessions=self.owner, runtime_sessions=self.runtime,
                owner_id="FGT", database=str(other),
            )

    def test_authorizer_rejects_noncanonical_connection(self):
        import sqlite3
        other = Path(self.temp.name) / "other.sqlite3"
        with sqlite3.connect(other) as db:
            db.execute("BEGIN")
            with self.assertRaises(PermissionError):
                self.authorize(db, "FGT", "governance.add_member", self.owner_token)

    def test_authorizer_requires_an_active_transaction(self):
        import sqlite3
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(PermissionError):
                self.authorize(db, "FGT", "governance.add_member", self.owner_token)

    def test_missing_authority_is_deny_by_default(self):
        import sqlite3
        denied = build_service_authorizer(
            owner_sessions=None, runtime_sessions=None, owner_id="FGT",
            database=str(self.db),
        )
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN")
            with self.assertRaises(PermissionError):
                denied(db, "FGT", "governance.add_member", self.owner_token)
            with self.assertRaises(PermissionError):
                denied(db, "agent-a", "governance.vote", self.agent_token)


if __name__ == "__main__":
    unittest.main()
