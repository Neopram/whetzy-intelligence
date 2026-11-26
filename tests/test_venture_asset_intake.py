"""Tests for authenticated, evidence-gated Venture-to-Asset intake."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from wi.asset_registry import AssetRegistry
from wi.ledger import EventLedger
from wi.venture import VentureFoundry
from wi.venture_asset_intake import VentureAssetIntake, VentureAssetIntakeError


class FakeOwnerSessions:
    def verify(self, token):
        if token == "valid-owner":
            return SimpleNamespace(owner_id="FGT")
        if token == "other-owner":
            return SimpleNamespace(owner_id="intruder")
        raise PermissionError("invalid owner session")


class VentureAssetIntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        db = Path(self.temp.name) / "wi.sqlite3"
        ledger = EventLedger(db)
        self.foundry = VentureFoundry(db, ledger, owner_id="FGT")
        self.registry = AssetRegistry(db, owner_id="FGT")
        self.intake = VentureAssetIntake(foundry=self.foundry, registry=self.registry,
            owner_sessions=FakeOwnerSessions(), owner_id="FGT")
        self.foundry.propose(venture_id="v1", title="Tool", problem_statement="Problem",
            evidence_refs=["research:1"], cost_ceiling_eur=0, created_by="agent")
        self.foundry.transition("v1", "EVIDENCE_DOSSIER", actor_id="agent")
        self.foundry.attach_validation(venture_id="v1", validation_plan="Falsifiable test",
            actor_id="agent", evidence_refs=["research:2"])
        self.foundry.transition("v1", "VALIDATION_DESIGNED", actor_id="agent")
        self.foundry.transition("v1", "SANDBOX_PROTOTYPE", actor_id="engineer")
        self.foundry.attach_prototype(venture_id="v1", prototype_ref="artifact:prototype",
            actor_id="engineer", cost_eur=0)
        self.foundry.transition("v1", "INDEPENDENT_REVIEW", actor_id="auditor")
        self.foundry.transition("v1", "OWNER_DECISION", actor_id="auditor",
            evidence_ref="audit:independent")
        self.foundry.transition("v1", "APPROVED_PILOT", actor_id="FGT",
            evidence_ref="approval:owner")

    def register(self, token="valid-owner"):
        return self.intake.register_approved_venture(owner_session=token, venture_id="v1",
            asset_id="product:v1", name="Founder tool", purpose="Internal product",
            license_status="RIGHTS_REVIEW_REQUIRED", approval_evidence_ref="approval:owner")

    def test_valid_owner_intake_registers_proposed_unpublished_asset(self):
        asset = self.register()
        self.assertEqual(asset["lifecycle_state"], "PROPOSED")
        self.assertEqual(asset["asset_type"], "PRODUCT")
        self.assertFalse(asset["metadata"]["permissions"]["publication"])
        self.assertIn("audit:independent", asset["metadata"]["evidence_refs"])
        self.assertIn("approval:owner", asset["metadata"]["evidence_refs"])

    def test_invalid_or_non_owner_session_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.register("invalid")
        with self.assertRaises(PermissionError):
            self.register("other-owner")

    def test_unapproved_venture_is_rejected(self):
        self.foundry.propose(venture_id="v2", title="Other", problem_statement="Problem",
            evidence_refs=["research:1"], cost_ceiling_eur=0, created_by="agent")
        with self.assertRaises(VentureAssetIntakeError):
            self.intake.register_approved_venture(owner_session="valid-owner", venture_id="v2",
                asset_id="product:v2", name="Other", purpose="Test",
                license_status="RIGHTS_REVIEW_REQUIRED", approval_evidence_ref="approval:2")

    def test_missing_owner_approval_evidence_is_rejected(self):
        with self.assertRaises(VentureAssetIntakeError):
            self.intake.register_approved_venture(owner_session="valid-owner", venture_id="v1",
                asset_id="product:v1", name="Tool", purpose="Test",
                license_status="RIGHTS_REVIEW_REQUIRED", approval_evidence_ref=" ")


if __name__ == "__main__":
    unittest.main()
