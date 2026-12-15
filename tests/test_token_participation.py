from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.token_readiness import TokenReadinessRegistry
from wi.token_participation import TokenParticipationError, TokenParticipationRegistry


class TokenParticipationRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.database=Path(self.temp.name)/"wi.sqlite3"
        self.owners=OwnerSessionAuthority(b"token-participation-owner-secret-32bytes",
            self.database,owner_id="FGT",ttl_seconds=300)
        self.owner=self.owners.issue()
        self.agents=SessionAuthority(b"token-participation-agent-secret-32bytes",[
            AgentPrincipal("research-agent","v1",("research",),("read",)),
            AgentPrincipal("whetzy-agent","v1",("whetzy",),("read",)),
        ],database=self.database)
        self.agent=self.agents.issue("research-agent")
        self.whetzy=self.agents.issue("whetzy-agent")
        proposals=TokenReadinessRegistry(self.database,owner_sessions=self.owners,owner_id="FGT")
        p=proposals.create_proposal(owner_session=self.owner,name="Participation",symbol="PAR",
            purpose="Test voluntary research participation",token_necessity="Assess token necessity",
            alternatives=["NO_TOKEN","license"],issuer_hypothesis="Unknown",
            jurisdiction_hypotheses=["EU"],rights_summary="No rights")
        self.proposal_id=p["proposal_id"]
        self.service=TokenParticipationRegistry(self.database,owner_sessions=self.owners,
            runtime_sessions=self.agents,owner_id="FGT")

    def tearDown(self):
        self.temp.cleanup()

    def test_constructor_rejects_non_fgt_owner_identity(self):
        with self.assertRaises(ValueError):
            TokenParticipationRegistry(self.database, owner_sessions=self.owners,
                runtime_sessions=self.agents, owner_id="owner")

    def test_opt_in_and_opt_out_are_append_only_and_create_no_rights(self):
        first=self.service.declare(agent_token=self.agent,proposal_id=self.proposal_id,
            interested=True,scope="RESEARCH",conflict_disclosure_sha256="a"*64,
            declaration_sha256="b"*64)
        second=self.service.declare(agent_token=self.agent,proposal_id=self.proposal_id,
            interested=False,scope="RESEARCH",conflict_disclosure_sha256="c"*64,
            declaration_sha256="d"*64)
        self.assertEqual(1,first["version"]);self.assertEqual(2,second["version"])
        self.assertEqual("NONE",first["token_allocation"])
        rows=self.service.list_declarations(owner_session=self.owner,proposal_id=self.proposal_id)
        self.assertEqual(1,len(rows));self.assertFalse(rows[0]["interested"])

    def test_owner_revocation_is_checked_inside_declaration_listing(self):
        self.owners.revoke(self.owner)
        with self.assertRaises(PermissionError):
            self.service.list_declarations(owner_session=self.owner)

    def test_agent_revocation_is_checked_inside_declaration_transaction(self):
        self.agents.revoke_session(self.agent)
        with self.assertRaises(PermissionError):
            self.service.declare(agent_token=self.agent,proposal_id=self.proposal_id,
                interested=True,scope="RESEARCH",conflict_disclosure_sha256="e"*64,
                declaration_sha256="f"*64)

    def test_whetzy_domain_agent_is_excluded(self):
        with self.assertRaises(PermissionError):
            self.service.declare(agent_token=self.whetzy,proposal_id=self.proposal_id,
                interested=True,scope="RESEARCH",conflict_disclosure_sha256="a"*64,
                declaration_sha256="b"*64)

    def test_unsupported_scope_is_rejected(self):
        with self.assertRaises(TokenParticipationError):
            self.service.declare(agent_token=self.agent,proposal_id=self.proposal_id,
                interested=True,scope="LIVE_TRADING",conflict_disclosure_sha256="a"*64,
                declaration_sha256="b"*64)

    def test_invalid_evidence_digest_is_rejected(self):
        with self.assertRaises(TokenParticipationError):
            self.service.declare(agent_token=self.agent,proposal_id=self.proposal_id,
                interested=True,scope="RESEARCH",conflict_disclosure_sha256="not-a-digest",
                declaration_sha256="b"*64)


if __name__=="__main__":
    unittest.main()
