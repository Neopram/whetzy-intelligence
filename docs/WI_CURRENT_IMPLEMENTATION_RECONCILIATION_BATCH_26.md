# WI Audit Delta — Current Implementation Reconciliation — Batch 26

**Date:** 2026-11-26  
**Implementation PR:** #14, branch `feature/master-continuation-execution-program`  
**Implementation head reviewed:** `4668d7ae83bdd13e010b86d60549960da0a9be38`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Mode:** source and test inspection only. Tests have been added to the implementation branch but have NOT been executed.

## 1. Why this delta exists

Batches 24 and 25 accurately described the code at their earlier pinned source baseline (`04554478208b1ef76ea1ebb338fae092082c4ae6`). PR #14 has since advanced. This batch reconciles those historical findings against the current implementation head and prevents resolved-in-code items from being mistaken for still-current defects.

The earlier reports remain historical evidence of the state they inspected. This batch is the current status record for the inspected paths.

## 2. Findings now corrected in PR #14 (not yet test-accepted)

### FIXED-IN-CODE: Academy assessment and KnowledgeRegistry skill projection

Current `AcademyService.record_assessment`:
- opens `BEGIN IMMEDIATE`;
- writes Academy assessment and enrollment event;
- appends the Academy ledger event using the same connection;
- calls `KnowledgeRegistry.record_assessment_in_transaction` using that same connection;
- commits the unit together.

The Academy constructor checks that Academy and KnowledgeRegistry share one database. The KnowledgeRegistry transaction-aware method checks that the caller owns an active transaction and that the connection targets its configured database.

Regression evidence authored in the branch:
- `tests/test_academy.py::test_assessment_and_skill_projection_rollback_as_one_transaction` injects failure after the skill projection and asserts rollback.
- `tests/test_training.py` contains source-registration and source-review ledger-failure rollback tests.
- `tests/test_academy.py::test_mentorship_and_career_events_rollback_as_one_transaction` injects failure into the career event within the mentorship unit.

### FIXED-IN-CODE: KnowledgeRegistry split writes

Current `src/wi/training.py` now:
- checks KnowledgeRegistry and EventLedger database identity;
- uses `BEGIN IMMEDIATE` and `append_in_transaction` for source registration and review;
- provides transaction-aware mentorship and skill-assessment methods;
- verifies that caller-owned transactions are active and use the same database;
- retains convenience wrappers that open a transaction for standalone calls.

This closes the split projection/ledger windows identified in Batch 25 for the inspected source registration, review, mentorship and skill-assessment methods. It is not test-accepted until the added tests run successfully on the pinned head and the relevant CI suite passes.

### FIXED-IN-CODE: Coordination thread participant ACL

Current `CoordinationFabric.thread` no longer treats shared-compartment reachability as sufficient permission to read an entire conversation. It filters thread messages to direct participation by the authenticated principal. The implementation branch adds `tests/test_coordination.py::test_thread_reads_require_direct_participation`.

Message send/acknowledgement paths also use transaction-aware ledger appends. This resolves the specific broad-thread-read finding from Batch 24 in the inspected branch. Delegated observer access is not implemented by this fix; if required later, it needs a separate explicit, auditable delegation policy.

### FIXED-IN-CODE: Canonical Founder identity default

The earlier audit found inconsistent defaults: bearer Owner authentication and several Mission Control service constructions defaulted to `owner`, while OwnerSessionAuthority used `FGT`.

Changes now present on PR #14:
- `configured_owner_id()` in `src/wi/owner_auth.py` is the shared source of the Owner identity; default is `FGT`, and blank values are rejected.
- `verify_owner_token` uses that helper.
- Mission Control resolves the identity once at startup and passes the same value to OperationsStore, ResearchIntelligence, OwnerSessionAuthority, CoordinationFabric and LearningMemory; it also exposes the resolved identity on the host object for internal consistency.
- `CoordinationFabric` standalone default is now `FGT`.
- `docs/OWNER_ACTIVATION_RUNBOOK.md` now uses `FGT`.
- Explicit `WI_OWNER_ID` overrides remain supported for controlled compatibility/migration; a new installation should use FGT.

