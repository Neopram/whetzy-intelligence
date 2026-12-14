# AXIOM-156 — Writer and transaction attribution, batch 1

Date: 2026-12-14  
Repository: Neopram/whetzy-intelligence  
Branch: execution/wi-code-config-closure-2026-12-04  
Reviewed PR HEAD: 0be15323fd2fe41933839885564677759d1fda5d  
Source candidate artifact: workflow 49298011162, artifact 16754634237, generated from snapshot ce0aeaf65633ceaeb18d691d3b42646d0d3d480c

## 1. Scope and result

This tranche manually attributes SQL write, DDL and transaction candidates for five high-density core modules: InstitutionalGovernance, AgentMailbox, SessionAuthority/AgentRuntime, Academy and TaskScheduler.

| Candidate family | Scanner candidates | Manual disposition |
|---|---:|---|
| SQL domain-write tokens | 93 | 88 SQL mutation candidates; five lexical matches are BEFORE UPDATE trigger DDL false positives |
| Schema / DDL | 40 | All 40 linked to schema creation, index, trigger or migration sites |
| Transaction boundaries | 88 | 68 write transactions, one conditional runtime evidence transaction, 19 read/query contexts |
| Filesystem mutations | 18 | Eight real directory/temp/file operations; ten string-normalization false positives |
| Thread/process construction | 1 | Bounded ThreadPoolExecutor within execute_parallel |
| Thread/process/loop start | 1 | pool.submit within the same bounded call |

These are AST/token candidate counts from the exact scanner artifact. They are not counts of unique logical mutations, defects or live activities.

## 2. Source provenance

The five source blob SHAs at the reviewed PR HEAD:

| Module | Source blob SHA |
|---|---|
| src/wi/institutional_governance.py | 1d5a233ff2a3b0a4d5949bf3018a9dfce1f33bf5 |
| src/wi/mailbox.py | 978143e7b912f2407e248ea87b83dbef573210c0 |
| src/wi/runtime.py | 01aa17fa42e1f194774e0f8f2402471682195e7d |
| src/wi/academy.py | c8565a8f891ad6661591622227000fa82afef3ea |
| src/wi/scheduler.py | fc57aa5cc5d06b8dcecc1491605d26a2d6aa6d96 |

Exact line arrays, false-positive classifications and method scopes are preserved in config/wi_writer_transaction_attribution_batch1_2026-12-14.json.

## 3. Per-module findings

### InstitutionalGovernance

- 21 SQL write tokens; two are false positives because UPDATE appears in trigger DDL. Four DDL candidates; 23 transaction boundaries, of which five are read transactions.
- RuntimeHost constructs this service with the canonical WI-OPS database and EventLedger (conditional on Owner sessions).
- **Startup writer:** construction invokes _register_configured_bodies, which upserts governance_bodies from configuration. That method does not append an EventLedger event. It is a config-reconciliation writer, not a user decision event.
- Operational governance mutators in this tranche use BEGIN IMMEDIATE and append their EventLedger entry on the same connection/transaction.

### AgentMailbox

- 20 SQL write tokens; two are trigger-DDL false positives. Six DDL candidates; 13 transaction boundaries, including five read/query contexts.
- **Constructor migration:** schema upgrades are applied during construction. When encryption is available, legacy message payload rows are rewritten in place to encrypted form. The source does not append a message-level event for this migration.
- Normal send/claim/defer/respond/read/uncertain/retention operations use caller-owned transactions. _record_event appends the local message event and optional EventLedger communication envelope on the same connection.
- Retention sweep records an EventLedger event for each erased message payload. The separate deletion of old agent_mailbox_rate_events rows is not individually evented.
- The _connection context manager explicitly commits on success and rolls back on exception.

### SessionAuthority and AgentRuntime

- 18 SQL write candidates; 10 DDL; 20 transaction boundaries.
- SessionAuthority persists signing-key state, issues runtime-session rows, revokes session/agent records and rotates signing-key state. Those direct methods do not append EventLedger events themselves. RuntimeAdministration supplies a separate Owner-facing wrapper with ledger/audit-outbox recording for revocation; this finding does not assume every caller bypasses that wrapper.
- AgentRuntime has three classes of durable state: provider usage counters, mailbox reply claims and tool action/idempotency claims. Provider counters are updated in brief DB transactions but do not append EventLedger events in those counter transactions.
- **Provider boundary:** execute_one reserves budgets, checks the daily usage limit and revalidates qualification/context before invoking the provider adapter outside a SQLite transaction. It then settles budgets, writes the result artifact and submits the task for independent review. Failure paths distinguish unknown provider outcome from response received but not committed.
- **Mailbox-reply boundary:** a durable IN_PROGRESS claim and start event are committed before model invocation. The provider call and budget settlement occur outside the SQLite transaction. The result artifact and terminal COMPLETED or UNCERTAIN/FAILED state are persisted in a later transaction. A failed terminal audit leaves the durable claim in progress and blocks automatic replay.
- **Tool boundary:** the idempotency claim and runtime.tool.action.started event commit first; budget reservation and policy approval follow; a second transaction commits dispatch_authorized immediately before adapter invocation. The adapter runs outside SQLite. Completion or uncertain/failure status and EventLedger are committed later. Pre-dispatch reservation/policy denials delete the claim and append a corresponding event within the same transaction.
- ArtifactStore creates content-addressed directories, writes a temporary file and atomically publishes with os.replace. These file mutations are not part of the SQLite transaction that may later store the artifact reference.
- execute_parallel uses a bounded ThreadPoolExecutor (up to eight workers and 32 supplied sessions) inside the explicit caller invocation. The context waits for submitted futures; this is not a resident background service.

