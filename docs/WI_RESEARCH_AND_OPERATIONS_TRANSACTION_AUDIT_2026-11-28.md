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


## PublicWebResearch — result/audit transaction remediated

The constructor now enforces the same resolved database as EventLedger. After the external adapter returns and results are normalized, insertion of `web_research_runs` and the `research.web_search.completed` ledger event now share one `BEGIN IMMEDIATE` transaction through `append_in_transaction()`.

The daily quota reservation remains a separate committed transaction before the external adapter call. This is intentional: an adapter failure still consumes the reserved daily request and cannot bypass the configured budget through retries. The adapter call is not held inside a SQLite transaction. Regression coverage verifies split-database rejection and that result persistence rolls back if the completion audit append fails. Four test methods total; AUTHORED, NOT EXECUTED.

## InstitutionalGovernance — seven writer paths remediated

The constructor now enforces the same resolved database as EventLedger. Seven previously split-write methods now acquire `BEGIN IMMEDIATE`, perform authorization/state checks and domain writes, then append the corresponding ledger event on the same connection:
1. `appoint_seat`
2. `revoke_seat`
3. `create_docket`
4. `convene`
5. `attend`
6. `suspend_docket`
7. `submit_amendment`

This also moves the relevant state reads under the write lock, so the transition is based on current persisted state rather than a stale pre-read. Structural source re-fetch reports 17 total `BEGIN IMMEDIATE` and 17 `append_in_transaction` sites across the module, with zero legacy `ledger.append()` calls.

Added a split-database regression and one injected-failure rollback test covering all seven operations. The governance test module now contains 29 methods; all remain AUTHORED, NOT EXECUTED.

## Updated remaining independent-writer findings

Still open for dedicated analysis:
- `WhetzyGovernanceGateway`: creation compensation, revocation and authorization quota/request persistence versus audit event. Preserve strict read-only Whetzy access and never activate the connector.
- `RuntimeAdministration`: session/agent revocation and ledger event must be reviewed against shared RuntimeHost storage and revocation semantics.
- `Runtime`: separate security-denial events, runtime result persistence, mailbox replies and external provider execution; do not hold database transactions across model/provider calls.
- `ArtifactVault`: read-audit behavior is a separate security event and needs an explicit fail-closed/read-availability decision, not a mechanical domain-write conversion.

The previous sections for ResearchIntelligence and OperationsStore remain applicable. G1-05 remains IN_PROGRESS; all newly added regressions are AUTHORED, NOT EXECUTED.


## WhetzyGovernanceGateway — grant creation and authorization remediated; emergency revocation exception retained

The constructor now enforces the same resolved database as EventLedger. Owner grant creation verifies the Owner session using the active SQLite transaction connection, inserts the exact-scope read grant and appends `whetzy.read_grant_created` atomically. Authorization now inserts the request-id replay record, increments the grant quota and appends `whetzy.read_authorized` in one `BEGIN IMMEDIATE` transaction. If the audit append fails, the request and quota increment roll back and no authorization result is returned.

Emergency revocation remains a deliberate fail-closed exception: the grant is disabled and the transaction commits before the separate audit append. If the ledger is unavailable, the grant remains disabled; rolling the revocation back to preserve audit atomicity would leave a previously authorized grant active. This path is not described as atomic and remains an audit-reconciliation gap. A durable outbox/retry protocol should close that gap without weakening immediate revocation.

The runtime session is still verified before the authorization write transaction. Review whether the Runtime SessionAuthority can expose a transaction-bound verification contract on the same host database to fence a concurrent runtime-session revocation. No Whetzy repository read or write connector was invoked or activated; this remains a local authorization record/control plane only.

Added regressions for split-database rejection, grant-creation rollback and authorization request/quota rollback. Existing regression `test_revocation_remains_fail_closed_when_audit_append_fails` (current exact name in the test file) protects the emergency revocation behavior. The test module contains 20 methods total; all AUTHORED, NOT EXECUTED.


## RuntimeAdministration — atomic revocation with durable audit outbox

The prior implementation revoked agent/session credentials in a Runtime SessionAuthority transaction and appended the audit event afterward. A simple atomic rollback would be unsafe: if the ledger append failed, the revocation could be rolled back and the credential remain active. The remediation uses a durable outbox instead.

- `SessionAuthority.verify`, `revoke_session` and `revoke_agent` now accept an optional caller-owned SQLite connection. Existing callers remain compatible; RuntimeAdministration supplies its active transaction connection.
- RuntimeAdministration enforces that OwnerSessionAuthority, SessionAuthority and EventLedger resolve to the same database.
- Agent and individual-session revocation, transaction-bound Owner authorization, and successful ledger append now share one `BEGIN IMMEDIATE` transaction.
- If the ledger append raises, the revocation still commits together with a `PENDING` row in `runtime_admin_audit_outbox`; the original error is surfaced to the caller. This preserves immediate fail-closed revocation without silently losing the audit intent.
- Added Owner-authenticated `reconcile_audit_outbox`, which retries pending events and marks them reconciled in the same transaction as the hash-chain append. A failed retry leaves the outbox row pending.

Added regression coverage for both revocation types when ledger append fails, pending outbox persistence, successful retry/reconciliation, chain integrity and split-authority database rejection. The test module contains seven methods; AUTHORED, NOT EXECUTED.

Operational caveat: if the underlying database itself cannot commit (for example, disk-full or filesystem failure), neither revocation nor its outbox can be guaranteed durable by SQLite. Disk-full and power-loss drills remain open. No worker was activated; reconciliation is an Owner-invoked capability only.


## Follow-up continuation — Whetzy revocation outbox, Runtime database fence, ArtifactVault read audit

### WhetzyGovernanceGateway emergency revocation

Closed the previously documented missing durable-intent gap. The gateway now creates `whetzy_access_audit_outbox`. Emergency revocation updates the grant and attempts the ledger append in one `BEGIN IMMEDIATE` transaction. If the hash-chain append fails, the disabled grant and a `PENDING` audit intent commit together; the original failure is surfaced. Owner-authenticated `reconcile_audit_outbox` appends the pending event and marks it reconciled atomically. No connector or repository retrieval is performed.

The gateway now enforces that EventLedger, OwnerSessionAuthority and SessionAuthority resolve to the same database. Runtime-session verification for authorization now occurs using the same locked transaction connection as the request-id/quota/audit write, fencing a concurrent session revocation from racing between verification and grant consumption.

