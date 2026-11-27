# Current continuation status — 2026-11-27

> **This section supersedes the historical snapshots below.** This document update advances the branch. Always read the live head from PR #24 before accepting test evidence.

- Repository: Neopram/whetzy-intelligence
- Branch: wi/engineering-engine-bootstrap-2026-11-26
- PR #24: OPEN, DRAFT, mergeable=true, unmerged; base is feature/master-continuation-execution-program, not main.
- Last full source comparison before this status refresh: head `2cecaa89fb6d18661434d3751083731aeb4b63a4`; base `5b8907227e884697a60d864754e4d059f3043b33`; 297 commits ahead, 0 behind; 59 changed files, 5,047 additions, 300 deletions.
- `main` remains `bb51d49097b9f0c00734f32b4b05570a9b5349ec`; no merge or main mutation occurred.
- The PR remains Draft. Do not merge or mark ready.

## Completed source/documentation work in this continuation

1. **Scheduler caller inventory:** static scan of all 137 Python modules under `src/`. RuntimeHost is the sole production TaskScheduler constructor; AgentRuntime uses claim_next/get/submit_for_review/fail/review_submission; ScheduleRegistry uses enqueue/get; Mission Control uses owner_release_after_reconciliation. TaskScheduler.complete has no production caller. MissionPlanDispatcher is the separate `task_queue` writer; its plan validator now enforces bounded string fields, allowed keys, unique dependencies and bounded acceptance criteria.
2. **Dispatcher parity tests:** authorized fixtures now use the configured Owner identity; tests separately cover non-Owner rejection, invalid mission ID types, invalid task field types, unsupported keys and duplicate dependencies. Existing tests cover dependency ordering, assignment, audit-failure rollback, duplicate task IDs and payload/size parity.
3. **Budget lifecycle:** provider and compute budgets are reserved for task execution and mailbox model calls; tool budgets are reserved before policy authorization. Missing ResourceBudgetLedger fails closed. Measured usage and estimated usage are distinguished; adapter failures are conservatively settled as estimates.
4. **Interrupted action recovery:** ActionReconciler is constructed by RuntimeHost with the shared EventLedger and exposed through Owner-only inventory/history/reconcile routes. Every reconciliation write now fails closed if the shared EventLedger is absent. IN_PROGRESS can be marked UNCERTAIN, then resolved as completed or not executed. No automatic replay.
5. **Budget recovery:** Owner-only inventory includes RESERVED and estimated SETTLED entries. Owner can release confirmed-unused reservations, settle at estimate, or replace an estimate with evidenced usage. Reconciliation replay checks the stored decision against current reservation status, amount, estimate flag and overrun; state drift fails closed. Budget row, reconciliation record and ledger append share one SQLite transaction.
6. **Fault coverage added:** tests cover budget reconciliation rollback when ledger append fails, rejection of replay after reservation-state drift, and action-reconciliation denial without a shared EventLedger. These tests are authored, not executed.
7. **Mission Control UI:** Owner recovery panel lists unresolved actions and budget reservations and submits explicit Owner decisions. The UI explicitly warns that evidence references are Owner-supplied pointers/attestations, not independently verified receipts.
8. **Documentation:** 132 Markdown files under `docs/` plus the root README (133 total) were reviewed. A curated `docs/INDEX.md` was added and linked from README; its 49 internal Markdown links were checked against the repository tree. The case-only duplicate Whetzy stewardship filename was consolidated and removed; no case-insensitive path collisions remain. Historical JARVIS verification-defer language and earlier integration snapshots are now labelled as historical.
9. **UI/backend route crosswalk:** 150 normalized UI API path literals; every literal was found in Mission Control source. This is static, not live HTTP proof.

## Remaining acceptance blockers

- **Tests are not verified.** The complete suite has not executed on the final PR SHA. Latest Actions run `46021493655` on source head `2cecaa89fb6d18661434d3751083731aeb4b63a4` ended before runner assignment: job `140581986878`, `runner_id=0`, empty runner name and no steps. A second run on the same SHA behaved the same. This is not a test assertion failure and is not a passing result. The local clone attempt failed because this execution environment could not resolve `github.com`.
- **Evidence content is not independently verified.** APIs store a non-empty Owner-provided `evidence_ref`; they do not fetch or validate the referenced external receipt/artifact. This is an authenticated Owner attestation pointer, not independently verified external evidence.
- **MissionPlanDispatcher parity:** core validation and queue invariants have been strengthened, but a full differential test of every malformed-input branch against TaskScheduler.enqueue remains advisable.
- **Fault injection and multi-process races:** interruption points and competing runtime/Mission Control processes still need exact-SHA execution. The new rollback/state-drift cases are authored, not executed.
- **Financial boundary:** token/operation units are not euro-cost or invoice metering; `free_quota_remaining` remains an Owner-maintained snapshot.

