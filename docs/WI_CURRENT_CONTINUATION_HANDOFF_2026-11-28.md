# WI current continuation handoff — 2026-11-28

**Scope:** WI repository only (Neopram/whetzy-intelligence).  
**Canonical release PR:** #25 — integration/wi-single-release-2026-11-28 → main.  
**Owner:** Founder / Owner (FGT).  
**Status:** implementation in progress; tests deliberately deferred to the final clean local run.

## 1. Live repository snapshot before this handoff commit

The live GitHub metadata was refreshed before this continuation:
- Default branch: main.
- PR #25: OPEN, DRAFT, unmerged, GitHub reported mergeable=true.
- PR #25 base SHA: bb51d49097b9f0c00734f32b4b05570a9b5349ec.
- PR #25 head SHA before this continuation: e0ee344c64a9f56c6961805512eec295ed35100e.
- PR metadata: 2,800 commits, 521 changed files, +94,836 / -1,274.
- PR #26 remains OPEN and unmerged; its roadmap changes are present in PR #25's tree. Keep #26 as provenance; do not merge it separately.
- No merge, deployment, agent activation, worker startup, provider activation, external outreach or Whetzy repository write was performed.

Refresh the live PR head and changed-file counts after every write. The SHA above is a pre-continuation reference, not the resulting HEAD.

## 2. WI-only extraction decision

The combined WI × Whetzy master directive is split by repository ownership:
- This PR implements WI institution, governance, runtime, scheduler, agent/Academy, Headquarters, finance isolation, Business Ventures & Revenue, WI engineering controls and the WI-side integration boundary.
- Whetzy product implementation (curriculum quality, learner UX, adaptive learning efficacy, billing, browser code execution, student privacy operations and Whetzy release engineering) is not implemented in this repository.
- WI may hold a documented read-only, least-privilege contract for Whetzy. No production DB access, student-level PII, billing credentials, Whetzy write authority or mandatory runtime dependency is introduced.
- Whetzy remains operationally independent if WI is unavailable.

The canonical WI extraction and phase crosswalk is docs/WI_MASTER_TRANSFORMATION_EXECUTION_CHAIN_2026-11-28.md; the canonical institutional roadmap is docs/ROADMAP.md. These are complementary: phases 00–20 are not the same denominator as legacy waves W0–W11.

## 3. Interrupted governance tranche — recovery state

The latest PR #25 tree contains the prior tranche's governance implementation:
- institutional governance and authenticated Mission Control docket routes/projections;
- seat/body-scoped agent docket detail;
- target-bound and digest-bound FGT ratification for Venture Foundry transitions and product release readiness;
- transactional venture state, decision record and EventLedger integration;
- additive release-approval schema migration preserving legacy records;
- Mission Control governance/venture/release UI and route tests;
- release-contract and institutional-roster audits wired into scripts/verify_wi.py;
- Academy certificate lifecycle corrections and narrowly scoped artifact-review grants.

These are source-presence and integration findings, not test-pass claims. Continue reviewing each route from authenticated principal through service, transaction, ledger and UI. In particular, retain tests for docket mismatch, expiry, replay, one-time consumption, rollback, append-only guarantees, cross-compartment denial and reviewer artifact ACL.

### Defect found and corrected in this continuation

Static inspection of tests/test_release_readiness.py found invalid test fixtures in the exact-version/manifest binding test and legacy migration test:
- references to self.lifecycle and self.review were not initialized by setUp;
- WrongBinding("owner") passed a constructor argument to a fake class with no such initializer.

The test now constructs FakeLifecycle() and FakeReview() explicitly and instantiates WrongBinding() without an unsupported argument. This is a source correction only. The test has **not** been executed; it remains TEST_AUTHORED pending the final local run.

## 4. Work order — shortest safe critical path

1. **Governance completion:** finish the interrupted route/service/transaction review; ensure identity comes from verified session context; test target/digest/time binding, docket consumption, append-only ledgers and denial cases.
2. **Runtime and scheduler:** trace every queue writer and scheduler caller; reconcile budget reservations; prove lease fencing, duplicate delivery, shutdown, restart and uncertain-action handling.
3. **Academy and artifact evidence:** verify enrollment/assessment/certificate/career transactions, reviewer grants, independent assessor checks, expiry and artifact ownership.
4. **Mission Control/HQ:** reconcile all route methods and UI actions; verify persisted state, no synthetic presence, 2D fallback and browser E2E coverage.
5. **Business Ventures & Revenue:** validate the six studio definitions, mission templates, evidence gates and zero-budget state; leadership stays vacant and no external action is authorized.
6. **Financial/capital isolation:** validate compartment ledgers and paper-only research; no keys, custody, signing, live trading, token issuance or money movement.
7. **WI↔Whetzy boundary:** keep read-only metadata/code/docs/tests/config/workflow access allowlisted; aggregate metrics only; no direct production DB or learner PII.
8. **Release assurance:** complete exact-SHA verifier, local Python/HTTP suite, browser E2E, concurrency/recovery/migration/backup-restore and independent review. Tests are intentionally deferred until the clean local final run requested by FGT.

## 5. Evidence states

- Repository code/config/docs/tests found: EXISTS.
- A source path wired to a demonstrated caller: INTEGRATED only where the call path has been inspected.
- Tests present: TEST_AUTHORED.
- Tests run and passed: none newly claimed in this continuation.
- Security reviewed, operational and production verified: not claimed.
- GitHub mergeability is not test evidence and does not close a wave.

The unified verifier currently includes Python/Node environment checks, compilation, JSON validation, JavaScript syntax, static roster and release-contract audits, and unittest discovery. Browser E2E remains a configured-gap gate until a real local Playwright setup and tests exist. Do not silently skip that gate.

## 6. Canonical work chain and release policy

Use docs/WI_MASTER_TRANSFORMATION_EXECUTION_CHAIN_2026-11-28.md as the detailed WI-only dependency chain; docs/ROADMAP.md as the canonical phase roadmap; docs/WI_SINGLE_RELEASE_INTEGRATION_LEDGER_2026-11-28.md as source-PR provenance; and docs/WI_SINGLE_RELEASE_CUTOVER_RUNBOOK.md for the eventual release cutover.

Keep PR #25 Draft. Do not merge or deploy. Do not start paid/hosted infrastructure or Actions runs without approval. Local tests are to be executed only at the final clean-checkout stage, on the exact frozen candidate SHA, with environment versions, command, full logs, exit code and report artifact retained.

## 7. Remaining wave count

The legacy acceptance plan has 12 gates, W0–W11. The last registry snapshot described in PR #25 had W0–W10 IN_PROGRESS and W11 BLOCKED, so **12 wave gates remained open** at that snapshot. After W0 is accepted, 11 later gates remain. Recompute the count from the live registry before each status report; do not combine this count with canonical roadmap phases 00–20.


## 8. Governance code review — new unresolved control

A focused source review of the interrupted tranche confirms:
- Institutional governance derives the Owner identity from the authenticated Owner session before ratification.
- The resolution proof requires outcome RATIFIED, Owner decision RATIFY, a 64-character decision digest, and exact required evidence references to exist in the docket.
- VentureFoundry stores decision docket ID and digest in an append-only table with UNIQUE(venture_id, to_stage) and UNIQUE(governance_docket_id), preventing one docket from being reused for another venture decision.
- ReleaseReadiness binds the proof to both exact release version and canonical manifest SHA-256; the approval table has unique version and unique non-null governance docket constraints, plus append-only triggers.

**WI-GOV-001 — ratification expiry is not enforced yet.** The current governance resolution schema exposes resolved_at, but require_owner_ratified_resolution does not apply an expiry, maximum age, validity window or revocation policy. This does not satisfy the master directive's time-valid ratification requirement. Do not describe the governance gate as fully closed. Next implementation must define a policy-controlled validity window, additive migration/compatibility behavior, explicit invalidation semantics and positive/negative tests for expired and boundary timestamps. Until then, sensitive venture/release actions remain Owner-gated and this additional freshness requirement remains open.

The source review was static only. No tests, migrations, race simulations or HTTP flows were executed.

## 9. WI-GOV-001 implementation tranche — 2026-11-28

The ratification freshness gap has now been implemented on the canonical PR #25 branch:
- config/chamber_governance.json defines a 2,592,000-second (30-day) maximum age, 60-second future-skew tolerance and inclusive expiry boundary.
- governance_resolutions.owner_ratified_at records the FGT RATIFY time separately from the chamber close time. Existing databases receive an additive column migration; legacy ratifications without a timestamp fail closed.
- The proof verifier rejects malformed/missing timestamps, materially future timestamps, expired proofs and explicitly invalidated dockets.
- invalidate_owner_ratification is FGT-session-only, requires evidence and reason, permits one permanent invalidation per docket, and appends the invalidation event in the same SQLite transaction. The invalidation table has no-update/no-delete triggers.
- Regression tests were authored for exact expiry boundary, post-expiry denial, future/missing timestamp, permanent invalidation and additive legacy-schema migration.
- Acceptance control GOV-13 added; docs/WI_GOVERNANCE_RATIFICATION_FRESHNESS_2026-11-28.md is canonical detail.

