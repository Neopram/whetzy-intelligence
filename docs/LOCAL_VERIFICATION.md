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

## Exact branch procedure — current JARVIS candidate PR #58 (2026-11-30)

Inspect the existing checkout before changing branches or pulling:

```powershell
cd "$HOME\whetzy-intelligence"
git status --short --branch
git rev-parse --show-toplevel
git fetch origin
```

If the working tree is dirty, stop and inspect your modifications before switching branches or pulling. Do not reset, clean, stash or overwrite local work automatically.

When the tree is clean, fetch the PR head into a dedicated remote-tracking ref and detach at that exact candidate:

```powershell
git fetch origin pull/58/head:refs/remotes/origin/pr-58
git switch --detach refs/remotes/origin/pr-58
git rev-parse HEAD
git status --short --branch
.\scripts\verify_wi.ps1
Get-Content .wi-verification\latest.json
```

Immediately before verification, compare `git rev-parse HEAD` with the live PR #58 head SHA shown by GitHub. The report must contain that exact SHA and a clean working tree. Any commit after verification invalidates the result for the newer SHA.

The verifier's normal exit code 0 may still report `CORE_PASS_BROWSER_E2E_GAP`. To make missing browser E2E a hard gate, run `.\scripts\verify_wi.ps1 --require-browser-e2e`; on the current candidate this is expected to return exit code 3 until a Playwright dependency, config and browser test files are added and pass. Do not describe a core PASS as full E2E acceptance.

## Candidate verification sequence — PR #47 then PR #58

These two candidate branches are intentionally separate. PR #47 owns the canonical dispatcher idempotency/provenance changes; PR #58 owns the Mission Control/UI workbench and saved-plan recovery. Verify each exact live head independently before considering merge, in this order:

```powershell
# Start only after `git status --short --branch` confirms a clean tree.
git fetch origin pull/47/head:refs/remotes/origin/pr-47
git switch --detach refs/remotes/origin/pr-47
git rev-parse HEAD
.\scripts\verify_wi.ps1 --report .wi-verification\pr47.json

# Switch only after recording the PR #47 report and confirming the checkout is clean.
git fetch origin pull/58/head:refs/remotes/origin/pr-58
git switch --detach refs/remotes/origin/pr-58
git rev-parse HEAD
.\scripts\verify_wi.ps1 --report .wi-verification\pr58.json
```

Compare each printed SHA with the live head SHA on its GitHub PR page immediately before running. A PR #47 PASS does not certify PR #58; each report must identify its own exact SHA. Keep both reports. Do not merge either PR based only on static review or authored tests. If #47 is merged first, refresh/rebase #58 onto the new main and repeat its exact-SHA verification before acceptance.

## Browser E2E status

The current PR #58 candidate has no browser E2E harness configured: no Playwright dependency, config or `tests/e2e/` suite is present. The newly added governance, Academy transactional, artifact-review-grant and Mission Control HTTP tests are discovered by unittest, but remain unexecuted until the final local run. The verifier therefore distinguishes:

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

`.github/workflows/ci.yml` calls the same `scripts/verify_wi.py` entry point after provisioning Python 3.12 and Node 20. The current workflow declares `pull_request` (targeting `main`), `push` (to `main`) and `workflow_dispatch` triggers. PR updates therefore can trigger hosted jobs automatically. The local verifier remains the zero-hosted-runner-minutes path. If a job reports `runner_id=0`, no runner name and an empty step list, no test/build step ran; the underlying allocation cause remains unobservable. Do not infer a test assertion result from that condition.

Keep PR #58 Draft and unmerged until exact-SHA execution evidence, browser E2E, remaining recovery/concurrency tests and independent review are complete.


The unified verifier also checks `ui/office-3d.js` syntax and runs `tests/test_office_renderer.js` to validate isometric projection, room labels, agent selection markup and camera yaw. The GitHub Actions workflow invokes the same verifier; do not duplicate this test as a separate workflow step.


### Frontend syntax coverage update — 2026-11-28

The unified verifier now syntax-checks all three JavaScript entrypoints referenced by `ui/index.html`: `ui/office-3d.js`, `ui/app.js` and `ui/wealth-capital.js`, and retains the renderer projection contract check. These checks are authored in the verifier and will run during the final local verification pass; they have not been executed in this integration session.



## Final single-release verification sequence — governance/ventures batch (2026-11-28)

The Owner requested that the full suite be run locally after implementation work is complete. Until that freeze, tests are authored and wired into the unified verifier but are not to be reported as passed.

### 1. Pin and preserve the candidate
From a clean checkout of integration/wi-single-release-2026-11-28, record:
- git rev-parse HEAD;
- git status --short (must be clean);
- Python version (3.12+) and Node version (20+);
- the PR #25 head SHA and base SHA.

Do not run verification on a moving checkout. If any file changes after the run, the result no longer applies to the new SHA.

### 2. Run deterministic static audits
    python scripts/wi_institutional_roster_audit.py --pretty
    python scripts/wi_release_contract_audit.py --pretty

Both must exit 0. The first checks the 39-profile roster, Academy mappings, six studios and inactive-principal guards. The second checks all config JSON, local schema references, 213 acceptance IDs, route literals and the index.html-to-Mission-Control asset allowlist.

### 3. Run the exact-SHA unified verifier
    python scripts/verify_wi.py --require-browser-e2e

