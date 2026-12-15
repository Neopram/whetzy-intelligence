import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.commercial_event_ledger import (
    append_commercial_event,
    ensure_commercial_projection_schema,
    verify_commercial_projection,
)
from wi.ledger import EventLedger
from scripts.backup_wi import backup_database


class CommercialEventLedgerIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.database)
        ensure_commercial_projection_schema(self.database)
        self.event_id = self._append_valid_event()

    def tearDown(self):
        self.temp.cleanup()

    def _append_valid_event(self):
        payload = {
            "order_id": "order-1",
            "offer_id": "offer-1",
            "quote_id": "quote-1",
            "provider": "test-provider",
            "provider_order_ref_sha256": "a" * 64,
            "currency": "EUR",
            "amount_minor": 1999,
            "status": "CREATED",
        }
        with sqlite3.connect(self.database) as db:
            db.execute("BEGIN IMMEDIATE")
            event = append_commercial_event(
                self.ledger, db, event_key="commercial:order:order-1",
                actor_id="FGT", actor_version="test-runtime",
                event_type="COMMERCIAL_ORDER_CREATED", aggregate_id="order-1",
                correlation_id="order-1", payload=payload,
                timestamp_utc="2026-12-13T00:00:00Z",
            )
            return event.event_id

    def test_valid_projection_and_hash_chain_are_reported_without_mutation(self):
        before = self.ledger.list_events()
        report = verify_commercial_projection(self.ledger)
        after = self.ledger.list_events()
        self.assertEqual("PASS", report["status"])
        self.assertTrue(report["read_only"])
        self.assertTrue(report["ledger_chain_valid"])
        self.assertEqual(1, report["projection_rows"])
        self.assertEqual(before, after)

    def test_changed_projection_digest_is_detected(self):
        with sqlite3.connect(self.database) as db:
            db.execute("DROP TRIGGER prevent_commercial_event_projection_update")
            db.execute(
                "UPDATE commercial_event_projection SET content_sha256=? WHERE ledger_event_id=?",
                ("0" * 64, self.event_id),
            )
        report = verify_commercial_projection(self.ledger)
        self.assertEqual("FAIL", report["status"])
        self.assertIn("COMMERCIAL_INDEX_CONTENT_DIGEST_MISMATCH",
                      {error["code"] for error in report["errors"]})

    def test_missing_projection_index_is_detected_without_repair(self):
        with sqlite3.connect(self.database) as db:
            db.execute("DROP TRIGGER prevent_commercial_event_projection_delete")
            db.execute("DELETE FROM commercial_event_projection WHERE ledger_event_id=?",
                       (self.event_id,))
        report = verify_commercial_projection(self.ledger)
        self.assertEqual("FAIL", report["status"])
        self.assertEqual(1, report["missing_projection_rows"])
        self.assertIn("COMMERCIAL_LEDGER_EVENT_MISSING_INDEX",
                      {error["code"] for error in report["errors"]})
        with sqlite3.connect(self.database) as db:
            self.assertEqual(0, db.execute(
                "SELECT COUNT(*) FROM commercial_event_projection"
            ).fetchone()[0])

    def test_orphan_projection_reference_and_foreign_key_violation_are_detected(self):
        with sqlite3.connect(self.database) as db:
            db.execute("PRAGMA foreign_keys=OFF")
            db.execute("DELETE FROM ledger_events WHERE event_id=?", (self.event_id,))
        report = verify_commercial_projection(self.ledger)
        codes = {error["code"] for error in report["errors"]}
        self.assertEqual("FAIL", report["status"])
        self.assertIn("SQLITE_FOREIGN_KEY_CHECK_FAILED", codes)
        self.assertIn("COMMERCIAL_INDEX_ORPHAN", codes)

    def test_broken_hash_chain_is_detected_without_attempted_repair(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE ledger_events SET payload_json=? WHERE event_id=?",
                       ('{"tampered":true}', self.event_id))
        report = verify_commercial_projection(self.ledger)
        self.assertEqual("FAIL", report["status"])
        self.assertFalse(report["ledger_chain_valid"])
        self.assertIn("EVENTLEDGER_CHAIN_INVALID",
                      {error["code"] for error in report["errors"]})

    def test_online_backup_preserves_a_verifiable_commercial_projection(self):
        backup = Path(self.temp.name) / "backup" / "wi-copy.sqlite3"
        result = backup_database(self.database, backup)
        self.assertTrue(result["ledger_chain_valid"])
        restored_ledger = EventLedger(backup)
        report = verify_commercial_projection(restored_ledger)
        self.assertEqual("PASS", report["status"])
        self.assertEqual(1, report["projection_rows"])


if __name__ == "__main__":
    unittest.main()
