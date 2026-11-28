# SQLite private in-memory database audit — 2026-11-28

## Scope and evidence boundary

This is a source-level continuation audit on PR #25, branch `integration/wi-single-release-2026-11-28`. The code changes in this tranche are pinned to source HEAD `0ad858fef20353cb850ee408147bfd490b0b6781`.

The review used the complete 528-file PR patch to locate explicit `:memory:` connection literals, then fetched and inspected the relevant source files and constructors. This is not yet a complete runtime inventory of every SQLite database owner in the repository: untouched files outside the PR diff, indirect connection factories, dynamically constructed paths, and runtime-only configuration still require a repository-wide exact-SHA scan and reconciliation.

No tests, scripts, migrations, Actions workflows, runtime services, workers, providers or financial operations were executed.

## Direct `:memory:` occurrences found in the PR diff

| Location | Use | Assessment |
|---|---|---|
| `src/wi/financial_recovery.py::create_encrypted_backup` | `target=sqlite3.connect(":memory:")`; a single in-memory target receives `source.backup(target)` and is serialized before that same connection closes | Intentional and connection-local; no evidence of cross-connection schema loss |
| `src/wi/financial_recovery.py::preview_restore` | `restored=sqlite3.connect(":memory:")`; the same connection deserializes and runs integrity/schema checks before closing | Intentional and connection-local; no evidence of cross-connection schema loss |
| `tests/test_ledger.py` | Asserts that EventLedger rejects `:memory:` | Expected negative regression |
| `tests/test_learning_memory.py` | Asserts that LearningMemory rejects `:memory:` | Expected negative regression |

The private in-memory database is scoped to one SQLite connection. The two production occurrences in FinancialRecoveryControlPlane keep each operation on one connection; they must not be mechanically replaced with file-backed storage.

## Existing file-backed protections verified

- `EventLedger` rejects the literal `:memory:`. Its initializer and operational methods open independent connections, so private in-memory state cannot persist across its lifecycle.
- `LearningMemory` rejects `:memory:` and enforces the same resolved database path as EventLedger.
- `AgentMailbox` rejects `:memory:` and uses a persistent connection factory.
- `KnowledgeStore` enforces the same resolved database path as EventLedger.
- `MissionStore` enforces the EventLedger database contract; scheduler and dispatcher now enforce their corresponding shared-database contracts.
- `AgentMemoryIndex` and `ContextRegistry` require the same database as EventLedger; the EventLedger file-backed contract prevents the private-memory configuration from being used through that dependency path.

## Confirmed constructor gaps remediated

Two independent stores retained the literal database string and opened a connection during initialization plus fresh connections in later operations, without rejecting the private `:memory:` sentinel:

1. `CommercialCatalogService` in `src/wi/commercial_catalog.py`.
2. `CommercialOrderService` in `src/wi/commercial_orders.py`.

Both constructors now fail closed with a clear `ValueError` when passed `:memory:`. Regression methods were added to `tests/test_commercial_catalog.py` and `tests/test_commercial_orders.py`, respectively.

Source commits:
- `39bb3007499b05520e6cc590601a01f94f2e9643` — CommercialCatalog guard.
- `e5e0b7d837fafddf295d49d8964ede890423ff6d` — catalog regression.
- `6280990725c3b226a6ae37f403184f899b5df00b` — CommercialOrder guard.
- `0ad858fef20353cb850ee408147bfd490b0b6781` — order regression; exact source HEAD for this tranche.

The four regression/source changes are authored but NOT EXECUTED.

## Dependency-protected candidates reviewed

- `AccountingControlService` and `AccountingChartTemplateRegistry` share the `DoubleEntryBook` database; the inspected DoubleEntryBook constructor already rejects `:memory:`. Their effective configuration is therefore blocked by the dependency contract, although an explicit local guard could improve error locality.
- `AQILExperimentRegistry` shares its database with `InstitutionalMarketDataCatalog`; the inspected constructors resolve the supplied path to a filesystem path before connecting. A literal `:memory:` is therefore not passed to SQLite as the private-memory sentinel in these constructors.
- `AQILPaperPortfolio`, `AQILResearchPipeline`, `AQILRiskGovernance`, and `InstitutionalMarketDataCatalog` similarly resolve their database path before opening SQLite connections. This is filesystem-path behavior, not support for SQLite's private-memory database.

These are source observations, not proof of all call paths or of production database correctness.

## Remaining audit work

1. Complete the AST inventory against a frozen exact SHA in the approved local environment and inspect every connection site, including aliases, imported connect functions, factories, test-only connections and dynamic path construction.
2. Enumerate every service constructor that stores a raw database string and opens multiple connections; confirm whether it has an explicit file-backed guard or a dependency that enforces one.
3. Reconcile WI operating, Founder Personal and AQIL databases, including all consumers and any intentional one-way projections.
4. Trace all independent domain writers and verify domain mutations, audit records, idempotency records and Owner authorization share the intended transaction.
5. Expand historical schema fixtures to every discovered store; preserve rows, indexes, triggers, constraints and hash-chain continuity.
6. Add multi-process races and crash/audit-failure injection for mission, scheduler, dispatcher and the newly inventoried stores.
7. Execute only the approved local verification on a frozen exact SHA; preserve command, environment, logs, exit code and resulting SHA.

## Acceptance and safety

- G1-05 remains `IN_PROGRESS`.
- G1-07 remains `IN_PROGRESS`.
- G9-07 remains `NOT_STARTED`.
- No acceptance PASS is inferred from source inspection or authored tests.
- PR #25 remains OPEN / DRAFT / unmerged.
- No tests or Actions were run; no merge, deployment, runtime/worker/provider activation, paid spend, Whetzy write access, external publication or financial operation occurred.
