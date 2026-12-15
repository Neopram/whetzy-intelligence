#!/usr/bin/env python3
"""Repository-wide AST inventory of services using privileged session authorities.

The report highlights transaction-binding candidates. It is intentionally advisory:
static source patterns cannot prove exploitability, runtime reachability or security.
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
AUTHORITY_NAMES = {"owner_sessions", "runtime_sessions", "session_authority",
                   "owner_authority", "reviewer_authority"}
WRITE_PREFIXES = ("INSERT ", "UPDATE ", "DELETE ", "REPLACE ")
SCHEMA_PREFIXES = ("CREATE ", "DROP ", "ALTER ", "ATTACH ", "DETACH ")
TRANSACTION_PREFIXES = ("BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT", "RELEASE")
AUTHORITY_HELPERS = {
    "_owner", "_actor", "_agent", "_reviewer", "_owner_identity",
    "_authorize", "_resolve_independent_reviewer", "resolve_reviewer",
    "_verify_owner_session_in_transaction", "_authorize_owner_read",
    "verify_reviewer", "verify_reviewer_in_transaction",
}
TRUSTED_BOOTSTRAP_METHODS = {("RuntimeOperationsSupervisor", "__init__")}


def _chain(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _chain(node.value)
        return f"{parent}.{node.attr}" if parent else node.attr
    return ""


def _literal_sql(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return " ".join(node.value.strip().upper().split())
    if isinstance(node, ast.JoinedStr):
        parts = [item.value for item in node.values if isinstance(item, ast.Constant)
                 and isinstance(item.value, str)]
        return " ".join(" ".join(parts).strip().upper().split())
    return None


def _method_authority(method: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    args = {arg.arg for arg in method.args.args + method.args.kwonlyargs}
    if args & AUTHORITY_NAMES:
        return True
    return any(
        (isinstance(node, ast.Name) and node.id in AUTHORITY_NAMES)
        or (isinstance(node, ast.Attribute) and node.attr in AUTHORITY_NAMES)
        or (isinstance(node, ast.Call) and (
            (isinstance(node.func, ast.Name) and node.func.id in AUTHORITY_HELPERS)
            or (isinstance(node.func, ast.Attribute) and node.func.attr in AUTHORITY_HELPERS)
        ))
        for node in ast.walk(method)
    )


def _method_report(path: str, class_name: str, method: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, Any]:
    calls = [node for node in ast.walk(method) if isinstance(node, ast.Call)]
    verify_calls = []
    authority_helper_calls = []
    writes = []
    schema_writes = []
    begins = []
    opens_db = []
    for call in calls:
        name = _chain(call.func)
        if name.endswith(".verify") or name == "verify":
            connection_arg = next((kw.value for kw in call.keywords if kw.arg == "_connection"), None)
            verify_calls.append({
                "line": call.lineno,
                "receiver": name,
                "connection_bound": connection_arg is not None,
                "connection_expression": _chain(connection_arg) if connection_arg else None,
            })
        helper_name = name.rsplit(".", 1)[-1]
        if helper_name in AUTHORITY_HELPERS:
            connection_arg = next((kw.value for kw in call.keywords if kw.arg == "_connection"), None)
            if connection_arg is None and helper_name in {
                "_authorize", "_verify_owner_session_in_transaction", "_authorize_owner_read"
            } and call.args:
                first_arg = call.args[0]
                if isinstance(first_arg, ast.Name) and first_arg.id in {"db", "conn", "connection"}:
                    connection_arg = first_arg
            authority_helper_calls.append({
                "line": call.lineno,
                "helper": helper_name,
                "connection_bound": connection_arg is not None,
                "connection_expression": _chain(connection_arg) if connection_arg else None,
            })
        if name.endswith((".execute", ".executemany", ".executescript")):
            sql_node = call.args[0] if call.args else None
            sql = _literal_sql(sql_node) if sql_node is not None else None
            if sql:
                first = sql.split(" ", 1)[0]
                if first in {prefix.strip() for prefix in WRITE_PREFIXES}:
                    writes.append({"line": call.lineno, "operation": first})
                if first in {prefix.strip() for prefix in SCHEMA_PREFIXES}:
                    schema_writes.append({"line": call.lineno, "operation": first})
                if sql.startswith(TRANSACTION_PREFIXES):
                    begins.append({"line": call.lineno, "operation": sql.split(" ", 1)[0]})
        if name.endswith("sqlite3.connect") or name == "connect":
            opens_db.append(call.lineno)

    checks = verify_calls + authority_helper_calls
    writes_authorized = bool(writes) and all(
        any(check["connection_bound"] and check["line"] < write["line"] for check in checks)
        for write in writes
    )
    if (class_name, method.name) in TRUSTED_BOOTSTRAP_METHODS:
        classification = "TRUSTED_BOOTSTRAP_INITIALIZATION"
    elif writes and writes_authorized:
        classification = "AUTHORITY_CHECK_CONNECTION_BOUND_BEFORE_ALL_WRITES"
    elif writes and checks:
        classification = "AUTHORITY_CHECK_NOT_CONNECTION_BOUND_BEFORE_ALL_WRITES"
    elif writes:
        classification = "SQL_WRITE_WITHOUT_DETECTED_SESSION_AUTHORITY"
    elif schema_writes:
        classification = "SCHEMA_INITIALIZATION_ONLY"
    elif verify_calls and all(item["connection_bound"] for item in verify_calls):
        classification = "SESSION_VERIFY_CALLS_CONNECTION_BOUND"
    elif verify_calls:
        classification = "SESSION_VERIFY_WITHOUT_EXPLICIT_CALLER_CONNECTION"
    elif authority_helper_calls and all(item["connection_bound"] for item in authority_helper_calls):
        classification = "AUTHORITY_HELPER_CALLS_CONNECTION_BOUND"
    elif authority_helper_calls:
        classification = "AUTHORITY_HELPER_CALL_WITHOUT_EXPLICIT_CALLER_CONNECTION"
    else:
        classification = "AUTHORITY_DEPENDENCY_NO_LOCAL_VERIFY_OR_SQL_WRITE"

    return {
        "path": path, "class": class_name, "method": method.name, "line": method.lineno,
        "classification": classification,
        "session_verifications": verify_calls,
        "authority_helper_calls": authority_helper_calls,
        "sql_writes": writes,
        "schema_writes": schema_writes,
        "transaction_statements": begins,
        "sqlite_connections_opened": opens_db,
    }



HOST_CAPABILITY_EXPORTS = {
    "sessions": "runtime_session_authority",
    "session_issuer": "runtime_session_mint_capability",
    "session_tokens": "live_agent_bearer_tokens",
    "owner_sessions": "owner_session_authority",
    "reviewer_authority": "reviewer_grant_authority",
}


def _host_capability_exports(root: Path) -> dict[str, Any]:
    path = root / "src" / "wi" / "runtime_host.py"
    if not path.is_file():
        return {"status": "BLOCKED", "exports": [],
                "error": "src/wi/runtime_host.py not found"}
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename="src/wi/runtime_host.py")
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        return {"status": "BLOCKED", "exports": [],
                "error": type(exc).__name__}
    exports = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(target, ast.Name) and target.id == "host_result"
                   for target in node.targets):
            continue
        if not isinstance(node.value, ast.Dict):
            continue
        for key in node.value.keys:
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                classification = HOST_CAPABILITY_EXPORTS.get(key.value)
                if classification:
                    exports.append({
                        "path": "src/wi/runtime_host.py",
                        "line": key.lineno,
                        "key": key.value,
                        "classification": classification,
                        "trust_boundary_review_required": True,
                    })
    return {
        "status": "INVENTORY_COMPLETE",
        "exports": sorted(exports, key=lambda item: (item["line"], item["key"])),
        "limitations": [
            "This identifies capabilities returned by the trusted RuntimeHost composition object.",
            "It does not prove that the returned object is exposed to an untrusted caller or public API.",
            "Each export requires a consumer/call-graph review before removal or replacement.",
        ],
    }

def inventory(root: Path) -> dict[str, Any]:
    source_root = root / "src" / "wi"
    records: list[dict[str, Any]] = []
    parse_errors: list[dict[str, str]] = []
    if not source_root.is_dir():
        return {"status": "BLOCKED", "records": [],
                "parse_errors": [{"path": "src/wi", "error": "source directory not found"}]}

    for path in sorted(source_root.rglob("*.py")):
        if any(part in EXCLUDED for part in path.relative_to(root).parts):
            continue
        rel = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            parse_errors.append({"path": rel, "error": type(exc).__name__})
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            for method in node.body:
                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and _method_authority(method):
                    records.append(_method_report(rel, node.name, method))

    records.sort(key=lambda row: (row["path"], row["line"], row["method"]))
    counts = Counter(row["classification"] for row in records)
    candidates = [row for row in records if row["sql_writes"] and row["classification"] in {
        "AUTHORITY_CHECK_NOT_CONNECTION_BOUND_BEFORE_ALL_WRITES",
        "SQL_WRITE_WITHOUT_DETECTED_SESSION_AUTHORITY",
    }]
    host_exports = _host_capability_exports(root)
    return {
        "status": "INVENTORY_COMPLETE" if not parse_errors else "PARTIAL",
        "scope": "src/wi/**/*.py",
        "records": records,
        "runtime_host_capability_exports": host_exports,
        "transaction_binding_candidates": candidates,
        "parse_errors": parse_errors,
        "limitations": [
            "AST inventory only; no imports, code execution, data-flow or runtime reachability analysis.",
            "Only DML writes are transaction-binding candidates; DDL schema initialization is reported separately.",
            "A read-only verify or authority-helper call may legitimately occur without a shared write transaction.",
            "Helper detection is name-based and cannot prove that the helper enforces the intended identity or database boundary.",
            "Dynamic SQL, aliases, reflection and indirect database writes may be missed.",
            "Candidate findings require manual call-graph, database-topology and threat-model review; they are not confirmed vulnerabilities.",
        ],
        "summary": {
            "authority_method_count": len(records),
            "candidate_count": len(candidates),
            "parse_error_count": len(parse_errors),
            "by_classification": dict(sorted(counts.items())),
            "runtime_host_capability_export_count": len(host_exports.get("exports", [])),
        },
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