### Academy

- 17 SQL write tokens; one is a trigger-DDL false positive. Thirteen DDL candidates; 22 transaction boundaries, including nine read/query contexts.
- Constructor validates that EventLedger, KnowledgeRegistry, CareerService, MeritEngine, SuccessionRegistry, Owner authority and Runtime authority share the canonical WI-OPS database before initializing schema and seeding curriculum.
- New curriculum rows append a ledger event in the same DB connection context; an identical immutable version is not rewritten.
- Assessment, certification, revocation, mentorship and promotion paths compose KnowledgeRegistry/CareerService projections and ledger append within the caller-owned transaction.
- SuccessionRegistry's *_in_transaction methods append EventLedger events using the same supplied connection. Academy also records an academy_succession_events projection in that transaction; this local record supplements, rather than replaces, EventLedger.
- The two filesystem candidates are timestamp/string normalization, not filesystem changes.

### TaskScheduler

- 17 SQL write tokens, seven DDL candidates and ten transaction boundaries.
- Constructor binds the store to the canonical EventLedger/MissionStore database. Queue schema initialization occurs under BEGIN IMMEDIATE.
- _atomic_transition is the central mutation helper: it optionally verifies an agent session, applies the state change, then appends the primary and any additional EventLedger events before commit.
- Enqueue, lease claim, heartbeat/checkpoint, submission/review, completion, failure, cancellation, expiry reconciliation and Owner release use the same event-boundary pattern, directly or through that helper.
- Owner release from BLOCKED_RECONCILIATION requires live Owner authentication, evidence references and HOLD_FOR_MANUAL_REVIEW; requeue is refused while mission actions or resource reservations remain unresolved. It never invokes a model or tool.
- Six of the seven filesystem scanner matches are string/date normalization; one is constructor directory creation.

## 4. Cross-component interpretation

The code has several distinct mutation types; they should not be collapsed into a single database-writer category:

1. **Business events with same-transaction EventLedger append:** governance decisions, mailbox message lifecycle, Academy evidence/certification/succession and scheduler queue transitions.
2. **Constructor/configuration/migration writes:** governance body synchronization, mailbox legacy payload encryption, session signing-key bootstrap, Academy/Runtime schema migrations. These require explicit startup/drain ownership even when they are not user-facing domain events.
3. **Internal counters and authority state:** provider usage counts and SessionAuthority records. Some have separate budget or Owner audit wrappers, but not every direct component method appends EventLedger itself.
4. **External-effect workflow:** providers and tools execute outside SQLite transactions. Durable pre-call claims, budget reservations, dispatch events and post-call terminal/uncertain states reduce replay risk but do not create a distributed ACID transaction with the external system.
5. **Filesystem artifact writes:** temporary file plus atomic replace is an independent persistence channel and must be reconciled with DB references and artifact retention.
6. **Bounded concurrency:** execute_parallel creates a call-time thread pool; it is not a permanent daemon, but it does admit multiple operations while the call is running.

For a future quiescence protocol, the relevant invariant is not merely no SQLite transaction open. It must also close new task/tool/provider admission, account for in-flight adapter calls, preserve unresolved idempotency/action claims, reconcile budget reservations, wait for bounded thread pools and service supervisors, and settle artifact writes/references before capture.

## 5. Deferred regressions and execution boundary

Created tests/test_writer_transaction_attribution_batch1_contract.py with eight static source-contract tests covering candidate counts/SHAs, startup writers, mailbox migration/event paths, external provider/tool phases, SessionAuthority wrapper boundaries, Academy/Succession atomicity, scheduler event transitions, artifact/concurrency paths and fail-closed gate values.

All eight are **AUTHORED / NOT_RUN**. No test discovery, collection or execution was performed.

The registry remains PARTIAL_STATIC_DISCOVERY, complete=false, quiescence_implementation_present=false, activation_allowed=false, execution_performed=false. The final behavioural gate remains closed.

## 6. Next work

1. Continue SQL-write/transaction attribution across ResourceBudgetLedger, EventLedger, protected artifact vault, FinancialRecovery, RuntimeOperationsSupervisor and HTTP ingress routes.
2. Map all file/temp mutations to physical roots, hashes, DB references, retention and rollback ownership.
3. Resolve direct SessionAuthority callers and classify which mutations are wrapped by RuntimeAdministration or another Owner audit path.
4. Reconcile provider/tool idempotency claims, budgets, outcome uncertainty and artifact publication across failure and shutdown boundaries.
5. Trace thread/worker/supervisor start-stop-drain contracts without activating services.
6. Obtain Owner-attested live paths, process IDs and installed scheduled-task evidence before any global quiescence implementation.

No application source was changed. No database or live artifact root was opened. No worker, provider, poller, process, backup, restore, migration or deployment was activated.