Not verified: no Python tests, migration run, concurrency/rollback test, HTTP/browser flow or independent security review was executed. No dedicated Mission Control invalidation route was added; the service method remains internal. The 30-day window is a default policy and may require shorter limits for higher-risk actions. Do not mark GOV-13 PASS until exact-SHA test and migration evidence exists.

### 9.1 Atomic consumption hardening — 2026-11-28

A further check/use race was found and addressed. The governance proof verifier can now read from a caller-owned SQLite transaction. VentureFoundry validates Owner session and fresh docket proof under BEGIN IMMEDIATE before committing the venture stage and EventLedger event. ReleaseReadiness performs its proof check and approval insert under the same transaction. The VentureStudio façade requires and binds the exact decision evidence reference, then passes the authenticated Owner token to the persistence service, which independently revalidates venture ID, stage and evidence binding. RuntimeHost injects the same governance engine and OwnerSessionAuthority.

This serializes new invalidation against in-flight consumption when both operations use the canonical shared WI database. Already committed approvals are not retroactively revoked. Regression fakes assert that proof checks occur inside the consuming transaction; tests NOT EXECUTED. Real SQLite concurrency and rollback evidence remains open.

## 10. Candidate snapshot after GOV-13 hardening — 2026-11-28

- Canonical PR: #25, OPEN / DRAFT / unmerged; branch integration/wi-single-release-2026-11-28.
- Candidate HEAD at this snapshot: 2f7e637ef2da9c7edc4185f8083dac0332782199; base main: bb51d49097b9f0c00734f32b4b05570a9b5349ec.
- Acceptance registry: 214 controls, 214 unique IDs; PASS 4, IN_PROGRESS 141, NOT_STARTED 67, BLOCKED 2, WAIVED 0. GOV-13 remains IN_PROGRESS.
- Project test suites, real migrations, HTTP/browser flows, concurrency and recovery tests were not executed. No Actions run was triggered.
- One isolated in-memory SQLite trigger smoke was executed: a first valid Owner ratification update was accepted; later update and deletion were rejected. This is not a project test or migration verification.
- main remains unchanged; no merge, deployment, paid service, worker/provider activation or external/financial action occurred.

Re-fetch the PR head and acceptance registry before relying on this snapshot; subsequent commits supersede it.

## 11. Scheduler recovery continuation — 2026-11-28

The scheduler continuation identified and closed two source-level gaps in Owner recovery:

- A blocked task could previously be requeued after external action rows became terminal even if primary or auxiliary resource reservations remained `RESERVED`. Requeue now fails closed until the task's primary reservation and task/mission-correlated auxiliary reservations are no longer reserved.
- Authenticated Owner release previously verified the session before opening the task-transition transaction. OwnerSessionAuthority.verify now accepts a caller-owned SQLite connection, and the scheduler verifies the live session inside the same `BEGIN IMMEDIATE` transaction that commits the release.

Source commits in this tranche: owner-auth transaction binding `7ff41f9b6e09132efae85271ddc8006daecf9f68`; scheduler reservation/auth gate `0b5d14676fa3a19dc6602300c28146bc74206d38`; regression tests `e15952fe2c464230e82ec19d90e1f96a1a128648` and `e37c209abcadd590bb13d0d06898be99812f4847`. Subsequent documentation/acceptance commits supersede these code commits on the branch.

Three tests were authored, not executed. Exact-SHA test execution, real migration against a pre-upgrade DB copy, crash/restart and two-process contention tests, adapter interruption, MissionPlanDispatcher parity review, evidence-artifact content verification and independent security review remain open. No Actions run was triggered and no acceptance status was promoted.

The canonical acceptance registry remains 214 unique controls: 4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED, 0 WAIVED. G1-05 and G1-07 remain IN_PROGRESS. Do not mark the scheduler wave complete or the release merge-ready from source inspection alone.


## 12. Scheduler queue-writer parity — 2026-11-28

- `TaskScheduler.enqueue` now revalidates the persisted parent mission status and department, plus dependency existence and same-mission membership, inside `BEGIN IMMEDIATE` before insertion. The earlier MissionStore read is a fast precheck only.
- The intentional direct `MissionPlanDispatcher` queue writer now applies the same secret-bearing payload validator as `TaskScheduler.enqueue`, enforces the 32 KiB task payload cap and bounds the assigned principal ID. It preserves the atomic mission approval + mission transition + task batch + ledger transaction.
- Added regressions for stale parent-state rejection and direct-writer validator failure rollback.
- Total new test methods in the scheduler recovery/parity continuation: five across `tests/test_owner_auth.py`, `tests/test_scheduler.py` and `tests/test_mission_plan_dispatcher.py`. All are authored, NOT EXECUTED.
- Acceptance G1-05 remains IN_PROGRESS; registry remains 214 unique controls (4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED, 0 WAIVED). No acceptance state was promoted.
- Full differential equivalence of both queue writers, two-process race tests, crash/restart fault injection, real migration checks and exact-SHA suite remain open. No Actions run, merge or deployment occurred.


## 13. SQLite concurrency and migration continuation — 2026-11-28

The latest tranche serializes schema startup/migrations for EventLedger, TaskScheduler, MissionPlanDispatcher, ResourceBudgetLedger and ActionReconciler using `BEGIN IMMEDIATE`. Authenticated action reconciliation now verifies the Owner session on the same write transaction as the action, auxiliary reservation and audit changes.

Five test methods were added: three budget concurrency/migration tests, one competing scheduler-claim test and one transaction-bound reconciliation-auth test. All are authored, NOT EXECUTED. Acceptance remains 214 unique IDs (4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED, 0 WAIVED); G1-05/G1-07 remain IN_PROGRESS.

Remaining before this tranche can be considered verified: execute exact final SHA; multi-process SQLite contention; hard process-kill recovery; WAL checkpoint and SQLite backup/restore; historical migration matrix; disk-full and ledger-write fault injection; independent review. No runtime, workers, providers, paid operations, merge or deployment was activated.


**Additional reconciliation-auth fence — 2026-11-28:** `ActionReconciler.resolve_authenticated` now passes the Owner session authority into the reconciliation operation and verifies it on the same active `BEGIN IMMEDIATE` connection used for action status, auxiliary budget disposition, reconciliation record and ledger writes. This closes the session-revocation race for action reconciliation as well as scheduler release. A regression asserts that the verifier receives an active transaction; authored, NOT EXECUTED. Owner-authenticated history reads are still separate read paths and require a distinct revocation/privacy review.


**SQLite backup/restore regression authored — 2026-11-28:** `tests/test_resource_budgets.py` now creates a committed reservation in the live WAL database, uses Python SQLite's online `Connection.backup()` API to create a backup and restore copy, then checks `PRAGMA integrity_check`, the restored reservation, its audit event and the ledger hash chain. This is a regression test only; it has NOT BEEN EXECUTED and does not provide an operational backup schedule, retention policy, off-host copy, encryption-at-rest proof or restore drill.


**Acceptance note — G9-07:** concurrency and SQLite WAL backup/restore regression coverage is now indexed as authored evidence, but G9-07 remains NOT_STARTED. No load-test, multi-process, process-kill or operational restore-drill result is claimed.


## 14. Multi-process SQLite and audit-failure tranche — 2026-11-28

The next continuation added two tests to `tests/test_resource_budgets.py`:

- A spawn-based six-process budget race against a shared 100-unit limit. It expects exactly three 30-unit reservations and three denials, checks durable rows/events and the ledger chain, and bounds child-process joins/cleanup. Unexpected child exceptions are reported separately.
- A deterministic ledger-append failure injection proving the reservation row and corresponding audit event roll back together.

Canonical detail: `docs/WI_SQLITE_MULTIPROCESS_AND_AUDIT_FAILURE_CONTINUATION_2026-11-28.md`. Both tests are authored, NOT EXECUTED. G1-07 remains IN_PROGRESS and G9-07 remains NOT_STARTED. This tranche is not a load test, disk-full test, hard process-kill recovery proof, multi-host test or operational backup/restore drill. Keep PR #25 Draft; do not run Actions or merge/deploy without FGT approval.


## 15. Abrupt process termination inside the budget transaction — 2026-11-28

Added a spawn-based regression that uses `os._exit` inside the real `ResourceBudgetLedger.reserve()` transaction at two boundaries: after the domain row insert but before audit append, and after audit append but before commit. The parent reopens SQLite and checks database integrity, absence of both uncommitted records and a valid existing hash chain. This is AUTHORED, NOT EXECUTED. It tests transaction rollback after process termination, not host/power-loss recovery, OS service supervision or external side-effect certainty. G1-05/G1-07 remain IN_PROGRESS; G9-07 remains NOT_STARTED. See `docs/WI_SQLITE_MULTIPROCESS_AND_AUDIT_FAILURE_CONTINUATION_2026-11-28.md`.


