"""Deferred static regressions for WI multi-store backup and schema contracts.

These tests are authored for the final Owner-authorized behavioral phase. They must
not be discovered, collected or executed before the final verification gate opens.
"""
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs" / "axiom" / "AXIOM_DATA_ESTATE_BACKUP_SCHEMA_MATRIX_2026-12-13.json"


class DataEstateBackupContractTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.runtime_host = (ROOT / "src" / "wi" / "runtime_host.py").read_text(encoding="utf-8")
        self.backup = (ROOT / "scripts" / "backup_wi.py").read_text(encoding="utf-8")
        self.backup_wrapper = (ROOT / "scripts" / "backup_local.ps1").read_text(encoding="utf-8")
        self.accounting = (ROOT / "src" / "wi" / "accounting.py").read_text(encoding="utf-8")
        self.recovery = (ROOT / "src" / "wi" / "financial_recovery.py").read_text(encoding="utf-8")

    def test_manifest_tracks_all_three_runtime_composed_sqlite_stores(self):
        stores = {item["id"]: item for item in self.manifest["stores"]}
        self.assertEqual({"WI-OPS", "FOUNDER-PERSONAL", "AQIL-MARKET-DATA"}, set(stores))
        self.assertIn('founder_personal"/"founder_personal.sqlite3', self.runtime_host)
        self.assertIn('institutional_research"/"aqil_market_data.sqlite3', self.runtime_host)
        self.assertEqual(3, self.manifest["coverage_summary"]["database_stores"])

    def test_manifest_tracks_all_four_persistent_artifact_roots(self):
        roots = {item["path"] for item in self.manifest["file_stores"]}
        self.assertEqual({
            "<operational_database.parent>/protected-artifacts",
            "<operational_database.parent>/skill-candidate-artifacts",
            "<operational_database.parent>/founder_personal/artifacts",
            "<operational_database.parent>/protected-artifacts/financial-backup-manifests",
        }, roots)
        self.assertIn('database.parent/"protected-artifacts"', self.runtime_host)
        self.assertIn('database.parent/"skill-candidate-artifacts"', self.runtime_host)
        self.assertIn('founder_personal_database.parent/"artifacts"', self.runtime_host)
        self.assertIn('financial-backup-manifests', self.recovery)

    def test_current_backup_entrypoint_is_explicitly_single_database_not_estate_backup(self):
        self.assertIn("source = args.data_dir / \"wi.sqlite3\"", self.backup)
        self.assertIn("backup_database(source, destination)", self.backup)
        self.assertIn("wi.sqlite3", self.backup_wrapper)
        self.assertEqual(1, self.manifest["coverage_summary"]["stores_covered_by_current_backup_wrapper"])
        self.assertEqual(2, self.manifest["coverage_summary"]["stores_not_covered_by_current_backup_wrapper"])
        self.assertEqual("NOT_IMPLEMENTED", self.manifest["coverage_summary"]["all_store_consistent_backup_set"])

    def test_schema_version_is_not_misrepresented_as_whole_wi_contract(self):
        schema = self.manifest["schema_compatibility"]
        self.assertEqual("NOT_FOUND_IN_INSPECTED_TREE", schema["central_registry"])
        self.assertIn("not a whole-WI version contract", schema["user_version"])
        self.assertIn("SCHEMA_VERSION = 2", self.accounting)
        self.assertIn("PRAGMA user_version = {self.SCHEMA_VERSION}", self.accounting)
        self.assertIn("PRAGMA user_version", self.recovery)
        self.assertEqual("NOT_ESTABLISHED", self.manifest["stores"][1]["schema_version"]["status"])
        self.assertEqual("NOT_ESTABLISHED", self.manifest["stores"][2]["schema_version"]["status"])


if __name__ == "__main__":
    unittest.main()
