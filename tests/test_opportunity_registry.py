import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from wi.ledger import EventLedger
from wi.opportunity_registry import OpportunityDenied, OpportunityRegistry, OpportunityValidationError
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority


class OpportunityRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite"
        self.ledger = EventLedger(self.database)
        self.owner = OwnerSessionAuthority(b"o" * 32, self.database, owner_id="FGT")
        self.owner_token = self.owner.issue()
        principals = [
            AgentPrincipal("researcher", "research-v1", ("research-ventures",), ("source-evaluation",)),
            AgentPrincipal("unqualified", "other-v1", ("research-ventures",), ("python",)),
        ]
        self.sessions = SessionAuthority(b"r" * 32, principals, database=self.database)
        self.agent_token = self.sessions.issue("researcher")
        self.unqualified_token = self.sessions.issue("unqualified")
        self.registry = OpportunityRegistry(
            self.database, ledger=self.ledger, owner_sessions=self.owner,
            runtime_sessions=self.sessions, owner_id="FGT",
        )

    def _revoke_owner_after_preflight(self, token):
        original=self.owner.verify
        def verify(value,*,_connection=None):
            identity=original(value,_connection=_connection)
            if value==token and _connection is None:
                self.owner.revoke(value)
            return identity
        return verify

    def _revoke_agent_after_preflight(self, token):
        original=self.sessions.verify
        def verify(value,*,_connection=None):
            result=original(value,_connection=_connection)
            if value==token and _connection is None:
                self.sessions.revoke_session(value)
            return result
        return verify

    def create(self, opportunity_id="opp-001", category="GRANT", expires_at="2099-01-01T00:00:00Z", discovered_at=None):
        return self.registry.create(
            agent_token=self.agent_token, opportunity_id=opportunity_id,
            category=category, title="Evidence-backed grant opportunity",
            jurisdiction="EU", source_ref="source:official-program",
            source_sha256="a" * 64, evidence_refs=["source:official-program"],
            expires_at=expires_at, discovered_at=discovered_at,
        )

    def test_agent_revocation_between_preflight_and_opportunity_insert_is_fenced(self):
        token=self.sessions.issue("researcher")
        with patch.object(self.sessions,"verify",side_effect=self._revoke_agent_after_preflight(token)):
            with self.assertRaises(OpportunityDenied):
                self.registry.create(agent_token=token,opportunity_id="opp-revoked",
                    category="GRANT",title="Revoked session opportunity",jurisdiction="EU",
                    source_ref="source:revoked",source_sha256="c"*64,
                    evidence_refs=["source:revoked"],expires_at="2099-01-01T00:00:00Z")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM opportunity_records WHERE opportunity_id='opp-revoked'").fetchone()[0],0)

    def test_owner_revocation_between_preflight_and_eligibility_write_is_fenced(self):
        self.create()
        token=self.owner.issue()
        with patch.object(self.owner,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(OpportunityDenied):
                self.registry.assess_eligibility(owner_token=token,opportunity_id="opp-001",
                    matrix={"country_eligibility":"ELIGIBLE","entity_eligibility":"ELIGIBLE",
                            "terms_status":"REVIEWED_ACCEPTABLE","ip_license_status":"CLEAR",
                            "tax_status":"REVIEWED","deadline_status":"OPEN","activity_scope":"IN_SCOPE"},
                    decision_ref="owner-review:revoked")
        with sqlite3.connect(self.database) as db:
            state=db.execute("SELECT state FROM opportunity_review_events WHERE opportunity_id='opp-001' ORDER BY event_id DESC LIMIT 1").fetchone()[0]
        self.assertEqual(state,"DISCOVERED")

    def test_discovery_is_session_bound_and_private_to_creator(self):
        record = self.create()
        self.assertEqual(record["created_by"], "researcher")
        self.assertEqual(record["state"], "DISCOVERED")
        with self.assertRaises(OpportunityDenied):
            self.registry.get(opportunity_id="opp-001", agent_token=self.unqualified_token)
        with self.assertRaises(TypeError):
            self.registry.create(
                actor_id="FGT", agent_token=self.agent_token, opportunity_id="opp-spoof",
                category="GRANT", title="Spoof", jurisdiction="EU",
                source_ref="source:1", source_sha256="b" * 64,
                evidence_refs=["source:1"], expires_at="2099-01-01T00:00:00Z",
            )

    def test_unknown_eligibility_defaults_to_blocked(self):
        self.create()
        result = self.registry.assess_eligibility(
            owner_token=self.owner_token, opportunity_id="opp-001",
            matrix={}, decision_ref="owner-review:unknown",
        )
        self.assertEqual(result["state"], "BLOCKED")

    def test_only_complete_reviewed_matrix_can_be_eligible(self):
        self.create()
        matrix = {
            "country_eligibility": "ELIGIBLE",
            "entity_eligibility": "ELIGIBLE",
            "terms_status": "REVIEWED_ACCEPTABLE",
            "ip_license_status": "CLEAR",
            "tax_status": "REVIEWED",
            "deadline_status": "OPEN",
            "activity_scope": "IN_SCOPE",
        }
        result = self.registry.assess_eligibility(
            owner_token=self.owner_token, opportunity_id="opp-001",
            matrix=matrix, decision_ref="owner-review:complete",
        )
        self.assertEqual(result["state"], "ELIGIBLE")
        self.assertFalse(result["external_actions_enabled"])

    def test_bounty_without_exact_program_and_target_scope_is_blocked(self):
        self.create(category="BOUNTY")
        matrix = {
            "country_eligibility": "ELIGIBLE",
            "entity_eligibility": "ELIGIBLE",
            "terms_status": "REVIEWED_ACCEPTABLE",
            "ip_license_status": "CLEAR",
            "tax_status": "REVIEWED",
            "deadline_status": "OPEN",
            "activity_scope": "IN_SCOPE",
        }
        result = self.registry.assess_eligibility(
            owner_token=self.owner_token, opportunity_id="opp-001",
            matrix=matrix, decision_ref="owner-review:bounty",
        )
        self.assertEqual(result["state"], "BLOCKED")
        self.assertFalse(result["eligibility"]["active_testing_enabled"])

    def test_expired_opportunity_cannot_be_eligible(self):
        self.create(expires_at="2000-01-01T00:00:00Z",discovered_at="1999-01-01T00:00:00Z")
        result = self.registry.assess_eligibility(
            owner_token=self.owner_token, opportunity_id="opp-001",
            matrix={
                "country_eligibility": "ELIGIBLE",
                "entity_eligibility": "ELIGIBLE",
                "terms_status": "REVIEWED_ACCEPTABLE",
                "ip_license_status": "CLEAR",
                "tax_status": "REVIEWED",
                "deadline_status": "OPEN",
                "activity_scope": "IN_SCOPE",
            },
            decision_ref="owner-review:expired",
        )
        self.assertEqual(result["state"], "EXPIRED")

    def test_untyped_eligibility_values_are_rejected(self):
        self.create()
        with self.assertRaises(OpportunityValidationError):
            self.registry.assess_eligibility(
                owner_token=self.owner_token, opportunity_id="opp-001",
                matrix={"country_eligibility": []}, decision_ref="owner-review:malformed",
            )

    def test_expiry_takes_precedence_over_missing_bounty_authorization(self):
        self.create(category="BOUNTY", expires_at="2000-01-01T00:00:00Z",discovered_at="1999-01-01T00:00:00Z")
        result = self.registry.assess_eligibility(
            owner_token=self.owner_token, opportunity_id="opp-001",
            matrix={}, decision_ref="owner-review:expired-bounty",
        )
        self.assertEqual(result["state"], "EXPIRED")

    def test_record_and_review_history_are_append_only(self):
        self.create()
        with self.assertRaises(sqlite3.IntegrityError):
            with sqlite3.connect(self.database) as db:
                db.execute("UPDATE opportunity_records SET title='changed' WHERE opportunity_id='opp-001'")


if __name__ == "__main__":
    unittest.main()