## 16. Historical SQLite migration matrix — 2026-11-28

Added `tests/test_sqlite_migration_matrix.py` covering three explicit additive legacy upgrades: primary/auxiliary resource budget reservation columns, scheduler lease/dependency/retry columns, and reconciliation Owner decision metadata. Each test checks preservation of a legacy row and repeat-initialization idempotency. Tests are AUTHORED, NOT EXECUTED. Canonical matrix and limitations: `docs/WI_SQLITE_HISTORICAL_MIGRATION_MATRIX_2026-11-28.md`. This is not an exhaustive production schema history; MissionStore has no explicit additive ALTER migration in its inspected constructor. G1-05 remains IN_PROGRESS; G9-07 remains NOT_STARTED.


### MissionStore transaction-boundary finding — 2026-11-28

Source review found that `MissionStore.create()`, `record_owner_approval()` and `transition()` append to EventLedger and mutate mission rows in separate operations. The constructor permits distinct mission and ledger SQLite paths (also reflected in `tests/test_missions.py`), so no shared SQLite atomicity can be claimed. Authenticated mission approval verifies its Owner session before the write path, leaving concurrent revocation semantics unproven. This was documented as an open G1-05 gap in `docs/WI_SQLITE_HISTORICAL_MIGRATION_MATRIX_2026-11-28.md`; no behavior or constructor contract was silently changed. Remediation requires either a same-database contract and caller migration or a durable cross-database outbox/reconciliation design, plus transaction-consistent Owner auth.


## 17. MissionStore atomicity remediation — 2026-11-28

The prior MissionStore/EventLedger split-write and pre-transaction Owner verification gap is source-remediated in `src/wi/missions.py`: same resolved SQLite path is enforced for MissionStore/EventLedger and OwnerSessionAuthority; mission create, approval and transition use `BEGIN IMMEDIATE` plus `append_in_transaction()`; authenticated Owner verification uses the active connection. RuntimeHost already wires these services to the same database. `tests/test_missions.py` contains 12 methods including deterministic audit rollback and revocation-boundary cases; AUTHORED, NOT EXECUTED. Do not mark G1-05 PASS until exact-SHA tests and independent review.


### MissionStore concurrency regressions — 2026-11-28

Added two barrier-synchronized two-thread tests in `tests/test_missions.py`: concurrent transitions from the same initial state must yield one committed transition and one rejected stale transition with exactly one audit event; concurrent creation of the same mission ID must yield one row and one creation event. Both assert ledger-chain validity. The test module now has 14 methods. These regressions are AUTHORED, NOT EXECUTED and do not establish multi-process/host stress.


## 18. MissionStore consumer database-contract continuation — 2026-11-28

The primary RuntimeHost wiring uses one shared SQLite file for EventLedger, MissionStore, TaskScheduler, MissionPlanDispatcher and OwnerSessionAuthority. A source audit nevertheless found that TaskScheduler and MissionPlanDispatcher did not independently enforce that contract when constructed outside RuntimeHost.

Implemented on the canonical branch:
- TaskScheduler normalizes and checks its database path against both EventLedger and MissionStore; split configurations fail during construction.
- MissionPlanDispatcher normalizes and checks its database path against EventLedger; split configurations fail during construction.
- Added constructor-rejection regressions in `tests/test_scheduler.py` and `tests/test_mission_plan_dispatcher.py`.

Current authored test inventories: MissionStore 14; TaskScheduler 39; MissionPlanDispatcher 12. None have been executed. Full audit and next steps: `docs/WI_MISSION_STORE_CONSUMER_DATABASE_CONTRACT_2026-11-28.md`.

Next: complete repository-wide SQLite path/DDL/migration inventory; trace every MissionStore consumer and all independent writers; expand historical fixtures; test multi-process mission approval/revocation/transition and dispatch; compare scheduler/dispatcher semantics; inject audit and storage failures; then verify the exact frozen SHA locally. G1-05 remains IN_PROGRESS. Keep PR #25 Draft and unmerged; no Actions, runtime, workers, providers, paid operations or deployment.


## 19. SQLite inventory scanner extension — 2026-11-28

Extended the read-only `scripts/wi_engineering_audit.py` report with `sqlite_inventory`: AST-discovered SQLite connection sites and database path expressions, literal DDL/PRAGMA operations, and transaction/audit append sites. Added a focused regression in `tests/test_wi_engineering_audit.py`. The current `scripts/verify_wi.py` already runs this inventory tool, so the static SQLite evidence will appear in the existing local verification output.

Not yet executed. Static analysis is heuristic: it cannot prove the effective database path for dynamic expressions, find every generated SQL statement or establish historical schema compatibility. Run the exact frozen SHA locally, review every connection site and reconcile the output against RuntimeHost and the migration fixtures before expanding the matrix. No tests or Actions were run in this continuation.


## 20. Founder / AQIL SQLite boundary reconciliation — 2026-11-28

RuntimeHost source inspection confirms three distinct SQLite boundaries: WI operating, Founder personal and AQIL institutional research. Founder portfolio risk analytics reads through the Founder reconciliation registry and does not create its own SQLite store. AQIL catalog, experiment, research-plan, paper-portfolio and risk-governance services are wired to the AQIL database.

Applied defensive canonical-path consistency hardening in five constructors: schema initialization now uses the same `self.database` attribute as subsequent operations. The source review does not prove a CWD-change divergence defect because schema initialization occurs during construction. Do not count this as a confirmed production bug fix. The affected Founder reconciliation and four AQIL services are listed in the canonical contract audit.

This correction is not yet backed by a regression test or execution. Remaining: inspect every remaining SQLite connection and indirect factory, prove cross-store reads are one-way and non-mutating, reconcile historical schemas/triggers, add CWD-change tests, then run the full verifier on the exact frozen SHA in the approved local environment. G1-05 remains IN_PROGRESS. No Actions, runtime, worker/provider activation, merge or deployment.

## 21. LearningMemory and EventLedger transaction continuation — 2026-11-28

Source review found that LearningMemory proposal creation, review and Owner promotion committed domain state separately from their EventLedger event, and its constructor did not enforce a shared database. Remediated by enforcing the same resolved SQLite file, wrapping each operation in BEGIN IMMEDIATE, and appending audit events through append_in_transaction() on the same connection. Review state and promotion version are now read/calculated within the write transaction.

EventLedger pins file-backed paths to an absolute path and now rejects the private `:memory:` sentinel: its initializer and operational methods open separate connections, so the sentinel would create unrelated ephemeral databases. LearningMemory independently rejects `:memory:` and requires a file-backed shared database. RuntimeHost resolves its primary database before service wiring.

Added four authored LearningMemory regressions for database mismatch and rollback at the proposal/review/promotion audit boundaries, plus a relative-path/CWD EventLedger regression. All are AUTHORED, NOT EXECUTED.

A new open issue remains in KnowledgeRegistry: nine domain-write paths append ledger events in separate transactions, and its constructor does not enforce same-database use. This is the next remediation target. G1-05 remains IN_PROGRESS; no acceptance PASS inferred.

## 22. KnowledgeStore atomic audit continuation — 2026-11-28

Found and remediated nine KnowledgeStore write paths that previously committed domain state before writing their EventLedger event. The constructor now enforces a shared resolved database, and each writer uses BEGIN IMMEDIATE with append_in_transaction on the same SQLite connection. Covered source register/enable/disable, document quarantine/review, claim create/evidence attach/assessment and publisher-perspective review.

Added nine audit-append failure rollback regressions and one split-database constructor regression. tests/test_knowledge.py now contains 20 methods. AUTHORED, NOT EXECUTED. Multi-process races, duplicate/replay behavior and exact-SHA local verification remain pending. G1-05 remains IN_PROGRESS.


## 23. Fail-closed SQLite private-memory contract — 2026-11-28

- EventLedger and LearningMemory now explicitly reject the private SQLite `:memory:` name and require a file-backed database. This avoids an ephemeral schema disappearing when EventLedger closes its initialization connection and later opens a fresh connection.
- Added one regression method to `tests/test_ledger.py` and one to `tests/test_learning_memory.py`. Both are AUTHORED, NOT EXECUTED.
- Do not infer repository-wide absence of direct `:memory:` usage: a full call-site sweep remains part of the unfinished SQLite inventory. A named shared-cache URI was not introduced; that alternative needs an explicit connection-lifetime anchor and is not interchangeable with private `:memory:`.
- G1-05 remains IN_PROGRESS. No Actions, test execution, merge, deployment, runtime/worker/provider activation or financial operation.


## 24. KnowledgeStore test discovery correction — 2026-11-28

A structural review found that ten KnowledgeStore regression methods had been appended below the module-level unittest entrypoint and were not members of the test class during normal discovery. They have now been moved inside `KnowledgeStoreTests`, with the entrypoint moved to the file end. A fresh source fetch confirms 20 test methods and two helper methods in the class. This is not test execution; the module remains AUTHORED / NOT EXECUTED pending exact-SHA local verification. Earlier documentation that counted these as discovered tests is superseded by this correction.