Regression coverage now checks emergency revocation outbox persistence/reconciliation and hash-chain verification, plus split runtime-authority rejection. Gateway tests: 21 methods; AUTHORED, NOT EXECUTED.

### AgentRuntime database boundary

AgentRuntime now rejects construction unless EventLedger, MissionStore, TaskScheduler and SessionAuthority all resolve to the same SQLite database. This closes a configuration mode where authenticated sessions, task leases and runtime records could silently diverge across files. Runtime tests: 30 methods; AUTHORED, NOT EXECUTED.

This is a storage-boundary guard only. It does not yet close all Runtime domain/audit split writes. Remaining Runtime work includes successful run-row/audit coupling, failure event/outbox handling, mailbox reply audit recovery, clearance-denial audit behavior, and tool-action outcome reconciliation. Provider/model/tool calls must remain outside SQLite write transactions.

### ArtifactVault read audit

ArtifactVault now enforces that any supplied OwnerSessionAuthority and SessionAuthority share its database with EventLedger. Protected artifact reads append `artifact.encrypted.read` in a transaction. If the append fails, the system persists a `PENDING` row in `artifact_audit_outbox`, denies the read (plaintext is not returned), and surfaces an access-denied error. An Owner-session-authenticated reconciliation method retries the hash-chain append and closes the outbox row atomically.

Added regression coverage for fail-closed read denial, pending audit persistence, Owner reconciliation and ledger-chain verification; also added split-Owner-authority rejection. ArtifactVault tests: 12 methods; AUTHORED, NOT EXECUTED.

All counts above are source-level test-method inventories, not executed coverage. No tests, workflows, Actions or runtime operations were executed. G1-05 remains IN_PROGRESS.


### AgentRuntime result and failure transaction parity — 2026-11-28

The successful execution boundary is now transaction-bound across the scheduler and runtime projection. TaskScheduler.submit_for_review() accepts validated optional runtime-run metadata; within one BEGIN IMMEDIATE transaction it inserts the pending task submission, transitions the task out of RUNNING, inserts runtime_runs, and appends both task.submitted_for_review and runtime.result.persisted to EventLedger. AgentRuntime no longer writes the run row or result event in separate commits. The artifact is deliberately created before this short transaction; if the database transaction fails, the content-addressed artifact may remain orphaned and must be handled by retention/reconciliation rather than by holding a SQLite lock across filesystem work.

The failure boundary now appends runtime.execution.failed in the same scheduler write transaction as task.failed and its retry/terminal/reconciliation transition. If either ledger append fails, the task transition and both events roll back together; the lease remains RUNNING and is left for the existing expiry/reconciliation path rather than being marked failed without its audit evidence. The non-transition fallback (when the task is no longer RUNNING) still appends the runtime failure event independently.

Added three regression methods in tests/test_runtime.py: successful run/submission/event parity, result-audit failure rollback, and failure-audit rollback. The existing provider-timeout regression now also asserts both failure events and hash-chain integrity. Runtime test inventory is 34 methods by source count; all are AUTHORED, NOT EXECUTED. This closes only the result/failure transaction split under the shared-file contract; mailbox reply audit recovery, tool-action uncertainty/reconciliation, clearance-denial fault behavior, orphan-artifact cleanup, and operational crash drills remain open.

Provider/model/tool/network calls remain outside SQLite write transactions. G1-05 remains IN_PROGRESS; no acceptance PASS is inferred.


### AgentRuntime tool-action lifecycle — 2026-11-28

Tool-action idempotency registration now re-verifies the live SessionAuthority token using the same BEGIN IMMEDIATE connection that inserts the IN_PROGRESS request. The transaction appends runtime.tool.action.started without exposing raw tool input. The external adapter remains outside all SQLite write transactions. After adapter success, the COMPLETED state/result JSON and runtime.tool.action.completed event commit together. If the adapter or result persistence has an uncertain outcome, the request becomes UNCERTAIN with runtime.tool.action.uncertain in one transaction; automatic replay remains blocked. Failures before adapter invocation are distinguished as FAILED with runtime.tool.action.failed. If the uncertainty audit append itself fails, the transaction rolls back and the request remains IN_PROGRESS, which the existing lease/action reconciliation path treats conservatively.

Added a regression for completion-audit failure after a simulated successful external side effect; it asserts one adapter invocation, UNCERTAIN state, no completed event, an uncertainty event and valid ledger chain. Existing idempotency and adapter-failure tests now assert lifecycle events. Runtime test module source inventory: 34 methods; AUTHORED, NOT EXECUTED. A revocation after the short pre-dispatch authorization transaction cannot recall an already-dispatched external action; this remains an explicit in-flight side-effect limitation. G1-05 remains IN_PROGRESS.


Tool-action terminal audit coverage was extended: failed budget reservation now removes the unstarted idempotency row and appends runtime.tool.action.reservation_failed in the same transaction; policy denial similarly removes the pending row and appends runtime.tool.action.denied atomically. Regression assertions cover both terminal events, absence of retained request rows and ledger-chain integrity. Runtime test module source inventory: 34 methods; AUTHORED, NOT EXECUTED.


### Durable mailbox reply lifecycle and interruption reconciliation — 2026-11-29

AgentRuntime now creates runtime_mailbox_replies with a unique (agent_id,message_id) key, content hash, provider/model identity, lifecycle status and optional immutable artifact/result references. Before any budget reservation or model call, the runtime repeats SessionAuthority verification inside BEGIN IMMEDIATE, rejects message-ID reuse with different content, returns the persisted response for an identical COMPLETED message, and refuses automatic replay for IN_PROGRESS, UNCERTAIN, FAILED or Owner-reconciled claims. The transaction inserts IN_PROGRESS and runtime.mailbox.reply_started together. Provider/model execution remains outside SQLite write transactions.

Successful reply artifact metadata, response JSON, COMPLETED state and runtime.mailbox.reply_generated commit together through _close_mailbox_reply. Failures before provider invocation become FAILED/runtime.mailbox.reply_failed; once the provider is invoked, transport, malformed output, artifact or completion-persistence failures become UNCERTAIN/runtime.mailbox.reply_uncertain. If uncertainty auditing also fails, the transaction rolls back and the claim remains IN_PROGRESS, which remains non-replayable. Budget reservations are settled/released by the existing path; provider request quota is consumed once dispatch begins.

