"""Regression contracts for immutable deterministic executive briefings."""
from __future__ import annotations
import sqlite3
import tempfile
import unittest
from pathlib import Path
from wi.executive_briefing import ExecutiveBriefing
from wi.executive_telemetry import ExecutiveTelemetry
from wi.executive_alerts import ExecutiveAlertQueue
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority

class ExecutiveBriefingTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.database=Path(self.temp.name)/"wi.sqlite3"
        self.ledger=EventLedger(self.database)
        self.sessions=OwnerSessionAuthority(b"executive-briefing-test-secret-32bytes",self.database,
            owner_id="FGT",ttl_seconds=300)
        self.token=self.sessions.issue()
        self.telemetry=ExecutiveTelemetry(str(self.database),ledger=self.ledger,
            owner_sessions=self.sessions,runtime_host={},owner_id="FGT")
        self.alerts=ExecutiveAlertQueue(self.database,owner_sessions=self.sessions,
            ledger=self.ledger,owner_id="FGT")
        self.briefing=ExecutiveBriefing(self.database,owner_sessions=self.sessions,
            ledger=self.ledger,telemetry=self.telemetry,alerts=self.alerts,owner_id="FGT")
    def tearDown(self):self.temp.cleanup()
    def test_daily_briefing_is_deterministic_and_immutable(self):
        first=self.briefing.generate(owner_token=self.token,briefing_date="2026-11-25")
        second=self.briefing.generate(owner_token=self.token,briefing_date="2026-11-25")
        self.assertFalse(first["reused_existing"]);self.assertTrue(second["reused_existing"])
        self.assertEqual(first["content_digest"],second["content_digest"])
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM executive_briefings WHERE briefing_date='2026-11-25'")
    def test_unavailable_sources_are_not_claimed_verified_and_revenue_not_inferred(self):
        result=self.briefing.generate(owner_token=self.token,briefing_date="2026-11-26")
        content=result["content"]
        self.assertTrue(content["source_state"]["unavailable"])
        self.assertFalse(content["revenue"]["projected_as_collected"])
        self.assertEqual(content["revenue"]["status"],"NOT_INCLUDED")
        self.assertFalse(content["execution_performed"])
    def test_owner_authentication_is_required(self):
        with self.assertRaises(PermissionError):
            self.briefing.generate(owner_token="invalid",briefing_date="2026-11-27")
        with self.assertRaises(PermissionError):
            self.briefing.get(owner_token="invalid")
    def test_get_latest_returns_persisted_briefing(self):
        generated=self.briefing.generate(owner_token=self.token,briefing_date="2026-11-28")
        fetched=self.briefing.get(owner_token=self.token)
        self.assertEqual(fetched["briefing_id"],generated["briefing_id"])

    def test_owner_session_is_verified_inside_briefing_read_and_write_transactions(self):
        original = self.sessions.verify
        calls = []
        def verify_in_transaction(value, *, _connection=None):
            self.assertIsNotNone(_connection)
            self.assertTrue(_connection.in_transaction)
            calls.append(True)
            return original(value, _connection=_connection)
        self.sessions.verify = verify_in_transaction
        try:
            self.briefing.generate(owner_token=self.token,briefing_date="2026-11-29")
            self.briefing.get(owner_token=self.token,briefing_date="2026-11-29")
        finally:
            self.sessions.verify = original
        self.assertGreaterEqual(len(calls), 4)

    def test_constructor_rejects_split_ledger_or_owner_session_database(self):
        other = Path(self.temp.name) / "other.sqlite3"
        other_sessions = OwnerSessionAuthority(b"other-executive-briefing-secret-32-bytes",other,owner_id="FGT")
        with self.assertRaises(ValueError):
            ExecutiveBriefing(self.database,owner_sessions=self.sessions,ledger=EventLedger(other),
                telemetry=self.telemetry,alerts=self.alerts,owner_id="FGT")
        with self.assertRaises(ValueError):
            ExecutiveBriefing(self.database,owner_sessions=other_sessions,ledger=self.ledger,
                telemetry=self.telemetry,alerts=self.alerts,owner_id="FGT")

if __name__=="__main__":unittest.main()
