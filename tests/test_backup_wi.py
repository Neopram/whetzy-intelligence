from __future__ import annotations

import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from scripts.backup_wi import backup_database


class WIDatabaseBackupTests(unittest.TestCase):
    def test_online_backup_preserves_ledger_rows_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "wi.sqlite3"
            ledger = EventLedger(source)
            ledger.append(
                actor_id="owner",
                actor_version="test",
                domain="operations",
                event_type="backup.test",
                aggregate_id="backup-case",
                correlation_id="backup-case",
                payload={"value": 7},
            )
            destination = root / "backup" / "wi-copy.sqlite3"
            report = backup_database(source, destination)
            self.assertEqual(report["integrity_check"], "ok")
            self.assertTrue(report["ledger_chain_valid"])
            self.assertGreater(int(report["event_count"]), 0)
            with sqlite3.connect(destination) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertGreater(db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0], 0)


    def test_online_backup_is_consistent_while_writer_holds_uncommitted_transaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "wi.sqlite3"
            ledger = EventLedger(source)
            ledger.append(actor_id="owner", actor_version="test", domain="ops",
                event_type="backup.baseline", aggregate_id="snapshot", correlation_id="snapshot",
                payload={"phase": "committed"})
            writer_ready = threading.Event()
            release_writer = threading.Event()
            writer_errors = []

            def hold_transaction():
                try:
                    with ledger._connect() as db:
                        db.execute("BEGIN IMMEDIATE")
                        for index in range(20):
                            ledger.append_in_transaction(db, actor_id="owner", actor_version="test",
                                domain="ops", event_type="backup.uncommitted",
                                aggregate_id="snapshot", correlation_id="snapshot",
                                payload={"index": index})
                        writer_ready.set()
                        if not release_writer.wait(timeout=20):
                            raise TimeoutError("backup test did not release writer")
                except BaseException as exc:
                    writer_errors.append(exc)

            writer = threading.Thread(target=hold_transaction)
            writer.start()
            self.assertTrue(writer_ready.wait(timeout=10), "writer did not acquire its transaction")
            destination = root / "backup" / "snapshot.sqlite3"
            try:
                report = backup_database(source, destination)
            finally:
                release_writer.set()
                writer.join(timeout=20)
            self.assertFalse(writer.is_alive())
            self.assertEqual(writer_errors, [])
            self.assertEqual(report["integrity_check"], "ok")
            self.assertTrue(report["ledger_chain_valid"])
            with sqlite3.connect(destination) as db:
                copied = db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0]
            self.assertEqual(copied, 1)
            self.assertEqual(len(ledger.list_events(limit=100)), 21)
            self.assertEqual(ledger.verify_chain(), (True, None))

    def test_backup_can_be_restored_and_extended_in_an_isolated_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "wi.sqlite3"
            source_ledger = EventLedger(source)
            source_ledger.append(actor_id="owner", actor_version="test", domain="ops",
                event_type="backup.restore.source", aggregate_id="restore", correlation_id="restore",
                payload={"origin": "source"})
            backup = root / "backups" / "wi.sqlite3"
            report = backup_database(source, backup)
            self.assertTrue(report["ledger_chain_valid"])
            restored = root / "isolated-restore" / "wi.sqlite3"
            restored.parent.mkdir(parents=True)
            restored.write_bytes(backup.read_bytes())
            restored_ledger = EventLedger(restored)
            restored_ledger.append(actor_id="owner", actor_version="test", domain="ops",
                event_type="backup.restore.probe", aggregate_id="restore", correlation_id="restore",
                payload={"origin": "isolated-copy"})
            self.assertEqual(restored_ledger.verify_chain(), (True, None))
            self.assertEqual(len(restored_ledger.list_events(limit=100)), 2)
            self.assertEqual(len(source_ledger.list_events(limit=100)), 1)
            with sqlite3.connect(source) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_backup_refuses_to_overwrite_an_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "wi.sqlite3"
            EventLedger(source)
            destination = root / "backup.sqlite3"
            destination.write_bytes(b"preserve")
            with self.assertRaises(FileExistsError):
                backup_database(source, destination)
            self.assertEqual(destination.read_bytes(), b"preserve")


if __name__ == "__main__":
    unittest.main()
