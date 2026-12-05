import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.commercial_workspace import CommercialOpportunityWorkspace, CommercialWorkspaceDenied
from wi.owner_auth import OwnerSessionAuthority


class CommercialOpportunityWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite"
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.database, owner_id="FGT")
        self.owner_token = self.owner_sessions.issue()
        with sqlite3.connect(self.database) as db:
            db.executescript("""
                CREATE TABLE opportunity_records(
                    opportunity_id TEXT,category TEXT,title TEXT,jurisdiction TEXT,
                    source_ref TEXT,source_sha256 TEXT,evidence_refs_json TEXT,
                    discovered_at TEXT,expires_at TEXT,created_by TEXT,created_at TEXT
                );
                CREATE TABLE opportunity_review_events(
                    event_id INTEGER PRIMARY KEY,opportunity_id TEXT,state TEXT,
                    actor_id TEXT,decision_ref TEXT,matrix_json TEXT,created_at TEXT
                );
                INSERT INTO opportunity_records VALUES(
                    'opp-001','GRANT','Research grant','EU','source:1','aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                    '["source:1"]','2026-11-25T08:00:00+00:00','2027-01-01T00:00:00+00:00','research-agent','2026-11-25T08:00:00+00:00'
                );
                INSERT INTO opportunity_review_events VALUES(
                    1,'opp-001','ELIGIBLE','FGT','eligibility:1','{}','2026-11-25T08:10:00+00:00'
                );
                CREATE TABLE commercial_quotes(
                    quote_id TEXT,offer_id TEXT,offer_revision INTEGER,buyer_ref_hash TEXT,
                    currency TEXT,amount_minor INTEGER,expires_at TEXT,created_at TEXT
                );
                CREATE TABLE commercial_quote_events(
                    quote_event_id TEXT,quote_id TEXT,event_type TEXT,evidence_ref TEXT,
                    actor_id TEXT,occurred_at TEXT
                );
                INSERT INTO commercial_quotes VALUES(
                    'quote-001','offer-1',1,'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
                    'EUR',1999,'2027-01-01T00:00:00+00:00','2026-11-25T08:15:00+00:00'
                );
                INSERT INTO commercial_quote_events VALUES(
                    'qe-1','quote-001','OWNER_APPROVED_NOT_SENT','approval:1','FGT','2026-11-25T08:16:00+00:00'
                );
                CREATE TABLE commercial_orders(
                    order_id TEXT,quote_id TEXT,offer_id TEXT,offer_revision INTEGER,provider TEXT,
                    currency TEXT,amount_minor INTEGER,status TEXT,created_at TEXT
                );
                INSERT INTO commercial_orders VALUES(
                    'order-001','quote-001','offer-1',1,'none','EUR',1999,'PENDING_PAYMENT','2026-11-25T08:17:00+00:00'
                );
                CREATE TABLE commercial_settlements(
                    settlement_id TEXT,order_id TEXT,provider TEXT,currency TEXT,
                    gross_minor INTEGER,fee_minor INTEGER,net_minor INTEGER,reconciled_at TEXT
                );
                INSERT INTO commercial_settlements VALUES(
                    'settlement-001','order-001','manual-record','EUR',1999,100,1899,'2026-11-25T08:30:00+00:00'
                );
                CREATE TABLE commercial_settlement_reconciliations(
                    reconciliation_id TEXT,settlement_id TEXT,statement_line_id TEXT,match_state TEXT
                );
                CREATE TABLE commercial_bank_statement_reviews(
                    statement_line_id TEXT,review_state TEXT,reviewed_at TEXT
                );
                CREATE TABLE commercial_settlement_accounting_events(
                    reconciliation_id TEXT,event_type TEXT
                );
                INSERT INTO commercial_settlement_reconciliations VALUES(
                    'recon-001','settlement-001','line-001','OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED'
                );
                INSERT INTO commercial_bank_statement_reviews VALUES(
                    'line-001','APPROVED','2026-11-25T08:35:00+00:00'
                );
                INSERT INTO commercial_settlement_accounting_events VALUES('recon-001','JOURNAL_POSTED');
                CREATE TABLE commercial_experiments(
                    experiment_id TEXT,venture_id TEXT,title TEXT,hypothesis TEXT,target_buyer TEXT,
                    metric TEXT,cohort TEXT,stop_rule TEXT,currency TEXT,max_cost_minor INTEGER,
                    state TEXT,approval_ref TEXT,created_by TEXT,created_at TEXT,updated_at TEXT
                );
                INSERT INTO commercial_experiments VALUES(
                    'exp-001','venture-1','Zero-cost demand test','Demand exists','SMB','qualified leads',
                    'EU sample','stop if threshold missed','EUR',0,'ACTIVE','approval:exp','FGT',
                    '2026-11-25T08:00:00+00:00','2026-11-25T08:00:00+00:00'
                );
                CREATE TABLE commercial_experiment_evaluations(
                    evaluation_id TEXT,experiment_id TEXT,result TEXT,reason TEXT,measurement_id TEXT,
                    sample_size INTEGER,metric_value INTEGER,plan_sha256 TEXT,snapshot_sha256 TEXT,
                    evaluated_by TEXT,created_at TEXT
                );
                INSERT INTO commercial_experiment_evaluations VALUES(
                    'eval-1','exp-001','UNKNOWN','No qualifying measurements',NULL,0,0,'plan:hash',
                    'snapshot:hash','FGT','2026-11-25T08:10:00+00:00'
                );
                CREATE TABLE commercial_experiment_outcomes(
                    outcome_id TEXT,experiment_id TEXT,evaluation_id TEXT,decision TEXT,decision_ref TEXT,
                    decided_by TEXT,created_at TEXT,outcome_sha256 TEXT
                );
                CREATE TABLE commercial_experiment_measurements(
                    measurement_id TEXT,experiment_id TEXT,sample_size INTEGER,metric_key TEXT,metric_value INTEGER,
                    evidence_refs_json TEXT,evidence_sha256 TEXT,observed_at TEXT,recorded_by TEXT,created_at TEXT
                );
                CREATE TABLE commercial_buyers(
                    buyer_ref TEXT,experiment_id TEXT,consent_ref TEXT,pipeline_state TEXT,currency TEXT,
                    created_at TEXT,updated_at TEXT
                );
                INSERT INTO commercial_buyers VALUES(
                    'buyer-hash-1','exp-001','consent:1','QUALIFIED','EUR',
                    '2026-11-25T08:15:00+00:00','2026-11-25T08:15:00+00:00'
                );
                CREATE TABLE commercial_evidence(
                    evidence_id TEXT,experiment_id TEXT,buyer_ref TEXT,evidence_type TEXT,source_ref TEXT,
                    source_sha256 TEXT,consent_ref TEXT,amount_minor INTEGER,currency TEXT,recorded_by TEXT,
                    created_at TEXT,payload_sha256 TEXT
                );
                INSERT INTO commercial_evidence VALUES(
                    'buyer-evidence-1','exp-001','buyer-hash-1','BUYER_INTERVIEW','source:buyer:1',
                    'cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc','consent:1',NULL,'EUR',
                    'research-agent','2026-11-25T08:20:00+00:00','dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd'
                );
                CREATE TABLE commercial_evidence_reviews(
                    review_id TEXT,evidence_id TEXT,reviewer_id TEXT,reviewer_runtime_version TEXT,
                    review_state TEXT,confidence REAL,rationale_ref TEXT,created_at TEXT
                );
                INSERT INTO commercial_evidence_reviews VALUES(
                    'review-1','buyer-evidence-1','independent-reviewer','v1',
                    'SOURCE_REFERENCE_REVIEWED',0.8,'review:rationale','2026-11-25T08:30:00+00:00'
                );
                CREATE TABLE ventures(
                    venture_id TEXT,title TEXT,stage TEXT,cost_ceiling_eur REAL,
                    prototype_ref TEXT,audit_ref TEXT,updated_at TEXT
                );
                INSERT INTO ventures VALUES('venture-1','Test venture','SANDBOX_PROTOTYPE',0,'sha256:abc',NULL,'2026-11-25T08:40:00+00:00');
                CREATE TABLE governance_decision_journal(
                    entry_id TEXT,docket_id TEXT,event_type TEXT,actor_id TEXT,at TEXT,payload_json TEXT
                );
                INSERT INTO governance_decision_journal VALUES(
                    'dj-1','docket-1','IMPLEMENTATION_LINKED','FGT','2026-11-25T08:45:00+00:00','{}'
                );
                CREATE TABLE read_only_pilots(
                    pilot_id TEXT,status TEXT,principal_ids_json TEXT,capabilities_json TEXT,
                    approval_ref TEXT,created_at TEXT,completed_at TEXT,reviewer_id TEXT,owner_accepted_at TEXT
                );
                INSERT INTO read_only_pilots VALUES(
                    'pilot-1','PREPARED','["agent-a","agent-b"]','["context.read"]',
                    'approval:pilot','2026-11-25T08:50:00+00:00',NULL,NULL,NULL
                );
            """)
        self.workspace = CommercialOpportunityWorkspace(
            self.database, owner_sessions=self.owner_sessions, owner_id="FGT",
        )

    def test_revoked_owner_session_cannot_read_workspace_snapshot(self):
        self.owner_sessions.revoke(self.owner_token)
        with self.assertRaises(CommercialWorkspaceDenied):
            self.workspace.snapshot(owner_token=self.owner_token)

    def test_owner_authority_must_share_workspace_database(self):
        other = OwnerSessionAuthority(
            b"x" * 32, Path(self.temp.name) / "other.sqlite", owner_id="FGT",
        )
        with self.assertRaises(ValueError):
            CommercialOpportunityWorkspace(
                self.database, owner_sessions=other, owner_id="FGT",
            )

    def test_owner_workspace_aggregates_canonical_records_without_claiming_verified_revenue(self):
        result = self.workspace.snapshot(owner_token=self.owner_token)
        self.assertEqual(result["counts"]["opportunities"], 1)
        self.assertEqual(result["counts"]["eligible_opportunities"], 1)
        self.assertEqual(result["counts"]["approved_quotes_not_sent"], 1)
        self.assertEqual(result["counts"]["orders"], 1)
        self.assertEqual(result["counts"]["experiments"], 1)
        self.assertEqual(result["counts"]["active_experiments"], 1)
        self.assertEqual(result["counts"]["buyer_evidence_records"], 1)
        self.assertEqual(result["counts"]["buyer_evidence_reviewed"], 1)
        self.assertEqual(result["experiments"][0]["latest_evaluation"], "UNKNOWN")
        self.assertEqual(result["experiments"][0]["unit_economics_status"], "UNAVAILABLE")
        self.assertEqual(result["buyer_pipeline"]["QUALIFIED"], 1)
        self.assertEqual(result["buyer_evidence"][0]["latest_review_state"], "SOURCE_REFERENCE_REVIEWED")
        self.assertEqual(result["counts"]["payout_records"], 1)
        self.assertEqual(result["counts"]["reviewed_statement_matches"], 1)
        self.assertEqual(result["counts"]["posted_payout_transfers"], 1)
        self.assertEqual(result["payout_totals_by_currency"]["EUR"]["net_minor"], 1899)
        self.assertFalse(result["payout_records"][0]["bank_verified"])
        self.assertEqual(result["payout_records"][0]["bank_statement_review_state"], "APPROVED")
        self.assertFalse(result["controls"]["external_effects_enabled"])
        self.assertFalse(result["controls"]["financial_actions_enabled"])
        self.assertFalse(result["controls"]["bank_verified"])
        self.assertFalse(result["quotes"][0]["external_contact_performed"])
        self.assertEqual(result["read_only_pilots"][0]["status"], "PREPARED")
        self.assertFalse(result["read_only_pilots"][0]["execution_started"])

    def test_workspace_is_owner_authenticated_and_bounded(self):
        with self.assertRaises(CommercialWorkspaceDenied):
            self.workspace.snapshot(owner_token="invalid")
        with self.assertRaises(ValueError):
            self.workspace.snapshot(owner_token=self.owner_token, limit=0)

    def test_workspace_tolerates_missing_optional_registries(self):
        minimal = Path(self.temp.name) / "minimal.sqlite"
        authority = OwnerSessionAuthority(b"m" * 32, minimal, owner_id="FGT")
        service = CommercialOpportunityWorkspace(minimal, owner_sessions=authority)
        result = service.snapshot(owner_token=authority.issue())
        self.assertEqual(result["counts"]["opportunities"], 0)
        self.assertEqual(result["counts"]["payout_records"], 0)


if __name__ == "__main__":
    unittest.main()