Added Owner-only reconcile_mailbox_reply using the configured PolicyEngine OwnerSessionAuthority, same-DB transaction and evidence reference. It closes IN_PROGRESS/UNCERTAIN/FAILED claims as RECONCILED_UNCERTAIN with runtime.mailbox.reply_reconciled. This is intentionally a non-replay disposition: the system cannot infer whether a remote provider completed after a lost response, so reconciliation does not retry or fabricate a reply. Completed replies cannot be rewritten.

Added four regression methods: successful duplicate returns cached result and rejects content mismatch; provider timeout persists UNCERTAIN and blocks replay; pre-provider budget failure persists FAILED; completion-audit failure persists UNCERTAIN; Owner reconciliation and non-Owner denial are also covered (six mailbox-focused methods total). Runtime test source inventory: 40 methods; AUTHORED, NOT EXECUTED. Filesystem artifact orphan cleanup after DB failure remains open. No execution or acceptance PASS is claimed.


### ArtifactVault orphan ciphertext recovery — 2026-11-29

Closed the stale orphan-file cleanup gap with an Owner-authenticated, journaled reconciliation path. The constructor now creates `artifact_file_recovery`, which records a stable recovery ID, canonical relative path, observed file size/mtime, and DISCOVERED/DELETED state.

`reconcile_orphan_files` requires a live OwnerSessionAuthority token and uses the same SQLite database as the vault and ledger. Discovery is limited to stale files matching the vault's two-level content-addressed `.enc` layout. It excludes symlinks, malformed paths, temporary files, recent files, and every path already referenced by `protected_artifacts`. The observed size and nanosecond mtime are rechecked immediately before deletion, and database references are rechecked under `BEGIN IMMEDIATE`.

Discovery and deletion each append a hash-chained ledger event. The filesystem unlink remains outside the database transaction; if the process stops after unlink but before the recovery row is finalized, a subsequent Owner pass sees the missing file and safely completes the journal state. Files that change after discovery are retained for manual inspection rather than deleted. The operation is bounded by a caller-supplied limit and defaults to a one-hour minimum age.

Added a regression for Owner-token enforcement, stale orphan deletion, retention of a recent file, preservation of a live referenced artifact, recovery state and ledger-chain integrity. ArtifactVault test source inventory: 13 methods; AUTHORED, NOT EXECUTED. This closes the known orphan ciphertext cleanup implementation gap, but exact-SHA fault injection, concurrent writer races, filesystem permission failures and platform-specific symlink behavior remain in the final verification matrix. No tests or Actions were run; implementation status is distinct from verification status.


### AgentRuntime C0–C5 clearance denial transaction parity — 2026-11-29

Closed the split clearance-denial audit path for both task execution and tool invocation.

For task execution, compartment mismatch and C0–C5 denial now produce a structured `security.clearance.denied` event that is passed into TaskScheduler's atomic failure transition. `task.failed`, `runtime.execution.failed` and the security denial event commit in one `BEGIN IMMEDIATE` transaction. If the task has concurrently left RUNNING, the runtime failure and security denial events are still appended together in a short transaction. Ledger failure rolls back the task failure transition; the task remains RUNNING for lease expiry/reconciliation rather than being closed without evidence.

For tool invocation, clearance denial re-verifies the live SessionAuthority token on the same write connection used for `security.clearance.denied`. No idempotency claim, budget reservation or adapter invocation occurs before this denial record. Ledger failure aborts the denial path before any tool side effect.

TaskScheduler's atomic transition helper now supports a bounded list of additional audit events while preserving the existing single-extra-event call contract. Added two Runtime regression methods for task-denial audit rollback and tool-denial audit failure, and strengthened existing denial tests to assert event parity/order and hash-chain integrity. Runtime test source inventory: 42 methods; AUTHORED, NOT EXECUTED. Clearance denial implementation is complete for the reviewed task/tool paths; exact-SHA tests and concurrency/fault verification remain in the final local phase.


### ArtifactVault retention tombstone recovery follow-up — 2026-11-29

A second-pass review of `retention_sweep` found that metadata is disabled before filesystem unlink, intentionally preserving confidentiality if deletion fails. The orphan reconciler initially treated every metadata row as a live reference, which would have left a failed retention unlink permanently undiscoverable. It now treats enabled artifacts and legal-hold rows as protected references; disabled, non-held rows are retention tombstones eligible for cleanup after the configured age threshold.

The recovery journal now ignores already-DELETED history during discovery and can reopen a prior path record if the same content-addressed path reappears after a restore and later becomes expired. This preserves one stable recovery ID per relative path while resetting observed file identity and journal state only from DELETED. The regression now includes an expired disabled artifact alongside a generic orphan, a fresh file and a live referenced artifact. ArtifactVault remains at 13 authored test methods, NOT EXECUTED.


### ArtifactVault backup/restore path and transaction hardening — 2026-11-29

Backup and restore now share a strict content-addressed path resolver. Every manifest entry must map exactly to `<digest[0:2]>/<digest[2:]>.enc`; absolute paths, traversal, digest/path mismatches, symlink directories/files and non-regular file targets are rejected. Backup copies and manifest publication use temporary files plus atomic replacement; manifest symlinks are rejected.

Restore verifies the backup before mutation, stages and hashes ciphertext under temporary names, then acquires `BEGIN IMMEDIATE` for the short final path promotion, protected-artifact metadata insertion and ledger append. This prevents the concurrent orphan reconciler from observing a final content-addressed file between promotion and metadata registration. If the DB/audit transaction fails after a file promotion, the ciphertext remains unreferenced and is eligible for the Owner orphan recovery path; staged temporary files are cleaned in all normal exception paths. Existing vault ciphertext must match the verified backup hash before metadata is enabled.

Added two regression methods: manifest digest/path mismatch rejection, and injected restore-audit failure followed by Owner orphan recovery. ArtifactVault test source inventory: 15 methods; AUTHORED, NOT EXECUTED. Exact-SHA filesystem, concurrent restore/recovery, symlink and crash-point verification remains for final local validation.


### Transactional SQLite bootstrap and legacy schema fail-closed checks — 2026-11-29

