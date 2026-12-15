from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "wi_data_estate_writer_candidate_inventory.py"
SPEC = importlib.util.spec_from_file_location("wi_data_estate_ddl_inventory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class DataEstateDdlInventoryTests(unittest.TestCase):
    def test_scanner_emits_each_ddl_object_in_a_multistatement_executescript(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "src" / "wi" / "sample.py"
            source.parent.mkdir(parents=True)
            source.write_text(
                "def initialize(db):\n"
                "    db.executescript('''\n"
                "    CREATE TABLE IF NOT EXISTS domain_rows (id TEXT);\n"
                "    CREATE UNIQUE INDEX IF NOT EXISTS ix_domain_rows ON domain_rows(id);\n"
                "    CREATE TRIGGER IF NOT EXISTS trg_domain_rows_no_update\n"
                "      BEFORE UPDATE ON domain_rows BEGIN SELECT RAISE(ABORT, 'no'); END;\n"
                "    DROP VIEW IF EXISTS old_domain_view;\n"
                "    PRAGMA user_version = 17;\n"
                "    ''')\n",
                encoding="utf-8",
            )
            records, errors = MODULE.scan_python(source, root)
            ddl = [item for item in records if item["kind"] == "SQLITE_SCHEMA_DDL"]
            self.assertEqual(
                [(item["operation"], item["object_type"], item["object_name"]) for item in ddl],
                [
                    ("CREATE", "TABLE", "domain_rows"),
                    ("CREATE", "INDEX", "ix_domain_rows"),
                    ("CREATE", "TRIGGER", "trg_domain_rows_no_update"),
                    ("DROP", "VIEW", "old_domain_view"),
                ],
            )
            trigger = next(item for item in ddl if item["object_type"] == "TRIGGER")
            index = next(item for item in ddl if item["object_type"] == "INDEX")
            self.assertEqual(trigger["target_table"], "domain_rows")
            self.assertEqual(index["target_table"], "domain_rows")
            version = next(item for item in records if item["kind"] == "SQLITE_SCHEMA_VERSION_WRITE")
            self.assertEqual(version["pragma_value"], "17")
            self.assertFalse(errors)

    def test_scanner_marks_dynamic_ddl_object_names_unresolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "src" / "wi" / "dynamic.py"
            source.parent.mkdir(parents=True)
            source.write_text(
                "def initialize(db, table_name):\n"
                "    db.execute(f'CREATE TABLE {table_name} (id TEXT)')\n",
                encoding="utf-8",
            )
            records, errors = MODULE.scan_python(source, root)
            ddl = next(item for item in records if item["kind"] == "SQLITE_SCHEMA_DDL")
            self.assertEqual(ddl["object_type"], "TABLE")
            self.assertTrue(ddl["dynamic_object_identifier"])
            self.assertEqual(ddl["ddl_candidate_status"], "DYNAMIC_OBJECT_IDENTIFIER_UNRESOLVED")
            self.assertFalse(errors)

    def test_scanner_does_not_classify_user_version_read_as_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "src" / "wi" / "read_version.py"
            source.parent.mkdir(parents=True)
            source.write_text(
                "def current_version(db):\n"
                "    db.execute('PRAGMA user_version')\n",
                encoding="utf-8",
            )
            records, errors = MODULE.scan_python(source, root)
            self.assertFalse(any(item["kind"] == "SQLITE_SCHEMA_VERSION_WRITE" for item in records))
            self.assertFalse(errors)


if __name__ == "__main__":
    unittest.main()
