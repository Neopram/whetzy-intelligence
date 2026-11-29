# WI Knowledge Source Transaction Integrity — Batch 27

**Date:** 2026-11-26  
**Implementation PR:** #14 — `feature/master-continuation-execution-program`  
**Implementation head:** `c31ec8ce5cd6b2d18d6f76c89c7cd396dad7adc2`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Mode:** bounded source-code correction and regression-test authoring. GitHub Actions lookup for the final implementation head returned no workflow runs. No local test runner or runtime was available; tests remain unexecuted.

## 1. Changes in PR #14

### KNOW-SOURCE-01 — source registration and ledger event are atomic

`KnowledgeRegistry.register_source` now:
- opens a SQLite connection with a bounded timeout;
- starts `BEGIN IMMEDIATE`;
- inserts the source in QUARANTINE;
- appends `knowledge.source_registered` through `EventLedger.append_in_transaction` using the same connection;
- commits both or rolls both back.

A ledger failure can no longer leave a registered source row without its audit event.

### KNOW-SOURCE-02 — source review status and ledger event are atomic

`KnowledgeRegistry.review_source` now:
- starts `BEGIN IMMEDIATE`;
- reads the source and validates the requested review transition;
- updates review status/flags;
- appends `knowledge.source_reviewed` through the same transaction;
- commits both or rolls both back.

A ledger failure no longer leaves a source marked APPROVED/RESTRICTED/REJECTED without its corresponding audit event.

### KNOW-DB-01 — registry and ledger must share one database

KnowledgeRegistry now validates at construction that its database path and EventLedger database path resolve to the same file. This is required because the registry uses the caller's SQLite connection for atomic domain + ledger writes.

The transaction-aware skill-assessment helper from Batch 26 also requires an active caller-owned transaction and checks that the connection targets the registry database.

## 2. Regression tests authored

File: `tests/test_training.py`

- Registry/ledger database mismatch is rejected.
- Registration failure injected at ledger append leaves no source row.
- Review failure injected at ledger append leaves the source in QUARANTINE and emits no review event.
- Existing quarantine, license/terms/security review and URL validation tests remain present.

No test execution is claimed.

## 3. Boundaries still open

- `KnowledgeRegistry.assign_mentor` remains a multi-step workflow with Academy and Career writes in separate transactions. A proper outbox/saga or shared transaction coordinator is still required.
- `register_source` and `review_source` still accept caller-provided actor/reviewer IDs. The transaction fix provides consistency, not authentication. They must remain internal until an authenticated reviewer façade and complete caller inventory are established.
- The standalone primitive remains intentionally not exposed as a network route in the inspected Mission Control paths.
- InstitutionalGraph authorization, graph atomicity and RuntimeHost wiring remain open.
- Coordination participant-only thread reads are implemented in Batch 26; explicit audited Owner oversight/delegation remains unimplemented.
- FGT-vs-`owner` startup identity mismatch remains open.

## 4. Verification and non-claims

- Static source review: performed for KnowledgeRegistry and its tests.
- Regression tests: authored, not executed.
- GitHub Actions lookup for `c31ec8ce5cd6b2d18d6f76c89c7cd396dad7adc2`: empty workflow-run list.
- No local tests, CI, migration, runtime, fault injection or security scan was executed.
- No capability accepted; no merge, rebase, deployment, provider activation, external publication, financial action or Whetzy repository access occurred.

## 5. Next bounded work

1. Design and implement one atomic Academy mentorship coordinator spanning KnowledgeRegistry assignment, Academy mentorship event and CareerService events; include retry/idempotency and fault injection.
2. Complete primitive caller inventory and keep KnowledgeRegistry source review internal until authenticated reviewer façade exists.
3. Resolve Owner identity defaults with migration-safe preflight.
4. Harden InstitutionalGraph behind a principal-aware façade and shared transaction coordinator before adding any UI/API route.
