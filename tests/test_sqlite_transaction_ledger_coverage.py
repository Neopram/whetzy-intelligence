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
                "class Service:\\n"
                "    def record(self, db):\\n"
                "        db.execute('INSERT INTO event_rows(id) VALUES (?)', ('e1',))\\n"
                "        self.ledger.append_in_transaction(db, actor_id='a')\\n"
                "    def update(self, db):\\n"
                "        db.execute('UPDATE projections SET state=? WHERE id=?', ('READY','p1'))\\n"
                "        self.record(db)\\n",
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


if __name__ == "__main__":
    unittest.main()
