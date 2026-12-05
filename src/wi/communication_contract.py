"""Canonical communication-event envelope validation.

The envelope is a versioned contract layered over the append-only EventLedger.
It contains no authority by itself: actor identifiers are attribution and must be
authenticated by the service boundary before append_communication_event is called.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
from datetime import datetime
from typing import Any, Mapping

SCHEMA_VERSION = "1.0.0"
REQUIRED_FIELDS = frozenset({
    "event_id", "schema_version", "event_type", "occurred_at", "recorded_at",
    "actor_id", "actor_runtime_version", "mission_id", "correlation_id",
    "causation_id", "department", "compartment", "classification",
    "content_hash", "idempotency_key", "provenance_refs",
})
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/@+-]{0,159}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")


class CommunicationEnvelopeError(ValueError):
    """A communication event does not satisfy its versioned contract."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _identifier(value: Any, field: str, *, nullable: bool = False) -> str | None:
    if nullable and value is None:
        return None
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise CommunicationEnvelopeError(f"{field} must be a bounded canonical identifier")
    return value


def _timestamp(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CommunicationEnvelopeError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CommunicationEnvelopeError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise CommunicationEnvelopeError(f"{field} must include an explicit timezone")
    if parsed.utcoffset().total_seconds() != 0:
        raise CommunicationEnvelopeError(f"{field} must be expressed in UTC")
    return value


def envelope_digest(envelope: Mapping[str, Any]) -> str:
    material = {key: value for key, value in envelope.items() if key != "content_hash"}
    return hashlib.sha256(canonical_json(material).encode("utf-8")).hexdigest()


def validate_communication_envelope(value: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise CommunicationEnvelopeError("Communication event envelope must be an object")
    envelope = dict(value)
    missing = REQUIRED_FIELDS - envelope.keys()
    extra = envelope.keys() - REQUIRED_FIELDS
    if missing:
        raise CommunicationEnvelopeError("Missing required envelope fields: " + ", ".join(sorted(missing)))
    if extra:
        raise CommunicationEnvelopeError("Unknown envelope fields: " + ", ".join(sorted(extra)))
    if envelope["schema_version"] != SCHEMA_VERSION:
        raise CommunicationEnvelopeError(f"schema_version must equal {SCHEMA_VERSION}")
    for field in ("event_id", "event_type", "actor_id", "actor_runtime_version",
                  "mission_id", "correlation_id", "idempotency_key"):
        _identifier(envelope[field], field)
    for field in ("department", "compartment", "classification"):
        text = envelope[field]
        if not isinstance(text, str) or not text.strip() or len(text) > 160:
            raise CommunicationEnvelopeError(f"{field} must be non-empty text of at most 160 characters")
    _identifier(envelope["causation_id"], "causation_id", nullable=True)
    _timestamp(envelope["occurred_at"], "occurred_at")
    _timestamp(envelope["recorded_at"], "recorded_at")
    if not isinstance(envelope["content_hash"], str) or not _SHA256.fullmatch(envelope["content_hash"]):
        raise CommunicationEnvelopeError("content_hash must be a lowercase SHA-256 digest")
    refs = envelope["provenance_refs"]
    if not isinstance(refs, list) or any(
        not isinstance(ref, str) or not ref.strip() or len(ref) > 1024 for ref in refs
    ):
        raise CommunicationEnvelopeError("provenance_refs must be an array of bounded non-empty strings")
    expected = envelope_digest(envelope)
    if not hmac.compare_digest(envelope["content_hash"], expected):
        raise CommunicationEnvelopeError("content_hash does not match canonical envelope content")
    return envelope


def build_communication_envelope(**fields: Any) -> dict[str, Any]:
    """Build an envelope and calculate its content hash from all other fields."""
    if "content_hash" in fields:
        raise CommunicationEnvelopeError("content_hash is calculated by the builder")
    envelope = dict(fields)
    envelope["content_hash"] = envelope_digest(envelope)
    return validate_communication_envelope(envelope)
