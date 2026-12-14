import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.commercial_evidence import CommercialEvidenceError, CommercialEvidenceLedger
from wi.commercial_service import CommercialEvidenceService, CommercialServiceDenied
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority


class CommercialEvidenceServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite"
        self.events = EventLedger(self.database)
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.database, owner_id="FGT")
        self.owner_token = self.owner_sessions.issue()
        principals = [
            AgentPrincipal("researcher", "research-v1", ("research-ventures",), ("source-evaluation",)),
            AgentPrincipal("unqualified", "unqualified-v1", ("research-ventures",), ("python",)),
            AgentPrincipal("reviewer", "review-v1", ("research-ventures",), ("source-evaluation", "review")),
        ]
        self.runtime_sessions = SessionAuthority(b"r" * 32, principals, database=self.database)
        self.researcher_token = self.runtime_sessions.issue("researcher")
        self.unqualified_token = self.runtime_sessions.issue("unqualified")
        self.reviewer_token = self.runtime_sessions.issue("reviewer")
        self.ledger = CommercialEvidenceLedger(self.database, owner_id="FGT")
        self.service = CommercialEvidenceService(
            self.ledger, owner_sessions=self.owner_sessions,
            runtime_sessions=self.runtime_sessions, owner_id="FGT",
        )
        self.service.create_experiment(
            owner_token=self.owner_token, experiment_id="exp-001", venture_id="venture-001",
            title="Research experiment", hypothesis="A defined buyer segment has a documented need",
            target_buyer="Small training providers", metric="Qualified evidence records",
            cohort="Publicly identified organizations", stop_rule="Stop if evidence quality is insufficient",
        )
        self.service.define_experiment_plan(
            owner_token=self.owner_token, experiment_id="exp-001",
            sample_plan={"minimum_sample_size": 2, "maximum_sample_size": 10, "cohort_ref": "cohort:public-training-providers"},
            stop_rule={"metric_key": "qualified_problem_count", "operator": "LT", "threshold": 2},
            budget_ceiling_minor=0,
        )
        self.service.approve_experiment(
            owner_token=self.owner_token, experiment_id="exp-001", approval_ref="owner-approval:exp-001",
        )
        self.service.activate_experiment(owner_token=self.owner_token, experiment_id="exp-001")

    def test_agent_identity_is_derived_from_session_not_caller_input(self):
        buyer = self.service.register_buyer(
            agent_token=self.researcher_token, experiment_id="exp-001",
            buyer_ref="buyer:anon-001", consent_ref="consent:001",
        )
        self.assertEqual(buyer["buyer_ref"], "buyer:anon-001")
        with sqlite3.connect(self.database) as db:
            row = db.execute(
                """SELECT actor_id FROM commercial_events
                   WHERE experiment_id=? AND event_type='BUYER_REGISTERED'
                   ORDER BY occurred_at DESC LIMIT 1""",
                ("exp-001",),
            ).fetchone()
        self.assertEqual(row[0], "researcher")
        with self.assertRaises(TypeError):
            self.service.register_buyer(
                actor_id="FGT", agent_token=self.researcher_token,
                experiment_id="exp-001", buyer_ref="buyer:spoofed",
                consent_ref="consent:002",
            )

    def test_agent_cannot_record_financial_evidence_or_approve_experiment(self):
        with self.assertRaises(PermissionError):
            self.service.record_evidence(
                agent_token=self.researcher_token, experiment_id="exp-001",
                evidence_type="PAYMENT_COLLECTED", source_ref="payment:1",
                source_sha256="a" * 64, buyer_ref=None, amount_minor=100, currency="EUR",
            )
        with self.assertRaises(TypeError):
            self.service.approve_experiment(
                agent_token=self.researcher_token, experiment_id="exp-001",
                approval_ref="forged-approval",
            )

    def test_agent_requires_both_research_department_and_competency(self):
        with self.assertRaises(CommercialServiceDenied):
            self.service.register_buyer(
                agent_token=self.unqualified_token, experiment_id="exp-001",
                buyer_ref="buyer:anon-002", consent_ref="consent:003",
            )

    def test_buyer_evidence_review_is_independent_and_not_external_verification(self):
        self.service.register_buyer(
            agent_token=self.researcher_token, experiment_id="exp-001",
            buyer_ref="buyer:anon-review", consent_ref="consent:review",
        )
        evidence = self.service.record_evidence(
            agent_token=self.researcher_token, experiment_id="exp-001",
            evidence_type="WILLINGNESS_TO_PAY", source_ref="interview:review",
            source_sha256="c" * 64, buyer_ref="buyer:anon-review",
            consent_ref="consent:review",
        )
        review = self.service.review_evidence(
            agent_token=self.reviewer_token, evidence_id=evidence["evidence_id"],
            review_state="SOURCE_REFERENCE_REVIEWED", confidence=0.8,
            rationale_ref="review:source-reference",
        )
        self.assertEqual(review["review_state"], "SOURCE_REFERENCE_REVIEWED")
        self.assertFalse(review["external_source_independently_verified"])
        with self.assertRaises(CommercialEvidenceError):
            self.service.review_evidence(
                agent_token=self.reviewer_token, evidence_id=evidence["evidence_id"],
                review_state="NEEDS_MORE_EVIDENCE", confidence=0.5,
                rationale_ref="review:duplicate",
            )

    def test_evidence_author_cannot_review_own_evidence(self):
        evidence = self.service.record_evidence(
            agent_token=self.reviewer_token, experiment_id="exp-001",
            evidence_type="PUBLIC_DEMAND_SIGNAL", source_ref="demand:own",
            source_sha256="d" * 64,
        )
        with self.assertRaises(PermissionError):
            self.service.review_evidence(
                agent_token=self.reviewer_token, evidence_id=evidence["evidence_id"],
                review_state="SOURCE_REFERENCE_REVIEWED", confidence=0.9,
                rationale_ref="review:self",
            )

    def test_exactly_one_authenticated_identity_is_required(self):
        with self.assertRaises(CommercialServiceDenied):
            self.service.metrics(experiment_id="exp-001")
        with self.assertRaises(CommercialServiceDenied):
            self.service.metrics(
                experiment_id="exp-001", owner_token=self.owner_token,
                agent_token=self.researcher_token,
            )


if __name__ == "__main__":
    unittest.main()
