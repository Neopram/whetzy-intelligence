import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from wi.asset_review import (
    ArtifactAuthorIdentity, AssetReviewError, AssetReviewService,
    ReviewerIdentity,
)


class FakeOwnerSessions:
    def __init__(self, database):
        self.database = database
        self.connection_checks = 0

    def verify(self, token, *, _connection=None):
        if token != "owner-token":
            raise PermissionError("invalid owner session")
        if _connection is None or not _connection.in_transaction:
            raise PermissionError("Owner verification must share the caller transaction")
        self.connection_checks += 1
        return SimpleNamespace(owner_id="FGT", nonce="owner-session-nonce")


class FakeLifecycle:
    def __init__(self, database):
        self.database = database

    def get_version(self, *, owner_session, version_id):
        if owner_session != "owner-token":
            raise PermissionError("invalid owner")
        return {
            "version_id": version_id, "asset_id": "asset-1",
            "product_version": "1.0.0", "artifact_ref": "sha256:" + "a" * 64,
            "artifact_sha256": "a" * 64, "metadata_sha256": "b" * 64,
        }


class FakeReviewerAuthority:
    def __init__(self, database):
        self.database = database
        self.transaction_checks = 0
        self.revoked = False

    def verify_reviewer_in_transaction(self, token, *, category, scope, _connection):
        if not _connection.in_transaction:
            raise PermissionError("reviewer verification must share decision transaction")
        self.transaction_checks += 1
        if self.revoked:
            raise PermissionError("reviewer grant was revoked")
        reviewer_id, granted_category = token.split(":")
        if granted_category != category or scope != "asset-1":
            raise PermissionError("reviewer grant does not cover this decision")
        return ReviewerIdentity(reviewer_id, (granted_category,), (scope,), "ASSURANCE", True)


class FakeAuthorshipAuthority:
    def __init__(self, database):
        self.database = database

    def resolve_author(self, **kwargs):
        return ArtifactAuthorIdentity("author-1", ("git-provenance:abc123",), True)


class AssetReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "wi.sqlite")
        self.owner_sessions = FakeOwnerSessions(self.db)
        self.service = AssetReviewService(
            self.db, product_lifecycle=FakeLifecycle(self.db),
            owner_sessions=self.owner_sessions, owner_id="FGT",
            reviewer_authority=FakeReviewerAuthority(self.db),
            authorship_authority=FakeAuthorshipAuthority(self.db),
        )
        self.case = self.service.open_case(
            owner_session="owner-token", version_id="pv-" + "1" * 32,
            opening_evidence_refs=["qa-scope:1"],
        )

    def tearDown(self):
        self.tmp.cleanup()

    def submit(self, category, reviewer, decision="APPROVED"):
        return self.service.submit_decision(
            reviewer_session=f"{reviewer}:{category}", case_id=self.case["case_id"],
            category=category, decision=decision, evidence_refs=[f"evidence:{category}"],
            findings=[], rationale=f"{category} review completed",
        )

    def test_four_distinct_approvals_only_prepare_owner_release(self):
        for category, reviewer in zip(
            ("FUNCTIONAL", "TECHNICAL", "SECURITY", "LICENSE"),
            ("reviewer-a", "reviewer-b", "reviewer-c", "reviewer-d"),
        ):
            result = self.submit(category, reviewer)
        self.assertEqual("READY_FOR_OWNER_RELEASE_APPROVAL", result["case_status"])
        record = self.service.get_case(owner_session="owner-token", case_id=self.case["case_id"])
        self.assertEqual(4, len(record["decisions"]))
        self.assertEqual("READY_FOR_OWNER_RELEASE_APPROVAL", record["status"])

    def test_owner_session_is_verified_inside_case_read_and_write_transactions(self):
        self.service.get_case(owner_session="owner-token", case_id=self.case["case_id"])
        self.assertGreaterEqual(self.owner_sessions.connection_checks, 2)

    def test_owner_authority_must_share_the_canonical_database(self):
        other = str(Path(self.tmp.name) / "other.sqlite")
        with self.assertRaisesRegex(ValueError, "share one canonical SQLite database"):
            AssetReviewService(
                self.db, product_lifecycle=FakeLifecycle(self.db),
                owner_sessions=FakeOwnerSessions(other), owner_id="FGT",
                reviewer_authority=FakeReviewerAuthority(self.db),
                authorship_authority=FakeAuthorshipAuthority(self.db),
            )

    def test_lifecycle_and_authorship_must_share_the_canonical_database(self):
        other = str(Path(self.tmp.name) / "other-provenance.sqlite")
        with self.assertRaisesRegex(ValueError, "ProductLifecycle must share"):
            AssetReviewService(
                self.db, product_lifecycle=FakeLifecycle(other),
                owner_sessions=self.owner_sessions, owner_id="FGT",
                reviewer_authority=FakeReviewerAuthority(self.db),
                authorship_authority=FakeAuthorshipAuthority(self.db),
            )
        with self.assertRaisesRegex(ValueError, "ArtifactAuthorshipAuthority must share"):
            AssetReviewService(
                self.db, product_lifecycle=FakeLifecycle(self.db),
                owner_sessions=self.owner_sessions, owner_id="FGT",
                reviewer_authority=FakeReviewerAuthority(self.db),
                authorship_authority=FakeAuthorshipAuthority(other),
            )

    def test_reviewer_session_and_grant_are_verified_inside_decision_transaction(self):
        self.submit("FUNCTIONAL", "reviewer-a")
        self.assertEqual(1, self.service.reviewer_authority.transaction_checks)

    def test_reviewer_authority_must_share_the_canonical_database(self):
        other = str(Path(self.tmp.name) / "other-reviewers.sqlite")
        with self.assertRaisesRegex(ValueError, "ReviewerEligibilityAuthority must share"):
            AssetReviewService(
                self.db, product_lifecycle=FakeLifecycle(self.db),
                owner_sessions=self.owner_sessions, owner_id="FGT",
                reviewer_authority=FakeReviewerAuthority(other),
                authorship_authority=FakeAuthorshipAuthority(self.db),
            )

    def test_revoked_reviewer_grant_is_rejected_inside_decision_transaction(self):
        self.service.reviewer_authority.revoked = True
        with self.assertRaises(PermissionError):
            self.submit("FUNCTIONAL", "reviewer-a")
        self.assertEqual(1, self.service.reviewer_authority.transaction_checks)

    def test_author_cannot_review_own_artifact(self):
        with self.assertRaises(PermissionError):
            self.submit("FUNCTIONAL", "author-1")

    def test_same_reviewer_cannot_review_two_categories(self):
        self.submit("FUNCTIONAL", "reviewer-a")
        with self.assertRaises(PermissionError):
            self.submit("TECHNICAL", "reviewer-a")

    def test_duplicate_category_decision_is_rejected(self):
        self.submit("FUNCTIONAL", "reviewer-a")
        with self.assertRaises(AssetReviewError):
            self.submit("FUNCTIONAL", "reviewer-b")

    def test_rework_does_not_become_release_ready(self):
        result = self.submit("FUNCTIONAL", "reviewer-a", "REWORK_REQUIRED")
        self.assertEqual("REWORK_REQUIRED", result["case_status"])

    def test_missing_or_untrusted_authorship_fails_closed(self):
        class MissingAuthor:
            def __init__(self, database):
                self.database = database

            def resolve_author(self, **kwargs):
                return None
        service = AssetReviewService(
            self.db, product_lifecycle=FakeLifecycle(self.db), owner_sessions=self.owner_sessions,
            owner_id="FGT", reviewer_authority=FakeReviewerAuthority(self.db),
            authorship_authority=MissingAuthor(self.db),
        )
        with self.assertRaises(Exception):
            service.open_case(owner_session="owner-token", version_id="pv-" + "2" * 32,
                              opening_evidence_refs=["qa-scope:2"])

    def test_append_only_review_decisions(self):
        self.submit("FUNCTIONAL", "reviewer-a")
        import sqlite3
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE asset_review_decisions SET rationale='rewritten'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM asset_review_decisions")


if __name__ == "__main__":
    unittest.main()
