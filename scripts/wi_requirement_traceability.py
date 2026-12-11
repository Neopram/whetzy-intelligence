"""Validate requirement-level traceability against WI's canonical workstream DAG.

This is a read-only, standard-library gate. It deliberately does not run tests or
claim implementation completion: only exact references and evidence can advance
a requirement beyond DISCOVERED.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

MANIFEST = Path("config/wi_code_closure_workstreams.json")
REGISTRY = Path("config/wi_requirement_traceability.json")
STATUSES = {
    "DISCOVERED", "IMPLEMENTATION_IN_PROGRESS", "IMPLEMENTED", "INTEGRATED",
    "VERIFIED", "BLOCKED", "DEFERRED", "NOT_APPLICABLE",
}


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def audit(root: Path) -> dict[str, Any]:
    root = root.resolve()
    errors: list[str] = []
    try:
        manifest = _load(root / MANIFEST)
        registry = _load(root / REGISTRY)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"errors": [f"cannot load traceability inputs: {type(exc).__name__}: {exc}"],
                "summary": {"requirement_count": 0, "error_count": 1},
                "status_counts": {}}

    streams = manifest.get("workstreams", [])
    requirements = registry.get("requirements", [])
    stream_by_id = {item.get("id"): item for item in streams if isinstance(item, dict)}
    expected = {
        (stream.get("id"), index, statement)
        for stream in streams if isinstance(stream, dict)
        for index, statement in enumerate(stream.get("acceptance", []), start=1)
    }
    observed: set[tuple[str, int, str]] = set()
    ids: set[str] = set()
    counts: dict[str, int] = {}
    states_by_stream: dict[str, list[str]] = {}

    if registry.get("schema_version") != "1.0.0":
        errors.append("registry schema_version must equal 1.0.0")
    if registry.get("repository") != manifest.get("repository"):
        errors.append("registry repository must match canonical workstream manifest")
    if registry.get("source_manifest") != MANIFEST.as_posix():
        errors.append("registry source_manifest must identify the canonical workstream manifest")
    if registry.get("candidate_branch") != manifest.get("branch"):
        errors.append("registry candidate_branch must match the canonical workstream manifest")
    candidate_sha = registry.get("candidate_sha")
    valid_sha = (
        isinstance(candidate_sha, str)
        and len(candidate_sha) == 40
        and all(character in "0123456789abcdef" for character in candidate_sha)
    )
    if not valid_sha:
        errors.append("registry candidate_sha must be a full lowercase 40-character Git SHA")
    if not isinstance(requirements, list):
        errors.append("requirements must be an array")
        requirements = []

    for index, item in enumerate(requirements):
        label = f"requirements[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object")
            continue
        requirement_id = item.get("requirement_id")
        workstream_id = item.get("workstream_id")
        statement = item.get("statement")
        status = item.get("status")
        if not isinstance(requirement_id, str) or not requirement_id:
            errors.append(f"{label}.requirement_id is required")
        elif requirement_id in ids:
            errors.append(f"duplicate requirement_id: {requirement_id}")
        else:
            ids.add(requirement_id)
        if workstream_id not in stream_by_id:
            errors.append(f"{label} references unknown workstream {workstream_id!r}")
            continue
        prefix = f"{workstream_id}-R"
        try:
            ordinal = int(requirement_id[len(prefix):]) if requirement_id.startswith(prefix) else -1
        except (TypeError, ValueError):
            ordinal = -1
        if ordinal < 1:
            errors.append(f"{label} requirement_id must use {prefix}NN")
        if not isinstance(statement, str) or not statement.strip():
            errors.append(f"{label}.statement must be non-empty")
            continue
        observed.add((workstream_id, ordinal, statement))
        if status not in STATUSES:
            errors.append(f"{requirement_id}: invalid status {status!r}")
            continue
        counts[status] = counts.get(status, 0) + 1
        states_by_stream.setdefault(workstream_id, []).append(status)
        refs = {}
        for field in ("implementation_refs", "contract_refs", "evidence_refs"):
            value = item.get(field)
            if not isinstance(value, list) or any(not isinstance(ref, str) or not ref.strip() for ref in value):
                errors.append(f"{requirement_id}: {field} must be an array of non-empty strings")
                refs[field] = []
            else:
                refs[field] = value
        if status in {"IMPLEMENTED", "INTEGRATED", "VERIFIED"} and not refs["implementation_refs"]:
            errors.append(f"{requirement_id}: {status} requires implementation_refs")
        if status in {"INTEGRATED", "VERIFIED"} and not refs["contract_refs"]:
            errors.append(f"{requirement_id}: {status} requires contract_refs")
        if status == "VERIFIED" and not refs["evidence_refs"]:
            errors.append(f"{requirement_id}: VERIFIED requires evidence_refs")
        if status in {"BLOCKED", "DEFERRED", "NOT_APPLICABLE"} and not str(item.get("notes", "")).strip():
            errors.append(f"{requirement_id}: {status} requires a rationale in notes")
        if item.get("independent_review") not in {
            "NOT_REQUIRED_YET", "REVIEW_REQUIRED", "PASS", "FAIL", "NOT_APPLICABLE"
        }:
            errors.append(f"{requirement_id}: invalid independent_review state")

    if observed != expected:
        missing = len(expected - observed)
        extra = len(observed - expected)
        errors.append(f"registry/manifest acceptance mismatch: {missing} missing, {extra} extra or altered")
    if len(requirements) != len(expected):
        errors.append(f"requirement count mismatch: expected {len(expected)}, found {len(requirements)}")

    # Keep workstream lifecycle claims consistent with their requirement records.
    for stream_id, stream in stream_by_id.items():
        stream_status = stream.get("status")
        child_states = states_by_stream.get(stream_id, [])
        if stream_status == "NOT_STARTED" and any(state != "DISCOVERED" for state in child_states):
            errors.append(f"{stream_id}: NOT_STARTED conflicts with progressed requirement state(s)")
        if stream_status == "PASS" and any(state not in {"VERIFIED", "NOT_APPLICABLE"} for state in child_states):
            errors.append(f"{stream_id}: PASS requires every requirement to be VERIFIED or NOT_APPLICABLE")
        if stream_status == "BLOCKED" and "BLOCKED" not in child_states:
            errors.append(f"{stream_id}: BLOCKED requires at least one BLOCKED requirement")
        if stream_status == "NOT_APPLICABLE" and any(state != "NOT_APPLICABLE" for state in child_states):
            errors.append(f"{stream_id}: NOT_APPLICABLE conflicts with applicable requirement state(s)")

    summary = registry.get("summary")
    if not isinstance(summary, dict):
        errors.append("registry summary must be an object")
    else:
        if summary.get("requirement_count") != len(requirements):
            errors.append("summary requirement_count must match the requirements array")
        if summary.get("workstream_count") != len(stream_by_id):
            errors.append("summary workstream_count must match the canonical workstream manifest")
        if summary.get("status_counts") != dict(sorted(counts.items())):
            errors.append("summary status_counts must match the actual requirement states")
        if not isinstance(summary.get("status"), str) or not summary["status"].strip():
            errors.append("summary status must be a non-empty string")

    return {
        "errors": errors,
        "status_counts": dict(sorted(counts.items())),
        "summary": {
            "workstream_count": len(stream_by_id),
            "requirement_count": len(requirements),
            "expected_requirement_count": len(expected),
            "error_count": len(errors),
            "completion_claims_verified": counts.get("VERIFIED", 0),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    result = audit(args.root)
    print(json.dumps(result, indent=2 if args.pretty else None, ensure_ascii=False, sort_keys=True))
    return 0 if not result["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
