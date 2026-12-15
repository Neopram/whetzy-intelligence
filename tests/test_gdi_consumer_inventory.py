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
            (source / "institutional.py").write_text(
                "class DecisionJournal: pass\n", encoding="utf-8"
            )
            caller = source / "consumer.py"
            caller.write_text(
                "from wi.knowledge import KnowledgeStore as Store\n"
                "from wi.institutional import DecisionJournal\n"
                "def run(db):\n"
                "    store = Store(db)\n"
                "    journal = DecisionJournal(db)\n"
                "    store.register_source()\n"
                "    store.record_source_perspective()\n"
                "    store.summary()\n"
                "    store.get_reviewed_document_bytes_authenticated()\n"
                "    journal.create_from_envelope_authenticated({})\n"
                "    return journal.brier_scores('d1')\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
            self.assertEqual([], report["parse_errors"])
            self.assertEqual(2, len(report["constructor_calls"]))
            self.assertEqual(1, len([item for item in report["constructor_calls"] if item["class"] == "KnowledgeStore"]))
            self.assertEqual("KnowledgeStore", next(item["class"] for item in report["constructor_calls"] if item["class"] == "KnowledgeStore"))
            self.assertTrue(any(
                item["candidate_class"] == "KnowledgeStore"
                and item["method"] == "register_source"
                for item in report["method_call_candidates"]
            ))
            self.assertTrue(any(
                item["candidate_class"] == "KnowledgeStore"
                and item["method"] == "record_source_perspective"
                for item in report["method_call_candidates"]
            ))
            self.assertTrue(any(
                item["candidate_class"] == "KnowledgeStore"
                and item["method"] == "summary"
                for item in report["method_call_candidates"]
            ))
            self.assertTrue(any(
                item["candidate_class"] == "KnowledgeStore"
                and item["method"] == "get_reviewed_document_bytes_authenticated"
                for item in report["method_call_candidates"]
            ))
            self.assertEqual(1, len([
                item for item in report["constructor_calls"]
                if item["class"] == "DecisionJournal"
            ]))
            self.assertTrue(any(
                item["candidate_class"] == "DecisionJournal"
                and item["method"] == "create_from_envelope_authenticated"
                for item in report["method_call_candidates"]
            ))
            self.assertTrue(any(
                item["candidate_class"] == "DecisionJournal"
                and item["method"] == "brier_scores"
                for item in report["method_call_candidates"]
            ))


    def test_inventory_includes_operational_script_consumers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir(parents=True)
            (scripts / "research_maintenance.py").write_text(
                "from wi.research_intelligence import ResearchIntelligence as ResearchService\n"
                "def reconcile(database):\n"
                "    service = ResearchService(database)\n"
                "    service.register_source_authenticated(source_id='s1', owner_token='t')\n"
                "    service.create_claim_authenticated(claim_id='c1', owner_token='t')\n"
                "    service.add_evidence_authenticated(evidence_id='e1', owner_token='t')\n"
                "    return service.promote_claim_authenticated(claim_id='c1')\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
            self.assertEqual([], report["parse_errors"])
            self.assertEqual(1, report["files_by_root"]["scripts"])
            self.assertTrue(any(
                item["class"] == "ResearchIntelligence"
                and item["file"] == "scripts/research_maintenance.py"
                for item in report["constructor_calls"]
            ))
            for method in ("register_source_authenticated", "create_claim_authenticated",
                           "add_evidence_authenticated"):
                self.assertTrue(any(
                    item["candidate_class"] == "ResearchIntelligence"
                    and item["method"] == method
                    and item["file"] == "scripts/research_maintenance.py"
                    for item in report["method_call_candidates"]
                ))
            self.assertTrue(any(
                item["candidate_class"] == "ResearchIntelligence"
                and item["method"] == "promote_claim_authenticated"
                and item["file"] == "scripts/research_maintenance.py"
                for item in report["method_call_candidates"]
            ))

    def test_inventory_finds_module_alias_constructor_import(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir(parents=True)
            (scripts / "module_consumer.py").write_text(
                "import wi.knowledge as knowledge_module\n"
                "import wi.institutional as institutional_module\n"
                "def build(database):\n"
                "    store = knowledge_module.KnowledgeStore(database)\n"
                "    graph = institutional_module.InstitutionalGraph(database)\n"
                "    access = institutional_module.InstitutionalGraphOwnerAccess(database)\n"
                "    journal = institutional_module.DecisionJournal(database)\n"
                "    return store, graph, access, journal\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
            self.assertEqual([], report["parse_errors"])
            self.assertEqual(
                {"KnowledgeStore", "InstitutionalGraph", "InstitutionalGraphOwnerAccess", "DecisionJournal"},
                {item["class"] for item in report["constructor_calls"]},
            )
            self.assertTrue(all(
                item["file"] == "scripts/module_consumer.py"
                and item["import_style"] == "module_alias"
                for item in report["constructor_calls"]
            ))

    def test_inventory_resolves_method_calls_to_constructed_receivers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir(parents=True)
            (scripts / "consumer.py").write_text(
                "from wi.knowledge import KnowledgeStore\n"
                "def build(database):\n"
                "    store = KnowledgeStore(database)\n"
                "    alias = store\n"
                "    alias.summary_authenticated(owner_token='owner')\n"
                "    unrelated.summary_authenticated(owner_token='owner')\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
            self.assertEqual([], report["parse_errors"])
            resolved = [
                item for item in report["method_call_candidates"]
                if item["method"] == "summary_authenticated"
                and item["receiver"] == "alias"
            ]
            self.assertEqual(1, len(resolved))
            self.assertEqual("KnowledgeStore", resolved[0]["candidate_class"])
            self.assertEqual("constructor_assignment", resolved[0]["receiver_resolution"])
            unresolved = [
                item for item in report["method_call_candidates"]
                if item["method"] == "summary_authenticated"
                and item["receiver"] == "unrelated"
            ]
            self.assertTrue(unresolved)
            self.assertTrue(all(
                item["receiver_resolution"] == "method_name_only"
                for item in unresolved
            ))

    def test_inventory_resolves_cross_method_self_attribute_service_receiver(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir(parents=True)
            (scripts / "journal_host.py").write_text(
                "from wi.institutional import DecisionJournal\n"
                "class JournalHost:\n"
                "    def __init__(self, database, ledger, sessions):\n"
                "        self.journal = DecisionJournal(database, ledger, runtime_sessions=sessions)\n"
                "    def submit(self, envelope, sessions, token):\n"
                "        return self.journal.create_from_envelope_authenticated(\n"
                "            envelope, runtime_sessions=sessions, runtime_session=token)\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
            self.assertEqual([], report["parse_errors"])
            calls = [
                item for item in report["method_call_candidates"]
                if item["method"] == "create_from_envelope_authenticated"
                and item["receiver"] == "self.journal"
            ]
            self.assertEqual(1, len(calls))
            self.assertEqual("DecisionJournal", calls[0]["candidate_class"])
            self.assertEqual("constructor_assignment", calls[0]["receiver_resolution"])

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