## 25. Exact candidate snapshot — 2026-11-28

At the immediately preceding candidate snapshot, PR #25 was OPEN / DRAFT / unmerged on `integration/wi-single-release-2026-11-28`, HEAD `1ab6bad9d6e76203a51433cffeeaa061c4ac5d2b`, base `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`, 3,008 commits, 528 changed files, +97,315 / -1,359. GitHub reported mergeable; no merge was performed. Exact-HEAD workflow runs: 0; reviews: 0. Structural re-fetch counted 20 KnowledgeStore, 8 EventLedger and 8 LearningMemory test methods. These are authored source counts, NOT executed test results and not unittest discovery evidence. G1-05 remains IN_PROGRESS. Full SQLite inventory, direct `:memory:` usage sweep, multi-process domain races, recovery/migration matrix, exact-SHA verifier and independent review remain open.


## 26. SQLite private-memory connection audit and constructor hardening — 2026-11-28

The complete 528-file PR patch was inspected for direct `:memory:` connection literals, followed by source inspection of the affected connection lifecycles. The only production direct `:memory:` uses found in the PR diff are the two intentional, single-connection serialization/deserialization operations in `src/wi/financial_recovery.py`; they are not cross-connection stores and were not changed. The other direct literals are the expected negative tests for EventLedger and LearningMemory.

A separate constructor review found two genuine private-memory acceptance gaps in independent multi-connection stores:
- `CommercialCatalogService` now rejects `:memory:` before opening its initialization connection.
- `CommercialOrderService` now rejects `:memory:` before opening its initialization connection.

Added one constructor regression for each service. Source/test commits end at `0ad858fef20353cb850ee408147bfd490b0b6781`. The dedicated source-level audit is `docs/WI_SQLITE_PRIVATE_MEMORY_CONNECTION_AUDIT_2026-11-28.md`.

The review also confirmed that AccountingControlService and AccountingChartTemplateRegistry are protected by their required DoubleEntryBook dependency, which already rejects `:memory:`; AQIL services reviewed in this tranche resolve the supplied path into a filesystem path before connecting. These observations do not constitute a complete runtime inventory. Further constructors retaining raw database strings and indirect factories still require exact-SHA AST/runtime-path reconciliation.

The two new tests are AUTHORED, NOT EXECUTED. PR #25 remains OPEN / DRAFT / unmerged; no Actions, tests, migration scripts, runtime, workers, providers, paid operations, merge or deployment were run. G1-05 remains IN_PROGRESS; no acceptance PASS is inferred.

Next: continue the raw-path constructor sweep and all independent domain-writer transaction review, then expand historical migration fixtures. Only run `scripts/verify_wi.py` on a frozen SHA in the approved local environment.


## 27. ResearchIntelligence and OperationsStore atomic audit tranche — 2026-11-28

Source review identified six ResearchIntelligence writers and three OperationsStore writers that committed domain rows separately from EventLedger events. Both constructors also lacked an explicit shared-file contract.

Remediated on this branch:
- ResearchIntelligence now enforces the same resolved database as EventLedger. `register_source`, `create_claim`, `add_evidence`, `review_evidence`, `assess_claim` and `promote_claim` use `BEGIN IMMEDIATE` plus `append_in_transaction()` on the same connection. Claim/source existence, pending review state, accepted evidence assessment and promotion eligibility are rechecked under the relevant write transaction.
- OperationsStore now enforces the same resolved database as EventLedger. `create_plan`, `record_opportunity` and `advance_opportunity` use one write transaction for domain and ledger state. Venture stage is re-read and conditionally updated under the write lock to reject stale transitions.
- Added split-database and injected ledger-failure rollback regressions in both test modules.

Canonical audit: `docs/WI_RESEARCH_AND_OPERATIONS_TRANSACTION_AUDIT_2026-11-28.md`. Structural re-fetch: ResearchIntelligence has six transaction-bound ledger appends and zero legacy `ledger.append()` calls; OperationsStore has three transaction-bound appends and zero legacy calls. Test inventories: six ResearchIntelligence methods and five OperationsStore methods; all AUTHORED, NOT EXECUTED.

Further open writer candidates are listed in the audit: PublicWebResearch, InstitutionalGovernance, WhetzyGovernanceGateway, RuntimeAdministration, Runtime and ArtifactVault. They must be classified method by method; external side effects must not be wrapped in long-running SQLite transactions. Whetzy remains read-only and isolated.

G1-05 remains IN_PROGRESS. No acceptance PASS is inferred. No tests or Actions, runtime, workers, providers, paid operations, Whetzy writes, external publication, financial operations, merge or deployment occurred.


## 28. InstitutionalGovernance and PublicWebResearch transaction continuation — 2026-11-28

Further writer review found seven InstitutionalGovernance domain writes and one PublicWebResearch result/audit split.

Implemented:
- InstitutionalGovernance constructor now enforces the same resolved database as EventLedger. `appoint_seat`, `revoke_seat`, `create_docket`, `convene`, `attend`, `suspend_docket` and `submit_amendment` now use `BEGIN IMMEDIATE` and `append_in_transaction()` on the same connection. State reads/checks are under the write lock. Source re-fetch: 17 transaction-bound ledger appends, zero legacy `ledger.append()` calls in the module.
- PublicWebResearch constructor now enforces the EventLedger database contract. Durable result-row insertion and `research.web_search.completed` are atomic. The quota reservation remains a separate durable transaction before the external adapter call, intentionally preserving budget consumption when the adapter fails; no external call is held inside a database transaction.
- Added injected audit-failure rollback and split-database regressions. InstitutionalGovernance test module: 29 methods; PublicWebResearch: 4 methods. All AUTHORED, NOT EXECUTED.

Canonical audit updated: `docs/WI_RESEARCH_AND_OPERATIONS_TRANSACTION_AUDIT_2026-11-28.md`.

Remaining writer review: WhetzyGovernanceGateway, RuntimeAdministration, Runtime and ArtifactVault. Keep Whetzy strictly read-only; do not activate connectors. Do not wrap model/provider/network calls in SQLite transactions. Classify read-audit and external side-effect paths separately from domain state writes.

G1-05 remains IN_PROGRESS. No acceptance PASS is inferred. No tests, Actions, runtime, workers, providers, paid operations, Whetzy writes, external publication, financial operations, merge or deployment occurred.


## 29. WhetzyGovernanceGateway transaction and fail-closed continuation — 2026-11-28

WhetzyGovernanceGateway now enforces a shared resolved database with EventLedger. Owner grant creation verifies the Owner session on the active SQLite transaction connection, then persists the grant and creation event atomically. Read authorization persists the replay-protection request, quota increment and authorization event in one transaction; audit failure rolls back the request/quota and returns no authorization.

Emergency revocation is intentionally not converted to rollback-on-audit-failure: it commits the disabled grant first, then appends the audit event. This preserves fail-closed revocation if the ledger is unavailable. It is an explicit exception to domain+ledger atomicity and still needs a durable audit outbox/reconciliation mechanism. Runtime-session verification remains outside the authorization write transaction and requires a separate revocation-race review.

Added three regression methods; test module has 20 methods total, all AUTHORED / NOT EXECUTED. Canonical transaction audit updated at `docs/WI_RESEARCH_AND_OPERATIONS_TRANSACTION_AUDIT_2026-11-28.md`. Whetzy remains strictly read-only; no connector, repository read/write or production operation was activated.

G1-05 remains IN_PROGRESS. No acceptance PASS is inferred. No tests, Actions, runtime, workers, providers, paid operations, Whetzy writes, external publication, financial operations, merge or deployment occurred.


## 30. RuntimeAdministration revocation transaction and audit outbox — 2026-11-28

Closed the split revocation/audit gap without weakening fail-closed behavior. SessionAuthority `verify`, `revoke_session` and `revoke_agent` now accept a caller-owned SQLite connection. RuntimeAdministration enforces that OwnerSessionAuthority, SessionAuthority and EventLedger use the same resolved database; Owner authorization, session/agent revocation and ledger append run in one `BEGIN IMMEDIATE` transaction.

If the ledger append fails, RuntimeAdministration commits the revocation plus a durable `PENDING` row in `runtime_admin_audit_outbox`, then surfaces the original error. The Owner-only `reconcile_audit_outbox` retries the event and marks it reconciled atomically with the hash-chain append. Added tests for agent/session fail-closed revocation, pending outbox, successful reconciliation, ledger-chain validity and split database rejection. Test module: seven methods; AUTHORED, NOT EXECUTED.

Canonical audit updated: `docs/WI_RESEARCH_AND_OPERATIONS_TRANSACTION_AUDIT_2026-11-28.md`. This is not a guarantee under filesystem/disk-full failure; operational fault drills remain open. No worker or automatic reconciliation process was activated.

G1-05 remains IN_PROGRESS. No acceptance PASS is inferred. No tests, Actions, runtime, workers, providers, paid operations, Whetzy writes, external publication, financial operations, merge or deployment occurred.


## 31. Exact continuation snapshot — 2026-11-28

