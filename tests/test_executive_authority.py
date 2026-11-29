"""Regression contracts for JARVIS's bounded executive authority."""
from __future__ import annotations
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from wi.executive_authority import ExecutiveAuthority, ExecutiveAuthorityError
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority

class ExecutiveAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.database)
        self.sessions = OwnerSessionAuthority(b"executive-authority-test-secret-32bytes",
            self.database, owner_id="FGT", ttl_seconds=300)
        self.token = self.sessions.issue()
        self.authority = ExecutiveAuthority(self.database, owner_sessions=self.sessions,
            ledger=self.ledger, owner_id="FGT")
    def tearDown(self):
        self.temp.cleanup()
    def test_observe_analyze_and_prepare_are_bounded_not_executed(self):
        for action, scope in (("read_status","OBSERVE"),("compare_options","ANALYZE"),
                              ("draft_plan","PREPARE")):
            result = self.authority.authorize(owner_token=self.token, action=action, scope=scope)
            self.assertTrue(result["allowed"])
            self.assertFalse(result["execution_performed"])
            self.assertFalse(result["authority_granted"])
    def test_fgt_reserved_actions_are_denied_even_in_allowed_scope(self):
        for action in ("spend","payments","withdraw","custody","live_trading",
                       "token_issuance","change_ownership","deploy_production","change_authority"):
            result = self.authority.authorize(owner_token=self.token, action=action, scope="PREPARE")
            self.assertFalse(result["allowed"])
            self.assertEqual(result["reason"], "FGT_RESERVED_NON_DELEGABLE")
    def test_unrecognized_scope_is_default_deny(self):
        result = self.authority.authorize(owner_token=self.token, action="execute_task", scope="PREPARE")
        self.assertFalse(result["allowed"])
        self.assertEqual(result["reason"], "ACTION_NOT_IN_JARVIS_MANDATE")
    def test_financial_execution_scope_is_denied(self):
        result = self.authority.authorize(owner_token=self.token, action="analyze_evidence", scope="FINANCIAL_EXECUTION")
        self.assertFalse(result["allowed"])
    def test_invalid_or_revoked_owner_session_is_rejected(self):
        self.sessions.revoke(self.token)
        with self.assertRaises(ExecutiveAuthorityError):
            self.authority.authorize(owner_token=self.token, action="read", scope="OBSERVE")
    def test_snapshot_exposes_no_execution_or_delegation_admin(self):
        result = self.authority.snapshot(owner_token=self.token)
        self.assertEqual(result["principal_id"], "JARVIS")
        self.assertTrue(result["default_deny"])
        self.assertFalse(result["execution_capability"])
        self.assertFalse(result["delegation_administration"])
        self.assertFalse(result["rank_xp_academy_or_votes_grant_authority"])
    def test_authority_audit_and_ledger_roll_back_together(self):
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaises(RuntimeError):
                self.authority.authorize(owner_token=self.token, action="read", scope="OBSERVE")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM executive_authority_audit").fetchone()[0], 0)
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM ledger_events").fetchone()[0], 0)

    def test_constructor_rejects_split_owner_or_ledger_database(self):
        with tempfile.TemporaryDirectory() as td:
            other = Path(td) / "other.sqlite3"
            other_sessions = OwnerSessionAuthority(b"executive-authority-other-secret-32",
                other, owner_id="FGT", ttl_seconds=300)
            with self.assertRaisesRegex(ValueError, "must share one database"):
                ExecutiveAuthority(self.database, owner_sessions=other_sessions,
                    ledger=self.ledger, owner_id="FGT")

    def test_audit_is_append_only_and_ledger_linked(self):
        self.authority.authorize(owner_token=self.token, action="read", scope="OBSERVE")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM executive_authority_audit").fetchone()[0], 1)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE executive_authority_audit SET reason='rewritten' WHERE audit_id=1")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM executive_authority_audit WHERE audit_id=1")
        self.assertTrue(self.ledger.verify_chain()[0])


    def test_snapshot_verifies_owner_inside_read_transaction(self):
        original=self.sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.sessions.verify=verify_in_transaction
        self.authority.snapshot(owner_token=self.token)
        self.assertEqual(observed,[True])
        revoked=self.sessions.issue()
        original(revoked)
        self.sessions.revoke(revoked)
        with self.assertRaises(ExecutiveAuthorityError):
            self.authority.snapshot(owner_token=revoked)

if __name__ == "__main__":
    unittest.main()
