# AXIOM-159 — SQLite schema/migration path inventory and audit-coverage limits

Date: 2026-12-15  
Repository: Neopram/whetzy-intelligence  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Exact reviewed HEAD: `18a8c33e3149024f805c9fe6bfe29e1b9891258f`  
Tree SHA: `87c5b329ef78402a3455596a59391ea93f9f7906`

## 1. Result

The exact commit tree is complete (not truncated) and contains 1,128 tracked blobs, including 384 Python files overall and 152 under `src/wi/`.

A path-level filter found **zero** tracked paths matching migration/DDL directories or standalone SQL files: `migrations/`, `migration/`, `versions/`, `schema_versions/`, `ddl/`, `alembic/`, `flyway/`, `liquibase/`, or `*.sql`.

This result is deliberately narrow. It means the repository does not expose a conventional separate migration directory or standalone SQL migration file in this tree. It does **not** mean that WI has no migrations: schema creation and additive upgrades may be embedded in Python constructors and service bootstrap code.

## 2. Existing audit coverage

### `scripts/audit_sqlite_transaction_ledger_coverage.py`

This is a static AST/source audit of domain write SQL and EventLedger call sites. Its current source enumeration uses `Path.glob("*.py")` on `src/wi`, which is non-recursive. It is not a repository-wide DDL scanner: it does not establish full coverage of constructor-embedded `CREATE TABLE`, `ALTER TABLE`, `CREATE TRIGGER`, `DROP TRIGGER`, or schema-version changes.

### `scripts/wi_event_ledger_writer_inventory.py`

This scanner recursively traverses `src/wi/**/*.py` and indexes EventLedger construction and selected ledger method calls. It does not inventory all local domain event tables or schema DDL. It also documents AST limitations around aliases, dependency injection, reflective calls, authorization and runtime transaction identity.

### Existing recursive DDL-aware candidate scanner and CI artifact

A third, broader scanner already exists: `scripts/wi_data_estate_writer_candidate_inventory.py`. It recursively scans Python and PowerShell files under `src/` and `scripts/`, and its SQL recognizer includes `CREATE/ALTER/DROP TABLE/INDEX/TRIGGER/VIEW`, as well as ATTACH/DETACH and transaction boundaries. The correct next step is to **extend this scanner**, not create a duplicate.

Its exact-HEAD CI artifact was downloaded and inspected:

- Workflow run: `49594534704`; artifact ID: `16904624970`; source HEAD: `18a8c33e3149024f805c9fe6bfe29e1b9891258f`.
- Data-estate candidate inventory: 183 files discovered (174 Python parsed, 9 PowerShell); 0 parse errors; 2,254 candidate records; 483 SQLite connection candidates; 612 SQL write candidates; **305 DDL candidates across 96 files**; 554 transaction-boundary candidates; 2 ATTACH/DETACH candidates.
- Ledger-transaction inventory: 152 Python modules, 388 functions with SQLite writes or ledger calls, 539 SQL write sites, 243 EventLedger call sites, 0 parse errors. Classifications: 152 without same-function ledger calls, 26 transactional-helper candidates, 1 transactional-coordinator candidate, 194 transactional-ledger candidates, and 15 ledger calls without a detected same-function domain write.
- EventLedger actor inventory: 174 Python files parsed, 247 append candidates, 0 parse errors.

These are scanner candidates, not runtime proofs. In particular, a `DOMAIN_WRITE_WITHOUT_SAME_FUNCTION_LEDGER_CALL` result is not automatically a defect: the service may use a local event table, delegate to a helper, or record an artifact event through another ledger instance. The classification must be resolved against actual connection identity and transaction boundaries.

The current data-estate scanner's key limitation is that it records only the first matching DDL token per SQL call and does not preserve the full SQL or the object name. Multiple statements inside one `executescript` therefore collapse into one DDL candidate. It also does not scan `tests/`, and dynamic/generated SQL or database-resident DDL remains outside what it can prove.

For `InstitutionalMarketDataCatalog`, the artifact identifies a schema-DDL candidate at the constructor's `executescript` call. Manual review of that exact source block shows trigger declarations for provider, instrument and dataset rows, but no trigger for `aqil_market_catalog_events`. This sustains EV-02 as a **static gap candidate**; it does not establish the schema of every historical or deployed AQIL database.

