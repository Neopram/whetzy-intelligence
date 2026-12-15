import tempfile
import unittest
from pathlib import Path

from wi.asset_registry import AssetRegistry
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.venture import VentureFoundry
from wi.venture_asset_intake import VentureAssetIntake
from wi.venture_studio import VentureStudioDenied, VentureStudioService


class RejectingRuntimeSessions:
    def __init__(self, database):
        self.database = str(Path(database).resolve())

    def verify(self, token, *, _connection=None):
        raise PermissionError("No agent token expected in Owner-only studio test")


class FakeGovernance:
    def __init__(self, owner_token, database):
        self.owner_token=owner_token
        self.database=str(Path(database).resolve())

    def require_owner_ratified_resolution(self, *, owner_token, docket_id, required_evidence_refs=None, _connection=None):
        if owner_token != self.owner_token or docket_id not in {
            "ratified-venture-owner-decision", "ratified-venture-pilot"
        }:
            raise PermissionError("A ratified FGT governance docket is required")
        refs=set(required_evidence_refs or [])
        if (not any(x.startswith("venture:") for x in refs)
                or not any(x.startswith("venture-stage:") for x in refs)
                or not any(x.startswith("venture-decision-evidence:") for x in refs)):
            raise PermissionError("Venture decision is not bound to exact venture, stage and decision evidence")
        import hashlib
        return {"docket_id":docket_id,
                "decision_digest":hashlib.sha256(docket_id.encode()).hexdigest(),
                "owner_decision":"RATIFY","resolution_status":"RATIFIED",
                "bound_evidence_refs":sorted(required_evidence_refs or [])}


class VentureStudioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite"
        self.ledger = EventLedger(self.database)
        self.sessions = OwnerSessionAuthority(b"v" * 32, self.database, owner_id="FGT")
        self.token = self.sessions.issue()
        self.runtime_sessions = RejectingRuntimeSessions(self.database)
        self.foundry = VentureFoundry(self.database, self.ledger, owner_id="FGT",
            owner_sessions=self.sessions, runtime_sessions=self.runtime_sessions, governance=FakeGovernance(self.token, self.database))
        self.registry = AssetRegistry(self.database, owner_id="FGT", owner_sessions=self.sessions)
        self.intake = VentureAssetIntake(
            foundry=self.foundry, registry=self.registry,
            owner_sessions=self.sessions, owner_id="FGT",
        )
        self.governance = FakeGovernance(self.token, self.database)
        self.service = VentureStudioService(
            foundry=self.foundry, asset_intake=self.intake,
            owner_sessions=self.sessions, governance=self.governance, owner_id="FGT",
        )

    def test_only_verified_fgt_session_can_create_and_advance_venture(self):
        with self.assertRaises(VentureStudioDenied):
            self.service.execute(owner_token="invalid", action="PROPOSE", payload={
                "venture_id":"venture-01","title":"Local tool","problem_statement":"A bounded problem",
                "evidence_refs":["source:1"],"cost_ceiling_eur":0,
            })
        with self.assertRaises(ValueError):
            self.service.execute(owner_token=self.token, action="PROPOSE", payload={
                "venture_id":"venture-01","title":"Local tool","problem_statement":"A bounded problem",
                "evidence_refs":["source:1"],"cost_ceiling_eur":0,"created_by":"attacker",
            })
        result = self.service.execute(owner_token=self.token, action="PROPOSE", payload={
            "venture_id":"venture-01","title":"Local tool","problem_statement":"A bounded problem",
            "evidence_refs":["source:1"],"cost_ceiling_eur":0,
        })
        self.assertEqual(result["created_by"], "FGT")
        self.assertEqual(result["stage"], "DISCOVERED")

    def test_zero_budget_stage_gate_and_owner_asset_intake(self):
        self.service.execute(owner_token=self.token, action="PROPOSE", payload={
            "venture_id":"venture-02","title":"Local tool","problem_statement":"A bounded problem",
            "evidence_refs":["source:1"],"cost_ceiling_eur":0,
        })
        self.service.execute(owner_token=self.token, action="TRANSITION", payload={
            "venture_id":"venture-02","target":"EVIDENCE_DOSSIER","evidence_ref":None,
            "governance_docket_id":None,
        })
        self.service.execute(owner_token=self.token, action="ATTACH_VALIDATION", payload={
            "venture_id":"venture-02","validation_plan":"Falsifiable zero-cost validation",
            "evidence_refs":["source:2"],
        })
        self.service.execute(owner_token=self.token, action="TRANSITION", payload={
            "venture_id":"venture-02","target":"VALIDATION_DESIGNED","evidence_ref":None,
            "governance_docket_id":None,
        })
        self.service.execute(owner_token=self.token, action="TRANSITION", payload={
            "venture_id":"venture-02","target":"SANDBOX_PROTOTYPE","evidence_ref":None,
            "governance_docket_id":None,
        })
        self.service.execute(owner_token=self.token, action="ATTACH_PROTOTYPE", payload={
            "venture_id":"venture-02","prototype_ref":"artifact:prototype:sha256:abc","cost_eur":0,
        })
        self.service.execute(owner_token=self.token, action="TRANSITION", payload={
            "venture_id":"venture-02","target":"INDEPENDENT_REVIEW","evidence_ref":None,
            "governance_docket_id":None,
        })
        self.service.execute(owner_token=self.token, action="TRANSITION", payload={
            "venture_id":"venture-02","target":"OWNER_DECISION","evidence_ref":"audit:independent:1",
            "governance_docket_id":"ratified-venture-owner-decision",
        })
        self.service.execute(owner_token=self.token, action="TRANSITION", payload={
            "venture_id":"venture-02","target":"APPROVED_PILOT","evidence_ref":"approval:fgt:1",
            "governance_docket_id":"ratified-venture-pilot",
        })
        asset = self.service.execute(owner_token=self.token, action="REGISTER_APPROVED_ASSET", payload={
            "venture_id":"venture-02","asset_id":"asset-venture-02","name":"Local tool",
            "purpose":"Internal prototype only","license_status":"UNVERIFIED",
            "approval_evidence_ref":"approval:asset-intake:1",
        })
        self.assertEqual(asset["lifecycle_state"], "PROPOSED")
        under_review = self.service.execute(owner_token=self.token, action="SUBMIT_ASSET_FOR_REVIEW", payload={
            "asset_id":"asset-venture-02","evidence_refs":["review:evidence:1"],
        })
        self.assertEqual(under_review["lifecycle_state"], "UNDER_REVIEW")
        approved = self.service.execute(owner_token=self.token, action="APPROVE_ASSET", payload={
            "asset_id":"asset-venture-02","approval_ref":"asset:approval:1",
            "evidence_refs":["review:evidence:2"],
        })
        self.assertEqual(approved["lifecycle_state"], "APPROVED")
        self.assertFalse(asset["metadata"]["permissions"]["network"])
        self.assertFalse(asset["metadata"]["permissions"]["publication"])
        self.assertEqual(asset["metadata"]["quota"]["external_operations"], 0)

    def test_sensitive_venture_stage_rejects_unratified_governance_docket(self):
        self.service.execute(owner_token=self.token,action="PROPOSE",payload={
            "venture_id":"venture-governance","title":"Scoped tool",
            "problem_statement":"A bounded business problem",
            "evidence_refs":["source:venture"],"cost_ceiling_eur":0
        })
        for target in ("EVIDENCE_DOSSIER","VALIDATION_DESIGNED","SANDBOX_PROTOTYPE","INDEPENDENT_REVIEW"):
            if target=="VALIDATION_DESIGNED":
                self.service.execute(owner_token=self.token,action="ATTACH_VALIDATION",payload={
                    "venture_id":"venture-governance","validation_plan":"Falsifiable test",
                    "evidence_refs":["source:validation"]})
            if target=="INDEPENDENT_REVIEW":
                self.service.execute(owner_token=self.token,action="ATTACH_PROTOTYPE",payload={
                    "venture_id":"venture-governance","prototype_ref":"artifact:prototype:gov","cost_eur":0})
            self.service.execute(owner_token=self.token,action="TRANSITION",payload={
                "venture_id":"venture-governance","target":target,"evidence_ref":None,
                "governance_docket_id":None})
        with self.assertRaises(PermissionError):
            self.service.execute(owner_token=self.token,action="TRANSITION",payload={
                "venture_id":"venture-governance","target":"OWNER_DECISION",
                "evidence_ref":"audit:independent","governance_docket_id":"unratified"})

    def test_positive_budget_and_unknown_actions_are_rejected(self):
        with self.assertRaises(PermissionError):
            self.service.execute(owner_token=self.token, action="PROPOSE", payload={
                "venture_id":"venture-03","title":"Local tool","problem_statement":"A bounded problem",
                "evidence_refs":["source:1"],"cost_ceiling_eur":0.01,
            })
        with self.assertRaises(ValueError):
            self.service.execute(owner_token=self.token, action="ACTIVATE_MARKETPLACE", payload={})


if __name__ == "__main__":
    unittest.main()
