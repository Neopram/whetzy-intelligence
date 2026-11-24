"""Run WI's zero-cost local verification suite without GitHub Actions.

Usage:
    python scripts/verify_local.py
Requires Python 3.12+ and Node.js 20+; both are free local tools.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label: str, command: list[str], *, env: dict[str, str] | None = None) -> bool:
    print(f"\\n== {label} ==")
    completed = subprocess.run(command, cwd=ROOT, env=env, check=False)
    print(f"[{'PASS' if completed.returncode == 0 else 'FAIL'}] {label}")
    return completed.returncode == 0


def main() -> int:
    failures = 0
    if not run("Compile Python source and tests",
               [sys.executable, "-m", "compileall", "-q", "src", "tests"]):
        failures += 1

    print("\\n== Validate versioned JSON configuration ==")
    try:
        files = sorted((ROOT / "config").rglob("*.json"))
        for path in files:
            json.loads(path.read_text(encoding="utf-8"))
        print(f"[PASS] Validated {len(files)} JSON files")
    except Exception as exc:
        print(f"[FAIL] JSON validation: {type(exc).__name__}: {exc}")
        failures += 1

    node = shutil.which("node")
    if node is None:
        print("[FAIL] Node.js is required for the Headquarters JavaScript syntax check")
        failures += 1
    elif not run("Headquarters JavaScript syntax", [node, "--check", "ui/app.js"]):
        failures += 1

    env = os.environ.copy()
    source_path = str(ROOT / "src")
    env["PYTHONPATH"] = source_path + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    if not run("Standard-library unit and HTTP contract tests",
               [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
               env=env):
        failures += 1

    print(f"\\nLOCAL VERIFICATION RESULT: {'PASS' if failures == 0 else 'FAIL'}")
    print("This result is local evidence only; it does not prove production deployment or live integrations.")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
