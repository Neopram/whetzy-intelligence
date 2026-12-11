import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from wi.commercial_evidence import CommercialEvidenceError, CommercialEvidenceLedger
from wi.experiment_governance import ExperimentGovernanceDenied
from wi.commercial_service import CommercialEvidenceService
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority


class ExperimentGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite"
        self.events = EventLedger(self.database)
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.database, owner_id="FGT")
        self.owner_token = self.owner_sessions.issue()
        principals = [
            AgentPrincipal("researcher", "research-v1", ("research-ventures",), ("source-evaluation", "market-research")),
        ]
        self.runtime_sessions = SessionAuthority(b"r" * 32, principals, database=self.database)
        self.researcher_token = self.runtime_sessions.issue("researcher")
        self.ledger = CommercialEvidenceLedger(self.database, owner_id="FGT")
        self.service = CommercialEvidenceService(
            self.ledger, owner_sessions=self.owner_sessions,
            runtime_sessions=self.runtime_sessions, owner_id="FGT",
        )
        self.service.create_experiment(
            owner_token=self.owner_token, experiment_id="exp-governed", venture_id="venture-1",
            title="Demand validation", hypothesis="At least two qualified problems exist in the target cohort",
            target_buyer="Training providers", metric="qualified_problem_count",
            cohort="Publicly identified training providers", stop_rule="Stop below two qualified problems",
        )
        self.plan = self.service.define_experiment_plan(
            owner_token=self.owner_token, experiment_id="exp-governed",
            sample_plan={"minimum_sample_size": 2, "maximum_sample_size": 4, "cohort_ref": "cohort:training-providers"},
            stop_rule={"metric_key": "qualified_problem_count", "operator": "LT", "threshold": 2},
            budget_ceiling_minor=0,
        )
        self.service.approve_experiment(
            owner_token=self.owner_token, experiment_id="exp-governed", approval_ref="approval:FGT:exp-governed",
        )
        self.service.activate_experiment(owner_token=self.owner_token, experiment_id="exp-governed")

    def _revoke_owner_after_preflight(self, token):
        original=self.owner_sessions.verify
        def verify(value,*,_connection=None):
            identity=original(value,_connection=_connection)
            if value==token and _connection is None:
                self.owner_sessions.revoke(value)
            return identity
        return verify

    def _revoke_agent_after_preflight(self, token):
        original=self.runtime_sessions.verify
        def verify(value,*,_connection=None):
            result=original(value,_connection=_connection)
            if value==token and _connection is None:
                self.runtime_sessions.revoke_session(value)
            return result
        return verify

    def record_source(self, source_ref="measurement:evidence-1"):
        return self.service.record_evidence(
            agent_token=self.researcher_token, experiment_id="exp-governed",
            evidence_type="PUBLIC_DEMAND_SIGNAL", source_ref=source_ref,
            source_sha256="a" * 64,
        )

    def test_owner_revocation_between_preflight_and_plan_write_is_fenced(self):
        self.service.create_experiment(owner_token=self.owner_token,experiment_id="exp-plan-race",
            venture_id="venture-1",title="Plan race",hypothesis="No bypass",
            target_buyer="Training providers",metric="qualified_problem_count",
            cohort="Publicly identified training providers",stop_rule="Zero budget")
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(ExperimentGovernanceDenied):
                self.service.define_experiment_plan(owner_token=token,experiment_id="exp-plan-race",
                    sample_plan={"minimum_sample_size":2,"maximum_sample_size":4,"cohort_ref":"cohort:race"},
                    stop_rule={"metric_key":"qualified_problem_count","operator":"LT","threshold":2})
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_experiment_plans WHERE experiment_id='exp-plan-race'").fetchone()[0],0)

    def test_agent_revocation_between_preflight_and_measurement_write_is_fenced(self):
        self.record_source()
        token=self.runtime_sessions.issue("researcher")
        with patch.object(self.runtime_sessions,"verify",side_effect=self._revoke_agent_after_preflight(token)):
            with self.assertRaises(ExperimentGovernanceDenied):
                self.service.record_experiment_measurement(agent_token=token,
                    experiment_id="exp-governed",sample_size=2,
                    metric_key="qualified_problem_count",metric_value=1,
                    evidence_refs=["measurement:evidence-1"])
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_experiment_measurements WHERE experiment_id='exp-governed'").fetchone()[0],0)

    def test_owner_revocation_between_preflight_and_evaluation_write_is_fenced(self):
        self.record_source()
        self.service.record_experiment_measurement(agent_token=self.researcher_token,
            experiment_id="exp-governed",sample_size=2,metric_key="qualified_problem_count",
            metric_value=1,evidence_refs=["measurement:evidence-1"])
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(ExperimentGovernanceDenied):
                self.service.evaluate_experiment(owner_token=token,experiment_id="exp-governed")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_experiment_evaluations WHERE experiment_id='exp-governed'").fetchone()[0],0)

    def test_owner_revocation_between_preflight_and_outcome_write_is_fenced(self):
        self.record_source()
        self.service.record_experiment_measurement(agent_token=self.researcher_token,
            experiment_id="exp-governed",sample_size=2,metric_key="qualified_problem_count",
            metric_value=1,evidence_refs=["measurement:evidence-1"])
        evaluation=self.service.evaluate_experiment(owner_token=self.owner_token,experiment_id="exp-governed")
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(ExperimentGovernanceDenied):
                self.service.record_experiment_outcome(owner_token=token,
                    experiment_id="exp-governed",evaluation_id=evaluation["evaluation_id"],
                    decision="STOP",decision_ref="owner-decision:revoked")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_experiment_outcomes WHERE experiment_id='exp-governed'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT state FROM commercial_experiments WHERE experiment_id='exp-governed'").fetchone()[0],"ACTIVE")

    def test_structured_plan_is_zero_budget_and_immutable(self):
        self.assertEqual(self.plan["budget_ceiling_minor"], 0)
        self.assertEqual(self.service.experiment_governance.require_plan("exp-governed")["plan_sha256"],
                         self.plan["plan_sha256"])
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE commercial_experiment_plans SET stop_rule_json='{}' WHERE experiment_id=?",
                           ("exp-governed",))

    def test_draft_cannot_be_approved_without_structured_plan(self):
        self.service.create_experiment(
            owner_token=self.owner_token, experiment_id="exp-no-plan", venture_id="venture-1",
            title="Unplanned", hypothesis="Unknown", target_buyer="Unknown",
            metric="unknown_metric", cohort="unknown", stop_rule="Unknown",
        )
        with self.assertRaises(CommercialEvidenceError):
            self.service.approve_experiment(
                owner_token=self.owner_token, experiment_id="exp-no-plan", approval_ref="approval:missing-plan",
            )

    def test_missing_measurements_evaluate_to_unknown(self):
        result = self.service.evaluate_experiment(owner_token=self.owner_token, experiment_id="exp-governed")
        self.assertEqual(result["result"], "UNKNOWN")
        self.assertEqual(result["reason"], "NO_MEASUREMENTS_RECORDED")
        self.assertIsNone(result["sample_size"])

    def test_stop_rule_evaluation_requires_recorded_evidence_and_owner_outcome(self):
        self.record_source()
        measurement = self.service.record_experiment_measurement(
            agent_token=self.researcher_token, experiment_id="exp-governed",
            sample_size=2, metric_key="qualified_problem_count", metric_value=1,
            evidence_refs=["measurement:evidence-1"],
        )
        self.assertEqual(measurement["sample_size"], 2)
        evaluation = self.service.evaluate_experiment(owner_token=self.owner_token, experiment_id="exp-governed")
        self.assertEqual(evaluation["result"], "STOP_RECOMMENDED")
        outcome = self.service.record_experiment_outcome(
            owner_token=self.owner_token, experiment_id="exp-governed",
            evaluation_id=evaluation["evaluation_id"], decision="STOP",
            decision_ref="owner-decision:stop-exp-governed",
        )
        self.assertEqual(outcome["decision"], "STOP")
        self.assertEqual(self.ledger.metrics("exp-governed")["state"], "STOPPED")
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE commercial_experiment_outcomes SET decision='CONTINUE' WHERE outcome_id=?",
                           (outcome["outcome_id"],))

    def test_one_outcome_per_evaluation_is_enforced(self):
        self.record_source()
        self.service.record_experiment_measurement(
            agent_token=self.researcher_token, experiment_id="exp-governed",
            sample_size=2, metric_key="qualified_problem_count", metric_value=3,
            evidence_refs=["measurement:evidence-1"],
        )
        evaluation = self.service.evaluate_experiment(owner_token=self.owner_token, experiment_id="exp-governed")
        self.assertEqual(evaluation["result"], "CONTINUE")
        self.service.record_experiment_outcome(
            owner_token=self.owner_token, experiment_id="exp-governed",
            evaluation_id=evaluation["evaluation_id"], decision="CONTINUE",
            decision_ref="owner-decision:continue-1",
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.service.record_experiment_outcome(
                owner_token=self.owner_token, experiment_id="exp-governed",
                evaluation_id=evaluation["evaluation_id"], decision="CONTINUE",
                decision_ref="owner-decision:continue-duplicate",
            )

    def test_measurement_rejects_unknown_evidence_and_non_monotonic_samples(self):
        with self.assertRaises(CommercialEvidenceError):
            self.service.record_experiment_measurement(
                agent_token=self.researcher_token, experiment_id="exp-governed",
                sample_size=2, metric_key="qualified_problem_count", metric_value=1,
                evidence_refs=["missing:evidence"],
            )
        self.record_source()
        self.service.record_experiment_measurement(
            agent_token=self.researcher_token, experiment_id="exp-governed",
            sample_size=2, metric_key="qualified_problem_count", metric_value=1,
            evidence_refs=["measurement:evidence-1"],
        )
        with self.assertRaises(CommercialEvidenceError):
            self.service.record_experiment_measurement(
                agent_token=self.researcher_token, experiment_id="exp-governed",
                sample_size=2, metric_key="qualified_problem_count", metric_value=1,
                evidence_refs=["measurement:evidence-1"],
            )

    def test_budget_overrun_without_measurements_recommends_stop(self):
        self.service.record_evidence(
            owner_token=self.owner_token, experiment_id="exp-governed",
            evidence_type="INFRASTRUCTURE_COST", source_ref="cost:unexpected",
            source_sha256="b" * 64, amount_minor=1, currency="EUR",
        )
        result = self.service.evaluate_experiment(owner_token=self.owner_token, experiment_id="exp-governed")
        self.assertEqual(result["result"], "STOP_RECOMMENDED")
        self.assertEqual(result["reason"], "ZERO_BUDGET_CEILING_EXCEEDED")

    def test_ambiguous_evidence_reference_is_rejected(self):
        self.record_source()
        self.service.record_evidence(
            agent_token=self.researcher_token, experiment_id="exp-governed",
            evidence_type="OTHER", source_ref="measurement:evidence-1",
            source_sha256="b" * 64,
        )
        with self.assertRaises(CommercialEvidenceError):
            self.service.record_experiment_measurement(
                agent_token=self.researcher_token, experiment_id="exp-governed",
                sample_size=2, metric_key="qualified_problem_count", metric_value=1,
                evidence_refs=["measurement:evidence-1"],
            )

    def test_nonzero_budget_and_unapproved_measurement_are_rejected(self):
        with self.assertRaises(CommercialEvidenceError):
            self.service.experiment_governance.define_plan(
                owner_token=self.owner_token, experiment_id="exp-governed",
                sample_plan={"minimum_sample_size": 1, "maximum_sample_size": 2, "cohort_ref": "cohort:1"},
                stop_rule={"metric_key": "qualified_problem_count", "operator": "LT", "threshold": 1},
                budget_ceiling_minor=1,
            )


if __name__ == "__main__":
    unittest.main()
