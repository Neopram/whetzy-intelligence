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


## MissionStore transaction and Owner-session boundary — implemented, tests pending

The earlier source-review gap has now been addressed in the candidate:

- `MissionStore` requires its database path to match `EventLedger.database`; separate files fail closed at construction.
- Mission creation, Owner approval recording and status transitions each use `BEGIN IMMEDIATE` and `EventLedger.append_in_transaction()` on the same connection. Domain state and the hash-chained event therefore commit or roll back together.
- The authenticated approval path also requires `OwnerSessionAuthority.database` to match and calls `owner_sessions.verify(token, _connection=db)` inside the same write transaction. The revocation check and approval persistence are now serialized by SQLite's writer lock.
- Existing runtime-host construction already supplies the same database to EventLedger, MissionStore and OwnerSessionAuthority. The split-database test fixture was migrated to the shared-file contract.
- Duplicate mission IDs are checked inside the write transaction and retain the prior public `ValueError` behavior.

Regression coverage in `tests/test_missions.py` now includes injected failures at mission insert, approval insert and mission update, asserting no orphan ledger event, plus transaction-bound Owner verification, revoked-session rejection, mismatched-database rejection and the existing approval/transition contract. These tests are **AUTHORED — NOT EXECUTED**.

This closes the previously documented source-level split-write gap in the candidate implementation; it does not yet establish test-pass evidence, production database migration safety, multi-process stress results or independent review. G1-05 remains `IN_PROGRESS`.



### MissionStore concurrency regressions — 2026-11-28

Added two barrier-synchronized two-thread tests in `tests/test_missions.py`: concurrent transitions from the same initial state must yield one committed transition and one rejected stale transition with exactly one audit event; concurrent creation of the same mission ID must yield one row and one creation event. Both assert ledger-chain validity. The test module now has 14 methods. These regressions are AUTHORED, NOT EXECUTED and do not establish multi-process/host stress.


## MissionStore consumer database contract — 2026-11-28

A follow-up source audit confirmed the RuntimeHost's shared-file wiring and identified two constructor gaps in consumers that can be instantiated independently:

- `TaskScheduler` now requires its resolved path to equal both `MissionStore.database` and `EventLedger.database`.
- `MissionPlanDispatcher` now requires its resolved path to equal `EventLedger.database`.

Regression methods were added to the scheduler and dispatcher test modules. They are AUTHORED, NOT EXECUTED. The detailed consumer audit is `docs/WI_MISSION_STORE_CONSUMER_DATABASE_CONTRACT_2026-11-28.md`.

This does not complete the historical schema inventory. MissionStore still has no explicit additive migration/version contract, and other WI SQLite owners have not yet been exhaustively enumerated. G1-05 remains IN_PROGRESS.


## Static repository inventory support — 2026-11-28

`scripts/wi_engineering_audit.py` now emits a read-only `sqlite_inventory` containing AST-discovered `sqlite3.connect` calls and path expressions, literal SQL DDL/PRAGMA operations, and transaction/audit append sites. `scripts/verify_wi.py` already invokes this inventory tool. A regression fixture was added to `tests/test_wi_engineering_audit.py`.

The scanner has not been executed on this candidate. It is an index for human review, not a complete schema manifest: dynamic SQL, indirect connection factories and runtime path resolution may be missed. The migration matrix remains partial until the exact-SHA report is reviewed and every discovered store is reconciled with supported legacy snapshots.


## MissionStore additive legacy migration — 2026-11-29 (supersedes prior open item)

The prior note that MissionStore lacked an explicit additive migration is superseded. Its constructor now serializes schema creation and additive column checks under the existing `BEGIN IMMEDIATE` transaction. It adds only the known missing fields `owner_approval_required`, `approval_ref`, `updated_at`, `action_digest` and `approved_at`; missing non-additive identity columns fail closed with an explicit error instead of silently inventing data. The migration adds the mission-approval lookup index and uses explicit column lists for all new writes so pre-existing additional columns do not break inserts.

A legacy fixture now creates old-format `missions` and `mission_approvals` tables with preserved rows, initializes MissionStore, verifies the additive defaults and preserved approval row, then records a new exact-action approval and transitions the legacy mission to QUEUED. `tests/test_missions.py` now contains 15 methods; all authored, NOT EXECUTED.

