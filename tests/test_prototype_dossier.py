import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.prototype_dossier import PrototypeDossierDenied, PrototypeDossierError, PrototypeDossierService
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.venture import VentureFoundry


class PrototypeDossierTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite"
        self.ledger = EventLedger(self.database)
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.database, owner_id="FGT")
        self.owner_token = self.owner_sessions.issue()
        principal = AgentPrincipal(
            "prototype-agent", "prototype-v1", ("research-ventures",),
            ("python", "testing", "source-evaluation"),
        )
        self.runtime_sessions = SessionAuthority(b"r" * 32, [principal], database=self.database)
        self.agent_token = self.runtime_sessions.issue("prototype-agent")
        self.foundry = VentureFoundry(self.database, self.ledger, owner_id="FGT",
            owner_sessions=self.owner_sessions, runtime_sessions=self.runtime_sessions)
        self.foundry.propose(
            venture_id="venture-prototype-1", title="Isolated prototype",
            problem_statement="Validate a public-data-only prototype",
            evidence_refs=["evidence:problem"], cost_ceiling_eur=0, created_by="FGT",
            agent_token=self.owner_token,
        )
        self.foundry.transition("venture-prototype-1", "EVIDENCE_DOSSIER", actor_id="FGT", agent_token=self.owner_token)
        self.foundry.transition("venture-prototype-1", "VALIDATION_DESIGNED", actor_id="FGT", agent_token=self.owner_token)
        self.foundry.transition("venture-prototype-1", "SANDBOX_PROTOTYPE", actor_id="FGT", agent_token=self.owner_token)
        self.artifact_sha = "a" * 64
        self.foundry.attach_prototype(
            venture_id="venture-prototype-1", prototype_ref="sha256:" + self.artifact_sha,
            actor_id="FGT", agent_token=self.owner_token, cost_eur=0,
        )
        self.service = PrototypeDossierService(
            self.database, foundry=self.foundry, ledger=self.ledger,
            owner_sessions=self.owner_sessions, runtime_sessions=self.runtime_sessions,
            owner_id="FGT",
        )

    def manifest_args(self):
        return {
            "venture_id": "venture-prototype-1",
            "source_repository": "Neopram/example-prototype",
            "source_commit_sha": "1" * 40,
            "artifact_sha256": self.artifact_sha,
            "dependency_inventory": [{
                "name": "example-library", "version": "1.2.3", "license": "MIT",
                "license_evidence_ref": "license:example-library",
                "package_sha256": "b" * 64,
            }],
            "test_evidence_refs": ["tests:report:sha256:" + "c" * 64],
            "evaluation_evidence_refs": ["evaluation:report:sha256:" + "d" * 64],
            "isolation_evidence_refs": ["isolation:attestation:sha256:" + "e" * 64],
            "data_class": "INTERNAL",
            "isolation": {
                "isolated_sandbox": True,
                "production_data": False,
                "customer_data": False,
                "secrets_present": False,
                "outbound_network": False,
                "paid_services": False,
                "production_credentials": False,
                "deployment": False,
                "code_execution_by_wi": False,
            },
        }

    def test_records_immutable_evidence_bound_dossier(self):
        dossier = self.service.record_dossier(**self.manifest_args(), agent_token=self.agent_token)
        self.assertEqual(dossier["evidence_state"], "RECORDED_NOT_INDEPENDENTLY_VERIFIED")
        self.assertEqual(dossier["dependency_license_inventory_state"], "RECORDED_NOT_INDEPENDENTLY_VERIFIED")
        self.assertEqual(dossier["test_evaluation_evidence_state"], "RECORDED_NOT_INDEPENDENTLY_VERIFIED")
        self.assertFalse(dossier["execution_performed_by_wi"])
        self.assertFalse(dossier["deployment_performed"])
        self.assertEqual(dossier["budget_ceiling_eur"], 0)
        loaded = self.service.get_dossier(dossier_id=dossier["dossier_id"], agent_token=self.agent_token)
        self.assertEqual(loaded["manifest_sha256"], dossier["manifest_sha256"])
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE venture_prototype_dossiers SET manifest_json='{}' WHERE dossier_id=?",
                           (dossier["dossier_id"],))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM venture_prototype_dossiers WHERE dossier_id=?",
                           (dossier["dossier_id"],))

    def test_revoked_agent_session_cannot_read_or_write_dossier(self):
        dossier = self.service.record_dossier(**self.manifest_args(), agent_token=self.agent_token)
        self.runtime_sessions.revoke_session(self.agent_token)
        with self.assertRaises(PrototypeDossierDenied):
            self.service.get_dossier(dossier_id=dossier["dossier_id"], agent_token=self.agent_token)

    def test_owner_can_read_agent_dossier_but_other_agents_cannot(self):
        dossier = self.service.record_dossier(**self.manifest_args(), agent_token=self.agent_token)
        loaded = self.service.get_dossier(dossier_id=dossier["dossier_id"], owner_token=self.owner_token)
        self.assertEqual(loaded["venture_id"], "venture-prototype-1")

    def test_production_customer_data_secrets_network_and_deployment_are_rejected(self):
        args = self.manifest_args()
        args["isolation"]["customer_data"] = True
        with self.assertRaises(PrototypeDossierError):
            self.service.record_dossier(**args, owner_token=self.owner_token)

    def test_artifact_must_match_venture_foundry_prototype_reference(self):
        args = self.manifest_args()
        args["artifact_sha256"] = "f" * 64
        with self.assertRaises(PrototypeDossierError):
            self.service.record_dossier(**args, owner_token=self.owner_token)

    def test_dossier_requires_sandbox_prototype_stage(self):
        self.foundry.transition("venture-prototype-1", "INDEPENDENT_REVIEW", actor_id="FGT", agent_token=self.owner_token)
        with self.assertRaises(PrototypeDossierError):
            self.service.record_dossier(**self.manifest_args(), owner_token=self.owner_token)


if __name__ == "__main__":
    unittest.main()
