import tempfile
import unittest
from pathlib import Path

from wi.evolution_evaluator import EvaluationSandboxUnavailable, EvolutionEvaluator
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority


class CandidateStub:
    def get(self,*,owner_token,candidate_id):
        return {"candidate_id":candidate_id,"content":{"procedure":["step"]}}


class UnattestedSandbox:
    def __init__(self):self.run_calls=0
    def preflight(self,limits):
        return {"network_access":True,"filesystem_scope":"host","process_limit":8,
            "memory_limit_mb":4096,"cpu_seconds":60,"wall_seconds":60,
            "isolation_provider":"unknown","deterministic":False}
    def run_candidate(self,**kwargs):
        self.run_calls+=1
        return {"passed":True,"tests_run":3,"tests_failed":0,"attestation":self.preflight({})}
    def verify_attestation(self,attestation):return False

class VerifiedPreflightUnverifiedRun:
    def preflight(self,limits):
        return {"network_access":False,"filesystem_scope":"temporary_scratch","process_limit":1,
            "memory_limit_mb":256,"cpu_seconds":5,"wall_seconds":20,
            "isolation_provider":"wasmtime","deterministic":True,"stage":"preflight"}
    def run_candidate(self,**kwargs):
        return {"passed":True,"tests_run":3,"tests_failed":0,
            "attestation":{"network_access":True,"filesystem_scope":"host","process_limit":8,
                "memory_limit_mb":4096,"cpu_seconds":60,"wall_seconds":60,
                "isolation_provider":"unknown","deterministic":False,"stage":"run"}}
    def verify_attestation(self,attestation):return attestation.get("stage")=="preflight"


class EvolutionEvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.database=Path(self.tmp.name)/"wi.db"
        self.ledger=EventLedger(self.database)
        self.owner=OwnerSessionAuthority(b"o"*32,self.database,owner_id="FGT")
        self.token=self.owner.issue()

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_evaluator_fails_closed_without_sandbox_adapter(self):
        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger)
        self.assertFalse(evaluator.status()["execution_enabled"])
        with self.assertRaises(EvaluationSandboxUnavailable):
            evaluator.evaluate(owner_token=self.token,evaluation_id="eval-1",candidate_id="candidate-1")

    def test_boolean_resource_limit_values_are_not_accepted_as_integer_attestations(self):
        class BooleanLimitSandbox(UnattestedSandbox):
            def run_candidate(self,**kwargs):
                return {"passed":True,"tests_run":1,"tests_failed":0,
                    "attestation":{"network_access":False,"filesystem_scope":"temporary_scratch",
                        "process_limit":True,"memory_limit_mb":True,"cpu_seconds":True,
                        "wall_seconds":True,"isolation_provider":"wasmtime","deterministic":True}}
            def verify_attestation(self,attestation):return True
        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger,sandbox_adapter=BooleanLimitSandbox())
        result=evaluator.evaluate(owner_token=self.token,evaluation_id="eval-bool",candidate_id="candidate-1")
        self.assertEqual(result["state"],"UNVERIFIED")

    def test_unattested_preflight_refuses_to_execute_candidate(self):
        sandbox=UnattestedSandbox()
        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger,sandbox_adapter=sandbox)
        self.assertFalse(evaluator.status()["execution_enabled"])
        with self.assertRaises(EvaluationSandboxUnavailable):
            evaluator.evaluate(owner_token=self.token,evaluation_id="eval-2",candidate_id="candidate-1")
        self.assertEqual(sandbox.run_calls,0)

    def test_valid_preflight_but_unattested_run_result_remains_unverified(self):
        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger,sandbox_adapter=VerifiedPreflightUnverifiedRun())
        self.assertTrue(evaluator.status()["execution_enabled"])
        result=evaluator.evaluate(owner_token=self.token,evaluation_id="eval-3",candidate_id="candidate-1")
        self.assertEqual(result["state"],"UNVERIFIED")
        self.assertFalse(result["promotion_allowed"])
        self.assertFalse(result["runtime_activation_performed"])


if __name__ == "__main__":
    unittest.main()
