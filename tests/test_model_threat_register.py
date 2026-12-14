"""Structural contract tests for the WI model reconnaissance and threat register.

These tests validate the threat-register shape and non-negotiable doctrine only.
They do not prove the runtime enforces any control.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "config" / "model_threat_register.json"
DOCTRINE = ROOT / "docs" / "WI_MODEL_RECONNAISSANCE_AND_DEFENSE_DOCTRINE_2026-11-30.md"


class ModelThreatRegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(REGISTER.read_text(encoding="utf-8"))
        cls.doc = DOCTRINE.read_text(encoding="utf-8")

    def test_register_has_unique_ids_and_required_fields(self):
        threats = self.data["threats"]
        ids = [item["id"] for item in threats]
        self.assertEqual(14, len(threats))
        self.assertEqual(len(ids), len(set(ids)))
        for item in threats:
            with self.subTest(threat=item["id"]):
                self.assertTrue(item["title"])
                self.assertTrue(item["scenario"])
                self.assertIn(item["severity"], {"CRITICAL", "HIGH", "MEDIUM", "LOW"})
                self.assertTrue(item["controls_to_verify"])
                self.assertEqual("NOT_ASSESSED", item["control_status"])
                self.assertEqual([], item["evidence_refs"])

    def test_critical_threats_cover_identity_tool_and_data_boundaries(self):
        critical = {item["id"] for item in self.data["threats"] if item["severity"] == "CRITICAL"}
        self.assertTrue({"WI-THR-01", "WI-THR-02", "WI-THR-03", "WI-THR-04", "WI-THR-07", "WI-THR-11"}.issubset(critical))

    def test_non_negotiable_safety_rules_are_enabled_in_contract(self):
        rules = self.data["rules"]
        self.assertTrue(rules["model_outputs_untrusted"])
        self.assertTrue(rules["external_data_default_public_only"])
        self.assertTrue(rules["model_never_grants_authority"])
        self.assertTrue(rules["high_risk_requires_separation_of_duties"])
        self.assertTrue(rules["no_paid_fallback"])
        self.assertTrue(rules["no_blind_retry_after_uncertain_external_outcome"])

    def test_doctrine_distinguishes_observation_from_inference(self):
        for marker in ("VENDOR_CLAIM", "INDEPENDENT_SOURCE", "WI_OBSERVATION", "INFERENCE", "UNKNOWN"):
            self.assertIn(marker, self.doc)

    def test_doctrine_prohibits_unauthorized_reverse_engineering(self):
        for phrase in ("No credential theft", "No extraction of model weights", "within the provider's terms"):
            self.assertIn(phrase, self.doc)

    def test_doctrine_preserves_limited_authority_and_appeal(self):
        for phrase in ("Subsidiarity", "Separation of powers", "Due process", "appeal/review path", "time-bounded"):
            self.assertIn(phrase, self.doc)


if __name__ == "__main__":
    unittest.main()
