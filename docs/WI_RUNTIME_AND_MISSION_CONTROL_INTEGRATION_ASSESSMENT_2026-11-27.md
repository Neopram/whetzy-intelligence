# WI runtime and Mission Control integration assessment — 2026-11-27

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

The HTTP `POST /api/owner/runtime/supervise` handler calls `RuntimeSupervisor.run_once()` directly. In the inspected implementation, `RuntimeSupervisor.run_once()` verifies the Owner principal, request ID, batch limit, shutdown event and admission lock, but it does not require the `RuntimeHostLifecycle` state to be `READY`. Therefore the HTTP route can attempt task execution while the host lifecycle remains `PREPARED_NOT_STARTED`, bypassing the DB/ledger/process-session readiness gate that `RuntimeHostLifecycle.start()` is designed to perform.

**This is a release-blocking lifecycle integration defect.** Do not activate real provider-backed execution through Mission Control until the supervisor is gated on READY lifecycle state and shutdown is coordinated with in-flight ticks.

## 3. Shutdown and background-service wiring

`RuntimeHostLifecycle.shutdown()` stops only worker supervisors and managed services that have been explicitly attached. The factory does not attach its constructed worker pool or operations supervisor. Mission Control's `finally` block currently calls `httpd.server_close()`; it does not request runtime-host shutdown. The current worker pool is therefore dormant through the inspected HTTP wiring, and the operations poller is also dormant.

The correct next implementation must:
1. Define an explicit Owner-controlled host activation/deactivation contract.
2. Require `lifecycle.state == READY` before any task execution route can invoke `run_once`.
3. Ensure process lease acquisition and ledger integrity verification precede all execution.
4. Register every started worker/service with lifecycle shutdown before it starts.
5. Track synchronous in-flight supervisor ticks as managed work so shutdown waits for/cancels them cooperatively before closing the process lease.
6. Ensure Mission Control server shutdown invokes bounded lifecycle shutdown and records incomplete drains.
7. Keep background worker-pool start opt-in and separate from the existing one-tick Owner action until independently accepted.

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

## 5. Production-readiness classification

- **Implemented, statically verified:** task planning primitives; authenticated agent runtime; bounded owner tick; durable supervisor progress; worker-pool implementation; runtime lifecycle state machine; operations supervisor implementation; local Mission Control HTTP server; UI and backend literal route overlap.
- **Constructed but dormant/conditional:** background worker pool; operations poller; external model adapters; protected artifact/context services; optional research provider tool.
- **Not demonstrated:** successful provider-backed model call in this environment; a full Mission Control-to-agent-task round trip; worker-pool start/stop through Mission Control; full route contract coverage; clean bounded shutdown during an in-flight HTTP supervisor tick; production deployment.
- **Must fix before execution enablement:** lifecycle READY gate on `/api/owner/runtime/supervise`; lifecycle registration and bounded shutdown coordination for any activated background service.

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
