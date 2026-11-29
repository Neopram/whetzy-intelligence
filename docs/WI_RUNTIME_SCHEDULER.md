# WI Durable Task Scheduler — contract

Module: src/wi/scheduler.py. This is a durable queue and lease manager, not an agent executor.

## Current behavior
- A task can enter the queue only if its parent mission is already QUEUED in MissionStore. The mission store enforces the exact-action owner approval record when required.
- Tasks are assigned to a specific agent identity and required skill.
- A worker claims its oldest queued task with an atomic SQLite write transaction and receives a bounded lease.
- Only the lease owner can heartbeat, checkpoint, fail or complete the task.
- Heartbeats, checkpoints, failures and acceptance outcomes are written to the event ledger with the runtime generation supplied by the caller.
- Checkpoints store an artifact reference and checksum, not raw model context.
- Completion requires an independent evaluator, evidence references and a passing acceptance result.
- Failures are retried only up to max_attempts (1–10); expired leases are requeued or failed at the attempt limit.
- Only the configured owner can cancel a queued or running task.
- Task payloads reject secret-bearing keys and are capped at 32 KiB. Error and cancellation metadata must be short machine codes.

## Reconciliation release contract

- Expired leases with mission-scoped `IN_PROGRESS` or `UNCERTAIN` external actions enter `BLOCKED_RECONCILIATION`; they are never blindly requeued.
- The configured owner can explicitly cancel a blocked task with evidence, or explicitly requeue it after all mission-scoped actions are terminal, evidence is supplied, and the bounded attempt budget remains.
- Owner requeue changes queue eligibility only. It does not call a model, invoke a tool, or replay an external action; a later worker claim is a separate operation under the normal runtime and policy gates.
- Legacy action rows without mission scope are handled conservatively and prevent requeue while unresolved.


**Authentication boundary:** these service methods enforce equality against the configured `owner_id`; they do not authenticate a human. Any production/API integration must derive the owner identity from a verified owner session or equivalent trusted authentication context and must never accept a client-supplied `owner_id` as proof. The owner channel and scheduler are storage/service primitives, not standalone authentication endpoints.

## Required integration before production
- Authenticate runtime sessions and bind agent identity, model/runtime generation and session to a trusted principal before claim or any task action.
- Run deterministic policy checks before a worker receives task data or invokes a tool.
- Add data-class authorization, resource quotas, cancellation propagation and process supervision.
- Encrypt sensitive task artifacts at rest and enforce artifact access controls.
- Add idempotency and crash recovery tests across process restarts and concurrent workers.
- Implement actual model/tool adapters separately; the scheduler never executes a model or tool itself.

## Safety boundary
A lease is not permission to use a tool. Skill fit, rank, office position and mission assignment do not grant capabilities. The scheduler is not an authentication or authorization system.


## Per-attempt lease fencing — 24 November 2026

Task claims now receive a fresh unguessable lease capability. Heartbeat, checkpoint, submit-for-review, completion and failure require that exact token and bind their SQL state transition to the current task status, agent, token and unexpired lease. A worker from an expired attempt cannot mutate a later attempt even when the same agent ID reclaims the task. Reaper, cancellation and Owner reconciliation clear the token. Ordinary task reads redact it; only the claim response returns the capability to the worker.

The schema migrates existing SQLite task queues by adding the nullable lease-token column. Tests now cover stale-worker rejection after the same agent reclaims an expired task. Twelve scheduler tests are authored; NOT EXECUTED. This does not yet cancel in-flight provider calls or prove process-restart recovery under fault injection.


The runtime execution path now forwards the exact claim capability returned by `claim_next` into `submit_for_review` and failure transitions. This keeps the AgentRuntime adapter compatible with the fenced scheduler contract. The lease token is not written to artifacts or ledger payloads. This integration is source-verified only; local tests remain deferred.


## Repository-wide call graph and integration review — 2026-11-27

A static scan of all 137 Python modules under src/ at the reviewed PR head found these production construction and call paths:

- RuntimeHost constructs the sole production TaskScheduler and injects it into AgentRuntime and ScheduleRegistry.
- AgentRuntime calls claim_next, get, submit_for_review, fail and review_submission. The reviewer identity is verified from the live runtime session; caller-supplied labels do not establish reviewer authority.
- ScheduleRegistry calls enqueue and get while dispatching scheduled occurrences. Its deterministic task ID makes a retry after an interrupted enqueue idempotent.
- Mission Control calls owner_release_after_reconciliation through the Owner-only POST /api/owner/tasks/reconcile-expired route.
- TaskScheduler.complete remains protected at its service boundary, but no production caller was found in the repository-wide scan. Do not treat it as the active acceptance path.

Two adjacent paths must not be mistaken for TaskScheduler callers:

