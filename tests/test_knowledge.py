"""Knowledge registry, evidence provenance and review-gate tests."""
import hashlib
import tempfile
import unittest
from pathlib import Path

from wi.knowledge import KnowledgeStore
from wi.ledger import EventLedger


class KnowledgeStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.store = KnowledgeStore(self.db, self.ledger, owner_id="owner")

    def tearDown(self):
        self.temp.cleanup()

    def register_enabled_source(self, license_status="open_license"):
        self.store.register_source(source_id="source-one", url="https://docs.example.org",
            publisher="Example Docs", license_status=license_status, purpose="Test research",
            department="knowledge-source", actor_id="owner")
        if license_status not in {"unknown", "permission_required"}:
            self.store.enable_source(source_id="source-one", rights_evidence_ref="rights:approved",
                                     actor_id="owner")

    def ingest(self, text="A verified public document."):
        return self.store.ingest_document(source_id="source-one",
            requested_url="https://docs.example.org/report", canonical_url="https://docs.example.org/report",
            title="Research report", publisher="Example Docs", content=text, content_type="text/plain",
            actor_id="connector", expected_sha256=hashlib.sha256(text.encode()).hexdigest())

    def test_source_requires_owner_and_starts_disabled(self):
        with self.assertRaises(PermissionError):
            self.store.register_source(source_id="source-one", url="https://docs.example.org",
                publisher="Example", license_status="open_license", purpose="Research",
                department="core", actor_id="agent")
        source = self.store.register_source(source_id="source-one", url="https://docs.example.org",
            publisher="Example", license_status="open_license", purpose="Research",
            department="core", actor_id="owner")
        self.assertFalse(source.enabled)

    def test_unknown_rights_cannot_be_enabled_or_reviewed(self):
        self.register_enabled_source("unknown")
        with self.assertRaises(PermissionError):
            self.store.enable_source(source_id="source-one", rights_evidence_ref="x", actor_id="owner")

    def test_ingestion_is_quarantined_and_hash_checked(self):
        self.register_enabled_source()
        with self.assertRaises(ValueError):
            self.store.ingest_document(source_id="source-one", requested_url="https://docs.example.org/x",
                canonical_url="https://docs.example.org/x", title="x", publisher="Example",
                content="safe", content_type="text/plain", actor_id="connector", expected_sha256="0"*64)
        doc = self.ingest()
        self.assertEqual(doc["review_status"], "QUARANTINED")
        self.assertEqual(len(doc["sha256"]), 64)
        with self.assertRaises(PermissionError):
            self.store.attach_evidence(claim_id="c1", document_id=doc["document_id"],
                relation="SUPPORTS", excerpt="x", locator="p1", actor_id="researcher")

    def test_claim_needs_reviewed_sources_and_independent_evidence(self):
        self.register_enabled_source()
        doc = self.ingest()
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="License and provenance checked", evidence_refs=["rights:approved"],
            reviewer_id="auditor", actor_id="owner")
        self.store.create_claim(claim_id="c1", normalized_claim="The report states X",
            claim_type="FACTUAL", scope="Example domain", time_window="2026",
            created_by="researcher")
        self.store.attach_evidence(claim_id="c1", document_id=doc["document_id"],
            relation="SUPPORTS", excerpt="A verified public document.", locator="paragraph 1",
            actor_id="researcher")
        with self.assertRaises(PermissionError):
            self.store.assess_claim(claim_id="c1", status="SUPPORTED",
                confidence_rationale="Supported", assessment_reason="review",
                next_review_at=None, reviewer_id="researcher", actor_id="owner")
        result = self.store.assess_claim(claim_id="c1", status="SUPPORTED",
            confidence_rationale="One reviewed primary source; limited corroboration",
            assessment_reason="Independent review", next_review_at="2027-01-01",
            reviewer_id="auditor", actor_id="owner")
        self.assertEqual(result["status"], "SUPPORTED")
        self.assertEqual(len(result["evidence"]), 1)

    def test_contested_claim_requires_both_directions(self):
        self.register_enabled_source()
        doc = self.ingest()
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="reviewed", evidence_refs=["review:1"], reviewer_id="auditor", actor_id="owner")
        self.store.create_claim(claim_id="c2", normalized_claim="Claim Y", claim_type="CAUSAL",
            scope="test", time_window="2025-2026", created_by="analyst")
        self.store.attach_evidence(claim_id="c2", document_id=doc["document_id"],
            relation="SUPPORTS", excerpt="support", locator="p1", actor_id="analyst")
        with self.assertRaises(ValueError):
            self.store.assess_claim(claim_id="c2", status="CONTESTED",
                confidence_rationale="mixed", assessment_reason="review", next_review_at=None,
                reviewer_id="auditor", actor_id="owner")

    def test_document_url_must_match_exact_registered_host(self):
        self.register_enabled_source()
        with self.assertRaises(PermissionError):
            self.store.ingest_document(source_id="source-one", requested_url="https://evil.example/x",
                canonical_url="https://evil.example/x", title="x", publisher="Example",
                content="text", content_type="text/plain", actor_id="connector")

    def test_perspective_requires_reviewed_citations_and_is_publisher_scoped(self):
        self.register_enabled_source()
        doc = self.ingest()
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="reviewed", evidence_refs=["review:1"], reviewer_id="auditor", actor_id="owner")
        perspective = self.store.record_source_perspective(publisher_key="example-news",
            publisher="Example News", label="independently_documented",
            description="Editorial positioning documented by cited public records.",
            evidence_refs=[doc["document_id"]], reviewer_id="auditor", actor_id="owner")
        self.assertEqual(perspective["scope"], "publisher_or_outlet_only")


    def test_reviewed_content_bytes_are_not_available_before_review(self):
        self.register_enabled_source()
        doc = self.ingest("stored source bytes")
        with self.assertRaises(PermissionError):
            self.store.get_reviewed_document_bytes(doc["document_id"])
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="rights and source checked", evidence_refs=["rights:1"],
            reviewer_id="auditor", actor_id="owner")
        summary, content = self.store.get_reviewed_document_bytes(doc["document_id"])
        self.assertEqual(content, b"stored source bytes")
        self.assertEqual(summary["review_status"], "REVIEWED")

    def test_insufficient_evidence_can_be_recorded_without_sources(self):
        self.store.create_claim(claim_id="c-empty", normalized_claim="No reliable evidence found",
            claim_type="FACTUAL", scope="test", time_window="current", created_by="researcher")
        result = self.store.assess_claim(claim_id="c-empty", status="INSUFFICIENT_EVIDENCE",
            confidence_rationale="No reviewed evidence is currently available",
            assessment_reason="Research did not locate qualifying evidence",
            next_review_at=None, reviewer_id="auditor", actor_id="owner")
        self.assertEqual(result["status"], "INSUFFICIENT_EVIDENCE")

    def test_ledger_records_quarantine_and_review_events(self):
        self.register_enabled_source()
        doc = self.ingest()
        self.store.review_document(document_id=doc["document_id"], decision="REJECT",
            reason="Not relevant", evidence_refs=["review:1"], reviewer_id="auditor", actor_id="owner")
        events = self.ledger.list_events(limit=100)
        self.assertTrue(any(e.event_type == "knowledge.document.quarantined" for e in events))
        self.assertTrue(any(e.event_type == "knowledge.document.reviewed" for e in events))


if __name__ == "__main__":
    unittest.main()
