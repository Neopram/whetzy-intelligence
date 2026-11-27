"""Executable C0-C5 clearance checks, deliberately separate from R0-R5 action risk.

Clearance is an identity ceiling plus explicit compartment membership. It is not
granted by rank, profile prose, skill assessment, or an agent's own request.
"""
from __future__ import annotations

from dataclasses import dataclass

CLEARANCE_ORDER = {f"C{i}": i for i in range(6)}
RISK_ORDER = {f"R{i}": i for i in range(6)}
RISK_MINIMUM_CLEARANCE = {"R0": "C0", "R1": "C1", "R2": "C2", "R3": "C3", "R4": "C4", "R5": "C5"}
# Align ArtifactVault's PUBLIC/INTERNAL/CONFIDENTIAL/RESTRICTED classes
# with the WI C0-C3 information-classification ladder.
DATA_CLASS_MINIMUM_CLEARANCE = {
    "PUBLIC": "C0", "INTERNAL": "C1", "CONFIDENTIAL": "C2", "RESTRICTED": "C3",
}
COMPARTMENT_MINIMUM_CLEARANCE = {
    "PUBLIC": "C0",
    "KNOWLEDGE": "C1",
    "KNOWLEDGE-SOURCE": "C1",
    "CORE": "C2",
    "WHETZY": "C2",
    "GROWTH": "C2",
    "RESEARCH": "C2",
    "FINANCIAL-RESEARCH": "C2",
    "VENTURES": "C2",
    "CORE-RESEARCH": "C2",
    "MARKET-RESEARCH": "C2",
    "MISSION-METADATA": "C2",
    "RISK-METADATA": "C2",
    "SECURITY-METADATA": "C2",
    "OPERATIONS": "C2",
    "CREATIVE": "C2",
    "DATA": "C2",
    "ACADEMY": "C2",
    "GLOBAL": "C3",
    "AUDIT": "C3",
    "WHETZY-AUDIT": "C3",
    "FINANCIAL-AUDIT": "C3",
    "GLOBAL-AUDIT": "C3",
    "TREASURY-READ": "C3",
    "GLOBAL-COMPLIANCE": "C3",
    "GLOBAL-SECURITY": "C3",
    "COUNCIL-SECRET": "C4",
    "OWNER-RESERVED": "C5",
}
OWNER_ONLY_COMPARTMENTS = {"OWNER-RESERVED"}


@dataclass(frozen=True)
class ClearanceDecision:
    allowed: bool
    reason: str
    required_clearance: str
    effective_clearance: str


def validate_clearance(level: str, compartments: tuple[str, ...] | list[str]) -> tuple[str, tuple[str, ...]]:
    if level not in CLEARANCE_ORDER or level == "C5":
        raise ValueError("Agent clearance must be C0-C4; C5 is reserved to the constitutional Owner")
    if not isinstance(compartments, (tuple, list)) or any(
        not isinstance(item, str) or not item or item != item.strip() for item in compartments
    ):
        raise ValueError("Explicit compartment identifiers are required")
    normalized = tuple(sorted(set(compartments)))
    if len(normalized) != len(compartments):
        raise ValueError("Duplicate compartment grant")
    unknown = set(normalized) - set(COMPARTMENT_MINIMUM_CLEARANCE)
    if unknown:
        raise ValueError("Unknown clearance compartment: " + ", ".join(sorted(unknown)))
    if OWNER_ONLY_COMPARTMENTS.intersection(normalized):
        raise PermissionError("C5 Owner-reserved compartments cannot be delegated")
    for compartment in normalized:
        if CLEARANCE_ORDER[level] < CLEARANCE_ORDER[COMPARTMENT_MINIMUM_CLEARANCE[compartment]]:
            raise ValueError(f"{level} is below the minimum classification for {compartment}")
    return level, normalized


def authorize_clearance(*, level: str, compartments: tuple[str, ...] | list[str],
                        required_compartment: str, risk: str,
                        data_class: str = "PUBLIC") -> ClearanceDecision:
    if level not in CLEARANCE_ORDER or level == "C5":
        return ClearanceDecision(False, "invalid_or_owner_only_clearance", "C5", str(level))
    if not isinstance(risk, str) or risk not in RISK_ORDER or risk == "R5":
        return ClearanceDecision(False, "unknown_or_prohibited_risk", "C5", level)
    if not isinstance(required_compartment, str) or required_compartment not in COMPARTMENT_MINIMUM_CLEARANCE:
        return ClearanceDecision(False, "unknown_compartment_default_deny", "C5", level)
    if not isinstance(data_class, str) or data_class not in DATA_CLASS_MINIMUM_CLEARANCE:
        return ClearanceDecision(False, "unknown_data_class_default_deny", "C5", level)
    compartment_required = CLEARANCE_ORDER[COMPARTMENT_MINIMUM_CLEARANCE[required_compartment]]
    risk_required = CLEARANCE_ORDER[RISK_MINIMUM_CLEARANCE[risk]]
    data_required = CLEARANCE_ORDER[DATA_CLASS_MINIMUM_CLEARANCE[data_class]]
    required = max(compartment_required, risk_required, data_required)
    if required_compartment not in compartments:
        return ClearanceDecision(False, "compartment_not_granted", "C"+str(required), level)
    if CLEARANCE_ORDER[level] < required:
        reason = ("insufficient_clearance_for_data_class"
                  if data_required > max(compartment_required, risk_required)
                  else "insufficient_clearance_for_compartment_or_risk")
        return ClearanceDecision(False, reason, "C"+str(required), level)
    return ClearanceDecision(True, "clearance_and_compartment_satisfied", "C"+str(required), level)
