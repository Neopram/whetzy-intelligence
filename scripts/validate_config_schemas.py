#!/usr/bin/env python3
"""Validate WI configuration instances against adjacent JSON Schemas.

The command is read-only. It validates every discovered schema definition and every
configuration instance with a matching <name>.schema.json. Unpaired config files are
reported explicitly; --require-all-schemas makes missing coverage a failing gate.
Remote reference retrieval is disabled.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _deny_remote(uri: str) -> Any:
    raise ValueError(f"Remote JSON Schema reference resolution is disabled: {uri}")


def audit(root: Path, *, require_all: bool) -> dict[str, Any]:
    try:
        from jsonschema import FormatChecker
        from jsonschema.validators import RefResolver, validator_for
    except ImportError as exc:
        return {
            "status": "BLOCKED",
            "errors": [f"Install the validation extra: {exc}"],
            "summary": {"schema_count": 0, "instance_count": 0, "unpaired_count": 0},
        }

    schema_paths = sorted(
        path for folder in (root / "config", root / "schemas")
        if folder.is_dir() for path in folder.rglob("*.schema.json")
    )
    config_paths = sorted((root / "config").rglob("*.json"))
    errors: list[str] = []
    warnings: list[str] = []
    schemas: dict[Path, dict[str, Any]] = {}

    for path in schema_paths:
        try:
            schema = _load(path)
            if not isinstance(schema, dict):
                raise ValueError("schema root must be an object")
            validator_type = validator_for(schema)
            validator_type.check_schema(schema)
            schemas[path.resolve()] = schema
        except Exception as exc:
            errors.append(f"{path.relative_to(root).as_posix()}: invalid schema: {type(exc).__name__}: {exc}")

    store: dict[str, Any] = {}
    for path, schema in schemas.items():
        store[path.as_uri()] = schema
        schema_id = schema.get("$id")
        if isinstance(schema_id, str) and schema_id:
            store[schema_id] = schema

    instance_count = 0
    unpaired: list[str] = []
    for instance_path in config_paths:
        if instance_path.name.endswith(".schema.json"):
            continue
        relative = instance_path.relative_to(root).as_posix()
        try:
            instance = _load(instance_path)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(
                f"{relative}: invalid JSON: {type(exc).__name__}: {exc}"
            )
            continue

        schema_path = instance_path.with_name(instance_path.stem + ".schema.json").resolve()
        schema = schemas.get(schema_path)
        if schema is None:
            unpaired.append(relative)
            continue
        try:
            validator_type = validator_for(schema)
            resolver = RefResolver(
                base_uri=schema_path.as_uri(),
                referrer=schema,
                store=store,
                handlers={"http": _deny_remote, "https": _deny_remote},
            )
            validator = validator_type(
                schema, resolver=resolver, format_checker=FormatChecker()
            )
            for error in sorted(validator.iter_errors(instance),
                                key=lambda item: (list(map(str, item.absolute_path)), item.message)):
                pointer = "/" + "/".join(
                    str(part).replace("~", "~0").replace("/", "~1")
                    for part in error.absolute_path
                ) if error.absolute_path else ""
                errors.append(
                    f"{relative}#{pointer}: {error.message}"
                )
            instance_count += 1
        except Exception as exc:
            errors.append(
                f"{relative}: validation error: {type(exc).__name__}: {exc}"
            )

    if unpaired:
        warnings.append(f"{len(unpaired)} configuration JSON files have no adjacent JSON Schema")
    status = "FAIL" if errors or (require_all and unpaired) else ("PARTIAL" if unpaired else "PASS")
    return {
        "status": status,
        "errors": errors,
        "warnings": warnings,
        "unpaired_config_files": unpaired,
        "summary": {
            "schema_count": len(schemas),
            "schema_files_discovered": len(schema_paths),
            "config_json_count": len(config_paths),
            "instance_count": instance_count,
            "unpaired_count": len(unpaired),
            "error_count": len(errors),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--require-all-schemas", action="store_true")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    result = audit(args.root, require_all=args.require_all_schemas)
    print(json.dumps(result, indent=2 if args.pretty else None,
                     ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] in {"PASS", "PARTIAL"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
