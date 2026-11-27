#!/usr/bin/env python3
"""Read-only static inventory of WI TaskScheduler call sites and task_queue writers.

This is a source inventory, not a proof of runtime reachability. It intentionally
reports heuristic receiver names and raw SQL writers separately so reviewers can
inspect dynamic dispatch, aliases and generated SQL rather than infer safety.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path
from typing import Any

SCHEDULER_METHODS = {
    "enqueue", "claim_next", "get", "submit_for_review", "review_submission",
    "complete", "fail", "heartbeat", "checkpoint", "owner_release_after_reconciliation",
}
QUEUE_WRITE = re.compile(
    r"\b(?:INSERT\s+INTO|REPLACE\s+INTO|UPDATE|DELETE\s+FROM)\s+[\x60\"']?task_queue\b",
    re.IGNORECASE | re.DOTALL,
)
EXCLUDED = {".git", ".venv", "venv", "__pycache__", "node_modules"}


def _receiver_name(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        return type(node).__name__


def _string_fragments(node: ast.AST) -> str:
    return " ".join(item.value for item in ast.walk(node)
                    if isinstance(item, ast.Constant) and isinstance(item.value, str))


class Inventory(ast.NodeVisitor):
    def __init__(self, path: str, tree: ast.AST):
        self.path = path
        self.constructor_names = {"TaskScheduler"}
        self.module_aliases: set[str] = set()
        self.sql_bindings: dict[str, str] = {}
        for item in ast.walk(tree):
            if isinstance(item, ast.ImportFrom) and item.module and item.module.endswith("scheduler"):
                for alias in item.names:
                    if alias.name == "TaskScheduler":
                        self.constructor_names.add(alias.asname or alias.name)
            elif isinstance(item, ast.Import):
                for alias in item.names:
                    if alias.name.endswith(".scheduler"):
                        self.module_aliases.add(alias.asname or alias.name.split(".")[0])
            if isinstance(item, (ast.Assign, ast.AnnAssign)) and item.value is not None:
                query = _string_fragments(item.value)
                if QUEUE_WRITE.search(query):
                    targets = item.targets if isinstance(item, ast.Assign) else [item.target]
                    for target in targets:
                        if isinstance(target, ast.Name):
                            self.sql_bindings[target.id] = query
        self.constructors: list[dict[str, Any]] = []
        self.calls: list[dict[str, Any]] = []
        self.queue_writers: list[dict[str, Any]] = []

    def visit_Call(self, node: ast.Call) -> None:
        fn = node.func
        if ((isinstance(fn, ast.Name) and fn.id in self.constructor_names)
                or (isinstance(fn, ast.Attribute) and fn.attr == "TaskScheduler"
                    and _receiver_name(fn.value) in self.module_aliases)):
            self.constructors.append({"path": self.path, "line": node.lineno,
                                      "call": _receiver_name(fn)})
        elif isinstance(fn, ast.Attribute):
            method = fn.attr
            receiver = _receiver_name(fn.value)
            if method in SCHEDULER_METHODS:
                self.calls.append({"path": self.path, "line": node.lineno,
                                   "method": method, "receiver": receiver,
                                   "receiver_mentions_scheduler": "scheduler" in receiver.lower()})
        if node.args:
            first_arg = node.args[0]
            query = (self.sql_bindings.get(first_arg.id, "") if isinstance(first_arg, ast.Name)
                     else _string_fragments(first_arg))
            match = QUEUE_WRITE.search(query)
            if match:
                self.queue_writers.append({"path": self.path, "line": node.lineno,
                                           "scope": "production_source" if self.path.startswith("src/") else "non-production",
                                           "operation": match.group(0).strip()})
        self.generic_visit(node)


def scan(root: Path) -> dict[str, Any]:
    root = root.resolve()
    source_root = root / "src"
    if not source_root.is_dir():
        raise ValueError(f"Expected a src/ directory under {root}")
    python_files = sorted(path for path in root.rglob("*.py")
                          if not any(part in EXCLUDED for part in path.relative_to(root).parts))
    modules = [path for path in python_files
               if path.relative_to(root).as_posix().startswith("src/")]
    constructors: list[dict[str, Any]] = []
    calls: list[dict[str, Any]] = []
    writers: list[dict[str, Any]] = []
    parse_errors: list[dict[str, str]] = []
    for path in python_files:
        rel = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except (UnicodeDecodeError, SyntaxError) as exc:
            parse_errors.append({"path": rel, "error": f"{type(exc).__name__}: {exc}"})
            continue
        inventory = Inventory(rel, tree)
        inventory.visit(tree)
        constructors.extend(inventory.constructors)
        calls.extend(inventory.calls)
        writers.extend(inventory.queue_writers)
    return {
        "schema_version": "1.0.0",
        "tool": "wi_scheduler_call_graph",
        "mode": "READ_ONLY_STATIC_INVENTORY",
        "root": str(root),
        "summary": {
            "python_files_scanned": len(python_files),
            "python_modules": len(modules),
            "scheduler_constructors": len(constructors),
            "scheduler_method_calls": len(calls),
            "task_queue_sql_writers": len(writers),
            "python_parse_errors": len(parse_errors),
        },
        "constructors": constructors,
        "scheduler_calls": calls,
        "task_queue_writers": writers,
        "python_parse_errors": parse_errors,
        "limitations": [
            "Static AST inventory; it does not prove runtime reachability or call ordering.",
            "Dynamic getattr, reflection, generated SQL, external plugins and non-Python writers may be missed.",
            "Method names are reported even when the receiver is not named scheduler; inspect each receiver.",
            "SQL detection handles literal first arguments and simple string-constant variables; complex query construction may be missed.",
            "Review the full source and database schema before treating this report as a complete security proof."
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    report = scan(args.root)
    rendered = json.dumps(report, ensure_ascii=False,
                          indent=2 if args.pretty else None, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 1 if report["python_parse_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
