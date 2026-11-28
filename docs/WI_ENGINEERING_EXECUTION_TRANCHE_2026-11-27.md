> **Historical execution tranche notice:** This file preserves the staged implementation log and its earlier SHAs/PR snapshots. It is not the live branch status. Use docs/WI_CONTINUATION_STATUS_2026-11-27.md for the current PR head, CI state and acceptance blockers, and docs/WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md for the repository-wide integration audit.

# WI engineering execution tranche — 2026-11-27

## Scope and safety

This report records a GitHub-side inspection of the current open pull requests and the CI job metadata. It is not a production-readiness certificate. The default branch `main` was not modified. No PR was merged, rebased, force-pushed, or retargeted.

## 1. GitHub Actions runner diagnosis

The CI workflow on `feature/master-continuation-execution-program` defines a job on `ubuntu-latest` with checkout, Python 3.12, Node 20, Python compile, JSON parsing, JavaScript syntax check, and `unittest discover`.

For run `45828030664`, GitHub exposes one job (`unit-tests`) with:
- conclusion: `failure`
- runner label: `ubuntu-latest`
- `runner_id: 0`, empty runner name
- `steps: []`
- start and completion timestamps one second apart

The run is therefore not evidence of test failures: no steps are reported as executed. The exact platform/configuration cause is not established by this metadata. The Actions workflow-list endpoint was not available through the current GitHub read interface. Do not change workflow permissions, billing, runner settings, or enable self-hosted execution without owner review.

## 2. Pull-request and branch reconciliation

Current observed refs:
- `main`: `bb51d49097b9f0c00734f32b4b05570a9b5349ec`
- PR #14 head: `5b8907227e884697a60d864754e4d059f3043b33`
- PR #20 head: `916a6c7e887b3d1601d18f81725763cade89d07d`
- PR #23 head: `8eedc927f85e2b1e23e1785ce55f6a2dd0cf260d`
- PR #24 head after audit correction: branch `wi/engineering-engine-bootstrap-2026-11-26`

All listed PRs remain open Draft at inspection time. PR #24 targets the PR #14 implementation branch, not main.

### Stacked implementation line

PR #11's declared base SHA is 42 commits behind PR #10's head. PRs #12 and #13 form a declared stack after #11 and #12 respectively, while PR #14 is based on PR #13's head. This means the #11 base is stale relative to #10; it is not safe to treat the stack as independently mergeable against main.

Changed-path overlaps include:
- #8/#10: 6 paths, including README, Mission Control, tests, and all three UI shell files
- #10/#13: 9 paths, including owner auth, providers, Mission Control, tests, and UI
- #13/#14: 17 paths, including model catalog, owner auth, profiles, providers, runtime host, Mission Control, tests, and UI
- #12/#14: 9 paths, including coordination and Mission Control
- #17/#18: 2 paths, exactly the token launch agent and its tests

These overlaps require content-level reconciliation; path overlap alone does not establish conflict or safe ordering.

### PR #14 scope

PR #14 reports 298 changed files: 108 under `src/`, 114 under `tests/`, and 76 other paths. Its implementation is broad and cannot be accepted from file counts alone. The 114 test files are a concrete review inventory, not proof that all test cases execute or pass.

### PR #15 and #16

Both declare base SHA `668f17945ff281ea853a4c7cb75f42ce73c0ec92`, not PR #14's current head. Comparing that base with PR #14 head shows PR #14 is 1,999 commits ahead (297 changed paths in the compare response). Treat #15 and #16 as stale-base branches requiring ancestry and patch review; do not merge them as a simple continuation of #14.

### PR #17 and #18

#18 is the numeric-hardening follow-up to #17 and both touch the same two files. Review #18 as a patch layered over the exact #17 implementation, including its tests. Do not independently merge both into a different base without confirming ancestry.

### PR #19, #20, and #23

#19 and #20 both target main but are divergent: #20's head is 108 commits ahead and 2 behind #19's head in the comparison. They share `docs/WI_2_0_MASTER_TRANSFORMATION.md`; do not merge both without a content reconciliation.

PR #23 targets the #20 program branch but its base SHA differs from the current #20 head. The #23 head and #20 head are divergent (22 commits in one direction and 211 in the other, per GitHub compare metadata). PR #23 is not a clean fast-forward continuation of current #20. Its 91 documentation files need selective reconciliation, not wholesale merge.

