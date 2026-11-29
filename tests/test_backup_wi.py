from __future__ import annotations

import sqlite3
import tempfile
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
