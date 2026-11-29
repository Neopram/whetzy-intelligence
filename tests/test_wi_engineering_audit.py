"""Tests for the read-only WI engineering inventory tool."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "wi_engineering_audit.py"
SPEC = importlib.util.spec_from_file_location("wi_engineering_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class EngineeringAuditTests(unittest.TestCase):
    def test_inventory_is_deterministic_and_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "wi").mkdir(parents=True)
            (root / "tests").mkdir()
            (root / "config").mkdir()
            (root / "src" / "wi" / "sample.py").write_text("import json\n", encoding="utf-8")
            (root / "tests" / "test_sample.py").write_text("import unittest\n", encoding="utf-8")
            (root / "config" / "valid.json").write_text('{"ok": true}', encoding="utf-8")
            before = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
            first = MODULE.scan(root)
            second = MODULE.scan(root)
            after = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
            self.assertEqual(first, second)
            self.assertEqual(before, after)
            self.assertEqual(first["summary"]["python_modules"], 1)
            self.assertEqual(first["summary"]["python_test_files"], 1)
            self.assertEqual(first["paired_module_test_stems"], ["sample"])
            self.assertEqual(first["invalid_json"], [])

    def test_sqlite_inventory_finds_connections_ddl_and_transaction_sites(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "wi").mkdir(parents=True)
            source = root / "src" / "wi" / "store.py"
            source.write_text(
                "import sqlite3\n"
                "DATABASE = 'state.sqlite3'\n"
                "def initialize():\n"
                "    with sqlite3.connect(DATABASE) as db:\n"
                "        db.execute(\"CREATE TABLE IF NOT EXISTS sample (id TEXT)\")\n"
                "        db.execute(\"ALTER TABLE sample ADD COLUMN status TEXT\")\n"
                "        db.execute(\"BEGIN IMMEDIATE\")\n"
                "        db.execute(\"PRAGMA user_version=1\")\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            inventory = report["sqlite_inventory"]
            self.assertEqual(len(inventory["connections"]), 1)
            self.assertEqual(inventory["connections"][0]["expression"], "DATABASE")
            operations = [item["operation"] for item in inventory["schema_operations"]]
            self.assertIn("CREATE TABLE", operations)
            self.assertIn("ALTER TABLE", operations)
            self.assertIn("PRAGMA USER_VERSION", operations)
            self.assertTrue(any("BEGIN IMMEDIATE" in item["kind"] for item in inventory["transaction_sites"]))

    def test_sqlite_inventory_reports_schema_objects_and_constraints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "wi").mkdir(parents=True)
            source = root / "src" / "wi" / "schema.py"
            source.write_text(
                "import sqlite3\n"
                "def initialize(db):\n"
                "    db.execute('''CREATE TABLE IF NOT EXISTS child ("
                "id TEXT PRIMARY KEY, parent_id TEXT NOT NULL, "
                "state TEXT UNIQUE CHECK(state IN ('OPEN','CLOSED')), "
                "FOREIGN KEY(parent_id) REFERENCES parent(id))''')\n"
                "    db.execute('CREATE UNIQUE INDEX IF NOT EXISTS uq_child_id ON child(id)')\n"
                "    db.execute('CREATE TRIGGER IF NOT EXISTS child_guard BEFORE UPDATE ON child BEGIN SELECT 1; END')\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            facts = report["sqlite_inventory"]["schema_facts"]
            kinds = {fact["kind"] for block in facts for fact in block["facts"]}
            self.assertTrue({"table", "index", "trigger", "foreign_key", "references",
                "check", "unique", "not_null", "primary_key"}.issubset(kinds))
            table_names = {fact["name"] for block in facts for fact in block["facts"]
                if fact["kind"] == "table"}
            self.assertIn("child", table_names)
            self.assertEqual(report["summary"]["sqlite_schema_fact_blocks"], len(facts))

    def test_sqlite_inventory_resolves_static_sql_assignments_and_fstrings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "wi").mkdir(parents=True)
            source = root / "src" / "wi" / "dynamic_schema.py"
            source.write_text(
                "SQL_PREFIX = 'CREATE TABLE '\n"
                "SQL_BODY = 'audit_events (id TEXT PRIMARY KEY)'\n"
                "DDL = SQL_PREFIX + SQL_BODY\n"
                "def initialize(db, table_name):\n"
                "    db.executescript(DDL)\n"
                "    db.execute(f'CREATE INDEX ix_audit_event_id ON {table_name}(id)')\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            sites = report["sqlite_inventory"]["ddl_execution_sites"]
            operations = [op for site in sites for op in site["ddl_operations"]]
            self.assertIn("CREATE TABLE", operations)
            self.assertIn("CREATE INDEX", operations)
            table_names = {fact["name"] for site in sites for fact in site["facts"]
                if fact["kind"] == "table"}
            index_names = {fact["name"] for site in sites for fact in site["facts"]
                if fact["kind"] == "index"}
            self.assertIn("audit_events", table_names)
            self.assertIn("ix_audit_event_id", index_names)
            self.assertEqual(report["summary"]["sqlite_ddl_execution_sites"], 2)

    def test_invalid_json_is_reported_without_crashing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            (root / "config" / "broken.json").write_text("{", encoding="utf-8")
            report = MODULE.scan(root)
            self.assertEqual(len(report["invalid_json"]), 1)
            self.assertEqual(report["invalid_json"][0]["path"], "config/broken.json")

    def test_python_syntax_error_is_reported_in_file_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "broken.py").write_text("def nope(:\n", encoding="utf-8")
            report = MODULE.scan(root)
            self.assertIn("python_parse_error", report["files"][0])
            self.assertEqual(report["summary"]["python_syntax_errors"], 1)
            self.assertEqual(report["python_syntax_errors"][0]["path"], "src/broken.py")



    def test_sqlite_inventory_detects_module_and_imported_connect_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "wi").mkdir(parents=True)
            source = root / "src" / "wi" / "aliases.py"
            source.write_text(
                "import sqlite3 as sql\n"
                "from sqlite3 import connect as open_db\n"
                "def first(path):\n"
                "    return sql.connect(path)\n"
                "def second(path):\n"
                "    return open_db(path)\n"
                "def third(path):\n"
                "    import sqlite3 as nested\n"
                "    return nested.connect(path)\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            connections = report["sqlite_inventory"]["connections"]
            self.assertEqual(len(connections), 3)
            self.assertEqual({item["binding"] for item in connections},
                {"module_alias", "imported_connect"})
            self.assertEqual({item["expression"] for item in connections}, {"path"})



if __name__ == "__main__":
    unittest.main()
