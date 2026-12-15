#!/usr/bin/env python3
"""Read-only static inventory of WI data-estate and process writer candidates.

The scanner parses tracked source/script files only. It never imports WI modules,
opens a database, starts a process, touches a data root, or executes discovered code.
Every result is a candidate for manual call-graph and runtime-topology review.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache"}
SQL_WRITE = re.compile(
    r"\b(?:INSERT(?:\s+OR\s+\w+)?\s+INTO|REPLACE\s+INTO|UPDATE|DELETE\s+FROM)\b",
    re.IGNORECASE,
)
SQL_IDENTIFIER = (
    r'(?:"[^"]+"|`[^`]+`|\[[^\]]+\]|[A-Za-z_][A-Za-z0-9_$]*)'
    r'(?:\s*\.\s*(?:"[^"]+"|`[^`]+`|\[[^\]]+\]|[A-Za-z_][A-Za-z0-9_$]*))?'
)
SQL_DDL_STATEMENT = re.compile(
    r"\b(?P<operation>CREATE|ALTER|DROP)\s+"
    r"(?:(?P<temporary>TEMP(?:ORARY)?|VIRTUAL)\s+)?"
    r"(?P<unique>UNIQUE\s+)?"
    r"(?P<object_type>TABLE|INDEX|TRIGGER|VIEW)\s+"
    r"(?:(?:IF\s+(?:NOT\s+)?EXISTS)\s+)?"
    r"(?P<object_name>" + SQL_IDENTIFIER + r")",
    re.IGNORECASE,
)
SQL_TRIGGER_OR_INDEX_TARGET = re.compile(
    r"\bON\s+(?P<target>" + SQL_IDENTIFIER + r")",
    re.IGNORECASE,
)
SQL_USER_VERSION = re.compile(
    r"\bPRAGMA\s+(?:[A-Za-z_][A-Za-z0-9_$]*\s*\.\s*)?"
    r"user_version\b(?P<assignment>\s*=\s*(?P<value>[^;\s]+))?",
    re.IGNORECASE,
)
SQL_ATTACH = re.compile(r"\b(?:ATTACH|DETACH)\s+(?:DATABASE\b)?", re.IGNORECASE)
SQL_TX = re.compile(r"^\s*(BEGIN(?:\s+(?:IMMEDIATE|EXCLUSIVE|DEFERRED))?|COMMIT|ROLLBACK)\b", re.IGNORECASE)
PS_ENTRYPOINT = re.compile(
    r"(\b(?:Register-ScheduledTask|Start-ScheduledTask|Unregister-ScheduledTask|"
    r"New-ScheduledTaskAction|Start-Process|Start-Service|Restart-Service|Stop-Service|"
    r"Register-ObjectEvent|Start-Job|Start-ThreadJob|Invoke-Command|schtasks(?:\.exe)?|"
    r"docker\s+(?:run|compose)|python(?:\.exe)?\s+-m)\b|"
    r"&\s+\$[A-Za-z_][A-Za-z0-9_]*|&\s+py\s+-3(?:\.\d+)?)",
    re.IGNORECASE,
)

FILE_METHODS = {"write_text", "write_bytes", "unlink", "rmdir", "mkdir", "replace", "rename"}
SUBPROCESS_METHODS = {"run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"}
THREAD_CONSTRUCTORS = {"Thread", "Process", "ThreadPoolExecutor", "ProcessPoolExecutor", "Timer", "ThreadingHTTPServer"}
THREAD_RECEIVER_HINTS = ("thread", "process", "executor", "pool", "worker", "supervisor", "poller", "watchdog")


def dotted(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = dotted(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    if isinstance(node, ast.Call):
        return dotted(node.func)
    if isinstance(node, ast.Subscript):
        return f"{dotted(node.value)}[... ]"
    return ""


def string_value(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                parts.append(value.value)
            elif isinstance(value, ast.FormattedValue):
                parts.append(" __DYNAMIC__ ")
            else:
                return None
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = string_value(node.left), string_value(node.right)
        if left is not None and right is not None:
            return left + right
    return None


def normalize_sql_identifier(value: str | None) -> str | None:
    if value is None:
        return None
    parts: list[str] = []
    for part in value.split("."):
        token = part.strip()
        if len(token) >= 2 and token[0] == '"' and token[-1] == '"':
            token = token[1:-1].replace('""', '"')
        elif len(token) >= 2 and token[0] == "`" and token[-1] == "`":
            token = token[1:-1]
        elif len(token) >= 2 and token[0] == "[" and token[-1] == "]":
            token = token[1:-1]
        parts.append(token)
    return ".".join(parts)


def enclosing_scope(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> str:
    names: list[str] = []
    current = parents.get(node)
    while current is not None:
        if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(current.name)
        current = parents.get(current)
    return ".".join(reversed(names)) or "<module>"


def scan_python(path: Path, root: Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    rel = path.relative_to(root).as_posix()
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=rel)
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        return [], [{"path": rel, "error": f"{type(exc).__name__}: {exc}"}]

    aliases: set[str] = {"sqlite3"}
    connect_aliases: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                if item.name == "sqlite3":
                    aliases.add(item.asname or "sqlite3")
        elif isinstance(node, ast.ImportFrom) and node.module == "sqlite3":
            for item in node.names:
                if item.name == "connect":
                    connect_aliases.add(item.asname or item.name)

    parents: dict[ast.AST, ast.AST] = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent

    records: list[dict[str, Any]] = []

    def add(
        node: ast.AST,
        kind: str,
        expression: str,
        detail: str = "",
        *,
        line: int | None = None,
        **metadata: Any,
    ) -> None:
        record = {
            "path": rel,
            "line": line if line is not None else getattr(node, "lineno", 1),
            "scope": enclosing_scope(node, parents),
            "kind": kind,
            "expression": expression,
            "detail": detail,
            "review_status": "STATIC_CANDIDATE_REQUIRES_MANUAL_REVIEW",
        }
        record.update(metadata)
        records.append(record)


    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = dotted(node.func)
        short = fn.rsplit(".", 1)[-1]
        receiver = fn.rsplit(".", 1)[0] if "." in fn else ""

        if (fn in {f"{alias}.connect" for alias in aliases}
                or (isinstance(node.func, ast.Name) and node.func.id in connect_aliases)):
            add(node, "SQLITE_CONNECTION", fn, "Connection construction; target path and mode require resolution.")

        if short in {"execute", "executemany", "executescript"} and node.args:
            sql = string_value(node.args[0])
            if sql:
                if SQL_WRITE.search(sql):
                    add(node, "SQLITE_DOMAIN_WRITE_SQL", fn, SQL_WRITE.search(sql).group(0).upper())
                sql_node = node.args[0]
                sql_base_line = getattr(sql_node, "lineno", getattr(node, "lineno", 1))
                for statement_index, ddl in enumerate(SQL_DDL_STATEMENT.finditer(sql), start=1):
                    raw_object = ddl.group("object_name")
                    object_type = ddl.group("object_type").upper()
                    target_match = (
                        SQL_TRIGGER_OR_INDEX_TARGET.search(sql, ddl.end())
                        if object_type in {"TRIGGER", "INDEX"}
                        else None
                    )
                    raw_target = target_match.group("target") if target_match else None
                    dynamic_object = "__DYNAMIC__" in raw_object or (
                        raw_target is not None and "__DYNAMIC__" in raw_target
                    )
                    operation = ddl.group("operation").upper()
                    object_name = normalize_sql_identifier(raw_object)
                    target_table = normalize_sql_identifier(raw_target)
                    add(
                        node,
                        "SQLITE_SCHEMA_DDL",
                        fn,
                        f"{operation} {object_type} {raw_object}",
                        line=sql_base_line + sql.count("\n", 0, ddl.start()),
                        operation=operation,
                        object_type=object_type,
                        object_name=object_name,
                        object_name_raw=raw_object,
                        target_table=target_table,
                        target_table_raw=raw_target,
                        statement_index=statement_index,
                        sql_header=ddl.group(0),
                        dynamic_sql_fragments="__DYNAMIC__" in sql,
                        dynamic_object_identifier=dynamic_object,
                        ddl_candidate_status=(
                            "DYNAMIC_OBJECT_IDENTIFIER_UNRESOLVED"
                            if dynamic_object else "STATIC_OBJECT_IDENTIFIER_CANDIDATE"
                        ),
                    )

                for pragma in SQL_USER_VERSION.finditer(sql):
                    assignment = pragma.group("assignment")
                    if assignment is not None:
                        value = pragma.group("value")
                        add(
                            node,
                            "SQLITE_SCHEMA_VERSION_WRITE",
                            fn,
                            f"PRAGMA user_version = {value or '<unresolved>'}",
                            line=sql_base_line + sql.count("\n", 0, pragma.start()),
                            pragma="user_version",
                            pragma_value=value,
                            dynamic_value=bool(value and "__DYNAMIC__" in value),
                        )
                if SQL_ATTACH.search(sql):
                    add(node, "SQLITE_ATTACH_DETACH", fn, SQL_ATTACH.search(sql).group(0).upper())
                tx = SQL_TX.search(sql)
                if tx:
                    add(node, "SQLITE_TRANSACTION_BOUNDARY", fn, tx.group(1).upper())

        if short in FILE_METHODS:
            add(node, "FILESYSTEM_MUTATION", fn, short)
        elif short == "open" and node.args:
            mode = string_value(node.args[1]) if len(node.args) > 1 else None
            if mode and any(flag in mode for flag in "wax+"):
                add(node, "FILESYSTEM_MUTATION", fn, f"open mode={mode}")
        elif fn in {"os.replace", "os.rename", "os.remove", "os.unlink", "os.mkdir", "os.makedirs"}:
            add(node, "FILESYSTEM_MUTATION", fn, short)
        elif fn in {"shutil.move", "shutil.rmtree", "shutil.copy", "shutil.copy2", "shutil.copytree"}:
            add(node, "FILESYSTEM_MUTATION", fn, short)
        elif fn in {"tempfile.NamedTemporaryFile", "tempfile.mkstemp", "tempfile.TemporaryDirectory"}:
            add(node, "FILESYSTEM_TEMPORARY_ARTIFACT", fn, short)

        if (receiver == "subprocess" and short in SUBPROCESS_METHODS
                or fn in {"os.system", "os.popen"}
                or fn.startswith("os.spawn")
                or fn in {"asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell"}):
            add(node, "SUBPROCESS_OR_COMMAND_EXECUTION", fn, short)

        if short in THREAD_CONSTRUCTORS:
            add(node, "THREAD_OR_PROCESS_CONSTRUCTION", fn, short)
        elif short in {"start", "submit", "serve_forever", "run_forever"}:
            recv_lower = receiver.lower()
            if any(hint in recv_lower for hint in THREAD_RECEIVER_HINTS) or short in {"serve_forever", "run_forever"}:
                add(node, "THREAD_PROCESS_OR_LOOP_START", fn, short)

        if isinstance(node.func, ast.Attribute) and "connect" in node.func.attr.lower() and "aqil" in fn.lower():
            add(node, "CROSS_STORE_CONNECTION_CANDIDATE", fn, "AQIL connection helper; inspect ATTACH authority DB and transaction scope.")

    return records, []


def scan_powershell(path: Path, root: Path) -> list[dict[str, Any]]:
    rel = path.relative_to(root).as_posix()
    records: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return records
    for number, line in enumerate(lines, start=1):
        for match in PS_ENTRYPOINT.finditer(line):
            records.append({
                "path": rel,
                "line": number,
                "scope": "<powershell-script>",
                "kind": "POWERSHELL_PROCESS_OR_SCHEDULED_TASK_ENTRYPOINT",
                "expression": match.group(1),
                "detail": line.strip()[:240],
                "review_status": "STATIC_CANDIDATE_REQUIRES_HOST_RECONCILIATION",
            })
    return records


def inventory(root: Path) -> dict[str, Any]:
    root = root.resolve()
    files = sorted(
        path for base in (root / "src", root / "scripts")
        if base.is_dir()
        for path in base.rglob("*")
        if path.is_file()
        and not any(part in EXCLUDED for part in path.relative_to(root).parts)
        and path.suffix.lower() in {".py", ".ps1", ".psm1"}
    )
    python_files = [path for path in files if path.suffix.lower() == ".py"]
    powershell_files = [path for path in files if path.suffix.lower() in {".ps1", ".psm1"}]
    records: list[dict[str, Any]] = []
    parse_errors: list[dict[str, str]] = []
    parsed = 0
    for path in python_files:
        found, errors = scan_python(path, root)
        records.extend(found)
        parse_errors.extend(errors)
        if not errors:
            parsed += 1
    for path in powershell_files:
        records.extend(scan_powershell(path, root))

    records.sort(key=lambda item: (item["path"], item["line"], item["kind"], item["expression"]))
    counts = Counter(item["kind"] for item in records)
    files_by_kind: dict[str, set[str]] = defaultdict(set)
    for item in records:
        files_by_kind[item["kind"]].add(item["path"])
    return {
        "schema_version": "1.0.0",
        "inventory_id": "WI_DATA_ESTATE_WRITER_CANDIDATES",
        "mode": "READ_ONLY_STATIC_AST_AND_POWERSHELL_TOKEN_SCAN",
        "scope": "src/ and scripts/ Python and PowerShell files",
        "summary": {
            "files_discovered": len(files),
            "python_files_discovered": len(python_files),
            "python_files_parsed": parsed,
            "powershell_files_scanned": len(powershell_files),
            "parse_errors": len(parse_errors),
            "candidate_records": len(records),
            "candidate_counts_by_kind": dict(sorted(counts.items())),
            "files_with_candidates_by_kind": {
                key: len(value) for key, value in sorted(files_by_kind.items())
            },
        },
        "records": records,
        "parse_errors": parse_errors,
        "limitations": [
            "DDL extraction is regex-based over literal/partially interpolated SQL; it emits every matched header but does not parse a complete SQL grammar or prove statement validity.",
            "Dynamic identifiers, SQL assembled outside recognized literal forms, schema provisioned outside src/ and scripts/, and pre-existing database objects may be missed.",
            "CREATE INDEX and CREATE TRIGGER target-table extraction is a first ON-clause candidate; manually verify the full statement before relying on it.",
            "Static candidate discovery only; no imports, WI modules, databases, files outside the repository, services or processes are executed or opened.",
            "Dynamic SQL, dynamically selected paths, aliases, reflection, indirect helpers and generated commands may be missed.",
            "A filesystem callsite is not proof that its target is a WI artifact root; resolve the path expression and caller.",
            "A SQLite connection candidate does not prove a write; inspect SQL, mode, attached databases and call graph.",
            "PowerShell matches are token-level entrypoint candidates, not proof that a scheduled task or process is installed or running on the Owner host.",
            "Every result requires manual classification, transaction/connection identity analysis and reconciliation with deployed host topology.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--pretty", action="store_true")
    parser.add_argument("--require-parse-clean", action="store_true")
    args = parser.parse_args()
    report = inventory(args.root)
    rendered = json.dumps(report, ensure_ascii=False, sort_keys=True,
                          indent=2 if args.pretty else None)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 1 if args.require_parse_clean and report["parse_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
