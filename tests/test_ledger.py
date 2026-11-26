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

if __name__ == "__main__": unittest.main()
