#!/usr/bin/env python3
"""Read-only AST inventory of EventLedger construction and write/verify call sites.

This report is a source inventory, not proof of authorization or runtime reachability.
It intentionally does not import WI modules or execute application code.
"""
from __future__ import annotations

import argparse
import ast
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache"}
LEDGER_METHODS = {
    "append", "append_in_transaction", "append_communication_event",
    "append_communication_event_in_transaction", "verify_chain",
    "verify_chain_in_transaction", "verify_communication_event_index",
}


def _receiver_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _receiver_name(node.value)
        return f"{parent}.{node.attr}" if parent else node.attr
    if isinstance(node, ast.Call):
        return _receiver_name(node.func)
    return ""


def inventory(root: Path) -> dict[str, Any]:
    source_root = root / "src" / "wi"
    records: list[dict[str, Any]] = []
    parse_errors: list[dict[str, Any]] = []
    if not source_root.is_dir():
        return {"status": "BLOCKED", "records": [], "parse_errors": [
            {"path": "src/wi", "error": "source directory not found"}]}

    for path in sorted(source_root.rglob("*.py")):
        if any(part in EXCLUDED for part in path.relative_to(root).parts):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            parse_errors.append({"path": path.relative_to(root).as_posix(),
                                 "error": type(exc).__name__})
            continue
        rel = path.relative_to(root).as_posix()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Name) and func.id == "EventLedger":
                records.append({"path": rel, "line": node.lineno,
                                "kind": "CONSTRUCTOR", "receiver": "EventLedger",
                                "method": "EventLedger"})
                continue
            if not isinstance(func, ast.Attribute) or func.attr not in LEDGER_METHODS:
                continue
            receiver = _receiver_name(func.value)
            if "ledger" not in receiver.lower() and receiver.lower() not in {"eventledger"}:
                continue
            kind = ("VERIFY" if func.attr.startswith("verify_")
                    else "TRANSACTIONAL_WRITE" if "in_transaction" in func.attr
                    else "COMMUNICATION_WRITE" if "communication_event" in func.attr
                    else "NON_TRANSACTIONAL_WRITE")
            records.append({"path": rel, "line": node.lineno, "kind": kind,
                            "receiver": receiver, "method": func.attr})

    records.sort(key=lambda item: (item["path"], item["line"], item["method"]))
    counts = Counter(item["kind"] for item in records)
    return {
        "status": "PASS" if not parse_errors else "PARTIAL",
        "scope": "src/wi/**/*.py",
        "records": records,
        "parse_errors": parse_errors,
        "limitations": [
            "AST call-site inventory only; no import execution or runtime reachability analysis.",
            "Aliases, dependency injection, reflective calls and dynamically selected methods may be missed.",
            "A ledger call's presence does not prove that the caller authenticated or authorized its actor.",
            "A transactional call's presence does not prove that the domain mutation shares the same SQLite transaction.",
        ],
        "summary": {"record_count": len(records), "parse_error_count": len(parse_errors),
                    "by_kind": dict(sorted(counts.items()))},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--pretty", action="store_true")
    parser.add_argument("--require-parse-clean", action="store_true")
    args = parser.parse_args()
    result = inventory(args.root)
    print(json.dumps(result, indent=2 if args.pretty else None,
                     ensure_ascii=False, sort_keys=True))
    return 1 if args.require_parse_clean and result["parse_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
