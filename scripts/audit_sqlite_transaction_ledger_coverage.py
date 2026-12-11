#!/usr/bin/env python3
"""Read-only static inventory of SQLite domain writes and EventLedger call sites.

This is a triage report, not a proof of transaction atomicity. It does not import
WI modules, open databases, execute code, or modify repository files.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

WRITE_SQL = re.compile(r"""^\s*(INSERT(?:\s+OR\s+\w+)?\s+INTO|REPLACE\s+INTO|UPDATE|DELETE\s+FROM)\s+(?:"([^"]+)"|'([^']+)'|\[([^\]]+)\]|([A-Za-z_][\w.]*))""", re.IGNORECASE)
BEGIN_SQL = re.compile(r"^\s*BEGIN(?:\s+IMMEDIATE|\s+EXCLUSIVE|\s+DEFERRED)?\b", re.IGNORECASE)
END_SQL = re.compile(r"^\s*(COMMIT|ROLLBACK)\b", re.IGNORECASE)


def static_sql(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        pieces = []
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                pieces.append(value.value)
            elif isinstance(value, ast.FormattedValue):
                pieces.append(" __DYNAMIC__ ")
            else:
                return None
        return "".join(pieces)
    return None


def _function_for_line(functions: list[ast.AST], line: int) -> str:
    candidates = [
        node for node in functions
        if getattr(node, "lineno", 0) <= line <= getattr(node, "end_lineno", 0)
    ]
    if not candidates:
        return "<module>"
    node = min(candidates, key=lambda item: item.end_lineno - item.lineno)
    return getattr(node, "name", "<lambda>")


def _ledger_receiver(node: ast.AST) -> bool:
    if isinstance(node, ast.Name):
        return "ledger" in node.id.lower()
    if isinstance(node, ast.Attribute):
        return node.attr.lower() in {"ledger", "event_ledger"} or _ledger_receiver(node.value)
    return False


def scan(root: Path) -> dict[str, Any]:
    root = root.resolve()
    functions: dict[tuple[str, str], dict[str, Any]] = {}
    parse_errors: list[dict[str, str]] = []
    python_files = sorted((root / "src" / "wi").glob("*.py"))
    for path in python_files:
        rel = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            parse_errors.append({"path": rel, "error": f"{type(exc).__name__}: {exc}"})
            continue
        nodes = [
            node for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
        ]
        # Retain lexical parent relationships so nested mutation callbacks can be
        # reconciled with a same-file transaction coordinator such as
        # TaskScheduler._atomic_transition. A callback is only a static candidate:
        # runtime connection identity and invocation order still require review.
        parents: dict[ast.AST, ast.AST] = {}
        for parent in ast.walk(tree):
            for child in ast.iter_child_nodes(parent):
                parents[child] = parent

        def enclosing_function(node: ast.AST) -> ast.AST | None:
            parent = parents.get(node)
            while parent is not None:
                if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                    return parent
                parent = parents.get(parent)
            return None

        callback_coordinator_candidates: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for callback in nodes:
            if not isinstance(callback, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                continue
            enclosing = enclosing_function(callback)
            if enclosing is None:
                continue
            callback_name = getattr(callback, "name", None)
            if not callback_name:
                continue
            for candidate_call in ast.walk(enclosing):
                if not isinstance(candidate_call, ast.Call):
                    continue
                target = candidate_call.func.attr if isinstance(candidate_call.func, ast.Attribute) else (
                    candidate_call.func.id if isinstance(candidate_call.func, ast.Name) else ""
                )
                for keyword in candidate_call.keywords:
                    if keyword.arg in {"mutate", "mutation"} and isinstance(keyword.value, ast.Name) and keyword.value.id == callback_name:
                        callback_coordinator_candidates[(rel, callback_name)].append({
                            "line": candidate_call.lineno,
                            "target": target,
                            "enclosing_function": getattr(enclosing, "name", "<lambda>"),
                            "callback": callback_name,
                            "callback_start": callback.lineno,
                            "callback_end": callback.end_lineno,
                        })

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            function_name = node.func.attr if isinstance(node.func, ast.Attribute) else (
                node.func.id if isinstance(node.func, ast.Name) else ""
            )
            owner = _function_for_line(nodes, node.lineno)
            key = (rel, owner)
            entry = functions.setdefault(key, {
                "path": rel, "function": owner, "writes": [],
                "ledger_calls": [], "transaction_markers": [], "helper_calls": [],
            })

            if function_name in {"execute", "executemany", "executescript"} and node.args:
                sql = static_sql(node.args[0])
                if sql:
                    write = WRITE_SQL.match(sql)
                    if write:
                        operation = write.group(1).upper()
                        table = next(value for value in write.groups()[1:] if value is not None)
                        entry["writes"].append({
                            "line": node.lineno, "method": function_name,
                            "operation": operation, "table": table,
                        })
                    if BEGIN_SQL.match(sql):
                        entry["transaction_markers"].append({"line": node.lineno, "kind": "BEGIN"})
                    end = END_SQL.match(sql)
                    if end:
                        entry["transaction_markers"].append({"line": node.lineno, "kind": end.group(1).upper()})

            if function_name in {
                "append", "append_in_transaction",
                "append_communication_event_in_transaction",
            } and isinstance(node.func, ast.Attribute):
                if _ledger_receiver(node.func.value):
                    entry["ledger_calls"].append({
                        "line": node.lineno,
                        "kind": "APPEND_IN_TRANSACTION" if "in_transaction" in function_name else "APPEND",
                    })

            if function_name and function_name not in {
                "execute", "executemany", "executescript",
                "append", "append_in_transaction",
                "append_communication_event_in_transaction",
            }:
                entry["helper_calls"].append({
                    "line": node.lineno,
                    "target": function_name,
                })

    transactional_helpers_by_file: dict[str, set[str]] = defaultdict(set)
    for item in functions.values():
        if any(call["kind"] == "APPEND_IN_TRANSACTION" for call in item["ledger_calls"]):
            transactional_helpers_by_file[item["path"]].add(item["function"])

    records = []
    for item in functions.values():
        writes = item["writes"]
        ledger_calls = item["ledger_calls"]
        has_transactional_append = any(call["kind"] == "APPEND_IN_TRANSACTION" for call in ledger_calls)
        has_plain_append = any(call["kind"] == "APPEND" for call in ledger_calls)
        transactional_helper_calls = [
            call for call in item["helper_calls"]
            if call["target"] in transactional_helpers_by_file[item["path"]]
        ]
        transactional_coordinator_calls = [
            call for call in callback_coordinator_candidates.get((item["path"], item["function"]), [])
            if call["target"] in transactional_helpers_by_file[item["path"]]
        ]
        coordinated_write_lines = {
            write["line"] for write in writes
            if any(call["callback_start"] <= write["line"] <= call["callback_end"]
                   for call in transactional_coordinator_calls)
        }
        if writes and has_plain_append and not has_transactional_append:
            classification = "REVIEW_SPLIT_TRANSACTION_RISK"
        elif writes and has_transactional_append:
            classification = "TRANSACTIONAL_LEDGER_CANDIDATE"
        elif writes and transactional_helper_calls:
            classification = "DOMAIN_WRITE_WITH_TRANSACTIONAL_HELPER_CANDIDATE"
        elif writes and transactional_coordinator_calls and len(coordinated_write_lines) == len(writes):
            classification = "DOMAIN_WRITE_WITH_TRANSACTIONAL_COORDINATOR_CANDIDATE"
        elif writes:
            classification = "DOMAIN_WRITE_WITHOUT_SAME_FUNCTION_LEDGER_CALL"
        elif ledger_calls:
            classification = "LEDGER_CALL_WITHOUT_DETECTED_DOMAIN_WRITE"
        else:
            continue
        records.append({
            **item,
            "transactional_helper_calls": transactional_helper_calls,
            "transactional_coordinator_calls": transactional_coordinator_calls,
            "classification": classification,
        })

    counts: dict[str, int] = defaultdict(int)
    for record in records:
        counts[record["classification"]] += 1
    records.sort(key=lambda item: (item["path"], item["writes"][0]["line"] if item["writes"] else item["ledger_calls"][0]["line"]))
    return {
        "schema_version": "1.0.0",
        "tool": "audit_sqlite_transaction_ledger_coverage",
        "mode": "READ_ONLY_STATIC",
        "summary": {
            "python_modules": len(python_files),
            "functions_with_sqlite_writes_or_ledger_calls": len(records),
            "sqlite_write_sites": sum(len(item["writes"]) for item in records),
            "ledger_call_sites": sum(len(item["ledger_calls"]) for item in records),
            "classification_counts": dict(sorted(counts.items())),
            "parse_errors": len(parse_errors),
        },
        "records": records,
        "parse_errors": parse_errors,
        "limitations": [
            "Static source triage only; classifications are not findings of proven defects.",
            "Same-file direct helper calls and nested mutation callbacks passed to same-file transactional coordinators are surfaced as candidates; helper identity, invocation order and connection sharing still require manual review.",
            "Dynamic SQL, indirect helpers, imported aliases, decorators and cross-file transaction coordinators may be missed.",
            "Same-function append_in_transaction is not proof that the same SQLite connection/database is used.",
            "A domain write without a ledger call may be intentionally non-audited, delegated to an outbox, or audited by a caller.",
            "Every candidate requires manual call-graph, connection-identity and failure-path review.",
            "No database, runtime, test suite, provider, worker or external service is accessed.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args(argv)
    report = scan(args.root)
    rendered = json.dumps(report, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 1 if report["parse_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