This is a targeted legacy fixture, not a complete supported-release migration matrix. Other SQLite stores, indexes/triggers/foreign keys and historical production snapshots remain to be inventoried and reconciled. G1-05 remains IN_PROGRESS; no acceptance PASS is inferred.


## MissionPlanDispatcher additive legacy migration — 2026-11-29

MissionPlanDispatcher now performs its own additive `mission_plans` schema migration inside its existing `BEGIN IMMEDIATE` constructor transaction. It preserves the required identity/data columns and adds the optional `approval_ref`, `created_at` and `updated_at` fields with safe defaults. Missing non-additive identity columns fail closed. The unique mission/digest index is recreated idempotently. This is separate from MissionStore's `missions` / `mission_approvals` migration and does not replace the requirement that MissionStore be initialized for dispatch operations.

Added a legacy fixture containing a pre-migration `mission_plans` table and one persisted plan. The regression verifies row preservation and additive defaults after constructor initialization. Test module inventory is updated in the handoff; tests are AUTHORED, NOT EXECUTED. The wider WI historical schema matrix remains incomplete.


## SQLite engineering scanner alias coverage — 2026-11-29

The read-only AST inventory now recognizes both module aliases (`import sqlite3 as sql; sql.connect(...)`) and imported connect aliases (`from sqlite3 import connect as open_db; open_db(...)`). Connection records identify the binding form while retaining the original database expression and source line. Added a dedicated regression for both patterns.

This closes a false-negative class in the static inventory, not the broader limitation that dynamic factories, runtime path indirection, C extensions and other SQLite-compatible drivers may not be recognized. Scanner and tests remain AUTHORED / NOT EXECUTED.


## Transactional schema bootstrap and legacy-shape validation — 2026-11-29

The following WI-owned stores now serialize constructor-time schema work with `BEGIN IMMEDIATE`, validate required legacy columns before dependent indexes are created, and fail closed on unknown/incompatible historical layouts rather than silently proceeding:

- `AgentMemoryIndex`: required index identity/provenance fields validated; the two known additive claim/contradiction columns are migrated; append-only triggers and scoped/event lookup indexes are installed in the same transaction.
- `LearningMemory`: all three tables are validated; missing required columns abort the entire initialization transaction; proposal/review/version lookup indexes are installed atomically.
- `SessionAuthority` and `AgentRuntime`: session, revocation, signing-key, run, provider-usage, mailbox and action-request schemas are validated; the known `runtime_action_requests.mission_id` addition remains additive; mailbox status index is installed after validation.
- `ArtifactVault`: protected artifact, audit outbox, filesystem recovery and review-grant tables are validated; known `legal_hold` addition remains additive; triggers and indexes are installed without `executescript` implicit-commit behavior.
- `TaskScheduler`: queue, submission and lease-reconciliation schemas are validated after the known lease/dependency/retry additions; claim index is installed after validation.
- `RuntimeOperationsSupervisor`, `RuntimeAdministration`, `RuntimeKeyRotationCoordinator`, `RuntimeSupervisor` and `RuntimeWatchdog`: constructor DDL now runs inside explicit write transactions; maintenance, outbox, rotation, supervisor and watchdog schemas fail closed when required legacy columns are absent.
- `RuntimeHost`: process-session schema is validated after the known additive `process_id` migration and before interrupted-session recovery.

New targeted regressions cover incompatible legacy layouts and DDL rollback for AgentMemoryIndex, LearningMemory, SessionAuthority and ArtifactVault. Tests are authored, NOT EXECUTED. These changes do not claim a complete historical production snapshot matrix: foreign-key/trigger parity, real supported release snapshots, multi-process startup races and exact-SHA fault injection remain for the final local verification phase.


## Repository-wide executescript transaction fence — 2026-11-29

A full source inventory of the 126 Python modules under `src/wi/` changed in the integration PR found 48 modules using SQLite `executescript` for schema bootstrap. The scripts now start with explicit `BEGIN IMMEDIATE;` so SQLite's implicit pre-script commit does not leave their DDL outside a transaction. The second InstitutionalGovernance trigger script was converted to two individual `db.execute` calls so it cannot implicitly commit the first schema transaction or the additive `owner_ratified_at` migration.

