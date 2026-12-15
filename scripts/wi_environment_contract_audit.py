#!/usr/bin/env python3
"""Inventory environment-variable declarations and literal source references.

This read-only audit never reads .env, process environments or secret values. It scans
tracked-like text files and reports declaration/reference drift with line locations.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache"}
SUFFIXES = {".py", ".ps1", ".psm1", ".sh", ".yml", ".yaml", ".toml", ".json", ".md", ".example"}
NAME = r"WI_[A-Z][A-Z0-9_]*"
DECLARATION = re.compile(rf"^\s*({NAME})\s*=", re.MULTILINE)
REFERENCE_PATTERNS = (
    re.compile(rf"os\.getenv\(\s*['\"]({NAME})['\"]"),
    re.compile(rf"os\.environ\.get\(\s*['\"]({NAME})['\"]"),
    re.compile(rf"os\.environ\[\s*['\"]({NAME})['\"]\s*\]"),
    re.compile(rf"\$env:({NAME})"),
    re.compile(rf"Env:({NAME})"),
)
SENSITIVE = re.compile(r"(?:SECRET|TOKEN|KEY|PASSWORD|CREDENTIAL|PRIVATE)", re.IGNORECASE)


def _files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file() or any(part in EXCLUDED for part in path.relative_to(root).parts):
            continue
        if path.suffix.lower() in SUFFIXES or path.name == ".env.example":
            yield path


def audit(root: Path) -> dict[str, Any]:
    example = root / ".env.example"
    declared: set[str] = set()
    if example.is_file():
        declared.update(DECLARATION.findall(example.read_text(encoding="utf-8")))
    locations: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for path in _files(root):
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        rel = path.relative_to(root).as_posix()
        for line_number, line in enumerate(content.splitlines(), start=1):
            for pattern in REFERENCE_PATTERNS:
                for match in pattern.finditer(line):
                    locations[match.group(1)].append({"path": rel, "line": line_number})
    referenced = set(locations)
    missing = sorted(referenced - declared)
    unused = sorted(declared - referenced)
    all_names = sorted(declared | referenced)
    return {
        "status": "PARTIAL" if missing or unused else "PASS",
        "source_policy": "Only literal variable names are inventoried; dynamic key construction is not inferred.",
        "secret_policy": "Variable names only; no environment files or values are read.",
        "declared_names": sorted(declared),
        "referenced_names": sorted(referenced),
        "undeclared_references": missing,
        "declared_but_unreferenced": unused,
        "sensitive_names": [name for name in all_names if SENSITIVE.search(name)],
        "reference_locations": {name: locations[name] for name in sorted(locations)},
        "summary": {
            "declared_count": len(declared),
            "referenced_count": len(referenced),
            "undeclared_count": len(missing),
            "unreferenced_count": len(unused),
            "sensitive_name_count": sum(1 for name in all_names if SENSITIVE.search(name)),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--require-declared", action="store_true")
    parser.add_argument("--require-all-referenced", action="store_true")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    result = audit(args.root)
    print(json.dumps(result, indent=2 if args.pretty else None,
                     ensure_ascii=False, sort_keys=True))
    failed = bool(args.require_declared and result["undeclared_references"])
    failed = failed or bool(args.require_all_referenced and result["declared_but_unreferenced"])
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
