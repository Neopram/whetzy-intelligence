import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def _revoke_owner_after_preflight(self, token):
        original=self.owner_sessions.verify
        def verify(value,*,_connection=None):
            identity=original(value,_connection=_connection)
            if value==token and _connection is None:
                self.owner_sessions.revoke(value)
            return identity
        return verify

    def _revoke_agent_after_preflight(self, authority, token):
        original=authority.verify
        def verify(value,*,_connection=None):
            result=original(value,_connection=_connection)
            if value==token and _connection is None:
                authority.revoke_session(value)
            return result
        return verify

    def test_owner_authority_must_share_commercial_evidence_database(self):
        other_db=Path(self.temp.name)/"other-owner.sqlite"
        other_owner=OwnerSessionAuthority(b"x"*32,other_db,owner_id="FGT")
        with self.assertRaises(ValueError):
            CommercialEvidenceService(self.ledger,owner_sessions=other_owner,
                runtime_sessions=self.runtime_sessions,owner_id="FGT")

    def test_runtime_authority_must_share_commercial_evidence_database(self):
        other_db=Path(self.temp.name)/"other-runtime.sqlite"
        other_runtime=SessionAuthority(b"y"*32,[
            AgentPrincipal("researcher","research-v1",("research-ventures",),("source-evaluation",))
        ],database=other_db)
        with self.assertRaises(ValueError):
            CommercialEvidenceService(self.ledger,owner_sessions=self.owner_sessions,
                runtime_sessions=other_runtime,owner_id="FGT")

    def test_owner_revocation_between_preflight_and_experiment_creation_is_fenced(self):
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(CommercialServiceDenied):
                self.service.create_experiment(owner_token=token,experiment_id="exp-revoked",
                    venture_id="venture-001",title="Revoked",hypothesis="No bypass",
                    target_buyer="Training providers",metric="qualified_problem_count",
                    cohort="Public cohort",stop_rule="Stop on missing evidence")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_experiments WHERE experiment_id='exp-revoked'").fetchone()[0],0)

    def test_owner_revocation_between_preflight_and_experiment_approval_is_fenced(self):
        self.service.create_experiment(owner_token=self.owner_token,experiment_id="exp-approve-race",
            venture_id="venture-001",title="Approval race",hypothesis="No bypass",
            target_buyer="Training providers",metric="qualified_problem_count",
            cohort="Public cohort",stop_rule="Stop on missing evidence")
        self.service.define_experiment_plan(owner_token=self.owner_token,experiment_id="exp-approve-race",
            sample_plan={"minimum_sample_size":2,"maximum_sample_size":4,"cohort_ref":"cohort:race"},
            stop_rule={"metric_key":"qualified_problem_count","operator":"LT","threshold":2})
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(CommercialServiceDenied):
                self.service.approve_experiment(owner_token=token,experiment_id="exp-approve-race",
                    approval_ref="approval:revoked")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT state FROM commercial_experiments WHERE experiment_id='exp-approve-race'").fetchone()[0],"DRAFT")

    def test_agent_revocation_between_preflight_and_buyer_registration_is_fenced(self):
        token=self.runtime_sessions.issue("researcher")
        with patch.object(self.runtime_sessions,"verify",side_effect=self._revoke_agent_after_preflight(self.runtime_sessions,token)):
            with self.assertRaises(CommercialServiceDenied):
                self.service.register_buyer(agent_token=token,experiment_id="exp-001",
                    buyer_ref="buyer:revoked",consent_ref="consent:revoked")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_buyers WHERE buyer_ref='buyer:revoked'").fetchone()[0],0)

    def test_agent_revocation_between_preflight_and_evidence_write_is_fenced(self):
        token=self.runtime_sessions.issue("researcher")
        with patch.object(self.runtime_sessions,"verify",side_effect=self._revoke_agent_after_preflight(self.runtime_sessions,token)):
            with self.assertRaises(CommercialServiceDenied):
                self.service.record_evidence(agent_token=token,experiment_id="exp-001",
                    evidence_type="PUBLIC_DEMAND_SIGNAL",source_ref="demand:revoked",
                    source_sha256="e"*64)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_evidence WHERE source_ref='demand:revoked'").fetchone()[0],0)

    def test_reviewer_revocation_between_preflight_and_evidence_review_is_fenced(self):
        evidence=self.service.record_evidence(agent_token=self.researcher_token,
            experiment_id="exp-001",evidence_type="PUBLIC_DEMAND_SIGNAL",
            source_ref="demand:review-race",source_sha256="f"*64)
        token=self.runtime_sessions.issue("reviewer")
        with patch.object(self.runtime_sessions,"verify",side_effect=self._revoke_agent_after_preflight(self.runtime_sessions,token)):
            with self.assertRaises(CommercialServiceDenied):
                self.service.review_evidence(agent_token=token,evidence_id=evidence["evidence_id"],
                    review_state="SOURCE_REFERENCE_REVIEWED",confidence=0.8,
                    rationale_ref="review:revoked")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_evidence_reviews WHERE evidence_id=?",
                (evidence["evidence_id"],)).fetchone()[0],0)

    def test_agent_identity_is_derived_from_session_not_caller_input(self):
        buyer = self.service.register_buyer(
            agent_token=self.researcher_token, experiment_id="exp-001",
            buyer_ref="buyer:anon-001", consent_ref="consent:001",
        )
        self.assertEqual(buyer["buyer_ref"], "buyer:anon-001")
        with sqlite3.connect(self.database) as db:
            row = db.execute(
                "SELECT recorded_by FROM commercial_buyers WHERE buyer_ref=?",
                ("buyer:anon-001",),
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

    def test_owner_revocation_between_preflight_and_metrics_read_is_fenced(self):
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(CommercialServiceDenied):
                self.service.metrics(experiment_id="exp-001",owner_token=token)

    def test_agent_revocation_between_preflight_and_metrics_read_is_fenced(self):
        token=self.runtime_sessions.issue("researcher")
        with patch.object(self.runtime_sessions,"verify",
                          side_effect=self._revoke_agent_after_preflight(self.runtime_sessions,token)):
            with self.assertRaises(CommercialServiceDenied):
                self.service.metrics(experiment_id="exp-001",agent_token=token)

    def test_metrics_use_the_same_active_transaction_as_actor_revalidation(self):
        original=self.ledger.metrics
        observed=[]
        def metrics(experiment_id,*,_connection=None):
            self.assertIsNotNone(_connection)
            self.assertTrue(_connection.in_transaction)
            observed.append(_connection)
            return original(experiment_id,_connection=_connection)
        with patch.object(self.ledger,"metrics",side_effect=metrics):
            self.service.metrics(experiment_id="exp-001",owner_token=self.owner_token)
            self.service.metrics(experiment_id="exp-001",agent_token=self.researcher_token)
        self.assertEqual(len(observed),2)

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