Covered modules: Accounting (book, chart templates, controls, document registry, period close, policy registry); Agent Economy (core and policies); AQIL experiment/paper/research/risk; Asset Development/Lifecycle/Registry/Review; Channel Governance; Commercial Catalog/Evidence/Orders/Reconciliation; Customer Success; Experiment Governance; External Provider Registry; Founder Portfolio Reconciliation/Snapshots; Institutional Governance/Market Data; Knowledge; Mailbox; Marketplace Deliverable Assurance/Job Contracts; Opportunity Registry; Prototype Dossier; Release Readiness; Review Authorities; Subscription Operations; Tax Obligations; Token Contract Specs/Disclosures/Launch/Paper Market/Participation/Readiness/Readiness Reviews/Tokenomics; Treasury Compartments; Venture.

Added a static source regression in `tests/test_sqlite_migration_matrix.py` that enumerates these 48 modules and asserts every recognized `executescript("""...")` starts with `BEGIN IMMEDIATE;`. This is a structural guard, not proof of historical schema compatibility, foreign-key correctness, or runtime transaction behavior. All tests remain AUTHORED / NOT EXECUTED.


## Remaining direct-DDL stores and JARVIS authority audit — 2026-11-29

The second pass found constructor-time direct `CREATE TABLE` statements that were not covered by the `executescript` inventory. Added explicit `BEGIN IMMEDIATE` around schema bootstrap in `FinancialRecoveryControlPlane`, `InstitutionalGraph`, `DecisionJournal`, `OpportunityRegistry`, `ExecutiveAuthority`, `QuotaManager` and `InferenceUsageLedger`.

A separate domain/audit split was found in `ExecutiveAuthority._record`: it inserted the local JARVIS audit row and then called `EventLedger.append` in a separate transaction. It now verifies the live Owner token on the same connection inside `BEGIN IMMEDIATE`, inserts the authority audit row, and appends the hash-chained ledger event with `append_in_transaction`. Constructor wiring now rejects split databases between ExecutiveAuthority, OwnerSessionAuthority and EventLedger. Added regressions for audit rollback and the shared-database contract.

Test source inventory: `tests/test_executive_authority.py` 9 methods; all AUTHORED / NOT EXECUTED. The 48-module executescript static guard remains in place. This closes the identified direct-DDL initialization and JARVIS audit split gaps; other non-schema writes and external side effects remain subject to their own method-level transaction review.


## Institutional decision journal, opportunity registry and Venture Foundry writer parity — 2026-11-29

A complete direct-writer scan across the 126 changed `src/wi/*.py` modules found confirmed split domain/audit commits in `DecisionJournal`, `OpportunityRegistry` and `VentureFoundry`.

- Decision creation, forecast locking and outcome resolution now acquire `BEGIN IMMEDIATE`, re-read mutable state under the lock where relevant, write the domain row and append the matching EventLedger event through `append_in_transaction`. Both DecisionJournal and OpportunityRegistry reject split database wiring.
- Opportunity creation and stage transitions now commit their records/status changes and audit events together; transition eligibility is evaluated from the locked current row and the update is status-qualified.
- Venture proposal, validation-plan attachment and prototype attachment now persist domain state and ledger events atomically. Stage checks and updates occur under the write lock; the Venture Owner session is re-verified using the same transaction connection before governance proof and decision persistence. VentureFoundry rejects split databases with EventLedger, OwnerSessionAuthority and InstitutionalGovernance.
- Added injected-ledger-failure regressions for DecisionJournal, OpportunityRegistry and VentureFoundry. `tests/test_institutional.py` and `tests/test_venture.py` are source-only until the final local phase.

Remaining direct `ledger.append()` call sites found in the 126-module scan are standalone append-only career events and explicit fail-closed read/rejection audit events in ContextRegistry and the Whetzy source reader; they do not represent a separately committed domain mutation in the reviewed call paths. Whetzy source reads remain read-only and no Whetzy write capability is enabled.


## SQLite schema-object and constraint inventory — 2026-11-29

The read-only scripts/wi_engineering_audit.py inventory now emits sqlite_inventory.schema_facts for schema-bearing SQL string literals. It records recognized table, index and trigger names, plus visible FOREIGN KEY, REFERENCES, CHECK, UNIQUE, NOT NULL and PRIMARY KEY declarations with source path and line.

