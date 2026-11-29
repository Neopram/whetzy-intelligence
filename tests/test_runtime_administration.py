import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, RuntimeDenied, SessionAuthority
from wi.runtime_administration import RuntimeAdministration


class RuntimeAdministrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "wi.sqlite3"
        self.owner_authority = OwnerSessionAuthority(
            b"owner-admin-test-secret-at-least-32-bytes",
            self.database, owner_id="FGT",
        )
        self.owner_token = self.owner_authority.issue()
        self.sessions = SessionAuthority(
            b"runtime-admin-test-secret-at-least-32-bytes",
            [AgentPrincipal("agent-a", "v1", ("core",), ("python",))],
            database=self.database,
        )
        self.ledger = EventLedger(self.database)
        self.admin = RuntimeAdministration(
            owner_sessions=self.owner_authority, runtime_sessions=self.sessions,
            ledger=self.ledger, owner_id="FGT",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_raw_owner_identifier_cannot_revoke_agent(self):
        with self.assertRaises(Exception):
            self.admin.revoke_agent(
                owner_token="FGT", agent_id="agent-a", reason_ref="evidence:1",
            )

    def test_owner_can_revoke_agent_and_all_existing_sessions(self):
        token = self.sessions.issue("agent-a")
        self.assertEqual(
            self.admin.revoke_agent(
                owner_token=self.owner_token, agent_id="agent-a",
                reason_ref="owner:revocation",
            ),
            1,
        )
        with self.assertRaises(RuntimeDenied):
            self.sessions.verify(token)
        with self.assertRaises(RuntimeDenied):
            self.sessions.issue("agent-a")
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_owner_can_revoke_one_runtime_session(self):
        token = self.sessions.issue("agent-a")
        self.admin.revoke_session(
            owner_token=self.owner_token, runtime_token=token,
            reason_ref="owner:session-revocation",
        )
        with self.assertRaises(RuntimeDenied):
            self.sessions.verify(token)
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_agent_revocation_remains_effective_when_ledger_append_fails(self):
        token = self.sessions.issue("agent-a")

        def fail_append(*args, **kwargs):
            raise OSError("ledger unavailable")

        original = self.ledger.append_in_transaction
        self.ledger.append_in_transaction = fail_append
        with self.assertRaises(OSError):
            self.admin.revoke_agent(
                owner_token=self.owner_token, agent_id="agent-a",
                reason_ref="owner:revocation-ledger-failure",
            )
        with self.assertRaises(RuntimeDenied):
            self.sessions.verify(token)
        with self.assertRaises(RuntimeDenied):
            self.sessions.issue("agent-a")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(1, db.execute("SELECT COUNT(*) FROM runtime_admin_audit_outbox WHERE status='PENDING'").fetchone()[0])
        self.ledger.append_in_transaction = original
        result = self.admin.reconcile_audit_outbox(owner_token=self.owner_token)
        self.assertEqual({"reconciled": 1, "pending": 0}, result)
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_session_revocation_remains_effective_when_ledger_append_fails(self):
        token = self.sessions.issue("agent-a")

        with patch.object(
            self.ledger, "append_in_transaction",
            side_effect=OSError("ledger unavailable"),
        ):
            with self.assertRaises(OSError):
                self.admin.revoke_session(
                    owner_token=self.owner_token, runtime_token=token,
                    reason_ref="owner:session-ledger-failure",
                )

        with self.assertRaises(RuntimeDenied):
            self.sessions.verify(token)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(
                1,
                db.execute(
                    "SELECT COUNT(*) FROM runtime_admin_audit_outbox WHERE status='PENDING'"
                ).fetchone()[0],
            )
        result = self.admin.reconcile_audit_outbox(owner_token=self.owner_token)
        self.assertEqual({"reconciled": 1, "pending": 0}, result)
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_rejects_split_authority_database(self):
        other = self.root / "other.sqlite3"
        other_owner = OwnerSessionAuthority(b"other-owner-admin-secret-at-least-32-bytes", other, owner_id="FGT")
        other_runtime = SessionAuthority(
            b"other-runtime-admin-secret-at-least-32-bytes",
            [AgentPrincipal("agent-a", "v1", ("core",), ("python",))], database=other)
        with self.assertRaisesRegex(ValueError, "must share one database"):
            RuntimeAdministration(owner_sessions=other_owner, runtime_sessions=other_runtime,
                ledger=self.ledger, owner_id="FGT")

    def test_missing_revocation_evidence_is_rejected(self):
        with self.assertRaises(ValueError):
            self.admin.revoke_agent(
                owner_token=self.owner_token, agent_id="agent-a", reason_ref=" ",
            )


if __name__ == "__main__":
    unittest.main()
