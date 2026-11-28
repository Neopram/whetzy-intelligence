# WI scheduler call graph, budget recovery and documentation audit

**Status:** implementation/source review; exact-SHA test execution and evidence-content verification remain open.  
**Repository:** Neopram/whetzy-intelligence  
**Branch:** wi/engineering-engine-bootstrap-2026-11-26  
**PR:** #24 — Draft, open, unmerged; base feature/master-continuation-execution-program, not main.  
**Safety:** main is not modified; no agents, workers, providers, paid services or external actions were activated.

## 1. Repository-wide scheduler call graph

A static scan covered all 137 Python modules under src/ at the reviewed continuation head. Production TaskScheduler construction and use are:

| Component | Scheduler relationship | Production methods |
|---|---|---|
| RuntimeHost | Sole production constructor; injects the shared SessionAuthority | TaskScheduler(...) |
| AgentRuntime | Uses the injected scheduler for execution and independent acceptance | claim_next, get, submit_for_review, fail, review_submission |
| ScheduleRegistry | Uses scheduler for scheduled task materialization | enqueue, get |
| Mission Control | Uses scheduler for Owner recovery of expired/blocked tasks | owner_release_after_reconciliation via POST /api/owner/tasks/reconcile-expired |

Additional findings:

- TaskScheduler.complete remains guarded at the service boundary, but no production caller was found in the repository-wide scan. The active acceptance path is AgentRuntime.review -> TaskScheduler.review_submission.
- MissionPlanDispatcher is a separate task_queue writer. It inserts approved plan tasks directly inside the same SQLite transaction as mission approval, mission transition, dependency metadata and ledger events. It does not call TaskScheduler.enqueue. This is deliberate for atomic dispatch. Plan validation now enforces bounded field types/lengths, allowed keys, unique dependencies and bounded acceptance criteria. Regression tests cover dependency ordering, assignment, audit-failure rollback, duplicate task IDs, non-Owner rejection, malformed fields, payload validation and the 32 KiB scheduler payload limit; a full differential test of every enqueue edge case remains advisable.
- Mission Control's marketplace deliverable review calls MarketplaceDeliverableAssurance, not TaskScheduler.review_submission.
- The mailbox worker's claim_next is a mailbox operation, not a TaskScheduler call.
- RuntimeSupervisor reconciliation is not the same as ActionReconciler or scheduler acceptance.

## 2. Budget reservation lifecycle

The current execution paths reserve distinct resource dimensions:

- AgentRuntime.execute_one reserves primary provider-token capacity and auxiliary compute capacity before the provider call.
- AgentRuntime.execute_tool reserves auxiliary tool-operation units before policy authorization can consume a one-time R3/R4 approval.
- AgentRuntime.generate_mailbox_reply reserves primary provider-token capacity and auxiliary compute capacity. Mailbox uses a stable Owner-configurable task scope rather than a unique per-message budget scope.
- EncryptedArtifactVault independently reserves storage bytes before writing protected artifacts.

The runtime fails closed if ResourceBudgetLedger is absent before task claim, tool invocation or mailbox model invocation.

Settlement semantics:

- Measured provider usage is accepted only when prompt_tokens and completion_tokens are non-negative integers.
- Missing or malformed usage is recorded with actual_is_estimate=1, not represented as measured usage.
- Adapter exceptions after invocation are conservatively settled as estimates because the provider/tool may have processed the request.
- Policy denial or a confirmed pre-adapter failure releases the reservation.
- Owner summaries distinguish measured and estimated settled units.

## 3. Interrupted action and reservation recovery

Owner-only routes are wired into Mission Control and surfaced in the recovery panel:

| Method | Route | Purpose |
|---|---|---|
| GET | /api/owner/runtime/actions/unresolved | Inventory of IN_PROGRESS and UNCERTAIN external actions |
| GET | /api/owner/runtime/actions/history | Append-only history for one action key |
| POST | /api/owner/runtime/actions/reconcile | Owner decision for one external action; never replays |
| GET | /api/owner/resource-budgets/outstanding | Individual RESERVED provider/compute/tool/storage entries |
| POST | /api/owner/resource-budgets/reconcile | Resolve one primary or auxiliary reservation |

