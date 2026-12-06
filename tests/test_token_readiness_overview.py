from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerSessionAuthority
from wi.token_readiness_overview import TokenReadinessOverview


class TokenReadinessOverviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.owners = OwnerSessionAuthority(
            b"token-overview-owner-secret-32bytes",
            self.database, owner_id="FGT", ttl_seconds=300,
        )
        self.owner = self.owners.issue()
        self.service = TokenReadinessOverview(
            self.database, owner_sessions=self.owners, owner_id="FGT"
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_all_launch_kill_switches_are_explicitly_disabled(self):
        result = self.service.snapshot(owner_session=self.owner)
        self.assertEqual("BLOCKED", result["launch_eligibility"])
        self.assertTrue(result["kill_switches_all_disabled"])
        self.assertTrue(all(value == "DISABLED" for value in result["kill_switches"].values()))
        self.assertEqual("NONE", result["actual_cash"])
        self.assertEqual("NONE", result["actual_tokens"])
        self.assertEqual("NOT_PROVIDED", result["external_legal_clearance"])
        self.assertEqual("NOT_PROVIDED", result["external_security_audit"])

    def test_overview_is_bounded_and_has_explicit_blockers(self):
        result = self.service.snapshot(owner_session=self.owner)
        self.assertGreaterEqual(len(result["blockers"]), 5)
        self.assertIn("publication", result["kill_switches"])
        self.assertIn("investor_solicitation", result["kill_switches"])
        self.assertIn("wallet_connection", result["kill_switches"])

    def test_owner_revocation_is_checked_inside_overview_read_transaction(self):
        self.owners.revoke(self.owner)
        with self.assertRaises(PermissionError):
            self.service.snapshot(owner_session=self.owner)

    def test_invalid_owner_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.service.snapshot(owner_session="not-a-session")


if __name__ == "__main__":
    unittest.main()
