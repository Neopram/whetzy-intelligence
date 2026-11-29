#!/usr/bin/env python3
"""Read-only, deterministic WI repository inventory.

This tool does not import WI modules, execute tests, contact services, or modify
repository files. It emits a machine-readable snapshot for later reconciliation.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

EXCLUDED_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache", ".mypy_cache"}
TEXT_SUFFIXES = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".md", ".json", ".yml", ".yaml", ".toml"}
API_LITERAL = re.compile(r"""(?:get|post|put|delete|patch|fetch)\s*\(\s*["'`](/api/[^"'`]+)["'`]""")
PY_IMPORT = re.compile(r"^(?:from\s+([\w.]+)|import\s+([\w.]+))", re.MULTILINE)
SQLITE_DDL = re.compile(r"\b(CREATE\s+TABLE|CREATE\s+(?:UNIQUE\s+)?INDEX|CREATE\s+TRIGGER|ALTER\s+TABLE|DROP\s+TABLE)\b", re.IGNORECASE)
SQLITE_PRAGMA = re.compile(r"\bPRAGMA\s+(user_version|table_info|foreign_keys|journal_mode|integrity_check)\b", re.IGNORECASE)
SQLITE_TRANSACTION = re.compile(r"\bBEGIN\s+IMMEDIATE\b|append_in_transaction", re.IGNORECASE)
SQLITE_SCHEMA_FACT_PATTERNS = {
    "table": re.compile(r'\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"?([A-Za-z_][\w]*)', re.IGNORECASE),
    "index": re.compile(r'\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?"?([A-Za-z_][\w]*)', re.IGNORECASE),
    "trigger": re.compile(r'\bCREATE\s+TRIGGER\s+(?:IF\s+NOT\s+EXISTS\s+)?"?([A-Za-z_][\w]*)', re.IGNORECASE),
    "foreign_key": re.compile(r"\bFOREIGN\s+KEY\b", re.IGNORECASE),
    "references": re.compile(r"\bREFERENCES\s+([A-Za-z_][\w]*)", re.IGNORECASE),
    "check": re.compile(r"\bCHECK\s*\(", re.IGNORECASE),
    "unique": re.compile(r"\bUNIQUE\b", re.IGNORECASE),
    "not_null": re.compile(r"\bNOT\s+NULL\b", re.IGNORECASE),
    "primary_key": re.compile(r"\bPRIMARY\s+KEY\b", re.IGNORECASE),
}



def static_sql_text(node: ast.AST, assignments: dict[str, str], depth: int = 0) -> str | None:
    """Resolve conservative, side-effect-free SQL text from literal AST expressions."""
    if depth > 12:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        value = assignments.get(node.id)
        return value if value is not None else None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = static_sql_text(node.left, assignments, depth + 1)
        right = static_sql_text(node.right, assignments, depth + 1)
        return left + right if left is not None and right is not None else None
    if isinstance(node, ast.JoinedStr):
        pieces: list[str] = []
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                pieces.append(value.value)
            elif isinstance(value, ast.FormattedValue):
                # Preserve static SQL around dynamic values without evaluating them.
                pieces.append(" ? ")
            else:
                return None
        return "".join(pieces)
    return None


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify(path: Path) -> str:
    parts = path.parts
    if parts[0] == "src":
        return "source"
    if parts[0] in {"tests", "test"} or path.name.startswith("test_"):
        return "tests"
    if parts[0] in {"docs", "documentation"} or path.suffix.lower() == ".md":
        return "documentation"
    if parts[0] in {"config", "schemas"} or path.suffix.lower() in {".json", ".toml", ".yml", ".yaml"}:
        return "configuration"
    if parts[0] in {"ui", "web", "frontend"}:
        return "interface"
    if parts[0] in {"scripts", "tools"}:
        return "tooling"
    return "other"


def scan(root: Path) -> dict[str, Any]:
    root = root.resolve()
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file() or any(part in EXCLUDED_DIRS for part in path.relative_to(root).parts):
            continue
        files.append(path)
    files.sort(key=lambda item: item.relative_to(root).as_posix())

    categories: Counter[str] = Counter()
    suffixes: Counter[str] = Counter()
    invalid_json: list[dict[str, str]] = []
    python_errors: list[dict[str, str]] = []
    python_modules: list[str] = []
    test_files: list[str] = []
    docs: list[str] = []
    api_literals: set[str] = set()
    imports: dict[str, list[str]] = {}
    file_records: list[dict[str, Any]] = []
    sqlite_connections: list[dict[str, Any]] = []
    sqlite_schema_operations: list[dict[str, Any]] = []
    sqlite_schema_facts: list[dict[str, Any]] = []
    sqlite_execution_sites: list[dict[str, Any]] = []
    sqlite_transaction_sites: list[dict[str, Any]] = []

    for path in files:
        rel = path.relative_to(root).as_posix()
        category = classify(Path(rel))
        categories[category] += 1
        suffixes[path.suffix.lower() or "[no extension]"] += 1
        record: dict[str, Any] = {"path": rel, "category": category, "bytes": path.stat().st_size}
        if path.suffix.lower() == ".py":
            if rel.startswith("src/"):
                python_modules.append(rel)
            if category == "tests":
                test_files.append(rel)
            try:
                source = path.read_text(encoding="utf-8")
                parsed_tree = ast.parse(source, filename=rel)
                imports[rel] = sorted(set(a or b for a, b in PY_IMPORT.findall(source) if a or b))
                sqlite_module_aliases = set()
                sqlite_connect_aliases = set()
                for import_node in ast.walk(parsed_tree):
                    if isinstance(import_node, ast.Import):
                        for imported in import_node.names:
                            if imported.name in {"sqlite3", "sqlite"}:
                                sqlite_module_aliases.add(imported.asname or imported.name)
                    elif isinstance(import_node, ast.ImportFrom) and import_node.module in {"sqlite3", "sqlite"}:
                        for imported in import_node.names:
                            if imported.name == "connect":
                                sqlite_connect_aliases.add(imported.asname or imported.name)
                static_assignments: dict[str, str] = {}
                for assignment in ast.walk(parsed_tree):
                    if isinstance(assignment, (ast.Assign, ast.AnnAssign)):
                        value_node = assignment.value
                        targets = assignment.targets if isinstance(assignment, ast.Assign) else [assignment.target]
                        resolved = static_sql_text(value_node, static_assignments) if value_node is not None else None
                        if resolved is not None:
                            for target in targets:
                                if isinstance(target, ast.Name):
                                    static_assignments[target.id] = resolved
                for node in ast.walk(parsed_tree):
                    if isinstance(node, ast.Call):
                        function_name = node.func.attr if isinstance(node.func, ast.Attribute) else (
                            node.func.id if isinstance(node.func, ast.Name) else "")
                        if function_name in {"execute", "executemany", "executescript"} and node.args:
                            sql_text = static_sql_text(node.args[0], static_assignments)
                            if sql_text is not None:
                                ddl_matches = [re.sub(r"\s+", " ", match.group(1).upper())
                                    for match in SQLITE_DDL.finditer(sql_text)]
                                if ddl_matches:
                                    facts = []
                                    for fact_name, pattern in SQLITE_SCHEMA_FACT_PATTERNS.items():
                                        for match in pattern.finditer(sql_text):
                                            facts.append({"kind": fact_name, "name": match.group(1) if match.lastindex else None})
                                    sqlite_execution_sites.append({"path": rel, "line": node.lineno,
                                        "method": function_name, "ddl_operations": ddl_matches, "facts": facts})
                    if isinstance(node, ast.Call):
                        function = node.func
                        module_connect = (isinstance(function, ast.Attribute)
                            and function.attr == "connect"
                            and isinstance(function.value, ast.Name)
                            and function.value.id in sqlite_module_aliases)
                        imported_connect = isinstance(function, ast.Name) and function.id in sqlite_connect_aliases
                        if module_connect or imported_connect:
                            expression = ast.unparse(node.args[0]) if node.args else "[missing database argument]"
                            literal = node.args[0].value if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str) else None
                            sqlite_connections.append({"path": rel, "line": node.lineno,
                                "expression": expression, "literal_database": literal,
                                "binding": "module_alias" if module_connect else "imported_connect"})
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        for match in SQLITE_DDL.finditer(node.value):
                            sqlite_schema_operations.append({"path": rel, "line": getattr(node, "lineno", 1), "operation": re.sub(r"\s+", " ", match.group(1).upper())})
                        for match in SQLITE_PRAGMA.finditer(node.value):
                            sqlite_schema_operations.append({"path": rel, "line": getattr(node, "lineno", 1), "operation": "PRAGMA " + match.group(1).upper()})
                        facts = []
                        for fact_name, pattern in SQLITE_SCHEMA_FACT_PATTERNS.items():
                            for match in pattern.finditer(node.value):
                                facts.append({"kind": fact_name, "name": match.group(1) if match.lastindex else None})
                        if facts:
                            sqlite_schema_facts.append({"path": rel, "line": getattr(node, "lineno", 1), "facts": facts})
                for line_number, line in enumerate(source.splitlines(), start=1):
                    if SQLITE_TRANSACTION.search(line):
                        sqlite_transaction_sites.append({"path": rel, "line": line_number, "kind": line.strip()[:160]})
            except (UnicodeDecodeError, SyntaxError) as exc:
                message = f"{type(exc).__name__}: {exc}"
                record["python_parse_error"] = message
                python_errors.append({"path": rel, "error": message})
        elif path.suffix.lower() == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                invalid_json.append({"path": rel, "error": f"{type(exc).__name__}: {exc}"})
        elif path.suffix.lower() in {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"}:
            try:
                api_literals.update(API_LITERAL.findall(path.read_text(encoding="utf-8")))
            except UnicodeDecodeError:
                record["text_decode_error"] = True
        elif category == "documentation":
            docs.append(rel)
        if path.suffix.lower() in TEXT_SUFFIXES:
            record["sha256"] = sha256(path)
        file_records.append(record)

    source_stems = {Path(p).stem for p in python_modules}
    paired_tests = sorted(stem for stem in source_stems if f"test_{stem}" in {Path(p).stem for p in test_files})
    unpaired_modules = sorted(source_stems - set(paired_tests))

    return {
        "schema_version": "1.0.0",
        "tool": "wi_engineering_audit",
        "mode": "READ_ONLY",
        "root": str(root),
        "summary": {
            "files": len(files),
            "categories": dict(sorted(categories.items())),
            "suffixes": dict(sorted(suffixes.items())),
            "python_modules": len(python_modules),
            "python_test_files": len(test_files),
            "documentation_files": len(docs),
            "paired_module_test_stems": len(paired_tests),
            "unpaired_module_stems": len(unpaired_modules),
            "invalid_json_files": len(invalid_json),
            "python_syntax_errors": len(python_errors),
            "sqlite_connection_sites": len(sqlite_connections),
            "sqlite_schema_operations": len(sqlite_schema_operations),
            "sqlite_schema_fact_blocks": len(sqlite_schema_facts),
            "sqlite_ddl_execution_sites": len(sqlite_execution_sites),
            "sqlite_transaction_sites": len(sqlite_transaction_sites),
        },
        "python_modules": python_modules,
        "test_files": test_files,
        "paired_module_test_stems": paired_tests,
        "unpaired_module_stems": unpaired_modules,
        "invalid_json": invalid_json,
        "python_syntax_errors": python_errors,
        "ui_api_literals": sorted(api_literals),
        "imports": imports,
        "sqlite_inventory": {"connections": sqlite_connections, "schema_operations": sqlite_schema_operations, "schema_facts": sqlite_schema_facts, "ddl_execution_sites": sqlite_execution_sites, "transaction_sites": sqlite_transaction_sites, "limitations": ["Static AST discovery only; dynamically constructed SQL and indirect connection factories may be missed.", "Connection expressions are not proof of the effective on-disk database path.", "DDL discovery does not establish historical schema compatibility or migration correctness.", "Every discovered database path and schema operation requires human review against runtime wiring and supported data snapshots."]},
        "files": file_records,
        "limitations": [
            "Filesystem inventory is not proof that code is reachable or operational.",
            "A filename match is only a heuristic for test pairing.",
            "API literals are extracted statically and are not route-contract verification.",
            "Tests are not executed by this inventory command.",
            "No secrets, environment values, or file contents are emitted."
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    report = scan(args.root)
    rendered = json.dumps(report, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 1 if report["invalid_json"] or report["python_syntax_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