## 3. PR #24 audit-tool correction

The read-only inventory initially recorded Python parse errors in per-file records but returned success unless malformed JSON existed. This could produce a false-success exit code when Python syntax was invalid.

The branch now records:
- `python_syntax_errors` as a top-level list
- `summary.python_syntax_errors`
- non-zero CLI exit status for either invalid JSON or Python syntax errors

The unit test now asserts the syntax-error count and path. These tests are authored; they have not been executed because the available Actions job has no assigned runner. No passing status is claimed.

## 4. Eight workstreams — status

| Workstream | Status | Evidence / next gate |
|---|---|---|
| 1. Actions runner | Diagnosed, unresolved | Job has runner_id 0 and zero steps; determine account/repository runner availability outside this read-only interface |
| 2. PR #8–#18 reconciliation | Initial graph completed | Exact refs, bases, changed-file counts, and overlaps recorded above; semantic patch review remains |
| 3. PR #14 exclusive scope | Inventory completed, semantic review pending | 108 source and 114 test paths; next inspect module behavior, dependencies, and route reachability |
| 4. PR #14 tests/dependencies | Not yet verified | Need reproducible Python 3.12 + Node 20 execution and module-level test mapping |
| 5. PR #15/#16 | Stale-base condition confirmed | Reconstruct their true merge bases and inspect their seven/five changed files before integration |
| 6. PR #17/#18 | Sequential overlap confirmed | Review exact patch ordering and run the two-file test suite |
| 7. PR #19/#20 | Divergence confirmed | Select canonical master-transformation document and reconcile the remaining 8 files |
| 8. PR #23 divergence | Divergence confirmed | Selectively reconcile the 91 docs against the current program branch; do not bulk-merge |

## 5. Explicit non-claims

- No test suite has been proven to pass in this tranche.
- No worker/super-agent runtime has been enabled.
- No external connector has been activated.
- No production deployment, financial operation, or Whetzy repository write has occurred.
- A branch/PR marked mergeable by GitHub is not equivalent to semantic acceptance.


## 6. Runtime activation and shutdown tranche — 2026-11-27

The implementation now adds an explicit Owner-controlled lifecycle boundary on the PR #24 branch:

- `POST /api/owner/runtime/start` invokes only `RuntimeHostLifecycle.start()`. It verifies database availability and event-ledger integrity and acquires the process session lease. It does not start the worker pool, periodic operations supervisor, provider calls, or mailbox polling.
- `POST /api/owner/runtime/stop` requests shutdown with a bounded timeout. An incomplete drain returns HTTP 503 with the current `STOPPING` state rather than claiming success.
- `RuntimeSupervisor` is bound directly to the host lifecycle. Direct callers cannot bypass the READY gate.
- The lifecycle tracks admitted synchronous supervisor ticks. Shutdown closes admission, signals cooperative cancellation, waits for admitted ticks, and only then closes the process session. If the drain deadline expires, the lease remains RUNNING and the lifecycle remains STOPPING for a later retry.
- `GET /api/runtime/status` now reports the actual lifecycle state and whether a bounded supervisor tick can be admitted; a merely attached PREPARED host is no longer represented as execution-enabled.

The worker pool and operations supervisor remain dormant by default but now have explicit Owner start/stop controls. WorkerSupervisor self-registers with lifecycle before starting; RuntimeOperationsSupervisor must be attached before start. Both remain opt-in, and no background execution begins during host activation.

Tests added/updated for lifecycle admission, direct supervisor gating, Owner start/stop HTTP contracts, incomplete shutdown drain, and process-lease retention. **These tests are authored but not executed**; GitHub Actions previously returned runner_id 0 and zero executed steps. No test-pass claim is made.


## 7. Acceptance matrix for the 13-task runtime tranche

