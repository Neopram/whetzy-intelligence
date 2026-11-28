"""Tests for the evidence-led Knowledge Academy registry."""
import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.training import KnowledgeRegistry


class KnowledgeRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.db"
        self.registry = KnowledgeRegistry(self.db, EventLedger(self.db))

    def tearDown(self):
        self.temp.cleanup()

    def test_registry_and_ledger_must_share_database(self):
        with self.assertRaisesRegex(ValueError,"must share one database"):
            KnowledgeRegistry(self.db.with_name("other.db"),self.registry.ledger)

    def test_source_starts_quarantined_and_requires_license_terms_and_scan(self):
        source = self.registry.register_source(
            source_id="pdf:1", url="https://example.org/guide.pdf", title="Guide",
            publisher="Example", source_kind="pdf", compartment="CORE",
            sha256="a" * 64, license_status="VERIFIED")
        self.assertEqual(source["status"], "QUARANTINE")
        with self.assertRaises(PermissionError):
            self.registry.review_source(source_id="pdf:1", reviewer_id="themis",
                decision="APPROVE_INTERNAL_RETRIEVAL", license_evidence_ref="license:1",
                security_evidence_ref="scan:1", terms_reviewed=True, security_scanned=False)
        approved = self.registry.review_source(source_id="pdf:1", reviewer_id="themis",
            decision="APPROVE_INTERNAL_RETRIEVAL", license_evidence_ref="license:1",
            security_evidence_ref="scan:1", terms_reviewed=True, security_scanned=True)
        self.assertEqual(approved["status"], "APPROVED_INTERNAL")

    def test_source_registration_rolls_back_if_ledger_append_fails(self):
        original=self.registry.ledger.append_in_transaction
        def fail_append(*args,**kwargs):
            raise RuntimeError("injected ledger failure")
        self.registry.ledger.append_in_transaction=fail_append
        with self.assertRaisesRegex(RuntimeError,"injected ledger failure"):
            self.registry.register_source(source_id="pdf-atomic",url="https://example.org/a.pdf",
                title="Guide",publisher="Example",source_kind="pdf",compartment="CORE",
                sha256="b"*64)
        with self.assertRaises(KeyError):
            self.registry.get_source("pdf-atomic")
        self.registry.ledger.append_in_transaction=original

    def test_source_review_rolls_back_if_ledger_append_fails(self):
        self.registry.register_source(source_id="pdf-review-atomic",
            url="https://example.org/review.pdf",title="Review",publisher="Example",
            source_kind="pdf",compartment="CORE",sha256="c"*64,license_status="VERIFIED")
        original=self.registry.ledger.append_in_transaction
        def fail_append(*args,**kwargs):
            raise RuntimeError("injected ledger failure")
        self.registry.ledger.append_in_transaction=fail_append
        with self.assertRaisesRegex(RuntimeError,"injected ledger failure"):
            self.registry.review_source(source_id="pdf-review-atomic",reviewer_id="themis",
                decision="APPROVE_INTERNAL_RETRIEVAL",license_evidence_ref="license:2",
                security_evidence_ref="scan:2",terms_reviewed=True,security_scanned=True)
        self.registry.ledger.append_in_transaction=original
        self.assertEqual(self.registry.get_source("pdf-review-atomic")["status"],"QUARANTINE")
        reviewed=[event for event in self.registry.ledger.list_events(limit=100)
            if event.event_type=="knowledge.source_reviewed"]
        self.assertEqual(reviewed,[])

    def test_rejects_internal_urls_and_bad_hashes(self):
        for url in ("http://127.0.0.1/file.pdf", "http://localhost/a", "file:///etc/passwd"):
            with self.assertRaises(ValueError):
                self.registry.register_source(source_id=url, url=url, title="x", publisher="x",
                    source_kind="pdf", compartment="CORE", sha256="a" * 64)
        with self.assertRaises(ValueError):
            self.registry.register_source(source_id="bad", url="https://example.org/a",
                title="x", publisher="x", source_kind="pdf", compartment="CORE", sha256="bad")

    def test_mentorship_checks_self_and_clearance(self):
        with self.assertRaises(ValueError):
            self.registry.assign_mentor(assignment_id="a", learner_id="same", mentor_id="same",
                department="core", goal="learn", mentor_evidence_ref="cv:1",
                clearance_compatible=True, mentor_evidence_verified=True, actor_id="WI")
        with self.assertRaises(PermissionError):
            self.registry.assign_mentor(assignment_id="b", learner_id="a", mentor_id="b",
                department="core", goal="learn", mentor_evidence_ref="cv:1",
                clearance_compatible=False, mentor_evidence_verified=False, actor_id="WI")

    def test_valid_mentor_assignment_requires_verified_evidence(self):
        result = self.registry.assign_mentor(assignment_id="c", learner_id="learner",
            mentor_id="mentor", department="core", goal="systems thinking",
            mentor_evidence_ref="assessment:mentor-1", clearance_compatible=True,
            mentor_evidence_verified=True, actor_id="WI")
        self.assertEqual(result["status"], "ACTIVE")
        with self.assertRaises(PermissionError):
            self.registry.assign_mentor(assignment_id="d", learner_id="learner-2",
                mentor_id="mentor", department="core", goal="systems thinking",
                mentor_evidence_ref="unverified", clearance_compatible=True,
                mentor_evidence_verified=False, actor_id="WI")

    def test_independent_assessment_required(self):
        with self.assertRaises(PermissionError):
            self.registry.record_assessment(assessment_id="a", learner_id="agent",
                skill_id="quant", evaluator_id="agent", rubric_version="1",
                score=0.9, sample_size=10, evidence_ref="test:1",
                runtime_version="model-1", actor_id="auditor")
        result = self.registry.record_assessment(assessment_id="b", learner_id="agent",
            skill_id="quant", evaluator_id="auditor", rubric_version="1",
            score=0.8, sample_size=12, evidence_ref="test:2",
            runtime_version="model-2", actor_id="auditor")
        self.assertEqual(result["score"], 0.8)


if __name__ == "__main__":
    unittest.main()
