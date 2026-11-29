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
                "        self.ledger.append_in_transaction(db, event_type='legacy')\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
            self.assertEqual([], report["parse_errors"])
            self.assertEqual(2, len(report["append_candidates"]))
            authenticated = report["append_candidates"][0]
            self.assertEqual("principal.agent_id", authenticated["actor_id"])
            self.assertEqual("principal.runtime_version", authenticated["actor_version"])
            legacy = report["append_candidates"][1]
            self.assertEqual("MISSING", legacy["actor_id"])
            self.assertEqual("MISSING", legacy["actor_version"])
            self.assertIn("Service.write", authenticated["scope"])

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
