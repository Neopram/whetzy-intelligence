import copy
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from wi.decision_envelope import decision_envelope_digest, validate_decision_envelope
from wi.institutional import DecisionJournal
from wi.ledger import EventLedger
from wi.runtime import AgentPrincipal, SessionAuthority


def evidence():
    return {
        "evidence_id": "ev:source-1",
        "source_ref": "https://example.test/research",
        "content_sha256": "a" * 64,
        "source_version": "v1",
        "retrieved_at": "2026-11-29T10:00:00+00:00",
        "compartment": "WI_INSTITUTIONAL",
        "evidence_type": "PUBLIC_RESEARCH",
        "license_ref": "source-license:unknown",
    }


def opinion(agent_id, role, *, independence="UNKNOWN", bases=None, conflict=False,
            model_provider="local", model_family="test-model"):
    return {
        "opinion_id": f"op:{agent_id}",
        "agent_id": agent_id,
        "role": role,
        "runtime_run_id": f"run:{agent_id}",
        "trace_ref": f"trace:{agent_id}",
        "model_provider": model_provider,
        "model_family": model_family,
        "model_version": "test-1",
        "prompt_sha256": "b" * 64,
        "output_sha256": "c" * 64,
        "submitted_at": "2026-11-29T10:01:00+00:00",
        "claim_ids": ["claim:1"],
        "position": f"Review from {role}",
        "dissent": "",
        "conflict_of_interest": conflict,
        "independence_status": independence,
        "independence_basis": list(bases or []),
    }


def envelope(state="DRAFT"):
    return {
        "schema_version": "1.0.0",
        "envelope_id": "decision:demo",
        "mission_id": "mission:demo",
        "compartment": "WI_INSTITUTIONAL",
        "risk_level": "R2",
        "state": state,
        "created_at": "2026-11-29T10:00:00+00:00",
        "expires_at": "2026-11-30T10:00:00+00:00",
        "proposal": {
            "question": "Should WI test this opportunity?",
            "summary": "Evaluate a bounded research opportunity.",
            "options": ["PROCEED_TO_REVIEW", "HOLD"],
        },
        "claims": [{
            "claim_id": "claim:1",
            "kind": "EXTERNAL_CLAIM",
            "statement": "The public source describes the opportunity.",
            "evidence_ids": ["ev:source-1"],
            "confidence": 0.75,
            "falsifiable_by": "A primary source contradicting the description.",
        }],
        "evidence": [evidence()],
        "opinions": [opinion("agent:proposer", "PROPOSER")],
        "objections": [],
        "assumptions": ["The source is current."],
        "unknowns": ["Commercial terms have not been independently verified."],
    }


