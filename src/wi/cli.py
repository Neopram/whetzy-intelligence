"""Minimal local CLI for initializing and verifying WI state."""
from __future__ import annotations
import argparse
from pathlib import Path
from .ledger import EventLedger
from .continuity import inspect_history


def main() -> int:
    parser=argparse.ArgumentParser(prog="wi",description="Whetzy Intelligence local core")
    parser.add_argument("--data-dir",default=".wi-data",help="Directory for local SQLite state")
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("init",help="Initialize empty local ledger")
    sub.add_parser("verify-history",help="Verify historical event hash chain")
    args=parser.parse_args()
    root=Path(args.data_dir); root.mkdir(parents=True,exist_ok=True)
    ledger=EventLedger(root/"wi.sqlite3")
    if args.command=="init":
        print(f"WI store initialized: {root.resolve()}")
        return 0
    report=inspect_history(ledger)
    print(f"chain_valid={report.chain_valid}")
    print(f"event_count={report.event_count}")
    print(f"runtime_versions={','.join(report.runtime_versions)}")
    if not report.chain_valid:
        print(f"first_bad_event_id={report.first_bad_event_id}")
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
