from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerSessionAuthority
from wi.token_readiness import TokenReadinessError, TokenReadinessRegistry


class TokenReadinessRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.database=Path(self.temp.name)/"wi.sqlite3"
        self.sessions=OwnerSessionAuthority(b"token-readiness-owner-secret-32-bytes",
            self.database,owner_id="FGT",ttl_seconds=300)
        self.token=self.sessions.issue()
        self.service=TokenReadinessRegistry(self.database,owner_sessions=self.sessions,owner_id="FGT")

    def tearDown(self):
        self.temp.cleanup()

    def proposal(self, **overrides):
        payload={"name":"Research token hypothesis","symbol":"RTH",
            "purpose":"Evaluate whether a token is necessary for a hypothetical network.",
            "token_necessity":"Test whether transferable rights add necessary functionality.",
            "alternatives":["NO_TOKEN","subscription","ordinary software license"],
            "issuer_hypothesis":"No issuer established; research hypothesis only.",
            "jurisdiction_hypotheses":["EU","Greece"],
            "rights_summary":"No rights are granted by this research record.",
            "distribution_model":"NONE"}
        payload.update(overrides)
        return self.service.create_proposal(owner_session=self.token,**payload)

    def test_constructor_rejects_non_fgt_owner_identity(self):
        with self.assertRaises(ValueError):
            TokenReadinessRegistry(self.database, owner_sessions=self.sessions, owner_id="owner")

    def test_fgt_can_create_design_only_charter_and_read_inventory(self):
        created=self.proposal()
        self.assertEqual("RESEARCH_ONLY",created["status"])
        self.assertEqual("DISABLED",created["issuance"])
        rows=self.service.list_proposals(owner_session=self.token)
        self.assertEqual(created["proposal_id"],rows[0]["proposal_id"])
        self.assertIn("NO_TOKEN",rows[0]["alternatives"])

    def test_no_token_alternative_is_mandatory(self):
        with self.assertRaises(TokenReadinessError):
            self.proposal(alternatives=["subscription","license"])

    def test_decisions_cannot_authorize_launch(self):
        created=self.proposal()
        result=self.service.record_decision(owner_session=self.token,
            proposal_id=created["proposal_id"],decision="DESIGN_ONLY",
            rationale="Continue research only; legal issuer and classification are unknown.",
            evidence_ref="a"*64)
        self.assertEqual("DESIGN_ONLY",result["decision"])
        self.assertEqual("DISABLED",result["issuance"])
        self.assertEqual("NONE",result["financial_rights"])

    def test_legal_dossier_never_claims_a_legal_conclusion(self):
        created=self.proposal()
        dossier=self.service.record_legal_dossier(owner_session=self.token,
            proposal_id=created["proposal_id"],jurisdiction_code="GR",
            rights_and_functions="No rights granted; rights hypothesis only.",
            distribution_assumption="No distribution; research scenario.",
            classification_hypothesis="UNKNOWN",
            legal_topics=["MICA","TAX","CONSUMER"],
            review_scope="Qualified counsel to assess rights and offer model.",
            source_evidence_sha256="d"*64,as_of_date="2026-11-25")
        self.assertEqual("COUNSEL_EVIDENCE_NOT_PROVIDED",dossier["evidence_state"])
        self.assertEqual("UNASSESSED",dossier["legal_conclusion"])
        self.assertEqual("BLOCKED",dossier["launch_eligibility"])
        rows=self.service.list_legal_dossiers(owner_session=self.token,proposal_id=created["proposal_id"])
        self.assertEqual(dossier["dossier_id"],rows[0]["dossier_id"])

    def test_counsel_reference_and_memo_digest_must_be_paired(self):
        created=self.proposal()
        with self.assertRaises(TokenReadinessError):
            self.service.record_legal_dossier(owner_session=self.token,
                proposal_id=created["proposal_id"],jurisdiction_code="EU",
                rights_and_functions="Rights unknown",distribution_assumption="Unknown",
                classification_hypothesis="UNKNOWN",legal_topics=["MICA"],
                review_scope="Scope",source_evidence_sha256="e"*64,as_of_date="2026-11-25",
                counsel_identity_ref="counsel:ref")

    def test_issuer_dossier_keeps_domains_separate_and_unverified(self):
        created=self.proposal()
        dossier=self.service.record_issuer_dossier(owner_session=self.token,
            proposal_id=created["proposal_id"],issuer_type="NO_ISSUER",
            accountable_party_ref="NONE",jurisdiction_code="EU",
            governance_model="No issuer or governance body established.",
            liability_scope="No liabilities or rights are created.")
        self.assertEqual("UNVERIFIED",dossier["verification_state"])
        self.assertTrue(dossier["founder_personal_separate"])
        self.assertTrue(dossier["whetzy_excluded"])
        self.assertTrue(dossier["agent_ownership_disabled"])
        rows=self.service.list_issuer_dossiers(owner_session=self.token,
            proposal_id=created["proposal_id"])
        self.assertEqual(dossier["issuer_dossier_id"],rows[0]["issuer_dossier_id"])

    def test_agent_cannot_be_issuer_type(self):
        created=self.proposal()
        with self.assertRaises(TokenReadinessError):
            self.service.record_issuer_dossier(owner_session=self.token,
                proposal_id=created["proposal_id"],issuer_type="AI_AGENT",
                accountable_party_ref="agent:one",jurisdiction_code="EU",
                governance_model="Agent controls token",liability_scope="Unknown")

    def test_launch_or_financial_decisions_are_not_supported(self):
        created=self.proposal()
        with self.assertRaises(TokenReadinessError):
            self.service.record_decision(owner_session=self.token,
                proposal_id=created["proposal_id"],decision="LAUNCH",
                rationale="Not an allowed W9 action.",evidence_ref="b"*64)

    def test_actor_identity_cannot_be_supplied_by_caller(self):
        with self.assertRaises(TypeError):
            self.service.create_proposal(owner_session=self.token,proposer_id="forged",**{
                "name":"x","symbol":"X","purpose":"p","token_necessity":"n",
                "alternatives":["NO_TOKEN","license"],"issuer_hypothesis":"unknown",
                "jurisdiction_hypotheses":["EU"],"rights_summary":"none"})

    def test_revision_and_decision_records_are_immutable(self):
        created=self.proposal()
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE token_readiness_revisions SET name='changed' WHERE proposal_id=?",
                    (created["proposal_id"],))
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM token_readiness_events WHERE proposal_id=?",
                    (created["proposal_id"],))

    def test_owner_revocation_is_checked_inside_all_read_and_write_paths(self):
        created=self.proposal()
        self.sessions.revoke(self.token)
        with self.assertRaises(PermissionError):
            self.service.list_proposals(owner_session=self.token)
        with self.assertRaises(PermissionError):
            self.service.record_decision(owner_session=self.token,
                proposal_id=created["proposal_id"],decision="DEFER",
                rationale="Revoked Owner",evidence_ref="f"*64)
        with self.assertRaises(PermissionError):
            self.proposal(name="Revoked proposal")

    def test_invalid_limit_is_rejected(self):
        with self.assertRaises(TokenReadinessError):
            self.service.list_proposals(owner_session=self.token,limit=0)


if __name__=="__main__":
    unittest.main()