- Branch: `integration/wi-single-release-2026-11-28`.
- Candidate HEAD before this snapshot note: `f853a44acfbe36f16ace637d753fbfe0051fd5c9`.
- Base: `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`; live compare: 3037 commits ahead / 0 behind at this metadata snapshot.
- PR #25: OPEN / DRAFT / unmerged / reported mergeable; 530 changed files; +97,973 / -1,378; 3,037 commits.
- Exact-HEAD workflow runs: 0; PR reviews: 0.
- No tests or scripts were executed. All newly added regressions are AUTHORED, NOT EXECUTED.
- Work in this continuation: private-memory audit and guards; ResearchIntelligence (6), OperationsStore (3), PublicWebResearch result/audit, InstitutionalGovernance (7), Whetzy grant/authorization transaction boundaries, and RuntimeAdministration revocation outbox.
- G1-05 remains IN_PROGRESS. No acceptance PASS is inferred. No change to main, merge, deployment, runtime/worker/provider activation, paid spend, Whetzy connector activity, external publication or financial action.

This snapshot supersedes older metadata counts in this handoff and PR description. The exact final HEAD will advance once this snapshot note is committed.


## 32. Runtime, Whetzy and ArtifactVault continuation — 2026-11-28

Implemented additional persistence boundaries:
- WhetzyGovernanceGateway now has a durable audit outbox for emergency revocation. Grant disablement and PENDING audit intent commit together if the ledger append fails; Owner-authenticated reconciliation retries atomically. Owner/runtime authorities and ledger are fenced to one resolved database. Runtime-session verification now uses the same write-transaction connection as grant quota/request/audit persistence.
- AgentRuntime constructor rejects split SQLite files across EventLedger, MissionStore, TaskScheduler and SessionAuthority.
- ArtifactVault enforces shared database paths for optional Owner/Runtime authorities. Encrypted read audit is transaction-bound; on ledger failure it stores a PENDING outbox event, denies returning plaintext, and requires Owner-authenticated reconciliation.
- Added regression methods: Runtime test module 30; ArtifactVault 12; Whetzy gateway 21. All AUTHORED, NOT EXECUTED; all newly inserted methods verified to appear before the module entrypoint.

Canonical audit updated: `docs/WI_RESEARCH_AND_OPERATIONS_TRANSACTION_AUDIT_2026-11-28.md`.

Remaining Runtime work is substantial: transaction/outbox treatment for execution success/failure, security clearance denials, mailbox replies and tool action result uncertainty. Keep all model/provider/tool calls outside SQLite transactions. ArtifactVault backup/restore and retention filesystem side effects still need crash-recovery drills; read outbox itself is not a substitute for backup durability. Whetzy remains strictly read-only; no connector is activated.

No tests, scripts, Actions, runtime, workers or providers executed. G1-05 remains IN_PROGRESS. No acceptance PASS, merge, deployment, external publication or financial action.


## 33. AgentRuntime result/failure transaction continuation — 2026-11-28

- Successful result persistence is now atomic: TaskScheduler submission, task status transition, runtime_runs row, task.submitted_for_review and runtime.result.persisted commit or roll back together in one BEGIN IMMEDIATE transaction. Provider/model execution and filesystem artifact creation remain outside the transaction.
- Runtime failure state transition, task.failed and runtime.execution.failed now commit together. Audit failure rolls back the task transition, leaving the lease RUNNING for expiry/reconciliation instead of persisting an unaudited failure state.
- Added regression methods for result commit parity, result audit rollback and failure audit rollback; strengthened provider-timeout event/hash-chain assertions. Runtime test module source inventory: 34 methods. AUTHORED, NOT EXECUTED.
- The artifact may remain orphaned if the final SQLite result transaction fails. Filesystem retention/reconciliation is still required. Mailbox reply audit recovery, tool-action outcome uncertainty, clearance-denial fault behavior and crash drills remain open.
- G1-05 remains IN_PROGRESS. No tests, scripts, Actions or runtime operations were executed; no merge, deployment, provider/worker activation, Whetzy write or financial action occurred.

Next tranche: inspect execute_tool end-to-end for IN_PROGRESS/UNCERTAIN request persistence, adapter side-effect boundary, idempotent result recording and crash recovery. Then close mailbox audit recovery and perform the full SQLite writer/caller audit before freezing the exact candidate SHA.


## 34. AgentRuntime tool-action lifecycle audit — 2026-11-28

- Tool request registration now re-verifies SessionAuthority on the same BEGIN IMMEDIATE connection as the durable idempotency claim and appends runtime.tool.action.started.
- Tool adapter invocation remains outside SQLite transactions. Successful result persistence and runtime.tool.action.completed are atomic. Adapter/result uncertainty persists UNCERTAIN with runtime.tool.action.uncertain; pre-adapter failures are marked FAILED. Automatic replay remains blocked for IN_PROGRESS/UNCERTAIN requests.
- Added completion-audit failure injection after an adapter side effect and strengthened idempotency/uncertain-outcome event assertions. Runtime test source inventory: 34 methods; AUTHORED, NOT EXECUTED.
- Limitation: revocation after pre-dispatch authorization cannot undo an external side effect already dispatched. If uncertainty-event persistence also fails, the request remains IN_PROGRESS and must be reconciled conservatively.
- G1-05 remains IN_PROGRESS. No tests, scripts, Actions or runtime operations were executed. No merge, deployment, provider/worker activation, Whetzy write or financial action occurred.


## 35. Tool denial and reservation audit completion — 2026-11-28

- Failed tool-budget reservation now closes the started request with runtime.tool.action.reservation_failed while deleting the pending idempotency row in the same transaction.
- Policy denial now closes the started request with runtime.tool.action.denied while deleting the pending row in the same transaction. No adapter call occurs and the budget reservation is released.
- Added assertions for both event pairs and hash-chain integrity. Runtime test module source inventory remains 34 methods; AUTHORED, NOT EXECUTED.
- Tool lifecycle states now have explicit start, completion, denial, reservation-failure, pre-dispatch failure and uncertain-outcome events. External adapter execution remains outside SQLite transactions. IN_PROGRESS requests remain non-replayable until reconciliation.
- G1-05 remains IN_PROGRESS. No tests, scripts, Actions or runtime operations were executed; no merge, deployment, provider/worker activation, Whetzy write or financial action occurred.


## Exact source snapshot after tool lifecycle continuation — 2026-11-28

- Source HEAD: 2d50314475db00aa06b5832523bdbb0b6f9443fe.
- Tool idempotency error messaging now accurately states that any already-claimed key is non-replayable pending explicit reconciliation, including FAILED terminal states.
- Runtime test inventory remains 34 authored methods; NOT EXECUTED. No acceptance state is promoted.
- This source snapshot is not locally verified. PR metadata must be refreshed after this handoff commit; PR remains Draft and unmerged.


## 36. Durable mailbox lifecycle — 2026-11-29

- Added runtime_mailbox_replies durable claims keyed by (agent_id,message_id), with canonical message hash, provider/model, lifecycle status and persisted response/artifact references.
- SessionAuthority is re-verified on the same BEGIN IMMEDIATE connection that claims a message. Identical COMPLETED messages return the stored response; content mismatch and all non-completed states are blocked from automatic replay.
- Start, completion, pre-provider failure and provider/persistence uncertainty have hash-chained lifecycle events. Provider invocation stays outside SQLite write transactions. If uncertainty audit persistence fails, the claim remains IN_PROGRESS and non-replayable.
- Added Owner-only, evidence-referenced reconciliation through PolicyEngine.owner_sessions. It marks an interrupted/uncertain claim RECONCILED_UNCERTAIN and never replays the provider call. Non-Owner tokens are rejected.
- Added mailbox regression coverage for idempotent completion, message-ID content mismatch, provider timeout, pre-provider budget failure, completion-audit failure, Owner reconciliation and non-Owner denial. Runtime test module source inventory: 40 methods; AUTHORED, NOT EXECUTED.
- Remaining mailbox limitations: filesystem artifact may be orphaned if final DB transaction fails; no provider-side request ID exists to query/confirm a lost remote response; Owner reconciliation is deliberately terminal and conservative. Continue with orphan artifact inventory/recovery, clearance-denial transaction parity, then full SQLite writer/migration audit.
- G1-05 remains IN_PROGRESS. No tests/scripts/Actions/runtime operations executed; no merge, deployment, provider/worker activation, Whetzy write or financial action.


## 37. ArtifactVault orphan ciphertext recovery — 2026-11-29

