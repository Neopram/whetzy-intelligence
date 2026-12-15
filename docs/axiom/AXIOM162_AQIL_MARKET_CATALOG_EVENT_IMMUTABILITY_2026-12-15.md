# AXIOM-162 — AQIL market-catalog event immutability remediation

Date: 2026-12-15  
Repository: Neopram/whetzy-intelligence  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Starting HEAD: `e90eb427d746a71ccb60fbe09b6ae2250ee3c67d`  
Implementation commit: `284344e4bc2aaac3ff7212e2a1c6c0a0cf7fb3fa`

## 1. Finding and rationale

AXIOM-160's per-object DDL inventory confirmed that `aqil_market_catalog_events` was created by `InstitutionalMarketDataCatalog` without any UPDATE/DELETE guard, unlike the neighboring provider, instrument and dataset tables.

Manual review of the service lifecycle found that the table is a domain event log. The reviewed service inserts three event types through `_event()` — provider rights evidence, instrument identity and dataset manifest — and contains no UPDATE/DELETE maintenance path for those events. This supports append-only protection as the consistent source-level policy.

## 2. Source change

In `src/wi/institutional_market_data.py`, inside the existing schema bootstrap transaction, two idempotent triggers now protect `aqil_market_catalog_events`:

- `aqil_catalog_events_immutable_update`: `BEFORE UPDATE`, aborts the statement.
- `aqil_catalog_events_immutable_delete`: `BEFORE DELETE`, aborts the statement.

They use the same `CREATE TRIGGER IF NOT EXISTS` pattern as the neighboring AQIL provider/instrument/dataset triggers. The constructor change is additive and idempotent; no live database was opened or modified by this task.

## 3. Regression

Added `test_catalog_event_log_is_append_only` to `tests/test_institutional_market_data.py`. It obtains an existing event row created by test setup and asserts that UPDATE and DELETE each raise `sqlite3.IntegrityError`.

The regression is **AUTHORED / NOT_RUN**. This session did not perform test discovery, collection or execution.

## 4. Finding disposition

EV-02 changes from `CONFIRMED_SOURCE_BOOTSTRAP_OMISSION_RUNTIME_DB_SCHEMA_UNVERIFIED` to:

`SOURCE_BOOTSTRAP_REMEDIATED_RUNTIME_DB_SCHEMA_UNVERIFIED`.

The source constructor now creates the guards whenever that constructor/bootstrap is subsequently invoked. This does not mean all existing AQIL databases already have them. Their `sqlite_schema` contents remain uninspected, and no existing database was altered in this task.

## 5. Execution boundary

- No database opened or queried.
- No DDL/migration executed.
- No tests run; the new regression remains NOT_RUN.
- No provider, runtime, worker, backup, restore or deployment.
- No merge; PR #66 remains Open / Draft.

## 6. Next

1. Verify exact-resulting-HEAD static Push and PR CI.
2. With separate Owner authority, inspect supported AQIL database schemas read-only to determine the deployed state of both triggers.
3. Keep this remediation separate from the AQIL outbox/EventLedger projection work; it does not add AQIL domain events to WI-OPS EventLedger.
