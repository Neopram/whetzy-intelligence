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


## Three-database boundary reconciliation — 2026-11-28

A source-level pass through `build_runtime_host()` confirms three intentionally distinct SQLite stores:

1. **WI operating store** — the caller-supplied `database`, used by EventLedger, MissionStore, TaskScheduler, MissionPlanDispatcher and the operational services.
2. **Founder personal store** — `founder_personal/founder_personal.sqlite3`, with its own EventLedger, encrypted artifact vault, portfolio snapshots and reconciliation records. The snapshot registry explicitly rejects using the operational database; the reconciliation registry checks that it shares the personal snapshot/vault database.
3. **AQIL institutional research store** — `institutional_research/aqil_market_data.sqlite3`, used by the market-data catalog, experiment registry, research pipeline, paper portfolio and risk governance. The experiment registry checks equality with the catalog database.

Founder portfolio risk analytics is a read/projection service over the Founder reconciliation registry; it does not open a separate SQLite database in the inspected implementation.

### Canonical-path consistency hardening

Five constructors already normalized or validated the effective database path and used `self.database` for later operations. Their schema initialization statements were made consistent by also using `self.database`. Source review does **not** establish a reproducible path-divergence defect from a later working-directory change: initialization occurs during construction, before such a later change. Treat this as defensive consistency hardening, not a proven production bug.

Aligned schema initialization to use the canonical `self.database` in:
- `src/wi/founder_portfolio_reconciliation.py`
- `src/wi/aqil_experiment_registry.py`
- `src/wi/aqil_research_pipeline.py`
- `src/wi/aqil_paper_portfolio.py`
- `src/wi/aqil_risk_governance.py`

This is a source-level correction only. A dedicated regression exercising relative paths plus a working-directory change still needs to be authored and run. The review does not yet establish that every WI SQLite consumer or every dynamic connection factory has been discovered.

### Remaining reconciliation work

- Inspect all remaining `sqlite3.connect` and indirect connection-factory sites, not just the named domain modules.
- Verify every cross-database read is an explicit, one-way projection with no accidental join, write-through or ledger transfer.
- Reconcile AQIL and Founder schemas, indexes and triggers against historical supported snapshots; current CREATE statements do not prove migration compatibility.
- Add and execute relative-path regression coverage, then exact-SHA migration and multi-process suites in the approved local environment.

## Independent writer audit — LearningMemory and KnowledgeRegistry — 2026-11-28

### LearningMemory: transaction boundary remediated

A source audit found a second cross-table audit gap in `src/wi/learning_memory.py`: proposal creation, review updates and Owner promotion committed domain state first, then called `EventLedger.append()` in a separate transaction. The constructor also accepted a database distinct from the ledger.

Implemented:
- Resolve and pin the LearningMemory database path.
- Reject construction unless LearningMemory and EventLedger resolve to the same SQLite file.
- Convert proposal creation, review and promotion to `BEGIN IMMEDIATE` transactions.
- Append the corresponding hash-chained audit event with `append_in_transaction()` on the same connection.
- Read review state and calculate the next promotion version inside the write transaction, serializing concurrent reviewers/promotions.
- Normalize EventLedger's file-backed path at construction so later working-directory changes cannot redirect its connections. Preserve the literal `:memory:` sentinel.

Added authored regressions in `tests/test_learning_memory.py` for split-database rejection and injected audit-append failures at proposal, review and promotion boundaries. Added a relative-path / changed-working-directory regression in `tests/test_ledger.py`. The tests are **NOT EXECUTED**.

### KnowledgeStore: nine writer paths remediated at source level

`src/wi/knowledge.py` previously accepted an EventLedger on a different database and appended audit events after independent knowledge-store commits. The nine write paths were changed to:
- Resolve the KnowledgeStore database and reject a different EventLedger database.
- Start `BEGIN IMMEDIATE` before each domain write.
- Append the matching audit event with `append_in_transaction()` on the same connection before commit.

Covered operations: source register/enable/disable, document quarantine/review, claim create/evidence attach/assessment, and publisher-perspective review.

Added nine audit-failure rollback regressions plus one split-database constructor regression in `tests/test_knowledge.py`; that module now contains 20 test methods. These tests are **AUTHORED — NOT EXECUTED**. The next verification must execute them and include multi-process races for source enable/disable, document review and claim assessment. Review duplicate-ingestion semantics and idempotent audit behavior separately; atomicity alone does not establish replay correctness.

### RuntimeHost path normalization

`build_runtime_host()` now resolves the primary database path once, before creating the operational service graph. This makes the runtime host pass an absolute primary path to EventLedger, MissionStore, OwnerSessionAuthority, scheduler and the operational services. This is a path-stability hardening; it is not evidence that every standalone constructor across the repository has a canonical-path contract.
