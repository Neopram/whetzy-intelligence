"""Tests for zero-cost, privacy-aware model selection."""
import json
import tempfile
import unittest
from pathlib import Path

from wi.model_gateway import ModelGateway, NoEligibleModel


class ModelGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "models.json"
        self.catalog = {
            "schema_version": "1.0.0",
            "selection_policy": {"require_terms_verified": True, "no_paid_fallback": True},
            "models": [
                {"provider": "free-provider", "model_id": "best-free", "enabled": True,
                 "available": True, "price_per_million_tokens_eur": 0,
                 "free_quota_remaining": 1000, "terms_verified": True, "context_window": 32000,
                 "allowed_data_classes": ["PUBLIC", "CORE"], "capabilities": ["tools", "reasoning"],
                 "benchmark_version": "bench:1",
                 "benchmarks": {"planning": {"quality": 0.7, "reliability": 1.0, "latency_score": 1.0}}},
                {"provider": "paid-provider", "model_id": "paid-best", "enabled": True,
                 "available": True, "price_per_million_tokens_eur": 2,
                 "free_quota_remaining": 1000, "terms_verified": True, "context_window": 64000,
                 "allowed_data_classes": ["PUBLIC", "CORE"], "capabilities": ["tools", "reasoning"],
                 "benchmark_version": "bench:1",
                 "benchmarks": {"planning": {"quality": 1, "reliability": 1, "latency_score": 1}}}
                {"provider": "quality-provider", "model_id": "quality-first", "enabled": True,
                 "available": True, "price_per_million_tokens_eur": 0,
                 "free_quota_remaining": 1000, "terms_verified": True, "context_window": 32000,
                 "allowed_data_classes": ["PUBLIC", "CORE"], "capabilities": ["tools", "reasoning"],
                 "benchmark_version": "bench:1",
                 "benchmarks": {"planning": {"quality": 1.0, "reliability": 0.55, "latency_score": 0.5}}}
            ]
        }
        self.path.write_text(json.dumps(self.catalog), encoding="utf-8")
        self.gateway = ModelGateway(self.path)

    def tearDown(self):
        self.temp.cleanup()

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
\n    def test_paid_or_unverified_models_are_never_fallback(self):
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
        self.catalog["models"][0]["terms_verified"] = False
        self.catalog["models"][0]["free_quota_remaining"] = 0
        self.path.write_text(json.dumps(self.catalog), encoding="utf-8")
        with self.assertRaises(NoEligibleModel):
            self.gateway.select(task_category="planning", required_context=1000,
                                data_class="PUBLIC")


if __name__ == "__main__":
    unittest.main()
