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
    def __init__(self, database):
        self.database = str(database)

    def verify(self, token, *, _connection=None):
        if not isinstance(_connection, __import__("sqlite3").Connection) or not _connection.in_transaction:
            raise PermissionError("Owner verification must be transaction-bound")
        if token == "valid-owner":
            return SimpleNamespace(owner_id="FGT")
        if token == "other-owner":
            return SimpleNamespace(owner_id="intruder")
        raise PermissionError("invalid owner session")


class FakeGovernance:
    def __init__(self, database):
        self.database = str(database)

    def require_owner_ratified_resolution(self, *, owner_token, docket_id, required_evidence_refs, _connection=None):
        expected = {
            "ratified:owner-decision": ["venture:v1", "venture-stage:OWNER_DECISION",
                "venture-decision-evidence:audit:independent"],
            "ratified:approved-pilot": ["venture:v1", "venture-stage:APPROVED_PILOT",
                "venture-decision-evidence:approval:owner"],
        }
        if owner_token != "valid-owner" or _connection is None or not _connection.in_transaction:
            raise PermissionError("Transaction-bound FGT ratification is required")
        if expected.get(docket_id) != list(required_evidence_refs):
            raise PermissionError("Ratification does not match the exact venture, stage and evidence")
        import hashlib
        return {"docket_id": docket_id, "decision_digest": hashlib.sha256(docket_id.encode()).hexdigest(),
            "owner_decision": "RATIFY", "resolution_status": "RATIFIED"}


class VentureAssetIntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        db = Path(self.temp.name) / "wi.sqlite3"
        ledger = EventLedger(db)
        self.owner_sessions = FakeOwnerSessions(db)
        self.governance = FakeGovernance(db)
        self.foundry = VentureFoundry(db, ledger, owner_id="FGT",
            owner_sessions=self.owner_sessions, governance=self.governance)
        self.registry = AssetRegistry(db, owner_id="FGT")
        self.intake = VentureAssetIntake(foundry=self.foundry, registry=self.registry,
            owner_sessions=self.owner_sessions, owner_id="FGT")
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
            evidence_ref="audit:independent", governance_docket_id="ratified:owner-decision",
            owner_token="valid-owner")
        self.foundry.transition("v1", "APPROVED_PILOT", actor_id="FGT",
            evidence_ref="approval:owner", governance_docket_id="ratified:approved-pilot",
            owner_token="valid-owner")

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
