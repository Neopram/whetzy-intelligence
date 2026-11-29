import os
import tempfile
import sqlite3
import unittest
from pathlib import Path
from wi.ledger import EventLedger

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.ledger = EventLedger(Path(self.temp.name) / "wi.db")
    def tearDown(self): self.temp.cleanup()
    def add(self, payload):
        return self.ledger.append(actor_id="tester", actor_version="v1", domain="core",
            event_type="test.event", aggregate_id="test-1", correlation_id="c1", payload=payload)
    def test_append_in_transaction_rolls_back_with_domain_state(self):
        with sqlite3.connect(self.ledger.database) as db:
            db.execute("CREATE TABLE domain_probe (probe_id TEXT PRIMARY KEY)")
        with self.assertRaises(RuntimeError):
            with sqlite3.connect(self.ledger.database) as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("INSERT INTO domain_probe VALUES ('atomic-probe')")
                self.ledger.append_in_transaction(db,actor_id="tester",actor_version="v1",
                    domain="core",event_type="atomic.test",aggregate_id="probe",
                    correlation_id="probe",payload={"state":"same-transaction"})
                raise RuntimeError("force rollback")
        with sqlite3.connect(self.ledger.database) as db:
            self.assertIsNone(db.execute("SELECT 1 FROM domain_probe WHERE probe_id='atomic-probe'").fetchone())
        self.assertEqual(self.ledger.list_events(),[])
    def test_relative_database_path_remains_stable_after_working_directory_change(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            try:
                os.chdir(first)
                ledger = EventLedger("relative.db")
                expected = str((Path(first) / "relative.db").resolve())
                self.assertEqual(ledger.database, expected)
                os.chdir(second)
                ledger.append(actor_id="tester", actor_version="v1", domain="core",
                    event_type="stable.path", aggregate_id="path-test", correlation_id="path-test",
                    payload={"stable": True})
                self.assertTrue(Path(expected).exists())
                with sqlite3.connect(expected) as db:
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0], 1)
                self.assertFalse((Path(second) / "relative.db").exists())
            finally:
                os.chdir(original)
    def test_event_ledger_rejects_private_in_memory_database(self):
        with self.assertRaisesRegex(ValueError, "file-backed SQLite database"):
            EventLedger(":memory:")
    def test_constructor_rejects_incompatible_legacy_ledger_schema_atomically(self):
        database = Path(self.temp.name) / "legacy-ledger.sqlite3"
        with sqlite3.connect(database) as db:
            db.execute("CREATE TABLE ledger_events(event_id INTEGER PRIMARY KEY)")
        with self.assertRaisesRegex(RuntimeError, "missing required columns"):
            EventLedger(database)
        with sqlite3.connect(database) as db:
            indexes = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='index'")}
        self.assertNotIn("idx_events_aggregate", indexes)
        self.assertNotIn("idx_events_type", indexes)

    def test_append_in_transaction_rejects_a_different_database(self):
        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "other.db"
            with sqlite3.connect(other) as db:
                db.execute("BEGIN IMMEDIATE")
                with self.assertRaisesRegex(ValueError, "canonical database"):
                    self.ledger.append_in_transaction(
                        db, actor_id="tester", actor_version="v1", domain="core",
                        event_type="cross.database", aggregate_id="other",
                        correlation_id="other", payload={"should_not_write": True},
                    )
                db.rollback()
        self.assertEqual(self.ledger.list_events(), [])

    def test_append_in_transaction_requires_an_active_caller_transaction(self):
        with sqlite3.connect(self.ledger.database) as db:
            with self.assertRaisesRegex(RuntimeError, "active caller-owned transaction"):
                self.ledger.append_in_transaction(
                    db, actor_id="tester", actor_version="v1", domain="core",
                    event_type="missing.transaction", aggregate_id="no-tx",
                    correlation_id="no-tx", payload={"should_not_write": True},
                )
        self.assertEqual(self.ledger.list_events(), [])

    def test_append_and_verify(self):
        a=self.add({"x":1}); b=self.add({"x":2})
        self.assertEqual(b.previous_hash,a.event_hash)
        self.assertEqual(self.ledger.verify_chain(),(True,None))
    def test_events_are_ordered(self):
        self.add({"x":1}); self.add({"x":2})
        self.assertEqual([e.payload["x"] for e in self.ledger.list_events()],[1,2])
    def test_secret_fields_are_rejected(self):
        with self.assertRaises(ValueError): self.add({"provider":{"api_key":"never-store-this"}})
    def test_latest_events_are_returned_newest_first(self):
        self.add({"x":1}); self.add({"x":2}); self.add({"x":3})
        self.assertEqual([e.payload["x"] for e in self.ledger.list_events(limit=2,latest=True)],[3,2])
    def test_reject_invalid_limit(self):
        with self.assertRaises(ValueError): self.ledger.list_events(limit=0)

    def test_transaction_read_helpers_support_plain_sqlite_connections(self):
        self.add({"x":1})
        with sqlite3.connect(self.ledger.database) as db:
            db.execute("BEGIN")
            self.assertTrue(db.in_transaction)
            self.assertEqual(self.ledger.verify_chain_in_transaction(db),(True,None))
            events=self.ledger.list_events_in_transaction(db,limit=1,latest=True)
            self.assertEqual(len(events),1)
            self.assertEqual(events[0].payload,{"x":1})
            self.assertIsNotNone(db.row_factory)

if __name__ == "__main__": unittest.main()