Action decisions are CONFIRMED_COMPLETED, CONFIRMED_NOT_EXECUTED or UNRESOLVED. An interrupted IN_PROGRESS action can first be moved to UNCERTAIN; later evidence may make it terminal. No action is automatically replayed.

Budget dispositions are:

- RELEASE_CONFIRMED_UNUSED — only when the Owner asserts that evidence confirms non-execution.
- SETTLE_AT_RESERVED_ESTIMATE — preserve the reserved amount and mark it as an estimate.
- SETTLE_EVIDENCED_USAGE — replace an estimate or unresolved reservation with a measured amount.

A previously settled estimate can be corrected to evidenced usage or released when non-execution is confirmed. A measured settlement is not silently released. ActionReconciler derives the matching auxiliary tool reservation from the agent ID and idempotency key and updates the action, budget row and ledger in one SQLite transaction. Action reconciliation fails closed without the shared EventLedger. Reconciliation retries verify that the persisted decision, accounted units, estimate flag and current reservation state still agree; drift is rejected. Primary provider and non-tool auxiliary reservations use the separate budget route.

No automatic cleanup, approval restoration or replay is performed. This is intentional: an interrupted operation may already have caused an external effect.

## 4. Important evidence limitation

The current APIs require a non-empty Owner-provided evidence_ref and store that reference in the audit record. They do **not** yet fetch, decrypt or independently verify the referenced provider receipt, external audit log or source artifact. A reference string is therefore an Owner attestation pointer, not independently verified evidence.

Before treating reconciliation as a fully evidence-verified control, add:
1. A versioned reconciliation-evidence schema bound to the exact action/reservation identity and expected outcome.
2. Encrypted ArtifactVault intake for provider receipts or other supporting records.
3. Server-side verification that the evidence artifact exists, passes its content hash/ACL checks, matches the subject and supports the chosen disposition.
4. For SETTLE_EVIDENCED_USAGE, validation that the artifact's unit and usage amount match the reservation dimension.
5. Tests for missing, expired, wrong-subject, wrong-outcome, altered and unauthorized evidence artifacts.

Until then, Owner reconciliation is authenticated and auditable, but the factual truth of the referenced external evidence remains a human responsibility.

## 5. Documentation inventory and review

At the time of the documentation scan, the repository contained 131 existing Markdown documents under docs/ plus the root README (132 total); all 131 existing docs were scanned for scheduler, runtime, budget, reservation, reconciliation, CI, runner, SHA, PR and test-status references. This audit document was then added as the 132nd docs/ Markdown file. The case-only duplicate stewardship file was subsequently consolidated and removed, and docs/INDEX.md was added as the curated navigation/authority guide; the current total is 132 docs/ Markdown files plus the root README (133 total). All current documents were included in the repository-wide scan. The current operational documents were read in detail and updated where they described superseded behavior:

- README.md — current runtime status and links to this audit/runbook.
- docs/INDEX.md — curated navigation, current authority hierarchy and historical-document guidance.
- docs/LOCAL_VERIFICATION.md — exact PR branch, Python 3.12, Node 20 and exact-SHA acceptance gate.
- docs/RESOURCE_AND_BUDGET_GOVERNANCE.md — measured/estimated usage, reservation recovery and Owner endpoints.
- docs/WI_RUNTIME_SCHEDULER.md — complete caller map and MissionPlanDispatcher exception.
- docs/WI_TASK_ACCEPTANCE_AUTHORIZATION_AUDIT_2026-11-27.md — full 137-module call graph and action/budget integration.
- docs/WI_RUNTIME_AND_MISSION_CONTROL_INTEGRATION_ASSESSMENT_2026-11-27.md — current routes, lifecycle and acceptance blockers.
- docs/AGENT_RUNTIME_EXECUTION_KERNEL.md and docs/AGENT_MAILBOX.md — runtime and mailbox budget boundaries.
- docs/OWNER_MANUAL_CONFIGURATION_MAP.md — Owner recovery controls and evidence limitation.
- docs/WI_HEADQUARTERS_GUIDE.md — corrected presence integration status.

