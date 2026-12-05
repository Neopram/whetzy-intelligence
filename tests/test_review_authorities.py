import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from wi.review_authorities import OwnerGrantedReviewerAuthority, RuntimeArtifactAuthorshipAuthority
from wi.asset_review import AssetReviewUnavailable
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority


class FakeOwner:
    def __init__(self, database):
        self.database = database

    def verify(self, token, *, _connection=None):
        if token != "owner":
            raise PermissionError("bad owner session")
        return SimpleNamespace(owner_id="FGT")


class FakeRuntime:
    def __init__(self, database):
        self.database = database

    def verify(self, token, *, _connection=None):
        if token not in {"agent-a", "agent-b"}:
            raise PermissionError("bad runtime session")
        return {}, SimpleNamespace(agent_id=token)


class ReviewAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "wi.sqlite")
        self.auth = OwnerGrantedReviewerAuthority(
            self.db, owner_sessions=FakeOwner(self.db), runtime_sessions=FakeRuntime(self.db), owner_id="FGT")

    def tearDown(self):
        self.tmp.cleanup()

    def grant(self, agent="agent-a", categories=None, scopes=None):
        return self.auth.grant(owner_session="owner", reviewer_session=agent,
            categories=categories or ["FUNCTIONAL"], asset_scopes=scopes or ["asset-1"],
            clearance="ASSURANCE-L1", approval_evidence_ref="owner-decision:42")

    def test_missing_authority_database_is_rejected(self):
        with self.assertRaises(ValueError):
            OwnerGrantedReviewerAuthority(
                self.db, owner_sessions=object(), runtime_sessions=FakeRuntime(self.db), owner_id="FGT")

    def test_owner_grant_and_live_session_resolve_reviewer(self):
        self.grant()
        resolved = self.auth.resolve_reviewer("agent-a")
        self.assertEqual("agent-a", resolved.reviewer_id)
        self.assertEqual(("FUNCTIONAL",), resolved.eligible_categories)
        self.assertEqual(("asset-1",), resolved.asset_scopes)

    def test_invalid_owner_cannot_grant(self):
        with self.assertRaises(PermissionError):
            self.auth.grant(owner_session="bad", reviewer_session="agent-a",
                categories=["SECURITY"], asset_scopes=["asset-1"], clearance="L2",
                approval_evidence_ref="owner-decision:1")

    def test_wildcard_scope_is_prohibited(self):
        with self.assertRaises(ValueError):
            self.grant(scopes=["*"])

    def test_revocation_is_immediate_and_append_only(self):
        grant_id = self.grant()
        self.auth.revoke(owner_session="owner", grant_id=grant_id, reason="reviewer rotated")
        with self.assertRaises(Exception):
            self.auth.resolve_reviewer("agent-a")
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE reviewer_grants SET clearance='ROOT'")

    def test_conflicting_clearance_grants_fail_closed(self):
        self.grant(categories=["FUNCTIONAL"])
        self.auth.grant(owner_session="owner", reviewer_session="agent-a",
            categories=["SECURITY"], asset_scopes=["asset-1"], clearance="ASSURANCE-L2",
            approval_evidence_ref="owner-decision:43")
        with self.assertRaises(Exception):
            self.auth.resolve_reviewer("agent-a")


    def test_conflicting_asset_scopes_fail_closed(self):
        self.grant(categories=["FUNCTIONAL"], scopes=["asset-1"])
        self.auth.grant(owner_session="owner", reviewer_session="agent-a",
            categories=["SECURITY"], asset_scopes=["asset-2"], clearance="ASSURANCE-L1",
            approval_evidence_ref="owner-decision:44")
        with self.assertRaises(Exception):
            self.auth.resolve_reviewer("agent-a")

    def test_artifact_ref_must_match_hash(self):
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE runtime_runs(
                run_id TEXT, agent_id TEXT, artifact_ref TEXT, artifact_hash TEXT, created_at TEXT)""")
        with self.assertRaises(Exception):
            RuntimeArtifactAuthorshipAuthority(self.db).resolve_author(
                version_id="pv-2", artifact_ref="sha256:"+"b"*64, artifact_sha256="a"*64)

    def test_authorship_requires_exact_runtime_artifact_record(self):
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE runtime_runs(
                run_id TEXT, agent_id TEXT, artifact_ref TEXT, artifact_hash TEXT, created_at TEXT)""")
            db.execute("INSERT INTO runtime_runs VALUES(?,?,?,?,?)",
                ("run-1","agent-a","sha256:"+"a"*64,"a"*64,"2026-11-24T00:00:00Z"))
        result = RuntimeArtifactAuthorshipAuthority(self.db).resolve_author(
            version_id="pv-1", artifact_ref="sha256:"+"a"*64, artifact_sha256="a"*64)
        self.assertEqual("agent-a", result.author_id)
        self.assertEqual(("runtime-run:run-1",), result.evidence_refs)



class TransactionBoundResearchReviewerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "shared.sqlite")
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.db, owner_id="FGT")
        self.runtime_sessions = SessionAuthority(
            b"r" * 32, [AgentPrincipal("researcher-1", "v1", ("research",), ("review",))],
            self.db)
        self.owner_token = self.owner_sessions.issue()
        self.reviewer_token = self.runtime_sessions.issue("researcher-1")
        self.auth = OwnerGrantedReviewerAuthority(
            self.db, owner_sessions=self.owner_sessions,
            runtime_sessions=self.runtime_sessions, owner_id="FGT")
        self.grant_id = self.auth.grant(
            owner_session=self.owner_token, reviewer_session=self.reviewer_token,
            categories=["RESEARCH"], asset_scopes=["claim:claim-9"],
            clearance="ASSURANCE-L1", approval_evidence_ref="owner-decision:research-9")

    def tearDown(self):
        self.tmp.cleanup()

    def test_research_reviewer_is_verified_inside_callers_transaction(self):
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN IMMEDIATE")
            reviewer = self.auth.verify_reviewer_in_transaction(
                self.reviewer_token, category="RESEARCH", scope="claim:claim-9", _connection=db)
            self.assertTrue(db.in_transaction)
            self.assertEqual("researcher-1", reviewer.reviewer_id)
            self.assertEqual(("RESEARCH",), reviewer.eligible_categories)
            self.assertEqual(("claim:claim-9",), reviewer.asset_scopes)

    def test_wrong_category_and_scope_fail_closed(self):
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaises(AssetReviewUnavailable):
                self.auth.verify_reviewer_in_transaction(
                    self.reviewer_token, category="SECURITY", scope="claim:claim-9", _connection=db)
            with self.assertRaises(Exception):
                self.auth.verify_reviewer_in_transaction(
                    self.reviewer_token, category="RESEARCH", scope="claim:other", _connection=db)

    def test_revoked_runtime_session_fails_inside_same_transaction(self):
        self.runtime_sessions.revoke_session(self.reviewer_token)
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaises(PermissionError):
                self.auth.verify_reviewer_in_transaction(
                    self.reviewer_token, category="RESEARCH", scope="claim:claim-9", _connection=db)

    def test_revoked_owner_cannot_create_reviewer_grant(self):
        self.owner_sessions.revoke(self.owner_token)
        with self.assertRaises(Exception):
            self.auth.grant(owner_session=self.owner_token, reviewer_session=self.reviewer_token,
                categories=["RESEARCH"], asset_scopes=["claim:claim-10"],
                clearance="ASSURANCE-L1", approval_evidence_ref="owner-decision:research-10")

if __name__ == "__main__":
    unittest.main()
