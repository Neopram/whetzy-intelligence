"""Fail-closed gate for the final WI behavioural test execution."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

GATE_PATH = Path("config/wi_final_verification_gate.json")
REQUIRED_GATES = (
    "scope_and_acceptance_reconciled",
    "authoritative_documentation_complete",
    "required_code_implementation_complete",
    "cross_component_integration_complete",
    "authorized_runtime_operational",
    "backup_restore_and_rollback_evidenced",
    "security_and_privacy_review_complete",
    "independent_technical_acceptance_complete",
)
POLICY = "DEFER_BEHAVIOURAL_TESTS_UNTIL_DOCUMENTATION_CODE_INTEGRATION_AND_OPERATIONAL_REALITY_COMPLETE"


def load_gate(path: Path) -> dict[str, Any]:
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError("final verification gate must be a JSON object")
    return document


def evaluate_final_gate(document: dict[str, Any], *, owner_confirmation_received: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    blockers: list[str] = []
    if document.get("schema_version") != "1.0.0":
        errors.append("schema_version must equal 1.0.0")
    if document.get("policy_id") != "WI_FINAL_BEHAVIOURAL_TEST_EXECUTION_GATE":
        errors.append("policy_id does not identify the WI final test gate")
    if document.get("execution_policy") != POLICY:
        errors.append("execution_policy does not match the deferred-test policy")
    if document.get("automatic_test_execution") is not False:
        errors.append("automatic_test_execution must remain false")

    gates = document.get("readiness_gates")
    if not isinstance(gates, dict):
        errors.append("readiness_gates must be an object")
        gates = {}
    for key in REQUIRED_GATES:
        if key not in gates or not isinstance(gates.get(key), bool):
            errors.append(f"readiness_gates.{key} must be an explicit boolean")
        elif gates[key] is not True:
            blockers.append(f"readiness gate not satisfied: {key}")

    candidate_sha = document.get("candidate_sha")
    valid_sha = (
        isinstance(candidate_sha, str)
        and len(candidate_sha) == 40
        and all(ch in "0123456789abcdef" for ch in candidate_sha)
    )
    if not valid_sha:
        blockers.append("a frozen full lowercase candidate_sha is required before final execution")

    if document.get("final_suite_authorized") is not True:
        blockers.append("final_suite_authorized is not true")

    owner = document.get("owner_authorization")
    if not isinstance(owner, dict):
        errors.append("owner_authorization must be an object")
        owner = {}
    if owner.get("approved") is not True:
        blockers.append("Owner approval has not been recorded")
    approval_ref = owner.get("approval_ref")
    if not isinstance(approval_ref, str) or not approval_ref.strip():
        blockers.append("Owner approval requires a non-empty approval_ref")
    if owner_confirmation_received is not True:
        blockers.append("explicit Owner confirmation was not supplied at final workflow dispatch")

    return {
        "eligible": not errors and not blockers,
        "errors": errors,
        "blockers": blockers,
        "candidate_sha": candidate_sha,
        "required_gate_count": len(REQUIRED_GATES),
        "satisfied_gate_count": sum(gates.get(key) is True for key in REQUIRED_GATES),
        "automatic_test_execution": document.get("automatic_test_execution"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", type=Path, default=Path(__file__).resolve().parents[1] / GATE_PATH)
    parser.add_argument("--require-authorized", action="store_true",
                        help="Return exit code 2 unless every final gate and Owner confirmation is satisfied")
    parser.add_argument("--owner-confirmation-received", action="store_true",
                        help="Record the explicit Owner confirmation supplied at manual final-suite dispatch")
    args = parser.parse_args()
    try:
        report = evaluate_final_gate(
            load_gate(args.gate), owner_confirmation_received=args.owner_confirmation_received
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"FINAL TEST GATE INVALID: {type(exc).__name__}: {exc}")
        return 1
    print("WI FINAL TEST GATE: " + ("AUTHORIZED" if report["eligible"] else "DEFERRED"))
    print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))
    if args.require_authorized and not report["eligible"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
