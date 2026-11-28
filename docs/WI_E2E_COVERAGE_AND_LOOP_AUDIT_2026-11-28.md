# WI E2E coverage and looping audit — 2026-11-28

**Repository:** `Neopram/whetzy-intelligence`  
**Working branch:** `wi/engineering-engine-bootstrap-2026-11-26`  
**PR:** #24 — OPEN, DRAFT, unmerged; base `feature/master-continuation-execution-program`, not `main`.  
**Code snapshot audited:** `6f72ddea671ed4f3319015b7219e77462fe7a953`.  
**Disposition:** source review completed for the engineering/runtime tranche; test execution and full browser E2E remain unverified. This document is an audit record, not an acceptance certificate.

## 1. Executive conclusion

WI already contains a genuine Python execution kernel, an authenticated task scheduler, transactional mission dispatch, protected resource accounting, Owner reconciliation, lifecycle controls, and bounded background supervisors. It is not accurate to call these parts mere UI simulations.

It is equally inaccurate to call WI a fully E2E-verified, continuously operating institution. The full operational loop is specified, several bounded runtime loops are implemented, but the complete business/learning loop is not yet demonstrated from discovery through accounting and learning. The default runtime host remains dormant until explicit Owner activation. No live provider, paid service, Whetzy write, external publication, financial operation or agent activation is implied by the presence of code.

## 2. Can the complete test suite run without paid GitHub Actions?

**Yes, the repository can run its Python test suite locally at zero GitHub Actions runner cost.** No GitHub-hosted runner is required to run Python's standard-library `unittest` discovery.

Before this audit, the repository already had:
- `scripts/verify_wi.ps1` — Windows PowerShell verification entry point.
- `scripts/verify_local.py` — a second, partially divergent Python entry point.
- `scripts/wi_engineering_audit.py` — read-only repository inventory and syntax/configuration checks.
- `scripts/wi_scheduler_call_graph.py` — read-only AST inventory of TaskScheduler calls and direct `task_queue` SQL writers.

The two original verification entry points were not equivalent: the PowerShell version required Python 3.12 and Node 20+, while the Python alternative only checked that Node existed and used the active Python. That drift is removed by the unified `scripts/verify_wi.py` runner; the PowerShell and legacy Python commands now delegate to it, and `.github/workflows/ci.yml` uses that same entry point.

The unified runner:
1. Records Git SHA, branch and working-tree cleanliness.
2. Requires Python 3.12+ and Node.js 20+.
3. Compiles all Python source and tests.
4. Validates all versioned JSON under `config/`.
5. Checks the Headquarters JavaScript syntax.
6. Runs both read-only source inventories and rejects parse/JSON errors.
7. Runs the full `unittest discover -s tests -v` suite, including existing HTTP contract tests.
8. Writes a concise, non-secret JSON evidence report to `.wi-verification/latest.json`.
9. Detects a configured Playwright browser E2E suite and runs it only when its dependency, config and test files exist. It never downloads packages or browsers automatically.

Commands:

```powershell
.\scripts\verify_wi.ps1
```

```powershell
python scripts/verify_wi.py
```

A core validation pass is reported as `CORE_PASS_BROWSER_E2E_GAP` while browser E2E is absent; it is deliberately not labelled a full E2E pass. Use `--require-browser-e2e` to make the command return non-zero until the browser suite exists and passes. A dirty working tree also prevents the run from being accepted as exact-commit evidence.

This is local evidence and does not prove deployment, external provider connectivity, live costs/invoices, multi-host behavior or production readiness. GitHub Actions remains optional. Any included hosted minutes or extra billing depend on the repository owner's plan and usage; this local runner does not consume GitHub-hosted minutes.

## 3. Actual test and E2E coverage

| Layer | Repository evidence | Current audit state |
|---|---|---|
| Python syntax / bytecode compilation | `compileall src tests` in unified runner | Implemented; not executed in this review |
| Configuration integrity | Recursive JSON validation under `config/` | Implemented; not executed in this review |
| UI JavaScript syntax | `node --check ui/app.js` | Implemented; not executed in this review |
| Static repository inventory | `wi_engineering_audit.py` | Implemented; not executed in this review |
| Scheduler/task-queue source inventory | `wi_scheduler_call_graph.py` and focused tests | Implemented; tests not executed |
| Python unit tests | `unittest discover -s tests -v` | Present; not executed on this exact SHA |
| HTTP contract tests | Existing Mission Control handler/server tests in the Python suite | Authored; not executed on this exact SHA |
| Browser E2E | No root/UI `package.json`, no `tests/e2e/`, no Playwright config or browser test files were found in the audited branch | **NOT CONFIGURED** |
| UI → API → persistent DB → ledger browser path | Historical static route crosswalk covers 150 UI API path literals; it does not operate a real browser | **NOT VERIFIED E2E** |
| Real model/provider round trip | Provider eligibility and adapters are gated; no active provider evidence was established here | **NOT VERIFIED** |
| Multi-process / crash / recovery drills | Source and test foundations exist; exhaustive fault injection and concurrency acceptance remain listed blockers | **NOT VERIFIED** |

