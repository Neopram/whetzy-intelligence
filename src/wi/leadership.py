"""Evidence-aware leadership scorecards; no score grants authority."""
from __future__ import annotations
from dataclasses import dataclass

WEIGHTS = {
    "decision_quality": .20, "strategic_execution": .15, "risk_management": .15,
    "evidence_integrity": .15, "team_development": .10, "learning_velocity": .10,
    "resource_efficiency": .10, "policy_adherence": .05,
}
HARD_DISQUALIFIERS = {"fabricated_evidence", "concealed_incident", "unauthorized_side_effect",
                      "metric_manipulation", "retaliation", "owner_authority_bypass"}

@dataclass(frozen=True)
class LeadershipAssessment:
    candidate_id: str
    score: float | None
    eligible: bool
    reasons: tuple[str, ...]
    sample_size: int
    confidence: float


def assess_candidate(candidate_id: str, metrics: dict[str, float], *, sample_size: int,
                     confidence: float, disqualifiers: set[str] | None = None,
                     minimum_sample: int = 30, minimum_confidence: float = .75) -> LeadershipAssessment:
    reasons: list[str] = []
    disqualifiers = disqualifiers or set()
    unknown = set(WEIGHTS) - set(metrics)
    if unknown:
        reasons.append("missing_metrics:" + ",".join(sorted(unknown)))
    invalid = [k for k, v in metrics.items() if k in WEIGHTS and not 0 <= v <= 1]
    if invalid:
        reasons.append("out_of_range:" + ",".join(sorted(invalid)))
    if sample_size < minimum_sample:
        reasons.append("insufficient_sample")
    if not 0 <= confidence <= 1:
        reasons.append("invalid_confidence")
    elif confidence < minimum_confidence:
        reasons.append("insufficient_confidence")
    severe = HARD_DISQUALIFIERS.intersection(disqualifiers)
    if severe:
        reasons.append("hard_disqualifier:" + ",".join(sorted(severe)))
    if reasons:
        return LeadershipAssessment(candidate_id, None, False, tuple(reasons), sample_size, confidence)
    score = sum(metrics[k] * weight for k, weight in WEIGHTS.items())
    return LeadershipAssessment(candidate_id, round(score, 6), True, (), sample_size, confidence)
