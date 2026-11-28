# MissionStore consumer and shared SQLite contract audit — 2026-11-28

## Scope

Continuation of the MissionStore atomicity remediation in PR #25. This tranche checks the principal runtime wiring and the two independent task writers that consume the mission/ledger database. It is a source-level audit; no test execution or production database operation is claimed.

## Confirmed runtime wiring

In `src/wi/runtime_host.py`, the production host constructs `EventLedger`, `MissionStore`, `TaskScheduler`, `MissionPlanDispatcher` and `OwnerSessionAuthority` against the same host database path. The runtime host also injects the same `MissionStore` instance into `AgentRuntime` and other mission-aware services.

`MissionStore` already normalizes its path with `Path.resolve()` and rejects a different `EventLedger.database`. Its create, approval and transition operations use `BEGIN IMMEDIATE` and append through `EventLedger.append_in_transaction()`. Authenticated approval verifies the Owner session using the active transaction connection.

## Newly found consumer-contract gaps and remediation

### TaskScheduler

Before this tranche, `TaskScheduler.__init__` accepted an arbitrary database path without checking that it matched either `EventLedger.database` or `MissionStore.database`. Its enqueue path then read the mission from `MissionStore`, opened its own database transaction, revalidated the parent mission row there, and appended an event using that same connection. A split configuration could therefore read mission state from one file and attempt queue/ledger writes against another.

Remediation in `src/wi/scheduler.py`:
- Resolve the scheduler, ledger and mission database paths.
- Reject initialization unless all three paths are identical.
- Preserve the existing in-transaction parent mission/dependency revalidation.

Regression in `tests/test_scheduler.py::test_scheduler_rejects_split_database_contracts` checks both a scheduler-vs-mission path mismatch and a scheduler-vs-ledger mismatch.

### MissionPlanDispatcher

Before this tranche, `MissionPlanDispatcher` accepted a database path independently of `EventLedger.database`, despite writing mission approval, mission state, task rows and ledger events through one connection. A mismatch could violate the atomicity assumption or fail late during dispatch.

Remediation in `src/wi/mission_plan_dispatcher.py`:
- Resolve the dispatcher and ledger paths.
- Reject initialization unless both paths are identical.
- Keep the existing single-transaction dispatch behavior unchanged.

Regression in `tests/test_mission_plan_dispatcher.py::test_dispatcher_rejects_ledger_on_a_different_database` verifies fail-closed construction.

## Current source-level test inventory

- `tests/test_missions.py`: 14 test methods.
- `tests/test_scheduler.py`: 39 test methods.
- `tests/test_mission_plan_dispatcher.py`: 12 test methods.

These are source inventories only. All tests remain **AUTHORED — NOT EXECUTED** on the candidate SHA. They must not be reported as passing.

## Remaining work — not closed by this tranche

1. Complete a repository-wide inventory of every SQLite database path, connection factory, schema initializer, table/index/trigger and migration in all WI subsystems.
2. Trace every MissionStore consumer, distinguishing read-only projections from domain writers; verify all transaction participants use the same canonical database.
3. Extend the historical migration matrix beyond ResourceBudgetLedger, TaskScheduler and ActionReconciler. MissionStore's current constructor creates base tables but has no explicit additive migration contract; supported legacy mission schemas must be identified before any schema change.
4. Review the dispatcher and scheduler for behavioral parity beyond shared database identity: payload validation, assignment constraints, dependency rules, idempotency, approval replay, retry/lease state and audit event semantics.
5. Add multi-process tests for mission creation, approval/revocation, transition, task enqueue, dispatch and scheduler claims. Existing thread tests are not substitutes.
6. Inject failures at domain-write, ledger-append and commit boundaries for every cross-table operation; separately test abrupt process termination and recovery.
7. Run the exact-SHA verifier only in the approved local environment and retain command, environment, logs, exit code and SHA.

## Acceptance and safety

- G1-05 remains **IN_PROGRESS**.
- No acceptance control is promoted based on authored tests.
- No GitHub Actions run was triggered; no tests were executed in this tranche.
- PR #25 remains OPEN / DRAFT / unmerged.
- No change to `main`, deployment, runtime/worker/provider activation, paid spend, Whetzy write access, external publication or financial operation occurred.
