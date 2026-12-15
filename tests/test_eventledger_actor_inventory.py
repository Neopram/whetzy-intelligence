import tempfile
import unittest
from pathlib import Path

from scripts.wi_eventledger_actor_inventory import build_inventory


class EventLedgerActorInventoryTests(unittest.TestCase):
    def test_inventory_captures_actor_metadata_and_missing_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "src" / "wi"
            source.mkdir(parents=True)
            (source / "ledger.py").write_text(
                "class EventLedger:\n"
                "    def append_in_transaction(self, db, **kwargs): pass\n",
                encoding="utf-8",
            )
            (source / "service.py").write_text(
                "class Service:\n"
                "    def write(self, db, ledger, principal):\n"
                "        ledger.append_in_transaction(db, actor_id=principal.agent_id, "
                "actor_version=principal.runtime_version, domain='CORE', "
                "event_type='decision.proposed', aggregate_id='d1')\n"
                "        self.ledger.append_in_transaction(db, event_type='legacy')\n"
                "        ledger.append_communication_event_in_transaction(db, envelope)\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
            self.assertEqual([], report["parse_errors"])
            self.assertEqual(3, len(report["append_candidates"]))
            authenticated = report["append_candidates"][0]
            self.assertEqual("principal.agent_id", authenticated["actor_id"])
            self.assertEqual("principal.runtime_version", authenticated["actor_version"])
            legacy = report["append_candidates"][1]
            self.assertEqual("MISSING", legacy["actor_id"])
            self.assertEqual("MISSING", legacy["actor_version"])
            communication = report["append_candidates"][2]
            self.assertEqual("append_communication_event_in_transaction", communication["method"])
            self.assertEqual("envelope.actor_id", communication["actor_id"])
            self.assertEqual("envelope.actor_version", communication["actor_version"])
            self.assertEqual("envelope.event_type", communication["event_type"])
            self.assertEqual("envelope", communication["envelope_argument"])
            self.assertIn("Service.write", authenticated["scope"])


    def test_inventory_includes_operational_script_append_callers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir(parents=True)
            (scripts / "research_maintenance.py").write_text(
                "def run(event_ledger, db):\n"
                "    event_ledger.append(db, actor_id='caller-value', event_type='research.imported')\n"
                "    event_ledger.append_in_transaction(db, event_type='legacy.missing_actor')\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
            self.assertEqual([], report["parse_errors"])
            self.assertEqual(1, report["files_by_root"]["scripts"])
            self.assertEqual(2, len(report["append_candidates"]))
            self.assertTrue(all(
                item["file"] == "scripts/research_maintenance.py"
                for item in report["append_candidates"]
            ))
            self.assertEqual(
                "caller-value",
                report["append_candidates"][0]["actor_id"],
            )
            self.assertEqual(
                "MISSING",
                report["append_candidates"][1]["actor_id"],
            )

    def test_inventory_reports_parse_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "src" / "wi"
            source.mkdir(parents=True)
            (source / "broken.py").write_text("def broken(:\n", encoding="utf-8")
            report = build_inventory(root)
            self.assertEqual(1, len(report["parse_errors"]))
            self.assertEqual(0, len(report["append_candidates"]))


if __name__ == "__main__":
    unittest.main()