Extended the database initialization audit beyond MissionStore and MissionPlanDispatcher. Constructor-time DDL/migrations for AgentMemoryIndex, LearningMemory, SessionAuthority, AgentRuntime, ArtifactVault, TaskScheduler, RuntimeOperationsSupervisor, RuntimeAdministration, RuntimeKeyRotationCoordinator, RuntimeSupervisor, RuntimeWatchdog and RuntimeHost are now serialized under explicit write transactions. ArtifactVault's former `executescript` block was replaced with individual statements so SQLite's implicit pre-script commit cannot split its schema initialization.

Known additive changes remain explicit: AgentMemoryIndex claim/contradiction metadata; Runtime action-request mission linkage; ArtifactVault legal hold; Scheduler lease token/dependencies/retry timestamp; RuntimeHost process ID; RuntimeOperations context-retention count. Required identity/data columns are checked before dependent indexes or recovery queries; incompatible legacy layouts abort initialization rather than being silently accepted. Targeted atomic rollback regressions were added for AgentMemoryIndex, LearningMemory, SessionAuthority and ArtifactVault. Canonical migration matrix updated.

This closes constructor transaction and fail-closed validation gaps for the reviewed modules. It does not certify every historical production schema, external SQLite writer, foreign-key graph, dynamic database path or multiprocess race. All added tests remain AUTHORED / NOT EXECUTED.


### Repository-wide schema-script transaction fence — 2026-11-29

The source inventory expanded to all 126 changed `src/wi/*.py` modules. Forty-eight modules used `executescript` for schema bootstrap. Each schema script now begins with `BEGIN IMMEDIATE;`, keeping its DDL/index/trigger statements in one explicit transaction until the owning connection context commits or rolls back. InstitutionalGovernance's second script was converted to individual trigger statements to avoid the implicit commit boundary between the base schema and its additive ratification migration.

A static regression scans all `src/wi/*.py` modules and verifies that every recognized script starts with the transaction marker. This closes the identified implicit-commit risk for those script blocks. It does not validate every existing table's historical shape, all foreign-key relationships, every external writer, or runtime crash/concurrency behavior. Tests remain AUTHORED / NOT EXECUTED.


### Direct-DDL initialization and JARVIS authority audit transaction — 2026-11-29

Second-pass review of source files with direct `CREATE TABLE` statements (rather than `executescript`) identified FinancialRecoveryControlPlane, InstitutionalGraph, DecisionJournal, OpportunityRegistry, ExecutiveAuthority, QuotaManager and InferenceUsageLedger constructors without an explicit schema write transaction. These initializers now use `BEGIN IMMEDIATE`.

ExecutiveAuthority also had a confirmed domain/audit split: it inserted `executive_authority_audit` and appended the ledger event separately. The method now re-verifies the Owner token inside the same write transaction, inserts the audit record, and calls `append_in_transaction`; the constructor rejects split databases against OwnerSessionAuthority and EventLedger. Regressions cover injected ledger failure rollback and database mismatch. Nine test methods in `tests/test_executive_authority.py`; AUTHORED / NOT EXECUTED.

No tests, Actions or runtime operations were executed. The source-level change is implemented; final exact-SHA verification remains pending.


### Institutional and Venture domain/audit split remediation — 2026-11-29

A source scan across all 126 changed `src/wi/*.py` modules identified confirmed split commits in DecisionJournal, OpportunityRegistry and VentureFoundry. Their domain writes now share `BEGIN IMMEDIATE` transactions with EventLedger via `append_in_transaction`. Mutable decision/outcome/opportunity/venture stage state is re-read under the write lock; stage updates use conditional row counts. VentureFoundry additionally re-verifies OwnerSessionAuthority on the same connection used for governance proof and decision persistence, and all three services enforce their shared-database contracts.

Regression methods inject EventLedger failures and assert that domain rows/statuses do not survive without their audit event. All new tests are AUTHORED / NOT EXECUTED.

The remaining direct `ledger.append()` call sites observed in the 126-module scan are standalone append-only CareerService events and fail-closed read/rejection audit events in ContextRegistry and the Whetzy source reader. Those call sites do not accompany a separate domain mutation in the reviewed paths; their read/audit failure contracts remain explicit. No Whetzy write access was enabled.


### Static SQLite domain-write / EventLedger call-site triage — 2026-11-29

Added scripts/audit_sqlite_transaction_ledger_coverage.py. It statically inventories literal INSERT/UPDATE/DELETE/REPLACE statements and EventLedger append/append_in_transaction calls across src/wi Python modules, grouped by enclosing function. It labels candidates for manual review: plain append beside a domain write, transactional-append candidate, domain write without same-function ledger call, and ledger-only call. These are triage labels, not proven defects or acceptance evidence; cross-function coordinators, outboxes, connection identity and dynamic SQL require manual review.

Added tests/test_sqlite_transaction_ledger_coverage.py with three synthetic fixtures covering the classifications. Tests are AUTHORED — NOT EXECUTED. The scanner has not been run against the candidate tree; no source-level findings or counts are claimed from it yet.


### Authorization race and schema-bootstrap follow-up — 2026-11-29

A second-pass review found that the seven primary InstitutionalGovernance writer paths already used `BEGIN IMMEDIATE` and `append_in_transaction`, but some verified Owner/runtime tokens before acquiring the write lock. A concurrent session revocation could therefore race between authorization and mutation. The shared `_owner` and `_agent` helpers now accept the active SQLite connection, and the following methods re-verify the live session inside the same transaction that writes state and appends the ledger event: `appoint_seat`, `revoke_seat`, `create_docket`, `convene`, `attend`, `suspend_docket` and `submit_amendment`. This tranche is limited to those seven paths; other governance writer/read paths still require the same call-graph and authorization-boundary review.

The review also found that direct-DDL constructors in `PublicWebResearch` and `WhetzyGovernanceGateway` were not yet explicitly serialized. Both now acquire `BEGIN IMMEDIATE` around table creation and additive gateway-column migration. The PublicWebResearch quota remains a deliberately separate committed reservation before the external adapter call; a regression now asserts that provider timeout does not refund the daily request, preventing retry-based quota bypass. Result rows and their completion event remain atomic after the adapter returns.

