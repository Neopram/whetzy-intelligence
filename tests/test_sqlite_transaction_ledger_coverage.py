from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_sqlite_transaction_ledger_coverage.py"
SPEC = importlib.util.spec_from_file_location("sqlite_transaction_ledger_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class SQLiteTransactionLedgerCoverageTests(unittest.TestCase):
    def test_static_audit_flags_plain_ledger_append_beside_domain_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / "src" / "wi"
            source_dir.mkdir(parents=True)
            (source_dir / "sample.py").write_text(
                "def split_write(self, db):\n"
                "    db.execute('INSERT INTO decisions(id) VALUES (?)', ('d1',))\n"
                "    self.ledger.append(actor_id='a')\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            record = next(item for item in report["records"] if item["function"] == "split_write")
            self.assertEqual(record["classification"], "REVIEW_SPLIT_TRANSACTION_RISK")
            self.assertEqual(record["writes"][0]["table"], "decisions")
            self.assertEqual(record["ledger_calls"][0]["kind"], "APPEND")

    def test_static_audit_recognizes_transactional_ledger_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / "src" / "wi"
            source_dir.mkdir(parents=True)
            (source_dir / "sample.py").write_text(
                "def atomic_write(self, db):\n"
                "    db.execute('INSERT INTO decisions(id) VALUES (?)', ('d1',))\n"
                "    self.ledger.append_in_transaction(db, actor_id='a')\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            record = next(item for item in report["records"] if item["function"] == "atomic_write")
            self.assertEqual(record["classification"], "TRANSACTIONAL_LEDGER_CANDIDATE")

    def test_static_audit_labels_domain_writes_without_ledger_as_review_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / "src" / "wi"
            source_dir.mkdir(parents=True)
            (source_dir / "sample.py").write_text(
                "def update_projection(db):\n"
                "    db.execute('UPDATE projections SET state=? WHERE id=?', ('READY','p1'))\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            record = next(item for item in report["records"] if item["function"] == "update_projection")
            self.assertEqual(
                record["classification"],
                "DOMAIN_WRITE_WITHOUT_SAME_FUNCTION_LEDGER_CALL",
            )
            self.assertEqual(record["writes"][0]["operation"], "UPDATE")


    def test_pulse_signals_and_stewardship_mutations_are_same_transaction_candidates(self):
        root = Path(__file__).resolve().parents[1]
        report = MODULE.scan(root)
        records = {
            (item["path"], item["function"]): item
            for item in report["records"]
        }
        expected = {
            "src/wi/pulse.py": {"create_survey", "respond", "close_survey"},
            "src/wi/signals.py": {
                "create", "submit_for_review", "register_reviewer", "review",
                "register_chamber_member", "vote_chamber", "present_to_owner",
            },
            "src/wi/whetzy_stewardship.py": {
                "create", "transition", "attach_design", "attach_sandbox_evidence",
                "record_independent_review", "owner_decide", "attach_implementation",
                "record_release_review", "approve_release",
            },
        }
        for path, methods in expected.items():
            for method in methods:
                with self.subTest(path=path, method=method):
                    record = records[(path, method)]
                    self.assertEqual(
                        record["classification"],
                        "TRANSACTIONAL_LEDGER_CANDIDATE",
                    )
                    self.assertTrue(any(
                        call["kind"] == "APPEND_IN_TRANSACTION"
                        for call in record["ledger_calls"]
                    ))


    def test_static_audit_recognizes_mailbox_communication_append_as_transactional(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / "src" / "wi"
            source_dir.mkdir(parents=True)
            (source_dir / "sample.py").write_text(
                "def project_message(db, ledger, envelope):\n"
                "    db.execute('INSERT INTO agent_messages(id) VALUES (?)', ('m1',))\n"
                "    ledger.append_communication_event_in_transaction(db, envelope)\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            record = next(item for item in report["records"] if item["function"] == "project_message")
            self.assertEqual(record["classification"], "TRANSACTIONAL_LEDGER_CANDIDATE")
            self.assertEqual(record["ledger_calls"][0]["kind"], "APPEND_IN_TRANSACTION")


    def test_static_audit_surfaces_same_file_transactional_helper_delegation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / "src" / "wi"
            source_dir.mkdir(parents=True)
            (source_dir / "sample.py").write_text(
                "class Service:\n"
                "    def record(self, db):\n"
                "        self.ledger.append_in_transaction(db, actor_id='a')\n"
                "    def update(self, db):\n"
                "        db.execute('UPDATE projections SET state=? WHERE id=?', ('READY','p1'))\n"
                "        self.record(db)\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            record = next(item for item in report["records"] if item["function"] == "update")
            self.assertEqual(
                record["classification"],
                "DOMAIN_WRITE_WITH_TRANSACTIONAL_HELPER_CANDIDATE",
            )
            self.assertEqual(
                record["transactional_helper_calls"][0]["target"],
                "record",
            )


    def test_static_audit_recognizes_nested_mutation_callback_passed_to_transactional_coordinator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / "src" / "wi"
            source_dir.mkdir(parents=True)
            (source_dir / "sample.py").write_text(
                "class Service:\\n"
                "    def _atomic_transition(self, *, mutate):\\n"
                "        with closing(sqlite3.connect(self.database)) as db, db:\\n"
                "            db.execute('BEGIN IMMEDIATE')\\n"
                "            mutate(db)\\n"
                "            self.ledger.append_in_transaction(db, actor_id='a')\\n"
                "    def transition(self):\\n"
                "        def mutate(db):\\n"
                "            db.execute('UPDATE task_queue SET status=? WHERE task_id=?', ('DONE','t1'))\\n"
                "        self._atomic_transition(mutate=mutate)\\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            record = next(item for item in report["records"] if item["function"] == "mutate")
            self.assertEqual(
                record["classification"],
                "DOMAIN_WRITE_WITH_TRANSACTIONAL_COORDINATOR_CANDIDATE",
            )
            self.assertEqual(
                record["transactional_coordinator_calls"][0]["target"],
                "_atomic_transition",
            )

    def test_scheduler_mutation_callbacks_are_linked_to_atomic_transition(self):
        root = Path(__file__).resolve().parents[1]
        report = MODULE.scan(root)
        record = next(
            item for item in report["records"]
            if item["path"] == "src/wi/scheduler.py" and item["function"] == "mutate"
        )
        self.assertEqual(
            record["classification"],
            "DOMAIN_WRITE_WITH_TRANSACTIONAL_COORDINATOR_CANDIDATE",
        )
        self.assertTrue(record["writes"])
        self.assertTrue(all(
            call["target"] == "_atomic_transition"
            for call in record["transactional_coordinator_calls"]
        ))


    def test_static_audit_does_not_promote_callback_to_nontransactional_helper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_dir = root / "src" / "wi"
            source_dir.mkdir(parents=True)
            (source_dir / "sample.py").write_text(
                "class Service:\\n"
                "    def dispatch(self, mutate):\\n"
                "        mutate()\\n"
                "    def transition(self):\\n"
                "        def mutate(db):\\n"
                "            db.execute('UPDATE task_queue SET status=? WHERE task_id=?', ('DONE','t1'))\\n"
                "        self.dispatch(mutate=mutate)\\n",
                encoding="utf-8",
            )
            report = MODULE.scan(root)
            record = next(item for item in report["records"] if item["function"] == "mutate")
            self.assertEqual(
                record["classification"],
                "DOMAIN_WRITE_WITHOUT_SAME_FUNCTION_LEDGER_CALL",
            )


if __name__ == "__main__":
    unittest.main()
