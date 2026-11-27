# WI runtime and Mission Control integration assessment — 2026-11-27

> **Historical source-assessment notice:** Sections 1–10 preserve earlier integration snapshots and recommendations. Sections 11–13 supersede their scheduler, action-recovery, budget and route-crosswalk observations where stated. The current PR verification gate is tracked in `docs/WI_CONTINUATION_STATUS_2026-11-27.md`.

Inspected against `feature/master-continuation-execution-program` at the source snapshot used for this assessment. This is static code-path analysis; no runtime was started and no tests were executed.

## Executive finding

WI already contains a genuine task execution kernel, an owner-invoked bounded supervisor, a dormant worker pool, and a separately dormant operations loop. It is inaccurate to describe the entire backend as merely simulated. It is equally inaccurate to call the institution continuously operational: construction, lifecycle readiness, task execution, worker-pool execution, and maintenance polling are separate states and are not all connected to the Mission Control startup path.

## 1. Execution components and their real responsibilities

| Component | Implemented behavior | Boundary |
|---|---|---|
| `orchestration.py` | Validates task plans, dependencies, cycles, acceptance criteria; deterministically selects policy-eligible specialists | Explicitly does not call an LLM, authorize tools, or execute tasks |
| `runtime.py:AgentRuntime` | Claims scheduled tasks, verifies agent sessions, checks skills/policy, selects model gateway adapter, persists artifacts/results, requests review, supports bounded tool execution | Requires a provisioned host, principals, adapters, keys, protection and budgets |
| `runtime_supervisor.py` | Owner-invoked tick; at most one task per selected agent; default endpoint batch 4, maximum 8; durable progress; no automatic replay | Explicitly says no daemon/automatic polling and `continuous_supervision=False` |
| `worker_supervisor.py` | Real background worker pool with cooperative cancellation, heartbeat, bounded concurrency (1–8), up to 32 explicitly supplied sessions | Constructed conditionally; not referenced by Mission Control request handler in this branch |
| `runtime_operations.py` | Separate watchdog/schedule/retention loop; requires READY host and lifecycle registration before start | Constructed dormant; no Mission Control call to `start()` or `attach_managed_service()` found |
| `runtime_host.py` | Builds the services, principals, tokens, worker pool, runtime supervisor and lifecycle; lifecycle start verifies DB/ledger and records process lease | Factory returns `PREPARED_NOT_STARTED`; construction itself intentionally does not start execution |

## 2. Important integration gap: prepared host versus READY host

Mission Control starts the HTTP server and, only when `WI_PREPARE_RUNTIME_HOST=true`, calls `build_runtime_host()` and `attach_runtime_host()`. The attachment response is explicitly `PREPARED_NOT_STARTED`.

The factory constructs `RuntimeHostLifecycle`, `RuntimeSupervisor`, a conditional `WorkerSupervisor`, and `RuntimeOperationsSupervisor`, but it does not call:
- `lifecycle.start()`
- `lifecycle.attach_worker_supervisor(...)`
- `lifecycle.attach_managed_service(...)`
- `operations.start()`
- `worker_supervisor.start()`

The original READY-gate defect has been addressed in the PR #24 branch: the HTTP supervise route returns 503 unless lifecycle is READY, and `RuntimeSupervisor` itself now uses lifecycle tick admission when constructed by `build_runtime_host()`. The lower-level guard prevents direct callers from bypassing the HTTP check. The Owner start route calls only `lifecycle.start()`, which verifies database/ledger integrity and acquires the process lease; it does not start background workers or providers.

The remaining release gate is test execution and review of the activation contract. The start/stop routes currently rely on idempotent lifecycle transitions and the process-session ledger events; a separate durable request-id record for lifecycle API commands has not been implemented. Do not equate this with full production readiness.

## 3. Shutdown and background-service wiring

`RuntimeHostLifecycle.shutdown()` stops only worker supervisors and managed services that have been explicitly attached. The factory still constructs the worker pool and operations supervisor dormant; neither is started by the new Owner lifecycle activation endpoint. The lifecycle now tracks active synchronous supervisor ticks, closes admission during shutdown, signals cooperative cancellation, waits for bounded drain, and leaves the process lease open when drain times out. Mission Control's `finally` block now attempts a 30-second lifecycle shutdown before closing the HTTP server. The worker pool and operations poller remain dormant.

