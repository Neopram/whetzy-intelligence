"""Create a consistent SQLite online backup of the WI operational database."""
from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from wi.continuity import inspect_history
from wi.ledger import EventLedger


def backup_database(source: Path, destination: Path) -> dict[str, str | int]:
    if not source.is_file():
        raise FileNotFoundError(f"WI database does not exist: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError(f"Backup destination already exists: {destination}")
    source_db = sqlite3.connect(f"file:{source.resolve().as_posix()}?mode=ro", uri=True, timeout=30)
    destination_db = sqlite3.connect(destination, timeout=30)
    try:
        source_db.backup(destination_db, pages=256, sleep=0.05)
        integrity = destination_db.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise RuntimeError(f"Backup integrity check failed: {integrity[0] if integrity else 'no result'}")
        event_count = 0
        try:
            event_count = int(destination_db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0])
        except sqlite3.Error:
            pass
        destination_db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        destination_db.close()
        source_db.close()
    try:
        os.chmod(destination, 0o600)
    except OSError:
        # Windows ACLs are inherited from the protected data directory.
        pass
    history = inspect_history(EventLedger(destination))
    if not history.chain_valid:
        raise RuntimeError(
            f"Backup ledger hash-chain verification failed at event {history.first_bad_event_id}"
        )
    return {
        "backup_path": str(destination.resolve()),
        "integrity_check": "ok",
        "ledger_chain_valid": history.chain_valid,
        "event_count": event_count,
        "size_bytes": destination.stat().st_size,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path(".wi-data"))
    parser.add_argument("--destination", type=Path)
    args = parser.parse_args()
    source = args.data_dir / "wi.sqlite3"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = args.destination or (args.data_dir / "backups" / f"wi-{stamp}.sqlite3")
    try:
        result = backup_database(source, destination)
    except Exception as exc:
        print(f"WI backup failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    for key, value in result.items():
        print(f"{key}={value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