| # | Priority item | Current disposition | Evidence / remaining gate |
|---:|---|---|---|
| 1 | Owner activation/deactivation | Implemented in branch | Explicit start/stop routes; still requires test execution |
| 2 | Lifecycle admission in supervisor | Implemented in branch | Direct supervisor calls use lifecycle admission |
| 3 | Register background services before start | Foundation implemented | Operations service already requires attachment before start; worker supervisor now self-registers with lifecycle before background start; no service auto-started |
| 4 | Bounded shutdown and in-flight drain | Implemented in branch | Active-tick counter, cooperative cancellation, timeout leaves lease open |
| 5 | Runtime state in Mission Control | Implemented in branch | Status endpoint reports lifecycle READY and tick admission separately |
| 6 | Worker pool and concurrency | Owner control surface implemented; pool remains opt-in | WorkerSupervisor requires READY host, self-registers before start, and Mission Control exposes bounded start/stop (1–3 tasks per agent); source tests authored, execution pending |
| 7 | Job errors/retries | Existing bounded behavior; review pending | Supervisor records errors and durable progress; retries/reconciliation need a full policy-to-route review |
| 8 | Planning-to-execution bridge | Partial foundation implemented | TaskScheduler now persists dependency graphs and will not lease dependent tasks until every prerequisite is COMPLETED; orchestration-to-mission approval and full end-to-end dispatch/provider roundtrip remain outstanding |
| 9 | C0–C5 effective permissions + R3/R4 exact approvals | Implemented at source level; execution unverified | Tool execution checks clearance, exact capability, approval metadata/digest/nonce/limits, quota and budget before adapter; Owner approval endpoint added. Full test run and adapter/route inventory remain pending |
| 10 | HTTP route contracts | Expanded, incomplete | Tests authored for READY gate, Owner host/worker/operations start-stop, incomplete drain, agent denial, and status; full API matrix and execution remain |
| 11 | Headquarters-to-service integration | Room inspector integrated at source level; broader HQ remains partial | Room inspector composes persisted profiles, fresh/stale presence, task queue, mission records and related ledger evidence. It remains observational; authenticated presence production, true 3D, drag/drop editing and room-scoped commands remain outstanding |
| 12 | Reproducible local verification | Blocked | No runner has executed tests; Python 3.12/Node 20 test run remains mandatory |
| 13 | Wave acceptance matrix | Updated | This table separates implemented, dormant, partial, and unproven states |

**Important:** items 1, 2, 4, and 5 are implementation-complete at source level, not verified complete. The test suite remains unexecuted. Items 3 and 6 now have pre-start lifecycle registration safeguards, but are intentionally held dormant rather than started by Mission Control. Items 7–9 and 11 remain evidence/reconciliation work, not assumed capabilities.


## 9. Explicit runtime controls and CI trigger repair — 2026-11-27

Mission Control now exposes Owner-only controls for:
- starting/stopping the runtime host;
- starting/stopping the bounded worker pool (start defaults to one task per agent; accepted maximum is three per agent);
- starting/stopping the operations loop (watchdog, schedule poller and bounded retention maintenance).

The worker pool can start only when the host is READY and `worker_execution_ready` is true. Its execution kernel still selects only eligible zero-cost model choices, requires a configured adapter, checks per-provider daily limits and reserves provider/compute resource budgets. No automatic startup occurs. The operations supervisor must be registered with lifecycle shutdown before its start method is invoked. Runtime telemetry now includes the operations supervisor state, and Headquarters exposes corresponding Owner controls.

The CI workflow now listens to pushes on `wi/**` and pull requests targeting any base branch; the previous configuration excluded this integration branch and PR base. The updated workflow did trigger runs, but the latest jobs completed with `runner_id=0`, empty runner name, zero steps and no logs. This is a runner allocation/environment blocker, not evidence that the source tests passed or failed. Repository Actions runner availability/permissions require owner-side GitHub settings or a functioning hosted runner; no billing or settings changes were made.

The tranche is not yet fully verified. Transactional plan dispatch and scheduler dependency gating are implemented at source level; C0–C5 enforcement and the R3/R4 approval path are now wired into tool execution and an Owner approval route. The complete route/tool permission inventory, broader Headquarters capabilities, local/CI test execution and provider-backed acceptance remain outstanding. Room-level read projections now consume the persisted task, mission, presence and event datasets.


## 10. Dependency-aware durable dispatch foundation

The task queue now persists `depends_on_json` (with an in-place migration for existing databases). Enqueue validates that dependencies are unique, already exist, and belong to the same mission; plans must be inserted in topological order. `claim_next()` scans queued tasks and leases only tasks whose full prerequisite set is in `COMPLETED`. Mission Control's task inventory exposes the dependency list. This closes the scheduler-level dependency bypass; the orchestration service still needs a transactional, Owner-approved plan-to-task dispatch adapter.


