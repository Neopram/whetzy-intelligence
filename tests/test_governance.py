import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.governance import CouncilGovernance

class GovernanceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); root=Path(self.temp.name)
        self.gov=CouncilGovernance(root/"gov.db",EventLedger(root/"events.db"),owner_id="owner")
        for c in ("whetzy","financial"):
            self.gov.add_member(council=c,agent_id="member-a",seat_type="councillor",voting=True,actor_id="owner")
            self.gov.add_member(council=c,agent_id="member-b",seat_type="councillor",voting=True,actor_id="owner")
    def tearDown(self): self.temp.cleanup()
    def test_wi_is_permanent_and_cannot_be_removed(self):
        for c in ("whetzy","financial"):
            with self.assertRaises(PermissionError):
                self.gov.remove_member(council=c,agent_id="WI",actor_id="owner")
    def test_director_requires_both_councils_and_owner(self):
        self.gov.propose_director_challenge(challenge_id="e1",candidate_id="candidate-x",assessment_ref="assessment:verified-1",
            evidence_refs=["artifact:portfolio"],actor_id="candidate-x")
        for c in ("whetzy","financial"):
            self.gov.vote(challenge_id="e1",council=c,voter_id="WI",vote="SUPPORT",rationale_ref="review:wi")
            self.gov.vote(challenge_id="e1",council=c,voter_id="member-a",vote="SUPPORT",rationale_ref="review:a")
        with self.assertRaises(PermissionError):
            self.gov.ratify_director(challenge_id="e1",owner_id="other",decision="RATIFY",rationale_ref="decision")
        self.gov.ratify_director(challenge_id="e1",owner_id="owner",decision="RATIFY",rationale_ref="decision:owner")
    def test_nonmember_cannot_vote(self):
        self.gov.propose_director_challenge(challenge_id="e2",candidate_id="candidate-x",
            assessment_ref="assessment:verified-e2",evidence_refs=["artifact:portfolio"],actor_id="candidate-x")
        with self.assertRaises(PermissionError):
            self.gov.vote(challenge_id="e2",council="whetzy",voter_id="unknown",vote="SUPPORT",rationale_ref="x")

if __name__ == "__main__": unittest.main()