- Added `artifact_file_recovery` journal and Owner-only `reconcile_orphan_files`.
- Recovery only discovers stale files in the exact content-addressed `<2 hex>/<62 hex>.enc` layout. It excludes symlinks, malformed names, temporary files, recent files and paths referenced by `protected_artifacts`.
- Before unlink, the code rechecks the resolved parent, symlink status, size and nanosecond mtime, and rechecks the protected-artifact reference under `BEGIN IMMEDIATE`.
- Discovery and deletion are independently ledgered. A crash after unlink but before final journal commit is recoverable: the next pass records completion for the already-missing file. Changed files are retained.
- Added one regression covering Owner authentication, stale orphan cleanup, recent-file preservation, live-artifact preservation and ledger-chain integrity. ArtifactVault test module now has 13 source methods; AUTHORED, NOT EXECUTED.
- Canonical transaction audit updated in `docs/WI_RESEARCH_AND_OPERATIONS_TRANSACTION_AUDIT_2026-11-28.md`.
- Implementation status: IMPLEMENTED for the identified orphan-ciphertext recovery gap. Final local execution, exact-SHA fault injection, concurrent writer and platform-specific filesystem verification remain pending in the final verification phase.
- No tests, scripts, Actions, runtime, workers, providers, Whetzy writes, financial operations, merge or deployment were executed.


## 38. AgentRuntime clearance denial atomicity — 2026-11-29

- Task compartment mismatch and C0–C5 clearance denial now append `security.clearance.denied` in the same scheduler transaction as `task.failed` and `runtime.execution.failed`.
- If a task concurrently leaves RUNNING, runtime failure and security denial events are still appended together. If ledger append fails during the task transition, the state transition rolls back and the task remains eligible for lease expiry/reconciliation.
- Tool clearance denial re-verifies the live runtime session inside the same `BEGIN IMMEDIATE` transaction as the denial event. No action claim, budget reservation or adapter invocation precedes the denial.
- TaskScheduler atomic transitions now support additional transaction-bound events. Two regression methods were added for task-denial audit rollback and tool-denial audit failure; existing tests now assert event parity/order and hash-chain integrity.
- Runtime test source inventory: 42 methods; AUTHORED, NOT EXECUTED. Canonical transaction audit updated.
- Implementation status: IMPLEMENTED for the reviewed C0–C5 task/tool denial paths. Exact-SHA local execution, concurrent revocation/transition and injected storage failure verification remain in final verification.
- No tests, scripts, Actions, runtime, workers, providers, Whetzy writes, financial operations, merge or deployment occurred.


### ArtifactVault retention recovery correction — 2026-11-29

- Extended orphan discovery to include disabled, non-legal-hold retention tombstones. This closes the case where retention metadata was safely disabled but filesystem unlink failed or the process stopped.
- Active artifacts and legal-hold records remain excluded. Disabled retention files are eligible only after the configured minimum age and exact file-identity recheck.
- Recovery history is reusable: if a previously deleted content-addressed path reappears after restore and later expires, its journal row can return from DELETED to DISCOVERED with fresh size/mtime evidence.
- Regression fixture now covers both an unreferenced stale ciphertext file and an expired disabled artifact, while preserving a fresh file and a live protected artifact.
- Source implementation and documentation are updated; tests remain authored, NOT EXECUTED.


### ArtifactVault backup/restore hardening — 2026-11-29

- Added strict digest-to-relative-path validation for backup/restore, rejecting traversal, malformed content-addressed paths, symlink components and non-regular files.
- Backup artifact copies and manifest publication use temporary files and atomic replacement; manifest symlinks are rejected.
- Restore verifies and stages ciphertext first, then promotes files and commits metadata plus ledger events inside a short `BEGIN IMMEDIATE` transaction. Temporary staging files are cleaned on exceptions.
- Existing destination ciphertext must match the verified backup hash. A promoted file left by a failed metadata/audit transaction is recoverable through the Owner orphan reconciler.
- Added two regression methods for digest/path mismatch and restore-audit failure followed by orphan recovery. ArtifactVault test module now has 15 source methods, AUTHORED / NOT EXECUTED.
- Canonical transaction audit updated. Implementation status: IMPLEMENTED for the reviewed backup/restore path and transaction gaps; final filesystem fault/concurrency verification remains reserved for local final phase.


## 39. MissionStore additive legacy migration — 2026-11-29

- Added additive migrations for known legacy MissionStore columns: `owner_approval_required`, `approval_ref`, `updated_at`, `action_digest` and `approved_at`. Schema checks and ALTERs run inside the constructor's `BEGIN IMMEDIATE` transaction.
- Missing non-additive identity columns fail closed; existing approval rows are preserved, with legacy missing action digests defaulting to empty and therefore not authorizing exact-action transitions.
- Added mission-approval lookup index and explicit column lists for new writes.
- Added a legacy-schema regression that preserves old mission/approval rows, checks migration defaults, records a new exact-action approval and successfully transitions the legacy mission.
- `tests/test_missions.py`: 15 source methods, AUTHORED / NOT EXECUTED. The historical matrix now records this migration; full multi-store historical snapshots remain open.
- Implementation status: IMPLEMENTED for the identified MissionStore additive migration gap. Exact-SHA migration suite, multi-process startup and full historical schema inventory remain in final verification.


## 40. MissionPlanDispatcher additive legacy migration — 2026-11-29

- Added additive migration for legacy `mission_plans` tables, creating missing `approval_ref`, `created_at` and `updated_at` columns under the constructor's `BEGIN IMMEDIATE` transaction.
- Required identity/data columns are validated and missing non-additive fields fail closed. Existing plan rows are preserved; the unique mission/digest index is recreated idempotently.
- Added a legacy schema regression with an existing persisted plan and checks for preserved values plus migration defaults.
- MissionStore and MissionPlanDispatcher now each have targeted additive legacy migration fixtures. Full historical schemas for all WI-owned SQLite stores remain open.
- Tests are authored, NOT EXECUTED; no acceptance PASS is inferred.


## 41. SQLite static inventory alias detection — 2026-11-29

- Extended `scripts/wi_engineering_audit.py` to discover SQLite connections through aliased module imports and `from sqlite3 import connect` aliases, not only direct `sqlite3.connect`/ `sqlite.connect` calls.
- Each discovered connection now records its binding form as well as the database expression and source line.
- Added a focused scanner regression. `tests/test_wi_engineering_audit.py` now has five source methods; AUTHORED, NOT EXECUTED.
- Canonical historical migration matrix updated. Static discovery remains heuristic and does not resolve every runtime path or dynamic factory.


## 42. Transactional SQLite bootstrap and legacy-shape validation — 2026-11-29

- Constructor schema work now runs under explicit `BEGIN IMMEDIATE` in AgentMemoryIndex, LearningMemory, SessionAuthority, AgentRuntime, ArtifactVault, TaskScheduler, RuntimeOperationsSupervisor, RuntimeAdministration, RuntimeKeyRotationCoordinator, RuntimeSupervisor and RuntimeWatchdog. RuntimeHost's existing write transaction now validates the legacy process-session schema after its known `process_id` addition.
- ArtifactVault's schema setup no longer uses `executescript`, avoiding SQLite's implicit pre-script commit that could split DDL from the surrounding migration transaction.
- Required columns are checked for the reviewed tables before dependent indexes/recovery queries. Unknown/incompatible legacy schemas fail closed. Existing known additive migrations are preserved: AgentMemoryIndex claim metadata, runtime action-request mission linkage, ArtifactVault legal hold, Scheduler lease/dependency/retry fields, RuntimeHost process ID and RuntimeOperations context-retention count.
- Added atomic rollback regressions for incompatible legacy schemas in AgentMemoryIndex, LearningMemory, SessionAuthority and ArtifactVault. Tests remain AUTHORED / NOT EXECUTED.
- Canonical historical migration matrix and transaction audit updated. Implementation is complete for the identified constructor transaction/validation gaps in these modules; exhaustive supported-release snapshots, external writers, FK/trigger parity, multiprocess startup and exact-SHA fault injection remain open for final local verification.


### Updated source test inventory after SQLite bootstrap tranche — 2026-11-29

- `tests/test_agent_memory.py`: 17 methods.
- `tests/test_learning_memory.py`: 9 methods.
- `tests/test_runtime.py`: 43 methods.
- `tests/test_artifact_vault.py`: 16 methods.
- `tests/test_missions.py`: 15 methods.
- `tests/test_mission_plan_dispatcher.py`: 13 methods.
- `tests/test_wi_engineering_audit.py`: 5 methods.

Counts are source-level method inventories only. None of these tests have been executed. A source scan of the reviewed persistence modules found zero direct `ledger.append()` call sites in the modules inventoried in this tranche; their observed audit writes use `append_in_transaction()`. This is not a proof of runtime behavior, transaction coverage for every code path, or correctness of external side effects.


## 43. Repository-wide SQLite executescript transaction fence — 2026-11-29

