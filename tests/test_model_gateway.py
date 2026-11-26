"""Tests for zero-cost, privacy-aware model selection."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from wi.model_gateway import ModelGateway, NoEligibleModel


class ModelGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "models.json"
        self.now = datetime.now(timezone.utc).isoformat()
        self.catalog = {
            "schema_version": "1.0.0",
            "selection_policy": {"require_terms_verified": True, "no_paid_fallback": True},
            "models": [
                {"provider": "free-provider", "model_id": "best-free", "enabled": True,
                 "available": True, "price_per_million_tokens_eur": 0,
                 "free_quota_remaining": 1000, "terms_verified": True,
                 "terms_verified_at": self.now, "terms_evidence_ref": "https://evidence.example/terms", "terms_evidence_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                 "quota_observed_at": self.now, "quota_evidence_ref": "https://evidence.example/quota", "quota_evidence_sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
                 "free_daily_limit": 1000, "free_requests_per_minute": 20,
                 "eu_in_region_routing": True, "region_evidence_ref": "https://evidence.example/region", "region_evidence_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc", "region_verified_at": self.now,
                 "data_policy_based_routing": True,
                 "provider_data_review": "APPROVED", "benchmark_evidence_ref": "https://evidence.example/benchmark", "benchmark_evidence_sha256": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
                 "benchmark_observed_at": self.now, "observed_at": self.now, "context_window": 32000,
                 "allowed_data_classes": ["PUBLIC", "CORE"], "capabilities": ["tools", "reasoning"],
                 "benchmark_version": "bench:1",
                 "benchmarks": {"planning": {"quality": 0.7, "reliability": 1.0, "latency_score": 1.0}}},
                {"provider": "paid-provider", "model_id": "paid-best", "enabled": True,
                 "available": True, "price_per_million_tokens_eur": 2,
                 "free_quota_remaining": 1000, "terms_verified": True,
                 "terms_verified_at": self.now, "terms_evidence_ref": "https://evidence.example/terms", "terms_evidence_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                 "quota_observed_at": self.now, "quota_evidence_ref": "https://evidence.example/quota", "quota_evidence_sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
                 "free_daily_limit": 1000, "free_requests_per_minute": 20,
                 "eu_in_region_routing": True, "data_policy_based_routing": True,
                 "provider_data_review": "APPROVED", "benchmark_evidence_ref": "https://evidence.example/benchmark", "benchmark_evidence_sha256": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
                 "benchmark_observed_at": self.now, "observed_at": self.now, "context_window": 64000,
                 "allowed_data_classes": ["PUBLIC", "CORE"], "capabilities": ["tools", "reasoning"],
                 "benchmark_version": "bench:1",
                 "benchmarks": {"planning": {"quality": 1, "reliability": 1, "latency_score": 1}}},
                {"provider": "quality-provider", "model_id": "quality-first", "enabled": True,
                 "available": True, "price_per_million_tokens_eur": 0,
                 "free_quota_remaining": 1000, "terms_verified": True,
                 "terms_verified_at": self.now, "terms_evidence_ref": "https://evidence.example/quality-terms",
                 "terms_evidence_sha256": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
                 "quota_observed_at": self.now, "quota_evidence_ref": "https://evidence.example/quality-quota",
                 "quota_evidence_sha256": "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",
                 "free_daily_limit": 1000, "free_requests_per_minute": 20,
                 "observed_at": self.now, "eu_in_region_routing": True,
                 "region_evidence_ref": "https://evidence.example/quality-region",
                 "region_evidence_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
                 "region_verified_at": self.now, "data_policy_based_routing": True,
                 "provider_data_review": "APPROVED",
                 "benchmark_evidence_ref": "https://evidence.example/quality-benchmark",
                 "benchmark_evidence_sha256": "2222222222222222222222222222222222222222222222222222222222222222",
                 "benchmark_observed_at": self.now, "context_window": 32000,
                 "allowed_data_classes": ["PUBLIC", "CORE"], "capabilities": ["tools", "reasoning"],
                 "benchmark_version": "bench:1",
                 "benchmarks": {"planning": {"quality": 1.0, "reliability": 0.55, "latency_score": 0.5}}}
            ]
        }
        self.path.write_text(json.dumps(self.catalog), encoding="utf-8")
        self.gateway = ModelGateway(self.path)

    def tearDown(self):
        self.temp.cleanup()


    def test_runtime_evidence_verifier_requires_exact_archived_membership(self):
        rejecting = ModelGateway(self.path, evidence_verifier=lambda **kwargs: False)
        with self.assertRaises(NoEligibleModel):
            rejecting.select(task_category="planning", required_context=1000,
                data_class="CORE", required_capabilities={"tools"})
        accepted_refs = {
            ("https://evidence.example/terms", "a" * 64),
            ("https://evidence.example/quota", "b" * 64),
            ("https://evidence.example/region", "c" * 64),
            ("https://evidence.example/benchmark", "d" * 64),
            ("https://evidence.example/quality-terms", "e" * 64),
            ("https://evidence.example/quality-quota", "f" * 64),
            ("https://evidence.example/quality-region", "1" * 64),
            ("https://evidence.example/quality-benchmark", "2" * 64),
        }
        verifier = lambda reference, digest: (reference, digest) in accepted_refs
        verified = ModelGateway(self.path, evidence_verifier=verifier)
        choice = verified.select(task_category="planning", required_context=1000,
            data_class="CORE", required_capabilities={"tools"})
        self.assertEqual(choice.model_id, "best-free")

    def test_selects_best_eligible_free_model(self):
        choice = self.gateway.select(task_category="planning", required_context=16000,
                                     data_class="CORE", required_capabilities={"tools"},
                                     director_priority=True)
        self.assertEqual(choice.model_id, "quality-first")
        self.assertTrue(choice.free_tier_verified)


    def test_general_routing_balances_quality_reliability_and_latency(self):
        choice = self.gateway.select(task_category="planning", required_context=16000,
                                     data_class="CORE", required_capabilities={"tools"},
                                     director_priority=False)
        self.assertEqual(choice.model_id, "best-free")

    def test_paid_or_unverified_models_are_never_fallback(self):
        self.catalog["models"] = [self.catalog["models"][1]]
        self.path.write_text(json.dumps(self.catalog), encoding="utf-8")
        with self.assertRaises(NoEligibleModel):
            self.gateway.select(task_category="planning", required_context=1000,
                                data_class="CORE")

    def test_context_and_data_class_are_hard_constraints(self):
        with self.assertRaises(NoEligibleModel):
            self.gateway.select(task_category="planning", required_context=999999,
                                data_class="CORE")
        with self.assertRaises(NoEligibleModel):
            self.gateway.select(task_category="planning", required_context=1000,
                                data_class="SECRET")

    def test_terms_and_quota_must_be_verified(self):
        for model in (self.catalog["models"][0], self.catalog["models"][2]):
            model["terms_verified"] = False
            model["free_quota_remaining"] = 0
        self.path.write_text(json.dumps(self.catalog), encoding="utf-8")
        with self.assertRaises(NoEligibleModel):
            self.gateway.select(task_category="planning", required_context=1000,
                                data_class="PUBLIC")

    def test_stale_terms_evidence_is_rejected(self):
        for model in (self.catalog["models"][0], self.catalog["models"][2]):
            model["terms_verified_at"] = "2000-01-01T00:00:00Z"
        self.path.write_text(json.dumps(self.catalog), encoding="utf-8")
        with self.assertRaises(NoEligibleModel):
            self.gateway.select(task_category="planning", required_context=1000, data_class="CORE")

    def test_non_public_data_requires_approved_region_and_provider_review(self):
        for model in (self.catalog["models"][0], self.catalog["models"][2]):
            model["eu_in_region_routing"] = False
            model["provider_data_review"] = "PENDING"
        self.path.write_text(json.dumps(self.catalog), encoding="utf-8")
        with self.assertRaises(NoEligibleModel):
            self.gateway.select(task_category="planning", required_context=1000, data_class="CORE", required_region="EU")

    def test_evidence_must_have_https_reference_and_sha256_snapshot(self):
        for model in (self.catalog["models"][0], self.catalog["models"][2]):
            model["terms_evidence_sha256"] = "not-a-digest"
        self.path.write_text(json.dumps(self.catalog), encoding="utf-8")
        with self.assertRaises(NoEligibleModel):
            self.gateway.select(task_category="planning", required_context=1000, data_class="PUBLIC")
    def test_content_addressed_reference_must_match_its_digest(self):
        for model in (self.catalog['models'][0], self.catalog['models'][2]):
            model['terms_evidence_ref'] = 'sha256:' + ('a' * 64)
            model['terms_evidence_sha256'] = 'b' * 64
        self.path.write_text(json.dumps(self.catalog), encoding='utf-8')
        with self.assertRaises(NoEligibleModel):
            self.gateway.select(task_category='planning', required_context=1000, data_class='PUBLIC')
    def test_region_requirement_is_a_hard_constraint(self):
        choice = self.gateway.select(task_category="planning", required_context=1000, data_class="CORE", required_region="EU")
        self.assertEqual(choice.region, "EU")
        self.assertEqual(choice.terms_evidence_ref, "https://evidence.example/terms")
        self.assertEqual(choice.quota_evidence_ref, "https://evidence.example/quota")
        self.assertEqual(choice.benchmark_evidence_ref, "https://evidence.example/benchmark")

if __name__ == "__main__":
    unittest.main()
