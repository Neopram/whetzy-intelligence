#!/usr/bin/env python3
"""Validate the PromptOps policy, schema and routing crosswalk without running tests."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = Path("docs/promptops/PROMPT_EVOLUTION_POLICY.json")
SCHEMA_PATH = Path("docs/promptops/schemas/PROMPT_EVOLUTION_POLICY.schema.json")
MANIFEST_PATH = Path("docs/promptops/manifest.json")
README_PATH = Path("docs/promptops/README.md")
MASTER_PATH = Path("docs/promptops/MASTER_PROMPT.md")
HANDLER_PATH = Path("docs/promptops/prompts/10_ADAPTIVE_PROMPT_GOVERNANCE.md")


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def audit(root: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    paths = {
        "policy": root / POLICY_PATH,
        "schema": root / SCHEMA_PATH,
        "manifest": root / MANIFEST_PATH,
        "readme": root / README_PATH,
        "master": root / MASTER_PATH,
        "handler": root / HANDLER_PATH,
    }
    for label, path in paths.items():
        if not path.is_file():
            errors.append(f"{label} file is missing: {path.relative_to(root)}")
    if errors:
        return {"status": "FAIL", "errors": errors, "warnings": warnings}

    try:
        policy = _load(paths["policy"])
        schema = _load(paths["schema"])
        manifest = _load(paths["manifest"])
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"status": "FAIL", "errors": [f"invalid PromptOps JSON: {exc}"], "warnings": warnings}

    try:
        from jsonschema.validators import validator_for
        validator_type = validator_for(schema)
        validator_type.check_schema(schema)
        validator = validator_type(schema)
        for error in sorted(validator.iter_errors(policy), key=lambda item: (list(map(str, item.absolute_path)), item.message)):
            pointer = "/" + "/".join(str(part) for part in error.absolute_path) if error.absolute_path else ""
            errors.append(f"{POLICY_PATH}{pointer}: {error.message}")
    except ImportError as exc:
        errors.append(f"jsonschema validation dependency is unavailable: {exc}")
    except Exception as exc:
        errors.append(f"PromptOps policy schema validation failed: {type(exc).__name__}: {exc}")

    execution_order = manifest.get("execution_order")
    expected_order = [f"WI-PO-{index:02d}" for index in range(1, 10)]
    if execution_order != expected_order:
        errors.append("PromptOps execution_order must remain WI-PO-01 through WI-PO-09")
    cross_cutting = manifest.get("cross_cutting_prompts", [])
    if not any(item.get("id") == "WI-PO-10" for item in cross_cutting if isinstance(item, dict)):
        errors.append("WI-PO-10 must be registered as a cross-cutting prompt")
    if "WI-PO-10" in (execution_order or []):
        errors.append("WI-PO-10 must not alter or reorder the core execution sequence")

    implementation = policy.get("implementation_status", {})
    rules = policy.get("execution_rules", {})
    if implementation.get("persistent_prompt_auto_activation") is not False:
        errors.append("persistent prompt auto-activation must remain disabled")
    if rules.get("automatic_persistent_prompt_activation") is not False:
        errors.append("automatic persistent prompt activation must remain false")
    if rules.get("allow_mid_run_prompt_replacement") is not False:
        errors.append("mid-run prompt replacement must remain prohibited")
    if rules.get("owner_approval_required_for_persistent_change_v1") is not True:
        errors.append("persistent prompt changes must require Owner approval")
    if rules.get("require_distinct_independent_reviewer") is not True:
        errors.append("persistent prompt changes must require a distinct independent reviewer")
    if policy.get("repository_scope", {}).get("excluded_repository") != "Neopram/whetzy":
        errors.append("separate Whetzy product must remain explicitly excluded")
    if set(policy.get("repository_scope", {}).get("cross_cutting_workstreams", [])) != {"W12", "W16", "W17"}:
        errors.append("adaptive governance must map to existing W12, W16 and W17 only")

    readme = paths["readme"].read_text(encoding="utf-8")
    master = paths["master"].read_text(encoding="utf-8")
    handler = paths["handler"].read_text(encoding="utf-8")
    if "WI-PO-10" not in readme or "WI-PO-10" not in handler:
        errors.append("WI-PO-10 routing references are incomplete")
    if "ADAPTIVE_PROMPT_GOVERNANCE.md" not in master:
        errors.append("master prompt does not reference adaptive prompt governance")
    if "NOT_IMPLEMENTED" not in str(implementation.get("runtime_enforcement", "")):
        errors.append("runtime implementation status must not overstate operational readiness")

    status = "FAIL" if errors else "PASS"
    return {
        "status": status,
        "errors": errors,
        "warnings": warnings,
        "summary": {
            "policy_id": policy.get("policy_id"),
            "prompt_class_count": len(policy.get("prompt_classes", [])),
            "lifecycle_state_count": len(policy.get("lifecycle_states", [])),
            "core_prompt_count": len(execution_order or []),
            "cross_cutting_prompt_count": len(cross_cutting),
            "runtime_enforcement": implementation.get("runtime_enforcement"),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    result = audit(args.root)
    print(json.dumps(result, indent=2 if args.pretty else None, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