A separate test defect was corrected in `tests/test_runtime_administration.py`: the session-revocation audit-failure regression patched the legacy `ledger.append` method although production uses `append_in_transaction`, and referenced a local restoration variable from a different test method. It now patches the actual transaction-aware method with scoped restoration, then checks that revocation remains effective and the pending outbox reconciles.

All affected regression tests are AUTHORED — NOT EXECUTED. No static auditor, test, workflow, runtime, provider, worker, Whetzy write, financial action, merge or deployment was run or activated. These source corrections do not constitute an acceptance PASS. Continue the method-by-method review of remaining governance paths, runtime action/revocation boundaries and legacy schema compatibility before the final exact-SHA local phase.


### InstitutionalGovernance authorization coverage — expanded review, 2026-11-29

The initial seven-path authorization correction was extended after a method inventory of the full 1,380-line InstitutionalGovernance module. All 17 reviewed governance mutation paths now acquire `BEGIN IMMEDIATE`, verify the Owner/runtime session on that same connection, persist the domain/journal mutation and append the EventLedger event through `append_in_transaction`. The 17 paths are: seat appointment/revocation; docket creation/convening/attendance/suspension; amendment, recusal, motion and vote submission; docket resolution; Owner ratification and invalidation; decision-context recording; implementation linking and independent review; and decision-outcome recording.

For independent implementation review, the runtime principal's department and skill eligibility checks now also occur after transaction-bound session verification. Added an AST regression that enumerates these 17 writer methods and asserts the write lock, transaction-aware ledger append and connection-bound authority verification. The regression is AUTHORED — NOT EXECUTED. Read-only governance endpoints and any future writer methods remain subject to separate authorization and data-access review.


### Runtime execution, independent review and key-rotation continuation — 2026-11-29

A further runtime review identified three transaction/security boundaries and corrected them:

1. **Task execution after revocation.** `AgentRuntime.execute_one` now revalidates the live runtime session immediately after the scheduler claims a task, and again after resource/provider-quota reservation immediately before provider invocation. If the session was revoked during model selection, the provider is not called, the just-reserved daily quota and resource budgets are released, and the task follows the existing failure/retry path. This narrows the revocation window; it does not claim that a provider call already in flight can be atomically cancelled by a database revocation.
2. **Independent submission review.** Reviewer session verification and the qualification snapshot now occur on the same `BEGIN IMMEDIATE` connection as the submission/task state transition. The runtime result projection (`runtime_runs`) is updated in that same transaction rather than in a second post-commit write from `AgentRuntime.review`. A ledger append failure therefore rolls back the task, submission and runtime projection together.
3. **Signing-key rotation.** The operation ID is now claimed transactionally before calling the external secret manager, so duplicate/concurrent IDs cannot stage the same operation twice. Owner session verification is bound to the claim transaction, including pending-restart retries. Stage failures, activation failures, rollback failures and restart outcomes receive explicit durable states/events. Failed rollback escalates to `OWNER_INTERVENTION_REQUIRED`; no automatic retry of an uncertain external activation is introduced.

New regression coverage is AUTHORED — NOT EXECUTED: revocation during model selection blocks provider invocation and releases quota; review-ledger failure rolls back the runtime projection; revoked reviewers cannot accept; duplicate rotation IDs do not trigger a second staging call; secret staging and activation failures are recorded; failed rollback escalates for Owner intervention.

The remaining review boundary includes in-flight provider/tool side effects (which remain inherently uncertain after external invocation), interrupted `RESTARTING` recovery semantics, and the exposure/consumer contract of unauthenticated governance metadata projections `list_bodies` and `list_seats`. These are not being silently treated as closed. No test, script, static auditor, provider, worker, runtime, financial operation or deployment was run or activated.


### Governance metadata read-boundary clarification — 2026-11-29

The two low-level inventory methods `InstitutionalGovernanceEngine.list_bodies()` and `list_seats(body_id)` do not independently accept a session token. The current Mission Control route `GET /api/owner/economy/governance` authenticates the Owner token and verifies role=OWNER / actor_id=FGT before calling either method. Therefore the HTTP route is FGT-gated; the methods are trusted in-process service projections, not standalone public endpoints. Remaining work is to inventory all direct in-process consumers and preserve this trust-boundary contract if the engine is exposed through another adapter. The earlier note is narrowed accordingly; no unsupported claim of an unauthenticated HTTP endpoint is made.


### Interrupted signing-key restart reconciliation — 2026-11-29

Closed the previously open `RESTARTING` crash-recovery gap without introducing blind replay. Added `reconcile_interrupted_restart`, an Owner-authenticated, transaction-bound reconciliation method that accepts an explicit observed outcome (`ACCEPTED`, `NOT_ACCEPTED`, or `UNKNOWN`) and 1–32 unique evidence references. Outcomes map to `RESTART_REQUESTED`, `RESTART_PENDING`, or `RESTART_OUTCOME_UNCERTAIN`. The latter is deliberately non-retryable; it remains held for manual investigation. Reconciliation is immutable and idempotent only for the same outcome/evidence pair, and emits a ledger event in the same transaction. A regression covers UNKNOWN outcome, idempotent replay, and refusal to retry uncertain restart state. AUTHORED — NOT EXECUTED.


The key-rotation coordinator constructor now also rejects split-database wiring across EventLedger, OwnerSessionAuthority and SessionAuthority. This is required because the live Owner verification and operation claim intentionally share one SQLite connection; using an authority backed by another file would invalidate that transaction-bound guarantee. A constructor regression was authored, not executed.


### Direct task-acceptance path and regression harness cleanup — 2026-11-29

Extended the same transaction-bound reviewer verification to the scheduler's direct `complete()` path (not only `review_submission()`). It now re-reads the current task/lease under `BEGIN IMMEDIATE`, verifies the independent evaluator session and skill assessment on that connection, updates the task and any existing `runtime_runs` projection, and appends `task.accepted` atomically. A revoked evaluator or ledger failure cannot commit a terminal transition.

The source review also found three existing scheduler regression methods that restored the wrong EventLedger method after injecting failure: they patched `append_in_transaction` but restored `append`. Corrected all three restorations and extended the completion rollback regression to assert the runtime result projection is rolled back too. These tests are AUTHORED / NOT EXECUTED.


### Final external-action revocation boundaries — 2026-11-29

Extended revocation checks through the external execution boundary:

- Task execution revalidates the session after the provider returns and after budget settlement, before artifact publication. If the session was revoked in flight, generated output is discarded, the consumed provider request/budget remains charged, and the task follows the terminal denial path.
- Tool execution revalidates after policy authorization immediately before adapter invocation. Revocation before invocation releases the reserved tool budget and records a pre-adapter failure. It also revalidates after the adapter returns; if revocation occurred during an external action, the request is marked `UNCERTAIN`, never falsely reported as completed or automatically replayed.
- Regression tests cover revocation during policy evaluation (adapter not called), revocation during tool adapter execution (uncertain outcome), and revocation during provider generation (no artifact publication; provider usage remains charged).

These checks narrow the race windows and preserve conservative accounting. They do not make a remote provider or external tool transactionally cancellable after invocation; uncertain outcomes still require explicit reconciliation. All regressions are AUTHORED — NOT EXECUTED.

### Secret staging, activation and restart uncertainty closure — 2026-11-29

The key-rotation state machine now records each external side-effect boundary before invocation and refuses blind replay:

- A failed or interrupted `stage_rotation()` is `STAGE_OUTCOME_UNCERTAIN`, not `STAGE_FAILED`: a timeout may occur after the secret manager created an orphaned version. Owner reconciliation records FOUND / NOT_FOUND / UNKNOWN with evidence. FOUND becomes `STAGED_SECRET_RECOVERY_REQUIRED`; no automatic activation is attempted because the staged key bytes may not be recoverable in the interrupted process. UNKNOWN remains held. NOT_FOUND is recorded as `STAGE_FAILED`.
- Activation is now claimed as `ACTIVATING` in SQLite and EventLedger before `activate_version()`. If the adapter raises before a definitive response, the state is `ACTIVATION_OUTCOME_UNCERTAIN`; it is not mislabeled as a definite failure. If activation returned successfully but runtime key persistence then fails, rollback is attempted; a failed rollback still escalates to `OWNER_INTERVENTION_REQUIRED`.
- Owner reconciliation for activation records ACTIVATED / NOT_ACTIVATED / UNKNOWN with evidence. Every result remains a recovery-required state; the system does not assume that runtime session keys and external secret activation are synchronized, and it never performs automatic key synchronization or replay.
- The initial restart request now enters `RESTARTING` and emits its start event before contacting the process manager. Adapter exceptions or malformed responses become `RESTART_OUTCOME_UNCERTAIN`; only an explicit `accepted: false` response is retryable as `RESTART_PENDING`. The same rule applies to retries. Uncertain requests cannot be retried until Owner reconciliation.

Added regression coverage for stage timeout reconciliation, orphaned staged secret handling, activation interruption, external activation uncertainty, restart transport errors, retry transport errors, and non-replay. All tests are AUTHORED — NOT EXECUTED.


### Owner API for explicit key-rotation reconciliation — 2026-11-29

Mission Control now exposes `POST /api/owner/runtime/reconcile-key-rotation` with an explicit `phase` discriminator (`stage`, `activation`, `restart`). It dispatches only to the corresponding Owner reconciliation method, rejects phase-inappropriate fields, and requires the authenticated principal's actor ID to equal the coordinator's canonical Owner ID. The existing rotate/retry routes now enforce the same canonical identity and reject unexpected payload fields. Restart retry claims also append a same-transaction EventLedger event before calling the external process manager. HTTP contract regressions are authored, not executed.


### External-action reconciliation HTTP trust boundary — 2026-11-29

A source audit found that Mission Control's action reconciliation routes were calling the low-level `resolve()`, `history()` and `list_unresolved()` APIs using only an Owner ID copied from an earlier principal check. That left a revocation window between HTTP authentication and the durable action/budget transaction.

Corrected the HTTP boundary:
- `POST /api/owner/runtime/actions/reconcile` now calls `resolve_authenticated()`; Owner session verification occurs inside the same `BEGIN IMMEDIATE` transaction as action state, budget disposition, reconciliation audit and EventLedger changes.
- The unresolved-action inventory and history GET routes now use new authenticated methods that verify the Owner session on the same SQLite read transaction as the returned rows.
- Invalid/revoked sessions retain 401 semantics; a valid session for a different configured Owner remains forbidden.
- History query inputs are bounded and validated.

Added regression coverage for transaction-bound inventory/history reads and revoked Owner sessions across the HTTP endpoints. Tests authored, not executed.


### Resource-budget reconciliation Owner-session binding — 2026-11-29

Extended the reconciliation trust-boundary audit to the separate resource-budget recovery endpoint. The prior route authenticated a principal and then called `reconcile_reservation(owner_id=...)`, leaving a revocation window before the reservation/audit transaction. Added `reconcile_reservation_authenticated()`, which verifies the live Owner session on the same `BEGIN IMMEDIATE` connection used to mutate the reservation, write immutable reconciliation evidence, and append EventLedger. Mission Control now uses that method and maps a revoked session to HTTP 401. Regression coverage verifies the session check is transaction-bound and a revoked session leaves the reservation unchanged. Tests authored, not executed.


### Task-lease and supervisor-tick reconciliation HTTP authorization — 2026-11-29

The reconciliation trust-boundary review found two more Owner recovery endpoints that accepted a principal snapshot but did not revalidate the session in the state-transition transaction. Closed both:

- `TaskScheduler.owner_release_after_reconciliation_authenticated()` is now used by `POST /api/owner/tasks/reconcile-expired`. The route enforces the scheduler's configured Owner identity, exact payload fields, and session verification inside the task-queue/evidence/EventLedger transaction.
- Added `RuntimeSupervisor.resolve_interrupted_authenticated()`; `POST /api/owner/runtime/reconcile` now uses it, enforcing the supervisor's configured Owner identity and transaction-bound session verification while closing the interrupted tick.
- Revoked sessions return 401 and cannot mutate either state machine.

Regression coverage was added for both service-level transaction binding and HTTP dispatch/revocation. Tests authored, not executed.


### Owner-controlled resource-budget configuration — 2026-11-29

Extended transaction-bound Owner authorization to the resource-budget configuration surfaces:
- `set_limit_authenticated()` verifies the Owner session inside the limit upsert and ledger transaction.
- `set_alert_policy_authenticated()` verifies inside the alert-policy transaction.
- `record_provider_usage_evidence_authenticated()` verifies inside the append-only calibration evidence transaction.
- Mission Control's budget limit and alert-policy routes now enforce canonical Owner identity, exact payload fields, and use the authenticated service methods. Revoked sessions cannot mutate configuration.