## Exact-SHA verification gate

On the exact live PR head, run `.\\scripts\\verify_wi.ps1` from Windows PowerShell with Python 3.12 and Node 20, or `python scripts/verify_local.py` on a trusted host. Capture SHA, versions, command, full output, test count and exit code. If the branch advances, rerun. See `docs/LOCAL_VERIFICATION.md`.

## Authoritative current audit

See `docs/WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md`. The earlier sections below preserve dated historical snapshots only.

# WI continuation status — 2026-11-27

## Repository snapshot

- Repository: `Neopram/whetzy-intelligence`
- Pull request: #24 — Draft, open, unmerged
- Working branch: `wi/engineering-engine-bootstrap-2026-11-26`
- Code head before this status refresh: `e90efc0969dd4ba70ae97319cae484994a479202`
- PR base: `5b8907227e884697a60d864754e4d059f3043b33`
- Comparison before this status refresh: 199 commits ahead, 0 behind; compare status `ahead`
- `main`: `bb51d49097b9f0c00734f32b4b05570a9b5349ec` (unchanged)

This document is an implementation/verification snapshot, not an acceptance certificate. The PR remains Draft. No merge, rebase, force-push, production deployment, external provider activation, or agent activation is authorized by this snapshot.

## Current implementation represented in PR #24

### Runtime and governance
- Owner-only runtime host start/stop controls with READY admission checks and bounded shutdown.
- Direct runtime supervisor calls are gated by lifecycle state.
- Managed services must register with lifecycle shutdown before they start.
- Worker pool and operations loop have separate Owner-only controls and remain dormant by default.
- C0–C5 clearance is independent of R0–R5 action risk; compartment membership is explicit and unknown compartments/R5/C5 agent grants fail closed.
- R3/R4 approvals are bound to exact action digest, target, scope, limits, Owner identity, expiry and one-time nonce; approval context is included in idempotency.

### Durable planning and task execution
- Mission proposals are persisted as canonical immutable plans with SHA-256 digests.
- Owner dispatch revalidates eligible principals/skills and transactionally persists mission approval, tasks, dependencies and ledger events.
- Scheduler claims dependent tasks only after prerequisites reach COMPLETED.
- Retry classification distinguishes transient, terminal and unknown outcomes; unknown outcomes require Owner reconciliation.

### Headquarters and communications
- Headquarters room inspector projects profiles, explicit presence, missions, durable tasks and related ledger evidence.
- Authenticated `POST /api/agent/presence` binds actor identity to a verified AGENT session and runtime principal; bearer tokens are not written to the ledger.
- Worker heartbeat and room presence are projected atomically. The room-assignment manifest is intentionally empty, so Headquarters presence readiness remains false until every enabled principal has an explicit floor/room assignment.
- Agent mailbox processing is a separately Owner-started, bounded, round-robin managed service. Construction is dormant; READY lifecycle and protected execution prerequisites are required.
- Mailbox outcomes distinguish attempted, answered, deferred/failed and unexpected errors.
- Task-linked mailbox messages validate participant eligibility and task state, use a reserved canonical correlation ID, and repeat validation inside the insert transaction. Replies revalidate scope and receive only bounded read-only task metadata.

## Verification: exact-head retry

GitHub Actions run `45994385489` was associated with head `987c2392baae9a968239796076dba041c835d0d3`.

- The original `unit-tests` job completed as failure with no step summaries.
- I requested a rerun of the failed job.
- The rerun job `140527066341` again completed as failure with `steps: null`.
- Therefore checkout, Python compile, JSON validation, JavaScript syntax validation and unittest discovery are not evidenced as having run.
- This is not a test assertion failure and is not a passing test result. Root cause of runner/job initialization remains unconfirmed.

The repository contains `scripts/verify_wi.ps1` for a trusted local run on Windows with Python 3.12 and Node 20+. It has not yet been executed in this session. Until an actual local or hosted run produces command output and exit code, the test suite remains UNVERIFIED.

## Remaining acceptance gates — ordered

