# WI GDI-00B — DecisionJournal runtime-authenticated write facades
**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Implementation scope:** `src/wi/institutional.py`; regression source in `tests/test_institutional.py`.

## 1. Change incorporated

DecisionJournal now has three explicit runtime-authenticated write facades:

- `create_authenticated(..., runtime_sessions, runtime_session)`
- `create_from_envelope_authenticated(..., runtime_sessions, runtime_session)`
- `add_forecast_authenticated(..., runtime_sessions, runtime_session)`

Each facade:
1. requires a callable trusted `SessionAuthority`;
2. rejects a session authority bound to a different resolved SQLite database;
3. opens `BEGIN IMMEDIATE` before verifying the runtime session;
4. derives the principal ID and runtime version from the verified immutable `AgentPrincipal`;
5. writes the decision/forecast projection and EventLedger event in the same transaction;
6. rolls back the projection if authorization, uniqueness or ledger append fails.

The authenticated forecast method does not accept a caller-supplied forecaster identity or runtime version. The authenticated decision method likewise derives `decision_owner` from the live runtime principal.

## 2. Regression source added

Added six tests to `DecisionJournalTests`:
- authenticated decision creation verifies inside the active write transaction and records canonical actor/version;
- authenticated forecast records canonical agent and runtime version;
- revoked runtime sessions cannot create decisions or forecasts and leave no rows;
- injected EventLedger failure rolls back the authenticated decision projection;
- injected EventLedger failure rolls back an authenticated forecast;
- a bound journal rejects a different SessionAuthority object even when it uses the same database.

**All tests are AUTHORED / NOT EXECUTED.** No passing result is claimed.

## 3. Compatibility and remaining boundary

The legacy `create`, `add_forecast` and `create_from_envelope` methods remain trusted internal primitives for compatibility. RuntimeHost now constructs DecisionJournal with its canonical SessionAuthority, and Mission Control rejects attachment unless the journal holds that exact object. The three facades reject authority substitution by object identity. No public HTTP route, agent tool or worker calls them yet, and no new execution capability is exposed.

The following work remains open:
- reviewed RuntimeHost service/agent caller integration (no route or worker has been added);
- authenticated read projection for non-Owner callers if required;
- explicit authorization for raw `get` and `brier_scores` projections;
- graph compartment-aware reads and writes;
- full EventLedger actor-source reconciliation across all domains;
- concurrency/revocation and exact-SHA execution evidence.

## 4. Safety

No schema or migration changed. No runtime, worker, provider, agent assignment, paid operation, wallet, trading, financial operation, deployment, merge or Whetzy write occurred. No tests or scripts were executed.

GDI-00B remains IN_PROGRESS. No acceptance control or wave is promoted. PR #25 remains Draft pending the full verification gates and explicit FGT approval.

## Additional isolation and forecast rollback coverage

Added two further regression methods in `tests/test_institutional.py`:
- authenticated forecast projection rolls back when EventLedger append fails;
- a SessionAuthority bound to another SQLite database is rejected before decision persistence.

The current authenticated-write regression inventory is **nine methods**: six in `tests/test_institutional.py` and three in `tests/test_decision_envelope.py`. Mission Control has an additional authority-substitution/no-partial-attachment regression. All remain AUTHORED / NOT EXECUTED. See `WI_GDI_00B_DECISION_JOURNAL_CANONICAL_RUNTIME_BINDING_2026-11-29.md`.

## Fail-closed canonical binding — follow-up

The authenticated facade helper now also rejects an unbound DecisionJournal. Passing a valid SessionAuthority as a method argument is no longer sufficient: the journal must have been constructed with its canonical RuntimeHost authority, and the method argument must be that exact object.

Regression fixtures now construct DecisionJournal with the canonical authority. Added a negative test proving an unbound journal rejects a caller-supplied same-database authority before any decision row is written. The authenticated-write test inventory is now **ten methods**: seven in `tests/test_institutional.py` and three in `tests/test_decision_envelope.py`. All remain AUTHORED / NOT EXECUTED.

## Authenticated write response minimization — follow-up

The authenticated decision and envelope creation facades no longer call raw `get()` after committing. They return only the proposal fields and audit event produced by that write, with an empty forecast projection. This avoids returning forecasts authored by other agents through an unauthenticated cross-agent read projection, including a concurrent forecast inserted between the write commit and response read.

Regression tests now patch raw `get()` to fail and prove the authenticated create/envelope methods do not depend on it. The total authenticated-write test method count remains ten (seven institutional, three envelope); the existing methods were strengthened rather than adding new test methods. Tests remain NOT EXECUTED.