Service-level and HTTP regressions were authored for transaction-bound verification and no mutation after revocation. Tests not executed.


### Schedule registry Owner-session hardening — 2026-11-29

The schedule registration and dispatch routes previously relied on a principal snapshot and passed its actor ID to the registry. Added a configured Owner identity to `ScheduleRegistry` (default FGT, explicitly overridable at construction) and authenticated service methods:

- `register_daily_authenticated()` verifies the live Owner session inside the same `BEGIN IMMEDIATE` transaction as the schedule row and EventLedger event.
- `dispatch_occurrence_authenticated()` verifies the Owner session inside the occurrence-read transaction and revalidates it in a second immediate transaction immediately before scheduler enqueue. The registry still requires the occurrence to be materialized and the target mission to be already QUEUED in the same department; deterministic task identity and immutable-binding checks remain in place.
- Mission Control now enforces canonical Owner identity and strict payload fields for schedule registration and dispatch. Invalid sessions return 401; noncanonical Owner sessions are forbidden.
- The one-shot materialize route still has an HTTP Owner precheck but its poller is also used by the explicitly started background loop. It is not described as transaction-bound by this change; its lifecycle/authorization boundary remains a separate review item.
- Added service regression coverage for transaction-bound registration, revoked-session no-mutation, and dispatch revalidation before enqueue. Tests authored, not executed.


### Agent-memory Owner authorization transaction binding — 2026-11-29

The AgentMemoryIndex write paths previously verified FGT Owner authority before opening their write transactions. Updated the shared `_owner()` verifier to accept a caller-owned SQLite connection and moved live session verification inside each `BEGIN IMMEDIATE` transaction for:
- context indexing and pending-review event creation;
- Owner review/approval or rejection;
- memory supersession;
- memory revocation and linked context disablement.

The Owner identity check remains explicitly pinned to constitutional FGT. Session revocation therefore serializes against the memory lifecycle write rather than relying on a stale pre-transaction principal snapshot. Added regression coverage for transaction-bound verification and no state change after revocation. Tests authored, not executed.


### Institutional ContextRegistry Owner-session binding — 2026-11-29

Context publication and disablement now expose authenticated service methods that verify the live canonical Owner session inside the same `BEGIN IMMEDIATE` transaction as the context row and EventLedger mutation. Mission Control's publish/disable routes enforce the configured registry Owner identity, exact payload contracts, and call these authenticated methods. A session revoked between the HTTP principal check and the write transaction is denied without changing context state. Encryption and provenance validation remain prerequisites; plaintext publication remains prohibited when encryption is unavailable. Regression coverage added for transaction binding and revoked-session no-mutation. Tests authored, not executed.


### Institutional context, memory, pilot and executive authorization wave — 2026-11-29

ContextRegistry Owner administration now has authenticated service methods for compartment-policy changes, legal-hold placement/release, legacy-expiry inventory/migration, retention preview/sweep, and encrypted export. Each verifies the live canonical Owner session inside the same SQLite transaction as the associated read or mutation. Export now holds one immediate transaction across authorization, record selection, decrypt/integrity verification, and EventLedger append. Context batch retrieval was consolidated into one immediate transaction covering ACL/policy/freshness checks, decryption/integrity verification, and per-record retrieval audit events; a failed batch does not leave partial access-audit events.

AgentMemory indexing now acquires its immediate transaction before reading the referenced context and verifying source metadata, removing the earlier pre-lock context TOCTOU window. Owner get/list/review-queue/summary/export reads verify the Owner session inside their read transaction; export also invokes the authenticated ContextRegistry export path.

ReadOnlyPilot now verifies Owner sessions inside prepare/acceptance transactions and independent reviewer sessions inside the independent-review transaction. Pilot list/detail methods and Mission Control GET routes now use transaction-authenticated Owner service methods.

ExecutiveAlertQueue list/summary reads and acknowledge/assign/resolve/lifecycle writes now verify the live FGT Owner session inside their read/write transaction. ExecutiveAuthority snapshot similarly verifies FGT inside the read transaction; authority decisions already reverified inside the audit transaction.

Mission Control now resolves an OwnerSessionAuthority by matching the target service's configured Owner identity rather than relying on a shared ambient variable. This also fixes previously unresolved references in action reconciliation, supervisor reconciliation, resource-budget, schedule and task reconciliation handlers. Context routes resolve the authority after attaching the registry, including distinct Owner IDs.

Regression tests were added for context governance/retention/export, context HTTP routes, AgentMemory read/export, pilot Owner/reviewer/read paths, executive alerts and executive-authority snapshots. Tests are authored, not executed. No runtime, retention sweep, pilot execution, provider, financial action, deployment or merge was performed.


### Mailbox retention and Owner oversight hardening — 2026-11-29

Mailbox retention preview, destructive retention sweep, and Owner outbox inspection now require an OwnerSessionAuthority and bearer token, revalidated inside the same SQLite read/write transaction. The former owner_id-string-only access path is no longer sufficient for these operations. Mission Control resolves the authority matching the mailbox's configured Owner identity for both retention and outbox routes; the sweep endpoint rejects unknown request fields and records no success until the service returns. Regressions cover transaction-bound verification, revoked-session no-erasure, and the HTTP route. Tests authored, not executed.


### Schedule one-shot materialization authorization closure — 2026-11-29

The previously tracked one-shot /api/owner/schedules/materialize exception is now closed. SchedulePoller exposes poll_once_authenticated(), which verifies the configured Owner session inside the poll-claim transaction and appends schedule.poll.owner_requested in that same transaction before materialization begins. Mission Control now calls this authenticated method, enforces the poller's registry Owner identity, and rejects request fields. The explicitly started background loop continues to use the internal poll_once() path; it is not exposed as an unauthenticated HTTP action. Regressions cover transaction-bound verification and revoked-session no-poll. Tests authored, not executed.



## Executive Intelligence read-authorization continuation — 2026-11-29

