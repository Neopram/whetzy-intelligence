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

## 4. AXIOM-160 — implementation of per-object DDL candidates

The existing scanner was extended rather than replaced.

- Source commit: `a75ec0f801b626d801f7bf9c15c31842c872f87a`
- Source blob: `ac3b68cac6ac0177f59f3f2d0dbee5bd0a4b28b0`
- Deferred regression module: `tests/test_data_estate_ddl_inventory.py`
- Test commit: `2ab060bf50e242fb164accf7747bed642563ba61`
- Test blob: `d0bfd97ba5a8cacdb56ef8042a64cedd23c51a73`

The scanner now emits one candidate per matched `CREATE/ALTER/DROP TABLE/INDEX/TRIGGER/VIEW` header and records operation, object type, normalized/raw object name, source line offset, and a candidate target table for `CREATE INDEX` and `CREATE TRIGGER`. Dynamic object identifiers interpolated through recognized f-strings are explicitly marked `DYNAMIC_OBJECT_IDENTIFIER_UNRESOLVED`. Assignment to `PRAGMA user_version` is recorded as `SQLITE_SCHEMA_VERSION_WRITE`, while a read-only pragma is not classified as a write.

Three synthetic regressions were authored for: (1) multiple DDL objects in a single `executescript`, including index/trigger target extraction and a schema-version write; (2) dynamic table identifiers; and (3) distinguishing a `PRAGMA user_version` read from a write. They remain **AUTHORED / NOT_RUN**. This audit did not execute them or discover/collect a test suite.

The extension is intentionally regex-based, not a complete SQLite grammar. It remains a static candidate tool: quoted/schema-qualified edge cases, comment/string false positives, generated SQL, helper-built strings, external DDL and actual database objects still require manual reconciliation. The `ON` clause extracted for an index/trigger is a candidate target that must be checked against the full statement.

## 5. Remaining verification and source crosswalk

The earlier CI artifact at source HEAD `18a8c33e3149024f805c9fe6bfe29e1b9891258f` is evidence for the pre-extension scanner only. It must not be used to claim that AXIOM-160 has passed static CI. The workflow at the resulting AXIOM-160 HEAD must compile the new script/test module and validate the updated schema-backed configuration.

After exact-HEAD static CI, inspect the new DDL artifact for `InstitutionalMarketDataCatalog` and reconcile every emitted object for `aqil_market_catalog_events`. The current constructor review still finds no trigger declaration for that table, but EV-02 remains a **STATIC_DDL_GAP_CANDIDATE** until the per-object source crosswalk and supported database schemas are reconciled.

No database should be opened or migrated as part of this source-only stage. Any historical/deployed schema inspection, migration, backup/restore or recovery drill requires separate Owner authorization and the approved final gate.

## 7. Baseline CI evidence at source HEAD 18a8c33

At HEAD `18a8c33e3149024f805c9fe6bfe29e1b9891258f`:

| Workflow | Run | Result |
|---|---:|---|
| Push | `49594534704` | SUCCESS |
| Pull Request | `49594549560` | SUCCESS |

Both runs completed a static-only source/schema/governance job. The static job compiled Python source and test modules without executing tests, validated schema-backed configuration, checked final-gate policy, and ran repository inventories. The private control-plane image build completed successfully **without running or publishing** the image.

The Owner-authorized final execution gate was **SKIPPED** and the final behavioural suite was **SKIPPED** in both workflows. This is static CI success, not behavioural, concurrency, migration, recovery or production acceptance.

## 8. Execution boundary

This tranche inspected Git tree metadata and source/documentation files only. It did not open a database, execute DDL, run migrations, discover/collect/run behavioural tests, start a runtime or worker, activate providers, perform backup/restore, deploy or merge. PR #66 remains open, Draft and unmerged.


## 6. Verified AXIOM-160 DDL artifact and AQIL resolution

The new artifact for exact source HEAD `29abce8fffce64b6ec33e77e829c9a5ee4c17e2c` was produced and inspected. Push run `49598031677` and PR run `49598048909` both concluded **SUCCESS**. The DDL-aware inventory reported 662 per-object candidates: 312 tables, 69 indexes, 281 triggers; 616 CREATE, 45 ALTER and 1 DROP. Eight object identifiers remain dynamic/unresolved. A single assignment to `PRAGMA user_version` was found in `accounting.py:150`, with its value supplied by `self.SCHEMA_VERSION`. Python and PowerShell scanning completed with zero parse errors.

The object-level evidence upgrades EV-02: `aqil_market_catalog_events` is created at `institutional_market_data.py:40`, but no trigger targets it in the emitted repository-wide DDL object inventory. The same initialization block creates triggers for providers, instruments and dataset manifests only. This is a **confirmed source-bootstrap omission**, while the state of historical/deployed AQIL database files remains unknown because no database was opened.

One generated trigger case was manually resolved: `AQILPaperPortfolio` iterates a fixed tuple containing `aqil_paper_events`, then creates UPDATE and DELETE triggers. The scanner marks the interpolated trigger identifiers unresolved, but the fixed source tuple supplies the precise target set. Other dynamic DDL cases remain to be resolved.

The previous baseline artifact at `18a8c33e` is retained as a pre-extension comparison; it is not the validation evidence for AXIOM-160. The new artifact and exact workflow run IDs above are the post-extension evidence. The final behavioural suite and Owner execution gate remained **SKIPPED** in both workflows.


## 9. Subsequent source remediation of AQIL catalog events

The EV-02 omission in `InstitutionalMarketDataCatalog` was subsequently fixed in commit `284344e4bc2aaac3ff7212e2a1c6c0a0cf7fb3fa` by creating UPDATE and DELETE rejection triggers for `aqil_market_catalog_events`. A focused regression was authored but not executed. This closes the current source-bootstrap gap, not the deployed-database verification gap: no existing AQIL DB was opened or migrated.
