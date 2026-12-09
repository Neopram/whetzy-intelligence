# WI Audit Reconciliation & Evidence Correction — Batch 26

**Date:** 2026-11-26  
**Implementation PR current head:** `86fca893d36f2a84c0b6bba717131b3869720fbf` (PR #14)  
**Inspected implementation branch:** `feature/master-continuation-execution-program`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Purpose:** correct earlier static-audit statements that no longer match the current implementation branch. This batch supersedes conflicting statements in Batches 24 and 25.

## 1. Why this correction is necessary

PR #14 advanced beyond the earlier source baseline recorded in Batches 24 and 25. Re-fetching the current PR head exposed code and tests that had already closed several of the reported gaps. The previous reports were not sufficiently reconciled to the latest implementation head before being presented as current findings.

The following corrections are mandatory when reading the earlier batches:
- Coordination thread participant ACL is already implemented and covered by tests.
- Academy assessment and KnowledgeRegistry skill projection are already written in one caller-owned SQLite transaction, with a fault-injection rollback test.
- KnowledgeRegistry source registration/review, mentorship assignment and skill-assessment paths now have transaction-aware implementations; the earlier projection-then-ledger defect statements are stale.
- The InstitutionalGraph authorization/atomicity issue remains source-confirmed, but the graph is not constructed by RuntimeHost or exposed by the inspected Mission Control route surface. It is a dormant/unwired primitive in this code path, not evidence of an exposed graph endpoint.

This document is the current evidence reconciliation. Do not continue treating superseded statements as live P0 findings.

## 2. Current-head evidence and disposition

### WI-GRAPH-01 — still open, but currently unwired

**Sources at PR #14 current head:** `src/wi/institutional.py`; `src/wi/runtime_host.py`; `src/wi/mission_control.py`; `tests/test_institutional.py`.

Confirmed:
- `InstitutionalGraph.add_node` and `add_edge` accept caller-supplied `actor_id` strings.
- Their SQLite projection writes and EventLedger appends are separate operations, not one transaction.
- `neighbors(node_id, relation=None)` has no principal, role or compartment filter and returns all matching edges.
- `tests/test_institutional.py` tests provenance, endpoint existence and confidence, but does not test authentication or compartment isolation.
- The inspected RuntimeHost constructs KnowledgeRegistry, CareerService, MeritEngine, SuccessionRegistry and AcademyService, but does not construct InstitutionalGraph.
- The inspected Mission Control route handler has no graph endpoint or graph projection route.

Disposition:
- Keep this as a latent P1 architecture/security defect, escalating to P0 before any exposure or ingestion of compartment-sensitive graph data.
- Do not claim a presently reachable HTTP vulnerability from this primitive alone.
- Before wiring it into Institute Observatory, create a trusted façade, principal-derived actor identity, compartment-filtered traversal, atomic projection+ledger writes, and positive/negative ACL tests.
- Until then, keep it dormant and do not render graph data through Mission Control.

### WI-COORD-01 — CLOSED IN CURRENT SOURCE for thread participation ACL

**Sources:** `src/wi/coordination.py`; `tests/test_coordination.py`; `src/wi/mission_control.py`.

Current code explicitly states that compartment reachability permits sending, not reading another agent's conversation. `thread` filters by correlation ID and requires the authenticated principal to be a sender or recipient of at least one message in the thread.

Tests explicitly verify:
- sender can read its thread;
- a same-compartment nonparticipant receives an empty result;
- a different nonparticipant receives an empty result;
- participant-only self-thread is not visible to the same-compartment observer.

Disposition:
- Remove the earlier Batch 24 claim that thread reads were broadly authorized by compartment.
- Mark this specific ACL defect CLOSED IN CURRENT SOURCE, pending test execution and CI.
- Do not mark the entire CoordinationFabric production-accepted: the tests have not been executed in this audit.
- Separate residual issue: the constructor default is `owner_id="owner"`, while the RuntimeHost owner default is FGT and Mission Control constructs a separate CoordinationFabric with `WI_OWNER_ID` defaulting to `owner`. Reconcile all construction sites and startup identity preflight. This is a P1 configuration consistency item, not the former thread ACL defect.

### WI-ACADEMY-01 — CLOSED IN CURRENT SOURCE for assessment transaction atomicity

**Sources:** `src/wi/academy.py`; `src/wi/training.py`; `tests/test_academy.py`.

Current `AcademyService.record_assessment` opens a write transaction, inserts the Academy assessment and enrollment event, appends the Academy ledger event with `append_in_transaction`, then calls `KnowledgeRegistry.record_assessment_in_transaction` using the same connection. The transaction commits only after the method exits successfully.

The KnowledgeRegistry transaction-aware method:
- requires an active caller-owned transaction;
- checks that the connection database path matches its configured database;
- inserts the skill projection;
- appends the skill assessment ledger event through `append_in_transaction`.

The test `test_assessment_and_skill_projection_rollback_as_one_transaction` injects a failure after the skill projection and asserts that Academy rows, skill rows and both ledger events are all rolled back.

Disposition:
- Remove the earlier Batch 24/25 claim that Academy assessment and skill projection are split across commits.
- Mark this specific consistency defect CLOSED IN CURRENT SOURCE, pending test execution and CI.
- Preserve the existing fault-injection regression test and add it to the final W1/W4 acceptance run.
- Other Academy writes and other service interactions still require independent transaction review; do not generalize this closure to all Academy operations.

### KNOW-01 — transaction split claims superseded

**Source:** `src/wi/training.py`.

Current implementation uses:
- `register_source`: BEGIN IMMEDIATE + row insert + `append_in_transaction`;
- `review_source`: BEGIN IMMEDIATE + status update + `append_in_transaction`;
- `assign_mentor_in_transaction`: caller-owned transaction, DB identity check, projection insert + ledger append in transaction;
- `record_assessment_in_transaction`: caller-owned transaction, DB identity check, skill projection insert + ledger append in transaction;
- standalone `assign_mentor` and `record_assessment` wrappers open their own BEGIN IMMEDIATE transaction.

Disposition:
- The earlier Batch 25 statements that these operations perform separate projection and ledger commits are stale and superseded.
- Transaction atomicity is implemented in the inspected methods. Tests must still be executed on the pinned head.
- Residual trust-boundary issue remains: primitive methods accept actor/reviewer/evaluator IDs and policy booleans as parameters. This is acceptable only behind trusted callers; verify every call site and prevent direct exposure to untrusted routes, tools or plugins.
- Registration's QUARANTINE default remains a positive control to preserve.

### WI-SERVICE-01 — trusted façade is present for Academy call paths

**Sources:** `src/wi/academy.py`; `src/wi/mission_control.py`.

Current Academy façade authenticates agent/Owner tokens before career, merit and succession operations:
- merit assessment requires qualified independent assessor scope, department membership and verified evidence;
- succession readiness assessment authenticates assessor, checks qualification and department, verifies candidate principal and evidence;
- successor appointment requires an Owner session and passes the verified owner ID into the primitive;
- promotion review uses Owner session before recording CareerService state change.

Mission Control routes the reviewed agent Academy actions through the AcademyService, not direct primitive calls.

Disposition:
- The earlier blanket statement that these services lacked an authenticated façade is too broad.
- Keep caller inventory as a remaining audit task, especially for direct use outside AcademyService.
- Audit primitive exposure in all route handlers, worker/tool registration and scheduled jobs before declaring the boundary closed.

## 3. Corrected severity and status

| Finding | Current disposition | Severity now |
|---|---|---|
| InstitutionalGraph actor identity, no ACL, split writes | Open, but not wired/exposed in inspected runtime | P1 latent; P0 before exposure |
| CoordinationFabric thread ACL | Closed in current source; test exists, not executed | No open defect for this control |
| Academy assessment + skill projection atomicity | Closed in current source; rollback test exists, not executed | No open defect for this control |
| KnowledgeRegistry transaction atomicity | Closed in inspected methods; tests not executed | No open defect for transaction split |
| Raw actor/evaluator/reviewer parameters in primitives | Requires full caller inventory | P1; P0 if exposed to untrusted caller |
| Coordination owner identity defaults | Reconcile construction sites | P1 configuration consistency |

## 4. Verification boundary

This batch is a static source reconciliation against PR #14 head SHA `86fca893d36f2a84c0b6bba717131b3869720fbf`. It does not claim that:
- any test has been executed;
- CI is green;
- all call sites have been inventoried;
- graph data is currently exposed;
- the app is production-ready;
- any capability has been accepted.

No application source was changed. No merge, rebase, deployment, provider activation, financial action or Whetzy access occurred.

## 5. Immediate next action

1. Reconcile all audit findings against current PR #14 head, not a stale commit or branch summary.
2. Build an exact caller matrix for InstitutionalGraph, KnowledgeRegistry, CoordinationFabric, CareerService, MeritEngine and SuccessionRegistry.
3. Identify the graph's intended data sources and compartments before wiring any UI.
4. Execute the existing focused regression tests in a controlled environment when test execution is available; record exact command, commit SHA, exit status and logs.
5. Only after reconciliation, create source-fix packages for still-open findings. Preserve existing fixes and tests; do not regress closed controls.


## Supersession notice — AXIOM-113 current-head reconciliation (2026-12-09)

The WI-GRAPH-01 statements in this Batch 26 record are stale against current source snapshot `532429dd678cfc03909de2957194901d275d7dcb`. InstitutionalGraph is no longer a split-write implementation: `add_node` and `add_edge` use `append_in_transaction` on their domain connection, and the constructor enforces EventLedger database identity. The current code also contains `InstitutionalGraphOwnerAccess` with FGT session verification and compartment-filtered neighbor reads. Existing tests cover rollback, DB mismatch, owner-session binding/revocation and cross-compartment filtering; all remain NOT_RUN.

RuntimeHost now constructs the graph and trusted access façade when the canonical Owner authority is available. Mission Control validates the exact database and OwnerSessionAuthority before attaching the façade to its server object. The current `mission_control.py` module contains no graph HTTP route. This is an attached internal capability, not evidence of a public or routable graph endpoint. The raw primitive remains unsafe to expose directly because it accepts caller-supplied actor IDs and supports unscoped internal neighbor reads. Preserve the trusted façade and do not add graph routes/tools without a separate authorization and data-source review. See AXIOM-113.
