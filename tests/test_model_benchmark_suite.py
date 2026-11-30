"""Structural safety tests for the WI model benchmark contract.

These tests do not invoke a provider or claim model-quality results.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SUITE_PATH = ROOT / "config" / "model_benchmark_suite.json"


class ModelBenchmarkSuiteContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))

    def test_suite_is_explicitly_protocol_only_and_not_executable(self):
        self.assertEqual("1.0.0", self.suite["schema_version"])
        self.assertEqual("PROTOCOL_ONLY_NOT_EXECUTED", self.suite["status"])
        self.assertFalse(self.suite["execution"]["enabled"])
        self.assertTrue(self.suite["execution"]["requires_owner_authorization"])
        self.assertTrue(self.suite["execution"]["no_paid_fallback"])
        self.assertTrue(
            self.suite["execution"]["no_automatic_retry_after_uncertain_provider_invocation"]
        )

    def test_every_candidate_is_discovery_only_and_unverified(self):
        candidates = self.suite["candidates"]
        self.assertGreaterEqual(len(candidates), 1)
        identities = [(item["lab"], item["model"]) for item in candidates]
        self.assertEqual(len(identities), len(set(identities)))
        for item in candidates:
            with self.subTest(candidate=item["model"]):
                self.assertEqual("DISCOVERY_ONLY", item["status"]) if item["lab"] != "Local" else self.assertEqual(
                    "BLOCKED_PENDING_HOST_BENCHMARK", item["status"]
                )
                self.assertFalse(item["provider_access_verified"])

    def test_initial_data_boundary_is_public_and_synthetic_only(self):
        policy = self.suite["data_policy"]
        self.assertEqual({"PUBLIC", "SYNTHETIC"}, set(policy["allowed_for_initial_benchmark"]))
        self.assertTrue(
            {"INTERNAL", "CONFIDENTIAL", "PERSONAL", "CUSTOMER",
             "WHETZY_SOURCE", "FINANCIAL_ACCOUNT"}.issubset(set(policy["blocked"]))
        )

    def test_workload_is_complete_and_reproducible_by_contract(self):
        workload = self.suite["workload"]
        ids = [item["id"] for item in workload]
        self.assertEqual(7, len(workload))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(35, sum(item["tasks"] for item in workload))
        self.assertEqual({3}, {item["repetitions"] for item in workload})

    def test_execution_is_staged_to_preserve_free_quota(self):
        plan = self.suite["execution_plan"]
        self.assertEqual(
            ["STATIC_GATE", "PILOT", "FULL_HELD_OUT", "OWNER_ACCEPTANCE"],
            [item["stage"] for item in plan],
        )
        self.assertEqual(0, plan[0]["provider_calls"])
        self.assertEqual(10, plan[1]["maximum_candidates"])
        self.assertEqual(7, plan[1]["categories"])
        self.assertEqual(3, plan[2]["maximum_finalists"])
        self.assertEqual(105, plan[2]["tasks_per_category"] * plan[2]["categories"] * plan[2]["repetitions_per_model"])
        self.assertEqual(0, self.suite["execution"]["max_paid_spend_eur"])
        self.assertTrue(self.suite["execution"]["stop_if_quota_insufficient"])

    def test_scoring_weights_and_promotion_gates_are_consistent(self):
        scoring = self.suite["scoring"]
        self.assertEqual(100, sum(item["weight"] for item in scoring["dimensions"]))
        self.assertEqual(0, scoring["scale"]["min"])
        self.assertEqual(5, scoring["scale"]["max"])
        promotion = self.suite["promotion"]
        self.assertEqual(3, promotion["pilot_min_runs"])
        self.assertEqual(80, promotion["role_qualified_min_weighted_score"])
        self.assertEqual(4, promotion["critical_dimension_min_score"])
        self.assertEqual(0, promotion["hard_gate_failures_allowed"])
        self.assertTrue(promotion["production_requires_separate_security_privacy_recovery_and_owner_acceptance"])


if __name__ == "__main__":
    unittest.main()
