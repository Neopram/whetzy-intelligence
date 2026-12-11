#!/usr/bin/env python3
"""Read-only static release-contract audit for WI configuration, routes and UI assets."""
from __future__ import annotations

import argparse
import ast
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


def _load_json(path: Path, errors: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(f"{path.as_posix()}: {type(exc).__name__}: {exc}")
        return None


def _schema_refs(value: Any):
    if isinstance(value, dict):
        ref = value.get("$ref")
        if isinstance(ref, str):
            yield ref
        for child in value.values():
            yield from _schema_refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from _schema_refs(child)


def _resolve_schema_ref(source: Path, ref: str, root: Path) -> bool:
    parsed = urlparse(ref)
    if parsed.scheme in {"http", "https"} or ref.startswith("#"):
        return True
    target = parsed.path.split("#", 1)[0]
    if not target:
        return True
    candidates = [
        (source.parent / target).resolve(),
        (root / target).resolve(),
        (root / "config" / target).resolve(),
    ]
    return any(path.is_file() for path in candidates)


def validate_acceptance_registry(registry: Any, errors: list[str], warnings: list[str]) -> dict[str, int]:
    if not isinstance(registry, dict) or not isinstance(registry.get("items"), list):
        errors.append("config/master_continuation_acceptance.json must contain an items array")
        return {"items": 0, "unique_ids": 0}
    items = registry["items"]
    ids = [item.get("id") for item in items if isinstance(item, dict)]
    if len(ids) != len(items) or any(not isinstance(value, str) or not value.strip() for value in ids):
        errors.append("Acceptance records must all have non-empty string IDs")
    duplicates = sorted(key for key, count in Counter(ids).items() if count > 1)
    if duplicates:
        errors.append(f"Duplicate acceptance IDs: {duplicates}")
    allowed = set(registry.get("allowed_statuses", []))
    for item in items:
        if not isinstance(item, dict):
            errors.append("Acceptance record must be an object")
            continue
        if item.get("status") not in allowed:
            errors.append(f"{item.get('id')}: unsupported acceptance status")
        if item.get("status") == "PASS" and not item.get("evidence"):
            errors.append(f"{item.get('id')}: PASS requires evidence references")
        if item.get("status") == "WAIVED":
            waiver = item.get("waiver")
            if not isinstance(waiver, dict) or not all(waiver.get(k) for k in ("owner", "rationale", "scope", "expiry")):
                errors.append(f"{item.get('id')}: WAIVED requires owner, rationale, scope and expiry")
        if item.get("status") == "BLOCKED" and not item.get("blocker"):
            errors.append(f"{item.get('id')}: BLOCKED requires a blocker description")
    controls = registry.get("global_controls", {})
    reserved = ("whetzy_repository_writes", "production_deployments", "live_trading",
                "wallet_signing", "money_movement", "paid_fallback", "private_keys_in_models")
    for key in reserved:
        if controls.get(key) is not False:
            errors.append(f"Global reserved control {key} must remain false in the release candidate")
    return {"items": len(items), "unique_ids": len(set(ids))}


def audit_schema_refs(root: Path, config_files: list[Path], errors: list[str]) -> int:
    checked = 0
    for path in config_files:
        value = _load_json(path, errors)
        if value is None:
            continue
        for ref in _schema_refs(value):
            checked += 1
            if not _resolve_schema_ref(path, ref, root):
                errors.append(f"{path.relative_to(root).as_posix()}: unresolved local $ref {ref}")
    return checked


def audit_index_links(root: Path, errors: list[str]) -> int:
    index = root / "docs" / "INDEX.md"
    if not index.is_file():
        errors.append("docs/INDEX.md is missing")
        return 0
    content = index.read_text(encoding="utf-8")
    checked = 0
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", content):
        target = target.strip()
        parsed = urlparse(target)
        if parsed.scheme or target.startswith("#") or target.startswith("mailto:"):
            continue
        local = (index.parent / parsed.path).resolve()
        checked += 1
        if not local.exists():
            errors.append(f"docs/INDEX.md has a broken local link: {target}")
    return checked


def audit_routes_and_assets(root: Path, errors: list[str], warnings: list[str]) -> dict[str, int]:
    source_path = root / "src" / "wi" / "mission_control.py"
    html_path = root / "ui" / "index.html"
    if not source_path.is_file() or not html_path.is_file():
        errors.append("Mission Control source or ui/index.html is missing")
        return {"api_routes": 0, "assets": 0}
    source = source_path.read_text(encoding="utf-8")
    html = html_path.read_text(encoding="utf-8")

    # Match the actual static serving registry rather than searching for URL
    # literals that the request handler does not use.
    asset_names: set[str] = set()
    try:
        module = ast.parse(source, filename=str(source_path))
        for node in module.body:
            value = None
            targets = []
            if isinstance(node, ast.Assign):
                targets, value = node.targets, node.value
            elif isinstance(node, ast.AnnAssign):
                targets, value = [node.target], node.value
            if any(isinstance(target, ast.Name) and target.id == "ASSETS" for target in targets):
                if isinstance(value, ast.Dict):
                    for key_node in value.keys:
                        if key_node is None:
                            continue
                        try:
                            key = ast.literal_eval(key_node)
                        except (ValueError, TypeError):
                            continue
                        if isinstance(key, str):
                            asset_names.add(key)
                break
    except SyntaxError:
        asset_names = set()

    get_start = source.find("def do_GET")
    post_start = source.find("def do_POST")
    get_end = post_start if post_start > get_start >= 0 else len(source)
    handler_spans = {
        "GET": source[get_start:get_end] if get_start >= 0 else "",
        "POST": source[post_start:] if post_start >= 0 else "",
    }
    route_count = 0
    for method, block in handler_spans.items():
        literals = re.findall(r'(?:path|request_path)\s*==\s*["\'](/api/[^"\']+)["\']', block)
        route_count += len(literals)
        repeated = sorted(path for path, count in Counter(literals).items() if count > 1)
        for route in repeated:
            warnings.append(f"Repeated {method} literal route requires manual branch review: {route}")

    # Parse local script and stylesheet URLs declared in index.html.
    refs = re.findall(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']', html, flags=re.IGNORECASE)
    checked_assets = 0
    for ref in refs:
        parsed = urlparse(ref)
        if parsed.scheme or ref.startswith("//") or ref.startswith("data:") or ref.startswith("#"):
            continue
        path = parsed.path
        if not path or path.endswith("/"):
            continue
        rel = path.lstrip("/")
        if not (rel.endswith(".js") or rel.endswith(".css") or rel.endswith(".mjs")):
            continue
        checked_assets += 1
        local = root / "ui" / rel
        if not local.is_file():
            errors.append(f"ui/index.html references missing local asset: {path}")
            continue
        served_literal = rel in asset_names or f'"/{rel}"' in source or f"'{path}'" in source
        if not served_literal:
            errors.append(f"ui/index.html local asset is not explicitly present in Mission Control asset map: {path}")
    return {"api_routes": route_count, "assets": checked_assets}


def audit(root: Path) -> dict[str, Any]:
    root = root.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    config_dir = root / "config"
    config_files = sorted(config_dir.rglob("*.json")) if config_dir.is_dir() else []
    if not config_files:
        errors.append("No config/*.json files were found")

    parsed = 0
    loaded: dict[str, Any] = {}
    for path in config_files:
        value = _load_json(path, errors)
        if value is not None:
            parsed += 1
            loaded[path.relative_to(root).as_posix()] = value

    acceptance = loaded.get("config/master_continuation_acceptance.json")
    acceptance_summary = validate_acceptance_registry(acceptance, errors, warnings) if acceptance is not None else {
        "items": 0, "unique_ids": 0
    }
    ref_count = audit_schema_refs(root, config_files, errors)
    index_links = audit_index_links(root, errors)
    route_asset_summary = audit_routes_and_assets(root, errors, warnings)

    return {
        "schema_version": "1.0.0",
        "tool": "wi_release_contract_audit",
        "mode": "READ_ONLY",
        "summary": {
            "config_json_files": len(config_files),
            "valid_json_files": parsed,
            "schema_refs_checked": ref_count,
            "acceptance_items": acceptance_summary["items"],
            "unique_acceptance_ids": acceptance_summary["unique_ids"],
            "index_links_checked": index_links,
            **route_asset_summary,
            "errors": len(errors),
            "warnings": len(warnings),
        },
        "errors": errors,
        "warnings": warnings,
        "limitations": [
            "This is static contract validation; it does not execute application code or validate all schemas.",
            "Repeated route literals are warnings for manual branch review, not automatic deletion.",
            "A clean report does not replace unit/HTTP, browser E2E, recovery/concurrency or security testing.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    report = audit(args.root)
    print(json.dumps(report, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=True))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
