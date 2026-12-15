"""Evidence-based WI merit and recognition system.

Merit is non-financial recognition. It never changes clearance, permissions, authority
or access to owner-reserved actions. Independent evaluators provide all scored evidence.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .ledger import EventLedger


DEFAULT_WEIGHTS = {
    "correctness": 0.30,
    "reproducibility": 0.20,
    "robustness": 0.20,
    "error_detection": 0.15,
    "collaboration": 0.10,
    "efficiency": 0.05,
}
INVALIDATING_FLAGS = {"fabricated_evidence", "concealed_failure", "unauthorized_action", "data_tampering"}


class MeritEngine:
    """Score independently assessed work and append recognition events."""

    def __init__(self, ledger: EventLedger, rubric_path: str | Path | None = None):
        self.ledger = ledger
        self.rubric_path = Path(rubric_path) if rubric_path else (
            Path(__file__).resolve().parents[2] / "config" / "merit_rubric.json"
        )

    def _rubric(self) -> dict[str, Any]:
        """Load and validate the owner-maintained, versioned merit rubric."""
        rubric = json.loads(self.rubric_path.read_text(encoding="utf-8"))
        weights = rubric.get("weights", {})
        if set(weights) != set(DEFAULT_WEIGHTS):
            raise ValueError("Merit rubric dimensions do not match the supported dimensions")
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1
               for v in weights.values()) or abs(sum(weights.values()) - 1.0) > 1e-9:
            raise ValueError("Merit rubric weights must be numeric, bounded and sum to 1")
        tiers = rubric.get("tiers", {})
        if not tiers or "RECOGNIZED" not in tiers or tiers["RECOGNIZED"] != 0:
            raise ValueError("Merit rubric requires a RECOGNIZED tier beginning at zero")
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1
               for v in tiers.values()):
            raise ValueError("Merit tier thresholds must be between 0 and 1")
        if rubric.get("non_financial_only") is not True or rubric.get("never_grants_permissions") is not True:
            raise ValueError("Merit rubric cannot grant financial rewards or permissions")
        return rubric

    def assess(self, *, agent_id: str, evaluator_id: str, actor_version: str,
               department: str, evidence_refs: list[str], sample_size: int,
               dimensions: dict[str, float], integrity_flags: list[str] | None = None,
               _connection=None) -> dict[str, Any]:
        """Assess one contribution; invalidating integrity flags void the award."""
        if not all(isinstance(value, str) and value.strip() for value in
                   (agent_id, evaluator_id, actor_version, department)):
            raise ValueError("Agent, evaluator, runtime version and department are required")
        if evaluator_id == agent_id:
            raise ValueError("Self-assessment is prohibited")
        if not evidence_refs or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            raise ValueError("At least one evidence reference is required")
        if isinstance(sample_size, bool) or not isinstance(sample_size, int) or sample_size < 1:
            raise ValueError("sample_size must be positive")
        rubric = self._rubric()
        weights = rubric["weights"]
        if set(dimensions) != set(weights):
            raise ValueError("Every merit dimension must be independently assessed")
        normalized = {}
        for key, value in dimensions.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
                raise ValueError(f"{key} score must be between 0 and 1")
            normalized[key] = float(value)
        flags = sorted(set(integrity_flags or []))
        invalidating = set(rubric.get("invalidating_flags", INVALIDATING_FLAGS))
        invalid = bool(set(flags) & invalidating)
        score = 0.0 if invalid else sum(normalized[key] * weights[key] for key in weights)
        tier = "VOID" if invalid else max(
            ((name, threshold) for name, threshold in rubric["tiers"].items() if score >= threshold),
            key=lambda item: item[1],
        )[0]
        points = 0 if invalid else int(round(score * 100))
        payload={
                "score": round(score, 6), "tier": tier, "non_financial_points": points,
                "dimensions": normalized, "weights": weights, "evidence_refs": evidence_refs,
                "sample_size": sample_size, "integrity_flags": flags,
                "rubric_version": rubric["schema_version"], "permissions_changed": False,
            }
        event = (self.ledger.append_in_transaction(_connection,actor_id=evaluator_id,
            actor_version=actor_version,domain=department,event_type="merit.assessed",
            aggregate_id=agent_id,correlation_id=agent_id,payload=payload)
            if _connection is not None else self.ledger.append(actor_id=evaluator_id,
            actor_version=actor_version,domain=department,event_type="merit.assessed",
            aggregate_id=agent_id,correlation_id=agent_id,payload=payload))
        return {"agent_id": agent_id, "evaluator_id": evaluator_id, "score": round(score, 6),
                "tier": tier, "non_financial_points": points, "dimensions": normalized,
                "evidence_refs": evidence_refs, "sample_size": sample_size,
                "integrity_flags": flags, "event_id": event.event_id,
                "permissions_changed": False}
