# WI KnowledgeRegistry Persistence & Trust-Boundary Audit — Batch 25

**Date:** 2026-11-26  
**Code baseline:** PR #14, `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Inspected source:** `src/wi/training.py`, blob `2dd9977a09c321dd81cdb4ba614e18c5ddad5d16`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Mode:** static source inspection only. No tests, fault injection, runtime or schema migration executed.

## 1. Executive result

The exact KnowledgeRegistry implementation confirms and sharpens the split-transaction finding from Batch 24. It also confirms that KnowledgeRegistry is a low-level persistence primitive, not an authenticated authority boundary.

Three write paths use a projection write followed by a separate EventLedger append:
- knowledge source registration;
- mentorship assignment;
- skill assessment.

The Academy call path authenticates the assessor and verifies runtime evidence before invoking skill assessment, but the registry method itself accepts raw identity strings. Academy assessment and registry skill-assessment records also represent the same learning event in separate commits.

## 2. Source-confirmed findings

### KNOW-01 — skill assessment projection and ledger event are separate writes

**Method:** `KnowledgeRegistry.record_assessment`

The method:
1. validates required string fields, rejects evaluator==learner, bounds score and sample size;
2. inserts a row into `skill_assessments` using one SQLite connection;
3. closes that connection;
4. appends `academy.skill_assessed` through EventLedger in a separate call.

There is no shared transaction spanning the projection row and ledger append. If the append fails, a skill row remains without its ledger event. If the projection is later retried, the primary key on `assessment_id` can reject the duplicate before a missing ledger event is repaired. No explicit idempotent reconciliation method is visible in the inspected class.

### KNOW-02 — raw actor/evaluator IDs are accepted as data

`record_assessment` accepts `evaluator_id` and `actor_id` as caller-provided strings. It rejects self-assessment but does not verify an authenticated runtime session, assessor skill scope, department/compartment authority, or that actor_id equals the verified evaluator.

This is safe only when a trusted façade (currently the inspected AcademyService call path) performs the missing identity, qualification and evidence checks. The registry must not be exposed directly through HTTP, agent tools, plugins or untrusted scripts.

### KNOW-03 — mentorship assignment is also split and trusts caller assertions

**Method:** `KnowledgeRegistry.assign_mentor`

- Accepts learner, mentor, department, actor ID and policy booleans `clearance_compatible` and `mentor_evidence_verified`.
- Checks that the two booleans are true but cannot independently establish their truth.
- Inserts `mentorship_assignments` first and appends `mentorship.assigned` separately.
- The method itself does not verify Owner identity, mentor certificate, department scope, compartment membership or session validity.

AcademyService currently calculates those checks before invoking this primitive. Do not allow arbitrary callers to supply the two booleans as if they were proof.

### KNOW-04 — knowledge source registration/review also trusts raw actor IDs

- `register_source` accepts `actor_id="WI"`, inserts a source row, then appends `knowledge.source_registered` separately.
- `review_source` accepts a raw `reviewer_id`, mutates source status, then appends `knowledge.source_reviewed` separately.
- The source review validates evidence-reference presence and policy flags, but does not authenticate the reviewer or independently resolve evidence refs in this method.
- Registration places sources in QUARANTINE and does not fetch/trust content; this is a useful safe default to preserve.

The source review API must be behind a verified reviewer/Owner façade and preserve quarantine until the required license, terms and security evidence has been independently validated.

## 3. Academy relationship and consistency model

The inspected AcademyService flow authenticates the assessor, checks assessor skill scope and department, rejects self-assessment, and verifies runtime-produced evidence/artifact ACL before recording the assessment. It then commits:
- `academy_assessment_attempts`;
- `academy_enrollment_events`;
- `academy.assessment.recorded` in EventLedger;

and only after that calls `KnowledgeRegistry.record_assessment`.

The two stores are on the canonical WI database according to the existing RuntimeHost construction trace, but same-file placement does not make separate connection/commit sequences atomic.

**Canonical decision:** Academy assessment is the authoritative assessed-learning workflow. KnowledgeRegistry's `skill_assessments` row is a derived skill projection and must be rebuildable from canonical assessment/ledger evidence. Do not count Academy and KnowledgeRegistry rows as two independent assessments.

## 4. Required closure design

Preferred order:

1. Expose a transaction-aware KnowledgeRegistry operation that accepts an existing SQLite connection and uses EventLedger.append_in_transaction, or move the canonical assessment/skill projection writes into a single transaction coordinator.
2. If a single transaction is not practical, introduce a durable outbox written in the Academy transaction. Use stable assessment ID, unique idempotency key, retry state, bounded attempts, dead-letter/repair queue and a reconciliation report.
3. Make the derived skill projection rebuildable from canonical Academy assessment events. Record projection version and source event ID; do not treat an unlinked row as accepted skill evidence.
4. Replace client-provided actor/evaluator identity at trust boundaries with verified principal/capability objects. Primitive APIs can remain internal only if all callers are enumerated and enforced.
5. For mentorship, pass a verified, signed/typed authorization result or perform all checks in the trusted façade immediately before the transaction. Never accept caller JSON booleans as proof of clearance or certificate.
6. Apply equivalent atomicity/recovery to source registration and review; preserve QUARANTINE defaults.
7. Add startup database identity assertions and integrity/rebuild tooling.

## 5. Required fault-injection and authorization tests (not executed)

- Registry row insert succeeds but ledger append raises: transaction rollback or outbox remains pending and is recoverable.
- Academy assessment commits, process dies before registry projection: restart reconciliation creates exactly one projection.
- Registry projection exists, ledger event missing: repair is deterministic and does not duplicate assessment credit.
- Duplicate assessment ID with identical payload is idempotent; same ID with different payload is rejected.
- Actor ID differs from verified principal: reject.
- Invalid, expired, wrong-department or unqualified assessor: reject at façade.
- Caller attempts `clearance_compatible=true` or `mentor_evidence_verified=true` without verified evidence: impossible at public boundary.
- Unauthorized source reviewer cannot approve/restrict/reject; source remains QUARANTINE.
- Ledger/projection consistency checker detects orphan rows and missing projections.
- Rebuild skill projection from canonical Academy evidence yields the same result and no duplicate skill credit.

## 6. Status and non-claims

- This batch inspected the exact KnowledgeRegistry implementation and its previously inspected Academy caller.
- No tests or CI were executed; no failure injection or database migration was run.
- No source code, runtime policy or production config changed.
- No capability is accepted.
- No merge, rebase, deployment, provider activation, external publication, financial action or Whetzy access occurred.

## 7. Next action

Continue caller tracing for KnowledgeRegistry and InstitutionalGraph, including RuntimeHost construction, Mission Control routes, scripts, workers and tests. Then package the P0 graph/coordination/Academy/KnowledgeRegistry corrections behind the existing trusted authorities, preserving the stacked PR dependency chain.


## Supersession notice — Batch 26 (2026-11-26)

The transaction-split findings in this batch are **superseded for current PR #14 head**. Current KnowledgeRegistry source uses `BEGIN IMMEDIATE` and `EventLedger.append_in_transaction` for source registration/review, mentorship, and skill assessment; Academy assessment invokes the transaction-aware skill projection on the same connection. The rollback regression test exists but has not been executed in this audit. Raw actor/evaluator/reviewer parameters remain a caller-boundary concern pending complete call-site inventory. See `WI_AUDIT_RECONCILIATION_AND_EVIDENCE_CORRECTION_BATCH_26.md` for current-head evidence.
