# GDI-00B — Transaction-bound authenticated ResearchIntelligence intake

Date: 2026-11-29

## Finding

The legacy `register_source`, `create_claim` and `add_evidence` methods persist caller-supplied actor strings. Their docstrings already classified those strings as attribution rather than authentication, and they remain trusted internal primitives. No external connector or HTTP intake principal is assumed by this change.

## Implementation

Added three explicit Owner-authenticated facades in `src/wi/research_intelligence.py`:

- `register_source_authenticated(..., owner_token)`
- `create_claim_authenticated(..., owner_token)`
- `add_evidence_authenticated(..., owner_token)`

All three require configured persistent `OwnerSessionAuthority`. The facade begins `BEGIN IMMEDIATE`, verifies the live Owner session using that exact SQLite connection, checks that the verified owner matches the configured ResearchIntelligence owner, writes the domain record and appends the EventLedger event in the same transaction. The canonical verified Owner ID, not a caller-supplied actor string, is persisted as source registrant, claim creator or evidence submitter and as ledger actor.

The evidence facade deliberately records the Owner as the evidence submitter; it does not grant reviewer status. Existing independent reviewer session verification and Owner-plus-reviewer promotion gates remain separate.

Legacy ID-attributed methods remain available only as trusted internal primitives; their contracts are not silently reclassified as authenticated. No connector, HTTP route, agent capability, worker or external ingestion path was added.

## Regression tests authored

Added to `tests/test_research_intelligence.py`:

- `test_authenticated_intake_binds_owner_identity_and_transaction`: exercises all three facades, checks canonical Owner attribution in domain records and EventLedger, and asserts each authority verification receives an active transaction.
- `test_authenticated_intake_rejects_revoked_or_missing_owner_session_without_mutation`: checks denial for an invalid/revoked token and confirms no source or claim rows are created.
- `test_real_owner_session_authenticates_all_three_research_intake_facades`: composes the actual persistent OwnerSessionAuthority, verifies canonical FGT attribution in all three domain records and EventLedger events, then revokes the session and confirms a later claim write is denied.

Updated `scripts/wi_gdi_consumer_inventory.py` to include all three authenticated facades. Expanded `tests/test_gdi_consumer_inventory.py` to require discovery of those calls in an operational-script fixture.

All new tests are AUTHORED / NOT EXECUTED. The real-authority test is source-authored against the actual OwnerSessionAuthority implementation; it has not been executed. No AST inventory or test command was run.

## Boundaries and remaining work

- This provides an Owner-only authenticated intake path, not an agent or connector principal.
- It does not prove all repository consumers use the authenticated facades. The AST inventory must still be generated and manually reconciled.
- Raw legacy intake remains an internal trust boundary; dynamic/indirect call paths and all external surfaces require full review.
- No schema migration, historical event rewrite, external ingestion, provider activation, worker start, paid service, financial transaction, wallet custody, signing, trading, merge or deployment occurred in this tranche.

GDI-00B remains IN_PROGRESS pending full consumer reconciliation, exact-SHA tests, browser E2E and independent security acceptance.
