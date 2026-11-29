# WI GDI-00B — DecisionJournal runtime-authenticated write facades
**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Implementation scope:** `src/wi/institutional.py`; regression source in `tests/test_institutional.py`.

## 1. Change incorporated

DecisionJournal now has two explicit runtime-authenticated write facades:

- `create_authenticated(..., runtime_sessions, runtime_session)`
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

Added four tests to `DecisionJournalTests`:
- authenticated decision creation verifies inside the active write transaction and records canonical actor/version;
- authenticated forecast records canonical agent and runtime version;
- revoked runtime sessions cannot create decisions or forecasts and leave no rows;
- injected EventLedger failure rolls back the authenticated decision projection.

**All tests are AUTHORED / NOT EXECUTED.** No passing result is claimed.

## 3. Compatibility and remaining boundary

The legacy `create`, `add_forecast` and `create_from_envelope` methods remain trusted internal primitives for compatibility. These new facades are not yet wired to a public HTTP route, agent tool or worker, and no new capability is exposed. RuntimeHost/Mission Control must pass the exact shared SessionAuthority from trusted composition before any production caller uses them.

The following work remains open:
- authenticated `create_from_envelope` with proposer/session identity matching;
- exact RuntimeHost/consumer callsite integration and no-partial-attachment tests;
- explicit authorization for raw `get` and `brier_scores` projections;
- graph compartment-aware reads and writes;
- full EventLedger actor-source reconciliation across all domains;
- concurrency/revocation and exact-SHA execution evidence.

## 4. Safety

No schema or migration changed. No runtime, worker, provider, agent assignment, paid operation, wallet, trading, financial operation, deployment, merge or Whetzy write occurred. No tests or scripts were executed.

GDI-00B remains IN_PROGRESS. No acceptance control or wave is promoted. PR #25 remains Draft pending the full verification gates and explicit FGT approval.

## Authenticated evidence-envelope submission — follow-up

Added `DecisionJournal.create_from_envelope_authenticated()`. It validates the envelope, opens `BEGIN IMMEDIATE`, verifies the runtime session on that connection, and requires both the authenticated agent ID and runtime version to match the envelope's PROPOSER opinion. The stored decision owner and EventLedger actor/version are derived from the verified principal. A mismatch or revoked session fails before persistence; ledger append remains in the same transaction.

Added three regression methods in `tests/test_decision_envelope.py` for matching proposer/session, mismatched or revoked principal denial without mutation, and ledger-failure rollback. These tests are AUTHORED / NOT EXECUTED.

Together with the four DecisionJournal tests in `tests/test_institutional.py`, seven new regression methods cover the three authenticated write paths. This still does not wire the methods to Mission Control, an agent tool or a worker. Legacy methods remain trusted internal primitives pending caller inventory and explicit confinement.