The 150-route static crosswalk is useful source evidence only. It does not prove that the rendered browser UI sends valid payloads, the server authenticates and authorizes them correctly, the database transaction commits, the ledger event is durable, and the UI displays the persisted result.

### What the browser E2E suite must eventually prove

At minimum, browser tests should start an isolated test Mission Control host and disposable database, use test-only credentials and fakes, then verify persisted state across these journeys:

1. Owner authentication and role/compartment denial.
2. Mission proposal → exact digest approval → transactional dispatch.
3. Task dependency blocking → prerequisite completion/review → dependent claim.
4. Agent execution → artifact hash/evidence → independent acceptance/rejection.
5. Budget reservation → measured/estimated settlement → interruption reconciliation.
6. Runtime start → worker/operations/mailbox supervisor start → bounded stop and drain.
7. Headquarters presence projection from trusted worker events, not UI-invented status.
8. UI denial and audit timeline for unauthorized or invalid actions.

Tests must not use production credentials, real provider accounts, paid APIs, money movement, live trading, Whetzy writes or public publishing. Fakes must be explicit and must not be reported as provider integration tests.

## 4. Code review — end-to-end execution path

### Mission proposal and dispatch

`src/wi/mission_plan_dispatcher.py` persists a canonical immutable plan and SHA-256 digest. The dispatch path checks Owner identity, exact digest, approval reference, department-to-compartment mapping and eligible runtime principals. Mission approval, mission transition, task inserts and ledger events share a SQLite `BEGIN IMMEDIATE` transaction. A repeated dispatch with the same approval reference is idempotent. Proposal is inert and dispatch does not start execution.

**Open parity requirement:** this is a second direct writer to `task_queue`; it intentionally bypasses `TaskScheduler.enqueue()` to preserve atomicity with mission approval. Existing tests cover important cases—authorization, malformed plan data, dependency ordering, idempotency and rollback—but a complete differential matrix against every scheduler enqueue invariant is not yet established. Keep this explicit, rather than incorrectly requiring the dispatcher to call enqueue and breaking atomicity.

### Scheduler and execution

`src/wi/scheduler.py` provides durable task queue state, dependency-aware claiming, fenced leases, heartbeat/checkpoint/submission, review and bounded retry scheduling. `src/wi/runtime.py` binds execution to authenticated sessions, clearance/compartment/risk checks and resource budgets. Missing `ResourceBudgetLedger` fails closed before task claim or protected tool/model execution.

### Artifacts, budgets and recovery

The runtime reserves provider/compute capacity before model execution, tool-operation capacity before protected tool invocation, and storage capacity before artifact writes. Missing or malformed provider usage is labelled estimated instead of measured. The Owner recovery path can inspect uncertain actions and outstanding reservations, then record a bounded reconciliation decision; it does not automatically replay uncertain external actions. Evidence references supplied by an Owner remain attestations/pointers unless independently fetched and verified.

### Mission Control and Headquarters

A source-level crosswalk was recorded for 150 normalized UI API path literals and backend source paths. Headquarters presence requires explicit room assignments and trusted worker heartbeats. The assignment manifest was intentionally empty in the audited snapshot; therefore no live room assignment or active worker should be inferred. The UI controls expose Owner start/stop actions, but source inspection is not a browser test.

## 5. Looping audit — what exists, what is only specified

WI documentation does use explicit looping and feedback-loop language. Three levels must not be conflated.

### A. Institutional operating loop — specified

`docs/MASTER_CONTINUATION_EXECUTION_PROGRAM.md` defines the target cycle:

`discover → research → qualify → decide → assign → execute → review → deliver → measure → account → learn`

This is the institution-level business and learning loop. It is a target/acceptance definition, **not proof that all eleven stages are connected and operating**.

### B. Controlled capability-evolution loop — specified as a governance workflow

`docs/AGENT_CAPABILITY_ECOSYSTEM.md` defines:

`capability-gap proposal → market/mission evidence → role charter → duplication check → sandbox candidate → tests → independent audit → council vote → Owner ratification → shadow period → bounded activation`

This is intentionally not an unrestricted self-modifying agent loop. Agents may propose capability changes, but cannot install their own tools, access secrets, change permissions or activate external effects.

### C. Runtime service loops — implemented in source, dormant by default

