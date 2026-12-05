"""Authenticated, atomic council-governance tests."""
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from wi.governance import CouncilGovernance
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.service_authorization import build_service_authorizer


class GovernanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.db"
        self.ledger = EventLedger(self.db)
        self.owner_sessions = OwnerSessionAuthority(
            b"owner-session-test-secret-32-bytes-minimum!!", self.db, owner_id="FGT"
        )
        self.owner_token = self.owner_sessions.issue()
        principals = [
            AgentPrincipal(agent, "v1", ("governance",), ("governance.vote",), clearance_level="C4", compartments=("COUNCIL-SECRET",))
            for agent in ("WI", "member-a", "member-b", "candidate-x")
        ]
        self.runtime_sessions = SessionAuthority(
            b"runtime-session-test-secret-32-bytes-minimum!!", principals, self.db
        )
        self.tokens = {p.agent_id: self.runtime_sessions.issue(p.agent_id) for p in principals}
        self.authorizer = build_service_authorizer(
            owner_sessions=self.owner_sessions, runtime_sessions=self.runtime_sessions,
            owner_id="FGT", database=str(self.db),
        )
        self.gov = CouncilGovernance(
            self.db, self.ledger, owner_id="FGT", authorize=self.authorizer
        )
        self.gov.provision_permanent_seats(actor_id="FGT", session_token=self.owner_token)
        for council in ("whetzy", "financial"):
            self.gov.add_member(
                council=council, agent_id="member-a", seat_type="councillor",
                voting=True, actor_id="FGT", session_token=self.owner_token,
            )
            self.gov.add_member(
                council=council, agent_id="member-b", seat_type="councillor",
                voting=True, actor_id="FGT", session_token=self.owner_token,
            )

    def tearDown(self):
        self.temp.cleanup()

    def test_permanent_seat_provisioning_is_idempotent(self):
        import sqlite3
        with sqlite3.connect(self.db) as db:
            before = db.execute(
                "SELECT COUNT(*) FROM ledger_events WHERE event_type='council.permanent_seat_provisioned'"
            ).fetchone()[0]
        self.gov.provision_permanent_seats(actor_id="FGT", session_token=self.owner_token)
        with sqlite3.connect(self.db) as db:
            after = db.execute(
                "SELECT COUNT(*) FROM ledger_events WHERE event_type='council.permanent_seat_provisioned'"
            ).fetchone()[0]
        self.assertEqual(after, before)

    def test_wi_is_permanent_and_cannot_be_removed(self):
        for council in ("whetzy", "financial"):
            with self.assertRaises(PermissionError):
                self.gov.remove_member(
                    council=council, agent_id="WI", actor_id="FGT",
                    session_token=self.owner_token,
                )

    def test_director_requires_both_councils_and_owner(self):
        self.gov.propose_director_challenge(
            challenge_id="e1", candidate_id="candidate-x",
            assessment_ref="assessment:verified-1",
            evidence_refs=["artifact:portfolio"], actor_id="FGT",
            session_token=self.owner_token,
        )
        for council in ("whetzy", "financial"):
            for voter in ("WI", "member-a"):
                self.gov.vote(
                    challenge_id="e1", council=council, voter_id=voter,
                    vote="SUPPORT", rationale_ref="review:" + voter,
                    session_token=self.tokens[voter],
                )
        with self.assertRaises(PermissionError):
            self.gov.ratify_director(
                challenge_id="e1", owner_id="OTHER", decision="RATIFY",
                rationale_ref="decision", session_token=self.owner_token,
            )
        self.gov.ratify_director(
            challenge_id="e1", owner_id="FGT", decision="RATIFY",
            rationale_ref="decision:owner", session_token=self.owner_token,
        )
        self.assertEqual(self.gov.council_result(
            "e1", "whetzy", requester_id="FGT", session_token=self.owner_token
        )["two_thirds_reached"], True)

    def test_nonmember_cannot_vote(self):
        self.gov.propose_director_challenge(
            challenge_id="e2", candidate_id="candidate-x",
            assessment_ref="assessment:verified-e2",
            evidence_refs=["artifact:portfolio"], actor_id="FGT",
            session_token=self.owner_token,
        )
        with self.assertRaises(PermissionError):
            self.gov.vote(
                challenge_id="e2", council="whetzy", voter_id="candidate-x",
                vote="SUPPORT", rationale_ref="x",
                session_token=self.tokens["candidate-x"],
            )

    def test_forged_voter_identity_is_rejected(self):
        self.gov.propose_director_challenge(
            challenge_id="e3", candidate_id="candidate-x",
            assessment_ref="assessment:verified-e3",
            evidence_refs=["artifact:portfolio"], actor_id="FGT",
            session_token=self.owner_token,
        )
        with self.assertRaises(PermissionError):
            self.gov.vote(
                challenge_id="e3", council="whetzy", voter_id="member-a",
                vote="SUPPORT", rationale_ref="forged",
                session_token=self.tokens["member-b"],
            )

    def test_owner_only_governance_rejects_agent_session(self):
        with self.assertRaises(PermissionError):
            self.gov.propose_director_challenge(
                challenge_id="e4", candidate_id="candidate-x",
                assessment_ref="assessment:verified-e4",
                evidence_refs=["artifact:portfolio"], actor_id="WI",
                session_token=self.tokens["WI"],
            )

    def test_membership_write_rolls_back_when_ledger_append_fails(self):
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("simulated ledger failure")):
            with self.assertRaises(RuntimeError):
                self.gov.add_member(
                    council="whetzy", agent_id="rollback-member",
                    seat_type="councillor", voting=True, actor_id="FGT",
                    session_token=self.owner_token,
                )
        import sqlite3
        with sqlite3.connect(self.db) as db:
            row = db.execute(
                "SELECT 1 FROM council_members WHERE council='whetzy' AND agent_id='rollback-member'"
            ).fetchone()
        self.assertIsNone(row)

    def test_governance_requires_authorizer(self):
        unguarded = CouncilGovernance(self.db, self.ledger, owner_id="FGT")
        with self.assertRaises(PermissionError):
            unguarded.add_member(
                council="whetzy", agent_id="new-member", seat_type="councillor",
                voting=True, actor_id="FGT", session_token=self.owner_token,
            )


if __name__ == "__main__":
    unittest.main()