Preserve the complete JSON report, stdout/stderr and exit code. This command runs Python compilation, config checks, Node syntax checks for app.js/office-3d.js/wealth-capital.js, read-only inventory audits and the complete unittest discovery. The required browser E2E gate must fail closed if its runner/suite is unavailable.

If the command fails, do not mark any acceptance item PASS. Fix the issue on the integration branch, freeze a new SHA and rerun the complete verification.

### 4. Required focal contract coverage
The full suite must include, at minimum:
- governance: FGT-only docket projection, active-seat-only Agent discovery, agent create/convene/attend/amend/recuse/motion/vote/close, no author/motion-author self-vote, FGT-only seat appointment/revocation and ratification;
- G6-16: only ratified FGT docket/digest can drive OWNER_DECISION, APPROVED_PILOT, REJECTED/PARKED venture transitions and new product-release approvals;
- venture history: docket/digest persistence, unique binding and append-only triggers;
- release migration: preserve historical approvals and add governance proof fields without dropping data;
- Academy: 39-profile path map, curriculum integrity, independent reviewer and certificate lifecycle;
- Business Ventures: six studios, candidate-only talent pools, zero default budget, no fabricated customers/revenue and FGT-only projection;
- Headquarters: all three JavaScript entrypoints return 200 with correct MIME type; browser workflow covers 2D/3D UI and governance/venture panels;
- Whetzy: compartment isolation, read-only integration and no production writes;
- runtime/ledger: interruption, recovery, idempotency, multi-process races, cancellation, budget reconciliation and Owner kill switch.

### 5. Manual operational evidence
After software tests pass, separately complete and record:
- host provisioning and encrypted key rotation/backup/restore drill;
- trusted model terms, quota, data-policy and held-out benchmark evidence;
- browser E2E/accessibility against the deployed local host;
- security/privacy/finance/Academy independent review;
- startup, shutdown, worker drain, crash recovery and kill-switch drills.

### 6. Acceptance update and release
Only after the exact SHA test evidence is reviewed should the acceptance registry move controls to PASS. Record the reviewer, evidence URI/digest, execution time, tool versions and SHA. Keep PR #25 Draft until FGT explicitly approves readiness, merge and the single controlled deployment.


## WI unified release candidate — 2026-11-28 continuation

The candidate to verify is PR #25 on branch integration/wi-single-release-2026-11-28. Do not use PR #24 as the release target. PR #26 is a documentation source PR whose roadmap changes have been ported into #25; it remains open for provenance.

From a new clean checkout:

```powershell
git clone https://github.com/Neopram/whetzy-intelligence.git
Set-Location whetzy-intelligence
git fetch origin integration/wi-single-release-2026-11-28
git switch --detach origin/integration/wi-single-release-2026-11-28
git rev-parse HEAD
git status --short --branch
.\scripts\verify_wi.ps1
Get-Content .wi-verification\latest.json
```

Before accepting the result, compare the report SHA with the live PR #25 head shown by GitHub. If the branch advances after the run, rerun on the new exact SHA. Do not merge or deploy as part of verification.

The final suite must exercise the added tests for:
- release approval bound to exact version + manifest digest and one-time docket use;
- Academy certificate issue/revocation with atomic career projections and failure rollback;
- artifact review grant scope, qualified assessor, duplicate grant denial, case binding and revocation;
- Owner-only Mission Control grant/revoke endpoints and Agent denial.

The local verifier's core unittest suite is not a browser E2E suite. Browser E2E remains a separate release blocker; do not use CORE_PASS_BROWSER_E2E_GAP as a full release pass. The full runtime-result → Owner grant → assessor evidence → Academy assessment → certificate lifecycle must be exercised end-to-end before W4 is accepted.


## Superseding procedure — consolidated WI release PR #62 (2026-11-30)

This section supersedes older candidate references above (PR #58, #25 and prior release branches). The sole integration candidate is:

- PR: https://github.com/Neopram/whetzy-intelligence/pull/62
- Branch: `release/wi-single-release-2026-11-30`
- Base: `main`
- Baseline: `d9b7c076606086d26bfb819629fb058b9ece387a`

From a clean Windows checkout, inspect before changing refs; do not reset, clean, stash or overwrite local work:

```powershell
git status --short --branch
git fetch origin
git fetch origin pull/62/head:refs/remotes/origin/pr-62
git switch --detach refs/remotes/origin/pr-62
git rev-parse HEAD
git status --short --branch
.\scripts\verify_wi.ps1 --require-browser-e2e
Get-Content .wi-verification\latest.json
```

Record the exact SHA printed by `git rev-parse HEAD`, the clean-tree result, Python/Node versions, every verifier stage, test count, stdout/stderr and exit code. The candidate must be frozen during the run. Any subsequent commit invalidates that evidence and requires a complete rerun.

The verifier's `--require-browser-e2e` gate is expected to remain blocked until a Playwright dependency, configuration and real browser suite are present and passing. A core-suite pass without browser E2E is not full release acceptance. Do not convert a missing runner, missing suite, empty Actions step list or unexecuted test into PASS.

The consolidated branch contains reconciled JARVIS/mission dispatch, coordination integrity, Whetzy read-only boundary, scorecard/audit, benchmark and threat-register changes. Tests added by those imports are authored, not proven executed, until the exact #62 SHA report records their execution and exit code. Keep PR #62 Draft; do not merge to `main`, deploy, or enable workers/providers/credentials/finance while any release gate remains open.
