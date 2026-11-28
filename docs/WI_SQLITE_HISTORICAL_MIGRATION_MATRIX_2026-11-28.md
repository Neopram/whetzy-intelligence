# WI SQLite historical migration matrix — 2026-11-28

## Purpose and boundary

This matrix pins the additive legacy table shapes that are explicitly migrated by the current constructors inspected in this tranche. It is intentionally not called a complete historical production schema inventory: no central `user_version` migration registry or exhaustive archive of every WI database release was identified in the inspected paths.

All tests below are **AUTHORED — NOT EXECUTED**. They are regression specifications, not evidence that migrations have passed in a local or production environment.

## Covered constructor migrations

| Store | Legacy shape under test | Current additive migration | Preservation/idempotency assertion |
|---|---|---|---|
| `ResourceBudgetLedger` | Primary and auxiliary reservation tables without `actual_is_estimate` | Adds `actual_is_estimate INTEGER NOT NULL DEFAULT 0` to both tables | Existing primary and auxiliary reservation rows, statuses and units remain intact; second initialization leaves the schema/data unchanged |
| `TaskScheduler` | `task_queue` without `lease_token`, `depends_on_json`, `next_attempt_at` | Adds the three columns with the implementation's declared defaults | Existing queued task remains intact; new fields have expected null/empty defaults; second initialization is safe |
| `ActionReconciler` | Legacy `runtime_action_requests` with identity/status fields but without Owner reconciliation metadata | Adds `reconciled_by`, `reconciled_at`, `reconciliation_decision`, `reconciliation_evidence_ref` | Existing uncertain action remains intact; new fields are null; second initialization is safe |

Canonical regression file: `tests/test_sqlite_migration_matrix.py`.

## Startup DDL serialization inspected

The following constructors now use `BEGIN IMMEDIATE` around schema initialization/upgrade work in the candidate:

- `EventLedger._initialize`
- `TaskScheduler.__init__`
- `MissionPlanDispatcher.__init__`
- `ResourceBudgetLedger.__init__`
- `ActionReconciler.__init__`

The lock serializes concurrent writers for these initialization paths. It does not by itself prove every migration is correct for every database snapshot.

## Explicitly out of scope / gaps

- `MissionStore` currently uses `CREATE TABLE IF NOT EXISTS` for its base tables and has no explicit additive `ALTER TABLE` migration in the inspected constructor. Its legacy schema compatibility must be established separately before changing its schema.
- The full WI database history is not represented by these three fixtures. Other service constructors may contain independent schema assumptions, migrations or implicit version dependencies.
- No canonical schema version registry, complete per-release DDL manifest, production database snapshot set or migration rollback policy was established by this tranche.
- Foreign-key/index/trigger compatibility across every historical schema, large-table migration duration, disk-full rollback, locked/busy timeout exhaustion, process termination during each module's migration and real multi-process startup races for each store remain unverified.
- SQLite backup/restore test coverage remains authored but not executed; operational retention, off-host protection, encryption, restore objectives and witnessed restore drills are separate requirements.

## Required next steps

1. Inventory every WI-owned SQLite database path and every constructor that executes DDL.
2. Extract each table/index/trigger schema and all additive/transformative migrations into a versioned schema manifest; do not invent version numbers for databases that lack them.
3. Obtain sanitized fixtures from each supported historical release and add migration tests preserving rows, indexes, constraints and hash-chain integrity.
4. Add upgrade-from-each-supported-version and idempotent-restart tests, including simultaneous process startup and failure rollback.
5. Define backup/restore operations (retention, encryption, off-host copy, RPO/RTO, ownership) and execute a witnessed restore drill.
6. Run the migration matrix and full suite against the frozen exact candidate SHA in an approved local environment; retain command, environment, logs, exit code and resulting SHA.

## Acceptance

- G1-05 remains `IN_PROGRESS`.
- G9-07 remains `NOT_STARTED`.
- No acceptance PASS is inferred from authored tests.
- No database migration was run against a live WI installation; no Actions run, merge, deployment, runtime/provider/worker activation or external/financial action occurred.