- Audited all 126 changed Python modules under `src/wi/` for SQLite connection/schema patterns.
- Found and corrected 48 modules whose schema initialization used `executescript` without an explicit transaction inside the script. Each now starts with `BEGIN IMMEDIATE;`, preserving DDL atomicity through the connection context's commit/rollback.
- InstitutionalGovernance had two script calls in one initialization path. The second script was converted into individual trigger `execute` statements so it does not implicitly commit the first schema/migration transaction.
- Added a repository-wide static contract in `tests/test_sqlite_migration_matrix.py` scanning all `src/wi/*.py` modules and checking every recognized schema script begins with the explicit transaction marker.
- Additional files changed in this tranche include Accounting, Agent Economy, AQIL, Asset, Commercial, Customer Success, Experiment Governance, External Provider Registry, Founder Portfolio, Institutional, Knowledge, Mailbox, Marketplace, Opportunity, Prototype, Release Readiness, Review Authorities, Subscription Operations, Tax, Token, Treasury and Venture subsystems.
- This is schema-bootstrap transaction fencing, not full migration certification. Historical snapshot compatibility, required-column validation for all 48 modules, foreign-key/index/trigger parity, and runtime fault/concurrency verification remain open. Tests are AUTHORED / NOT EXECUTED.


## 44. Remaining direct-DDL stores and JARVIS authority audit — 2026-11-29

- Added `BEGIN IMMEDIATE` around direct constructor DDL in FinancialRecoveryControlPlane, InstitutionalGraph, DecisionJournal, OpportunityRegistry, ExecutiveAuthority, QuotaManager and InferenceUsageLedger.
- Found and fixed a domain/audit split in ExecutiveAuthority: the local authority audit row and EventLedger event now commit atomically on the same connection. The Owner token is re-verified inside that transaction, and the constructor enforces a shared database with OwnerSessionAuthority and EventLedger.
- Added ExecutiveAuthority regressions for ledger-failure rollback and split-database rejection. Its test module now has 9 methods, AUTHORED / NOT EXECUTED.
- Canonical historical migration matrix updated. The repository-wide static guard covers the 48 discovered executescript modules; this tranche additionally closes direct-DDL initialization paths that do not use executescript.


## 45. DecisionJournal, OpportunityRegistry and VentureFoundry transaction parity — 2026-11-29

- Fixed five domain/audit split paths in Institutional services: DecisionJournal decision creation, forecast locking and outcome resolution; OpportunityRegistry opportunity creation and stage transitions.
- Fixed three VentureFoundry writes: proposal creation, validation-plan attachment and prototype attachment. All now use one write transaction with EventLedger; mutable stage checks are performed under the write lock.
- DecisionJournal and OpportunityRegistry enforce shared database wiring with EventLedger. VentureFoundry additionally enforces shared database wiring with OwnerSessionAuthority and InstitutionalGovernance; Owner session verification is repeated on the same connection used for the governance proof and venture decision.
- Added injected-ledger-failure regressions in `tests/test_institutional.py` and `tests/test_venture.py`. AUTHORED / NOT EXECUTED.
- A 126-module direct-call scan found remaining direct ledger append calls in append-only CareerService events and fail-closed read/rejection audit paths in ContextRegistry and Whetzy source reader. No separately committed domain mutation was identified in those reviewed call sites. Whetzy remains read-only.


### Updated source test inventory after institutional/venture writer parity — 2026-11-29

- `tests/test_institutional.py`: 15 methods.
- `tests/test_venture.py`: 4 methods.
- `tests/test_executive_authority.py`: 9 methods.
- Previously inventoried: AgentMemory 17; LearningMemory 9; Runtime 43; ArtifactVault 16; EventLedger 9; SQLite migration matrix 5; MissionStore 15; MissionPlanDispatcher 13; Engineering Audit 5.
- All figures are source-level test method counts only. No tests have been executed.


## 11. Global technology intelligence and WI-CIF — 2026-11-29
The first discovery/documentation tranche was added directly to this PR #25 branch:
- `docs/WI_GLOBAL_OPEN_SOURCE_LANDSCAPE_2026-11-29.md`
- `docs/WI_REPOSITORY_DISCOVERY_CATALOG_2026-11-29.json`
- `docs/WI_COLLECTIVE_INTELLIGENCE_FABRIC_2026-11-29.md`
- `docs/WI_NON_DESTRUCTIVE_INTEGRATION_BLUEPRINT_2026-11-29.md`
- Updated `docs/TECHNOLOGY_INTELLIGENCE_AND_ADAPTATION.md`, `docs/INDEX.md` and `README.md`.

The discovery pass verified repository metadata and top-level license files for selected projects. It is an initial shortlist, not a complete global audit. Restate is marked LEGAL_REVIEW_REQUIRED (BUSL-1.1); Langfuse has separately licensed EE paths; Microsoft Agent Framework exact guessed repository path returned 404 and remains UNKNOWN. No external code was cloned, executed, installed or integrated.

WI-CIF is a proposal over existing WI authority/runtime/memory/ledger services, not an implemented or active swarm. It does not create a second task, identity, budget, approval or policy authority.

### Updated live snapshot before documentation batch
PR #25 was OPEN / DRAFT / unmerged, GitHub mergeable=true; branch `integration/wi-single-release-2026-11-28`; HEAD `88415e72a9aa4b17d4007f07ff1c4fd535a2fe17`; 3,464 commits ahead / 0 behind; 535 changed files; +103,542 / -1,477. This is the pre-documentation snapshot. Refresh live metadata after all writes; do not use this SHA as the new documentation HEAD.

### Next execution sequence
1. Continue source-level authorization and transaction audit in the existing institutional services; no tests are run during this tranche.
2. Finish the global repository investigation domain by domain with exact canonical URLs, pinned releases/SHAs, full license scope, SBOM, security advisories, tests and WI overlap.
3. Build a capability/compatibility matrix before any dependency integration.
4. Implement WI-CIF only as a schema/contract and offline synthetic proof first, reusing current runtime and governance.
5. Keep PR #25 Draft and defer exact-SHA full verification to the clean local final run. No merge, deployment, provider/worker activation, Whetzy write or financial operation.


## 12. Executive Intelligence read-authorization tranche — 2026-11-29

The next source-level wave addressed check/use gaps in ExecutiveBriefing and ExecutiveTelemetry:
- briefing reads, mission/approval projections and immutable briefing insert now verify the live Owner session inside their respective SQLite read/write transactions;
- telemetry verifies Owner in the same read transaction as ledger verification/latest-event/count and mission projections;
- EventLedger exposes connection-aware read helpers while preserving existing public methods;
- both executive services reject split database wiring across service, ledger and OwnerSessionAuthority;
- regression tests were authored for transaction-bound authorization and split-database rejection.

Audit: `docs/WI_EXECUTIVE_INTELLIGENCE_READ_AUTHORIZATION_AUDIT_2026-11-29.md`. Tests remain NOT EXECUTED. No static auditor, test suite, worker, provider, financial operation or deployment was run.

Exact current branch HEAD after this tranche's documentation update must be re-fetched; the last observed code HEAD before the audit document was `110a862f94930a52d880d6a8080cd45bb6725fd3`. PR #25 remains Draft and unmerged.

Next: inspect downstream telemetry adapters, then InstitutionalGovernanceEngine direct read methods and legacy CouncilGovernance consumers; preserve caller compatibility and do not infer that a service method is unused merely because a text search returned no indexed results.


## 13. Institutional Governance read-authorization wave — 2026-11-29

- `InstitutionalGovernanceEngine.list_decision_journal`, `list_dockets`, `get_docket`, `list_bodies` and `list_seats` now verify the live Owner session inside the SQLite read transaction that retrieves the data.
- Body and seat inventory methods now require an explicit Owner token; Mission Control passes the authenticated token to both service calls.
- Added regression tests for in-transaction verification and revoked-session denial across all five read surfaces. Tests are AUTHORED / NOT EXECUTED.
- `CouncilGovernance` in `src/wi/governance.py` is confirmed absent from RuntimeHost and Mission Control wiring; it remains a legacy module whose own documentation says it does not authenticate the human Owner. It is classified LEGACY_NOT_WIRED_IN_CURRENT_RUNTIME / SECURITY_REVIEW_REQUIRED_BEFORE_REUSE, not silently deleted.
- Audit: `docs/WI_INSTITUTIONAL_GOVERNANCE_READ_AUTHORIZATION_AUDIT_2026-11-29.md`.


## 14. Executive telemetry adapter authorization — 2026-11-29

- Added authenticated read wrappers for ResourceBudgetLedger aggregate summary and ScheduleRegistry schedule metrics; both validate Owner session inside the same read transaction as their SQL queries and reject split database wiring.
- ExecutiveTelemetry now calls these wrappers with the actual Owner session instead of passing only an Owner ID to the budget summary or using unauthenticated schedule metrics.
- Added regression tests for in-transaction verification and revoked-session denial. AUTHORED / NOT EXECUTED.
- Snapshot semantics remain explicitly non-global: independently sampled service observations, not one globally serializable cross-service snapshot. In-memory worker/lifecycle statuses are not database snapshots; security and business-finance adapters remain unavailable.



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


### Additional global research artifacts — 2026-11-29