## 11. Reproducible local verification

Because GitHub Actions currently allocates no runner (`runner_id=0`, no steps/logs), a repository PowerShell runner is now available at `scripts/verify_wi.ps1`. From the repository root on Windows with Python 3.12 and Node 20+ installed, run:

```powershell
git fetch origin
git checkout wi/engineering-engine-bootstrap-2026-11-26
git pull --ff-only
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_wi.ps1
```

It performs Python compile, JSON validation, JavaScript syntax validation, and the complete standard-library unit/HTTP test suite. It preserves the caller's existing `PYTHONPATH`. No local verification result is claimed until the command is actually run.



## 10. Transactional orchestration-to-runtime dispatch — 2026-11-27

PR #24 now adds `src/wi/mission_plan_dispatcher.py` and wires it into the prepared runtime host.

### Implemented source behavior

- `POST /api/owner/missions/plan/propose` accepts a validated mission objective, department and task graph. It persists an immutable canonical plan document and SHA-256 digest in `mission_plans`, with mission status `AWAITING_APPROVAL`. Proposal does not enqueue tasks or start execution.
- `POST /api/owner/missions/plan/dispatch` requires the configured Owner principal and the exact stored plan digest plus a unique approval reference.
- Agent assignment is resolved from the runtime principals already provisioned by the runtime host. A candidate must hold both the mission department grant and the task's required skill grant. Caller-supplied eligibility booleans are not trusted.
- Mission approval, mission transition to `QUEUED`, all task inserts, dependency metadata, plan dispatch state and ledger events share one SQLite transaction. If any insert or audit append fails, the whole dispatch rolls back.
- Tasks are inserted in deterministic topological order and retain `depends_on` metadata. The existing scheduler leases downstream tasks only after all prerequisite tasks reach `COMPLETED`.
- Repeating the same dispatch with the same approval reference is idempotent. A different approval reference cannot redispatch an already-dispatched plan.
- Dispatch only enqueues durable tasks. It does not start the runtime host, workers, provider calls, or task execution.

### New regression tests authored

`tests/test_mission_plan_dispatcher.py` covers inert proposal/digest binding, Owner-only approval, successful dispatch, idempotent replay, dependency blocking, missing principal skill, and rollback of approval plus all tasks when a ledger append fails.

### Verification status and limitations

These tests have not been executed. The GitHub Actions runner allocation issue remains unresolved, and the local PowerShell verification script has not yet been run. The API routes are source-integrated but still require HTTP contract tests with an attached prepared runtime host. This is not a claim of end-to-end operational readiness or production execution.



### HTTP integration coverage update

A Mission Control HTTP contract test now exercises unauthenticated rejection, Owner proposal, digest-tampering rejection, and successful digest-bound dispatch against the attached dispatcher. The existing comprehensive Mission Control runtime fixture is preserved; the new test extends its runtime-host dictionary rather than replacing other test services. These tests remain authored but unexecuted pending a GitHub runner or local verification.



### Final source-snapshot correction — 2026-11-27

The dispatcher now also enforces Owner identity inside the service boundary for plan proposals (the HTTP layer independently verifies the Owner principal). Proposal and dispatch inputs are bounded; the approval endpoint accepts only a 64-character lowercase SHA-256 digest and bounded mission/approval identifiers.

The Mission Control fixture test now extends the existing runtime-host service dictionary rather than replacing it, preserving the other service fixtures used by the existing HTTP suite.

Latest observed PR #24 snapshot:
- head: `981f60e9b9fd0b5dfc06329bb56470af34b347a4`
- base: `5b8907227e884697a60d864754e4d059f3043b33`
- 24 changed files; +1,640 / −61
- open Draft; GitHub reports mergeable, state `unstable`
- `main` remains `bb51d49097b9f0c00734f32b4b05570a9b5349ec`

The Actions job for this exact head (`45977830922`) reports `runner_id=0`, empty runner name and zero steps. It did not execute checkout, compile, or tests. No tests have been executed and no passing result is claimed.


## 11. Executable C0-C5 clearance crosswalk — 2026-11-27

### Model separation

