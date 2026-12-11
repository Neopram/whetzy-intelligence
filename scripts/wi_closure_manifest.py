"""Validate WI's technical-closure workstream registry and dependency DAG.

Standard-library only and read-only. This validates the manifest's core semantics
and checks the declared JSON Schema file. It does not claim to implement all of
JSON Schema Draft 2020-12.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

MANIFEST = Path("config/wi_code_closure_workstreams.json")
SCHEMA = Path("schemas/wi_code_closure_workstreams.schema.json")
ID_PATTERN = re.compile(r"W[0-9]{2}")
ALLOWED_STATUSES = {
    "NOT_STARTED", "IN_PROGRESS", "PASS", "FAIL", "BLOCKED",
    "NOT_APPLICABLE", "REPORTED_UNVERIFIED", "REVIEW_REQUIRED",
}


def validate_document(document: Any) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return {
            "errors": ["manifest root must be a JSON object"],
            "topological_order": [],
            "summary": {"workstream_count": 0, "status_counts": {}, "error_count": 1},
        }

    if document.get("schema_version") != "1.0.0":
        errors.append("schema_version must equal 1.0.0")
    if document.get("repository") != "Neopram/whetzy-intelligence":
        errors.append("repository must identify Neopram/whetzy-intelligence")
    if not isinstance(document.get("target_scope"), list) or not document["target_scope"]:
        errors.append("target_scope must be a non-empty array")

    policy = document.get("completion_policy")
    if not isinstance(policy, dict) or policy.get("unit") != "requirement":
        errors.append("completion_policy.unit must be requirement")
    elif not all(isinstance(policy.get(key), list) and policy[key] for key in
                 ("pass_requires", "disallow_inference_from", "unresolved_statuses")):
        errors.append("completion_policy must define evidence and unresolved-state rules")

    streams = document.get("workstreams")
    if not isinstance(streams, list) or not streams:
        errors.append("workstreams must be a non-empty array")
        streams = []

    by_id: dict[str, dict[str, Any]] = {}
    counts: Counter[str] = Counter()
    for index, item in enumerate(streams):
        label = f"workstreams[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object")
            continue
        stream_id = item.get("id")
        if not isinstance(stream_id, str) or not ID_PATTERN.fullmatch(stream_id):
            errors.append(f"{label}.id must match WNN")
            continue
        if stream_id in by_id:
            errors.append(f"duplicate workstream id: {stream_id}")
            continue
        by_id[stream_id] = item
        status = item.get("status")
        if status not in ALLOWED_STATUSES:
            errors.append(f"{stream_id}: invalid status {status!r}")
        else:
            counts[status] += 1
        for key in ("title", "objective"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f"{stream_id}: {key} is required")
        acceptance = item.get("acceptance")
        if not isinstance(acceptance, list) or not acceptance or any(
            not isinstance(value, str) or not value.strip() for value in acceptance
        ):
            errors.append(f"{stream_id}: explicit acceptance criteria are required")
        domains = item.get("domains")
        if not isinstance(domains, list) or not domains or any(
            not isinstance(value, str) or not value.strip() for value in domains
        ):
            errors.append(f"{stream_id}: one or more domains are required")
        dependencies = item.get("dependencies")
        if not isinstance(dependencies, list) or any(
            not isinstance(value, str) or not ID_PATTERN.fullmatch(value) for value in dependencies
        ):
            errors.append(f"{stream_id}: dependencies must be an array of WNN IDs")
        elif len(dependencies) != len(set(dependencies)):
            errors.append(f"{stream_id}: duplicate dependencies are not allowed")
        elif stream_id in dependencies:
            errors.append(f"{stream_id}: self-dependency is not allowed")

    for stream_id, item in by_id.items():
        for dependency in item.get("dependencies", []):
            if dependency not in by_id:
                errors.append(f"{stream_id}: missing dependency {dependency}")

    states: dict[str, int] = {}
    order: list[str] = []

    def visit(stream_id: str) -> None:
        mark = states.get(stream_id, 0)
        if mark == 2:
            return
        if mark == 1:
            errors.append(f"dependency cycle detected at {stream_id}")
            return
        states[stream_id] = 1
        for dependency in by_id[stream_id].get("dependencies", []):
            if dependency in by_id:
                visit(dependency)
        states[stream_id] = 2
        order.append(stream_id)

    for stream_id in by_id:
        visit(stream_id)

    return {
        "errors": errors,
        "topological_order": order,
        "summary": {
            "workstream_count": len(by_id),
            "status_counts": dict(sorted(counts.items())),
            "dependency_order_count": len(order),
            "error_count": len(errors),
        },
    }


def audit(root: Path) -> dict[str, Any]:
    root = root.resolve()
    manifest_path = root / MANIFEST
    schema_path = root / SCHEMA
    if not manifest_path.is_file():
        errors = [f"missing manifest: {MANIFEST.as_posix()}"]
        return {"errors": errors, "topological_order": [],
                "summary": {"workstream_count": 0, "status_counts": {},
                            "dependency_order_count": 0, "error_count": 1}}
    try:
        document = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors = [f"invalid manifest: {type(exc).__name__}: {exc}"]
        return {"errors": errors, "topological_order": [],
                "summary": {"workstream_count": 0, "status_counts": {},
                            "dependency_order_count": 0, "error_count": 1}}

    result = validate_document(document)
    errors = list(result["errors"])
    if not schema_path.is_file():
        errors.append(f"missing schema: {SCHEMA.as_posix()}")
    else:
        try:
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
                errors.append("schema must declare JSON Schema draft 2020-12")
            if not isinstance(schema.get("properties"), dict) or "workstreams" not in schema["properties"]:
                errors.append("schema must define workstreams")
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"invalid schema: {type(exc).__name__}: {exc}")
    result["errors"] = errors
    result["summary"]["error_count"] = len(errors)
    result["summary"]["schema_present"] = schema_path.is_file()
    return result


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
