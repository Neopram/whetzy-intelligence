"""Create a consistent SQLite online backup and a verifiable local manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from wi.commercial_event_ledger import verify_commercial_projection
from wi.continuity import inspect_history
from wi.ledger import EventLedger


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def backup_database(source: Path, destination: Path) -> dict[str, str | int]:
    if not source.is_file():
        raise FileNotFoundError(f"WI database does not exist: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = destination.with_suffix(destination.suffix + ".manifest.json")
    if destination.exists():
        raise FileExistsError(f"Backup destination already exists: {destination}")
    if manifest_path.exists():
        raise FileExistsError(f"Backup manifest destination already exists: {manifest_path}")

    destination_db = None
    source_db = None
    manifest_temp = manifest_path.with_name(manifest_path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        source_db = sqlite3.connect(
            f"file:{source.resolve().as_posix()}?mode=ro", uri=True, timeout=30
        )
        destination_db = sqlite3.connect(destination, timeout=30)
        source_db.backup(destination_db, pages=256, sleep=0.05)
        integrity = destination_db.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise RuntimeError(
                f"Backup integrity check failed: {integrity[0] if integrity else 'no result'}"
            )
        foreign_key_errors = destination_db.execute("PRAGMA foreign_key_check").fetchall()
        if foreign_key_errors:
            raise RuntimeError(
                f"Backup foreign-key check failed: {len(foreign_key_errors)} violation(s)"
            )
        event_count = 0
        try:
            event_count = int(
                destination_db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0]
            )
        except sqlite3.Error:
            pass
        schema_version = int(destination_db.execute("PRAGMA user_version").fetchone()[0])
        has_projection = destination_db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' "
            "AND name='commercial_event_projection'"
        ).fetchone() is not None
        destination_db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        destination_db.close()
        destination_db = None
        source_db.close()
        source_db = None

        history = inspect_history(EventLedger(destination))
        if not history.chain_valid:
            raise RuntimeError(
                f"Backup ledger hash-chain verification failed at event {history.first_bad_event_id}"
            )

        commercial_report = None
        if has_projection:
            commercial_report = verify_commercial_projection(EventLedger(destination))
            if commercial_report["status"] != "PASS":
                raise RuntimeError(
                    "Backup commercial projection verification failed: "
                    + ",".join(error["code"] for error in commercial_report["errors"])
                )

        try:
            os.chmod(destination, 0o600)
        except OSError:
            # Windows ACLs are applied by backup_local.ps1; this is best-effort elsewhere.
            pass

        size_bytes = destination.stat().st_size
        database_sha256 = _sha256_file(destination)
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        manifest = {
            "format": "WI_SQLITE_BACKUP_MANIFEST_V1",
            "created_at": created_at,
            "backup_file": destination.name,
            "database_sha256": database_sha256,
            "size_bytes": size_bytes,
            "schema_version": schema_version,
            "integrity_check": "ok",
            "foreign_key_errors": 0,
            "ledger_chain_valid": True,
            "event_count": event_count,
            "commercial_projection": (
                {"status": "PASS", "projection_rows": commercial_report["projection_rows"],
                 "missing_projection_rows": commercial_report["missing_projection_rows"]}
                if commercial_report is not None else {"status": "NOT_PRESENT"}
            ),
            "trust_boundary": "LOCAL_SIDECAR_NOT_AN_INDEPENDENT_EXTERNAL_TRUST_ANCHOR",
        }
        encoded_manifest = json.dumps(
            manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        with manifest_temp.open("xb") as stream:
            stream.write(encoded_manifest)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.chmod(manifest_temp, 0o600)
        except OSError:
            pass
        os.replace(manifest_temp, manifest_path)
        return {
            "backup_path": str(destination.resolve()),
            "manifest_path": str(manifest_path.resolve()),
            "database_sha256": database_sha256,
            "integrity_check": "ok",
            "foreign_key_errors": 0,
            "ledger_chain_valid": history.chain_valid,
            "commercial_projection_status": (
                commercial_report["status"] if commercial_report is not None else "NOT_PRESENT"
            ),
            "event_count": event_count,
            "size_bytes": size_bytes,
        }
    except Exception:
        if destination_db is not None:
            destination_db.close()
        if source_db is not None:
            source_db.close()
        try:
            manifest_temp.unlink(missing_ok=True)
        except OSError:
            pass
        # The destination was proven absent above and is owned by this invocation.
        try:
            destination.unlink(missing_ok=True)
        except OSError:
            pass
        raise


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
