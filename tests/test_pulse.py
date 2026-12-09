"""Tests for Institutional Pulse survey governance."""
import tempfile
import unittest
from unittest.mock import patch
import sqlite3
from pathlib import Path

from wi.ledger import EventLedger
from wi.pulse import InstitutionalPulse


class PulseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.db"
        self.pulse = InstitutionalPulse(self.db, EventLedger(self.db), owner_id="FGT")

    def tearDown(self):
        self.temp.cleanup()

    def test_negative_feedback_is_valid_and_small_samples_are_suppressed(self):
        self.pulse.create_survey(survey_id="s1", subject_type="wi_director",
            subject_id="WI", created_by="FGT", question="How is WI performing?",
            purpose="Improve coordination", audience="all_agents")
        self.pulse.respond(survey_id="s1", respondent_id="agent-a", sentiment="NEGATIVE",
            feedback="Missed an important dependency", score=1, evidence_refs=["mission:12"])
        summary = self.pulse.summary("s1")
        self.assertEqual(summary["sentiment_counts"]["NEGATIVE"], 1)
        self.assertIsNone(summary["mean_score"])
        self.assertFalse(summary["aggregate_publishable"])

    def test_only_fgt_can_create_owner_interface_review(self):
        with self.assertRaises(PermissionError):
            self.pulse.create_survey(survey_id="s2", subject_type="owner_interface",
                subject_id="FGT", created_by="WI", question="How is FGT doing?",
                purpose="Feedback", audience="agents")

    def test_close_preserves_responses_and_blocks_new_ones(self):
        self.pulse.create_survey(survey_id="s3", subject_type="department",
            subject_id="financial", created_by="WI", question="How is the department?",
            purpose="Review", audience="council")
        self.pulse.respond(survey_id="s3", respondent_id="a", sentiment="IMPROVEMENT",
            feedback="Improve source freshness", evidence_refs=["source:1"])
        self.pulse.close_survey(survey_id="s3", actor_id="FGT")
        with self.assertRaises(ValueError):
            self.pulse.respond(survey_id="s3", respondent_id="b",
                sentiment="POSITIVE", feedback="Good", evidence_refs=[])


    def test_ledger_failure_rolls_back_survey_creation(self):
        with patch.object(
            self.pulse.ledger, "append_in_transaction",
            side_effect=RuntimeError("injected pulse ledger failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "injected pulse ledger failure"):
                self.pulse.create_survey(
                    survey_id="atomic-create", subject_type="department",
                    subject_id="research", created_by="FGT", question="Question",
                    purpose="Purpose", audience="council",
                )
        with sqlite3.connect(self.db) as db:
            count = db.execute(
                "SELECT COUNT(*) FROM pulse_surveys WHERE survey_id='atomic-create'"
            ).fetchone()[0]
        self.assertEqual(count, 0)
        self.assertEqual(self.pulse.ledger.verify_chain()["status"], "PASS")

    def test_ledger_failure_rolls_back_response_and_close(self):
        self.pulse.create_survey(
            survey_id="atomic-response", subject_type="department",
            subject_id="research", created_by="FGT", question="Question",
            purpose="Purpose", audience="council",
        )
        with patch.object(
            self.pulse.ledger, "append_in_transaction",
            side_effect=RuntimeError("injected pulse ledger failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "injected pulse ledger failure"):
                self.pulse.respond(
                    survey_id="atomic-response", respondent_id="agent-a",
                    sentiment="NEGATIVE", feedback="Feedback",
                )
            with self.assertRaisesRegex(RuntimeError, "injected pulse ledger failure"):
                self.pulse.close_survey(survey_id="atomic-response", actor_id="FGT")
        with sqlite3.connect(self.db) as db:
            responses = db.execute(
                "SELECT COUNT(*) FROM pulse_responses WHERE survey_id='atomic-response'"
            ).fetchone()[0]
            status = db.execute(
                "SELECT status FROM pulse_surveys WHERE survey_id='atomic-response'"
            ).fetchone()[0]
        self.assertEqual(responses, 0)
        self.assertEqual(status, "OPEN")
        self.assertEqual(self.pulse.ledger.verify_chain()["status"], "PASS")

    def test_pulse_rejects_a_different_event_ledger_database(self):
        other = Path(self.temp.name) / "other.db"
        with self.assertRaisesRegex(ValueError, "share one canonical database"):
            InstitutionalPulse(self.db, EventLedger(other), owner_id="FGT")


if __name__ == "__main__":
    unittest.main()
