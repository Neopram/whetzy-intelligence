import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from wi.provider_readiness import provider_readiness, research_provider_readiness


NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
STAMP = "2026-11-29T11:00:00Z"
HASH = "a" * 64


def model_record(**overrides):
    record = {
        "provider": "Google Gemini",
        "model_id": "gemini-test",
        "enabled": False,
        "available": False,
        "price_per_million_tokens_eur": 0,
        "free_quota_remaining": 0,
        "terms_verified": False,
        "allowed_data_classes": ["PUBLIC"],
        "benchmark_version": "not_evaluated",
    }
    record.update(overrides)
    return record


def research_record(**overrides):
    record = {
        "provider": "Tavily Search",
        "credential_env": "WI_TAVILY_API_KEY",
        "status": "DISABLED_UNTIL_OWNER_SETUP",
        "free_credits_per_month": 1000,
        "free_quota_remaining": 0,
        "no_credit_card_required": True,
        "allowed_data_classes": ["PUBLIC"],
    }
    record.update(overrides)
    return record


class ProviderReadinessTests(unittest.TestCase):
    def _catalog(self, directory, name, payload):
        path = Path(directory) / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_reports_secret_presence_not_secret_value(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._catalog(td, "catalog.json", {"models": [model_record()]})
            result = provider_readiness(path, {"WI_GEMINI_API_KEY": "do-not-leak"}, now=NOW)
            self.assertTrue(result["providers"][0]["credential_configured"])
            self.assertNotIn("do-not-leak", str(result))
            self.assertEqual(result["status"], "CONFIGURATION_ONLY")
            self.assertFalse(result["network_probed"])
            self.assertFalse(result["providers"][0]["connectivity_verified"])
            self.assertFalse(result["providers"][0]["free_quota_verified"])

    def test_disabled_and_unverified_model_is_not_owner_review_ready(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._catalog(td, "catalog.json", {"models": [model_record()]})
            row = provider_readiness(path, {"WI_GEMINI_API_KEY": "secret"}, now=NOW)["providers"][0]
            self.assertFalse(row["eligible_for_owner_activation_review"])
            self.assertIn("catalog_entry_disabled", row["blockers"])
            self.assertIn("terms_evidence_missing_or_invalid", row["blockers"])
            self.assertIn("benchmark_not_evaluated", row["blockers"])

    def test_fully_evidenced_enabled_model_is_config_ready_not_connectivity_verified(self):
        record = model_record(
            enabled=True, available=True, terms_verified=True, terms_verified_at=STAMP,
            terms_evidence_ref="review:terms", terms_evidence_sha256=HASH,
            free_quota_remaining=100, quota_observed_at=STAMP,
            quota_evidence_ref="account:quota", quota_evidence_sha256=HASH,
            benchmark_version="wi-public-v1", benchmark_observed_at=STAMP,
            benchmark_evidence_ref="benchmark:run-1", benchmark_evidence_sha256=HASH,
        )
        with tempfile.TemporaryDirectory() as td:
            path = self._catalog(td, "catalog.json", {"selection_policy": {"max_evidence_age_hours": 24}, "models": [record]})
            row = provider_readiness(path, {"WI_GEMINI_API_KEY": "secret"}, now=NOW)["providers"][0]
            self.assertTrue(row["eligible_for_owner_activation_review"])
            self.assertTrue(row["free_quota_verified"])
            self.assertFalse(row["connectivity_verified"])
            self.assertEqual("ENABLED", row["activation"])
            self.assertFalse(provider_readiness(path, {"WI_GEMINI_API_KEY": "secret"}, now=NOW)["network_probed"])
            self.assertFalse(provider_readiness(path, {"WI_GEMINI_API_KEY": "secret"}, now=NOW)["network_probed"])

    def test_stale_evidence_is_blocked(self):
        record = model_record(
            enabled=True, available=True, terms_verified=True, terms_verified_at="2026-11-27T00:00:00Z",
            terms_evidence_ref="review:terms", terms_evidence_sha256=HASH,
            free_quota_remaining=100, quota_observed_at="2026-11-27T00:00:00Z",
            quota_evidence_ref="account:quota", quota_evidence_sha256=HASH,
            benchmark_version="wi-v1", benchmark_observed_at="2026-11-27T00:00:00Z",
            benchmark_evidence_ref="benchmark:run-1", benchmark_evidence_sha256=HASH,
        )
        with tempfile.TemporaryDirectory() as td:
            path = self._catalog(td, "catalog.json", {"selection_policy": {"max_evidence_age_hours": 24}, "models": [record]})
            row = provider_readiness(path, {"WI_GEMINI_API_KEY": "secret"}, now=NOW)["providers"][0]
            self.assertFalse(row["eligible_for_owner_activation_review"])
            self.assertIn("terms_evidence_stale_or_missing", row["blockers"])

    def test_local_ollama_requires_current_host_evidence_without_cloud_key(self):
        record = model_record(
            provider="Ollama Local", local_execution=True, enabled=True,
            local_host_verified_at=STAMP, local_host_evidence_ref="host:ollama",
            local_host_evidence_sha256=HASH, available=True, terms_verified=True,
            terms_verified_at=STAMP, terms_evidence_ref="terms:local",
            terms_evidence_sha256=HASH, free_quota_remaining=100,
            quota_observed_at=STAMP, quota_evidence_ref="quota:local",
            quota_evidence_sha256=HASH, benchmark_version="wi-local-v1",
            benchmark_observed_at=STAMP, benchmark_evidence_ref="benchmark:local",
            benchmark_evidence_sha256=HASH,
        )
        with tempfile.TemporaryDirectory() as td:
            path = self._catalog(td, "catalog.json", {"models": [record]})
            row = provider_readiness(path, {}, now=NOW)["providers"][0]
            self.assertTrue(row["eligible_for_owner_activation_review"])
            self.assertIsNone(row["credential_configured"])
            self.assertEqual("ENABLED", row["activation"])

    def test_research_provider_readiness_hides_key_values_and_blocks_unverified_setup(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._catalog(td, "research.json", {"providers": [research_record()]})
            result = research_provider_readiness(path, {"WI_TAVILY_API_KEY": "never-return-this"}, now=NOW)
            row = result["providers"][0]
            self.assertTrue(row["credential_configured"])
            self.assertFalse(row["eligible_for_owner_activation_review"])
            self.assertNotIn("never-return-this", str(result))
            self.assertIn("catalog_entry_disabled", row["blockers"])
            self.assertIn("terms_evidence_missing_or_invalid", row["blockers"])

    def test_research_provider_with_verified_setup_is_review_ready_not_connected(self):
        record = research_record(
            status="ENABLED", terms_verified=True, terms_verified_at=STAMP,
            terms_evidence_ref="terms:tavily", terms_evidence_sha256=HASH,
            free_quota_remaining=1000, quota_observed_at=STAMP,
            quota_evidence_ref="account:quota", quota_evidence_sha256=HASH,
        )
        with tempfile.TemporaryDirectory() as td:
            path = self._catalog(td, "research.json", {"providers": [record]})
            result = research_provider_readiness(path, {"WI_TAVILY_API_KEY": "secret"}, now=NOW)
            self.assertTrue(result["providers"][0]["eligible_for_owner_activation_review"])
            self.assertEqual(1, result["eligible_providers_for_owner_review"])
            self.assertFalse(result["providers"][0]["connectivity_verified"])
            self.assertFalse(result["network_probed"])


if __name__ == "__main__":
    unittest.main()
