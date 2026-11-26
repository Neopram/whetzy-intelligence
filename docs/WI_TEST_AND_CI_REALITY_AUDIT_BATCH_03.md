# WI Test and CI Reality Audit — Batch 03

**Date:** 2026-11-26  
**Test-source baseline:** `feature/master-continuation-execution-program` at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`

## 1. Complete static test inventory

All 142 Python test files under `tests/` were fetched individually from the pinned implementation branch. The file-by-file declared method counts are in `WI_TEST_SUITE_REALITY_CATALOG_2026-11-26.md`.

- 142 test files.
- 1,015 declared `test_*` methods.
- Two conditional `skipTest` calls in `tests/test_windows_dpapi.py` for platform-specific DPAPI paths.
- No `@skip`, `xfail` or pytest skip decorators were found in the scan.
- No test method was executed as part of this audit.

The largest suites include Mission Control HTTP contracts (72 methods), scheduler (26), resource budgets (22), runtime host (20), runtime supervisor (20), context registry (18), institutional governance (18), mailbox (17), Whetzy gateway (17), agent memory (16), Whetzy GitHub reader (16) and worker supervisor (16).

## 2. What the test suite is actually strong at

The source tests are deliberately safety-oriented and contain substantial negative-case coverage:
- default deny, exact-scope grants, expiry, revocation, quotas and replay;
- owner/agent session binding and rejection of caller-supplied identity strings;
- SQLite transaction rollback when audit append fails;
- immutable records, idempotency, append-only ledgers and event provenance;
- concurrency fencing, duplicate leases, bounded retries and uncertain side-effect reconciliation;
- encrypted artifact/context/mailbox storage and fail-closed behavior without an encryption provider;
- separation of Whetzy, Founder Personal and WI Institutional compartments;
- paper-only accounting/market/token behavior and explicit disabled launch/external actions.

This is meaningful code-level safety coverage. It is not proof of end-to-end operational readiness.

## 3. What the test suite does not establish

- No actual CI run passed in the inspected branch; the latest ten runs failed before steps executed.
- Tests that assert `DISABLED`, `BLOCKED`, `NOT_EXECUTED`, `NOT_VERIFIED` or `SIMULATION_ONLY` verify safe refusal, not that the blocked capability is implemented.
- HTTP contract tests do not substitute for browser journeys, accessibility, responsive/mobile verification or real UI action behavior.
- Unit tests using temporary SQLite databases and fake adapters do not prove a running multi-process host, target Windows service, external provider, licensed market-data source or staging environment.
- Statistical helper tests do not prove a point-in-time licensed market-data pipeline, full research runner, locked holdout custody or independent clean-room reproduction.
- The Whetzy adapter tests do not prove a connected Whetzy staging deployment; integration remains disabled and no Whetzy repository was accessed in this audit.
- The Windows DPAPI test paths are not a substitute for testing on the target Windows installation with approved key provisioning and recovery.
- No full test-method-to-CAP/W/G requirement crosswalk exists yet. The catalogue only maps test module names and method counts.

## 4. CI workflow inspection

`.github/workflows/ci.yml` defines:
- Push triggers for `main`, `bootstrap/**`, `architecture/**`, `feature/**`, `research/**`.
- Pull-request trigger only when the target/base branch is `main`.
- Manual `workflow_dispatch`.
- Ubuntu latest, Python 3.12, Node 20, timeout eight minutes.
- Python compileall over `src` and `tests`.
- JSON parsing over `config/**/*.json`.
- Node syntax check for `ui/app.js` only.
- Standard-library unittest discovery over all tests.

### CI gaps

1. **PR #23 currently targets `program/wi-2.0-master-transformation`, not `main`.** Its pull-request event does not match the workflow's `pull_request.branches: [main]` filter. Its audit branch name also does not match the listed push branch patterns. Therefore this workflow will not automatically validate PR #23 as currently targeted.
2. The workflow checks `ui/app.js` but not `ui/quant-lab.js` or other shipped JavaScript assets.
3. No package build/install check validates the `pyproject.toml` distribution or console entry points.
4. No lint, static type, dependency/security audit or secret scan is defined.
5. No browser/E2E, accessibility, HTTP fuzz/abuse, database migration compatibility or restore drill is defined.
6. No Windows runner validates DPAPI, Windows service manager, process shutdown or key rotation on the target OS.
7. Eight-minute timeout may be insufficient for the complete suite; this must be measured only on a real runner, not guessed.
8. CI has one broad job; it does not separate fast deterministic checks from slower integration/platform suites.

### Observed run state

The ten latest Actions runs fetched for the implementation branch all returned `conclusion=failure`. The latest run (#3040, commit `04554478208b1ef76ea1ebb338fae092082c4ae6`) contained one `unit-tests` job with `runner_id=0`, empty runner name and `steps=[]`. This indicates the job did not reach a runner/step execution. It does not show a Python test failure or a green suite.

## 5. Required CI redesign

- Add a dedicated pull-request trigger for the actual integration target branches, including the approved transformation branch, without broadening write permissions.
- Add audit branch to push triggers if audit PR CI is desired.
- Split into deterministic jobs: compile/JSON, Python unit, API/HTTP contracts, frontend syntax, browser smoke, security/static checks, migration/recovery and platform-specific Windows.
- Add `node --check` for every shipped JS asset.
- Add `python -m build` / install test for the package and verify `wi` and `wi-mission-control` entry points.
- Capture test XML, coverage, logs and exact commit SHA. Coverage must be interpreted with mutation/adversarial tests, not only a percentage.
- Require green CI and independent review before a capability becomes VERIFIED.
- Keep secrets out of CI by default; provider integration tests must use injected fakes unless separately authorized staging credentials are configured.

## 6. Acceptance rule

The suite is presently classified as:

`TEST_METHODS_PRESENT = TRUE`  
`VALID_EXECUTION_EVIDENCE = FALSE`  
`GREEN_CI_EVIDENCE = FALSE`  
`END_TO_END_RELEASE_EVIDENCE = FALSE`

This is the accurate baseline. No percentages or PASS statuses are inferred from the number of test methods.
