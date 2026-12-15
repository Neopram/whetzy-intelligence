import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from wi.release_readiness import ReleaseReadinessService, ReleaseReadinessError


class FakeOwner:
    def __init__(self, database):
        self.database = str(database)
        self.transaction_checks = 0

    def verify(self, token, *, _connection=None):
        if token != "owner":
            raise PermissionError("bad owner")
        if _connection is not None:
            if not _connection.in_transaction:
                raise PermissionError("Owner verification must share release transaction")
            self.transaction_checks += 1
        return SimpleNamespace(owner_id="FGT", nonce="n"*32)


class FakeReview:
    def __init__(self, database):
        self.database = str(database)

    def get_case(self, *, owner_session, case_id):
        return {"status":"READY_FOR_OWNER_RELEASE_APPROVAL","version_id":"pv-"+"1"*32,
                "artifact_sha256":"a"*64,
                "decisions":[{"category":c,"decision":"APPROVED","evidence_refs":["rights:1"] if c == "LICENSE" else [f"qa:{c}"]} for c in
                    ("FUNCTIONAL","TECHNICAL","SECURITY","LICENSE")]}


class FakeLifecycle:
    def __init__(self, database):
        self.database = str(database)

    def get_version(self, *, owner_session, version_id):
        return {"asset_id":"asset-1","artifact_ref":"sha256:"+"a"*64,
                "artifact_sha256":"a"*64}


class FakeArtifacts:
    def get(self, ref):
        if ref != "sha256:"+"a"*64:
            raise ValueError("bad ref")
        return {}


class FakeGovernance:
    def __init__(self, database):
        self.database = str(database)

    def require_owner_ratified_resolution(self, *, owner_token, docket_id, required_evidence_refs=None, _connection=None):
        if _connection is None or not _connection.in_transaction:
            raise AssertionError("Release governance proof must be checked inside the consuming transaction")
        if owner_token != "owner" or docket_id != "ratified:release-1":
            raise PermissionError("Unratified governance decision")
        refs=set(required_evidence_refs or [])
        expected_version = "release-version:pv-" + "1"*32
        manifest_refs = {x for x in refs if x.startswith("release-manifest-sha256:")}
        if expected_version not in refs or len(manifest_refs) != 1 or len(refs) != 2:
            raise PermissionError("Release decision is not bound to exact version and manifest")
        return {"docket_id":docket_id,"decision_digest":"d"*64,
                "owner_decision":"RATIFY","resolution_status":"RATIFIED",
                "bound_evidence_refs":sorted(refs)}


class ReleaseReadinessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=str(Path(self.tmp.name)/"wi.sqlite")
        self.service=ReleaseReadinessService(self.db,product_lifecycle=FakeLifecycle(self.db),
            asset_review=FakeReview(self.db),owner_sessions=FakeOwner(self.db),owner_id="FGT",
            artifact_store=FakeArtifacts(),governance=FakeGovernance(self.db))
        self.manifest={"distribution_unit":"product:1","package_ref":"package:1",
            "package_sha256":"b"*64,"dependency_manifest_sha256":"c"*64,
            "build_provenance_ref":"build:1","rollback_ref":"rollback:1",
            "release_notes_ref":"notes:1"}

    def tearDown(self):
        self.tmp.cleanup()

    def test_owner_session_is_reverified_inside_release_commit_transaction(self):
        self.service.approve(owner_session="owner",version_id="pv-"+"1"*32,
            review_case_id="ar-1",rights_evidence_refs=["rights:1"],release_manifest=self.manifest,
            governance_docket_id="ratified:release-1")
        self.assertEqual(1, self.service.owner_sessions.transaction_checks)

    def test_owner_approval_is_not_publication(self):
        result=self.service.approve(owner_session="owner",version_id="pv-"+"1"*32,
            review_case_id="ar-1",rights_evidence_refs=["rights:1"],release_manifest=self.manifest,
            governance_docket_id="ratified:release-1")
        self.assertEqual("OWNER_RELEASE_APPROVED_NOT_PUBLISHED",result["status"])
        self.assertEqual("ratified:release-1",result["governance_docket_id"])
        self.assertEqual(64,len(result["release_manifest_sha256"]))


    def test_governance_proof_must_bind_exact_version_and_manifest_digest(self):
        class WrongBinding(FakeGovernance):
            def require_owner_ratified_resolution(self, *, owner_token, docket_id, required_evidence_refs=None, _connection=None):
                return {"docket_id":docket_id,"decision_digest":"d"*64,
                    "owner_decision":"RATIFY","resolution_status":"RATIFIED",
                    "bound_evidence_refs":["release-version:another-version",
                                           "release-manifest-sha256:"+"c"*64]}
        service=ReleaseReadinessService(self.db,product_lifecycle=FakeLifecycle(self.db),
            asset_review=FakeReview(self.db),owner_sessions=FakeOwner(self.db),owner_id="FGT",
            artifact_store=FakeArtifacts(),governance=WrongBinding(self.db))
        with self.assertRaises(PermissionError):
            service.approve(owner_session="owner",version_id="pv-"+"1"*32,
                review_case_id="ar-1",rights_evidence_refs=["rights:1"],
                release_manifest=self.manifest,governance_docket_id="ratified:release-1")

    def test_invalid_owner_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.service.approve(owner_session="bad",version_id="pv-"+"1"*32,
                review_case_id="ar-1",rights_evidence_refs=["rights:1"],release_manifest=self.manifest,
                governance_docket_id="ratified:release-1")

    def test_missing_rights_evidence_is_rejected(self):
        with self.assertRaises(ReleaseReadinessError):
            self.service.approve(owner_session="owner",version_id="pv-"+"1"*32,
                review_case_id="ar-1",rights_evidence_refs=[],release_manifest=self.manifest,
                governance_docket_id="ratified:release-1")

    def test_manifest_hash_is_required(self):
        bad=dict(self.manifest);bad["package_sha256"]="not-a-hash"
        with self.assertRaises(ReleaseReadinessError):
            self.service.approve(owner_session="owner",version_id="pv-"+"1"*32,
                review_case_id="ar-1",rights_evidence_refs=["rights:1"],release_manifest=bad,
                governance_docket_id="ratified:release-1")

    def test_qa_must_be_complete(self):
        class PendingReview(FakeReview):
            def get_case(self, **kwargs):
                return {"status":"PENDING_REVIEW"}
        service=ReleaseReadinessService(self.db,product_lifecycle=FakeLifecycle(self.db),
            asset_review=PendingReview(self.db),owner_sessions=FakeOwner(self.db),owner_id="FGT",
            artifact_store=FakeArtifacts(),governance=FakeGovernance(self.db))
        with self.assertRaises(ReleaseReadinessError):
            service.approve(owner_session="owner",version_id="pv-"+"1"*32,
                review_case_id="ar-1",rights_evidence_refs=["rights:1"],release_manifest=self.manifest,
                governance_docket_id="ratified:release-1")

    def test_unratified_governance_docket_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.service.approve(owner_session="owner",version_id="pv-"+"1"*32,
                review_case_id="ar-1",rights_evidence_refs=["rights:1"],
                release_manifest=self.manifest,governance_docket_id="unratified")

    def test_missing_governance_docket_is_rejected(self):
        with self.assertRaises(ReleaseReadinessError):
            self.service.approve(owner_session="owner",version_id="pv-"+"1"*32,
                review_case_id="ar-1",rights_evidence_refs=["rights:1"],release_manifest=self.manifest,
                governance_docket_id=" ")

    def test_approval_records_are_append_only(self):
        self.service.approve(owner_session="owner",version_id="pv-"+"1"*32,
            review_case_id="ar-1",rights_evidence_refs=["rights:1"],release_manifest=self.manifest,
            governance_docket_id="ratified:release-1")
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM owner_release_approvals")


    def test_governance_docket_cannot_be_consumed_by_two_release_versions(self):
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO owner_release_approvals
                (approval_id,asset_id,version_id,artifact_ref,artifact_sha256,review_case_id,
                 rights_evidence_json,release_manifest_json,release_manifest_sha256,owner_id,
                 owner_session_nonce,approved_at,status,governance_docket_id,governance_decision_digest)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                ("prior","asset-prior","another-version","artifact","a"*64,"prior-review",
                 "[]","{}","b"*64,"FGT","n"*32,"2026-11-01T00:00:00Z",
                 "OWNER_RELEASE_APPROVED_NOT_PUBLISHED","ratified:release-1","d"*64))
        with self.assertRaises(ReleaseReadinessError):
            self.service.approve(owner_session="owner",version_id="pv-"+"1"*32,
                review_case_id="ar-1",rights_evidence_refs=["rights:1"],
                release_manifest=self.manifest,governance_docket_id="ratified:release-1")

    def test_legacy_approval_table_migrates_without_losing_existing_rows(self):
        legacy_db=Path(self.tmp.name)/"legacy.sqlite3"
        with sqlite3.connect(legacy_db) as db:
            db.execute("""CREATE TABLE owner_release_approvals (
                approval_id TEXT PRIMARY KEY,asset_id TEXT NOT NULL,version_id TEXT NOT NULL,
                artifact_ref TEXT NOT NULL,artifact_sha256 TEXT NOT NULL,review_case_id TEXT NOT NULL,
                rights_evidence_json TEXT NOT NULL,release_manifest_json TEXT NOT NULL,
                release_manifest_sha256 TEXT NOT NULL,owner_id TEXT NOT NULL,
                owner_session_nonce TEXT NOT NULL,approved_at TEXT NOT NULL,status TEXT NOT NULL)""")
            db.execute("""INSERT INTO owner_release_approvals VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                ("legacy","asset","version","artifact","a"*64,"review","[]","{}","b"*64,
                 "FGT","nonce","2026-11-01T00:00:00Z","OWNER_RELEASE_APPROVED_NOT_PUBLISHED"))
        ReleaseReadinessService(database=legacy_db,product_lifecycle=FakeLifecycle(legacy_db),
            asset_review=FakeReview(legacy_db),owner_sessions=FakeOwner(legacy_db),owner_id="FGT",
            artifact_store=FakeArtifacts(),governance=FakeGovernance(legacy_db))
        with sqlite3.connect(legacy_db) as db:
            columns={row[1] for row in db.execute("PRAGMA table_info(owner_release_approvals)")}
            row=db.execute("SELECT approval_id,status FROM owner_release_approvals WHERE approval_id='legacy'").fetchone()
        self.assertIn("governance_docket_id",columns)
        self.assertIn("governance_decision_digest",columns)
        self.assertEqual(row,("legacy","OWNER_RELEASE_APPROVED_NOT_PUBLISHED"))


if __name__ == "__main__":
    unittest.main()
