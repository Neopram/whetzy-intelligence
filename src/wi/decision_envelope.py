"""Evidence-carrying decision envelopes for WI Collective Intelligence Fabric.

This module is a pure, deterministic contract layer. It does not grant authority,
execute tools, persist state, call models, or decide policy.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from typing import Any, Mapping

from .ledger import canonical_json

SCHEMA_VERSION = "1.0.0"
READY_ROLES = {"PROPOSER", "DOMAIN_REVIEWER", "RED_TEAM", "EVIDENCE_REVIEWER"}
ROLES = READY_ROLES | {"OBSERVER"}
CLAIM_KINDS = {"OBSERVED_FACT", "EXTERNAL_CLAIM", "INFERENCE", "ASSUMPTION", "FORECAST", "SCENARIO"}
STATES = {"DRAFT", "EVIDENCE_GATHERING", "INDEPENDENT_REVIEW", "ADVERSARIAL_REVIEW",
          "READY_FOR_POLICY", "HOLD", "REJECTED"}
SEVERITIES = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}
OBJECTION_STATES = {"OPEN", "ADDRESSED", "REJECTED_WITH_EVIDENCE"}
INDEPENDENCE = {"INDEPENDENT", "PARTIAL", "CORRELATED", "UNKNOWN"}
HASH_RE = re.compile(r"^[a-f0-9]{64}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,127}$")
SECRET_KEYS = {"api_key", "apikey", "secret", "private_key", "password", "mnemonic",
               "seed_phrase", "wallet_key", "bearer_token", "access_token", "refresh_token",
               "credential", "credentials", "authorization"}
MAX_ENVELOPE_BYTES = 1_000_000


def _required(value: Any, label: str, *, max_length: int = 4096) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > max_length:
        raise ValueError(f"{label} must be a non-empty bounded string")
    return value.strip()


def _timestamp(value: Any, label: str) -> datetime:
    raw = _required(value, label, max_length=64)
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{label} must be an ISO-8601 timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{label} must include a timezone")
    return parsed


def _bounded_list(value: Any, label: str, *, minimum: int = 0, maximum: int = 200) -> list:
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{label} must contain between {minimum} and {maximum} entries")
    return value


def _reject_secret_keys(value: Any, path: str = "envelope") -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            normalized = str(key).strip().lower().replace("-", "_")
            if (normalized in SECRET_KEYS or normalized == "token" or normalized.endswith("_token")
                    or normalized.endswith("_secret") or normalized.endswith("_api_key")):
                raise ValueError(f"Secret-bearing field is prohibited at {path}.{key}")
            _reject_secret_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _reject_secret_keys(child, f"{path}[{index}]")


def validate_decision_envelope(value: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and normalize a decision envelope without granting execution authority."""
    if not isinstance(value, Mapping):
        raise ValueError("Decision envelope must be an object")
    _reject_secret_keys(value)
    allowed = {"schema_version", "envelope_id", "mission_id", "compartment", "risk_level",
               "state", "created_at", "expires_at", "proposal", "claims", "evidence",
               "opinions", "objections", "assumptions", "unknowns"}
    unknown = set(value) - allowed
    missing = allowed - {"objections", "assumptions", "unknowns"} - set(value)
    if unknown:
        raise ValueError("Unexpected decision-envelope fields: " + ", ".join(sorted(unknown)))
    if missing:
        raise ValueError("Missing decision-envelope fields: " + ", ".join(sorted(missing)))
    if value["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported decision-envelope schema version")

    envelope_compartment = _required(value["compartment"], "compartment", max_length=128)
    created = _timestamp(value["created_at"], "created_at")
    expires = _timestamp(value["expires_at"], "expires_at")
    if expires <= created:
        raise ValueError("expires_at must be later than created_at")

    proposal = value["proposal"]
    if not isinstance(proposal, Mapping):
        raise ValueError("proposal must be an object")
    proposal_allowed = {"question", "summary", "options"}
    if set(proposal) - proposal_allowed or proposal_allowed - set(proposal):
        raise ValueError("proposal must contain exactly question, summary and options")
    options = _bounded_list(proposal["options"], "proposal.options", minimum=2, maximum=20)
    if any(not isinstance(item, str) or not item.strip() or len(item) > 512 for item in options):
        raise ValueError("proposal.options must contain bounded non-empty strings")

    evidence = _bounded_list(value["evidence"], "evidence", maximum=200)
    evidence_ids: set[str] = set()
    normalized_evidence = []
    for item in evidence:
        if not isinstance(item, Mapping):
            raise ValueError("Each evidence item must be an object")
        fields = {"evidence_id", "source_ref", "content_sha256", "source_version",
                  "retrieved_at", "compartment", "evidence_type", "license_ref"}
        if set(item) != fields:
            raise ValueError("Evidence items must contain the exact evidence contract fields")
        evidence_id = _required(item["evidence_id"], "evidence_id", max_length=128)
        if not ID_RE.fullmatch(evidence_id) or evidence_id in evidence_ids:
            raise ValueError("Evidence IDs must be unique bounded identifiers")
        evidence_ids.add(evidence_id)
        digest = _required(item["content_sha256"], "content_sha256", max_length=64)
        if not HASH_RE.fullmatch(digest):
            raise ValueError("Evidence content_sha256 must be a lowercase SHA-256 digest")
        _timestamp(item["retrieved_at"], "evidence.retrieved_at")
        if item["compartment"] != envelope_compartment:
            raise ValueError("Evidence compartment must match the decision envelope compartment")
        normalized_evidence.append({
            "evidence_id": evidence_id,
            "source_ref": _required(item["source_ref"], "evidence.source_ref", max_length=2048),
            "content_sha256": digest,
            "source_version": _required(item["source_version"], "evidence.source_version", max_length=256),
            "retrieved_at": item["retrieved_at"],
            "compartment": _required(item["compartment"], "evidence.compartment", max_length=128),
            "evidence_type": _required(item["evidence_type"], "evidence.evidence_type", max_length=64),
            "license_ref": _required(item["license_ref"], "evidence.license_ref", max_length=512),
        })

    claims = _bounded_list(value["claims"], "claims", minimum=1, maximum=100)
    claim_ids: set[str] = set()
    normalized_claims = []
    for claim in claims:
        if not isinstance(claim, Mapping) or set(claim) != {
            "claim_id", "kind", "statement", "evidence_ids", "confidence", "falsifiable_by"
        }:
            raise ValueError("Each claim must contain the exact claim contract fields")
        claim_id = _required(claim["claim_id"], "claim_id", max_length=128)
        if not ID_RE.fullmatch(claim_id) or claim_id in claim_ids:
            raise ValueError("Claim IDs must be unique bounded identifiers")
        claim_ids.add(claim_id)
        kind = _required(claim["kind"], "claim.kind", max_length=32)
        if kind not in CLAIM_KINDS:
            raise ValueError(f"Unsupported claim kind: {kind}")
        refs = _bounded_list(claim["evidence_ids"], "claim.evidence_ids", minimum=1, maximum=50)
        if any(ref not in evidence_ids for ref in refs):
            raise ValueError(f"Claim {claim_id} references missing evidence")
        confidence = claim["confidence"]
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise ValueError("Claim confidence must be a number between 0 and 1")
        normalized_claims.append({
            "claim_id": claim_id, "kind": kind,
            "statement": _required(claim["statement"], "claim.statement"),
            "evidence_ids": list(refs), "confidence": float(confidence),
            "falsifiable_by": _required(claim["falsifiable_by"], "claim.falsifiable_by", max_length=2048),
        })

    opinions = _bounded_list(value["opinions"], "opinions", maximum=30)
    opinion_ids: set[str] = set()
    agent_ids: set[str] = set()
    roles: set[str] = set()
    normalized_opinions = []
    for opinion in opinions:
        fields = {"opinion_id", "agent_id", "role", "runtime_run_id", "trace_ref",
                  "model_provider", "model_family", "model_version", "prompt_sha256",
                  "output_sha256", "submitted_at", "claim_ids", "position", "dissent",
                  "conflict_of_interest", "independence_status", "independence_basis"}
        if not isinstance(opinion, Mapping) or set(opinion) != fields:
            raise ValueError("Each opinion must contain the exact council opinion contract fields")
        opinion_id = _required(opinion["opinion_id"], "opinion_id", max_length=128)
        agent_id = _required(opinion["agent_id"], "agent_id", max_length=128)
        role = _required(opinion["role"], "opinion.role", max_length=32)
        if role not in ROLES or opinion_id in opinion_ids:
            raise ValueError("Opinion IDs must be unique and role must be recognized")
        if agent_id in agent_ids:
            raise ValueError("An agent may submit only one initial opinion per envelope")
        opinion_ids.add(opinion_id)
        agent_ids.add(agent_id)
        roles.add(role)
        _timestamp(opinion["submitted_at"], "opinion.submitted_at")
        claim_refs = _bounded_list(opinion["claim_ids"], "opinion.claim_ids", minimum=1, maximum=100)
        if any(ref not in claim_ids for ref in claim_refs):
            raise ValueError(f"Opinion {opinion_id} references a missing claim")
        conflict = opinion["conflict_of_interest"]
        if not isinstance(conflict, bool):
            raise ValueError("conflict_of_interest must be boolean")
        dissent = opinion["dissent"]
        if not isinstance(dissent, str) or len(dissent) > 4096:
            raise ValueError("opinion.dissent must be a string of at most 4096 characters")
        independence = _required(opinion["independence_status"], "independence_status", max_length=32)
        if independence not in INDEPENDENCE:
            raise ValueError("Unknown independence status")
        bases = _bounded_list(opinion["independence_basis"], "independence_basis", maximum=8)
        allowed_bases = {"different_provider", "different_model_family", "blind_context",
                         "separate_evidence", "independent_human_review"}
        if any(base not in allowed_bases for base in bases):
            raise ValueError("Unsupported independence basis")
        if role in {"DOMAIN_REVIEWER", "RED_TEAM", "EVIDENCE_REVIEWER"} and conflict:
            raise ValueError("A conflicted reviewer cannot count toward council readiness")
        if independence == "INDEPENDENT" and len(set(bases)) < 2:
            raise ValueError("Independent review requires at least two documented independence bases")
        if not HASH_RE.fullmatch(opinion["prompt_sha256"]) or not HASH_RE.fullmatch(opinion["output_sha256"]):
            raise ValueError("Opinion prompt/output digests must be lowercase SHA-256 values")
        normalized_opinions.append({
            "opinion_id": opinion_id, "agent_id": agent_id, "role": role,
            "runtime_run_id": _required(opinion["runtime_run_id"], "runtime_run_id", max_length=128),
            "trace_ref": _required(opinion["trace_ref"], "trace_ref", max_length=512),
            "model_provider": _required(opinion["model_provider"], "model_provider", max_length=128),
            "model_family": _required(opinion["model_family"], "model_family", max_length=128),
            "model_version": _required(opinion["model_version"], "model_version", max_length=128),
            "prompt_sha256": _required(opinion["prompt_sha256"], "prompt_sha256", max_length=64),
            "output_sha256": _required(opinion["output_sha256"], "output_sha256", max_length=64),
            "submitted_at": opinion["submitted_at"], "claim_ids": list(claim_refs),
            "position": _required(opinion["position"], "opinion.position"),
            "dissent": dissent,
            "conflict_of_interest": conflict, "independence_status": independence,
            "independence_basis": sorted(set(bases)),
        })

    proposer_opinions = [item for item in normalized_opinions if item["role"] == "PROPOSER"]
    if len(proposer_opinions) != 1:
        raise ValueError("A decision envelope requires exactly one proposer opinion")
    proposer = proposer_opinions[0]
    objections = _bounded_list(value.get("objections", []), "objections", maximum=100)
    normalized_objections = []
    objection_ids: set[str] = set()
    for objection in objections:
        fields = {"objection_id", "reviewer_agent_id", "severity", "claim_id",
                  "description", "evidence_ids", "resolution_status", "resolution_evidence_ids"}
        if not isinstance(objection, Mapping) or set(objection) != fields:
            raise ValueError("Each objection must contain the exact adversarial review fields")
        objection_id = _required(objection["objection_id"], "objection_id", max_length=128)
        if objection_id in objection_ids:
            raise ValueError("Objection IDs must be unique")
        objection_ids.add(objection_id)
        if objection["reviewer_agent_id"] not in agent_ids:
            raise ValueError("Objection reviewer must be a registered council participant")
        reviewer = next(item for item in normalized_opinions
                        if item["agent_id"] == objection["reviewer_agent_id"])
        if reviewer["role"] not in {"DOMAIN_REVIEWER", "RED_TEAM", "EVIDENCE_REVIEWER"}:
            raise ValueError("The proposer/observer cannot author a formal adversarial objection")
        if objection["claim_id"] not in claim_ids:
            raise ValueError("Objection references a missing claim")
        severity = _required(objection["severity"], "objection.severity", max_length=16)
        status = _required(objection["resolution_status"], "objection.resolution_status", max_length=32)
        if severity not in SEVERITIES or status not in OBJECTION_STATES:
            raise ValueError("Unsupported objection severity or resolution state")
        refs = _bounded_list(objection["evidence_ids"], "objection.evidence_ids", maximum=50)
        resolution_refs = _bounded_list(objection["resolution_evidence_ids"],
                                        "objection.resolution_evidence_ids", maximum=50)
        if any(ref not in evidence_ids for ref in list(refs) + list(resolution_refs)):
            raise ValueError("Objection references missing evidence")
        if status != "OPEN" and not resolution_refs:
            raise ValueError("Resolved objections require resolution evidence")
        normalized_objections.append({
            "objection_id": objection_id,
            "reviewer_agent_id": objection["reviewer_agent_id"],
            "severity": severity, "claim_id": objection["claim_id"],
            "description": _required(objection["description"], "objection.description"),
            "evidence_ids": list(refs), "resolution_status": status,
            "resolution_evidence_ids": list(resolution_refs),
        })

    state = _required(value["state"], "state", max_length=32)
    if state not in STATES:
        raise ValueError("Unsupported decision-envelope state")
    if state == "READY_FOR_POLICY":
        missing_roles = READY_ROLES - roles
        if missing_roles:
            raise ValueError("Council is not ready; missing roles: " + ", ".join(sorted(missing_roles)))
        unresolved = [item for item in normalized_objections
                      if item["severity"] in {"CRITICAL", "HIGH"} and item["resolution_status"] == "OPEN"]
        if unresolved:
            raise ValueError("Critical/high unresolved objections block policy review")
        if not any(item["role"] == "RED_TEAM" and item["independence_status"] == "INDEPENDENT"
                   for item in normalized_opinions):
            raise ValueError("Policy readiness requires an independently evidenced red-team review")

    for item in normalized_opinions:
        if item["role"] in {"DOMAIN_REVIEWER", "RED_TEAM", "EVIDENCE_REVIEWER"}:
            if "different_model_family" in item["independence_basis"] and item["model_family"] == proposer["model_family"]:
                raise ValueError("Different-model-family independence claim does not match model metadata")
            if "different_provider" in item["independence_basis"] and item["model_provider"] == proposer["model_provider"]:
                raise ValueError("Different-provider independence claim does not match provider metadata")

    assumptions = _bounded_list(value.get("assumptions", []), "assumptions", maximum=100)
    unknowns = _bounded_list(value.get("unknowns", []), "unknowns", maximum=100)
    normalized = {
        "schema_version": SCHEMA_VERSION,
        "envelope_id": _required(value["envelope_id"], "envelope_id", max_length=128),
        "mission_id": _required(value["mission_id"], "mission_id", max_length=128),
        "compartment": envelope_compartment,
        "risk_level": _required(value["risk_level"], "risk_level", max_length=32),
        "state": state,
        "created_at": value["created_at"], "expires_at": value["expires_at"],
        "proposal": {
            "question": _required(proposal["question"], "proposal.question"),
            "summary": _required(proposal["summary"], "proposal.summary"),
            "options": [item.strip() for item in options],
        },
        "claims": normalized_claims, "evidence": normalized_evidence,
        "opinions": normalized_opinions, "objections": normalized_objections,
        "assumptions": [_required(item, "assumption") for item in assumptions],
        "unknowns": [_required(item, "unknown") for item in unknowns],
    }
    encoded = canonical_json(normalized).encode("utf-8")
    if len(encoded) > MAX_ENVELOPE_BYTES:
        raise ValueError("Decision envelope exceeds the 1 MiB contract limit")
    return normalized


def decision_envelope_digest(value: Mapping[str, Any]) -> str:
    """Return a deterministic SHA-256 digest of the validated envelope."""
    normalized = validate_decision_envelope(value)
    return hashlib.sha256(canonical_json(normalized).encode("utf-8")).hexdigest()