The correct next implementation must:
1. Execute and review the new Owner activation/deactivation route contracts; add durable idempotency records for lifecycle API commands.
2. Keep the READY gate in both Mission Control and RuntimeSupervisor and verify it under concurrent HTTP requests.
3. Preserve database, ledger and process-lease checks before task execution.
4. Keep worker-pool and operations-supervisor start opt-in; attach each managed service before it starts.
5. Verify in-flight tick cancellation and bounded drain under real threaded HTTP tests.
6. Exercise graceful server shutdown and interrupted-process recovery with fault injection.
7. Keep background worker-pool start separate from the one-tick Owner action until permissions, budgets, heartbeat and shutdown are accepted.

## 4. UI-to-backend route static crosswalk

A static extraction found 131 distinct literal `/api/...` paths in `ui/app.js`. All 131 literal strings also occur somewhere in `src/wi/mission_control.py`; no literal frontend path was absent from the backend source snapshot.

The backend contains 172 exact `path == "..."` comparisons plus additional prefix dispatches. This is only a lexical crosswalk: it does not prove that the correct HTTP method, role, payload schema, service attachment, or response contract works end to end. Routes that require a prepared runtime service may intentionally return 503 when it is not attached.

Next route acceptance should be generated from the actual GET/POST dispatch branches and verified with HTTP contract tests for:
- method + path
- owner/agent role and compartment
- required/optional/forbidden payload keys
- service readiness behavior (200/400/401/403/404/503)
- idempotency and audit event
- UI caller and expected response fields

## 5. Production-readiness classification — historical baseline

- **Implemented, statically verified:** task planning primitives; authenticated agent runtime; bounded owner tick; durable supervisor progress; worker-pool implementation; runtime lifecycle state machine; operations supervisor implementation; local Mission Control HTTP server; UI and backend literal route overlap.
- **Constructed but dormant/conditional:** background worker pool; operations poller; external model adapters; protected artifact/context services; optional research provider tool.
- **Not demonstrated:** successful provider-backed model call in this environment; a full Mission Control-to-agent-task round trip; worker-pool start/stop through Mission Control; full route contract coverage; clean bounded shutdown during an in-flight HTTP supervisor tick; production deployment.
- **Implemented in PR #24, not yet test-verified:** READY gate on `/api/owner/runtime/supervise`, direct supervisor lifecycle admission, Owner start/stop routes, bounded tick drain, Mission Control status telemetry, and graceful server shutdown hook.
- **Still required before broad execution enablement:** test execution, durable lifecycle-command idempotency records, worker-pool lifecycle registration/start route, operations-loop lifecycle activation, provider-backed roundtrip, complete route contracts and permission crosswalk.

## 6. Recommended next 13-task implementation batch

1. Add a failing regression test proving supervisor execution is denied unless lifecycle is READY.
2. Add lifecycle injection/guard to RuntimeSupervisor or enforce it in the only public execution boundary with equivalent defense in depth.
3. Return a stable 503 contract while the host is prepared but not READY.
4. Add explicit Owner activation endpoint with idempotent request ID and audit event.
5. Make activation acquire the process lease and verify the event ledger before READY.
6. Register operations supervisor with lifecycle before start.
7. Register worker supervisor with lifecycle before start.
8. Add explicit separate Owner action to start the bounded worker pool; do not auto-start on HTTP server boot.
9. Track in-flight synchronous supervisor ticks for cancellation and drain.
10. Add Mission Control shutdown hook with bounded timeout and visible incomplete-drain state.
11. Add HTTP contract tests for runtime activation, supervise, status and shutdown.
12. Crosswalk all UI route literals to backend method, auth, schema and service readiness.
13. Run the full local verification script on Python 3.12 and Node 20; capture exact SHA, output and exit code before acceptance.

No production execution was started by this assessment. No secrets, providers, financial actions, or external connectors were activated.


## 7. PR #24 update — implementation state

The 2026-11-27 PR #24 branch now contains the lifecycle integration described above. Source-level changes and regression tests are present in:
- `src/wi/runtime_host.py`
- `src/wi/runtime_supervisor.py`
- `src/wi/mission_control.py`
- `tests/test_runtime_host.py`
- `tests/test_runtime_supervisor.py`
- `tests/test_mission_control.py`

The tests were authored but not executed at the time of this assessment. The statement that no workflow run was associated with the latest head is a historical snapshot and is superseded by `docs/WI_CONTINUATION_STATUS_2026-11-27.md`, which records the live PR head and latest exact-SHA Actions result. Treat implementation claims as source-reviewed, not runtime-verified, until the exact-SHA local suite passes.


## 8. Worker lifecycle registration refinement

