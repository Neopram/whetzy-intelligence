import tempfile
import unittest
from pathlib import Path

import sqlite3
import hashlib
import json

from wi.evolution_evaluator import EvaluationDenied, EvaluationSandboxUnavailable, EvolutionEvaluator
from wi.ledger import EventLedger, canonical_json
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


    def test_owner_authority_must_share_the_evaluator_canonical_database(self):
        other_database=Path(self.tmp.name)/"other-owner.db"
        other_owner=OwnerSessionAuthority(b"x"*32,other_database,owner_id="FGT")
        with self.assertRaisesRegex(ValueError,"share one canonical database"):
            EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
                owner_sessions=other_owner,ledger=self.ledger)

    def test_evaluation_revalidates_owner_inside_persistence_transaction(self):
        observed=[]
        original=self.owner.verify
        def verify(token,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(token,_connection=_connection)
        self.owner.verify=verify
        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger,sandbox_adapter=VerifiedPreflightUnverifiedRun())
        evaluator.evaluate(owner_token=self.token,evaluation_id="eval-tx",candidate_id="candidate-1")
        self.assertEqual(observed,[False,True])

    def test_revocation_during_sandbox_run_prevents_persisted_evaluation_and_ledger_event(self):
        owner=self.owner
        token=self.token
        class RevokingSandbox(VerifiedPreflightUnverifiedRun):
            def run_candidate(self,**kwargs):
                owner.revoke(token)
                return super().run_candidate(**kwargs)
        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger,sandbox_adapter=RevokingSandbox())
        with self.assertRaises(EvaluationDenied):
            evaluator.evaluate(owner_token=self.token,evaluation_id="eval-revoked",candidate_id="candidate-1")
        with sqlite3.connect(self.database) as db:
            evaluations=db.execute("SELECT COUNT(*) FROM evolution_evaluations").fetchone()[0]
            events=db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='evolution.candidate.evaluated'").fetchone()[0]
        self.assertEqual(evaluations,0)
        self.assertEqual(events,0)

    def test_evaluation_history_verifies_owner_inside_read_transaction(self):
        observed=[]
        original=self.owner.verify
        def verify(token,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(token,_connection=_connection)
        self.owner.verify=verify
        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger)
        self.assertEqual(evaluator.list(owner_token=self.token),[])
        self.assertEqual(observed,[True])


    def test_evaluation_digests_exclude_unapproved_adapter_attestation_fields(self):
        public_attestation={"network_access":False,"filesystem_scope":"temporary_scratch",
            "process_limit":1,"memory_limit_mb":256,"cpu_seconds":5,"wall_seconds":20,
            "isolation_provider":"wasmtime","deterministic":True}
        class SecretBearingVerifiedSandbox:
            def preflight(self,limits):
                return public_attestation|{"stage":"preflight","access_token":"AXIOM_SECRET_TOKEN",
                    "environment":{"SECRET":"AXIOM_SECRET_ENV"},"internal_object":{"private":True}}
            def run_candidate(self,**kwargs):
                return {"passed":True,"tests_run":3,"tests_failed":0,
                    "attestation":public_attestation|{"stage":"run","access_token":"AXIOM_SECRET_TOKEN",
                        "environment":{"SECRET":"AXIOM_SECRET_ENV"},"internal_object":{"private":True}},
                    "result_ref":"adapter-secret-bearing-freeform-value"}
            def verify_attestation(self,attestation):
                return attestation.get("stage") in {"preflight","run"}
        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger,sandbox_adapter=SecretBearingVerifiedSandbox())
        result=evaluator.evaluate(owner_token=self.token,evaluation_id="eval-public-digest",
            candidate_id="candidate-1")
        self.assertEqual(result["state"],"VERIFIED_PASS")
        expected_attestation_digest=hashlib.sha256(canonical_json(public_attestation).encode()).hexdigest()
        self.assertEqual(result["attestation_digest"],expected_attestation_digest)
        expected_result={"candidate_id":"candidate-1","suite_id":"skill-procedure-v1",
            "state":"VERIFIED_PASS","passed":True,"tests_run":3,"tests_failed":0,
            "attestation":public_attestation}
        self.assertEqual(result["result_digest"],
            hashlib.sha256(canonical_json(expected_result).encode()).hexdigest())
        serialized=json.dumps(result,sort_keys=True)
        for marker in ("AXIOM_SECRET_TOKEN","AXIOM_SECRET_ENV","adapter-secret-bearing-freeform-value"):
            self.assertNotIn(marker,serialized)

    def test_default_evaluator_fails_closed_without_sandbox_adapter(self):
        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger)
        self.assertFalse(evaluator.status()["execution_enabled"])
        with self.assertRaises(EvaluationSandboxUnavailable):
            evaluator.evaluate(owner_token=self.token,evaluation_id="eval-1",candidate_id="candidate-1")

    def test_boolean_resource_limit_values_are_not_accepted_as_integer_attestations(self):
        class BooleanLimitSandbox(VerifiedPreflightUnverifiedRun):
            def run_candidate(self,**kwargs):
                return {"passed":True,"tests_run":1,"tests_failed":0,
                    "attestation":{"network_access":False,"filesystem_scope":"temporary_scratch",
                        "process_limit":True,"memory_limit_mb":True,"cpu_seconds":True,
                        "wall_seconds":True,"isolation_provider":"wasmtime","deterministic":True,
                        "stage":"run"}}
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

    def test_status_projects_preflight_attestation_and_drops_unapproved_fields(self):
        class SecretBearingPreflight(VerifiedPreflightUnverifiedRun):
            def preflight(self,limits):
                result=super().preflight(limits)
                result["access_token"]="AXIOM_SENTINEL_TOKEN"
                result["environment"]={"SECRET":"AXIOM_SENTINEL_ENV"}
                result["internal_adapter_object"]={"private":True}
                return result

        evaluator=EvolutionEvaluator(self.database,candidate_registry=CandidateStub(),
            owner_sessions=self.owner,ledger=self.ledger,sandbox_adapter=SecretBearingPreflight())
        status=evaluator.status()
        self.assertTrue(status["execution_enabled"])
        self.assertEqual(status["preflight_attestation"],{
            "network_access":False,"filesystem_scope":"temporary_scratch","process_limit":1,
            "memory_limit_mb":256,"cpu_seconds":5,"wall_seconds":20,
            "isolation_provider":"wasmtime","deterministic":True})
        serialized=__import__("json").dumps(status,sort_keys=True)
        self.assertNotIn("AXIOM_SENTINEL_TOKEN",serialized)
        self.assertNotIn("AXIOM_SENTINEL_ENV",serialized)
        self.assertNotIn("internal_adapter_object",serialized)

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
