import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.business_studio import BusinessStudioDenied, BusinessStudioWorkspace
from wi.owner_auth import OwnerSessionAuthority


class BusinessStudioWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite"
        self.sessions = OwnerSessionAuthority(b"b" * 32, self.database, owner_id="FGT")
        self.token = self.sessions.issue()
        with sqlite3.connect(self.database) as db:
            db.executescript("""
                CREATE TABLE institutional_assets(
                    asset_id TEXT,asset_type TEXT,name TEXT,owner_id TEXT,purpose TEXT,
                    lifecycle_state TEXT,metadata_json TEXT,metadata_sha256 TEXT,approval_ref TEXT,
                    created_at TEXT,updated_at TEXT,last_verified_at TEXT,version INTEGER
                );
                INSERT INTO institutional_assets VALUES(
                    'asset-1','SOFTWARE','Local tool','FGT','internal','APPROVED','{}','hash',
                    'approval:1','2026-11-25T09:00:00Z','2026-11-25T09:10:00Z',NULL,1
                );
                CREATE TABLE ventures(
                    venture_id TEXT,title TEXT,problem_statement TEXT,evidence_refs_json TEXT,
                    validation_plan TEXT,prototype_ref TEXT,audit_ref TEXT,cost_ceiling_eur REAL,
                    stage TEXT,created_by TEXT,updated_at TEXT
                );
                INSERT INTO ventures VALUES(
                    'venture-1','Local product','Problem','[]',NULL,NULL,NULL,0,'DISCOVERED',
                    'FGT','2026-11-25T09:00:00Z'
                );
                CREATE TABLE asset_development_plans(
                    plan_id TEXT,asset_id TEXT,asset_version INTEGER,owner_id TEXT,status TEXT,
                    plan_json TEXT,plan_sha256 TEXT,created_at TEXT,updated_at TEXT
                );
                INSERT INTO asset_development_plans VALUES(
                    'plan-1','asset-1',1,'FGT','PLANNED','{}','plan-hash',
                    '2026-11-25T09:00:00Z','2026-11-25T09:00:00Z'
                );
                CREATE TABLE product_versions(
                    version_id TEXT,asset_id TEXT,product_version TEXT,asset_registry_version INTEGER,
                    development_plan_id TEXT,artifact_ref TEXT,artifact_sha256 TEXT,metadata_json TEXT,
                    metadata_sha256 TEXT,owner_id TEXT,recorded_at TEXT
                );
                INSERT INTO product_versions VALUES(
                    'version-1','asset-1','1.0.0',1,'plan-1','private://artifact','artifact-hash',
                    '{}','metadata-hash','FGT','2026-11-25T09:00:00Z'
                );
                CREATE TABLE asset_review_cases(
                    case_id TEXT,asset_id TEXT,version_id TEXT,product_version TEXT,artifact_ref TEXT,
                    artifact_sha256 TEXT,author_id TEXT,authorship_evidence_json TEXT,
                    source_metadata_sha256 TEXT,opening_evidence_json TEXT,status TEXT,created_at TEXT
                );
                CREATE TABLE asset_review_decisions(
                    decision_id TEXT,case_id TEXT,category TEXT,reviewer_id TEXT,clearance TEXT,
                    decision TEXT,evidence_json TEXT,findings_json TEXT,rationale TEXT,payload_sha256 TEXT,
                    created_at TEXT
                );
                CREATE TABLE owner_release_approvals(
                    approval_id TEXT,asset_id TEXT,version_id TEXT,artifact_ref TEXT,artifact_sha256 TEXT,
                    review_case_id TEXT,rights_evidence_json TEXT,release_manifest_json TEXT,
                    release_manifest_sha256 TEXT,owner_id TEXT,owner_session_nonce TEXT,approved_at TEXT,status TEXT
                );
                INSERT INTO owner_release_approvals VALUES(
                    'release-1','asset-1','version-1','private://artifact','artifact-hash','review-1',
                    '{}','{}','manifest-hash','FGT','nonce','2026-11-25T09:20:00Z',
                    'OWNER_RELEASE_APPROVED_NOT_PUBLISHED'
                );
                CREATE TABLE commercial_offers(
                    offer_id TEXT,offer_revision INTEGER,previous_offer_id TEXT,asset_id TEXT,version_id TEXT,
                    release_approval_id TEXT,product_type TEXT,title TEXT,description TEXT,currency TEXT,
                    amount_minor INTEGER,billing_interval TEXT,fulfillment_type TEXT,fulfillment_ref TEXT,
                    terms_ref TEXT,support_policy_ref TEXT,owner_id TEXT,created_at TEXT
                );
                INSERT INTO commercial_offers VALUES(
                    'offer-1',1,NULL,'asset-1','version-1','release-1','DIGITAL','Local product',
                    'Draft','EUR',0,'ONE_TIME','MANUAL','fulfillment:1','terms:1','support:1','FGT',
                    '2026-11-25T09:30:00Z'
                );
                CREATE TABLE commercial_channels(
                    channel_id TEXT,channel_type TEXT,provider_name TEXT,legal_entity_ref TEXT,
                    jurisdiction TEXT,currency TEXT,evidence_json TEXT,owner_id TEXT,created_at TEXT
                );
                INSERT INTO commercial_channels VALUES(
                    'channel-1','FIRST_PARTY','Local draft','entity:unknown','EU','EUR','{}','FGT',
                    '2026-11-25T09:40:00Z'
                );
                CREATE TABLE commercial_channel_listings(
                    listing_id TEXT,channel_id TEXT,offer_id TEXT,offer_revision INTEGER,status TEXT
                );
                INSERT INTO commercial_channel_listings VALUES('listing-1','channel-1','offer-1',1,'PREPARED_NOT_PUBLISHED');
                CREATE TABLE commercial_subscriptions(
                    subscription_id TEXT,order_id TEXT,provider TEXT,provider_subscription_ref TEXT,
                    offer_id TEXT,currency TEXT,amount_minor INTEGER,interval TEXT,status TEXT,
                    current_period_end TEXT,created_at TEXT,updated_at TEXT
                );
                CREATE TABLE support_cases(
                    case_id TEXT,customer_ref_hash TEXT,order_id TEXT,category TEXT,severity TEXT,
                    status TEXT,summary TEXT,created_at TEXT,updated_at TEXT
                );
                INSERT INTO support_cases VALUES(
                    'support-1','aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                    NULL,'PRIVACY','HIGH','OPEN','private customer details must not appear',
                    '2026-11-25T09:50:00Z','2026-11-25T09:50:00Z'
                );
            """)
        self.workspace = BusinessStudioWorkspace(
            self.database, owner_sessions=self.sessions, owner_id="FGT",
        )

    def test_revoked_owner_session_cannot_read_business_studio(self):
        self.sessions.revoke(self.token)
        with self.assertRaises(BusinessStudioDenied):
            self.workspace.snapshot(owner_token=self.token)

    def test_owner_authority_must_share_business_studio_database(self):
        other = OwnerSessionAuthority(
            b"x" * 32, Path(self.temp.name) / "other.sqlite", owner_id="FGT",
        )
        with self.assertRaises(ValueError):
            BusinessStudioWorkspace(self.database, owner_sessions=other, owner_id="FGT")

    def test_owner_projection_reuses_canonical_studio_records_and_never_claims_publication(self):
        result = self.workspace.snapshot(owner_token=self.token)
        self.assertTrue(result["read_only"])
        self.assertEqual(result["counts"]["assets"], 1)
        self.assertEqual(result["counts"]["ventures"], 1)
        self.assertEqual(result["counts"]["development_plans"], 1)
        self.assertEqual(result["counts"]["product_versions"], 1)
        self.assertEqual(result["counts"]["release_approvals_not_published"], 1)
        self.assertEqual(result["counts"]["offers"], 1)
        self.assertEqual(result["counts"]["channel_listings"], 1)
        self.assertEqual(result["counts"]["support_cases_escalation_required"], 1)
        self.assertEqual(result["release_approvals"][0]["status"], "OWNER_RELEASE_APPROVED_NOT_PUBLISHED")
        self.assertNotIn("summary", result["support_cases"][0])
        self.assertNotIn("customer_ref_hash", result["support_cases"][0])
        self.assertEqual(result["marketplace"]["status"], "FOUNDATIONS_IMPLEMENTED_NOT_OPERATIONAL")
        self.assertEqual(result["marketplace"]["external_provider_identities"], 0)
        self.assertEqual(result["marketplace"]["scoped_jobs"], 0)
        self.assertEqual(result["marketplace"]["w5_settlement_evidence_records"], 0)
        self.assertFalse(result["controls"]["external_provider_authentication_enabled"])
        self.assertFalse(result["controls"]["job_activation_enabled"])
        self.assertFalse(result["controls"]["external_provider_onboarding_enabled"])
        self.assertFalse(result["controls"]["public_listing_enabled"])
        self.assertFalse(result["controls"]["financial_actions_enabled"])

    def test_workspace_requires_fgt_session_and_bounded_limit(self):
        with self.assertRaises(BusinessStudioDenied):
            self.workspace.snapshot(owner_token="invalid")
        with self.assertRaises(ValueError):
            self.workspace.snapshot(owner_token=self.token, limit=0)

    def test_workspace_tolerates_empty_canonical_database(self):
        empty = Path(self.temp.name) / "empty.sqlite"
        sessions = OwnerSessionAuthority(b"e" * 32, empty, owner_id="FGT")
        result = BusinessStudioWorkspace(empty, owner_sessions=sessions).snapshot(
            owner_token=sessions.issue()
        )
        self.assertEqual(result["counts"]["assets"], 0)
        self.assertEqual(result["marketplace"]["status"], "FOUNDATIONS_IMPLEMENTED_NOT_OPERATIONAL")


if __name__ == "__main__":
    unittest.main()