1. **Run verification on the exact branch head.** Execute `scripts/verify_wi.ps1` on Windows with Python 3.12 and Node 20+, or restore a functioning hosted runner. Record SHA, versions, commands, complete output and exit code. Fix failures; rerun after every code change.
2. **Complete route and adapter authorization inventory.** Enumerate every Mission Control route, agent route, runtime tool and adapter; map actor, session type, clearance, compartment, risk, exact capability, approval requirement, budget and audit event. Test both allowed and denied paths.
3. **Complete Headquarters presence provisioning.** Keep the assignment manifest empty until explicit room assignments are reviewed. Add one assignment per enabled principal; verify exact set equality, version binding and WORKING → IDLE/BLOCKED/OFFLINE transitions.
4. **Verify independent task acceptance remediation.** Implemented: scheduler requires a live signed runtime session; identity/version are derived from the verified principal; principal must be in the task department, hold audit/independent-review skill, and have an independent assessment >=0.8 with sample size >=3. Author self-review and missing session authority are denied. Qualification details are included in the ledger event. RuntimeHost and AgentRuntime inject/use the same SessionAuthority. Tests were added/updated for spoofed IDs, missing sessions, author self-review, unqualified reviewers, successful acceptance and rollback. Remaining: execute tests and finish exhaustive call-graph review.
5. **Exercise managed-service lifecycle under faults.** Verify mailbox/worker/operations start races, model timeouts, database errors, stop during in-flight work, bounded drain, restart refusal and retained process lease after incomplete shutdown.
6. **Reconcile the stacked PR graph and perform semantic review.** PR #24 is based on the PR #14 implementation branch and is 169 commits ahead of its base. Do not treat GitHub's mergeable flag as semantic acceptance. Review overlapping paths and the intended stack before any merge.
7. **Only then prepare an Owner review package.** Keep PR #24 Draft until all required evidence exists. No agent/provider activation or merge is implied by completion of these source changes.


### Authenticated independent task acceptance (2026-11-27)
- Removed unauthenticated scheduler fallback: when no runtime session authority is configured, review/completion fail closed.
- `TaskScheduler.review_submission` and `TaskScheduler.complete` verify signed runtime sessions and derive actor identity/version from the principal.
- Reviewers must be distinct from the task author, belong to the task department, hold `audit` or `independent-review`, and have a latest independent skill assessment with score >= 0.8 and sample size >= 3.
- Reviewer qualification metadata is bound into the transactional ledger event.
- Reviewer qualification must now match the authenticated principal's exact active runtime version; RuntimeHost enforces the same rule when enabling runtime principals. A regression test rejects version-mismatched qualification.
- `AgentRuntime.review` forwards the verified session token; RuntimeHost and AgentRuntime bind the shared SessionAuthority to the scheduler.
- Tests cover missing/forged sessions, self-review, insufficient qualification, positive review/completion and audit rollback.
- Verification is still pending: no passing test result is claimed.
- Latest observed Actions run before this status refresh: `46010279949`, job `140543727394` (`unit-tests`), conclusion `failure`, `steps: null`, `logs_url: null`. A manual rerun of the prior job was accepted but the next run also failed before any step/log was exposed. This does not establish a test assertion failure; the runner never exposed execution details.
- Runtime tests were also migrated to authenticated `OwnerSessionAuthority` capability grants rather than the disabled legacy actor-ID grant API.
- Exact-action budget tests now cover both pre-policy reservation failure and release of a reservation when capability policy denies the action.

### Exact-action approval and tool-budget ordering (2026-11-27)
- `AgentRuntime.execute_tool` now reserves the auxiliary tool budget before `PolicyEngine.authorize` can consume a one-time R3/R4 approval or capability quota.
- A failed reservation prevents policy authorization and adapter invocation; the pending action row is removed.
- Policy denial/exception releases the pre-execution reservation. Once the adapter is invoked, errors are treated as potentially side-effecting and the budget is settled conservatively.
- Added a regression test asserting that an R3 authorization path is not invoked when tool-budget reservation fails.
- This is not a shared transaction across the budget ledger and policy approval; interruption after reservation can leave a RESERVED budget entry for reconciliation. Tests remain unexecuted.

## Non-claims

- No passing CI or local test result is claimed.
- No production readiness is claimed.
- No agent, mailbox supervisor, worker pool, provider, connector or operations loop is activated automatically.
- No financial, custody, production or authority action is delegated.
- No Whetzy repository write or live deployment has occurred.
