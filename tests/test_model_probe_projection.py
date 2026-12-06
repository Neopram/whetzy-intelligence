import unittest

from wi.mission_control import project_model_probe_archive, project_model_probe_result


class ModelProbeProjectionTests(unittest.TestCase):
    def test_openrouter_probe_response_is_allowlisted(self):
        digest = "a" * 64
        projected = project_model_probe_result("openrouter_public_catalog", {
            "provider": "OpenRouter",
            "source": "https://openrouter.ai/api/v1/models",
            "evidence_ref": "sha256:" + digest,
            "snapshot_sha256": digest,
            "observed_at": "2026-12-06T00:00:00Z",
            "snapshot_content_b64": "must-not-be-exposed",
            "public_catalog_entries": 12,
            "public_zero_price_candidates": ["model-a:free", "model-b:free"],
            "candidate_enablement_allowed": False,
            "account_quota_verified": False,
            "access_token": "must-not-leak",
            "environment": {"SECRET": "must-not-leak"},
        })
        self.assertEqual(projected["provider"], "OpenRouter")
        self.assertEqual(projected["public_catalog_entries"], 12)
        self.assertNotIn("snapshot_content_b64", projected)
        self.assertNotIn("access_token", projected)
        self.assertNotIn("environment", projected)

    def test_ollama_probe_response_is_allowlisted_and_bounded(self):
        digest = "b" * 64
        projected = project_model_probe_result("ollama_local", {
            "provider": "Ollama Local",
            "source": "http://127.0.0.1:11434/api/tags + /api/version",
            "evidence_ref": "sha256:" + digest,
            "snapshot_sha256": digest,
            "observed_at": "2026-12-06T00:00:00Z",
            "version": "0.1.0",
            "installed_models": ["model-%s" % index for index in range(40)],
            "local_host_verified": True,
            "model_generation_invoked": False,
            "api_key": "must-not-leak",
        })
        self.assertEqual(len(projected["installed_models"]), 32)
        self.assertTrue(projected["local_host_verified"])
        self.assertNotIn("api_key", projected)

    def test_probe_provenance_and_archive_receipt_are_verified(self):
        digest = "c" * 64
        with self.assertRaises(ValueError):
            project_model_probe_result("openrouter_public_catalog", {
                "provider": "OpenRouter",
                "source": "https://attacker.example/catalog",
                "evidence_ref": "sha256:" + digest,
                "snapshot_sha256": digest,
                "observed_at": "now",
            })
        with self.assertRaises(ValueError):
            project_model_probe_archive({
                "evidence_id": "evidence-1",
                "snapshot_sha256": "d" * 64,
                "evidence_ref": "sha256:" + "d" * 64,
                "idempotent": False,
            }, digest=digest)
        receipt = project_model_probe_archive({
            "evidence_id": "evidence-1",
            "snapshot_sha256": digest,
            "evidence_ref": "sha256:" + digest,
            "idempotent": True,
            "access_token": "must-not-leak",
        }, digest=digest)
        self.assertNotIn("access_token", receipt)
        self.assertTrue(receipt["idempotent"])


if __name__ == "__main__":
    unittest.main()
