"""Deferred source-contract tests for the WI data-estate backup contract."""
from pathlib import Path
import unittest

from wi.data_estate_backup import (
    ARTIFACT_ROOTS,
    BACKUP_SET_FORMAT,
    STORE_PATHS,
    build_backup_set_plan,
    validate_backup_set_manifest,
)

ROOT = Path(__file__).resolve().parents[1]


class DataEstateBackupContractTests(unittest.TestCase):
    def test_plan_is_pure_and_lists_all_three_database_stores(self):
        plan = build_backup_set_plan(ROOT / "data")
        self.assertEqual(BACKUP_SET_FORMAT, plan["format"])
        self.assertEqual("DESIGN_ONLY_NOT_EXECUTABLE", plan["plan_status"])
        self.assertFalse(plan["filesystem_accessed"])
        self.assertFalse(plan["database_opened"])
        self.assertEqual(set(STORE_PATHS), {item["store_id"] for item in plan["stores"]})

    def test_plan_lists_four_roots_without_double_copying_nested_sidecars(self):
        plan = build_backup_set_plan(ROOT / "data")
        roots = {item["root_id"]: item for item in plan["artifact_roots"]}
        self.assertEqual(set(ARTIFACT_ROOTS), set(roots))
        nested = roots["FINANCIAL-BACKUP-MANIFESTS"]
        self.assertEqual("INCLUDED_IN_PARENT", nested["capture_mode"])
        self.assertEqual("WI-OPS-PROTECTED-ARTIFACTS", nested["parent_root_id"])
        self.assertEqual(3, sum(item["capture_mode"] == "COPY" for item in roots.values()))

    def test_validator_rejects_missing_stores_and_unattested_manifest(self):
        errors = validate_backup_set_manifest({"format": BACKUP_SET_FORMAT, "stores": []})
        self.assertTrue(any("exactly WI-OPS" in error for error in errors))
        self.assertTrue(any("attestation is required" in error for error in errors))

    def test_validator_rejects_best_effort_as_atomic_recovery_point(self):
        errors = validate_backup_set_manifest({
            "format": BACKUP_SET_FORMAT,
            "stores": [],
            "artifact_roots": [],
            "consistency": {"mode": "BEST_EFFORT"},
        })
        self.assertTrue(any("not an atomic recovery point" in error for error in errors))

    def test_validator_requires_owner_quiescence_and_all_writer_scopes(self):
        errors = validate_backup_set_manifest({
            "format": BACKUP_SET_FORMAT,
            "stores": [],
            "artifact_roots": [],
            "consistency": {"mode": "QUIESCED", "writer_scopes": ["WI-OPS"]},
        })
        self.assertTrue(any("every store and artifact writer" in error for error in errors))
        self.assertTrue(any("Owner approval" in error for error in errors))

    def test_validator_reports_malformed_unhashable_identifiers_without_crashing(self):
        errors = validate_backup_set_manifest({
            "format": BACKUP_SET_FORMAT,
            "stores": [{"store_id": ["not", "hashable"]}],
            "artifact_roots": [{"root_id": ["also", "not", "hashable"]}],
            "consistency": {"mode": ["invalid"], "writer_scopes": [["nested"]]},
        })
        self.assertTrue(any("exactly WI-OPS" in error for error in errors))
        self.assertTrue(any("exactly the four declared" in error for error in errors))
        self.assertTrue(any("consistency.mode" in error for error in errors))

    def test_schema_does_not_promote_accounting_user_version_to_global_contract(self):
        source = (ROOT / "src" / "wi" / "financial_recovery.py").read_text(encoding="utf-8")
        self.assertIn("PRAGMA user_version", source)
        self.assertIn("schema_contract_id", (ROOT / "config" / "schemas" / "wi_data_estate_backup_set.schema.json").read_text(encoding="utf-8"))
