# Research and Operations domain/audit transaction audit — 2026-11-28

## Scope

Source-level review of `ResearchIntelligence` and `OperationsStore` on PR #25. The source corrections are represented by commits:
- ResearchIntelligence: `2beb9c23c71aeac0101e9125b498b99564e11abb`
- ResearchIntelligence rollback tests: `f829e3b4aace711490c743ebd10b89df911b438c`
- OperationsStore: `a7bf25694c1d33e5daf6724308074607c18bf200`
- OperationsStore rollback tests: `444e164336fe7748700ac654fed58ebd37249360`

No tests or runtime operations were executed.

## ResearchIntelligence — remediated at source

The constructor now resolves its database path and rejects a database that differs from EventLedger.

The following six write paths now start `BEGIN IMMEDIATE`, mutate domain state and append the matching hash-chained event using `append_in_transaction()` on the same connection:
1. `register_source`
2. `create_claim`
3. `add_evidence`
4. `review_evidence`
5. `assess_claim`
6. `promote_claim`

Additional concurrency correction: `add_evidence` rechecks the claim and source rows inside its write transaction; `review_evidence` reads and validates pending state under the write lock; `assess_claim` reads the claim/evidence set and updates the assessment in one transaction; `promote_claim` rechecks corroboration under its promotion transaction before inserting the promotion.

Source re-fetch at the current review point reports six `BEGIN IMMEDIATE` and six `append_in_transaction` sites, with zero legacy `ledger.append()` calls in this module.

Regression methods added:
- reject split ledger database;
- rollback source registration, claim creation, evidence insertion, evidence review and claim assessment if ledger append fails;
- rollback promotion insertion when the promotion audit append fails.

The test module contains six methods total. These tests are AUTHORED, NOT EXECUTED.

## OperationsStore — remediated at source

The constructor now resolves its database path and enforces equality with EventLedger.

The following three write paths now use one `BEGIN IMMEDIATE` transaction for domain state and audit event:
1. `create_plan`
2. `record_opportunity`
3. `advance_opportunity`

`advance_opportunity` no longer relies on a stale pre-transaction stage read. It re-reads the current stage inside the write transaction, validates the transition, uses a stage-qualified update and appends the audit event before commit.

Source re-fetch at the current review point reports three `BEGIN IMMEDIATE` and three `append_in_transaction` sites, with zero legacy `ledger.append()` calls in this module.

Regression methods added:
- reject split ledger database;
- rollback plan creation, opportunity registration and stage advancement when ledger append fails.

The test module contains five methods total. These tests are AUTHORED, NOT EXECUTED.

## Additional independent-writer findings — still open

The PR diff/source review surfaced further domain/audit split candidates that require dedicated caller and transaction analysis. They are not represented as fixed by this document:

- `PublicWebResearch.search`: quota reservation is intentionally committed before the external adapter call; after the call, result persistence and completion audit are currently separate. Preserve quota consumption on adapter failure, but make the durable result row and its completion event atomic.
- `OperationsStore` and `ResearchIntelligence` findings are source-remediated as above.
- `InstitutionalGovernance`: source writes for seat appointment/revocation, docket creation/convening, attendance, suspension and amendment submission still show separate `ledger.append()` calls in inspected hunks. Trace every method, including methods already converted, before changing them.
- `WhetzyGovernanceGateway`: grant creation currently uses a compensating disable if its separate audit append fails; revocation and authorization counters/requests are also followed by separate ledger writes. This is fail-closed compensation, not atomic domain+ledger commit. It must remain read-only and preserve the Whetzy compartment boundary.
- `RuntimeAdministration`: runtime session/agent revocation and its ledger event are separate service calls. Determine whether the authorities share a database and whether a transaction-aware revocation API is needed.
- `Runtime`: execution result persistence, clearance-denial events and mailbox-reply events require a per-path distinction between domain state, operational side effects and standalone security audit. Do not blindly wrap external model calls in a database transaction.
- `ArtifactVault`: encrypted artifact read auditing is a separate append after artifact access; determine the intended fail-closed/read-availability contract rather than treating every read event as a domain mutation.

These are audit leads, not all confirmed defects. The full review must classify each path as (a) same-database atomic domain write, (b) intentional standalone security/read event, (c) external side effect requiring outbox/compensation, or (d) confirmed split-commit defect.

## Next tranche

1. Complete method-by-method InstitutionalGovernance writer audit and atomic remediation.
2. Reconcile PublicWebResearch result+audit persistence while keeping quota consumption durable across external adapter failures.
3. Review WhetzyGateway compensation, request idempotency and audit-failure behavior without enabling any Whetzy write access or connector.
4. Review RuntimeAdministration and Runtime side effects against the shared RuntimeHost database contract.
5. Continue remaining independent writers and update the transaction matrix.
6. Run exact-SHA tests only in the approved local environment; retain command, environment, logs, exit code and SHA.

## Acceptance and safety

- G1-05 remains IN_PROGRESS.
- No acceptance PASS is inferred from source inspection or authored tests.
- PR #25 remains OPEN / DRAFT / unmerged.
- No tests, Actions, runtime, workers, providers, paid operations, Whetzy writes, external publication, financial operations, merge or deployment occurred.
