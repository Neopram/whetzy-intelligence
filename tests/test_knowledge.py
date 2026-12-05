"""Knowledge registry, evidence provenance and review-gate tests."""
import hashlib
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from wi.knowledge import KnowledgeStore
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority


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
            reviewer_id="owner", actor_id="owner")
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
            reviewer_id="owner", actor_id="owner")
        self.assertEqual(result["status"], "SUPPORTED")
        self.assertEqual(len(result["evidence"]), 1)

    def test_contested_claim_requires_both_directions(self):
        self.register_enabled_source()
        doc = self.ingest()
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="reviewed", evidence_refs=["review:1"], reviewer_id="owner", actor_id="owner")
        self.store.create_claim(claim_id="c2", normalized_claim="Claim Y", claim_type="CAUSAL",
            scope="test", time_window="2025-2026", created_by="analyst")
        self.store.attach_evidence(claim_id="c2", document_id=doc["document_id"],
            relation="SUPPORTS", excerpt="support", locator="p1", actor_id="analyst")
        with self.assertRaises(ValueError):
            self.store.assess_claim(claim_id="c2", status="CONTESTED",
                confidence_rationale="mixed", assessment_reason="review", next_review_at=None,
                reviewer_id="owner", actor_id="owner")

    def test_ingestion_rechecks_source_enablement_under_write_transaction(self):
        self.register_enabled_source()
        self.store.disable_source(source_id="source-one", actor_id="owner",
            reason="rights review suspended")
        with self.assertRaisesRegex(PermissionError, "Source is disabled"):
            self.ingest("must not be persisted")
        with sqlite3.connect(self.db) as db:
            count = db.execute(
                "SELECT COUNT(*) FROM knowledge_documents WHERE source_id='source-one'"
            ).fetchone()[0]
        self.assertEqual(count, 0)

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
            reason="reviewed", evidence_refs=["review:1"], reviewer_id="owner", actor_id="owner")
        perspective = self.store.record_source_perspective(publisher_key="example-news",
            publisher="Example News", label="independently_documented",
            description="Editorial positioning documented by cited public records.",
            evidence_refs=[doc["document_id"]], reviewer_id="owner", actor_id="owner")
        self.assertEqual(perspective["scope"], "publisher_or_outlet_only")


    def test_reviewed_content_bytes_are_not_available_before_review(self):
        self.register_enabled_source()
        doc = self.ingest("stored source bytes")
        with self.assertRaises(PermissionError):
            self.store.get_reviewed_document_bytes(doc["document_id"])
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="rights and source checked", evidence_refs=["rights:1"],
            reviewer_id="owner", actor_id="owner")
        summary, content = self.store.get_reviewed_document_bytes(doc["document_id"])
        self.assertEqual(content, b"stored source bytes")
        self.assertEqual(summary["review_status"], "REVIEWED")

    def test_disabling_source_blocks_previously_reviewed_document_bytes(self):
        self.register_enabled_source()
        doc = self.ingest("reviewed bytes")
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="rights and source checked", evidence_refs=["rights:1"],
            reviewer_id="owner", actor_id="owner")
        self.store.disable_source(source_id="source-one", actor_id="owner",
            reason="source rights require renewed review")
        with self.assertRaisesRegex(PermissionError, "Source is disabled"):
            self.store.get_reviewed_document_bytes(doc["document_id"])

    def test_disabled_source_cannot_be_accepted_into_reviewed_corpus(self):
        self.register_enabled_source()
        doc = self.ingest("pending review")
        self.store.disable_source(source_id="source-one", actor_id="owner",
            reason="rights review suspended")
        with self.assertRaisesRegex(PermissionError, "Source is disabled"):
            self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
                reason="must remain quarantined", evidence_refs=["rights:1"],
                reviewer_id="owner", actor_id="owner")
        with sqlite3.connect(self.db) as db:
            status = db.execute(
                "SELECT review_status FROM knowledge_documents WHERE document_id=?",
                (doc["document_id"],)
            ).fetchone()[0]
        self.assertEqual(status, "QUARANTINED")

    def test_insufficient_evidence_can_be_recorded_without_sources(self):
        self.store.create_claim(claim_id="c-empty", normalized_claim="No reliable evidence found",
            claim_type="FACTUAL", scope="test", time_window="current", created_by="researcher")
        result = self.store.assess_claim(claim_id="c-empty", status="INSUFFICIENT_EVIDENCE",
            confidence_rationale="No reviewed evidence is currently available",
            assessment_reason="Research did not locate qualifying evidence",
            next_review_at=None, reviewer_id="owner", actor_id="owner")
        self.assertEqual(result["status"], "INSUFFICIENT_EVIDENCE")

    def test_ledger_records_quarantine_and_review_events(self):
        self.register_enabled_source()
        doc = self.ingest()
        self.store.review_document(document_id=doc["document_id"], decision="REJECT",
            reason="Not relevant", evidence_refs=["review:1"], reviewer_id="owner", actor_id="owner")
        events = self.ledger.list_events(limit=100)
        self.assertTrue(any(e.event_type == "knowledge.document.quarantined" for e in events))
        self.assertTrue(any(e.event_type == "knowledge.document.reviewed" for e in events))


    def _ledger_count(self):
        with sqlite3.connect(self.db) as db:
            return db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0]

    def _assert_audit_failure_rolls_back(self, operation):
        before = self._ledger_count()
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected audit failure")):
            with self.assertRaises(RuntimeError):
                operation()
        self.assertEqual(self._ledger_count(), before)

    def test_constructor_rejects_split_ledger_database(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                type(self.store)(Path(td) / "other.sqlite3", self.ledger, owner_id="owner")

    def test_register_source_rolls_back_when_audit_append_fails(self):
        self._assert_audit_failure_rolls_back(lambda: self.store.register_source(
            source_id="source-one", url="https://docs.example.org", publisher="Example",
            license_status="open_license", purpose="Research", department="core", actor_id="owner"))
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM knowledge_sources").fetchone()[0], 0)

    def test_enable_source_rolls_back_when_audit_append_fails(self):
        self.store.register_source(source_id="source-one", url="https://docs.example.org",
            publisher="Example", license_status="open_license", purpose="Research",
            department="core", actor_id="owner")
        self._assert_audit_failure_rolls_back(lambda: self.store.enable_source(
            source_id="source-one", rights_evidence_ref="rights:approved", actor_id="owner"))
        self.assertFalse(self.store.get_source("source-one").enabled)

    def test_disable_source_rolls_back_when_audit_append_fails(self):
        self.register_enabled_source()
        self._assert_audit_failure_rolls_back(lambda: self.store.disable_source(
            source_id="source-one", actor_id="owner", reason="test"))
        self.assertTrue(self.store.get_source("source-one").enabled)

    def test_ingest_document_rolls_back_when_audit_append_fails(self):
        self.register_enabled_source()
        self._assert_audit_failure_rolls_back(lambda: self.ingest())
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM knowledge_documents").fetchone()[0], 0)

    def test_document_review_rolls_back_when_audit_append_fails(self):
        self.register_enabled_source()
        doc = self.ingest()
        self._assert_audit_failure_rolls_back(lambda: self.store.review_document(
            document_id=doc["document_id"], decision="ACCEPT", reason="checked",
            evidence_refs=["rights:approved"], reviewer_id="owner", actor_id="owner"))
        with sqlite3.connect(self.db) as db:
            status = db.execute("SELECT review_status FROM knowledge_documents WHERE document_id=?",
                (doc["document_id"],)).fetchone()[0]
            self.assertEqual(status, "QUARANTINED")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM knowledge_reviews").fetchone()[0], 0)

    def test_claim_creation_rolls_back_when_audit_append_fails(self):
        self._assert_audit_failure_rolls_back(lambda: self.store.create_claim(
            claim_id="c-rollback", normalized_claim="Claim", claim_type="FACTUAL",
            scope="test", time_window="2026", created_by="researcher"))
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM knowledge_claims").fetchone()[0], 0)

    def test_evidence_attachment_rolls_back_when_audit_append_fails(self):
        self.register_enabled_source()
        doc = self.ingest()
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="checked", evidence_refs=["rights:approved"], reviewer_id="owner", actor_id="owner")
        self.store.create_claim(claim_id="c-evidence", normalized_claim="Claim", claim_type="FACTUAL",
            scope="test", time_window="2026", created_by="researcher")
        self._assert_audit_failure_rolls_back(lambda: self.store.attach_evidence(
            claim_id="c-evidence", document_id=doc["document_id"], relation="SUPPORTS",
            excerpt="support", locator="p1", actor_id="researcher"))
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM claim_evidence").fetchone()[0], 0)

    def test_claim_assessment_rolls_back_when_audit_append_fails(self):
        self.register_enabled_source()
        doc = self.ingest()
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="checked", evidence_refs=["rights:approved"], reviewer_id="owner", actor_id="owner")
        self.store.create_claim(claim_id="c-assess", normalized_claim="Claim", claim_type="FACTUAL",
            scope="test", time_window="2026", created_by="researcher")
        self.store.attach_evidence(claim_id="c-assess", document_id=doc["document_id"],
            relation="SUPPORTS", excerpt="support", locator="p1", actor_id="researcher")
        self._assert_audit_failure_rolls_back(lambda: self.store.assess_claim(
            claim_id="c-assess", status="SUPPORTED", confidence_rationale="evidence",
            assessment_reason="review", next_review_at=None, reviewer_id="owner", actor_id="owner"))
        self.assertEqual(self.store.get_claim("c-assess")["status"], "UNVERIFIED")

    def test_source_perspective_rolls_back_when_audit_append_fails(self):
        self.register_enabled_source()
        doc = self.ingest()
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="checked", evidence_refs=["rights:approved"], reviewer_id="owner", actor_id="owner")
        self._assert_audit_failure_rolls_back(lambda: self.store.record_source_perspective(
            publisher_key="example-news", publisher="Example News", label="independently_documented",
            description="Cited description", evidence_refs=[doc["document_id"]],
            reviewer_id="owner", actor_id="owner"))
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM source_perspectives").fetchone()[0], 0)


    def test_owner_governance_writes_verify_live_session_inside_write_transaction(self):
        sessions = OwnerSessionAuthority(b"knowledge-owner-session-secret-32-bytes", self.db, owner_id="owner")
        self.store.owner_sessions = sessions
        token = sessions.issue()
        observed = []
        original_verify = sessions.verify

        def verify_in_transaction(value, *, _connection=None):
            if _connection is not None:
                observed.append(_connection.in_transaction)
            return original_verify(value, _connection=_connection)

        sessions.verify = verify_in_transaction
        self.store.register_source(source_id="authenticated-source", url="https://docs.example.org",
            publisher="Example", license_status="open_license", purpose="Research",
            department="knowledge-source", owner_token=token)
        self.store.enable_source(source_id="authenticated-source", rights_evidence_ref="rights:verified",
            owner_token=token)
        self.assertEqual([True, True], observed)
        sessions.revoke(token)
        with self.assertRaises(PermissionError):
            self.store.disable_source(source_id="authenticated-source", reason="revoked",
                owner_token=token)
        self.assertTrue(self.store.get_source("authenticated-source").enabled)

    def test_authenticated_document_review_uses_canonical_owner_not_supplied_actor_id(self):
        sessions = OwnerSessionAuthority(b"knowledge-review-session-secret-32bytes", self.db, owner_id="owner")
        self.store.owner_sessions = sessions
        token = sessions.issue()
        self.store.register_source(source_id="review-source", url="https://docs.example.org/review",
            publisher="Example", license_status="open_license", purpose="Research",
            department="knowledge-source", owner_token=token)
        self.store.enable_source(source_id="review-source", rights_evidence_ref="rights:verified",
            owner_token=token)
        document = self.store.ingest_document(source_id="review-source",
            requested_url="https://docs.example.org/review", canonical_url="https://docs.example.org/review",
            title="Review fixture", publisher="Example", content="Evidence",
            content_type="text/plain", actor_id="connector")
        self.store.review_document(document_id=document["document_id"], decision="ACCEPT",
            reason="rights and content checked", evidence_refs=["rights:verified"],
            reviewer_id="spoofed-reviewer", owner_token=token)
        with sqlite3.connect(self.db) as db:
            reviewed_by = db.execute(
                "SELECT reviewed_by FROM knowledge_documents WHERE document_id=?",
                (document["document_id"],)).fetchone()[0]
            ledger_actor = db.execute(
                "SELECT actor_id FROM ledger_events WHERE event_type='knowledge.document.reviewed' AND aggregate_id=?",
                (document["document_id"],)).fetchone()[0]
        self.assertEqual("owner", reviewed_by)
        self.assertEqual("owner", ledger_actor)


    def test_authenticated_claim_assessment_and_source_perspective_use_canonical_owner(self):
        sessions = OwnerSessionAuthority(
            b"knowledge-claim-owner-session-secret-32bytes", self.db, owner_id="owner")
        self.store.owner_sessions = sessions
        token = sessions.issue()
        observed = []
        original_verify = sessions.verify

        def verify_in_transaction(value, *, _connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original_verify(value, _connection=_connection)

        sessions.verify = verify_in_transaction
        self.store.register_source(
            source_id="claim-review-source", url="https://docs.example.org/claim",
            publisher="Example", license_status="open_license", purpose="Research",
            department="knowledge-source", owner_token=token)
        self.store.enable_source(
            source_id="claim-review-source", rights_evidence_ref="rights:verified",
            owner_token=token)
        document = self.store.ingest_document(
            source_id="claim-review-source",
            requested_url="https://docs.example.org/claim",
            canonical_url="https://docs.example.org/claim",
            title="Claim evidence", publisher="Example",
            content="One reviewed supporting source.",
            content_type="text/plain", actor_id="trusted-intake")
        self.store.review_document(
            document_id=document["document_id"], decision="ACCEPT",
            reason="Rights and source checked",
            evidence_refs=["rights:verified"],
            reviewer_id="caller-supplied-reviewer", owner_token=token)
        self.store.create_claim(
            claim_id="claim-owner-auth", normalized_claim="The cited source supports claim X",
            claim_type="FACTUAL", scope="test-scope", time_window="2026",
            created_by="research-coordinator")
        self.store.attach_evidence(
            claim_id="claim-owner-auth", document_id=document["document_id"],
            relation="SUPPORTS", excerpt="One reviewed supporting source.",
            locator="paragraph:1", actor_id="research-coordinator")
        result = self.store.assess_claim(
            claim_id="claim-owner-auth", status="SUPPORTED",
            confidence_rationale="A reviewed supporting document is present",
            assessment_reason="Owner verified evidence review",
            next_review_at="2027-01-01",
            reviewer_id="caller-supplied-reviewer",
            actor_id="caller-supplied-owner", owner_token=token)
        perspective = self.store.record_source_perspective(
            publisher_key="example-publisher", publisher="Example",
            label="independently_documented",
            description="A bounded description supported by the reviewed document.",
            evidence_refs=[document["document_id"]],
            reviewer_id="caller-supplied-reviewer",
            actor_id="caller-supplied-owner", owner_token=token)

        self.assertEqual("SUPPORTED", result["status"])
        self.assertEqual("owner", perspective["reviewed_by"])
        self.assertEqual([True] * 5, observed)
        with sqlite3.connect(self.db) as db:
            assessed_by = db.execute(
                "SELECT assessed_by FROM knowledge_claims WHERE claim_id='claim-owner-auth'"
            ).fetchone()[0]
            claim_actor = db.execute(
                "SELECT actor_id FROM ledger_events WHERE event_type='knowledge.claim.assessed' "
                "AND aggregate_id='claim-owner-auth'"
            ).fetchone()[0]
            perspective_actor = db.execute(
                "SELECT actor_id FROM ledger_events WHERE event_type='knowledge.source_perspective.reviewed' "
                "AND aggregate_id='example-publisher'"
            ).fetchone()[0]
        self.assertEqual("owner", assessed_by)
        self.assertEqual("owner", claim_actor)
        self.assertEqual("owner", perspective_actor)


    def test_authenticated_reviewed_bytes_require_live_owner_session(self):
        sessions = OwnerSessionAuthority(
            b"knowledge-bytes-owner-session-secret-32bytes", self.db, owner_id="owner")
        self.store.owner_sessions = sessions
        token = sessions.issue()
        self.store.register_source(
            source_id="owner-bytes-source", url="https://docs.example.org/owner-bytes",
            publisher="Example", license_status="open_license", purpose="Research",
            department="knowledge-source", owner_token=token)
        self.store.enable_source(
            source_id="owner-bytes-source", rights_evidence_ref="rights:verified",
            owner_token=token)
        document = self.store.ingest_document(
            source_id="owner-bytes-source",
            requested_url="https://docs.example.org/owner-bytes",
            canonical_url="https://docs.example.org/owner-bytes",
            title="Owner byte-read fixture", publisher="Example",
            content="Owner-only reviewed source bytes",
            content_type="text/plain", actor_id="connector")
        self.store.review_document(
            document_id=document["document_id"], decision="ACCEPT",
            reason="Rights and source checked",
            evidence_refs=["rights:verified"], owner_token=token)

        observed = []
        original_verify = sessions.verify

        def verify_in_transaction(value, *, _connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original_verify(value, _connection=_connection)

        sessions.verify = verify_in_transaction
        summary, content = self.store.get_reviewed_document_bytes_authenticated(
            document_id=document["document_id"], owner_token=token)
        self.assertEqual("REVIEWED", summary["review_status"])
        self.assertEqual(b"Owner-only reviewed source bytes", content)
        self.assertEqual([True], observed)

        self.store.disable_source(
            source_id="owner-bytes-source", reason="rights suspended", owner_token=token)
        with self.assertRaisesRegex(PermissionError, "Source is disabled"):
            self.store.get_reviewed_document_bytes_authenticated(
                document_id=document["document_id"], owner_token=token)
        self.assertEqual([True, True, True], observed)

        checks_before_revoked_read = len(observed)
        sessions.revoke(token)
        with self.assertRaises(PermissionError):
            self.store.get_reviewed_document_bytes_authenticated(
                document_id=document["document_id"], owner_token=token)
        self.assertGreater(len(observed), checks_before_revoked_read)
        self.assertTrue(all(observed), "every Owner verification must share the active SQLite transaction")


    def test_authenticated_reviewed_bytes_fail_closed_without_persistent_sessions(self):
        with self.assertRaisesRegex(
            PermissionError, "Persistent OwnerSessionAuthority is required"
        ):
            self.store.get_reviewed_document_bytes_authenticated(
                document_id="missing-document", owner_token="bootstrap-token")

    def test_attach_evidence_rechecks_current_source_rights(self):
        self.register_enabled_source()
        doc = self.ingest("reviewed but subsequently disabled")
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="rights checked", evidence_refs=["rights:approved"],
            reviewer_id="owner", actor_id="owner")
        self.store.create_claim(claim_id="c-disabled-attach",
            normalized_claim="Claim must not accept disabled-source evidence",
            claim_type="FACTUAL", scope="test", time_window="2026",
            created_by="researcher")
        self.store.disable_source(source_id="source-one", actor_id="owner",
            reason="rights review suspended")
        with sqlite3.connect(self.db) as db:
            before_events = db.execute(
                "SELECT COUNT(*) FROM ledger_events WHERE event_type='knowledge.claim.evidence_attached'"
            ).fetchone()[0]
        with self.assertRaisesRegex(PermissionError, "Source is disabled"):
            self.store.attach_evidence(claim_id="c-disabled-attach",
                document_id=doc["document_id"], relation="SUPPORTS",
                excerpt="A previously reviewed excerpt", locator="paragraph:1",
                actor_id="researcher")
        with sqlite3.connect(self.db) as db:
            evidence_count = db.execute(
                "SELECT COUNT(*) FROM claim_evidence WHERE claim_id='c-disabled-attach'"
            ).fetchone()[0]
            after_events = db.execute(
                "SELECT COUNT(*) FROM ledger_events WHERE event_type='knowledge.claim.evidence_attached'"
            ).fetchone()[0]
        self.assertEqual(0, evidence_count)
        self.assertEqual(before_events, after_events)

    def test_assess_claim_rejects_evidence_after_source_disablement(self):
        self.register_enabled_source()
        doc = self.ingest("supporting evidence before suspension")
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="rights checked", evidence_refs=["rights:approved"],
            reviewer_id="owner", actor_id="owner")
        self.store.create_claim(claim_id="c-disabled-assess",
            normalized_claim="Claim must not rely on disabled-source evidence",
            claim_type="FACTUAL", scope="test", time_window="2026",
            created_by="researcher")
        self.store.attach_evidence(claim_id="c-disabled-assess",
            document_id=doc["document_id"], relation="SUPPORTS",
            excerpt="Previously reviewed support", locator="paragraph:1",
            actor_id="researcher")
        self.store.disable_source(source_id="source-one", actor_id="owner",
            reason="rights review suspended")
        with sqlite3.connect(self.db) as db:
            before = {
                "status": db.execute("SELECT status FROM knowledge_claims WHERE claim_id='c-disabled-assess'").fetchone()[0],
                "reviews": db.execute("SELECT COUNT(*) FROM knowledge_reviews WHERE target_id='c-disabled-assess'").fetchone()[0],
                "events": db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='knowledge.claim.assessed' AND aggregate_id='c-disabled-assess'").fetchone()[0],
            }
        with self.assertRaisesRegex(PermissionError, "Source is disabled"):
            self.store.assess_claim(claim_id="c-disabled-assess", status="SUPPORTED",
                confidence_rationale="A previously accepted source exists",
                assessment_reason="Attempt after source disablement",
                next_review_at=None, reviewer_id="owner", actor_id="owner")
        with sqlite3.connect(self.db) as db:
            after = {
                "status": db.execute("SELECT status FROM knowledge_claims WHERE claim_id='c-disabled-assess'").fetchone()[0],
                "reviews": db.execute("SELECT COUNT(*) FROM knowledge_reviews WHERE target_id='c-disabled-assess'").fetchone()[0],
                "events": db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='knowledge.claim.assessed' AND aggregate_id='c-disabled-assess'").fetchone()[0],
            }
        self.assertEqual(before, after)
        self.assertEqual("UNVERIFIED", after["status"])

    def test_assess_claim_rejects_evidence_after_source_license_restriction(self):
        self.register_enabled_source()
        doc = self.ingest("supporting evidence before license restriction")
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="rights checked", evidence_refs=["rights:approved"],
            reviewer_id="owner", actor_id="owner")
        self.store.create_claim(claim_id="c-restricted-assess",
            normalized_claim="Claim must not rely on newly restricted evidence",
            claim_type="FACTUAL", scope="test", time_window="2026",
            created_by="researcher")
        self.store.attach_evidence(claim_id="c-restricted-assess",
            document_id=doc["document_id"], relation="SUPPORTS",
            excerpt="Previously reviewed support", locator="paragraph:1",
            actor_id="researcher")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE knowledge_sources SET license_status='permission_required' WHERE source_id='source-one'")
        with self.assertRaisesRegex(PermissionError, "Current source rights"):
            self.store.assess_claim(claim_id="c-restricted-assess", status="SUPPORTED",
                confidence_rationale="A previously accepted source exists",
                assessment_reason="Attempt after license restriction",
                next_review_at=None, reviewer_id="owner", actor_id="owner")
        with sqlite3.connect(self.db) as db:
            status = db.execute("SELECT status FROM knowledge_claims WHERE claim_id='c-restricted-assess'").fetchone()[0]
            reviews = db.execute("SELECT COUNT(*) FROM knowledge_reviews WHERE target_id='c-restricted-assess'").fetchone()[0]
            events = db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='knowledge.claim.assessed' AND aggregate_id='c-restricted-assess'").fetchone()[0]
        self.assertEqual("UNVERIFIED", status)
        self.assertEqual(0, reviews)
        self.assertEqual(0, events)

    def test_assess_claim_rejects_evidence_after_document_rights_restriction(self):
        self.register_enabled_source()
        doc = self.ingest("supporting evidence before document-rights restriction")
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="rights checked", evidence_refs=["rights:approved"],
            reviewer_id="owner", actor_id="owner")
        self.store.create_claim(claim_id="c-document-restricted",
            normalized_claim="Claim must not rely on document-restricted evidence",
            claim_type="FACTUAL", scope="test", time_window="2026",
            created_by="researcher")
        self.store.attach_evidence(claim_id="c-document-restricted",
            document_id=doc["document_id"], relation="SUPPORTS",
            excerpt="Previously reviewed support", locator="paragraph:1",
            actor_id="researcher")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE knowledge_documents SET rights_status='permission_required' WHERE document_id=?",
                (doc["document_id"],))
        with self.assertRaisesRegex(PermissionError, "Document rights are not cleared"):
            self.store.assess_claim(claim_id="c-document-restricted", status="SUPPORTED",
                confidence_rationale="A previously accepted document exists",
                assessment_reason="Attempt after document-rights restriction",
                next_review_at=None, reviewer_id="owner", actor_id="owner")
        with sqlite3.connect(self.db) as db:
            status = db.execute("SELECT status FROM knowledge_claims WHERE claim_id='c-document-restricted'").fetchone()[0]
            reviews = db.execute("SELECT COUNT(*) FROM knowledge_reviews WHERE target_id='c-document-restricted'").fetchone()[0]
            events = db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='knowledge.claim.assessed' AND aggregate_id='c-document-restricted'").fetchone()[0]
        self.assertEqual("UNVERIFIED", status)
        self.assertEqual(0, reviews)
        self.assertEqual(0, events)

    def test_source_perspective_rejects_evidence_after_source_disablement(self):
        self.register_enabled_source()
        doc = self.ingest("reviewed source for perspective metadata")
        self.store.review_document(document_id=doc["document_id"], decision="ACCEPT",
            reason="rights checked", evidence_refs=["rights:approved"],
            reviewer_id="owner", actor_id="owner")
        self.store.disable_source(source_id="source-one", actor_id="owner",
            reason="rights review suspended")
        with sqlite3.connect(self.db) as db:
            before_events = db.execute(
                "SELECT COUNT(*) FROM ledger_events WHERE event_type='knowledge.source_perspective.reviewed'"
            ).fetchone()[0]
        with self.assertRaisesRegex(PermissionError, "Source is disabled"):
            self.store.record_source_perspective(
                publisher_key="disabled-source", publisher="Example",
                label="independently_documented",
                description="Cannot use a currently disabled source as evidence.",
                evidence_refs=[doc["document_id"]], reviewer_id="owner", actor_id="owner")
        with sqlite3.connect(self.db) as db:
            perspective_count = db.execute(
                "SELECT COUNT(*) FROM source_perspectives WHERE publisher_key='disabled-source'"
            ).fetchone()[0]
            after_events = db.execute(
                "SELECT COUNT(*) FROM ledger_events WHERE event_type='knowledge.source_perspective.reviewed'"
            ).fetchone()[0]
        self.assertEqual(0, perspective_count)
        self.assertEqual(before_events, after_events)


if __name__ == "__main__":
    unittest.main()
