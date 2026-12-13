"""Deferred source-contract tests for the WI data-estate writer discovery register."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "config" / "wi_data_estate_writer_registry_2026-12-13.json"


class DataEstateWriterRegistryContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(REGISTRY.read_text(encoding="utf-8"))

    def test_registry_is_explicitly_partial_and_cannot_authorize_quiescence(self):
        self.assertEqual("PARTIAL_STATIC_DISCOVERY", self.registry["coverage_status"])
        self.assertFalse(self.registry["complete"])
        self.assertFalse(self.registry["quiescence_implementation_present"])
        self.assertFalse(self.registry["activation_allowed"])
        self.assertFalse(self.registry["execution_performed"])

    def test_registry_covers_three_stores_and_four_logical_roots(self):
        self.assertEqual(
            {"WI-OPS", "FOUNDER-PERSONAL", "AQIL-MARKET-DATA"},
            {item["store_id"] for item in self.registry["stores"]},
        )
        self.assertEqual(
            {"WI-OPS-PROTECTED-ARTIFACTS", "SKILL-CANDIDATE-ARTIFACTS",
             "FOUNDER-PERSONAL-ARTIFACTS", "FINANCIAL-BACKUP-MANIFESTS"},
            {item["root_id"] for item in self.registry["artifact_roots"]},
        )
        nested = next(x for x in self.registry["artifact_roots"]
                      if x["root_id"] == "FINANCIAL-BACKUP-MANIFESTS")
        self.assertFalse(nested["copy_independently"])
        self.assertEqual("WI-OPS-PROTECTED-ARTIFACTS", nested["parent_root_id"])

    def test_registry_requires_synchronous_ingress_and_startup_fences(self):
        participants = {x["participant_id"] for x in self.registry["process_and_service_participants"]}
        self.assertIn("http-api-and-direct-callers", participants)
        self.assertIn("host-startup-and-schema-initializers", participants)
        self.assertIn("external-processes-and-scripts", participants)
        requirements = set(self.registry["required_global_protocol"])
        self.assertIn("GLOBAL_MUTATION_INGRESS_FENCE", requirements)
        self.assertIn("PER_STORE_AND_PER_ROOT_IN_FLIGHT_OPERATION_DRAIN", requirements)
        self.assertIn("BLOCK_HOST_CONSTRUCTION_AND_SCHEMA_INITIALIZERS", requirements)

    def test_aqil_attached_authority_is_a_cross_store_participant(self):
        aqil = next(x for x in self.registry["stores"] if x["store_id"] == "AQIL-MARKET-DATA")
        self.assertTrue(any("connect_aqil_authorized" in x for x in aqil["write_entry_patterns"]))
        self.assertTrue(any("WI-OPS" in x for x in aqil["cross_store_dependencies"]))
        source = (ROOT / "src" / "wi" / "aqil_authorization.py").read_text(encoding="utf-8")
        self.assertIn('ATTACH DATABASE', source)
        self.assertIn("BEGIN IMMEDIATE", source)

    def test_founder_snapshot_is_a_multi_phase_vault_and_database_write(self):
        founder = next(x for x in self.registry["stores"] if x["store_id"] == "FOUNDER-PERSONAL")
        self.assertTrue(founder["cross_store_dependencies"])
        source = (ROOT / "src" / "wi" / "founder_portfolio_snapshots.py").read_text(encoding="utf-8")
        self.assertIn("self.vault.put(", source)
        self.assertIn("INSERT INTO founder_portfolio_snapshots", source)

    def test_file_roots_have_separate_file_and_metadata_write_phases(self):
        vault = (ROOT / "src" / "wi" / "artifact_vault.py").read_text(encoding="utf-8")
        runtime = (ROOT / "src" / "wi" / "runtime.py").read_text(encoding="utf-8")
        financial = (ROOT / "src" / "wi" / "financial_recovery.py").read_text(encoding="utf-8")
        self.assertIn("temp.write_bytes(ciphertext)", vault)
        self.assertIn("os.replace(temp, target)", vault)
        self.assertIn("os.replace(temp,target)", runtime)
        self.assertIn("financial-backup-manifests", financial)
        self.assertIn("os.replace(temporary,target)", financial)
