# WI Atomic Mentorship Workflow — Batch 28

**Date:** 2026-11-26  
**Implementation PR:** #14 — `feature/master-continuation-execution-program`  
**Implementation head:** `86fca893d36f2a84c0b6bba717131b3869720fbf`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Mode:** bounded source-code correction and regression-test authoring. GitHub Actions lookup for the final implementation head returned no workflow runs. No local test runner or runtime was available; tests remain unexecuted.

## 1. Scope

Close the multi-store Academy mentorship write gap identified in Batches 24–27. The workflow spans:
- KnowledgeRegistry `mentorship_assignments` projection and `mentorship.assigned` event;
- Academy `academy_mentorship_events` projection and `academy.mentor.assigned` event;
- Career history for both learner and mentor (`career.mentorship.recorded`).

Previously, each service committed independently. A later failure could leave a partial mentorship record.

## 2. Changes in PR #14

### KNOW-MENTOR-01 — transaction-aware KnowledgeRegistry primitive

Added `KnowledgeRegistry.assign_mentor_in_transaction`:
- requires an active caller-owned SQLite transaction;
- verifies that the connection targets the KnowledgeRegistry database;
- validates bounded fields and policy booleans;
- inserts the mentorship assignment;
- appends `mentorship.assigned` using `EventLedger.append_in_transaction`.

The existing standalone `assign_mentor` remains as an atomic wrapper for trusted internal callers.

### CAREER-TX-01 — transaction-aware CareerService writer

Added `CareerService.record_in_transaction`:
- requires an active caller-owned transaction;
- verifies the connection targets the CareerService ledger database;
- applies the same event and payload validation as `record`;
- appends the career event using the caller's transaction.

The normal `CareerService.record` API remains available and retains its separate-transaction behavior for existing callers.

### ACADEMY-MENTOR-01 — one transaction for the complete mentorship write

`AcademyService.assign_mentor` now begins one `BEGIN IMMEDIATE` transaction and performs:
1. KnowledgeRegistry assignment + ledger event;
2. Academy mentorship event row + ledger event;
3. learner career event;
4. mentor career event.

Academy construction verifies that Academy, EventLedger, KnowledgeRegistry and CareerService resolve to the same database file.

The active-mentorship limit checks now run after `BEGIN IMMEDIATE` inside the same transaction. This closes the previous check-then-write race where concurrent requests could both observe spare capacity and exceed the learner/mentor policy limits.

All writes commit together or roll back together.

## 3. Regression tests authored

File: `tests/test_academy.py`

- Success path asserts one KnowledgeRegistry assignment row, one Academy mentorship event row and two Career ledger events.
- Failure-injection path raises after the first Career event has been appended; asserts no KnowledgeRegistry assignment, no Academy mentorship row and no corresponding mentorship/career ledger events survive.
- Existing owner gating, public-compartment restriction, mentor certificate requirement and no-permission-change assertions remain.

File: `tests/test_training.py`

- Existing standalone KnowledgeRegistry mentorship tests continue to exercise the atomic wrapper.

File: `tests/test_career.py`

- Existing career history and validation tests cover the unchanged `record` API; transaction-aware helper is exercised by Academy's new failure/success paths.

## 4. Remaining trust boundaries

Atomicity does not make raw identifiers trustworthy:
- KnowledgeRegistry `assign_mentor` still accepts raw actor IDs and policy booleans; it must remain internal.
- CareerService `record_in_transaction` is an internal primitive and must only be invoked from authenticated façades.
- Academy is the trusted façade for the inspected mentorship route path; full repository-wide worker/script/plugin caller inventory remains pending.
- Mentor/learner compartment policy remains PUBLIC-only in Academy until separately reviewed non-PUBLIC clearance and sanitization are implemented.
- Career events and succession appointments remain descriptive; they do not grant runtime permissions.
- InstitutionalGraph authorization, transactionality and RuntimeHost/UI wiring remain open.
- Owner identity mismatch (`owner` vs canonical FGT) remains open.

## 5. Verification and non-claims

- Static source review: performed for KnowledgeRegistry, CareerService, AcademyService and the relevant tests.
- Regression tests: authored, not executed.
- GitHub Actions lookup for `86fca893d36f2a84c0b6bba717131b3869720fbf`: empty workflow-run list.
- Local tests, full suite, CI, coverage, concurrency stress, database fault injection and runtime reproduction: not verified.
- No capability accepted; no merge, rebase, deployment, provider activation, external publication, financial action or Whetzy repository access occurred.

## 6. Next bounded work

1. Establish reproducible pinned-checkout test execution for PR #14, including `test_training`, `test_career`, `test_coordination`, `test_academy`, then full suite.
2. Resolve FGT identity preflight/defaults with a migration-safe plan; do not rewrite historical ledger actor IDs silently.
3. Harden InstitutionalGraph behind a principal-aware façade, compartment filtering and shared projection/ledger transaction coordinator.
4. Complete all service callers and route/tool ACL inventory before exposing new Mission Control capabilities.