A regression fixture covers each recognized fact and the summary count. tests/test_wi_engineering_audit.py now includes this additional authored test method.

**Interpretation boundary:** this is a source-text inventory, not a live sqlite_master inspection, migration diff, referential-integrity check or proof that a constraint is valid/enforced. It can miss dynamically assembled SQL, SQL split across variables, helper-generated DDL, migrations executed outside recognized string literals, and schemas created by external libraries. It also does not compare the discovered facts across historical releases. The report must be reconciled against actual initialized databases and supported legacy fixtures during the final local verification phase.

The scanner and its new regression are **AUTHORED — NOT EXECUTED**. No schema acceptance status changes as a result of this inventory extension.


## Static SQL execution-site discovery — 2026-11-29

The read-only engineering audit now supplements literal-string DDL discovery with conservative AST resolution of SQL passed to execute, executemany and executescript. It resolves literal strings, simple string concatenation through statically assigned names, and f-strings by replacing dynamic interpolations with a placeholder (without evaluating expressions). For recognized DDL calls it emits source path/line, method, operation and detected schema facts.

Regression coverage includes concatenated CREATE TABLE SQL and an f-string CREATE INDEX with a dynamic table identifier. These checks are authored and NOT EXECUTED.

**Limitations:** this is not a Python interpreter or SQL parser. It does not resolve arbitrary helper calls, imported constants, mutable/reassigned variables with full control-flow semantics, runtime-generated identifiers, SQL loaded from files/configuration, extension-created schemas, or indirect wrappers. Placeholder substitution can identify surrounding DDL but cannot prove the final runtime SQL is valid. Source discovery remains distinct from live sqlite_master inspection and historical database compatibility.


## Connection-local foreign-key enforcement — 2026-11-29

A source audit confirmed that SQLite foreign-key enforcement was enabled only on the connection where PRAGMA was issued. Several stores declared REFERENCES constraints but opened additional connections without enabling enforcement. The affected writers/readers were:

- InstitutionalGraph and DecisionJournal in institutional.py.
- OpportunityRegistry in opportunity_registry.py.
- VentureFoundry.
- CommercialOrderService.
- FounderPortfolioSnapshotRegistry and FounderPortfolioReconciliationRegistry.

Each now routes every connection through a store-local _connect() factory that enables PRAGMA foreign_keys=ON and sets a 10-second busy timeout before any transaction begins. Existing factories in EventLedger, InstitutionalGovernanceEngine, DoubleEntryBook, KnowledgeStore, ContributionLedger, CommercialSettlementReconciliation and AssetRegistry were retained and included in the policy regression.

Added tests/test_sqlite_foreign_key_connection_policy.py. It checks PRAGMA foreign_keys on every factory connection, proves an invalid child insert is rejected, and statically verifies that covered stores do not bypass their _connect() factory with raw sqlite3.connect calls. These tests are AUTHORED — NOT EXECUTED.

This closes the identified connection-local enforcement gap for the listed stores only. It does not prove that every WI module with REFERENCES declarations has been found, validate historical data, or establish that existing databases contain no orphan rows. Live PRAGMA foreign_key_check and exact-SHA migration verification remain pending.


## Expanded REFERENCES-store connection audit — 2026-11-29

A second source pass identified additional stores where REFERENCES constraints were declared but foreign-key enforcement was not guaranteed on every opened connection. The same connection-factory policy was applied to:

- CommercialCatalogService.
- MarketplaceJobContracts.
- SubscriptionOperations.
- AQILExperimentRegistry.
- AQILPaperPortfolio.
- AQILResearchPipeline.
- ExternalProviderRegistry.
- TokenReadinessRegistry.
- TokenPaperMarketEngine.
- TokenDisclosureRegistry.
- TokenomicsScenarioEngine.

Existing factories already present in ProductLifecycle, AssetDevelopmentEngine, AssetReviewService and TokenLaunchAgent were added to the regression matrix. All newly refactored stores use a single _connect() factory that sets foreign_keys=ON and busy_timeout=10000 before returning the connection.

The connection-policy regression now covers these stores in addition to the earlier tranche. It checks enforcement on every factory and asserts that invalid child rows are rejected; an AST guard asserts that raw sqlite3.connect calls occur only inside the designated _connect() factory for every covered class. AUTHORED — NOT EXECUTED.

