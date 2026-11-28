#!/usr/bin/env python3
"""Read-only release contract audit for configuration, routes and shipped UI assets."""
from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ALLOWED_STATUSES = {"NOT_STARTED", "IN_PROGRESS", "BLOCKED", "FAILED", "PASS", "WAIVED"}
SCRIPT_RE = re.compile(r"<script\b[^>]*\bsrc\s*=\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
STYLE_RE = re.compile(r"<link\b(?=[^>]*\brel\s*=\s*['\"]stylesheet['\"])[^>]*\bhref\s*=\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)


def _read_json(path: Path, errors: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(f"{path.as_posix()}: {type(exc).__name__}: {exc}")
        return None


def _walk_refs(value: Any, source: str, root: Path, errors: list[str]) -> None:
    if isinstance(value, dict):
        ref = value.get("$ref")
        if isinstance(ref, str) and ref and not ref.startswith("#") and "://" not in ref:
            target_part = ref.split("#", 1)[0]
            target = (root / source).parent / target_part
            try:
                target.resolve().relative_to(root.resolve())
            except ValueError:
                errors.append(f"{source}: schema $ref escapes repository root: {ref}")
            else:
                if not target.is_file():
                    errors.append(f"{source}: unresolved local schema $ref: {ref}")
        for child in value.values():
            _walk_refs(child, source, root, errors)
    elif isinstance(value, list):
        for child in value:
            _walk_refs(child, source, root, errors)


def _acceptance_errors(root: Path, errors: list[str]) -> dict[str, Any]:
    path = root / "config" / "master_continuation_acceptance.json"
    registry = _read_json(path, errors)
    if not isinstance(registry, dict):
        return {"records": 0, "unique_ids": 0, "statuses": {}}
    items = registry.get("items")
    if not isinstance(items, list):
        errors.append("config/master_continuation_acceptance.json: items must be an array")
        return {"records": 0, "unique_ids": 0, "statuses": {}}
    identifiers: list[str] = []
    statuses: dict[str, int] = {}
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"Acceptance record {index} must be an object")
            continue
        identity = item.get("id")
        if not isinstance(identity, str) or not identity.strip():
            errors.append(f"Acceptance record {index} has no non-empty ID")
        else:
            identifiers.append(identity)
        status = item.get("status")
        if status not in ALLOWED_STATUSES:
            errors.append(f"Acceptance {identity!r} has unsupported status {status!r}")
        else:
            statuses[status] = statuses.get(status, 0) + 1
        if status == "PASS" and not item.get("evidence"):
            errors.append(f"Acceptance {identity!r} is PASS without evidence")
        if status == "WAIVED" and not isinstance(item.get("waiver"), dict):
            errors.append(f"Acceptance {identity!r} is WAIVED without waiver record")
    duplicates = sorted({value for value in identifiers if identifiers.count(value) > 1})
    if duplicates:
        errors.append(f"Duplicate acceptance IDs: {duplicates}")
    return {"records": len(items), "unique_ids": len(set(identifiers)), "statuses": statuses,
            "duplicate_ids": duplicates}


def _asset_allowlist(root: Path, errors: list[str]) -> set[str]:
    path = root / "src" / "wi" / "mission_control.py"
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        errors.append(f"{path.relative_to(root)}: cannot parse static asset allowlist: {exc}")
        return set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "ASSETS"
                                                 for target in node.targets):
            if not isinstance(node.value, ast.Dict):
                errors.append("Mission Control ASSETS must be a literal dictionary")
                return set()
            names = []
            for key in node.value.keys:
                if isinstance(key, ast.Constant) and isinstance(key.value, str):
                    names.append(key.value)
                else:
                    errors.append("Mission Control ASSETS contains a non-literal key")
            duplicates = sorted({name for name in names if names.count(name) > 1})
            if duplicates:
                errors.append(f"Mission Control ASSETS contains duplicate keys: {duplicates}")
            return set(names)
    errors.append("Mission Control ASSETS dictionary was not found")
    return set()


def _local_asset_paths(root: Path, ui_html: str) -> list[str]:
    values = SCRIPT_RE.findall(ui_html) + STYLE_RE.findall(ui_html)
    local: list[str] = []
    for value in values:
        parts = urlsplit(value)
        if parts.scheme or parts.netloc:
            continue
        path = parts.path.lstrip("/")
        if path:
            local.append(path)
    return local


def _route_inventory(root: Path, errors: list[str]) -> dict[str, Any]:
    path = root / "src" / "wi" / "mission_control.py"
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        errors.append(f"{path.relative_to(root)}: cannot parse route inventory: {exc}")
        return {}
    result: dict[str, Any] = {}
    for class_node in (node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Handler"):
        for method in (node for node in class_node.body if isinstance(node, ast.FunctionDef)
                       and node.name in {"do_GET", "do_POST", "do_PUT", "do_DELETE", "do_PATCH"}):
            locations: dict[str, list[int]] = {}
            for node in ast.walk(method):
                if not isinstance(node, ast.Compare) or not isinstance(node.left, ast.Name):
                    continue
                if node.left.id not in {"path", "request_path"} or not node.comparators:
                    continue
                candidates: list[ast.AST] = []
                if isinstance(node.ops[0], ast.Eq):
                    candidates = [node.comparators[0]]
                elif isinstance(node.ops[0], (ast.In, ast.NotIn)) and isinstance(node.comparators[0], (ast.Set, ast.Tuple, ast.List)):
                    candidates = list(node.comparators[0].elts)
                for candidate in candidates:
                    if isinstance(candidate, ast.Constant) and isinstance(candidate.value, str) and candidate.value.startswith("/api/"):
                        locations.setdefault(candidate.value, []).append(getattr(node, "lineno", 0))
            duplicates = {route: sorted(lines) for route, lines in locations.items() if len(lines) > 1}
            result[method.name] = {
                "literal_route_count": len(locations),
                "duplicate_literal_routes": duplicates,
            }
    return result


def audit(root: Path) -> dict[str, Any]:
    root = root.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    config_files = sorted((root / "config").rglob("*.json"))
    for path in config_files:
        _read_json(path, errors)

    schema_files = [path for path in config_files if path.name.endswith(".schema.json")]
    for path in schema_files:
        schema = _read_json(path, errors)
        if schema is not None:
            _walk_refs(schema, path.relative_to(root).as_posix(), root, errors)

    acceptance = _acceptance_errors(root, errors)
    assets = _asset_allowlist(root, errors)
    html_path = root / "ui" / "index.html"
    try:
        html = html_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"ui/index.html: {type(exc).__name__}: {exc}")
        html = ""
    local_assets = _local_asset_paths(root, html)
    for asset in local_assets:
        if asset not in assets:
            errors.append(f"ui/index.html references {asset!r}, but Mission Control ASSETS does not allow it")
        if not (root / "ui" / asset).is_file():
            errors.append(f"ui/index.html references missing local asset {asset!r}")

    for asset in assets:
        if not (root / "ui" / asset).is_file():
            errors.append(f"Mission Control ASSETS allows missing UI asset {asset!r}")

    routes = _route_inventory(root, errors)
    for method, payload in routes.items():
        duplicates = payload.get("duplicate_literal_routes", {})
        if duplicates:
            warnings.append(f"{method} has repeated literal route conditions; review manually: {duplicates}")

    return {
        "schema_version": "1.0.0",
        "tool": "wi_release_contract_audit",
        "mode": "READ_ONLY",
        "summary": {
            "config_json_files": len(config_files),
            "schema_files": len(schema_files),
            "ui_local_assets": len(local_assets),
            "mission_control_assets": len(assets),
            "acceptance_records": acceptance["records"],
            "unique_acceptance_ids": acceptance["unique_ids"],
            "route_methods": len(routes),
            "errors": len(errors),
            "warnings": len(warnings),
        },
        "acceptance": acceptance,
        "ui_local_assets": local_assets,
        "mission_control_assets": sorted(assets),
        "routes": routes,
        "errors": errors,
        "warnings": warnings,
        "limitations": [
            "Local schema $ref existence is checked; this is not full JSON Schema instance validation.",
            "Literal route repetitions are emitted as review warnings; dynamic branches and method semantics require human review.",
            "A clean static audit does not replace HTTP, browser, security, migration or concurrency tests.",
            "No route is invoked and no external service or provider is contacted.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    report = audit(args.root)
    print(json.dumps(report, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=True))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
