"""Historical additive SQLite schema migration regressions for WI runtime stores.

These tests pin the legacy table shapes that the current constructors explicitly
upgrade. They do not claim coverage of every historical production database snapshot.
"""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.missions import MissionStore
from wi.resource_budgets import ResourceBudgetLedger
from wi.scheduler import TaskScheduler
from wi.reconciliation import ActionReconciler


class SQLiteMigrationMatrixTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def _columns(self, table):
        with sqlite3.connect(self.db) as db:
            return {row[1] for row in db.execute(f"PRAGMA table_info({table})")}

    def test_all_known_executescripts_start_explicit_schema_transactions(self):
        root = Path(__file__).resolve().parents[1] / "src" / "wi"
        modules_seen = 0
        scripts_seen = 0
        for path in sorted(root.glob("*.py")):
            source = path.read_text(encoding="utf-8")
            if "executescript(" not in source:
                continue
            scripts = [part.split('"""', 1)[0]
                for part in source.split('executescript("""')[1:]]
            self.assertTrue(scripts, f"{path.name} uses an unrecognized executescript form")
            modules_seen += 1
            scripts_seen += len(scripts)
            for script in scripts:
                self.assertTrue(script.lstrip().startswith("BEGIN IMMEDIATE;"),
                    f"{path.name} has a schema script without an explicit transaction")
        # The semantic contract is that every discovered schema script starts
        # an explicit transaction; the repository may add/remove modules without
        # changing an arbitrary minimum module count.
        self.assertGreater(modules_seen, 0)
        self.assertGreaterEqual(scripts_seen, modules_seen)

    def test_accounting_executescripts_start_explicit_schema_transactions(self):
        root = Path(__file__).resolve().parents[1] / "src" / "wi"
        modules = ("accounting.py", "accounting_chart_templates.py",
            "accounting_controls.py", "accounting_document_registry.py",
            "accounting_period_close.py", "accounting_policy_registry.py")
        for module in modules:
            source = (root / module).read_text(encoding="utf-8")
            self.assertRegex(source, r"executescript\(\s*\"\"\"BEGIN IMMEDIATE;")

    def test_resource_budget_legacy_schema_adds_estimate_flags_without_losing_rows(self):
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE resource_budget_reservations (
                request_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, task_id TEXT NOT NULL,
                agent_id TEXT NOT NULL, provider TEXT NOT NULL, department TEXT NOT NULL,
                period TEXT NOT NULL, dimensions_json TEXT NOT NULL, reserved_units INTEGER NOT NULL,
                actual_units INTEGER, status TEXT NOT NULL, overrun INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL, settled_at TEXT)""")
            db.execute("""CREATE TABLE resource_dimension_reservations (
                request_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, dimension TEXT NOT NULL,
                scope_id TEXT NOT NULL, correlation_id TEXT NOT NULL, period TEXT NOT NULL,
                reserved_units INTEGER NOT NULL, actual_units INTEGER,
                status TEXT NOT NULL CHECK(status IN ('RESERVED','SETTLED','RELEASED')),
                overrun INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, settled_at TEXT)""")
            db.execute("""INSERT INTO resource_budget_reservations VALUES
                ('legacy-primary','agent-a','task-a','agent-a','local','research',
                 '2026-11-24','{}',12,NULL,'RESERVED',0,'2026-11-24T00:00:00Z',NULL)""")
            db.execute("""INSERT INTO resource_dimension_reservations VALUES
                ('legacy-aux','agent-a','tool','tool-a','task-a','2026-11-24',
                 3,NULL,'RESERVED',0,'2026-11-24T00:00:00Z',NULL)""")

        ResourceBudgetLedger(self.db, self.ledger, owner_id="FGT")
        ResourceBudgetLedger(self.db, self.ledger, owner_id="FGT")

        self.assertIn("actual_is_estimate", self._columns("resource_budget_reservations"))
        self.assertIn("actual_is_estimate", self._columns("resource_dimension_reservations"))
        with sqlite3.connect(self.db) as db:
            primary = db.execute("""SELECT request_id,reserved_units,status,actual_is_estimate
                FROM resource_budget_reservations WHERE request_id='legacy-primary'""").fetchone()
            auxiliary = db.execute("""SELECT request_id,reserved_units,status,actual_is_estimate
                FROM resource_dimension_reservations WHERE request_id='legacy-aux'""").fetchone()
        self.assertEqual(primary, ("legacy-primary", 12, "RESERVED", 0))
        self.assertEqual(auxiliary, ("legacy-aux", 3, "RESERVED", 0))

    def test_scheduler_legacy_queue_adds_lease_dependency_and_retry_columns(self):
        missions = MissionStore(self.db, self.ledger, owner_id="owner")
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE task_queue (
                task_id TEXT PRIMARY KEY, mission_id TEXT NOT NULL, title TEXT NOT NULL,
                department TEXT NOT NULL, assigned_agent_id TEXT NOT NULL, required_skill TEXT NOT NULL,
                status TEXT NOT NULL, payload_json TEXT NOT NULL, checkpoint_ref TEXT,
                checkpoint_hash TEXT, attempt_count INTEGER NOT NULL, max_attempts INTEGER NOT NULL,
                lease_owner TEXT, lease_expires_at TEXT, evidence_refs_json TEXT NOT NULL,
                last_error TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
            db.execute("""INSERT INTO task_queue VALUES
                ('legacy-task','legacy-mission','Legacy task','research','agent-a','python',
                 'QUEUED','{}',NULL,NULL,0,3,NULL,NULL,'[]',NULL,
                 '2026-11-24T00:00:00Z','2026-11-24T00:00:00Z')""")

        TaskScheduler(self.db, self.ledger, missions, owner_id="owner")
        TaskScheduler(self.db, self.ledger, missions, owner_id="owner")

        columns = self._columns("task_queue")
        self.assertTrue({"lease_token", "depends_on_json", "next_attempt_at"} <= columns)
        with sqlite3.connect(self.db) as db:
            row = db.execute("""SELECT task_id,status,attempt_count,max_attempts,
                lease_token,depends_on_json,next_attempt_at FROM task_queue
                WHERE task_id='legacy-task'""").fetchone()
        self.assertEqual(row, ("legacy-task", "QUEUED", 0, 3, None, "[]", None))

    def test_reconciliation_legacy_action_registry_adds_owner_audit_columns(self):
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE runtime_action_requests (
                agent_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
                request_hash TEXT NOT NULL, mission_id TEXT, status TEXT NOT NULL,
                result_json TEXT, created_at TEXT NOT NULL, completed_at TEXT,
                PRIMARY KEY(agent_id,idempotency_key))""")
            db.execute("""INSERT INTO runtime_action_requests
                (agent_id,idempotency_key,request_hash,mission_id,status,created_at)
                VALUES ('agent-a','legacy-key-0001','request-hash','mission-a','UNCERTAIN','legacy-time')""")

        ActionReconciler(self.db, owner_id="owner", ledger=self.ledger)
        ActionReconciler(self.db, owner_id="owner", ledger=self.ledger)

        columns = self._columns("runtime_action_requests")
        self.assertTrue({"reconciled_by", "reconciled_at", "reconciliation_decision",
                         "reconciliation_evidence_ref"} <= columns)
        with sqlite3.connect(self.db) as db:
            row = db.execute("""SELECT agent_id,idempotency_key,status,reconciled_by,
                reconciled_at,reconciliation_decision,reconciliation_evidence_ref
                FROM runtime_action_requests WHERE idempotency_key='legacy-key-0001'""").fetchone()
        self.assertEqual(row, ("agent-a", "legacy-key-0001", "UNCERTAIN", None, None, None, None))


if __name__ == "__main__":
    unittest.main()
