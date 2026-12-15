from __future__ import annotations

import hashlib
import json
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


    def test_backup_writes_sha256_manifest_with_database_and_integrity_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "wi.sqlite3"
            ledger = EventLedger(source)
            ledger.append(actor_id="owner", actor_version="test", domain="ops",
                event_type="backup.manifest", aggregate_id="manifest", correlation_id="manifest",
                payload={"origin": "test"})
            destination = root / "backups" / "wi.sqlite3"
            report = backup_database(source, destination)
            manifest_path = Path(report["manifest_path"])
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(hashlib.sha256(destination.read_bytes()).hexdigest(),
                             manifest["database_sha256"])
            self.assertEqual("WI_SQLITE_BACKUP_MANIFEST_V1", manifest["format"])
            self.assertEqual("ok", manifest["integrity_check"])
            self.assertEqual(0, manifest["foreign_key_errors"])
            self.assertTrue(manifest["ledger_chain_valid"])
            self.assertEqual("LOCAL_SIDECAR_NOT_AN_INDEPENDENT_EXTERNAL_TRUST_ANCHOR",
                             manifest["trust_boundary"])

    def test_backup_rejects_foreign_key_corruption_and_removes_unverified_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "wi.sqlite3"
            EventLedger(source)
            with sqlite3.connect(source) as db:
                db.execute("PRAGMA foreign_keys=OFF")
                db.execute("CREATE TABLE parent_record(id INTEGER PRIMARY KEY)")
                db.execute("CREATE TABLE child_record(parent_id INTEGER REFERENCES parent_record(id))")
                db.execute("INSERT INTO child_record(parent_id) VALUES(999)")
            destination = root / "backup" / "wi.sqlite3"
            with self.assertRaisesRegex(RuntimeError, "foreign-key check failed"):
                backup_database(source, destination)
            self.assertFalse(destination.exists())
            self.assertFalse(destination.with_suffix(".sqlite3.manifest.json").exists())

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
