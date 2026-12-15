#!/usr/bin/env python3
"""One zero-cost WI verifier shared by Windows, local Python and GitHub Actions.

Core checks use only the Python standard library and an installed Node.js.
Browser E2E is run only when a Playwright package, config and test directory exist;
the verifier never downloads dependencies or browsers automatically.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if __package__:
    from scripts.check_final_verification_gate import evaluate_final_gate, load_gate
else:
    from check_final_verification_gate import evaluate_final_gate, load_gate

ROOT = Path(__file__).resolve().parents[1]
REPORT_DEFAULT = ROOT / ".wi-verification" / "latest.json"
FINAL_GATE_PATH = ROOT / "config" / "wi_final_verification_gate.json"


def _run(command: list[str], *, env: dict[str, str] | None = None,
         echo: bool = True) -> tuple[int, str]:
    completed = subprocess.run(
        command, cwd=ROOT, env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
        shell=(os.name == "nt" and command[0].lower().endswith(".cmd")),
    )
    output = completed.stdout or ""
    if echo and output:
        print(output, end="" if output.endswith("\n") else "\n")
    return completed.returncode, output


def _stage(name: str, status: str, **details: Any) -> dict[str, Any]:
    result = {"name": name, "status": status, **details}
    print(f"[{status}] {name}")
    return result


def _git_snapshot() -> dict[str, Any]:
    git = shutil.which("git")
    if not git:
        return {"available": False, "sha": None, "branch": None, "clean": False}
    sha_code, sha_output = _run([git, "rev-parse", "HEAD"], echo=False)
    branch_code, branch_output = _run([git, "branch", "--show-current"], echo=False)
    status_code, status_output = _run(
        [git, "status", "--porcelain=v2", "--untracked-files=all"], echo=False
    )
    status_digest = (
        hashlib.sha256(status_output.encode("utf-8")).hexdigest()
        if status_code == 0 else None
    )
    return {
        "available": True,
        "sha": sha_output.strip() if sha_code == 0 else None,
        "branch": branch_output.strip() if branch_code == 0 else None,
        "clean": status_code == 0 and not status_output.strip(),
        "status_sha256": status_digest,
    }


def _git_snapshot_integrity(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """Prove that verification did not change the checked-out commit or worktree state."""
    available = before.get("available") is True and after.get("available") is True
    same_sha = bool(before.get("sha")) and before.get("sha") == after.get("sha")
    same_branch = before.get("branch") == after.get("branch")
    before_status = before.get("status_sha256")
    after_status = after.get("status_sha256")
    same_worktree = bool(before_status) and before_status == after_status
    return {
        "available": available,
        "same_sha": same_sha,
        "same_branch": same_branch,
        "same_worktree": same_worktree,
        "before_sha": before.get("sha"),
        "after_sha": after.get("sha"),
        "before_branch": before.get("branch"),
        "after_branch": after.get("branch"),
        "before_clean": before.get("clean"),
        "after_clean": after.get("clean"),
        "ok": available and same_sha and same_branch and same_worktree,
    }


def _validate_json() -> tuple[bool, int, list[str]]:
    files = sorted((ROOT / "config").rglob("*.json"))
    errors: list[str] = []
    for path in files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"{path.relative_to(ROOT).as_posix()}: {type(exc).__name__}: {exc}")
    return not errors, len(files), errors


def _inventory(script: str, label: str, error_fields: tuple[str, ...]) -> dict[str, Any]:
    code, output = _run([sys.executable, str(ROOT / "scripts" / script),
                         "--root", str(ROOT), "--pretty"], echo=False)
    try:
        payload = json.loads(output)
    except json.JSONDecodeError as exc:
        return _stage(label, "FAIL", exit_code=code,
                      error=f"Inventory did not emit valid JSON: {exc}")
    summary = payload.get("summary", {})
    errors = [item for field in error_fields for item in payload.get(field, [])]
    okay = code == 0 and not errors
    return _stage(label, "PASS" if okay else "FAIL",
                  exit_code=code, summary=summary, error_count=len(errors))


def _browser_e2e_configuration() -> tuple[bool, str]:
    package_paths = [ROOT / "package.json", ROOT / "ui" / "package.json"]
    has_playwright = False
    for package_path in package_paths:
        if not package_path.is_file():
            continue
        try:
            package = json.loads(package_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        deps = {}
        deps.update(package.get("dependencies", {}))
        deps.update(package.get("devDependencies", {}))
        if "@playwright/test" in deps or "playwright" in deps:
            has_playwright = True
    configs = [
        ROOT / "playwright.config.ts", ROOT / "playwright.config.js",
        ROOT / "playwright.config.mjs", ROOT / "playwright.config.cjs",
    ]
    test_roots = [ROOT / "tests" / "e2e", ROOT / "e2e"]
    has_config = any(path.is_file() for path in configs)
    has_tests = any(
        path.is_file() and (
            path.name.endswith(".spec.ts") or path.name.endswith(".spec.js")
            or path.name.endswith(".test.ts") or path.name.endswith(".test.js")
        )
        for test_root in test_roots if test_root.is_dir()
        for path in test_root.rglob("*")
    )
    configured = has_playwright and has_config and has_tests
    reason = "Playwright dependency, config and browser test files are present" if configured else (
        "Browser E2E is not configured: requires a Playwright dependency, "
        "playwright.config.* and tests/e2e or e2e test files"
    )
    return configured, reason


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=REPORT_DEFAULT,
                        help="JSON evidence report path (default: .wi-verification/latest.json)")
    parser.add_argument("--require-browser-e2e", action="store_true",
                        help="Return non-zero when browser E2E is not configured or does not pass")
    parser.add_argument("--execute-final-suite", action="store_true",
                        help="Execute behavioral tests only after the closed final gate is satisfied")
    parser.add_argument("--owner-confirmation-received", action="store_true",
                        help="Record explicit Owner confirmation for this final-suite invocation")
    args = parser.parse_args()
    if args.require_browser_e2e and not args.execute_final_suite:
        parser.error("--require-browser-e2e requires --execute-final-suite")
    if args.owner_confirmation_received and not args.execute_final_suite:
        parser.error("--owner-confirmation-received requires --execute-final-suite")

    try:
        gate_document = load_gate(FINAL_GATE_PATH)
        gate_report = evaluate_final_gate(
            gate_document, owner_confirmation_received=args.owner_confirmation_received
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"WI FINAL TEST GATE INVALID: {type(exc).__name__}: {exc}")
        return 4

    if args.execute_final_suite and not gate_report["eligible"]:
        print("WI FINAL TEST EXECUTION BLOCKED — no behavioral suite was started")
        print(json.dumps(gate_report, indent=2, ensure_ascii=False, sort_keys=True))
        return 4

    print(f"WI local verification | {ROOT}")
    print("Mode: FINAL_FULL_SUITE" if args.execute_final_suite
          else "Mode: STATIC_ONLY; behavioral tests deferred")
    stages: list[dict[str, Any]] = []
    git = _git_snapshot()
    if args.execute_final_suite:
        if git.get("available") is not True or not git.get("sha") or git.get("clean") is not True:
            print("WI FINAL TEST EXECUTION BLOCKED — exact SHA and clean worktree are required")
            return 5
        if gate_report.get("candidate_sha") != git.get("sha"):
            print("WI FINAL TEST EXECUTION BLOCKED — frozen candidate SHA does not match checked-out HEAD")
            return 5
    python_version = platform.python_version()
    stages.append(_stage(
        "Environment: Python 3.12+",
        "PASS" if sys.version_info >= (3, 12) else "FAIL",
        version=python_version,
    ))

    node = shutil.which("node")
    node_version = None
    if node:
        code, output = _run([node, "--version"])
        match = re.match(r"v?(\d+)\.(\d+)(?:\.(\d+))?", output.strip())
        if code == 0 and match:
            node_version = output.strip()
        node_major = int(match.group(1)) if match else 0
        stages.append(_stage("Environment: Node.js 20+",
                             "PASS" if code == 0 and node_major >= 20 else "FAIL",
                             version=node_version or output.strip()))
    else:
        stages.append(_stage("Environment: Node.js 20+", "FAIL",
                             error="node executable not found"))

    stages.append(_stage(
        "Git exact-SHA snapshot",
        "PASS" if git["available"] and git["sha"] else "FAIL",
        sha=git["sha"], branch=git["branch"], clean=git["clean"],
    ))

    code, output = _run([sys.executable, "-m", "compileall", "-q", "src", "tests"])
    stages.append(_stage("Compile all Python source and tests",
                         "PASS" if code == 0 else "FAIL", exit_code=code))

    json_ok, json_count, json_errors = _validate_json()
    stages.append(_stage("Validate all versioned config JSON",
                         "PASS" if json_ok else "FAIL",
                         files_checked=json_count, errors=json_errors))

    if node:
        code, output = _run([node, "--check", "ui/app.js"])
        stages.append(_stage("Headquarters JavaScript syntax",
                             "PASS" if code == 0 else "FAIL", exit_code=code))
        code, output = _run([node, "--check", "ui/office-3d.js"])
        stages.append(_stage("Isometric Headquarters JavaScript syntax",
                             "PASS" if code == 0 else "FAIL", exit_code=code))
        code, output = _run([node, "--check", "ui/wealth-capital.js"])
        stages.append(_stage("Founder wealth workspace JavaScript syntax",
                             "PASS" if code == 0 else "FAIL", exit_code=code))
        if args.execute_final_suite:
            code, output = _run([node, "tests/test_office_renderer.js"])
            stages.append(_stage("Isometric renderer projection contract",
                                 "PASS" if code == 0 else "FAIL", exit_code=code))
        else:
            stages.append(_stage("Isometric renderer projection contract",
                                 "DEFERRED_BY_OWNER_POLICY",
                                 reason="Renderer behavioral test is reserved for the final suite"))
    else:
        stages.append(_stage("Headquarters JavaScript syntax", "BLOCKED",
                             error="Node.js is unavailable"))
        stages.append(_stage("Isometric Headquarters JavaScript syntax", "BLOCKED",
                             error="Node.js is unavailable"))
        stages.append(_stage("Founder wealth workspace JavaScript syntax", "BLOCKED",
                             error="Node.js is unavailable"))
        stages.append(_stage("Isometric renderer projection contract", "BLOCKED",
                             error="Node.js is unavailable"))

    stages.append(_inventory("wi_engineering_audit.py",
                             "Read-only repository inventory",
                             ("invalid_json", "python_syntax_errors")))
    stages.append(_inventory("wi_scheduler_call_graph.py",
                             "Read-only scheduler/task_queue call graph",
                             ("python_parse_errors",)))
    stages.append(_inventory("wi_institutional_roster_audit.py",
                             "Institutional roster, Academy and venture staffing integrity",
                             ("errors",)))
    stages.append(_inventory("wi_release_contract_audit.py",
                             "Release JSON Schema references, acceptance IDs, route and UI asset contracts",
                             ("errors",)))
    stages.append(_inventory("wi_closure_manifest.py",
                             "Technical closure workstream registry and dependency DAG",
                             ("errors",)))

    # Static/source gates must be green before the final behavioral suite may begin.
    static_required_names = {
        "Environment: Python 3.12+", "Environment: Node.js 20+",
        "Git exact-SHA snapshot", "Compile all Python source and tests",
        "Validate all versioned config JSON", "Headquarters JavaScript syntax",
        "Isometric Headquarters JavaScript syntax", "Founder wealth workspace JavaScript syntax",
        "Read-only repository inventory", "Read-only scheduler/task_queue call graph",
        "Institutional roster, Academy and venture staffing integrity",
        "Release JSON Schema references, acceptance IDs, route and UI asset contracts",
        "Technical closure workstream registry and dependency DAG",
    }
    static_ok = all(item["status"] == "PASS"
                    for item in stages if item["name"] in static_required_names)
    if args.execute_final_suite and not static_ok:
        print("WI FINAL TEST EXECUTION BLOCKED — one or more static readiness checks failed")
        return 6

    env = os.environ.copy()
    src_path = str(ROOT / "src")
    env["PYTHONPATH"] = src_path + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    test_count = None
    if args.execute_final_suite:
        code, output = _run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                            env=env)
        count_match = re.search(r"Ran\s+(\d+)\s+tests?", output)
        test_count = int(count_match.group(1)) if count_match else None
        stages.append(_stage("Complete Python unit and HTTP contract test discovery",
                             "PASS" if code == 0 and test_count is not None and test_count > 0 else "FAIL",
                             exit_code=code, tests_run=test_count))
    else:
        stages.append(_stage("Complete Python unit and HTTP contract test discovery",
                             "DEFERRED_BY_OWNER_POLICY",
                             reason="Behavioral tests are authored during implementation and run only at final acceptance"))

    e2e_configured, e2e_reason = _browser_e2e_configuration()
    browser_e2e_status = "DEFERRED_BY_OWNER_POLICY"
    if args.execute_final_suite:
        if e2e_configured:
            npx = shutil.which("npx") or shutil.which("npx.cmd")
            if npx:
                code, output = _run([npx, "--no-install", "playwright", "test"])
                browser_e2e_status = "PASS" if code == 0 else "FAIL"
                stages.append(_stage("Playwright browser E2E",
                                     browser_e2e_status, exit_code=code))
            else:
                browser_e2e_status = "BLOCKED"
                stages.append(_stage("Playwright browser E2E", "BLOCKED",
                                     error="Playwright is configured but npx is unavailable"))
        else:
            browser_e2e_status = "NOT_CONFIGURED"
            stages.append(_stage("Playwright browser E2E", "NOT_CONFIGURED",
                                 reason=e2e_reason))
    else:
        stages.append(_stage("Playwright browser E2E", "DEFERRED_BY_OWNER_POLICY",
                             reason="Static-only mode never installs or launches a browser"))

    git_after = _git_snapshot()
    git_integrity = _git_snapshot_integrity(git, git_after)
    stages.append(_stage(
        "Repository identity and worktree unchanged during verification",
        "PASS" if git_integrity["ok"] else "FAIL",
        **git_integrity,
    ))

    core_names = {
        "Environment: Python 3.12+", "Environment: Node.js 20+",
        "Git exact-SHA snapshot", "Repository identity and worktree unchanged during verification",
        "Compile all Python source and tests",
        "Validate all versioned config JSON", "Headquarters JavaScript syntax",
        "Isometric Headquarters JavaScript syntax", "Founder wealth workspace JavaScript syntax",
        "Read-only repository inventory", "Read-only scheduler/task_queue call graph",
        "Institutional roster, Academy and venture staffing integrity",
        "Release JSON Schema references, acceptance IDs, route and UI asset contracts",
        "Technical closure workstream registry and dependency DAG",
    }
    if args.execute_final_suite:
        core_names.add("Isometric renderer projection contract")
        core_names.add("Complete Python unit and HTTP contract test discovery")
    core_ok = all(item["status"] == "PASS" for item in stages if item["name"] in core_names)
    if not core_ok:
        result = "FAIL"
    elif not git["clean"]:
        result = "CORE_PASS_BUT_WORKTREE_NOT_CLEAN"
    elif not args.execute_final_suite:
        result = "STATIC_PASS_TESTS_DEFERRED"
    elif browser_e2e_status == "PASS":
        result = "FULL_LOCAL_E2E_PASS"
    else:
        result = "CORE_PASS_BROWSER_E2E_GAP"

    report = {
        "schema_version": "1.0.0",
        "tool": "wi_local_verifier",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repository": "Neopram/whetzy-intelligence",
        "root": str(ROOT),
        "git": git,
        "git_after": git_after,
        "verification_integrity": git_integrity,
        "environment": {
            "python": python_version,
            "node": node_version,
            "platform": platform.platform(),
        },
        "result": result,
        "test_execution": {
            "mode": "FINAL_FULL_SUITE" if args.execute_final_suite else "STATIC_ONLY",
            "authorized": gate_report["eligible"],
            "executed": args.execute_final_suite,
            "gate_blockers": gate_report["blockers"],
            "gate_errors": gate_report["errors"],
        },
        "browser_e2e": {"status": browser_e2e_status, "reason": e2e_reason},
        "stages": stages,
        "tests_run": test_count,
        "limitations": [
            "STATIC_PASS_TESTS_DEFERRED is a static-only result; no behavioral test suite was executed.",
            "A core PASS is not a browser E2E pass when browser_e2e.status is NOT_CONFIGURED.",
            "Static inventories do not prove dynamic runtime reachability.",
            "Local tests do not prove production deployment, provider billing, multi-host operation or real external integrations.",
            "The report intentionally excludes raw test output, credentials and provider payloads.",
        ],
    }
    report_path = args.report if args.report.is_absolute() else ROOT / args.report
    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                               encoding="utf-8")
        print(f"Evidence report: {report_path}")
    except OSError as exc:
        print(f"Could not write verification report: {type(exc).__name__}: {exc}")
        return 1

    print(f"WI VERIFICATION RESULT: {result}")
    if not core_ok:
        return 1
    if not git["clean"]:
        return 2
    if args.require_browser_e2e and browser_e2e_status != "PASS":
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