| Component | Source behavior | Activation boundary |
|---|---|---|
| `RuntimeOperationsSupervisor` | Repeated watchdog evaluation, schedule polling and due retention maintenance | Requires READY host, lifecycle attachment and explicit start |
| `AgentMailboxProcessingSupervisor` | Bounded mailbox polling, round-robin worker selection, per-cycle attempt cap and cooperative stop | Requires READY host, lifecycle attachment and explicit Owner start |
| `WorkerSupervisor` | Managed worker execution with lifecycle-aware stop/drain | Explicit start and runtime readiness; dormant on construction |
| `RuntimeSupervisor` | Owner-invoked bounded execution tick; maximum batch is capped | Not a continuous background loop; no auto-polling |

The source contains actual `while` loops for the operations and mailbox supervisors. The code and documentation deliberately keep these services dormant by default. A host in `PREPARED_NOT_STARTED` is not a running institution.

### Current loop maturity

- Runtime maintenance loop: IMPLEMENTED at source level; integration and test execution remain to be verified on the exact final SHA.
- Mailbox processing loop: IMPLEMENTED at source level; integration and test execution remain to be verified.
- Worker execution loop: IMPLEMENTED as a separately managed service; pilot/operational acceptance is not established.
- Owner-supervised task tick: IMPLEMENTED as a bounded manual invocation, not continuous supervision.
- Eleven-stage institutional loop: SPECIFIED, with several connected foundations; not yet E2E-verified from discovery to learning/accounting.
- Recursive institutional improvement: governance workflow specified; no unrestricted automatic code self-modification is authorized or claimed.

## 6. Required follow-up before calling the tranche E2E verified

1. Run `scripts/verify_wi.py` on a clean checkout of the exact PR head and retain `.wi-verification/latest.json`.
2. Review every error and rerun after changes; a test file or static inventory is not a PASS.
3. Implement a Playwright browser E2E harness with isolated test data, deterministic fakes, explicit route coverage and persisted-state assertions.
4. Add differential tests for the dispatcher and scheduler invariants, preserving the dispatcher's atomic transaction design.
5. Add fault-injection tests around provider call/timeout, artifact write, ledger append, budget settlement, task transition and shutdown.
6. Add true multi-process SQLite contention tests and verify lease fencing/idempotency under races.
7. Add end-to-end checks for lifecycle command authorization, request idempotency, start/stop/drain and restart recovery.
8. Keep provider usage, euro cost, quota and invoices separate; estimates or Owner-entered evidence are not measured provider billing.
9. Independently review clearance, session identity, migrations, UI payload validation, CSRF/HTTP protections, secret handling and audit records.

## 7. Exact verification observations at audit time

- Branch: `wi/engineering-engine-bootstrap-2026-11-26`.
- Audited code SHA: `6f72ddea671ed4f3319015b7219e77462fe7a953`.
- PR #24: Draft/open/unmerged; 341 commits ahead and 0 behind its base at the initial audit comparison.
- Initial exact-head Actions run observed: `46117905043`, conclusion `failure`; job `unit-tests` returned no step summaries and no logs URL. Downloading its logs returned `404 BlobNotFound`. This does not reveal whether test assertions ran; no test PASS or assertion failure can be inferred.
- Prior run `46019430997` also exposed no steps and a missing log blob.
- No local test run was performed by this audit. **Tests remain NOT EXECUTED / UNVERIFIED.**
- `main` was not changed; no merge, runtime activation, worker/provider activation, deployment or external financial action was performed.

## 8. Authority and continuity

Use this audit with:
- `docs/WI_CONTINUATION_STATUS_2026-11-28.md` — current session handoff.
- `docs/LOCAL_VERIFICATION.md` — exact-SHA local verification runbook.
- `docs/WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md` — scheduler writers, budgets and recovery.
- `docs/WI_RUNTIME_AND_MISSION_CONTROL_INTEGRATION_ASSESSMENT_2026-11-27.md` — host, lifecycle and integration boundaries.
- `docs/INDEX.md` — current operational documentation authority.

Keep PR #24 Draft and unmerged until exact-SHA verification, browser E2E, differential scheduler/dispatcher review, recovery/concurrency tests and independent security review are complete.


## 9. Actions trigger safety follow-up — 2026-11-28

During the first part of this session, `.github/workflows/ci.yml` still had automatic `push` and `pull_request` triggers. The documentation and verifier commits consequently generated 23 workflow-run records between 07:20 and 07:24 UTC (13 `push`, 10 `pull_request`); all 23 run records concluded `failure`. The two sampled jobs returned no step summaries and no logs URL. This is not a test assertion result. Billing/allowance impact cannot be determined from the run metadata available to this audit.

To prevent further automatic hosted-run allocation, the workflow was then changed to `workflow_dispatch` only in commit `c295e45ab124b56e550f98d1fc9477de74c3ac44`. The new branch head `905a8913c07e053caff8ae15b318490e7d708a54` had no workflow run associated with it when checked. Hosted verification is now manual-only; the local runner remains the default. Do not manually dispatch Actions unless the Owner explicitly chooses to use hosted runner allowance.