Clearance and risk are independent dimensions:
- **C0-C5** answers what classified compartments and information an identity may access.
- **R0-R5** answers the inherent risk of the requested action.
- A runtime tool action must pass both checks, plus its existing exact capability grant, quota, Owner approval (where required), resource budget and idempotency controls.
- Rank, title, declared profile clearance and skill evidence do not grant permissions.
- Agent principals may hold C0-C4 only. C5 and `OWNER-RESERVED` are non-delegable.

### Compartment minimums

| Compartment | Minimum |
|---|---:|
| PUBLIC | C0 |
| KNOWLEDGE / KNOWLEDGE-SOURCE | C1 |
| CORE, WHETZY, GROWTH, RESEARCH, FINANCIAL-RESEARCH, VENTURES, CORE-RESEARCH, MARKET-RESEARCH, MISSION-METADATA, RISK-METADATA, SECURITY-METADATA, OPERATIONS, CREATIVE, DATA, ACADEMY | C2 |
| GLOBAL, AUDIT, WHETZY-AUDIT, FINANCIAL-AUDIT, GLOBAL-AUDIT, TREASURY-READ, GLOBAL-COMPLIANCE, GLOBAL-SECURITY | C3 |
| COUNCIL-SECRET | C4 |
| OWNER-RESERVED | C5; Owner only, never an agent grant |

### Action risk minimums

| Action risk | Minimum clearance |
|---|---:|
| R0 | C0 |
| R1 | C1 |
| R2 | C2 |
| R3 | C3 |
| R4 | C4 |
| R5 | C5 / prohibited to agents |

The effective requirement is the higher of the compartment and action-risk minimums. A high clearance level does not imply access to a compartment: explicit membership is also required. Existing policy behavior remains in force: R3/R4 require one-time exact-action Owner approval; R5 and FGT-reserved financial, custody, production and authority actions remain denied to agents.

### Runtime enforcement implemented

- New `src/wi/clearance.py`: validated clearance levels, explicit compartment grants, independent risk crosswalk, unknown-compartment default deny and non-delegable C5.
- `AgentPrincipal` now carries immutable `clearance_level` and explicit `compartments`; default is C0 with no compartments.
- `runtime_principals.json` requires `clearance_level` and `compartments` for any enabled principal. The runtime host rejects missing, unknown, under-classified or C5 assignments. The current manifest remains empty; no agent has been activated by this change.
- `AgentRuntime.execute_tool` evaluates clearance before idempotency reservation, capability authorization, budget reservation or adapter invocation. Denials are recorded as `security.clearance.denied` events in the append-only ledger.
- New Owner-only `GET /api/owner/runtime/clearance` inventory reports the active principals, compartments, registered tool classifications and the two separate crosswalks. It does not expose credentials or grant permissions.
- C5, unknown compartments and R5 are default-deny.

### Regression coverage authored

`tests/test_clearance.py` covers independent risk/clearance, compartment membership, unknown compartment, R5, C5 non-delegation and under-classified compartment rejection. `tests/test_runtime.py` covers denial before adapter invocation and ledger evidence. `tests/test_mission_control.py` covers the Owner-only inventory response.

### Verification status

Tests are authored but not executed. GitHub Actions still reports runner allocation failure before any steps start; local Windows verification has not yet been run. No runtime principal has been activated and no tool/provider operation was started.


### Compartment catalog reconciliation

The executable compartment catalog was cross-checked against every `compartment` in `config/departments.json` and every declared `clearance.compartments` entry in `config/agents.json`. All 25 distinct declared identifiers now have an explicit classification; unknown identifiers remain default-deny. A regression test guards this catalog coverage so new departments or proposed profile compartments cannot silently bypass classification.


### PR snapshot after clearance tranche