### Historical migration matrix

`docs/WI_SQLITE_HISTORICAL_MIGRATION_MATRIX_2026-11-28.md` explicitly describes its migration coverage as partial. It states that no central `user_version` registry, complete historical release archive, canonical schema-version registry, complete per-release DDL manifest, production database snapshot set or migration rollback policy was established in the inspected work.

These three sources must not be conflated into a complete historical DDL assurance.

## 3. Impact on AXIOM-158

The absence of UPDATE/DELETE trigger declarations for `aqil_market_catalog_events` in the reviewed `InstitutionalMarketDataCatalog` constructor remains **EV-02: STATIC_DDL_GAP_CANDIDATE**. It is not yet proven that every initialization path, historical database, migration helper or externally provisioned schema lacks such a trigger.

Before calling it a confirmed defect, WI needs a recursive source DDL inventory and then (under separate authority) a read-only inspection of actual supported database schemas. The current source-only path inventory cannot answer what triggers exist in a live database.

## 4. Required next audit — extend the existing scanner

Do not build a second DDL scanner. Extend `scripts/wi_data_estate_writer_candidate_inventory.py` so it emits every DDL statement and the object identifier for each literal SQL call, including each statement inside an `executescript` block.

The extension should retain source path, blob SHA, line span, owning function/class, statement type, object type/name, transaction wrapper candidate, full or normalized SQL evidence, and a dynamic/unresolved flag. It should explicitly recognize trigger targets and `PRAGMA user_version` writes. Dynamic identifiers and generated SQL must be marked unresolved rather than silently treated as absent.

Add deferred synthetic regressions for multiple DDL statements in one executescript, dynamic f-string identifiers, concatenated literals, trigger target names and parse failures. Keep them authored but not executed in this session.

Then use the extended inventory to reconcile every source reference to `aqil_market_catalog_events` and its potential triggers/migrations. Only after that source pass should any claim about EV-02 be promoted. Actual historical/deployed database schemas still require a separately authorized read-only inspection.

Only after source DDL reconciliation should the team design the AQIL durable outbox and idempotent projector. The current EventLedger append helper is unqualified to the main schema; it must not be used from an AQIL-main connection with the expectation that it writes into attached WI-OPS.



Author a read-only recursive AST/literal-SQL inventory covering `src/wi/**/*.py`, `scripts/**/*.py` and relevant tests. It should enumerate literal and partially dynamic forms of:

- `CREATE TABLE`, `ALTER TABLE`, `DROP TABLE`;
- `CREATE INDEX`, `DROP INDEX`;
- `CREATE TRIGGER`, `DROP TRIGGER`;
- `PRAGMA user_version` and other schema-version writes;
- `executescript`, `execute` and helper/coordinator boundaries.

Every result should carry path, blob SHA, line range, owning function/class, transaction wrapper candidate, and a dynamic/unresolved classification. Exact table identifiers should then be cross-referenced against DDL and trigger definitions. Dynamic SQL must be marked unresolved rather than silently treated as absent.

Only after that source pass should the team design the AQIL durable outbox and idempotent projector. The current EventLedger append helper is unqualified to the main schema; it must not be used from an AQIL-main connection with the expectation that it writes into attached WI-OPS.

## 5. Exact-HEAD CI evidence

At HEAD `18a8c33e3149024f805c9fe6bfe29e1b9891258f`:

| Workflow | Run | Result |
|---|---:|---|
| Push | `49594534704` | SUCCESS |
| Pull Request | `49594549560` | SUCCESS |

Both runs completed a static-only source/schema/governance job. The static job compiled Python source and test modules without executing tests, validated schema-backed configuration, checked final-gate policy, and ran repository inventories. The private control-plane image build completed successfully **without running or publishing** the image.

The Owner-authorized final execution gate was **SKIPPED** and the final behavioural suite was **SKIPPED** in both workflows. This is static CI success, not behavioural, concurrency, migration, recovery or production acceptance.

## 6. Execution boundary

This tranche inspected Git tree metadata and source/documentation files only. It did not open a database, execute DDL, run migrations, discover/collect/run behavioural tests, start a runtime or worker, activate providers, perform backup/restore, deploy or merge. PR #66 remains open, Draft and unmerged.
