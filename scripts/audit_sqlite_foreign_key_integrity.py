#!/usr/bin/env python3
"""Read-only SQLite integrity and foreign-key inventory for WI database files.

The auditor never creates, migrates, repairs, checkpoints, or writes to a database.
Pass explicit database paths; each is opened with SQLite URI mode=ro.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote


def _identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _readonly_uri(path: Path) -> str:
    return "file:" + quote(path.resolve().as_posix(), safe="/:") + "?mode=ro"


def audit_database(database: str | Path) -> dict[str, Any]:
    path = Path(database)
    result: dict[str, Any] = {
        "database": str(path),
        "exists": path.is_file(),
        "read_only": True,
        "status": "ERROR",
        "foreign_key_violations": [],
        "integrity_check": [],
        "tables": [],
        "indexes": [],
        "triggers": [],
        "error": None,
    }
    if not path.is_file():
        result["error"] = "DATABASE_FILE_NOT_FOUND"
        return result

    try:
        connection = sqlite3.connect(_readonly_uri(path), uri=True, timeout=10)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA busy_timeout=10000")
            connection.execute("PRAGMA foreign_keys=ON")
            result["sqlite_version"] = sqlite3.sqlite_version
            result["journal_mode"] = connection.execute("PRAGMA journal_mode").fetchone()[0]
            result["integrity_check"] = [
                row[0] for row in connection.execute("PRAGMA integrity_check")
            ]
            result["foreign_key_violations"] = [
                {
                    "table": row[0],
                    "rowid": row[1],
                    "parent": row[2],
                    "foreign_key_id": row[3],
                }
                for row in connection.execute("PRAGMA foreign_key_check")
            ]

            objects = connection.execute(
                "SELECT type, name, tbl_name, sql FROM sqlite_master "
                "WHERE type IN ('table','index','trigger') AND name NOT LIKE 'sqlite_%' "
                "ORDER BY type, name"
            ).fetchall()
            for item in objects:
                entry = {
                    "name": item["name"],
                    "table": item["tbl_name"],
                    "sql": item["sql"],
                }
                if item["type"] == "table":
                    table = _identifier(item["name"])
                    entry["columns"] = [
                        {
                            "name": column["name"],
                            "type": column["type"],
                            "not_null": bool(column["notnull"]),
                            "primary_key_position": column["pk"],
                        }
                        for column in connection.execute(f"PRAGMA table_info({table})")
                    ]
                    entry["foreign_keys"] = [
                        {
                            "id": fk["id"],
                            "sequence": fk["seq"],
                            "parent_table": fk["table"],
                            "from_column": fk["from"],
                            "to_column": fk["to"],
                            "on_update": fk["on_update"],
                            "on_delete": fk["on_delete"],
                            "match": fk["match"],
                        }
                        for fk in connection.execute(f"PRAGMA foreign_key_list({table})")
                    ]
                    result["tables"].append(entry)
                elif item["type"] == "index":
                    result["indexes"].append(entry)
                elif item["type"] == "trigger":
                    result["triggers"].append(entry)

            healthy = (
                result["integrity_check"] == ["ok"]
                and not result["foreign_key_violations"]
            )
            result["status"] = "PASS" if healthy else "FAIL"
        finally:
            connection.close()
    except (OSError, sqlite3.Error, ValueError) as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("databases", nargs="+", help="Explicit SQLite database file paths")
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional JSON report destination; stdout is used when omitted",
    )
    args = parser.parse_args(argv)

    report = {
        "auditor": "WI_READ_ONLY_SQLITE_FOREIGN_KEY_AUDIT",
        "mode": "READ_ONLY",
        "database_count": len(args.databases),
        "results": [audit_database(path) for path in args.databases],
    }
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)

    return 0 if all(item["status"] == "PASS" for item in report["results"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
