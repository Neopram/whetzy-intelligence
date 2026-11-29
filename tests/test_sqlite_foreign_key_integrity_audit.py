from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.audit_sqlite_foreign_key_integrity import audit_database


class SQLiteForeignKeyIntegrityAuditTests(unittest.TestCase):
    def test_read_only_audit_reports_healthy_schema_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / "healthy.sqlite3"
            with sqlite3.connect(database) as db:
                db.execute("PRAGMA foreign_keys=ON")
                db.execute("CREATE TABLE parent(id TEXT PRIMARY KEY)")
                db.execute(
                    "CREATE TABLE child(id TEXT PRIMARY KEY, parent_id TEXT "
                    "REFERENCES parent(id) ON DELETE RESTRICT)"
                )
                db.execute("CREATE INDEX idx_child_parent ON child(parent_id)")
                db.execute("CREATE TRIGGER child_no_delete BEFORE DELETE ON child "
                           "BEGIN SELECT RAISE(ABORT,'immutable'); END")
                db.execute("INSERT INTO parent VALUES('p1')")
                db.execute("INSERT INTO child VALUES('c1','p1')")

            result = audit_database(database)
            self.assertEqual(result["status"], "PASS")
            self.assertTrue(result["read_only"])
            self.assertEqual(result["integrity_check"], ["ok"])
            self.assertEqual(result["foreign_key_violations"], [])
            child = next(table for table in result["tables"] if table["name"] == "child")
            self.assertEqual(child["foreign_keys"][0]["parent_table"], "parent")
            self.assertTrue(any(index["name"] == "idx_child_parent" for index in result["indexes"]))
            self.assertTrue(any(trigger["name"] == "child_no_delete" for trigger in result["triggers"]))

            with sqlite3.connect(database) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM child").fetchone()[0], 1)

    def test_read_only_audit_detects_historical_orphan_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / "orphan.sqlite3"
            with sqlite3.connect(database) as db:
                db.execute("PRAGMA foreign_keys=OFF")
                db.execute("CREATE TABLE parent(id TEXT PRIMARY KEY)")
                db.execute(
                    "CREATE TABLE child(id TEXT PRIMARY KEY, parent_id TEXT "
                    "REFERENCES parent(id))"
                )
                db.execute("INSERT INTO child VALUES('orphan','missing-parent')")

            result = audit_database(database)
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(len(result["foreign_key_violations"]), 1)
            self.assertEqual(result["foreign_key_violations"][0]["table"], "child")
            with sqlite3.connect(database) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM child").fetchone()[0], 1)

    def test_missing_database_fails_without_creating_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "not-created.sqlite3"
            result = audit_database(missing)
            self.assertEqual(result["status"], "ERROR")
            self.assertEqual(result["error"], "DATABASE_FILE_NOT_FOUND")
            self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
