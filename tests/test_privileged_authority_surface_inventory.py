from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "wi_privileged_authority_surface_inventory.py"
SPEC = importlib.util.spec_from_file_location("wi_privileged_authority_surface_inventory", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
INVENTORY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INVENTORY)


class PrivilegedAuthoritySurfaceInventoryTests(unittest.TestCase):
    def report(self, source: str):
        method = ast.parse(source).body[0]
        self.assertIsInstance(method, ast.FunctionDef)
        return INVENTORY._method_report("fixture.py", "Fixture", method)

    def test_connection_bound_authority_helper_before_dml_is_not_a_candidate(self):
        report = self.report(
            "def persist(self, db):\n"
            "    self._owner(token, _connection=db)\n"
            "    db.execute('INSERT INTO records VALUES (1)')\n"
        )
        self.assertEqual(report["classification"], "AUTHORITY_CHECK_CONNECTION_BOUND_BEFORE_ALL_WRITES")
        self.assertTrue(report["authority_helper_calls"][0]["connection_bound"])

    def test_preflight_only_authority_helper_does_not_authorize_a_later_write(self):
        report = self.report(
            "def persist(self, db):\n"
            "    self._owner(token)\n"
            "    db.execute('INSERT INTO records VALUES (1)')\n"
        )
        self.assertEqual(report["classification"], "AUTHORITY_CHECK_NOT_CONNECTION_BOUND_BEFORE_ALL_WRITES")
        self.assertFalse(report["authority_helper_calls"][0]["connection_bound"])

    def test_positional_db_authorizer_is_recognized_as_transaction_bound(self):
        report = self.report(
            "def persist(self, db):\n"
            "    self._authorize(db, actor_id, action, token)\n"
            "    db.execute('INSERT INTO records VALUES (1)')\n"
        )
        self.assertEqual(report["classification"], "AUTHORITY_CHECK_CONNECTION_BOUND_BEFORE_ALL_WRITES")
        self.assertTrue(report["authority_helper_calls"][0]["connection_bound"])

    def test_trusted_runtime_bootstrap_insert_is_not_a_user_write_candidate(self):
        method = ast.parse(
            "def __init__(self, db):\n"
            "    db.execute('INSERT OR IGNORE INTO runtime_maintenance_state VALUES (1)')\n"
        ).body[0]
        report = INVENTORY._method_report("runtime_operations.py", "RuntimeOperationsSupervisor", method)
        self.assertEqual(report["classification"], "TRUSTED_BOOTSTRAP_INITIALIZATION")

    def test_schema_initialization_is_not_classified_as_domain_dml(self):
        report = self.report(
            "def initialize(self, db):\n"
            "    db.execute('CREATE TABLE IF NOT EXISTS records (id INTEGER)')\n"
        )
        self.assertEqual(report["classification"], "SCHEMA_INITIALIZATION_ONLY")
        self.assertEqual(report["sql_writes"], [])
        self.assertEqual(report["schema_writes"][0]["operation"], "CREATE")


if __name__ == "__main__":
    unittest.main()