- MissionPlanDispatcher inserts tasks directly into task_queue inside the same SQLite transaction as mission approval, mission transition and ledger events. This is a deliberate atomic-dispatch path, not a call to TaskScheduler.enqueue. Its plan validation, dependency ordering and assignment checks must remain covered by dedicated tests because it is a second task_queue writer.
- Mission Control's marketplace deliverable review route calls MarketplaceDeliverableAssurance, not TaskScheduler.review_submission.

The earlier "Required integration before production" checklist above is a historical baseline. The current runtime host injects authenticated sessions, policy, cancellation, protected artifacts/context and ResourceBudgetLedger. The latest continuation adds explicit Owner action and budget recovery endpoints; these are documented in WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md. All code and tests remain pending execution on the exact final SHA.


## Recovery hardening — 28 November 2026

- Owner requeue is now blocked while the task has any `RESERVED` primary resource-budget reservation, or while any `RESERVED` auxiliary reservation is correlated to that task or its parent mission. Reservation closure must precede restoring queue eligibility; action status alone is not sufficient.
- The reservation checks and queue transition execute under the same `BEGIN IMMEDIATE` transaction. A missing budget table is tolerated for legacy/minimal databases; when the canonical tables exist, unresolved rows fail closed.
- The authenticated Owner release path verifies the durable Owner session using the same active SQLite write transaction as the queue transition. Concurrent session revocation therefore serializes before or after the release rather than racing between verification and mutation.
- New regression cases cover primary and auxiliary reservation gates, successful requeue after both settle, transaction-bound Owner session verification and rejection of a revoked session. They are authored but NOT EXECUTED.
- These controls do not independently validate the contents of `evidence_refs`; those remain Owner-provided references. Exact-SHA tests, multi-process concurrency/fault injection and independent review remain required.


## Queue-writer parity and parent-state fencing — 28 November 2026

- `TaskScheduler.enqueue` retains its early MissionStore precheck for fast rejection, but now re-reads the persisted parent mission status and department inside `BEGIN IMMEDIATE` before inserting. Dependency existence and same-mission membership are checked under that same write lock.
- `MissionPlanDispatcher` remains the deliberate second `task_queue` writer because it atomically commits the mission approval, mission transition, task batch and ledger events. Its generated task payloads now pass the same `_validate_task_payload` secret-bearing-key validator used by `TaskScheduler.enqueue`, are capped at 32 KiB, and use a bounded non-empty assigned principal ID.
- Added regression coverage for a stale pre-read mission status (the persisted mission is already CANCELLED) and for a failure in the direct dispatch payload validator rolling back mission approval and every task insert.
- These source changes reduce the semantic gap between the two writers. They do not prove complete differential equivalence for all enqueue inputs, nor do they replace multi-process SQLite race and fault-injection tests. New tests are authored, NOT EXECUTED.


## SQLite concurrency and schema startup — 28 November 2026

- `EventLedger`, `TaskScheduler`, `MissionPlanDispatcher`, `ResourceBudgetLedger` and `ActionReconciler` now acquire `BEGIN IMMEDIATE` around schema creation and additive-column inspection/ALTER operations. This serializes concurrent process startup so two initializers cannot both observe a missing column and race to add it.
- Budget reservation and settlement paths already use `BEGIN IMMEDIATE`; the new eight-thread regression asserts that three 30-unit reservations, and only three, fit a 100-unit limit, with the ledger recording exactly three reservation events.
- An eight-caller same-idempotency-key regression asserts one reservation row and one ledger event while all callers receive the existing RESERVED result.
- A six-thread legacy-schema startup regression asserts that the `actual_is_estimate` additive column is installed exactly once on both primary and auxiliary reservation tables.
- A two-thread scheduler claim regression asserts exactly one caller receives the task lease and the attempt counter increments once.
- Authenticated action reconciliation now verifies the Owner session using the same `BEGIN IMMEDIATE` connection that reconciles the external action and its auxiliary reservation; a regression observes that verification occurs inside the active transaction.
- All new tests are authored, NOT EXECUTED. The target host's actual WAL/filesystem behavior, process-kill recovery and exact-SHA suite remain unverified.


**Additional reconciliation-auth fence — 2026-11-28:** `ActionReconciler.resolve_authenticated` now passes the Owner session authority into the reconciliation operation and verifies it on the same active `BEGIN IMMEDIATE` connection used for action status, auxiliary budget disposition, reconciliation record and ledger writes. This closes the session-revocation race for action reconciliation as well as scheduler release. A regression asserts that the verifier receives an active transaction; authored, NOT EXECUTED. Owner-authenticated history reads are still separate read paths and require a distinct revocation/privacy review.


**SQLite backup/restore regression authored — 2026-11-28:** `tests/test_resource_budgets.py` now creates a committed reservation in the live WAL database, uses Python SQLite's online `Connection.backup()` API to create a backup and restore copy, then checks `PRAGMA integrity_check`, the restored reservation, its audit event and the ledger hash chain. This is a regression test only; it has NOT BEEN EXECUTED and does not provide an operational backup schedule, retention policy, off-host copy, encryption-at-rest proof or restore drill.
