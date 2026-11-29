import tempfile
import unittest
from pathlib import Path

from scripts.wi_gdi_consumer_inventory import build_inventory


class GDIConsumerInventoryTests(unittest.TestCase):
    def test_inventory_finds_import_alias_constructor_and_method_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "src" / "wi"
            source.mkdir(parents=True)
            (source / "knowledge.py").write_text(
                "class KnowledgeStore: pass\n", encoding="utf-8"
            )
            caller = source / "consumer.py"
            caller.write_text(
                "from wi.knowledge import KnowledgeStore as Store\n"
                "def run(db):\n"
                "    store = Store(db)\n"
                "    return store.register_source()\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
            self.assertEqual([], report["parse_errors"])
            self.assertEqual(1, len(report["constructor_calls"]))
            self.assertEqual("KnowledgeStore", report["constructor_calls"][0]["class"])
            self.assertTrue(any(
                item["candidate_class"] == "KnowledgeStore"
                and item["method"] == "register_source"
                for item in report["method_call_candidates"]
            ))

    def test_inventory_reports_parse_errors_without_silently_dropping_them(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "src" / "wi"
            source.mkdir(parents=True)
            (source / "broken.py").write_text("def broken(:\n", encoding="utf-8")
            report = build_inventory(root)
            self.assertEqual(1, report["files_discovered"])
            self.assertEqual(0, report["files_parsed"])
            self.assertEqual(1, len(report["parse_errors"]))
            self.assertEqual("src/wi/broken.py", report["parse_errors"][0]["file"])


if __name__ == "__main__":
    unittest.main()
