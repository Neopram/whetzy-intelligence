from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.token_readiness import TokenReadinessRegistry
from wi.token_readiness_reviews import TokenReadinessReviewError, TokenReadinessReviewRegistry


class TokenReadinessReviewRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.database=Path(self.temp.name)/"wi.sqlite3"
        self.owners=OwnerSessionAuthority(b"token-review-owner-secret-32bytes",
            self.database,owner_id="FGT",ttl_seconds=300)
        self.owner=self.owners.issue()
        self.agents=SessionAuthority(b"token-review-agent-secret-32bytes",[
            AgentPrincipal("legal-reviewer","v1",("legal-compliance",),("review",)),
            AgentPrincipal("general-agent","v1",("research",),("read",)),
        ],database=self.database)
        self.legal_token=self.agents.issue("legal-reviewer")
        self.general_token=self.agents.issue("general-agent")
        self.proposals=TokenReadinessRegistry(self.database,owner_sessions=self.owners,owner_id="FGT")
        p=self.proposals.create_proposal(owner_session=self.owner,name="Review test",symbol="REV",
            purpose="Review workflow test",token_necessity="Assess if token is needed.",
            alternatives=["NO_TOKEN","license"],issuer_hypothesis="Unknown",
            jurisdiction_hypotheses=["EU"],rights_summary="No rights")
        self.proposal_id=p["proposal_id"]
        d=self.proposals.record_legal_dossier(owner_session=self.owner,proposal_id=self.proposal_id,
            jurisdiction_code="EU",rights_and_functions="No rights; research only.",
            distribution_assumption="No distribution planned.",classification_hypothesis="UNKNOWN",
            legal_topics=["MICA"],review_scope="Internal completeness only.",
            source_evidence_sha256="c"*64,as_of_date="2026-11-25")
        self.artifact_id=d["dossier_id"]
        self.service=TokenReadinessReviewRegistry(self.database,owner_sessions=self.owners,
            runtime_sessions=self.agents,owner_id="FGT")

    def tearDown(self):
        self.temp.cleanup()

    def payload(self,**overrides):
        with sqlite3.connect(self.database) as db:
            artifact_digest=self.service._artifact_digest("LEGAL_DOSSIER",self.artifact_id,db=db)
        result={"artifact_type":"LEGAL_DOSSIER","artifact_id":self.artifact_id,
            "artifact_sha256":artifact_digest,
            "decision":"COMPLETENESS_CONFIRMED","rationale":"Required fields and evidence metadata are present.",
            "review_scope":"Internal completeness only; no legal opinion.",
            "conflict_of_interest":False,"conflict_declaration_ref":"conflict:declared:none"}
        result.update(overrides)
        return result

    def test_constructor_rejects_non_fgt_owner_identity(self):
        with self.assertRaises(ValueError):
            TokenReadinessReviewRegistry(self.database, owner_sessions=self.owners,
                runtime_sessions=self.agents, owner_id="owner")

    def test_qualified_agent_can_only_confirm_internal_completeness(self):
        result=self.service.review(agent_token=self.legal_token,**self.payload())
        self.assertEqual("INTERNAL_COMPLETENESS_ONLY_NOT_EXTERNAL_CLEARANCE",result["review_status"])
        self.assertEqual("NOT_PROVIDED",result["legal_opinion"])
        self.assertEqual("BLOCKED",result["launch_eligibility"])

    def test_unqualified_agent_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.service.review(agent_token=self.general_token,**self.payload())

    def test_conflicted_reviewer_must_recuse(self):
        with self.assertRaises(PermissionError):
            self.service.review(agent_token=self.legal_token,**self.payload(conflict_of_interest=True))

    def test_artifact_digest_mismatch_is_rejected(self):
        with self.assertRaises(TokenReadinessReviewError):
            self.service.review(agent_token=self.legal_token,**self.payload(artifact_sha256="d"*64))

    def test_duplicate_review_is_rejected(self):
        self.service.review(agent_token=self.legal_token,**self.payload())
        with self.assertRaises(TokenReadinessReviewError):
            self.service.review(agent_token=self.legal_token,**self.payload())

    def test_agent_revocation_is_checked_inside_review_transaction(self):
        self.agents.revoke_session(self.legal_token)
        with self.assertRaises(PermissionError):
            self.service.review(agent_token=self.legal_token,**self.payload())

    def test_owner_revocation_is_checked_inside_review_inventory_transaction(self):
        self.owners.revoke(self.owner)
        with self.assertRaises(PermissionError):
            self.service.list_reviews(owner_session=self.owner,artifact_id=self.artifact_id)

    def test_owner_can_read_bounded_review_inventory(self):
        result=self.service.review(agent_token=self.legal_token,**self.payload())
        rows=self.service.list_reviews(owner_session=self.owner,artifact_id=self.artifact_id)
        self.assertEqual(result["review_id"],rows[0]["review_id"])


if __name__=="__main__":
    unittest.main()
