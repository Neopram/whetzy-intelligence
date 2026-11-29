# WI OpportunityRegistry approval authorization audit — 2026-11-29

## Finding
OpportunityRegistry already used `BEGIN IMMEDIATE` and appended the status transition to EventLedger in the same transaction. However, the `APPROVED` transition relied on a caller-supplied `actor_id` string matching the configured Owner. That was identity comparison, not session authentication.

## Remediation
- `transition(..., target="APPROVED")` now requires a trusted OwnerSessionAuthority and Owner session token.
- It rejects split database wiring.
- The live session is verified after `BEGIN IMMEDIATE` and before reading current status, validating terms/cost, updating the opportunity and appending the EventLedger event.
- The actor recorded in EventLedger is derived from the verified session, never from a caller-supplied Owner ID.
- Non-approval research workflow transitions retain their actor_id contract; this does not grant them Owner approval authority.

## Regression coverage
Added tests for transaction-bound verification, revoked-session no-mutation and split-database rejection. Existing Owner approval tests now use a real session. Tests are AUTHORED / NOT EXECUTED.

## Boundary
OpportunityRegistry is not wired into RuntimeHost in this candidate. This is a hardened service contract, not evidence that the full venture opportunity engine is operational.


## Read access follow-up
OpportunityRegistry now also exposes `get_authenticated`, verifying the live Owner session inside the same read transaction as opportunity detail retrieval. Raw `get` remains an internal projection only. Regression tests are authored, not executed.
