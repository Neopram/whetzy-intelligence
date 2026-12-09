#!/usr/bin/env python3
"""Inventory EventLedger append callsites and their actor metadata.

Static AST discovery only. This report does not prove which callsites are reachable,
whether an identity expression is trustworthy, or whether the append shares a transaction
with its projection. Every candidate requires source-level manual classification.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any


def _dotted_name(node: ast.AST) -> str:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    try:
        return ast.unparse(node)
    except Exception:
        return type(node).__name__


class LedgerAppendVisitor(ast.NodeVisitor):
    def __init__(self, path: Path, root: Path):
        self.path = path.relative_to(root).as_posix()
        self.scope: list[str] = []
        self.calls: list[dict[str, Any]] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Attribute):
            method = func.attr
            receiver = _dotted_name(func.value)
            receiver_parts = receiver.replace(" ", "").split(".")
            is_ledger_receiver = any("ledger" in part.lower() for part in receiver_parts) or receiver.endswith("EventLedger")
            if method in {"append_in_transaction", "append_communication_event_in_transaction"} or (
                method == "append" and is_ledger_receiver
            ):
                keywords = {item.arg: _dotted_name(item.value)
                            for item in node.keywords if item.arg is not None}
                envelope_arg = (
                    _dotted_name(node.args[1])
                    if method == "append_communication_event_in_transaction" and len(node.args) > 1
                    else None
                )
                def metadata(name: str) -> str:
                    return keywords.get(name, f"{envelope_arg}.{name}" if envelope_arg else "MISSING")
                self.calls.append({
                    "file": self.path,
                    "line": node.lineno,
                    "scope": ".".join(self.scope),
                    "method": method,
                    "receiver": receiver,
                    "actor_id": metadata("actor_id"),
                    "actor_version": metadata("actor_version"),
                    "domain": metadata("domain"),
                    "event_type": metadata("event_type"),
                    "aggregate_id": metadata("aggregate_id"),
                    "envelope_argument": envelope_arg or "NONE",
                    "classification": "REQUIRES_MANUAL_PRINCIPAL_AND_TRANSACTION_REVIEW",
                })
        self.generic_visit(node)


def build_inventory(root: Path) -> dict[str, Any]:
    root = root.resolve()
    source_roots = [root / "src", root / "scripts"]
    files: list[Path] = []
    files_by_root: dict[str, int] = {}
    for source_root in source_roots:
        discovered = sorted(source_root.rglob("*.py")) if source_root.exists() else []
        files_by_root[source_root.name] = len(discovered)
        files.extend(discovered)
    calls: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    parsed = 0
    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (OSError, UnicodeError, SyntaxError) as exc:
            errors.append({
                "file": path.relative_to(root).as_posix(),
                "error": f"{type(exc).__name__}: {exc}",
            })
            continue
        parsed += 1
        visitor = LedgerAppendVisitor(path, root)
        visitor.visit(tree)
        calls.extend(visitor.calls)
    return {
        "schema_version": 1,
        "scope": "src/ and scripts/ Python AST candidates for EventLedger append calls",
        "files_discovered": len(files),
        "files_by_root": files_by_root,
        "files_parsed": parsed,
        "parse_errors": errors,
        "append_candidates": calls,
        "limitations": [
            "Static candidate inventory only; no runtime reachability proof.",
            "Actor expressions are recorded as source text, not authenticated identities.",
            "Transaction sharing and EventLedger implementation semantics require manual review.",
            "Dynamic dispatch, reflection, aliases and calls outside src/ are not fully resolved.",
            "Missing candidates do not prove absence of ledger writes.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, help="Optional JSON output path; stdout otherwise.")
    args = parser.parse_args()
    report = build_inventory(args.root)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 1 if report["parse_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
