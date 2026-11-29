# WI SQLite multi-process and audit-failure continuation — 2026-11-28

## Scope

This tranche extends the existing SQLite concurrency work in the canonical release candidate. It is limited to regression coverage and evidence bookkeeping. It does not activate the runtime, workers, providers, paid infrastructure or external operations.

## New authored regressions

### 1. Independent-process budget contention

`tests/test_resource_budgets.py::test_multiprocess_reservations_cannot_oversubscribe_shared_budget` uses Python's `multiprocessing` **spawn** context, not threads. Six independent OS processes synchronize on a process barrier and attempt a 30-unit reservation against four explicit scope limits of 100 units each.

Expected assertions:
- exactly three processes reserve (90 units total);
- exactly three processes receive the expected budget denial;
- exactly three durable reservation rows and three matching `resource_budget.reserved` events exist;
- the EventLedger hash chain verifies;
- all child processes terminate within bounded joins, with cleanup/termination on timeout.

Unexpected child exceptions are returned to the parent as explicit error outcomes. The test does not silently count them as budget denials.

### 2. Reservation/audit atomic rollback

`tests/test_resource_budgets.py::test_reservation_and_ledger_event_roll_back_together_when_audit_append_fails` injects a deterministic `OSError` from the ledger append for the reservation event. It asserts that neither the domain reservation nor its audit event persists and that the pre-existing ledger chain remains valid.

This verifies the transaction boundary for this specific budget operation under an injected append failure. It is not a disk-full simulation and does not prove filesystem durability under power loss.

## Verification state

Both regressions are **AUTHORED — NOT EXECUTED**. No exact-SHA test result is claimed. They must be run on the frozen final candidate SHA with the full environment, command, logs and exit code retained.

## Acceptance impact

- G1-07 remains `IN_PROGRESS`: multi-process contention and audit rollback coverage is now authored, but provider usage evidence, real Owner-configured limits, exact-SHA execution and target-host fault injection remain open.
- G9-07 remains `NOT_STARTED`: the new bounded regression is not a production load test. Multi-host contention, hard process-kill recovery, disk-full/filesystem faults, operational backup retention/off-host protection and a witnessed restore drill remain outstanding.
- No acceptance control is promoted to `PASS` or `WAIVED`.

## Next critical checks

1. Review the spawn-based test for Windows and POSIX process semantics and ensure the project test runner imports it as a module.
2. Add/verify process-kill recovery around the real scheduler/runtime transaction boundaries, including uncertain external side effects and no automatic replay.
3. Build a historical SQLite migration matrix from all supported persisted schema shapes, not only the budget legacy schema.
4. Inject ledger and storage failures across scheduler, dispatcher, reconciliation and runtime-supervisor write paths; verify each domain mutation and hash-chain event share one atomic transaction.
5. Execute all checks only on the exact frozen candidate SHA in the approved local environment. Do not trigger hosted Actions or paid infrastructure without explicit approval.

## Safety

PR #25 remains Draft and unmerged. `main` is unchanged. No deployment, runtime startup, worker/provider activation, Whetzy repository write, financial action or external operation occurred.


## 3. Abrupt process termination inside the real reservation transaction

`tests/test_resource_budgets.py::test_process_termination_recovers_budget_transaction_at_audit_boundaries` uses spawned child processes and `os._exit` (no Python cleanup) at two points inside the actual `ResourceBudgetLedger.reserve()` transaction:

1. After the reservation insert but before the audit append.
2. After the hash-chained audit append but before the surrounding transaction commits.

For each boundary, the parent requires the child to exit with its designated crash code, reopens the database, and checks `PRAGMA integrity_check`, absence of the partial reservation, absence of the partial reservation event and a valid pre-existing ledger chain. This specifically tests SQLite rollback/recovery for these two transaction windows.

The regression is **AUTHORED — NOT EXECUTED**. It is not a host/power-loss test, service-manager recovery drill, provider transport interruption test or proof about external side effects. It does not replace the runtime supervisor's explicit uncertainty-hold/no-replay workflow.

Acceptance impact: G1-05 and G1-07 remain IN_PROGRESS; G9-07 remains NOT_STARTED. No PASS is claimed.
