# WI verification — local and CI exact-SHA evidence gate

**Current entry point:** scripts/verify_wi.py  
**Windows wrapper:** scripts/verify_wi.ps1  
**Compatibility alias:** scripts/verify_local.py  
**Local report:** .wi-verification/latest.json (ignored by Git)

This is the live verification guide. The former PR #25-specific instructions are preserved verbatim in docs/archive/LOCAL_VERIFICATION_PR25_2026-11-28.md; they are historical and must not be followed as current branch instructions.

## What the verifier does

The unified verifier records the Git SHA, branch and working-tree state, then runs:

1. Python 3.12+ and Node.js 20+ environment checks.
2. Python bytecode compilation for all src/ and tests/.
3. Recursive syntax validation of versioned JSON configuration.
4. JavaScript syntax checks for Headquarters, the isometric office and the founder wealth workspace.
5. The office renderer projection contract test.
6. Read-only inventories for repository structure, scheduler/task-queue writers, institutional roster, release contracts and the technical-closure workstream DAG.
7. Full Python unit and HTTP-contract discovery with python -m unittest discover -s tests -v.
8. Playwright browser E2E when a Playwright dependency, config and test files are present.
9. A post-run SHA/branch/worktree comparison to prove that verification did not mutate the checkout.

The inventories are static analyses; they do not prove dynamic runtime reachability. A successful browser run is only as broad as the actual browser test suite. It is not production certification.

## Current browser E2E scope

The repository now contains:
- package.json with @playwright/test 1.65.2;
- playwright.config.ts, configured for Chromium;
- tests/e2e/headquarters.spec.ts, a Headquarters loading/navigation smoke test.

This confirms a real browser harness exists. It does not yet exercise the full agent lifecycle, mission dispatch, mailbox, provider operations, budgets, recovery or a complete corporate workflow.

For a local Windows or Linux run, install the browser test dependency and Chromium once:

    npm install --no-save --package-lock=false @playwright/test@1.65.2
    npx playwright install chromium

Then run:

    python scripts/verify_wi.py

To make missing or failing browser E2E a hard failure:

    python scripts/verify_wi.py --require-browser-e2e

The verifier does not install dependencies or download browsers automatically.

## Windows PowerShell

From the repository root, with a clean checkout:

    .\scripts\verify_wi.ps1
    Get-Content .wi-verification\latest.json

The wrapper requires Python 3.12 through the Windows py launcher. Node.js 20+ is also required by the verifier. Do not switch branches, pull, reset, clean or overwrite a dirty checkout automatically.

## GitHub Actions workflow

The current .github/workflows/ci.yml runs on:
- pull requests targeting main or audit branches;
- pushes to main or execution branches;
- explicit workflow_dispatch.

The workflow uses Python 3.12 and 3.13, Node.js 24 and full-SHA-pinned GitHub Actions. It runs offline JSON Schema validation, environment-variable and EventLedger/privileged-authority inventories, requirement traceability validation, installs Playwright plus Chromium, runs the unified verifier, uploads machine-readable evidence artifacts, and builds the private control-plane Docker image without publishing it.

The pull_request event may verify GitHub's synthetic merge commit. Its artifact SHA can therefore differ from the source branch HEAD. For branch-head evidence, inspect the run's head_sha and use the push run on the execution branch, whose artifacts are named with the source commit SHA. Never infer the checked SHA from the PR title, branch name or artifact presence alone.

## Evidence semantics

- AUTHORED means test source exists.
- EXECUTED means a command ran and its output/exit code was captured.
- PASSED means that execution completed successfully for the recorded SHA.
- INDEPENDENTLY_REVIEWED means a separate reviewer assessed the stated scope.
- OPERATIONAL means behavior was observed in an authorized runtime environment.
- RESILIENT means failure, restore and rollback behavior were exercised and accepted.

A file, test fixture, static report, PR mergeability flag or historical run is not proof that the current SHA passed.

The verifier may return:
- FULL_LOCAL_E2E_PASS: core stages and the configured browser suite passed on a clean exact SHA;
- CORE_PASS_BROWSER_E2E_GAP: core stages passed but browser E2E is unavailable or not configured;
- CORE_PASS_BUT_WORKTREE_NOT_CLEAN: checks passed but the checkout changed or was already dirty;
- FAIL: one or more required core checks failed.

Exit codes: 0 for core success (read the report result for E2E scope), 1 for a required core failure, 2 for a dirty worktree, and 3 when --require-browser-e2e is requested but browser E2E is missing, blocked or failed.

## What a PASS does not prove

A CI or local verifier pass does not prove:
- agents or operations supervisors are active;
- a provider, external integration or Cloudflare Tunnel is connected;
- Mission Control has completed a real multi-agent operational round trip;
- provider cost/invoice metering is correct;
- backup restoration, multi-process resilience or incident recovery is operational;
- live trading, wallet operations or paid services are authorized;
- WI is production-ready.

Keep workers, operations polling and providers dormant unless the Owner explicitly activates them. Re-run verification after every code change and bind each result to its exact SHA.
