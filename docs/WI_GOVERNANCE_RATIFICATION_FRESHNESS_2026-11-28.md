# WI governance ratification freshness and invalidation

**Date:** 2026-11-28  
**Control:** GOV-13 / WI-GOV-001  
**Status:** Implemented in the PR #25 candidate; tests authored, NOT EXECUTED; independent review pending.

## Policy

`config/chamber_governance.json` defines:
- `max_age_seconds: 2592000` — 30 days from the authenticated Owner RATIFY action;
- `max_future_skew_seconds: 60` — timestamps more than 60 seconds ahead of verifier time fail closed;
- `expiry_boundary_inclusive: true` — a proof remains valid at exactly the maximum age and expires immediately after it.

The 30-day window is a conservative default policy, not a claim that every decision remains appropriate for 30 days. A tighter target-specific policy may be required for high-risk actions in a later policy revision. New approvals must always revalidate freshness at the point of use.

## Persistence and compatibility

`governance_resolutions.owner_ratified_at` is distinct from `resolved_at`:
- `resolved_at` records when the chamber resolution closed;
- `owner_ratified_at` records the authenticated FGT RATIFY event;
- REJECT and REQUEST_REASSESSMENT do not create a ratification timestamp.

Initialization performs an additive `ALTER TABLE` only when the column is absent. Existing resolution rows are preserved. Legacy rows with no ratification timestamp fail closed when used as proof; they must receive a fresh FGT decision rather than being silently grandfathered.

## Invalidation semantics

`invalidate_owner_ratification` requires a verified Owner session, docket ID, evidence reference and reason. It inserts one record per docket into `governance_ratification_invalidations`, protected by no-update/no-delete triggers, and appends `governance.ratification_invalidated` to the EventLedger in the same SQLite transaction.

Invalidation is permanent and cannot be undone or overwritten. A new decision requires a new docket and a fresh governance lifecycle. The proof verifier denies an invalidated docket even if its original timestamp remains within the validity window.

## Proof verification order

1. Verify the current Owner session.
2. Require outcome RATIFIED and Owner decision RATIFY.
3. Require a canonical 64-character decision digest.
4. Deny if a permanent invalidation exists.
5. Parse timezone-aware ratification and verifier timestamps.
6. Reject malformed/missing timestamps and materially future timestamps.
7. Enforce the configured maximum age and boundary semantics.
8. Verify exact required target evidence references against the docket.

This proof does not grant runtime permissions and does not execute publication, deployment, payments, custody or trading.

## Regression coverage authored

`tests/test_institutional_governance.py` adds:
- valid proof at the exact inclusive expiry boundary;
- denial one microsecond after expiry;
- rejection of a materially future timestamp;
- fail-closed behavior for missing ratification timestamps;
- permanent Owner invalidation and database append-only enforcement;
- additive migration from the pre-change resolution schema.

These tests are authored but have not been executed. No migration, race, rollback or HTTP/API test is claimed as passed.

## Remaining acceptance

- Execute all new and existing tests on the exact frozen candidate SHA.
- Test migration and rollback on a disposable copy of a real pre-upgrade WI database.
- Verify concurrent proof checks and invalidation serialize safely.
- Decide whether a dedicated FGT-only Mission Control invalidation route is warranted; no new HTTP route is added in this tranche.
- Independent security review must assess policy duration, future-skew tolerance, event-ledger transactionality and the lack of automatic expiry notification.


## Atomic proof consumption — follow-up hardening

The first freshness implementation exposed a check/use race if a caller verified a docket and only later opened its own write transaction. The canonical consuming paths have now been changed:

- `InstitutionalGovernanceEngine.require_owner_ratified_resolution` accepts a private SQLite connection and reads the resolution, docket evidence and invalidation state in one query.
- `VentureFoundry.transition` starts `BEGIN IMMEDIATE`, verifies the authenticated FGT session, validates the fresh proof on that same connection, derives `decided_by` from the verified Owner identity and records the decision plus EventLedger event in that transaction.
- `ReleaseReadinessService.approve` now opens its approval transaction before revalidating the governance proof and inserts the approval on that same connection.
- `VentureStudioService` still validates the request at the façade and passes the Owner session to VentureFoundry, which revalidates it atomically at the persistence boundary.
- RuntimeHost injects the trusted session authority and institutional governance engine into the canonical VentureFoundry.

This serializes approval consumption against the append-only invalidation transaction when the services share the same WI SQLite database, as they do in RuntimeHost. It does not retroactively revoke a decision already committed before invalidation.

Regression fakes now assert that the governance proof is checked while the consuming transaction is active. These tests are authored, NOT EXECUTED. Exact-SHA SQLite locking/concurrency tests remain required.


## Resolution record immutability

The resolution row now permits only its single initial Owner decision transition from APPROVED_PENDING_OWNER. A database trigger preserves the original docket, motion, tally, decision digest and chamber resolved_at; it requires a terminal Owner decision with matching outcome and timestamp semantics. Any later update or deletion is rejected. This protects owner_ratified_at from being backdated or rewritten after ratification. The append-only invalidation record remains a separate table and event.