This is still a bounded source audit of the WI modules inspected to date, not proof that all REFERENCES declarations across all 126 changed modules have been discovered. Live foreign_key_check, legacy orphan handling, and exact-SHA test execution remain pending.


## Third REFERENCES-store tranche — 2026-11-29

The full 126-module src/wi source pass surfaced six additional stores whose DDL declared foreign-key relationships without applying connection-local enforcement consistently:

- AccountingDocumentRegistry — payment evidence references accounting documents.
- ChannelGovernanceService — channel events and listing drafts reference channel configurations.
- CustomerSuccessService — case events reference support cases.
- OwnerGrantedReviewerAuthority — revocations reference reviewer grants.
- ScheduleRegistry — schedule occurrences reference scheduled jobs.
- SuccessionRegistry — succession candidates reference succession roles.

Each store now routes all of its own SQLite access through _connect(), enabling PRAGMA foreign_keys=ON and a 10-second busy timeout before statements or transactions. SchedulePoller was also changed to use ScheduleRegistry._connect() rather than opening independent connections, so its writes to the shared database inherit the same connection policy.

The regression suite now covers 38 connection factories/stores and includes a dedicated AST guard proving SchedulePoller delegates to the registry factory. The 35-store count is source-level coverage inventory, not executed test evidence. All regression methods remain AUTHORED — NOT EXECUTED.

Scope note: the 126-module scan identified the current set of literal REFERENCES / FOREIGN KEY declarations. Dynamic SQL, external plugins, runtime-generated schemas and databases not represented in those source modules still require separate review. Historical PRAGMA foreign_key_check, orphan remediation and transaction/ledger reconciliation remain open.


## Read-only historical foreign-key/integrity auditor — 2026-11-29

Added scripts/audit_sqlite_foreign_key_integrity.py. It accepts explicit database paths, opens each SQLite file using URI mode=ro, and reports PRAGMA integrity_check, PRAGMA foreign_key_check, table columns, declared foreign keys (including ON UPDATE/ON DELETE), indexes and triggers. It does not create, migrate, repair, checkpoint or write to the inspected database. Missing files and SQLite errors are reported as ERROR; integrity failures or orphan references are FAIL. Optional JSON output is a separate report file.

Added tests/test_sqlite_foreign_key_integrity_audit.py for a healthy relational schema, detection of a historical orphan row without modifying it, and missing-file fail-closed behavior. Tests are AUTHORED — NOT EXECUTED. The auditor has not been run against any WI database; database-path discovery and a reviewed inventory of actual local historical files remain prerequisites. This is a diagnostic instrument, not proof of clean data.


### Regression inventory correction — 2026-11-29

A final cross-check of all literal REFERENCES declarations found three already-centralized factories that had been omitted from the test inventory: CommercialEvidenceLedger, AgentMailbox and PrototypeDossierService. Added all three to both the per-connection runtime policy test and the AST no-bypass contract. The connection-policy regression now covers 38 factories/stores, plus the SchedulePoller delegation guard. This corrects the earlier 35-store inventory count; tests remain AUTHORED — NOT EXECUTED.



## Executive/governance authorization read snapshots and ledger connection helpers — 2026-11-29

- EventLedger now exposes connection-aware `verify_chain_in_transaction` and `list_events_in_transaction` helpers. They normalize a plain caller-owned SQLite connection to `sqlite3.Row` when needed and preserve the caller's active transaction. Existing `verify_chain()` and `list_events()` delegate to these helpers.
- ExecutiveBriefing and ExecutiveTelemetry use transaction-bound Owner authorization for canonical SQLite projections; the telemetry projection obtains chain status, latest event and mission counts in one authorized read snapshot.
- ResourceBudgetLedger `summary_authenticated` and ScheduleRegistry `metrics_authenticated` add transaction-bound Owner verification for downstream executive telemetry reads.
- InstitutionalGovernanceEngine Owner docket/journal/body/seat read APIs now verify on the same connection as their queries.
- Added regression coverage for plain SQLite connections passed to EventLedger helpers, Owner session transaction binding, split database rejection and revoked-session denial. All tests are AUTHORED — NOT EXECUTED.
- This does not create one globally serializable dashboard snapshot across multiple services; each adapter reports its own observation time. No tests, migrations, live database inventory, static auditors or recovery drills were run.
