"""Shared transaction-bound Owner/Runtime authority attachment for AQIL compartments."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

OWNER_AUTHORITY_TABLES = frozenset({"owner_sessions", "owner_session_key_states"})
RUNTIME_AUTHORITY_TABLES = frozenset({
    "runtime_sessions", "runtime_agent_revocations", "runtime_signing_key_state",
})


def canonical_authority_database(*authorities: Any, fallback: str | Path) -> str:
    """Resolve the single canonical operational DB used by the supplied authorities."""
    paths = {
        str(Path(value).resolve())
        for authority in authorities
        if authority is not None
        for value in (getattr(authority, "database", None),)
        if isinstance(value, (str, Path)) and str(value).strip()
    }
    if len(paths) > 1:
        raise ValueError("AQIL Owner and Runtime authorities must share one canonical WI_OPERATING database")
    return next(iter(paths), str(Path(fallback).resolve()))


def connect_aqil_authorized(
    database: str | Path,
    *,
    owner_sessions: Any,
    runtime_sessions: Any = None,
    write: bool,
) -> sqlite3.Connection:
    """Open AQIL data plus WI_OPERATING authority in one SQLite transaction.

    The domain database remains the main database. When authorities live in the
    separate operational database, it is attached read/write for transaction
    locking but all Owner/Runtime tables remain in that attached authority schema.
    """
    domain_path = Path(database).resolve()
    authority_path = Path(canonical_authority_database(
        owner_sessions, runtime_sessions, fallback=domain_path
    )).resolve()
    db = sqlite3.connect(str(domain_path), timeout=10)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        required = set(OWNER_AUTHORITY_TABLES)
        if runtime_sessions is not None:
            required.update(RUNTIME_AUTHORITY_TABLES)
        if authority_path != domain_path:
            if not authority_path.is_file():
                raise RuntimeError("Canonical WI_OPERATING authority database is unavailable")
            db.execute("ATTACH DATABASE ? AS wi_operating_auth", (str(authority_path),))
            catalog_type_filter = "type IN ('table','view')"
            shadow = db.execute(
                "SELECT name FROM main.sqlite_master WHERE " + catalog_type_filter + " "
                "AND name IN (" + ",".join("?" for _ in required) + ")",
                tuple(sorted(required)),
            ).fetchall()
            if shadow:
                raise RuntimeError("AQIL compartment cannot shadow WI_OPERATING authority tables")
            attached_catalog = "wi_operating_auth.sqlite_master"
            attached = {
                row[0] for row in db.execute(
                    "SELECT name FROM " + attached_catalog + " WHERE type='table'"
                ).fetchall()
            }
            if not required.issubset(attached):
                raise RuntimeError("Canonical WI_OPERATING Owner/Runtime authority schema is incomplete")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        return db
    except Exception:
        db.close()
        raise