Historical snapshots were explicitly labelled or corrected:
- docs/WI_RUNTIME_READINESS_GUARD_2026-11-27.md
- docs/WI_INSTITUTIONAL_GOVERNANCE_INTEGRATION.md
- docs/WI_V2_IMPLEMENTATION_STATUS.md
- docs/MASTER_CONTINUATION_EXECUTION_PROGRAM.md
- docs/W1_CONTINUATION_PACKAGES_1_TO_6.md

The remaining historical wave/baseline charters are requirements and dated snapshots, not live PR state. Their historical test/PR/SHA statements must not be re-used as current evidence. The latest continuation status and this audit are authoritative for the current PR review.

## 6. Remaining work before PR #24 can be considered merge-ready

1. **Execute tests on exact final SHA.** Run scripts/verify_wi.ps1 on Windows with Python 3.12 and Node 20, or scripts/verify_local.py on a trusted host. Capture SHA, versions, command, full output, test count and exit code. This review environment could not clone the repository because outbound DNS/network access is unavailable; GitHub Actions has also not exposed a runner/test-step result for the latest head. No pass is claimed.
2. **Verify evidence artifacts.** The current evidence_ref is a pointer/Owner attestation, not independently validated provider evidence.
3. **Cross-check MissionPlanDispatcher.** Review the remaining differential edge cases between its direct task_queue insertion and TaskScheduler.enqueue; validation now rejects malformed types, duplicate dependencies, unsupported keys and unbounded fields, but a full differential test of every malformed-input branch remains advisable.
4. **Fault-injection tests.** Exercise interruption after primary reservation, after auxiliary reservation, after policy approval consumption, after adapter invocation, between action and budget settlement, and during ledger append. Confirm no automatic replay and no silent capacity release.
5. **Concurrency/multi-process tests.** Verify SQLite transaction ordering and idempotency with two competing Mission Control/runtime processes.
6. **Provider cost boundary.** Token/operation units are not euro-cost or invoice metering. Provider free_quota_remaining is still an Owner-maintained snapshot and is not decremented automatically.
7. **Independent review.** Review the new action/budget routes, UI evidence forms, database migrations, ACLs and event payloads before moving the PR out of Draft.

## 7. Acceptance statement

Scheduler callers are mapped across the full Python source tree. Budget reservations are individually visible and can be resolved by Owner disposition without replay; tool-action and matching tool-budget reconciliation are transactional. The implementation is not yet merge-ready: tests have not executed on the final SHA, external evidence content is not independently verified, and the MissionPlanDispatcher parallel task-queue writer still needs parity review.


## 8. UI-to-Mission-Control route crosswalk

A static route-literal crosswalk of the current UI bundle found 150 normalized UI API path literals. Every one of those literal paths is present in src/wi/mission_control.py; this includes the new action inventory/reconcile and budget inventory/reconcile routes. The backend contains additional routes not directly called by the UI, including Agent-to-Agent workflows and Owner-only operational APIs. Exact string comparison alone reports false mismatches for query strings, dynamic path suffixes and prefix handlers, so the crosswalk used normalized paths and then verified that each UI literal occurs in the backend source.

This is static integration evidence only. It does not prove that every route returns the correct HTTP status, that each UI payload matches its handler schema, or that browser interactions pass. Exact-SHA HTTP tests remain part of the unexecuted verification gate.

## 9. Repeatable call-graph inventory and documentation cross-check

A dedicated read-only AST inventory has now been added at `scripts/wi_scheduler_call_graph.py`, with focused fixtures in `tests/test_wi_scheduler_call_graph.py`. It separately reports:
- `TaskScheduler` constructor expressions;
- calls to the scheduler's public queue/lease/acceptance/reconciliation methods, including receiver expressions;
- SQL statements passed as first arguments to calls that write `task_queue`;
- Python parse failures, which cause a non-zero exit.

Run it from the repository root with:

```powershell
python scripts/wi_scheduler_call_graph.py --pretty --output .wi-audit/scheduler-call-graph.json
```

This makes the inventory repeatable and reviewable rather than relying only on a narrative claim. It is deliberately conservative: AST inspection cannot prove reachability, resolve every dynamic alias, detect every generated SQL statement or discover writers in non-Python components. The generated report must be reviewed alongside the source and schema. **The new scanner and its tests are authored but have not yet been executed on the current branch head.** Therefore no new scan output or test pass is claimed.

The current repository tree contains 132 Markdown files under `docs/`. The curated index contains 50 local Markdown/file/directory links; the `docs/adr/` directory and its eight numbered decision records are present. This is a tree/link existence check, not a semantic review of every historical claim. The earlier 132-document content review remains the documented manual review; historical snapshots are not live operational evidence.

## 10. Current exact-head verification observation

The branch source snapshot reviewed before adding the repeatable inventory is `ecbe9e41fdc1d7f88ec305dcb2ec44d132219b55`. GitHub Actions run `46023267827` was created for that exact SHA and concluded `failure`; its only `unit-tests` job exposed `steps: null`. No test assertion result or runner execution can be inferred from that response. The inventory-tool commits that follow this source snapshot require their own exact-head verification. PR #24 remains Draft and unmerged.

### Repeatable scanner scope refinement

The scanner now traverses **all repository Python files**, not only `src/`: production modules, tests and scripts are included in the report, with SQL writers classified as production-source or non-production. It recognizes direct and aliased `TaskScheduler` imports and simple SQL string constants passed to database execution calls. Current tree inventory: 137 Python modules under `src/`, 147 Python test files, and 132 Markdown files under `docs/`. The scanner's fixture tests cover direct construction, aliased imports, scheduler calls, direct SQL and SQL-variable writers, plus parse-error reporting. These tests remain authored, not executed; dynamic reflection, complex query construction and non-Python writers remain explicit limitations.


## 11. Candidate follow-up — atomic Owner release and reservation closure (2026-11-28)

The continuation review identified two gaps in the expired-task recovery boundary:

1. **Budget reservations were not a prerequisite for requeue.** The prior release check verified that mission-scoped external action rows were terminal, but did not check whether primary task or auxiliary resource reservations remained `RESERVED`. A task could therefore become queue-eligible while capacity from an interrupted attempt remained unresolved.
2. **Owner session verification preceded the scheduler write transaction.** A session could theoretically be revoked after `verify()` returned but before the task transition committed.

Both gaps are corrected in the current PR #25 candidate:

- `TaskScheduler.owner_release_after_reconciliation` now checks `resource_budget_reservations` for a `RESERVED` row belonging to the task, and `resource_dimension_reservations` for a `RESERVED` row correlated to the task or parent mission. If either exists, requeue is rejected. Cancellation remains available under the Owner gate.
- The reservation checks and queue transition share the same `BEGIN IMMEDIATE` transaction.
- `OwnerSessionAuthority.verify` accepts an internal existing SQLite connection. The authenticated scheduler release passes its active transaction, so the session's key fingerprint, claims, nonce, revocation state and queue transition are checked/serialized in one write transaction.
- Regression tests were added in `tests/test_scheduler.py` and `tests/test_owner_auth.py`. They cover primary and auxiliary reservation gates, successful requeue after both reservations are settled, transaction-bound session verification and rejection of a revoked session.

**Verification classification:** source changes and test authoring are confirmed in the GitHub candidate. The tests have NOT been executed. No exact-SHA suite pass is claimed. These changes do not independently verify the contents of Owner-supplied evidence references, and do not replace the required crash/restart, two-process SQLite contention, adapter interruption or ledger-failure fault-injection exercises.

The earlier sections are historical source snapshots from PR #24 and its predecessor heads. For release decisions, use the current PR #25 continuation handoff and exact-head snapshot, not historical PR #24 status statements.


## 12. Queue writer parity follow-up — 2026-11-28

The follow-up review compared the intentional atomic `MissionPlanDispatcher` writer against `TaskScheduler.enqueue` and found two additional parity/consistency concerns:

- `TaskScheduler.enqueue` performed its parent-mission and dependency reads before acquiring the SQLite write lock. It now re-reads the persisted mission status/department and verifies dependency existence and same-mission membership after `BEGIN IMMEDIATE`, immediately before insertion. The earlier MissionStore read is now only a fast precheck.
- `MissionPlanDispatcher` is a deliberate second `task_queue` writer: it must insert directly to preserve atomic mission approval + mission transition + task batch + ledger semantics. Its generated payloads now pass the same secret-bearing-key validator used by `TaskScheduler.enqueue`, are checked against the 32 KiB payload cap, and the assigned principal ID is required to be bounded and non-empty.

Added regressions:
- `tests/test_scheduler.py`: a deliberately stale MissionStore pre-read cannot enqueue when the persisted mission is already CANCELLED.
- `tests/test_mission_plan_dispatcher.py`: injected payload-validator failure rolls back mission approval and every task insert.

The direct dispatcher still has a separate implementation by design; semantic parity is improved, not mathematically proven for every input/edge case. Exact-SHA tests, real concurrent writers, migration/recovery and injected ledger/database failures remain open. These two new tests are authored, NOT EXECUTED.


## 13. SQLite startup, contention and reconciliation auth follow-up — 2026-11-28

The concurrency review found that several constructors performed additive schema inspection and `ALTER TABLE` without first acquiring a write lock. Concurrent process startup could both observe a missing column before either ALTER committed. The following initializers now acquire `BEGIN IMMEDIATE` before schema creation and migration inspection: `EventLedger`, `TaskScheduler`, `MissionPlanDispatcher`, `ResourceBudgetLedger` and `ActionReconciler`. This serializes schema writers; it does not replace tests against every historical database snapshot.

Authenticated `ActionReconciler.resolve_authenticated` also verified the Owner session before opening the reconciliation transaction. It now passes the session authority into `resolve`, which verifies the session using the same active `BEGIN IMMEDIATE` connection that commits the action status, auxiliary budget disposition, reconciliation record and ledger events. This closes the session-revocation race for action reconciliation.

New regression coverage authored (not executed):
- Eight concurrent budget reservations of 30 units against a 100-unit cap: exactly three should succeed, five should be denied, and the ledger should contain three events.
- Eight concurrent uses of one idempotency key: one reservation row and one ledger event, with all callers observing the existing RESERVED reservation.
- Six concurrent initializers upgrading legacy primary/auxiliary reservation tables: exactly one additive `actual_is_estimate` column on each table.
- Two concurrent task claimers: exactly one lease and one attempt increment.
- Authenticated reconciliation verifies the Owner session inside the active write transaction.

The tests include hash-chain verification after concurrent reservation and claim paths. They are source-authored, not evidence of runtime behavior. Still required: run the exact final SHA on a supported Windows/Linux environment; multi-process (not only thread) contention; hard process termination at each write boundary; WAL checkpoint/backup/restore; migration matrix across historical schemas; disk-full and ledger-write failure injection; and independent security review.


**Additional reconciliation-auth fence — 2026-11-28:** `ActionReconciler.resolve_authenticated` now passes the Owner session authority into the reconciliation operation and verifies it on the same active `BEGIN IMMEDIATE` connection used for action status, auxiliary budget disposition, reconciliation record and ledger writes. This closes the session-revocation race for action reconciliation as well as scheduler release. A regression asserts that the verifier receives an active transaction; authored, NOT EXECUTED. Owner-authenticated history reads are still separate read paths and require a distinct revocation/privacy review.


**SQLite backup/restore regression authored — 2026-11-28:** `tests/test_resource_budgets.py` now creates a committed reservation in the live WAL database, uses Python SQLite's online `Connection.backup()` API to create a backup and restore copy, then checks `PRAGMA integrity_check`, the restored reservation, its audit event and the ledger hash chain. This is a regression test only; it has NOT BEEN EXECUTED and does not provide an operational backup schedule, retention policy, off-host copy, encryption-at-rest proof or restore drill.
