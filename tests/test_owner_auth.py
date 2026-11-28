"""Regression tests for durable owner-session authentication."""
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from wi.owner_auth import OwnerAuthenticationError, OwnerSessionAuthority, configured_owner_id, verify_mission_control_principal, verify_owner_token


class OwnerSessionAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.db"
        self.secret = b"owner-session-test-secret-32-bytes-minimum!!"
        self.auth = OwnerSessionAuthority(self.secret, self.db, owner_id="FGT", ttl_seconds=300)

    def tearDown(self):
        self.temp.cleanup()

    def test_founder_identity_defaults_to_fgt_and_is_shared_by_bearer_auth(self):
        token = "x" * 40
        with patch.dict(os.environ, {"WI_OWNER_ACCESS_TOKEN": token}, clear=True):
            self.assertEqual(configured_owner_id(), "FGT")
            self.assertEqual(verify_owner_token(token)["actor_id"], "FGT")
        with patch.dict(os.environ, {"WI_OWNER_ACCESS_TOKEN": token, "WI_OWNER_ID": "legacy-owner"}, clear=True):
            self.assertEqual(configured_owner_id(), "legacy-owner")
            self.assertEqual(verify_owner_token(token)["actor_id"], "legacy-owner")

    def test_mission_control_does_not_fallback_to_bootstrap_when_sessions_exist(self):
        bootstrap = "bootstrap-credential-for-owner-session-tests"
        with patch.dict(os.environ, {"WI_OWNER_ACCESS_TOKEN": bootstrap, "WI_OWNER_ID": "FGT"}, clear=True):
            with self.assertRaises(OwnerAuthenticationError):
                verify_mission_control_principal(bootstrap, self.auth)
            session = self.auth.issue()
            principal = verify_mission_control_principal(session, self.auth)
            self.assertEqual(principal["actor_id"], "FGT")
            self.assertEqual(principal["role"], "OWNER")

    def test_bootstrap_bearer_is_only_a_fallback_without_session_authority(self):
        bootstrap = "bootstrap-credential-for-owner-session-tests"
        with patch.dict(os.environ, {"WI_OWNER_ACCESS_TOKEN": bootstrap, "WI_OWNER_ID": "FGT"}, clear=True):
            principal = verify_mission_control_principal(bootstrap, None)
            self.assertEqual(principal["actor_id"], "FGT")
            self.assertEqual(principal["role"], "OWNER")

    def test_issue_verify_and_restart_persistence(self):
        token = self.auth.issue()
        identity = self.auth.verify(token)
        self.assertEqual(identity.owner_id, "FGT")
        restarted = OwnerSessionAuthority(self.secret, self.db, owner_id="FGT", ttl_seconds=300)
        self.assertEqual(restarted.verify(token).nonce, identity.nonce)

    def test_tampered_and_wrong_owner_tokens_are_rejected(self):
        token = self.auth.issue()
        with self.assertRaises(OwnerAuthenticationError):
            self.auth.verify(token + "x")
        other = OwnerSessionAuthority(self.secret, self.db,
                                      owner_id="OTHER", ttl_seconds=300)
        with self.assertRaises(OwnerAuthenticationError):
            other.verify(token)

    def test_revocation_is_durable(self):
        token = self.auth.issue()
        self.auth.revoke(token)
        with self.assertRaises(OwnerAuthenticationError):
            self.auth.verify(token)

    def test_revoke_all_invalidates_every_active_session(self):
        tokens = [self.auth.issue() for _ in range(3)]
        self.assertEqual(self.auth.revoke_all(), 3)
        for token in tokens:
            with self.assertRaises(OwnerAuthenticationError):
                self.auth.verify(token)

    def test_rotation_invalidates_old_sessions_and_old_hosts(self):
        token = self.auth.issue()
        new_secret = b"rotated-owner-session-secret-32-bytes!!"
        self.assertEqual(self.auth.rotate_secret(new_secret), 1)
        with self.assertRaises(OwnerAuthenticationError):
            self.auth.verify(token)
        with self.assertRaises(OwnerAuthenticationError):
            OwnerSessionAuthority(self.secret, self.db, owner_id="FGT", ttl_seconds=300)
        current = OwnerSessionAuthority(new_secret, self.db, owner_id="FGT", ttl_seconds=300)
        self.assertEqual(current.verify(current.issue()).owner_id, "FGT")

    def test_verify_can_share_the_callers_write_transaction(self):
        token = self.auth.issue()
        with sqlite3.connect(self.db, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            identity = self.auth.verify(token, _connection=db)
            self.assertEqual(identity.owner_id, "FGT")
        self.auth.revoke(token)
        with sqlite3.connect(self.db, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaises(OwnerAuthenticationError):
                self.auth.verify(token, _connection=db)

    def test_secret_and_ttl_are_bounded(self):
        with self.assertRaises(ValueError):
            OwnerSessionAuthority(b"short", self.db)
        with self.assertRaises(ValueError):
            OwnerSessionAuthority(self.secret, self.db, ttl_seconds=30)


if __name__ == "__main__":
    unittest.main()
