import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.communication_contract import build_communication_envelope
from wi.ledger import EventLedger


class LedgerCommunicationEventTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.database)

    def envelope(self, *, event_id="event-001", idempotency_key="idem-001",
                 event_type="message.created", causation_id=None):
        return build_communication_envelope(
            event_id=event_id,
            schema_version="1.0.0",
            event_type=event_type,
            occurred_at="2026-12-09T12:00:00Z",
            recorded_at="2026-12-09T12:00:01Z",
            actor_id="agent-researcher",
            actor_runtime_version="wi-runtime-v1",
            mission_id="mission-001",
            correlation_id="correlation-001",
            causation_id=causation_id,
            department="research",
            compartment="research",
            classification="INTERNAL",
            idempotency_key=idempotency_key,
            provenance_refs=[],
        )

    def test_exact_retry_returns_original_ledger_event(self):
        envelope = self.envelope()
        first = self.ledger.append_communication_event(envelope)
        retry = self.ledger.append_communication_event(envelope)
        self.assertEqual(retry.event_id, first.event_id)
        self.assertEqual(len(self.ledger.list_events()), 1)
        self.assertEqual(self.ledger.verify_communication_event_index()["status"], "PASS")

    def test_reused_event_id_with_changed_content_is_rejected(self):
        self.ledger.append_communication_event(self.envelope())
        changed = self.envelope(event_type="message.rewritten")
        with self.assertRaisesRegex(ValueError, "reused with different content"):
            self.ledger.append_communication_event(changed)

    def test_reused_idempotency_key_for_another_event_is_rejected(self):
        self.ledger.append_communication_event(self.envelope())
        changed = self.envelope(event_id="event-002")
        with self.assertRaisesRegex(ValueError, "reused with different content"):
            self.ledger.append_communication_event(changed)

    def test_transactional_append_rolls_back_domain_event_and_index_together(self):
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE domain_probe (probe_id TEXT PRIMARY KEY)")
        with self.assertRaisesRegex(RuntimeError, "force rollback"):
            with sqlite3.connect(self.database) as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("INSERT INTO domain_probe VALUES ('probe-001')")
                self.ledger.append_communication_event_in_transaction(
                    db, self.envelope()
                )
                raise RuntimeError("force rollback")
        with sqlite3.connect(self.database) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM domain_probe WHERE probe_id='probe-001'"
            ).fetchone())
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM communication_event_idempotency"
            ).fetchone()[0], 0)
        self.assertEqual(self.ledger.list_events(), [])

    def test_transactional_append_requires_active_transaction(self):
        with sqlite3.connect(self.database) as db:
            with self.assertRaisesRegex(RuntimeError, "active transaction"):
                self.ledger.append_communication_event_in_transaction(
                    db, self.envelope()
                )

    def test_transactional_append_rejects_another_database(self):
        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "other.sqlite3"
            with sqlite3.connect(other) as db:
                db.execute("BEGIN IMMEDIATE")
                with self.assertRaisesRegex(ValueError, "canonical database"):
                    self.ledger.append_communication_event_in_transaction(
                        db, self.envelope()
                    )
                db.rollback()

    def test_causation_reference_is_reconciled_against_prior_event(self):
        first = self.envelope(event_id="event-parent", idempotency_key="idem-parent")
        self.ledger.append_communication_event(first)
        second = self.envelope(
            event_id="event-child",
            idempotency_key="idem-child",
            event_type="message.acknowledged",
            causation_id="event-parent",
        )
        self.ledger.append_communication_event(second)
        report = self.ledger.verify_communication_event_index()
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["communication_ledger_events"], 2)
        self.assertEqual(report["errors"], [])

    def test_idempotency_index_rejects_update_and_delete(self):
        self.ledger.append_communication_event(self.envelope())
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "UPDATE communication_event_idempotency SET content_hash=? WHERE event_id=?",
                    ("0" * 64, "event-001"),
                )
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "DELETE FROM communication_event_idempotency WHERE event_id=?",
                    ("event-001",),
                )


if __name__ == "__main__":
    unittest.main()
