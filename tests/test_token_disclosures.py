from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerSessionAuthority
from wi.token_readiness import TokenReadinessRegistry
from wi.token_disclosures import TokenDisclosureError, TokenDisclosureRegistry


class TokenDisclosureRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.owners = OwnerSessionAuthority(
            b"token-disclosure-owner-secret-32bytes",
            self.database, owner_id="FGT", ttl_seconds=300,
        )
        self.owner = self.owners.issue()
        self.charter = TokenReadinessRegistry(
            self.database, owner_sessions=self.owners, owner_id="FGT"
        )
        proposal = self.charter.create_proposal(
            owner_session=self.owner, name="Disclosure test", symbol="DISC",
            purpose="Test evidence-bound disclosure workflow",
            token_necessity="Assess whether a token is necessary",
            alternatives=["NO_TOKEN", "subscription"],
            issuer_hypothesis="Unknown", jurisdiction_hypotheses=["EU"],
            rights_summary="No rights granted",
        )
        self.proposal_id = proposal["proposal_id"]
        self.service = TokenDisclosureRegistry(
            self.database, owner_sessions=self.owners, owner_id="FGT"
        )

    def tearDown(self):
        self.temp.cleanup()

    def payload(self, **overrides):
        result = {
            "proposal_id": self.proposal_id, "revision": 1,
            "title": "Research note", "audience": "Internal reviewers",
            "channel_hypothesis": "Internal workspace only",
            "body": "This note describes unresolved research questions and makes no offer.",
            "source_digests": ["a" * 64],
            "conflict_statement": "No compensation or promotional relationship is asserted.",
            "claims": ["The proposal remains research-only."],
        }
        result.update(overrides)
        return result

    def test_constructor_rejects_non_fgt_owner_identity(self):
        with self.assertRaises(ValueError):
            TokenDisclosureRegistry(self.database, owner_sessions=self.owners, owner_id="owner")

    def test_draft_is_evidence_bound_and_never_publishable(self):
        result = self.service.create_draft(owner_session=self.owner, **self.payload())
        self.assertEqual("PENDING_HUMAN_REVIEW", result["status"])
        self.assertEqual("DISABLED", result["publication"])
        self.assertEqual("DISABLED", result["investor_solicitation"])
        self.assertEqual("BLOCKED", result["launch_eligibility"])
        self.assertEqual([], result["risk_flags"])

    def test_risky_promotional_claim_is_flagged_and_cannot_be_approved(self):
        draft = self.service.create_draft(
            owner_session=self.owner,
            **self.payload(body="Guaranteed profit. Buy now; risk-free."),
        )
        self.assertIn("RETURN_PROMISE", draft["risk_flags"])
        self.assertIn("URGENCY_PRESSURE", draft["risk_flags"])
        self.assertIn("SOLICITATION", draft["risk_flags"])
        with self.assertRaises(TokenDisclosureError):
            self.service.review(
                owner_session=self.owner, disclosure_id=draft["disclosure_id"],
                decision="APPROVE_INTERNAL_REFERENCE_ONLY",
                rationale="Attempt to approve risky copy.",
            )

    def test_human_approval_is_internal_only_and_immutable(self):
        draft = self.service.create_draft(owner_session=self.owner, **self.payload())
        result = self.service.review(
            owner_session=self.owner, disclosure_id=draft["disclosure_id"],
            decision="APPROVE_INTERNAL_REFERENCE_ONLY",
            rationale="Reviewed for internal reference only; not a public communication.",
        )
        self.assertEqual("INTERNAL_REFERENCE_ONLY", result["approval_scope"])
        self.assertEqual("DISABLED", result["publication"])
        with self.assertRaises(TokenDisclosureError):
            self.service.review(
                owner_session=self.owner, disclosure_id=draft["disclosure_id"],
                decision="REJECT", rationale="Second decision must be blocked.",
            )

    def test_publication_or_launch_decisions_are_not_supported(self):
        draft = self.service.create_draft(owner_session=self.owner, **self.payload())
        with self.assertRaises(TokenDisclosureError):
            self.service.review(
                owner_session=self.owner, disclosure_id=draft["disclosure_id"],
                decision="PUBLISH", rationale="Unsupported.",
            )

    def test_unknown_proposal_revision_and_invalid_evidence_are_rejected(self):
        with self.assertRaises(TokenDisclosureError):
            self.service.create_draft(owner_session=self.owner, **self.payload(revision=99))
        with self.assertRaises(TokenDisclosureError):
            self.service.create_draft(owner_session=self.owner, **self.payload(source_digests=["not-a-digest"]))

    def test_versions_are_monotonic_and_records_are_immutable(self):
        first = self.service.create_draft(owner_session=self.owner, **self.payload())
        second = self.service.create_draft(owner_session=self.owner, **self.payload(title="Second version"))
        self.assertEqual(1, first["version"])
        self.assertEqual(2, second["version"])
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE token_disclosure_drafts SET title='mutated' WHERE disclosure_id=?",
                           (first["disclosure_id"],))

    def test_owner_revocation_is_checked_inside_disclosure_transactions(self):
        draft=self.service.create_draft(owner_session=self.owner,**self.payload())
        self.owners.revoke(self.owner)
        with self.assertRaises(PermissionError):
            self.service.create_draft(owner_session=self.owner,**self.payload(title="Revoked"))
        with self.assertRaises(PermissionError):
            self.service.review(owner_session=self.owner,disclosure_id=draft["disclosure_id"],
                decision="REJECT",rationale="Revoked Owner")
        with self.assertRaises(PermissionError):
            self.service.list_drafts(owner_session=self.owner)

    def test_owner_inventory_is_bounded_and_reflects_review_projection(self):
        draft = self.service.create_draft(owner_session=self.owner, **self.payload())
        self.service.review(
            owner_session=self.owner, disclosure_id=draft["disclosure_id"],
            decision="REJECT", rationale="Insufficient supporting evidence.",
        )
        rows = self.service.list_drafts(owner_session=self.owner)
        self.assertEqual("REJECTED", rows[0]["status"])
        self.assertEqual("DISABLED", rows[0]["publication"])
        with self.assertRaises(TokenDisclosureError):
            self.service.list_drafts(owner_session=self.owner, limit=0)


if __name__ == "__main__":
    unittest.main()