- Added `WI_TECHNOLOGY_SCORECARD_2026-11-29.json`; scores remain null until technical quality, security, maturity, compatibility, cost and activity are evidence-backed.
- Added `WI_GLOBAL_CAPABILITY_MATRIX_2026-11-29.json`; WI runtime/governance/finance foundations are distinguished from WI-CIF proposal-only capabilities.
- Added `WI_RESEARCH_EVIDENCE_LEDGER_2026-11-29.json`, `WI_REVERSE_ENGINEERING_REPORT_2026-11-29.md`, `WI_LICENSE_AND_DEPENDENCY_AUDIT_2026-11-29.md` and `WI_SECURITY_REVIEW_EXTERNAL_PROJECTS_2026-11-29.md`.
- No external package installed or executed; no candidate receives production/security/legal approval from this initial pass.



## SQLite/EventLedger read-snapshot compatibility follow-up — 2026-11-29

- Hardened EventLedger's new caller-owned read helpers to normalize plain sqlite3 connections to `sqlite3.Row`, avoiding a hidden requirement that callers configure row_factory themselves.
- Added a regression using a plain connection and active transaction for chain verification and latest-event reads.
- The migration/compatibility matrix now records the transaction-bound executive, governance, budget and schedule read surfaces and clarifies that telemetry is not a globally serializable cross-service snapshot.
- Tests are AUTHORED / NOT EXECUTED. No migration, script, static auditor, test suite, worker, provider or external operation was run.



## MissionPlanDispatcher service-boundary authorization — 2026-11-29

- Replaced caller-supplied `owner_id` as dispatch authority with an explicit OwnerSessionAuthority + session token contract.
- The service rejects split database wiring and verifies the live Owner session inside the same `BEGIN IMMEDIATE` transaction as exact plan-digest verification, approval row, mission state transition, task inserts and EventLedger appends.
- Mission Control now passes its service-specific Owner authority and authenticated token.
- Added regression coverage for transaction-bound verification, revoked-session/no-mutation and split-database rejection. Existing dispatch/clearance/idempotency/rollback tests now use a real OwnerSessionAuthority. AUTHORED / NOT EXECUTED.
- Audit: `docs/WI_MISSION_PLAN_DISPATCHER_AUTHORIZATION_AUDIT_2026-11-29.md`.



## InstitutionalGraph and DecisionJournal authorization continuation — 2026-11-29

- InstitutionalGraph Owner façade now verifies FGT inside the same SQLite transaction as node/edge writes and neighbor reads; constructor rejects split Owner-session database.
- DecisionJournal outcome resolution no longer accepts a caller-supplied actor_id as authority. It requires OwnerSessionAuthority/token, verifies in the same `BEGIN IMMEDIATE` transaction as outcome update and EventLedger append.
- Added regression coverage for transaction-bound verification, revoked sessions, no-mutation and split-database rejection. AUTHORED / NOT EXECUTED.
- Architecture reconciliation: InstitutionalGraph and DecisionJournal already exist as implemented but not RuntimeHost-wired foundations; WI-CIF must extend them rather than duplicate. InstitutionalGovernanceEngine is integrated; the new Adversarial Twin/Cognitive Council protocol remains proposal-only.
- Audit: `docs/WI_INSTITUTIONAL_GRAPH_DECISION_JOURNAL_AUTHORIZATION_AUDIT_2026-11-29.md`.



## OpportunityRegistry Owner approval service boundary — 2026-11-29

- OpportunityRegistry `APPROVED` transitions now require OwnerSessionAuthority/token and reject split database wiring.
- The live Owner session is verified inside the same `BEGIN IMMEDIATE` transaction as the opportunity status update and EventLedger append; ledger actor identity is derived from the verified session.
- Non-approval research transitions retain their actor_id contract. OpportunityRegistry remains not RuntimeHost-wired.
- Regression coverage added for transaction binding, revoked-session no-mutation and split-database rejection. AUTHORED / NOT EXECUTED.
- Audit: `docs/WI_OPPORTUNITY_REGISTRY_AUTHORIZATION_AUDIT_2026-11-29.md`.



## Decision and opportunity read façade continuation — 2026-11-29

- DecisionJournal now provides Owner-authenticated `get_authenticated` and `brier_scores_authenticated` projections, verifying Owner within the same read transaction as decision/forecast retrieval.
- OpportunityRegistry now provides Owner-authenticated `get_authenticated`, verifying Owner within the same read transaction as opportunity detail retrieval.
- Raw `get`/Brier projection methods remain internal service primitives; do not expose them as external tools/routes without an authenticated façade.
- Regression tests added for transaction-bound reads and revoked-session denial. AUTHORED / NOT EXECUTED.



## WI-CIF 1 — evidence-carrying decision envelope foundation — 2026-11-29

- Added `src/wi/decision_envelope.py`: strict deterministic schema validation, evidence/claim cross-reference validation, same-compartment enforcement, explicit model/agent provenance, conflict and independence metadata, adversarial objection handling, expiry and secret/permission-field rejection, canonical SHA-256 digest.
- Added `DecisionJournal.create_from_envelope()`: stores the normalized envelope and digest in the existing DecisionJournal and appends `decision.envelope.recorded` in the same `BEGIN IMMEDIATE` transaction. No new database or second ledger.
- Added `tests/test_decision_envelope.py` for contract validation, policy readiness, compartment isolation, deterministic digest, atomic persistence, ledger rollback and duplicate IDs. AUTHORED / NOT EXECUTED.
- This is a pure contract/service adapter, not RuntimeHost-integrated. It does not authenticate agent identity; the trusted orchestrator must bind each opinion to an authenticated runtime session before calling the internal persistence primitive. It cannot grant permissions or execute actions.
- Audit: `docs/WI_CIF_1_EVIDENCE_ENVELOPE_IMPLEMENTATION_2026-11-29.md`.


CIF-1 provenance refinement: council opinions now require runtime_run_id, trace_ref, model provider/family/version and prompt/output SHA-256 digests. Added a regression for malformed digests. These are provenance claims until authenticated by the trusted orchestrator; the validator is not an identity provider. Tests remain authored, not executed.



## Consolidated handoff — 2026-11-29 07:45 UTC

### Exact repository snapshot before this handoff update
- Branch: `integration/wi-single-release-2026-11-28`.
- Source/doc HEAD before this handoff commit: `2761265f01cf647810d834f4ba40ce982be581a4`.
- Base: `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- PR #25: OPEN / DRAFT / unmerged; Pulls API `mergeable=true`, `mergeable_state=clean`.
- 3,585 commits ahead / 0 behind; 555 changed files; +107,446 / -1,505.

### Technology research and WI-CIF
- Discovery catalog and evidence ledger contain 25 repository candidates across agent orchestration, memory, observability, durable execution, protocols, policy, local data, quant, blockchain, ERP and automation.
- Scorecard has 25 candidates; all numeric dimensions remain null where full code/security/benchmark evidence is absent. This is intentional.
- Global capability matrix has 24 capability records and distinguishes integrated, implemented, documented-only and blocked states.
- Added landscape waves A/B, scoped reverse-engineering report, license audit, external security review, integration blueprint and evidence ledger.
- WI-CIF architecture now has CIF-1 evidence envelope implemented in `src/wi/decision_envelope.py` and `DecisionJournal.create_from_envelope()`. It is not RuntimeHost-integrated. It has no policy or execution authority and does not authenticate agent identity; the trusted orchestrator must bind opinions to real runtime sessions.
- Tests added in `tests/test_decision_envelope.py`; AUTHORED / NOT EXECUTED.

### Authorization/transaction continuation
- ExecutiveBriefing and ExecutiveTelemetry Owner reads/writes are transaction-bound; budget and schedule telemetry use authenticated read wrappers.
- InstitutionalGovernance Owner docket/journal/body/seat reads are transaction-bound; Mission Control passes explicit Owner tokens.
- MissionPlanDispatcher approval/dispatch requires a live Owner session in the same write transaction as mission/task/ledger changes.
- InstitutionalGraph Owner façade and DecisionJournal outcome/read projections require transaction-bound Owner sessions.
- OpportunityRegistry approval and Owner detail reads use authenticated service façades.
- EventLedger exposes connection-bound read helpers for chain verification and event listing.
- Tests were authored for all these changes; none were executed.

### Remaining gates and next work
1. Authenticate each CIF opinion against AgentRuntime run/session records before allowing `create_from_envelope` to be called from a runtime path.
2. Integrate the envelope with the existing governance docket and MissionStore using one authoritative mission/approval/ledger path—no duplicate council database.
3. Continue direct service-consumer audit for raw internal read methods and legacy CouncilGovernance; do not infer absence of callers from an unindexed code search.
4. Continue domain-specific source audit for external projects, exact release pins, full dependency/SBOM/security/license review and synthetic benchmark.
5. Freeze an exact candidate SHA and run the local verification plan only after FGT approves the verification window. Preserve logs, exit codes, environment and artifacts.

### Execution and safety status
- Tests, scripts, static auditors, migrations and workflows: NOT EXECUTED in this continuation.
- External repositories: not cloned, installed or executed.
- Runtime agents/workers/providers: not activated.
- Whetzy writes: none.
- Wallet, custody, live trading, token issuance, signing, money movement, paid spend, deployment and merge: none.
- PR #25 remains Draft. No acceptance gate is promoted based solely on authored code/tests or documentation.