- PR #24 head: `115f001ec90f74de40740e236a8294ff6470a347`
- Base: `5b8907227e884697a60d864754e4d059f3043b33`
- 29 changed files; +1,957 / −76
- Open Draft; GitHub reports mergeable, state `unstable`.
- `main` remains `bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- Latest Actions runs for this head (`45983201927`, `45983193421`) both failed before allocating a runner: `runner_id=0`, empty runner name, zero steps. This is not a test assertion failure, but it means no tests have run.


## 12. Classified task retries and bounded backoff — 2026-11-27

### Previous risk

The scheduler previously requeued every failed task until its attempt budget was exhausted, regardless of whether the failure was transient, a permanent policy denial, or an unknown outcome. It also made requeued work immediately claimable, allowing hot retry loops.

### Implemented behavior

- `task_queue.next_attempt_at` is added with an in-place migration for existing databases.
- Claiming only considers queued tasks whose `next_attempt_at` is null or due; claiming clears the timestamp.
- Explicit transient codes (`transient`, `transient_error`, `provider_timeout`, `provider_unavailable`, `rate_limited`, `transient_io`) receive exponential backoff: 5, 10, 20, 40… seconds, capped at 300 seconds, and bounded by the existing maximum attempt count.
- Known terminal errors (`runtime_denied`, `no_eligible_model`, `execution_cancelled`, `invalid_task_payload`, `policy_denied`) become `FAILED` immediately.
- Unknown error codes are not blindly retried; they transition to `BLOCKED_RECONCILIATION` for explicit Owner review.
- Provider `TimeoutError` and `ConnectionError` exceptions are mapped to the retryable provider classes. Unclassified exceptions remain reconciliation-required.
- The append-only task failure event records the disposition and next eligible attempt time.
- Owner reconciliation clears stale backoff metadata; it never triggers execution automatically.

### Regression coverage authored

`tests/test_scheduler.py` now covers retry budget, delay enforcement, terminal failures, unknown-error reconciliation and bounded backoff. `tests/test_runtime.py` covers provider timeout classification and ensures the retry is not immediately claimable.

Tests remain unexecuted pending runner allocation or local Windows verification.


### Updated verification snapshot after retry tranche

- PR #24 head: `9b82862959a0a4aa3a4eaf9da07b1b28a904b9f6`
- 29 changed files; +2,076 / −85
- PR remains open Draft and unmerged; GitHub reports mergeable, state `unstable`.
- Latest Actions run `45983675860` for this exact head failed before runner allocation (`runner_id=0`, empty runner name, zero steps). No source test result exists.
- Main remains unchanged at `bb51d49097b9f0c00734f32b4b05570a9b5349ec`.


### Final observed head for this continuation

- Head: `d6d21ff8179af48bd34b4d03005b0343ae68e172`
- PR #24: 29 changed files; +2,085 / −85; open Draft; mergeable=true, mergeable_state=`unstable`.
- `main`: `bb51d49097b9f0c00734f32b4b05570a9b5349ec` (unchanged).
- Actions runs `45983726542` and `45983719792` for this head both report runner_id=0, no runner name and zero steps. Tests have not executed.


## 12. End-to-end exact-action approval wiring — 2026-11-27

The previously separate R3/R4 approval primitive is now connected to the runtime invocation contract:

- AgentRuntime.execute_tool() accepts optional exact-action metadata: approval reference, one-time nonce, canonical target, scope, amount and quantity.
- All approval metadata is included in the idempotency request hash. Reusing an idempotency key with altered approval context is rejected as a different request.
- The runtime constructs the policy Action with that exact metadata. R3/R4 authorization therefore verifies the same canonical action digest, target, scope, limits, Owner approval, expiry, nonce and one-time consumption before adapter invocation.
- The prepared runtime host now exposes its policy engine to Mission Control.
- New Owner-authenticated POST /api/owner/runtime/action-approvals accepts a strict action schema and invokes approve_action_authenticated. It returns the one-time nonce and digest to the authenticated Owner. The route checks configured Owner identity; policy validation still blocks reserved financial, custody, production and authority actions.
- Regression tests were added for endpoint authentication, nonce/digest issuance and idempotency binding to approval metadata.

This is source-level wiring only. It does not activate agents, create capability grants, authorize any reserved action, or execute a tool. Tests remain unexecuted pending a functioning GitHub runner or local Windows verification.


## 13. Headquarters room-to-runtime projection — 2026-11-27

The room inspector in `ui/app.js` now joins the authenticated Mission Control datasets already loaded by the Owner dashboard:

- profile assignment by explicit room metadata or department mapping;
- fresh versus stale explicit presence events for that room;
- durable tasks by assigned agent or department;
- mission records by linked task mission ID or department;
- recent ledger events for associated agents.

This is a read projection only. The room inspector adds no fetch/mutation calls, does not start execution, and does not infer occupancy from profile assignment. `tests/test_headquarters_runtime_projection.py` protects the data bindings and the no-command boundary. The updated guide documents what is and is not operational.

Verification remains pending: tests have not executed because GitHub Actions has continued to fail before runner allocation, and local Windows verification has not yet been run.



## 14. Authenticated Headquarters presence producer — 2026-11-27

The previously standalone `PresenceService` is now attached to the explicitly prepared runtime host and exposed through `POST /api/agent/presence`.

- Requests require a verified internal AGENT session; Owner sessions and unauthenticated callers are not accepted.
- The actor identity is derived from the verified principal, never from request data.
- The principal must be present in the prepared runtime host manifest, and its runtime version must still match the registered profile.
- The request accepts only floor, room, status and optional mission identifiers. Room/status validation remains in `PresenceService`.
- The bearer token is never written to the ledger. A SHA-256 session reference is recorded instead.
- Presence is appended as `agent.location.changed` to the existing hash-chained ledger. The existing `GET /api/presence` projection consumes that event.

HTTP regression tests now cover unauthenticated denial, valid agent identity binding, runtime version binding, ledger evidence, read projection, and rejection of an authenticated agent that is not provisioned as a runtime principal.

This is a producer endpoint, not a heartbeat daemon: it does not autonomously move agents, start workers, or imply that an agent is currently executing a task. Freshness still depends on explicit events and the configured TTL. Verification remains pending until the workflow or local Windows runner actually executes the suite.


## 15. Atomic worker-to-Headquarters presence projection — 2026-11-27

Added `HeadquartersWorkerHeartbeat` as a trusted host-side adapter for the existing `WorkerSupervisor`.

- Worker status and room-presence events are appended in one SQLite transaction. If either ledger append fails, the worker heartbeat row and both events roll back.
- Status mapping is explicit: WORKING → WORKING, WORKED/IDLE → IDLE, ERROR_BACKOFF → BLOCKED, STOPPED → OFFLINE.
- Each location must be explicitly assigned to a configured floor and room; no department-based or UI-derived room inference is performed.
- Runtime versions are bound from the already-validated runtime principal manifest.
- The ledger records a one-way session reference, never a bearer token.
- Added `config/headquarters_presence_assignments.json`. Its assignments are intentionally empty. The runtime enables the Headquarters adapter only when the assignment keys exactly cover the enabled runtime principals; otherwise it retains the durable worker heartbeat adapter and reports `headquarters_presence_ready=false`.
- Added regression tests for status projection, room/version validation and atomic rollback.

This does not activate workers. The runtime principal manifest remains the authority for agent enablement, and the worker pool remains dormant until Owner-controlled lifecycle activation. Test execution is still pending.


## 16. Ejecución explícita y gobernada de mensajes de agentes

La infraestructura de comunicación ya existente (AgentMailbox, cifrado en reposo, routing por departamento, idempotencia, leases, expiración, respuestas, retención y auditoría) queda conectada a un punto de ejecución de un solo mensaje:

- POST /api/agent/mailbox/process-one resuelve el actor exclusivamente desde una sesión AGENT verificada; el cliente no puede seleccionar el ID del worker.
- El worker se selecciona por la identidad verificada y procesa como máximo un mensaje.
- El endpoint exige host en estado READY y agent_execution_ready=true; un host preparado pero no iniciado devuelve 503 sin invocar el worker.
- La sesión de ejecución se emite desde el host de confianza. El token presentado por el cliente no se reenvía al handler del modelo.
- No se crea un bucle de polling ni se inicia ningún worker automáticamente. La ejecución es explícita, individual y permanece sujeta a la autorización de arranque del runtime.
- Se añadieron pruebas HTTP para suplantación de identidad y bloqueo cuando el host no está READY.

Límite deliberado: esto no equivale a una institución autónoma ya operativa. La ejecución continua, concurrencia de workers de mensajería, revisión independiente de respuestas y evidencia de ejecución real siguen siendo gates separados. No se afirma que las pruebas hayan pasado: CI/local verification siguen pendientes mientras GitHub no asigne un runner.


## 17. Supervisor persistente de procesamiento de mensajería

Se añadió `AgentMailboxProcessingSupervisor` como servicio administrado y separado del loop general de mantenimiento:

- La construcción es inerte: no crea threads ni procesa mensajes.
- Solo puede arrancar con lifecycle `READY` y después de registrarse en el shutdown manager.
- El arranque/parada se expone mediante endpoints Owner-only `POST /api/owner/runtime/mailbox/start` y `/stop`.
- Procesa secuencialmente, con fairness round-robin entre agentes, un máximo configurable de mensajes por ciclo (por defecto 1) y espera configurable entre ciclos (por defecto 5 segundos).
- El apagado es cooperativo y `wait_stopped` informa si el thread realmente terminó; el host incluye el servicio en su drenaje de shutdown.
- Los errores de un worker quedan reflejados en el estado del servicio y no provocan un reinicio ilimitado de la tarea en curso; la política de retry/defer sigue perteneciendo a AgentMailboxWorker y AgentMailbox.
- El servicio solo se construye cuando el buzón cifrado y los requisitos de ejecución protegida están listos. No se inicia durante el bootstrap.

La activación del servicio puede provocar generación de respuestas mediante el AgentRuntime configurado; por ello requiere una acción explícita del Owner y sigue sujeta a presupuestos, clearance, risk policy y disponibilidad de modelos. No activa proveedores externos por fuera de las políticas del runtime. Se añadieron pruebas unitarias de inercia, límite por ciclo, reparto entre workers, parada, lifecycle no READY y pruebas HTTP de controles Owner.

La verificación de estas pruebas aún no se ha ejecutado. La implementación no se declara 100% verificada hasta disponer de una ejecución real de la suite y revisión de seguridad.


### Mailbox supervisor hardening follow-up — 2026-11-27
- Mailbox supervisor construction is additionally gated by `agent_execution_ready`, encrypted mailbox readiness, protected artifact storage and protected context storage.
- Direct one-message processing now requires `worker_execution_ready`, not merely a registered agent session.
- The per-cycle cap counts failed message attempts as well as successful responses, preventing an erroring first worker from causing unbounded attempts across the whole agent roster in one cycle.
- Telemetry distinguishes successfully processed messages from attempted messages and explicitly reports that model calls are possible while external actions remain disabled.


## 18. Mailbox outcome telemetry semantics — 2026-11-27

A source review found that the bounded mailbox supervisor previously incremented `processed_messages` for every non-empty worker result, including a handled `RETRY_SCHEDULED` or `DEAD_LETTERED` result. That made the success counter overstate completed replies.

The supervisor now distinguishes:
- `attempted_messages`: every message attempt that produced a worker result, plus unexpected worker exceptions;
- `processed_messages`: only results with status `ANSWERED`;
- `failed_messages`: worker-level deferrals/dead letters and unexpected worker exceptions;
- `error_count`: unexpected exceptions only (not normal retry/dead-letter outcomes).

This preserves the distinction between an expected retry outcome and an unhandled worker fault. A regression test covers a deferred result. The test is authored but has not been executed; no pass claim is made.


## 19. Validated task-linked mailbox coordination — 2026-11-27

Added optional `task_id` to the authenticated mailbox send contract. A task-linked send resolves the durable task record from the shared WI database, requires an eligible task state, validates both participants' department grants, and limits participants to the assigned agent or agents holding the independent-review/audit skill. It stores a canonical `wi-task:<task_id>` correlation ID; normal free-form mailbox correlation remains backward compatible.

Responses inherit the original task correlation. The runtime reply handler resolves the referenced task again, checks the receiving agent's scope, and adds only bounded, read-only task metadata (mission, title, department, state, assignment and required skill) to the model prompt. Task payloads are deliberately not injected as trusted instructions.

Mission Control's authenticated mailbox-send route now forwards the optional task_id. Regression tests cover successful correlation inheritance, unknown task rejection and out-of-scope recipient rejection. Tests are authored but have not been executed.


### Task-linked coordination hardening follow-up

The task participant and open-state checks are repeated inside the same SQLite `BEGIN IMMEDIATE` transaction that inserts the message. This closes the validation-to-insert race if a task is completed, cancelled or otherwise changes state after the initial lookup. The reserved `wi-task:` correlation namespace cannot be supplied without the validated `task_id` parameter, and the reply runtime independently revalidates both sender and receiver identities, department grants, task state and participant eligibility.

The mailbox test fixture was also corrected to initialize `SessionAuthority` with its required durable database argument. Tests remain authored and unexecuted.
