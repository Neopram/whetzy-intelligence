"""Tests for the research-only signal dossier approval pipeline."""
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from wi.ledger import EventLedger
from wi.signals import REQUIRED_DESKS, ResearchSignalService


class SignalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.db"
        self.service = ResearchSignalService(self.db, EventLedger(self.db), owner_id="FGT")
        now = datetime.now(timezone.utc)
        self.service.create(signal_id="sig1", instrument="EURUSD", venue="FX reference",
            horizon="intraday", thesis="Test thesis", invalidation="Break below level",
            source_asof=(now - timedelta(minutes=5)).isoformat(), data_quality_ref="dq:1",
            backtest_ref="bt:1", cost_model_ref="cost:1", risk_ref="risk:1",
            expiry_utc=(now + timedelta(hours=12)).isoformat(), created_by="researcher")
        self.service.submit_for_review(signal_id="sig1", actor_id="researcher")
        for desk in REQUIRED_DESKS:
            self.service.register_reviewer(agent_id=f"reviewer-{desk}", desk=desk,
                qualification_ref=f"qualification:{desk}", actor_id="FGT")

    def tearDown(self):
        self.temp.cleanup()

    def test_cannot_vote_before_all_specialist_reviews(self):
        with self.assertRaises(PermissionError):
            self.service.vote_chamber(signal_id="sig1", voter_id="unregistered",
                vote="APPROVE", rationale_ref="vote:1")

    def test_complete_review_and_chamber_can_present_but_not_execute(self):
        for desk in sorted(REQUIRED_DESKS):
            self.service.register_desk_reviewer(reviewer_id=f"reviewer-{desk}", desk=desk, actor_id="FGT")
            self.service.review(signal_id="sig1", desk=desk, reviewer_id=f"reviewer-{desk}",
                decision="PASS", evidence_ref=f"evidence:{desk}", rationale="Reviewed")
        chamber_members = (
            ("member-market", "market_intelligence"),
            ("member-strategy", "strategy"),
            ("member-quant", "quant"),
            ("member-risk", "risk"),
            ("member-verifier", "independent_verification"),
        )
        for member, role in chamber_members:
            self.service.register_chamber_member(member_id=member, role=role, actor_id="FGT")
        self.service.register_chamber_member(member_id="reviewer-market",
            role="market_intelligence", actor_id="FGT")
        with self.assertRaises(PermissionError):
            self.service.vote_chamber(signal_id="sig1", voter_id="reviewer-market",
                vote="APPROVE", rationale_ref="conflicted-vote")
        for index, (member, _) in enumerate(chamber_members, start=1):
            self.service.vote_chamber(signal_id="sig1", voter_id=member,
                vote="APPROVE", rationale_ref=f"vote:{index}")
        result = self.service.present_to_owner(signal_id="sig1", actor_id="WI",
            required_fraction=0.667)
        self.assertEqual(result["status"], "PRESENTED_TO_FGT")

    def test_unregistered_reviewer_cannot_approve(self):
        with self.assertRaises(PermissionError):
            self.service.review(signal_id="sig1", desk="risk", reviewer_id="unknown",
                decision="PASS", evidence_ref="risk:1", rationale="Not registered")

    def test_failure_blocks_signal(self):
        self.service.review(signal_id="sig1", desk="risk", reviewer_id="reviewer-risk",
            decision="FAIL", evidence_ref="risk:fail", rationale="Tail risk not acceptable")
        with self.assertRaises(PermissionError):
            self.service.present_to_owner(signal_id="sig1", actor_id="WI")


if __name__ == "__main__":
    unittest.main()