Regression tests authored:
- `tests/test_owner_auth.py::test_founder_identity_defaults_to_fgt_and_is_shared_by_bearer_auth`
- `tests/test_coordination.py::test_default_owner_identity_is_fgt`

**Migration constraint:** no historical ledger actor IDs, persisted records or database rows were rewritten. A legacy installation that intentionally used `owner` must review the override and historical references before changing its environment. This source change only aligns the default for new/standard activation.

## 3. Still open after reconciliation

### OPEN — InstitutionalGraph is not yet a safe external/API surface

The inspected `src/wi/institutional.py` primitive still:
- accepts caller-supplied actor IDs for graph mutations;
- has graph traversal methods without a verified principal or compartment policy;
- writes graph projection and ledger records in separate operations;
- lacks the same-database construction assertion used by the newer Academy/KnowledgeRegistry path.

No construction or route call path was found in the inspected `RuntimeHost` and `Mission Control` source files. Therefore this batch does NOT claim an active HTTP exposure. Classify it as a **pre-integration P0 blocker / current internal primitive risk**, not a confirmed remotely reachable vulnerability. Do not wire it into Institute Observatory, social graph or agent tools until a trusted façade, compartment filtering, atomicity and tests exist.

### OPEN — Career, Merit and Succession primitives

The inspected primitives still accept identity/evaluator/Owner identifiers as data. Academy provides authenticated call paths for selected operations, but the complete caller inventory across routes, jobs, scripts, tests and plugins remains incomplete. Succession writes and associated ledger events also require a dedicated transactionality review. Keep these primitives internal; do not expose them directly to Mission Control or agents.

### LOW-RISK / CLASSIFICATION REQUIRED — coordination summary

The local `/api/coordination/summary` projection returns aggregate counts/status metadata rather than message bodies. It is not equivalent to the private thread endpoint. Retain it only as a deliberately allowlisted local diagnostic projection with no message content, participant secrets, raw payloads or error strings. Decide whether Owner authentication is required before remote access or multi-user exposure; loopback binding alone is not authentication.

## 4. Verification matrix

| Item | Current code state | Tests authored | Tests executed | Acceptance |
|---|---|---|---|---|
| Academy + skill projection atomicity | Implemented in PR #14 | Yes | No | Pending |
| KnowledgeRegistry registration/review atomicity | Implemented in PR #14 | Yes | No | Pending |
| Mentorship + career event atomicity | Implemented in PR #14 | Yes | No | Pending |
| Coordination participant-only thread reads | Implemented in PR #14 | Yes | No | Pending |
| Founder identity default FGT | Implemented in PR #14 | Yes | No | Pending |
| InstitutionalGraph authorization + atomicity | Open | Required | No | Not accepted |
| Career/Merit/Succession full caller inventory | Partial | Required | No | Not accepted |
| Coordination summary exposure policy | Classification pending | Required | No | Not accepted |

## 5. Next implementation sequence

1. Complete caller inventory for InstitutionalGraph, CareerService, MeritEngine and SuccessionRegistry across all source modules, routes, background jobs, scripts and tests.
2. Review SuccessionRegistry projection/ledger transaction boundaries and Academy call sequence; specify an atomic transaction or outbox before modifying it.
3. Build the graph trusted façade and ACL/transaction tests before any route or UI integration.
4. Reconcile all new identity changes with startup configuration, local runbooks and existing persisted actor IDs. Keep explicit legacy overrides until the migration is reviewed.
5. Only after the implementation packages are complete, execute the targeted tests and CI on the exact PR head, record results, then update capability acceptance. No PASS/ACCEPTED status is inferred from code inspection.

## 6. Non-claims

- No tests or CI were executed in this batch.
- Added tests are authored evidence, not passing test evidence.
- No capability is accepted by this document.
- No merge, rebase, force-push, deployment, provider activation, external publication or financial action occurred.
- Whetzy repository, code, data and credentials were not accessed or changed.
