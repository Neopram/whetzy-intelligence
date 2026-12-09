import unittest

from wi.communication_contract import (
    CommunicationEnvelopeError,
    SCHEMA_VERSION,
    build_communication_envelope,
    canonical_json,
    validate_communication_envelope,
)


class CommunicationContractTests(unittest.TestCase):
    def fields(self):
        return {
            "event_id": "event-001",
            "schema_version": SCHEMA_VERSION,
            "event_type": "message.created",
            "occurred_at": "2026-12-09T12:00:00Z",
            "recorded_at": "2026-12-09T12:00:01Z",
            "actor_id": "agent-researcher",
            "actor_runtime_version": "wi-runtime-v1",
            "mission_id": "mission-001",
            "correlation_id": "correlation-001",
            "causation_id": None,
            "department": "research",
            "compartment": "research",
            "classification": "INTERNAL",
            "idempotency_key": "idempotency-001",
            "provenance_refs": ["artifact:source-001"],
        }

    def build(self, **overrides):
        fields = self.fields()
        fields.update(overrides)
        return build_communication_envelope(**fields)

    def test_builder_returns_a_valid_complete_envelope(self):
        envelope = self.build()
        self.assertEqual(validate_communication_envelope(envelope), envelope)
        self.assertEqual(len(envelope), 16)

    def test_validator_rejects_non_mapping_input(self):
        with self.assertRaisesRegex(CommunicationEnvelopeError, "must be an object"):
            validate_communication_envelope([])

    def test_validator_rejects_missing_required_field(self):
        envelope = self.build()
        envelope.pop("mission_id")
        with self.assertRaisesRegex(CommunicationEnvelopeError, "Missing required"):
            validate_communication_envelope(envelope)

    def test_validator_rejects_unknown_field(self):
        envelope = self.build()
        envelope["unreviewed_authority"] = True
        with self.assertRaisesRegex(CommunicationEnvelopeError, "Unknown envelope fields"):
            validate_communication_envelope(envelope)

    def test_validator_rejects_unsupported_schema_version(self):
        with self.assertRaisesRegex(CommunicationEnvelopeError, "schema_version"):
            self.build(schema_version="2.0.0")

    def test_validator_rejects_noncanonical_or_unbounded_identifier(self):
        with self.assertRaisesRegex(CommunicationEnvelopeError, "event_id"):
            self.build(event_id="event id with spaces")
        with self.assertRaisesRegex(CommunicationEnvelopeError, "mission_id"):
            self.build(mission_id="m" * 161)

    def test_validator_requires_timezone_aware_timestamp(self):
        with self.assertRaisesRegex(CommunicationEnvelopeError, "explicit timezone"):
            self.build(occurred_at="2026-12-09T12:00:00")

    def test_validator_requires_utc_timestamp(self):
        with self.assertRaisesRegex(CommunicationEnvelopeError, "expressed in UTC"):
            self.build(recorded_at="2026-12-09T14:00:01+02:00")

    def test_validator_rejects_invalid_provenance_references(self):
        with self.assertRaisesRegex(CommunicationEnvelopeError, "provenance_refs"):
            self.build(provenance_refs=[""])
        with self.assertRaisesRegex(CommunicationEnvelopeError, "provenance_refs"):
            self.build(provenance_refs=["x" * 1025])
        with self.assertRaisesRegex(CommunicationEnvelopeError, "provenance_refs"):
            self.build(provenance_refs="not-a-list")

    def test_validator_rejects_malformed_digest(self):
        envelope = self.build()
        envelope["content_hash"] = "A" * 64
        with self.assertRaisesRegex(CommunicationEnvelopeError, "lowercase SHA-256"):
            validate_communication_envelope(envelope)

    def test_validator_detects_content_tampering_after_hashing(self):
        envelope = self.build()
        envelope["classification"] = "RESTRICTED"
        with self.assertRaisesRegex(CommunicationEnvelopeError, "does not match"):
            validate_communication_envelope(envelope)

    def test_builder_does_not_accept_caller_supplied_content_hash(self):
        with self.assertRaisesRegex(CommunicationEnvelopeError, "calculated by the builder"):
            self.build(content_hash="0" * 64)

    def test_canonical_json_is_order_independent_and_rejects_nan(self):
        self.assertEqual(canonical_json({"b": 2, "a": 1}),
                         canonical_json({"a": 1, "b": 2}))
        with self.assertRaises(ValueError):
            canonical_json({"not_finite": float("nan")})


if __name__ == "__main__":
    unittest.main()