The worker-pool constructor now accepts an optional host lifecycle. When present, both explicit `start()` and direct `run_until_stopped()` require a READY host and register the worker with lifecycle shutdown before execution. The lifecycle accepts a registered-but-dormant worker, so a shutdown between registration and thread start can mark it stopped rather than leave an untracked background process. Mission Control still does not start the pool; it remains dormant pending a separate Owner control and resource-budget acceptance.


## 9. Explicit Mission Control control surface

The Owner UI now has explicit controls for runtime host start/stop, worker pool start/stop, and operations-loop start/stop. The API enforces the configured Owner principal and READY lifecycle state. Worker start is rejected unless the host's protected artifact/context prerequisites are ready; it is bounded to one to three tasks per agent and remains subject to zero-cost model selection, adapter allowlists, daily request limits, and resource budgets. Operations are attached to lifecycle shutdown before starting.

These are opt-in controls, not automatic activation. The runtime control surface does not grant tool permissions, approve financial actions, or authorize Whetzy production writes.

## 10. CI runner diagnosis

The CI trigger exclusion was fixed: WI branch pushes and pull requests to non-main integration branches are now included. The workflow launches, but current GitHub Actions job records report `runner_id=0`, empty `runner_name`, no steps, and no downloadable logs. The workflow has not reached Python/Node test execution. Owner-side Actions runner availability/permissions must be restored before CI can provide test evidence.


## 11. Superseding integration review — scheduler, action recovery and budgets

This section supersedes earlier observations that the worker pool or action reconciler were not attached to Mission Control. Historical sections above describe the source snapshot at the time and must not be used as the current integration map.

- RuntimeHost constructs and exposes ActionReconciler with the same SQLite database and EventLedger used by AgentRuntime and ResourceBudgetLedger.
- GET /api/owner/runtime/actions/unresolved and GET /api/owner/runtime/actions/history are Owner-only.
- POST /api/owner/runtime/actions/reconcile records an evidence-backed action outcome. It never replays an action. An interrupted IN_PROGRESS record can first be marked UNRESOLVED, transitioning it to UNCERTAIN, then resolved after further evidence.
- Tool-action reconciliation and its matching auxiliary tool reservation are updated in one SQLite transaction with append-only audit events.
- GET /api/owner/resource-budgets/outstanding and POST /api/owner/resource-budgets/reconcile expose individual primary/auxiliary reservations and explicit Owner dispositions.
- An estimated settlement can be corrected to evidenced usage or released when evidence proves non-execution. A measured settlement is not silently released.
- AgentRuntime refuses task execution, tool execution and mailbox model invocation when ResourceBudgetLedger is absent. Mailbox model calls now reserve provider and compute budgets.
- Mission Control includes a recovery panel for unresolved actions and budget reservations. The Owner must choose the disposition and provide an evidence reference; there is no automatic release or replay.

The scheduler call graph was scanned across all 137 Python modules under src/. RuntimeHost is the only production constructor; AgentRuntime uses claim_next/get/submit_for_review/fail/review_submission; ScheduleRegistry uses enqueue/get; Mission Control uses owner_release_after_reconciliation. TaskScheduler.complete has no production caller. MissionPlanDispatcher is a separate transactional task_queue writer, not a scheduler caller, and remains a distinct invariant/test surface.

## 12. Current acceptance blockers

1. The new and existing tests are authored but have not run on the exact final SHA. GitHub Actions has not exposed a functioning runner/test-step result for this branch. The local Windows runbook now targets the exact PR branch and SHA.
2. The current review is source-level. It does not certify real provider usage, euro cost, invoice reconciliation, multi-process race behavior, encrypted backup restoration or production deployment.
3. The MissionPlanDispatcher direct task_queue insertion path needs its own invariant cross-check against TaskScheduler.enqueue, even though its plan dispatch is transactional and has dedicated validation.
4. Historical documents in this repository retain earlier SHAs, run IDs and incomplete integration statements. The new WI scheduler/budget recovery audit is the authoritative current map; historical snapshots should be labelled or superseded rather than silently treated as current.


## 13. UI/backend route crosswalk — 2026-11-27

A fresh static comparison of ui/app.js against src/wi/mission_control.py found 150 normalized UI API path literals. Every UI literal was present in the backend source, including the new runtime-action and resource-budget recovery routes. The backend exposes additional routes not directly used by the UI, including Agent workflows and Owner operational endpoints. This is a source crosswalk, not live HTTP proof; exact-SHA tests are still required.
