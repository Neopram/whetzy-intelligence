# WI local verification — exact-SHA evidence gate

**Current entry point:** `scripts/verify_wi.py`  
**Windows wrapper:** `scripts/verify_wi.ps1`  
**Compatibility alias:** `scripts/verify_local.py`  
**Local report:** `.wi-verification/latest.json` (ignored by Git)

WI does not need a GitHub-hosted runner to execute its local Python test suite. Run the verifier on the Owner/reviewer's machine. GitHub Actions is optional and may consume plan-dependent included minutes or incur extra usage if the included allowance is exhausted. This local runner consumes no GitHub-hosted runner minutes.

## Requirements

- Python 3.12 or newer.
- Node.js 20 or newer.
- Git available, so the exact commit SHA and working-tree state can be recorded.
- No third-party Python packages, API keys, provider accounts, external services or paid tools are needed for the core suite.

## Windows PowerShell — recommended

From the repository root:

```powershell
.\scripts\verify_wi.ps1
```

The wrapper delegates to the single Python verifier. It performs:
1. Python/Node version checks and Git SHA/clean-tree snapshot.
2. Python bytecode compilation for all `src/` and `tests/`.
3. Recursive validation of all versioned JSON configuration under `config/`.
4. Headquarters JavaScript syntax validation with `node --check ui/app.js`.
5. The read-only repository inventory (`wi_engineering_audit.py`).
6. The read-only scheduler / direct `task_queue` writer inventory (`wi_scheduler_call_graph.py`).
7. Full Python unit and HTTP-contract test discovery via `python -m unittest discover -s tests -v`.
8. A concise evidence report with SHA, branch, environment, stage outcomes and test count.

The inventories are static heuristics; they do not prove dynamic runtime reachability. The unit/HTTP test suite is not the same thing as browser E2E.

## Cross-platform Python command

```powershell
python scripts/verify_wi.py
```

The legacy command remains available as a compatibility alias:

```powershell
python scripts/verify_local.py
```

All entry points now delegate to the same implementation. No entry point installs dependencies or downloads browser binaries automatically.

## Exact branch procedure — do not overwrite local work

Inspect the existing checkout before changing branches or pulling:

```powershell
cd "$HOME\whetzy-intelligence"
git status --short --branch
git rev-parse --show-toplevel
git fetch origin
```

If the working tree is dirty, stop and inspect your modifications before switching branches or pulling. Do not reset, clean, stash or overwrite local work automatically.

When the tree is clean:

```powershell
git switch wi/engineering-engine-bootstrap-2026-11-26
git pull --ff-only
git rev-parse HEAD
.\scripts\verify_wi.ps1
Get-Content .wi-verification\latest.json
```

If the local branch does not exist, create a tracking branch only after confirming the tree is clean:

```powershell
git switch --track origin/wi/engineering-engine-bootstrap-2026-11-26
git rev-parse HEAD
```

The report SHA must match the exact live PR #24 head being evaluated. A new commit after the run invalidates the run as evidence for that newer SHA.

## Browser E2E status

The audited branch has no browser E2E harness configured: no Playwright dependency, config or `tests/e2e/` suite was found. The verifier therefore distinguishes:

- `CORE_PASS_BROWSER_E2E_GAP`: core local stages passed on a clean exact SHA, but browser E2E is not configured.
- `FULL_LOCAL_E2E_PASS`: core stages and the detected Playwright browser suite passed on a clean exact SHA.
- `CORE_PASS_BUT_WORKTREE_NOT_CLEAN`: core tests passed, but the result is not accepted as exact-commit evidence.
- `FAIL`: one or more core stages failed.

To make missing or failing browser E2E a hard failure:

```powershell
.\scripts\verify_wi.ps1 --require-browser-e2e
```

Until browser E2E is implemented and run, do not report the application as fully E2E-certified, even when the core suite passes.

## Exit codes

- `0`: core checks pass on a clean tree. Read the report's `result`; it can still say `CORE_PASS_BROWSER_E2E_GAP`.
- `1`: a required core check or report write failed.
- `2`: core checks ran, but the Git working tree is dirty; exact-SHA acceptance is blocked.
- `3`: `--require-browser-e2e` was requested, but the browser suite is missing, blocked or failed.

## Evidence and acceptance rules

- **AUTHORED** means test source exists.
- **EXECUTED** means a command ran and its output/exit code was captured.
- **PASSED** means that execution completed successfully.
- A file, test fixture, static report, PR mergeability flag or historical workflow run is not a test pass.
- A local core PASS does not prove browser E2E, production deployment, provider connectivity, real provider billing/invoice accuracy, multi-host operation, security certification or backup restoration.
- Retain the report SHA, timestamp, Python/Node versions, stage results, test count and exit code. The report intentionally omits raw output, secrets and provider payloads.
- Repeat verification after every code change on the new exact SHA.

## GitHub Actions

`.github/workflows/ci.yml` calls the same `scripts/verify_wi.py` entry point after provisioning Python 3.12 and Node 20. It is intentionally `workflow_dispatch`-only: pushes and PR updates do not automatically allocate hosted runners. Trigger it manually only when the Owner chooses to use hosted minutes. This prevents automatic usage and keeps the local script as the default path. It does not repair GitHub runner allocation or logs infrastructure. The observed PR #24 runs failed without usable step summaries or logs; that is not evidence that test assertions passed or failed.

Keep PR #24 Draft and unmerged until exact-SHA execution evidence, browser E2E, remaining recovery/concurrency tests and independent review are complete.


The unified verifier also checks `ui/office-3d.js` syntax and runs `tests/test_office_renderer.js` to validate isometric projection, room labels, agent selection markup and camera yaw. The GitHub Actions workflow invokes the same verifier; do not duplicate this test as a separate workflow step.


### Frontend syntax coverage update — 2026-11-28

The unified verifier now syntax-checks all three JavaScript entrypoints referenced by `ui/index.html`: `ui/office-3d.js`, `ui/app.js` and `ui/wealth-capital.js`, and retains the renderer projection contract check. These checks are authored in the verifier and will run during the final local verification pass; they have not been executed in this integration session.