class DecisionEnvelopeTests(unittest.TestCase):
    def test_valid_draft_is_normalized_and_digest_is_deterministic(self):
        value = envelope()
        normalized = validate_decision_envelope(value)
        self.assertEqual(normalized["state"], "DRAFT")
        self.assertEqual(decision_envelope_digest(value), decision_envelope_digest(copy.deepcopy(value)))

    def test_secret_bearing_fields_are_rejected(self):
        value = envelope()
        value["evidence"][0]["api_key"] = "never"
        with self.assertRaisesRegex(ValueError, "Secret-bearing"):
            validate_decision_envelope(value)
        value = envelope()
        value["opinions"][0]["owner_token"] = "never"
        with self.assertRaisesRegex(ValueError, "Secret-bearing"):
            validate_decision_envelope(value)

    def test_claim_cannot_reference_missing_evidence(self):
        value = envelope()
        value["claims"][0]["evidence_ids"] = ["ev:missing"]
        with self.assertRaisesRegex(ValueError, "missing evidence"):
            validate_decision_envelope(value)

    def test_ready_for_policy_requires_full_council_roles_and_independent_red_team(self):
        value = envelope("READY_FOR_POLICY")
        with self.assertRaisesRegex(ValueError, "missing roles"):
            validate_decision_envelope(value)
        value["opinions"] = [
            opinion("agent:proposer", "PROPOSER"),
            opinion("agent:domain", "DOMAIN_REVIEWER", independence="PARTIAL",
                    bases=["separate_evidence"]),
            opinion("agent:red", "RED_TEAM", independence="INDEPENDENT",
                    bases=["different_model_family", "blind_context"],model_family="red-team-model"),
            opinion("agent:evidence", "EVIDENCE_REVIEWER", independence="PARTIAL",
                    bases=["independent_human_review"]),
        ]
        self.assertEqual(validate_decision_envelope(value)["state"], "READY_FOR_POLICY")

    def test_unresolved_critical_objection_blocks_policy_readiness(self):
        value = envelope("READY_FOR_POLICY")
        value["opinions"] = [
            opinion("agent:proposer", "PROPOSER"),
            opinion("agent:domain", "DOMAIN_REVIEWER", independence="PARTIAL",
                    bases=["separate_evidence"]),
            opinion("agent:red", "RED_TEAM", independence="INDEPENDENT",
                    bases=["different_model_family", "blind_context"],model_provider="independent-provider"),
            opinion("agent:evidence", "EVIDENCE_REVIEWER", independence="PARTIAL",
                    bases=["independent_human_review"]),
        ]
        value["objections"] = [{
            "objection_id": "obj:critical",
            "reviewer_agent_id": "agent:red",
            "severity": "CRITICAL",
            "claim_id": "claim:1",
            "description": "A primary-source contradiction remains unresolved.",
            "evidence_ids": ["ev:source-1"],
            "resolution_status": "OPEN",
            "resolution_evidence_ids": [],
        }]
        with self.assertRaisesRegex(ValueError, "unresolved objections"):
            validate_decision_envelope(value)

    def test_conflicted_reviewer_cannot_count_toward_council_readiness(self):
        value = envelope("READY_FOR_POLICY")
        value["opinions"] = [
            opinion("agent:proposer", "PROPOSER"),
            opinion("agent:domain", "DOMAIN_REVIEWER", conflict=True),
            opinion("agent:red", "RED_TEAM", independence="INDEPENDENT",
                    bases=["different_provider", "blind_context"],model_provider="independent-provider"),
            opinion("agent:evidence", "EVIDENCE_REVIEWER", independence="PARTIAL",
                    bases=["separate_evidence"]),
        ]
        with self.assertRaisesRegex(ValueError, "conflicted reviewer"):
            validate_decision_envelope(value)

    def test_evidence_from_another_compartment_is_rejected(self):
        value = envelope()
        value["evidence"][0]["compartment"] = "FOUNDER_PERSONAL"
        with self.assertRaisesRegex(ValueError, "compartment must match"):
            validate_decision_envelope(value)

    def test_policy_and_permission_fields_are_not_agent_writable(self):
        value = envelope()
        value["permissions"] = ["EXECUTE"]
        with self.assertRaisesRegex(ValueError, "Unexpected decision-envelope fields"):
            validate_decision_envelope(value)

    def test_opinion_requires_runtime_trace_and_prompt_output_digests(self):
        value = envelope()
        value["opinions"][0]["output_sha256"] = "not-a-digest"
        with self.assertRaisesRegex(ValueError, "prompt/output digests"):
            validate_decision_envelope(value)

    def test_timestamps_must_be_timezone_aware_and_expiry_later(self):
        value = envelope()
        value["created_at"] = "2026-11-29T10:00:00"
        with self.assertRaisesRegex(ValueError, "timezone"):
            validate_decision_envelope(value)
        value = envelope()
        value["expires_at"] = value["created_at"]
        with self.assertRaisesRegex(ValueError, "later"):
            validate_decision_envelope(value)



class DecisionEnvelopeJournalIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.database)
        self.runtime_sessions = SessionAuthority(
            b"z" * 32,
            [
                AgentPrincipal(
                    agent_id="agent:proposer", runtime_version="test-1",
                    departments=("WI_INSTITUTIONAL",), skills=("research",),
                ),
                AgentPrincipal(
                    agent_id="different-agent", runtime_version="test-1",
                    departments=("WI_INSTITUTIONAL",), skills=("research",),
                ),
            ],
            self.database, ttl_seconds=300,
        )
        self.journal = DecisionJournal(
            self.database, self.ledger, owner_id="FGT",
            runtime_sessions=self.runtime_sessions,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_validated_envelope_is_persisted_with_digest_and_ledger_event(self):
        value = envelope()
        result = self.journal.create_from_envelope(value)
        self.assertEqual(result["decision_id"], value["envelope_id"])
        self.assertEqual(result["status"], "PROPOSED")
        self.assertEqual(result["assumptions"]["decision_envelope_digest"],
                         decision_envelope_digest(value))
        events = self.ledger.list_events(aggregate_id=value["envelope_id"], limit=10)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_type, "decision.envelope.recorded")
        self.assertFalse(events[0].payload["execution_authorized"])

    def _runtime_session(self, agent_id="agent:proposer", runtime_version="test-1"):
        if runtime_version != "test-1":
            raise ValueError("This fixture uses the canonical test runtime version")
        return self.runtime_sessions, self.runtime_sessions.issue(agent_id)

    def test_authenticated_envelope_requires_matching_live_proposer_in_transaction(self):
        value = envelope()
        sessions, token = self._runtime_session()
        original = sessions.verify
        observed = []
        def verify_in_transaction(session, *, _connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(session, _connection=_connection)
        sessions.verify = verify_in_transaction
        try:
            with patch.object(self.journal, "get",
                              side_effect=AssertionError("authenticated envelope write must not use raw get")):
                result = self.journal.create_from_envelope_authenticated(
                    value, runtime_sessions=sessions, runtime_session=token
                )
        finally:
            sessions.verify = original
        self.assertEqual(result["decision_owner"], "agent:proposer")
        self.assertEqual(result["assumptions"]["decision_envelope_digest"],
                         decision_envelope_digest(value))
        self.assertEqual(observed, [True])
        events = self.ledger.list_events(aggregate_id=value["envelope_id"], limit=10)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].actor_id, "agent:proposer")
        self.assertEqual(events[0].actor_version, "test-1")

    def test_authenticated_envelope_denies_mismatched_or_revoked_proposer_without_mutation(self):
        value = envelope()
        sessions, token = self._runtime_session(agent_id="different-agent")
        with self.assertRaises(PermissionError):
            self.journal.create_from_envelope_authenticated(
                value, runtime_sessions=sessions, runtime_session=token
            )
        sessions, token = self._runtime_session()
        sessions.revoke_session(token)
        with self.assertRaises(PermissionError):
            self.journal.create_from_envelope_authenticated(
                value, runtime_sessions=sessions, runtime_session=token
            )
        self.assertEqual(self.ledger.list_events(), [])
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0], 0)

    def test_authenticated_envelope_ledger_failure_rolls_back_decision(self):
        value = envelope()
        sessions, token = self._runtime_session()
        original = self.ledger.append_in_transaction
        def fail(*args, **kwargs):
            raise OSError("injected authenticated envelope ledger failure")
        self.ledger.append_in_transaction = fail
        try:
            with self.assertRaisesRegex(OSError, "injected authenticated envelope ledger failure"):
                self.journal.create_from_envelope_authenticated(
                    value, runtime_sessions=sessions, runtime_session=token
                )
        finally:
            self.ledger.append_in_transaction = original
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0], 0)

    def test_invalid_envelope_is_rejected_without_journal_or_ledger_write(self):
        value = envelope()
        value["claims"][0]["evidence_ids"] = ["missing"]
        with self.assertRaises(ValueError):
            self.journal.create_from_envelope(value)
        self.assertEqual(self.ledger.list_events(), [])
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0], 0)

    def test_ledger_failure_rolls_back_envelope_and_decision_row(self):
        value = envelope()
        original = self.ledger.append_in_transaction
        def fail(*args, **kwargs):
            raise OSError("injected envelope ledger failure")
        self.ledger.append_in_transaction = fail
        try:
            with self.assertRaisesRegex(OSError, "injected envelope ledger failure"):
                self.journal.create_from_envelope(value)
        finally:
            self.ledger.append_in_transaction = original
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0], 0)

    def test_duplicate_envelope_id_cannot_overwrite_existing_decision(self):
        value = envelope()
        self.journal.create_from_envelope(value)
        with self.assertRaises(sqlite3.IntegrityError):
            self.journal.create_from_envelope(value)
        self.assertEqual(len(self.ledger.list_events(aggregate_id=value["envelope_id"])), 1)


if __name__ == "__main__":
    unittest.main()
