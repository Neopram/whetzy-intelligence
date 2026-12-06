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
from wi.owner_auth import OwnerSessionAuthority

class TestCipher:
    def encrypt(self, value):
        return bytes(byte ^ 0x35 for byte in value)
    def decrypt(self, value):
        return bytes(byte ^ 0x35 for byte in value)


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
            with sqlite3.connect(database) as db:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("UPDATE model_probe_evidence SET source='tampered'")
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("DELETE FROM model_probe_evidence")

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
            oversized = result | {"snapshot_content_b64": "A" * 699053}
            with self.assertRaisesRegex(ValueError, "encoded size"):
                archive.record_probe(owner_id="FGT",
                    probe_name="openrouter_public_catalog", result=oversized)

    def test_owner_policy_evidence_is_encrypted_immutable_and_verifiable(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "wi.sqlite3"
            archive = ModelEvidenceArchive(database, EventLedger(database),
                owner_id="FGT", encryption_provider=TestCipher())
            raw = b"redacted model provider terms snapshot"
            result = archive.record_policy_evidence(owner_id="FGT",
                evidence_type="terms", source_ref="https://provider.example/terms",
                observed_at="2026-11-25T00:00:00+00:00",
                snapshot_content_b64=base64.b64encode(raw).decode("ascii"),
                metadata={"redacted": True})
            replay = archive.record_policy_evidence(owner_id="FGT",
                evidence_type="terms", source_ref="https://provider.example/terms",
                observed_at="2026-11-25T00:00:00+00:00",
                snapshot_content_b64=base64.b64encode(raw).decode("ascii"),
                metadata={"redacted": True})
            self.assertEqual(replay["evidence_id"], result["evidence_id"])
            self.assertTrue(replay["idempotent"])
            self.assertTrue(archive.verify_reference(
                reference=result["evidence_ref"], digest=result["snapshot_sha256"]))
            self.assertTrue(archive.verify_reference(
                reference="https://provider.example/terms", digest=result["snapshot_sha256"]))
            retrieved = archive.get_policy_evidence(owner_id="FGT",
                evidence_id=result["evidence_id"])
            self.assertEqual(base64.b64decode(retrieved["snapshot_content_b64"]), raw)
            with sqlite3.connect(database) as db:
                stored = db.execute("SELECT snapshot_bytes FROM model_policy_evidence").fetchone()[0]
                events = db.execute("SELECT event_type FROM ledger_events WHERE event_type LIKE 'model.policy_evidence_%'").fetchall()
            self.assertNotEqual(bytes(stored), raw)
            self.assertEqual({row[0] for row in events},
                {"model.policy_evidence_archived", "model.policy_evidence_read"})
            with sqlite3.connect(database) as db:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("UPDATE model_policy_evidence SET source_ref='tampered'")
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("DELETE FROM model_policy_evidence")

    def test_policy_evidence_requires_owner_encryption_and_valid_source(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "wi.sqlite3"
            archive = ModelEvidenceArchive(database, EventLedger(database), owner_id="FGT")
            encoded = base64.b64encode(b"evidence").decode("ascii")
            args = {"evidence_type":"terms","source_ref":"https://provider.example/terms",
                "observed_at":"2026-11-25T00:00:00+00:00","snapshot_content_b64":encoded}
            with self.assertRaises(PermissionError):
                archive.record_policy_evidence(owner_id="agent", **args)
            with self.assertRaises(ProbeUnavailable):
                archive.record_policy_evidence(owner_id="FGT", **args)
            encrypted = ModelEvidenceArchive(database, EventLedger(database), owner_id="FGT",
                encryption_provider=TestCipher())
            with self.assertRaises(ValueError):
                encrypted.record_policy_evidence(owner_id="FGT", **(args | {"source_ref":"http://insecure.example"}))
            with self.assertRaises(ValueError):
                encrypted.record_policy_evidence(owner_id="FGT", **(args | {
                    "snapshot_content_b64": "A" * 699053
                }))

            class EncryptOnly:
                def encrypt(self, value):
                    return b"ciphertext"
            one_way = ModelEvidenceArchive(database, EventLedger(database), owner_id="FGT",
                encryption_provider=EncryptOnly())
            with self.assertRaises(ProbeUnavailable):
                one_way.record_policy_evidence(owner_id="FGT", **args)

    def test_archive_http_paths_can_fence_revoked_owner_sessions_in_transaction(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "wi.sqlite3"
            ledger = EventLedger(database)
            archive = ModelEvidenceArchive(database, ledger, owner_id="FGT")
            authority = OwnerSessionAuthority(
                b"model-evidence-owner-session-secret-32bytes", database,
                owner_id="FGT", ttl_seconds=300)
            token = authority.issue()
            authority.revoke(token)
            raw = b'{"data":[]}'
            digest = hashlib.sha256(raw).hexdigest()
            result = {
                "source": OpenRouterPublicCatalogProbe.ENDPOINT,
                "observed_at": "2026-11-25T00:00:00+00:00",
                "snapshot_sha256": digest,
                "snapshot_content_b64": base64.b64encode(raw).decode("ascii"),
            }
            with self.assertRaises(PermissionError):
                archive.record_probe(owner_id="FGT", probe_name="openrouter_public_catalog",
                    result=result, owner_sessions=authority, owner_session=token)
            with self.assertRaises(PermissionError):
                archive.list_evidence(owner_id="FGT",
                    owner_sessions=authority, owner_session=token)
            self.assertEqual(archive.list_evidence(owner_id="FGT"), [])

            other_database = Path(temp) / "other.sqlite3"
            other_authority = OwnerSessionAuthority(
                b"other-model-evidence-owner-session-secret-32", other_database,
                owner_id="FGT", ttl_seconds=300)
            other_token = other_authority.issue()
            with self.assertRaises(ValueError):
                archive.list_evidence(owner_id="FGT",
                    owner_sessions=other_authority, owner_session=other_token)

    def test_all_six_archive_operations_reject_revoked_owner_sessions(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "wi.sqlite3"
            archive = ModelEvidenceArchive(database, EventLedger(database), owner_id="FGT",
                encryption_provider=TestCipher())
            probe_raw = b'{"data":[]}'
            probe_digest = hashlib.sha256(probe_raw).hexdigest()
            probe = {
                "source": OpenRouterPublicCatalogProbe.ENDPOINT,
                "observed_at": "2026-11-25T00:00:00+00:00",
                "snapshot_sha256": probe_digest,
                "snapshot_content_b64": base64.b64encode(probe_raw).decode("ascii"),
            }
            probe_record = archive.record_probe(owner_id="FGT",
                probe_name="openrouter_public_catalog", result=probe)
            policy_raw = b"terms"
            policy_digest = hashlib.sha256(policy_raw).hexdigest()
            policy = {
                "owner_id": "FGT", "evidence_type": "terms",
                "source_ref": "https://provider.example/terms",
                "observed_at": "2026-11-25T00:00:00+00:00",
                "snapshot_content_b64": base64.b64encode(policy_raw).decode("ascii"),
                "metadata": {"redacted": True},
            }
            policy_record = archive.record_policy_evidence(**policy)
            authority = OwnerSessionAuthority(
                b"model-evidence-all-operations-secret-32bytes",
                database, owner_id="FGT", ttl_seconds=300)
            token = authority.issue()
            authority.revoke(token)
            operations = [
                lambda: archive.record_probe(owner_id="FGT",
                    probe_name="openrouter_public_catalog", result=probe,
                    owner_sessions=authority, owner_session=token),
                lambda: archive.list_evidence(owner_id="FGT",
                    owner_sessions=authority, owner_session=token),
                lambda: archive.get_snapshot(owner_id="FGT",
                    evidence_id=probe_record["evidence_id"],
                    owner_sessions=authority, owner_session=token),
                lambda: archive.record_policy_evidence(**policy,
                    owner_sessions=authority, owner_session=token),
                lambda: archive.list_policy_evidence(owner_id="FGT",
                    owner_sessions=authority, owner_session=token),
                lambda: archive.get_policy_evidence(owner_id="FGT",
                    evidence_id=policy_record["evidence_id"],
                    owner_sessions=authority, owner_session=token),
            ]
            for operation in operations:
                with self.assertRaises(PermissionError):
                    operation()

    def test_probe_archive_metadata_is_allowlisted_and_bounded(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "wi.sqlite3"
            archive = ModelEvidenceArchive(database, EventLedger(database), owner_id="FGT")
            raw = b'{"data":[]}'
            digest = hashlib.sha256(raw).hexdigest()
            result = {
                "source": OpenRouterPublicCatalogProbe.ENDPOINT,
                "observed_at": "2026-11-25T00:00:00+00:00",
                "snapshot_sha256": digest,
                "snapshot_content_b64": base64.b64encode(raw).decode("ascii"),
                "provider": "OpenRouter",
                "public_catalog_entries": 12,
                "public_zero_price_candidates": ["model-a:free"],
                "access_token": "must-not-be-persisted",
                "arbitrary_nested_data": {"credential": "must-not-be-persisted"},
            }
            recorded = archive.record_probe(owner_id="FGT",
                probe_name="openrouter_public_catalog", result=result)
            inventory = archive.list_evidence(owner_id="FGT")
            self.assertEqual(inventory[0]["evidence_id"], recorded["evidence_id"])
            self.assertEqual(inventory[0]["metadata"], {
                "provider": "OpenRouter",
                "public_catalog_entries": 12,
                "public_zero_price_candidates": ["model-a:free"],
            })
            detail = archive.get_snapshot(owner_id="FGT", evidence_id=recorded["evidence_id"])
            self.assertEqual(detail["metadata"], inventory[0]["metadata"])

    def test_policy_evidence_rejects_credential_metadata_and_unbounded_trees(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "wi.sqlite3"
            archive = ModelEvidenceArchive(database, EventLedger(database),
                owner_id="FGT", encryption_provider=TestCipher())
            args = {
                "owner_id": "FGT",
                "evidence_type": "terms",
                "source_ref": "https://provider.example/terms",
                "observed_at": "2026-11-25T00:00:00+00:00",
                "snapshot_content_b64": base64.b64encode(b"terms").decode("ascii"),
            }
            with self.assertRaisesRegex(ValueError, "unsafe field"):
                archive.record_policy_evidence(**args,
                    metadata={"review": {"access_token": "must-not-persist"}})
            with self.assertRaisesRegex(ValueError, "structural limits"):
                archive.record_policy_evidence(**args,
                    metadata={"a": {"b": {"c": {"d": {"e": "too-deep"}}}}})
            with self.assertRaises(ValueError):
                archive.record_policy_evidence(**(args | {
                    "source_ref": "https://provider.example/terms?access_token=secret"
                }))

    def test_policy_evidence_listing_fails_closed_on_tampered_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "wi.sqlite3"
            archive = ModelEvidenceArchive(database, EventLedger(database),
                owner_id="FGT", encryption_provider=TestCipher())
            recorded = archive.record_policy_evidence(owner_id="FGT",
                evidence_type="terms", source_ref="https://provider.example/terms",
                observed_at="2026-11-25T00:00:00+00:00",
                snapshot_content_b64=base64.b64encode(b"terms").decode("ascii"),
                metadata={"redacted": True})
            with sqlite3.connect(database) as db:
                db.execute("DROP TRIGGER prevent_model_policy_evidence_update")
                db.execute("UPDATE model_policy_evidence SET metadata_json=? WHERE evidence_id=?",
                    (json.dumps({"access_token": "tampered"}), recorded["evidence_id"]))
            with self.assertRaises(ProbeUnavailable):
                archive.list_policy_evidence(owner_id="FGT", evidence_type="terms")

    def test_probe_timeout_is_bounded(self):
        with self.assertRaises(ValueError):
            OpenRouterPublicCatalogProbe(timeout_seconds=99)

    def test_policy_evidence_inventory_is_owner_only_and_metadata_only(self):
        with tempfile.TemporaryDirectory() as temp:
            database=Path(temp)/"wi.sqlite3"
            ledger=EventLedger(database)
            class Cipher:
                def encrypt(self, value): return bytes(byte ^ 0x4A for byte in value)
                def decrypt(self, value): return bytes(byte ^ 0x4A for byte in value)
            archive=ModelEvidenceArchive(database,ledger,owner_id="FGT",encryption_provider=Cipher())
            raw=b"provider terms snapshot"
            recorded=archive.record_policy_evidence(owner_id="FGT",
                evidence_type="terms", source_ref="https://provider.example/terms",
                observed_at="2026-11-25T00:00:00+00:00",
                snapshot_content_b64=base64.b64encode(raw).decode("ascii"))
            rows=archive.list_policy_evidence(owner_id="FGT", evidence_type="terms")
            self.assertEqual(rows[0]["evidence_id"], recorded["evidence_id"])
            self.assertEqual(rows[0]["snapshot_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertNotIn("snapshot_content_b64", rows[0])
            self.assertNotIn("metadata_json", rows[0])
            with self.assertRaises(PermissionError):
                archive.list_policy_evidence(owner_id="not-owner")


if __name__ == "__main__":
    unittest.main()