- Source review found check/use windows in ExecutiveBriefing stored/list reads and ExecutiveTelemetry's ledger/mission snapshot: Owner authorization occurred before opening the protected read connection. ExecutiveBriefing's final write also lacked a same-transaction session recheck.
- ExecutiveBriefing now verifies Owner sessions inside read transactions for stored briefing lookup, mission/approval projections and `get()`; its final immutable insert revalidates in the write transaction before insert and EventLedger append.
- ExecutiveTelemetry now verifies Owner in the same read transaction as ledger chain verification, latest-event projection, event count and mission counts. EventLedger added connection-aware `verify_chain_in_transaction` and `list_events_in_transaction` helpers; existing APIs delegate without breaking callers.
- Both executive services now reject mismatched resolved database paths across service, EventLedger and OwnerSessionAuthority.
- Added regression coverage for in-transaction session verification and split-database rejection. All tests are AUTHORED / NOT EXECUTED.
- Detailed audit: `docs/WI_EXECUTIVE_INTELLIGENCE_READ_AUTHORIZATION_AUDIT_2026-11-29.md`.
- Remaining: service-specific auth for downstream telemetry adapters; direct-read authorization for InstitutionalGovernanceEngine read methods; legacy CouncilGovernance caller/authority audit. No test, scanner, migration, workflow, runtime or provider was executed.



## Institutional Governance Owner-read continuation — 2026-11-29

- Moved `list_decision_journal`, `list_dockets` and `get_docket` Owner verification into the same SQLite read transaction as their queries.
- `list_bodies` and `list_seats` now require an Owner token and verify it on the active read connection; Mission Control passes its authenticated token into both.
- Added regressions for connection-bound verification and revoked-session denial across all five read methods. AUTHORED / NOT EXECUTED.
- Legacy `CouncilGovernance` is not wired in RuntimeHost or Mission Control; its actor-ID-based API and split ledger writes remain unsafe for reuse. It is tracked as legacy/security-review-required, not removed.
- Detailed report: `docs/WI_INSTITUTIONAL_GOVERNANCE_READ_AUTHORIZATION_AUDIT_2026-11-29.md`.



## Executive telemetry downstream adapter authorization — 2026-11-29

- ResourceBudgetLedger `summary_authenticated` and ScheduleRegistry `metrics_authenticated` now verify the live Owner session in the same read transaction as their respective database projections.
- ExecutiveTelemetry uses those authenticated adapters, not raw owner_id-only budget summary or unauthenticated schedule metrics.
- Added service tests for transaction-bound session verification and revoked-session denial. AUTHORED / NOT EXECUTED.
- The snapshot remains a collection of separately observed service states, not a single globally serializable snapshot; in-memory worker/lifecycle status is non-persistent. Security findings and business finance remain UNAVAILABLE, not fabricated.



## WI-CIF documentation + authorization read-continuation snapshot — 2026-11-29

- Exact branch HEAD: `785dd21db924e850e9d8e9ea53e240806214f1d4`.
- Base: `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`; compare: 3,500 commits ahead / 0 behind.
- PR #25: OPEN / DRAFT / unmerged; live GitHub Pulls API reports `mergeable=true`, `mergeable_state=clean`; 542 changed files, +104,442 / -1,486.
- New documentation: global open-source landscape, verified repository discovery catalog, WI Collective Intelligence Fabric architecture proposal, non-destructive integration blueprint, Executive Intelligence authorization audit and Institutional Governance authorization audit. README, documentation index, technology doctrine, transaction audit and continuation handoff updated.
- Source hardening: EventLedger connection-bound read helpers; ExecutiveBriefing and ExecutiveTelemetry transaction-bound Owner checks; same-database wiring checks; authenticated ResourceBudgetLedger summary and ScheduleRegistry metrics; InstitutionalGovernanceEngine Owner read APIs now transaction-bound; Mission Control passes explicit Owner tokens for governance body/seat inventories.
- Added regression methods in executive briefing, executive telemetry, resource-budget, schedule-registry and institutional-governance tests. All tests are AUTHORED / NOT EXECUTED. No static auditor, test suite, script, migration, workflow, runtime, provider or worker was executed.
- Global repo discovery is an initial source-checked shortlist, not a complete global audit. No external dependencies installed or executed. WI-CIF remains a proposal, not operational code.
- Legacy `CouncilGovernance` is not wired in RuntimeHost/Mission Control; classified LEGACY_NOT_WIRED_IN_CURRENT_RUNTIME / SECURITY_REVIEW_REQUIRED_BEFORE_REUSE.
- No Whetzy writes, financial operations, wallet actions, merge or deployment. Keep PR #25 Draft pending complete verification, independent review and explicit FGT approval.



## MissionPlanDispatcher service authorization correction — 2026-11-29

The direct mission-plan approval/dispatch service no longer accepts a canonical Owner ID string as proof of authority. It requires a live OwnerSessionAuthority token, rejects split database wiring and verifies the session inside the same write transaction as plan approval, mission/task changes and ledger appends. Mission Control forwards its service-specific authority and original token. Regression coverage is authored, not executed. See `WI_MISSION_PLAN_DISPATCHER_AUTHORIZATION_AUDIT_2026-11-29.md`.



## InstitutionalGraph and DecisionJournal service-boundary authorization — 2026-11-29

- Graph Owner façade now performs live FGT session verification inside the graph's read/write transaction, not in a separate pre-check connection. Split database authority is rejected.
- DecisionJournal.resolve now requires a real OwnerSessionAuthority token and verifies it inside the same write transaction as the outcome update and EventLedger append.
- Tests authored for transaction binding, revocation and no mutation; NOT EXECUTED.
- The graph and DecisionJournal are implemented foundations but are not RuntimeHost-wired; reuse them in WI-CIF rather than duplicating. Full integration and exact-SHA verification remain pending.



## OpportunityRegistry approval authorization correction — 2026-11-29

Owner approval of an opportunity no longer trusts a caller-supplied `actor_id`. It requires a live OwnerSessionAuthority token verified inside the same write transaction as the status transition and EventLedger append. The service rejects split database wiring. Regression tests are authored, not executed. See `WI_OPPORTUNITY_REGISTRY_AUTHORIZATION_AUDIT_2026-11-29.md`.



## DecisionJournal and OpportunityRegistry authenticated read projections — 2026-11-29

Added transaction-bound Owner read façades for DecisionJournal decision/forecast/Brier projections and OpportunityRegistry detail. Revoked sessions cannot access these projections through the new façades. Tests authored, not executed. Raw reads remain internal primitives pending caller inventory.
