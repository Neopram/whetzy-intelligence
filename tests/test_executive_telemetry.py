"""Regression contracts for evidence-labelled executive telemetry."""
from __future__ import annotations
import sqlite3
import tempfile
import unittest
from pathlib import Path
from wi.executive_telemetry import ExecutiveTelemetry
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority

class ExecutiveTelemetryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.database)
        self.sessions = OwnerSessionAuthority(b"executive-telemetry-test-secret-32bytes",
            self.database, owner_id="FGT", ttl_seconds=300)
        self.token = self.sessions.issue()
        self.telemetry = ExecutiveTelemetry(str(self.database), ledger=self.ledger,
            owner_sessions=self.sessions, runtime_host={}, owner_id="FGT")
    def tearDown(self):
        self.temp.cleanup()
    def test_missing_sources_are_unavailable_not_fabricated(self):
        result = self.telemetry.snapshot(owner_token=self.token)
        self.assertTrue(result["read_only"])
        self.assertFalse(result["polling_performed"])
        self.assertEqual(result["sources"]["runtime"]["status"], "UNAVAILABLE")
        self.assertEqual(result["sources"]["workers"]["status"], "UNAVAILABLE")
        self.assertEqual(result["sources"]["scheduler"]["status"], "UNAVAILABLE")
        self.assertEqual(result["sources"]["business_finance"]["status"], "UNAVAILABLE")
        self.assertIsNone(result["sources"]["business_finance"]["value"])
    def test_ledger_and_missions_have_provenance_and_freshness(self):
        self.ledger.append(actor_id="test", actor_version="test-v1", domain="test",
            event_type="telemetry.fixture", aggregate_id="fixture", correlation_id="fixture",
            payload={"ok": True})
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE missions(mission_id TEXT,status TEXT)")
            db.execute("INSERT INTO missions VALUES('m-1','QUEUED')")
        result = self.telemetry.snapshot(owner_token=self.token)
        ledger = result["sources"]["ledger"]
        missions = result["sources"]["missions"]
        self.assertEqual(ledger["status"], "VERIFIED")
        self.assertEqual(ledger["value"]["event_count"], 1)
        self.assertEqual(missions["status"], "VERIFIED")
        self.assertEqual(missions["value"]["by_status"]["QUEUED"], 1)
        self.assertTrue(ledger["source"])
        self.assertTrue(ledger["observed_at"])
        self.assertTrue(ledger["expires_at"])
    def test_invalid_owner_session_is_rejected(self):
        self.sessions.revoke(self.token)
        with self.assertRaises(PermissionError):
            self.telemetry.snapshot(owner_token=self.token)

    def test_owner_session_is_verified_inside_the_same_read_transaction(self):
        original = self.sessions.verify
        calls = []
        def verify_in_transaction(value, *, _connection=None):
            self.assertIsNotNone(_connection)
            self.assertTrue(_connection.in_transaction)
            calls.append(True)
            return original(value, _connection=_connection)
        self.sessions.verify = verify_in_transaction
        try:
            self.telemetry.snapshot(owner_token=self.token)
        finally:
            self.sessions.verify = original
        self.assertTrue(calls)

    def test_constructor_rejects_split_ledger_or_owner_session_database(self):
        other = Path(self.temp.name) / "other.sqlite3"
        other_sessions = OwnerSessionAuthority(b"other-executive-telemetry-secret", other, owner_id="FGT")
        with self.assertRaises(ValueError):
            ExecutiveTelemetry(str(self.database), ledger=EventLedger(other),
                owner_sessions=self.sessions, runtime_host={}, owner_id="FGT")
        with self.assertRaises(ValueError):
            ExecutiveTelemetry(str(self.database), ledger=self.ledger,
                owner_sessions=other_sessions, runtime_host={}, owner_id="FGT")

if __name__ == "__main__":
    unittest.main()
