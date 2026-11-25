import base64
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from wi.model_probes import LocalOllamaProbe, OpenRouterPublicCatalogProbe, ProbeUnavailable, ModelEvidenceArchive
from wi.ledger import EventLedger

class FakeResponse:
    def __init__(self, value, url):
        self.raw = json.dumps(value).encode()
        self.url = url
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def geturl(self): return self.url
    def read(self, size=-1): return self.raw[:size]

class FakeOpener:
    def __init__(self, responses): self.responses = list(responses); self.urls = []
    def open(self, request, timeout):
        self.urls.append((request.full_url, request.get_method(), timeout))
        url, payload = self.responses.pop(0)
        return FakeResponse(payload, url)

class ModelProbeTests(unittest.TestCase):
    def test_openrouter_probe_lists_public_zero_price_candidates_without_claiming_quota(self):
        endpoint = OpenRouterPublicCatalogProbe.ENDPOINT
        payload = {"data": [{"id": "vendor/free-model:free", "pricing": {"prompt": "0", "completion": "0"}},
                           {"id": "vendor/paid-model", "pricing": {"prompt": "0.1", "completion": "0.2"}}]}
        fake = FakeOpener([(endpoint, payload)])
        with patch("wi.model_probes.build_opener", return_value=fake):
            result = OpenRouterPublicCatalogProbe().probe()
        self.assertEqual(result["public_zero_price_candidates"], ["vendor/free-model:free"])
        self.assertFalse(result["account_quota_verified"])
        self.assertFalse(result["candidate_enablement_allowed"])
        self.assertEqual(fake.urls[0][1], "GET")

    def test_local_ollama_probe_is_loopback_only_and_never_generates(self):
        base = LocalOllamaProbe.BASE_URL
        fake = FakeOpener([(base + "/api/tags", {"models": [{"name": "model-a:latest"}]}),
                           (base + "/api/version", {"version": "0.1.0"})])
        with patch("wi.model_probes.build_opener", return_value=fake):
            result = LocalOllamaProbe().probe()
        self.assertEqual(result["installed_models"], ["model-a:latest"])
        self.assertFalse(result["model_generation_invoked"])
        self.assertTrue(all(url.startswith(base + "/") for url, _, _ in fake.urls))

    def test_redirect_is_rejected(self):
        endpoint = OpenRouterPublicCatalogProbe.ENDPOINT
        fake = FakeOpener([(endpoint + "/redirected", {"data": []})])
        with patch("wi.model_probes.build_opener", return_value=fake):
            with self.assertRaises(ProbeUnavailable):
                OpenRouterPublicCatalogProbe().probe()

    def test_owner_probe_snapshot_is_archived_content_addressed_and_audited(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / 'wi.sqlite3'
            ledger = EventLedger(database)
            archive = ModelEvidenceArchive(database, ledger, owner_id='FGT')
            raw = b'{"data":[]}'
            digest = hashlib.sha256(raw).hexdigest()
            result = {'source':'https://openrouter.ai/api/v1/models',
                      'observed_at':'2026-11-25T00:00:00+00:00',
                      'snapshot_sha256':digest,
                      'snapshot_content_b64':base64.b64encode(raw).decode('ascii')}
            recorded = archive.record_probe(owner_id='FGT',
                probe_name='openrouter_public_catalog', result=result)
            replay = archive.record_probe(owner_id='FGT',
                probe_name='openrouter_public_catalog', result=result)
            self.assertEqual(recorded['evidence_id'], replay['evidence_id'])
            self.assertTrue(replay['idempotent'])
            self.assertEqual(archive.list_evidence(owner_id='FGT')[0]['snapshot_sha256'], digest)
            retrieved = archive.get_snapshot(owner_id='FGT', evidence_id=recorded['evidence_id'])
            self.assertEqual(base64.b64decode(retrieved['snapshot_content_b64']), raw)
            with sqlite3.connect(database) as db:
                events = db.execute("SELECT event_type FROM ledger_events WHERE event_type LIKE 'model.probe_snapshot_%'").fetchall()
            self.assertEqual({row[0] for row in events},
                {'model.probe_snapshot_archived', 'model.probe_snapshot_read'})

    def test_model_evidence_archive_rejects_wrong_owner_and_digest_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / 'wi.sqlite3'
            archive = ModelEvidenceArchive(database, EventLedger(database), owner_id='FGT')
            result = {'source':'https://openrouter.ai/api/v1/models',
                      'observed_at':'2026-11-25T00:00:00+00:00',
                      'snapshot_sha256':'0'*64,
                      'snapshot_content_b64':base64.b64encode(b'not-matching').decode('ascii')}
            with self.assertRaises(PermissionError):
                archive.record_probe(owner_id='intruder',probe_name='openrouter_public_catalog',result=result)
            with self.assertRaises(ValueError):
                archive.record_probe(owner_id='FGT',probe_name='openrouter_public_catalog',result=result)
    def test_probe_timeout_is_bounded(self):
        with self.assertRaises(ValueError):
            OpenRouterPublicCatalogProbe(timeout_seconds=99)

if __name__ == "__main__":
    unittest.main()