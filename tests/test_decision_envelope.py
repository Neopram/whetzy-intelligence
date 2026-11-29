import copy
import unittest

from wi.decision_envelope import decision_envelope_digest, validate_decision_envelope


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
        "model_provider": model_provider,
        "model_family": model_family,
        "model_version": "test-1",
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
                    bases=["different_model_family", "blind_context"]),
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

    def test_timestamps_must_be_timezone_aware_and_expiry_later(self):
        value = envelope()
        value["created_at"] = "2026-11-29T10:00:00"
        with self.assertRaisesRegex(ValueError, "timezone"):
            validate_decision_envelope(value)
        value = envelope()
        value["expires_at"] = value["created_at"]
        with self.assertRaisesRegex(ValueError, "later"):
            validate_decision_envelope(value)


if __name__ == "__main__":
    unittest.main()
