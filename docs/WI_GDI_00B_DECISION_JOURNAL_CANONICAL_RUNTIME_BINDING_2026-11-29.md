# WI GDI-00B — Canonical DecisionJournal runtime authority binding
**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Release line:** PR #25 — `integration/wi-single-release-2026-11-28`

## Scope

Close the authority-substitution gap between the DecisionJournal's authenticated write facades and the real RuntimeHost/Mission Control composition. A same-database check alone is not sufficient: a second SessionAuthority configured against the same SQLite file could otherwise authenticate a principal outside the canonical runtime roster.

## Implementation

1. `DecisionJournal.__init__()` accepts the canonical `runtime_sessions` authority and validates both its verifier contract and resolved database path.
2. RuntimeHost now constructs DecisionJournal with the exact `sessions` object already used by the runtime.
3. DecisionJournal centralizes authenticated-write validation in `_require_runtime_authority()`. The three authenticated write paths — decision creation, envelope submission and forecast recording — reject a different authority object even if it points to the same database.
4. Mission Control attachment now checks object identity: `decision_journal.runtime_sessions is runtime_host["sessions"]`. The check occurs before any in-memory attachment is committed.
5. Mission Control retains the canonical authority only through the already-attached RuntimeHost object; no redundant authority reference is added to the server and no HTTP route or agent tool is added.

## Regression coverage authored

- A DecisionJournal bound to the canonical runtime authority rejects a second authority with the same database path and accepts the canonical authority.
- Mission Control refuses a DecisionJournal bound to a different authority object and leaves its verifier, coordination verifier and runtime attachment unchanged.
- The existing positive attachment test now uses the same authority object on both sides.

**Status: AUTHORED / NOT EXECUTED.** The added regression methods are not represented as passing. No test suite or script was run in this tranche.

## Remaining work

- Wire authenticated DecisionJournal operations to a reviewed RuntimeHost service/agent caller only after the intended caller contract is approved; no public route or worker is added here.
- Add an authenticated read facade for agent-scoped projections if those reads are required; raw `get()` and `brier_scores()` remain trusted internal primitives.
- Complete InstitutionalGraph compartment-aware filtering and raw primitive confinement.
- Complete EventLedger actor-source reconciliation and concurrency/revocation testing.
- Reconcile PR #25's four-commit base divergence and documentation changes before any merge-readiness claim.
- Execute exact-HEAD local verification and preserve its report before promoting any acceptance control.

## Safety and release status

No schema or migration changed. No runtime, worker, provider, agent assignment, paid/financial operation, wallet, trading, deployment, merge or Whetzy repository write occurred. No tests or scripts were executed.

GDI-00B remains IN_PROGRESS. PR #25 remains Draft and unmerged. This change does not close a wave or establish release readiness.

## Fail-closed construction requirement — follow-up

The runtime-authenticated facades now fail closed when `DecisionJournal.runtime_sessions` is unset. A caller cannot turn an unbound journal into an authenticated service by supplying an arbitrary SessionAuthority at call time. The authority must be injected during trusted construction and reused by object identity.

Added a regression test for unbound-journal rejection without persistence. The DecisionJournal authenticated-write regression inventory is ten methods (seven institutional, three envelope); the Mission Control attachment negative-path test is additional. All remain AUTHORED / NOT EXECUTED.

## Authenticated response projection minimization — follow-up

Authenticated decision and envelope creation now return a minimal response derived from the transaction's own write rather than calling raw `DecisionJournal.get()`, which returns all forecasts. This removes a possible cross-agent forecast disclosure in the write response path. Regression methods patch `get()` to raise, confirming these authenticated writes do not call the raw projection. Tests remain AUTHORED / NOT EXECUTED.
