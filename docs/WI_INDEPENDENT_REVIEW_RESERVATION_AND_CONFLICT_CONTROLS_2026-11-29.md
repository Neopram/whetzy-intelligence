# WI Independent Review Reservation & Conflict Controls — Design Record

Date: 2026-11-29  
Work item: WI-OS-05 / WI-OS-06, P1  
Canonical owner: existing TaskScheduler + existing task_submissions + existing SessionAuthority + existing KnowledgeRegistry  
Status: design specification; no review-reservation schema/code is added by this record.

## 1. Current implementation

At PR27 source:
- TaskScheduler persists submissions in task_submissions keyed by (task_id, attempt_count).
- Submission is created atomically with AWAITING_REVIEW task status, task.submitted_for_review event and optional runtime_runs record.
- review_submission runs in BEGIN IMMEDIATE transaction.
- Reviewer identity is resolved from a signed, live SessionAuthority token. Caller-supplied reviewer labels cannot override the authenticated principal.
- The reviewer must not be the task author, must have access to the task department, must have audit or independent-review grant, and must have fresh canonical Academy evidence for that skill/runtime version.
- KnowledgeRegistry is required to share the same SQLite database and evidence is read within the active review transaction.
- Reviewer assessment evaluator must be independent of that reviewer.

This is strong qualification enforcement at decision time, but no named reviewer is reserved when the submission enters review.

## 2. Gaps

1. No reviewer identity/version reservation exists against a specific task submission.
2. There is no active-review workload/capacity accounting, so assignments can concentrate on a single qualified auditor.
3. No deterministic reservation expiry and reassignment lifecycle exists.
4. A reviewer can be qualified at assignment and stale/revoked at decision time; final revalidation exists, but an assignment state must be released/reconciled.
5. The current model proves the reviewer is not the author and their qualification evaluator is not themselves. It does not prove organizational independence, absence of shared incentives, prior collaboration, familial/business relationships or other conflicts of interest.
6. Existing AgentPrincipal contains ID, runtime_version, departments, skills, clearance and compartments; it does not carry an authoritative conflict group or affiliation declaration.
7. No source was found in the repository for a canonical conflict-of-interest graph. Do not infer independence from names, personality, department label or department separation.

## 3. Target invariants

- One current review reservation per (task_id, attempt_count).
- The assignment is bound to the exact artifact hash, task submission attempt, reviewer principal and runtime generation.
- The reservation never grants review authority; the reviewer must still present a valid current SessionAuthority token.
- The reviewer must be different from the author and from disallowed evaluators/conflicted parties under the policy available at the time.
- The reviewer must have task-department access, sufficient clearance/compartment, the correct reviewer skill grant and fresh independent evidence.
- The same database transaction binds reservation, current evidence, task submission status and ledger event.
- A task cannot be accepted by an unassigned reviewer if a reservation exists.
- Assignment expiration, reviewer revocation, runtime generation change or evidence staleness prevents review and triggers release/reconciliation/reassignment.
- Reassignment is a new auditable decision, not a silent edit.
- The author cannot choose their reviewer, change their own reservation or approve the review.
- No review can be approved by a model-generated confidence score alone.

## 4. Evolutionary schema strategy

Extend existing task_submissions additively; do not create a second submission/review store.

Candidate nullable metadata columns (exact names to be finalized against full schema and consumer inventory):
- reviewer_agent_id
- reviewer_runtime_version
- reviewer_assessment_id
- reviewer_skill_id
- review_reservation_id
- review_reserved_at
- review_expires_at
- review_assignment_digest

Existing submissions remain valid with NULL reservation metadata. SQL inserts must use explicit column names before adding columns; the current positional INSERT INTO task_submissions VALUES (...) writer would otherwise break when columns are added.

Do not add this migration until all readers/writers/exports/tests and schema verification scripts have been inventoried. Migration must preserve existing rows, be idempotent, include rollback/forward-recovery and validate on a copy of the exact PR25/27 database schema.

## 5. Candidate selection

Selection must run only when a runtime submission is stored and use a server-owned, allowlisted snapshot of enabled runtime principals. Do not accept candidate IDs supplied by an author or task payload.

Filter in deterministic order:
1. Principal enabled in current runtime generation.
2. Not the task author.
3. Has task department access.
4. Clearance and compartments authorize the task's compartment/risk/data class.
5. Has audit or independent-review grant.
6. Has a current independent Academy assessment for exact runtime generation and accepted rubric/sample thresholds.
7. Assessment evaluator is not the reviewer, and (where policy requires) not the author.
8. Not excluded by an authoritative, scoped conflict declaration.
9. Has available review capacity after counting unexpired reservations and active review workload.

Rank eligible candidates by lowest bounded active-review load, then strongest current evidence (without letting a tiny sample dominate), then stable identity as a final tie-break. Never choose by personality, title, alphabetical position alone or merit points.

No eligible reviewer → WAITING_FOR_REVIEWER / BLOCKED_REVIEW_ASSIGNMENT with reason code; do not silently let the author self-review or auto-accept. Whether this should hold the whole task in AWAITING_REVIEW or a separate review state is to be chosen after UI and lifecycle inventory.

## 6. Conflict-of-interest model — unresolved dependency

A true organizational conflict check needs an authoritative source. Candidate future model:
- FGT-governed, versioned conflict declarations with subject identities, relationship type, scope (mission/task/business/compartment), effective date, expiry and provenance.
- Explicit exclusions override a ranking, not vice versa.
- Missing conflict declaration means "not assessed", not "no conflict".
- Sensitive relationship evidence is restricted to authorized governance/Owner.
- Agents cannot create, erase or modify their own conflict declarations.
- Conflict disputes escalate to FGT or an independent governance role.
- Cross-department status is not a substitute for an affiliation/relationship check.

Do not claim full independence until the conflict source and policy have been implemented and verified. Until then label outcome "identity-and-qualification-independent review" rather than "full conflict-cleared review".

## 7. Reservation lifecycle

PROPOSED → RESERVED → REVIEW_IN_PROGRESS → ACCEPTED / REJECTED.

Alternative terminal/recovery states:
- EXPIRED
- REVOKED
- QUALIFICATION_STALE
- CONFLICT_BLOCKED
- RELEASED
- REASSIGNMENT_REQUIRED
- REVIEW_OUTCOME_UNKNOWN

State transitions must be monotonic and evented. A failed review attempt must not auto-free the slot if the outcome is uncertain; if no decision transaction committed, a valid retry with same review idempotency/digest can be permitted after revalidation.

Reservation expiry is not a review rejection. It requires deterministic revalidation and re-assignment. Reviewer revocation or skill invalidation blocks acceptance until a replacement is reserved.

## 8. Required tests

- schema migration preserves pre-existing submissions, including legacy rows;
- same task/attempt cannot acquire two live reservations;
- author cannot reserve/self-review;
- disabled principal, wrong version, wrong department, insufficient clearance/compartment, stale evidence and unqualified audit skill cannot reserve;
- assignment uses only configured, enabled principals;
- capacity ceiling prevents over-reservation; concurrent submitters do not exceed it;
- current reviewer session must match the reserved reviewer/version;
- different authenticated reviewer cannot take an existing reservation;
- expired, revoked or stale reviewer cannot accept;
- expired assignment can be reassigned with an immutable audit trail;
- evaluator/author/declared conflict exclusion is enforced;
- unknown/no conflict declaration is represented as NOT_ASSESSED, never "cleared";
- rejected review returns task to retry only under existing max_attempts rules;
- ledger append failure rolls back the reservation and task state;
- concurrent assignment/review and process restart preserve one valid reservation.

## 9. Rollback and migration

- Only additive nullable columns, no table replacement.
- Preserve old submissions and old review APIs during a compatibility window.
- New submission writer switches to explicit column list in same migration.
- Feature-flag assignment for UI rollout; legacy submissions remain reviewable through current verified live-session checks until reservation policy is enabled.
- Rollback disables new assignment, retains new columns/events as inert historical evidence and continues existing review semantics.
- Do not delete reservation events or old submissions.

## 10. Decision

Implement named reviewer reservation only after the conflict declaration source is specified and consumers are inventoried. In the interim, current live-token + current Academy evidence checks remain mandatory. Never upgrade the status to "full independent review" until both reservation and conflict controls pass.


## 11. Implemented interim clearance enforcement — 2026-11-29

Before a named reviewer reservation exists, WI now enforces task-scoped clearance on the existing authenticated review path:
- The scheduler loads the task's authoritative persisted payload scope inside the active `BEGIN IMMEDIATE` transaction.
- Both `review_submission` and final `complete` route through `_resolve_independent_reviewer`, which calls the canonical C0–C5 `authorize_clearance` policy against the task compartment, risk and data class.
- Missing/malformed scope, missing principal clearance fields, insufficient level or missing compartment grant fails closed before changing submission/task state.
- The review qualification event carries required/effective clearance and the evaluated task scope as audit metadata.
- Regression test `test_reviewer_without_task_compartment_is_denied_before_acceptance` confirms denial leaves the submission PENDING, task AWAITING_REVIEW and ledger chain valid.

This is an implemented identity-and-clearance safeguard, **not** a reviewer reservation, conflict-of-interest decision or independent-review lifecycle completion. The organizational conflict source, reviewer preassignment/capacity/expiry/reassignment, and restart/concurrency tests remain open. The new regression is authored, not executed on the current exact SHA.


### Regression expansion — final acceptance surface

A second authored regression, `test_final_acceptance_rejects_evaluator_without_task_compartment`, exercises `TaskScheduler.complete` directly. It confirms an authenticated evaluator lacking the task compartment cannot transition RUNNING to COMPLETED, the original task lease remains intact, no `task.accepted` event is appended, and the ledger chain remains valid. The shared resolver is therefore covered at both submission review and terminal acceptance; these tests still require exact-SHA execution.


## 12. Qualification evaluator independence — implemented interim guard, 2026-11-29

The reviewer qualification path now also excludes an Academy assessment if its evaluator is the author of the task currently under review. KnowledgeRegistry already rejects learner self-certification; the scheduler adds the task-specific conflict rule before accepting a skill assessment as reviewer qualification.

- For each eligible audit/independent-review skill, the latest current assessment is considered only when its evaluator differs from the reviewer (canonical registry invariant) and the task author.
- If every current review-skill assessment was evaluated by the author, reviewer resolution fails closed before task/submission mutation.
- Added regression `test_task_author_cannot_certify_the_reviewer_for_the_same_task`: the author is set as evaluator for the reviewer's current skill evidence, then acceptance is denied; the submission remains PENDING and task remains AWAITING_REVIEW.
- This is a task-specific qualification independence guard. It does not replace organizational conflict declarations, named reviewer reservations, or full independence review.

The regression is authored and has not been executed on the current exact SHA.


## 13. Clearance migration of scheduler test principals — 2026-11-29

The new production reviewer resolver requires explicit clearance/compartment attributes. Existing test-only SessionAuthority doubles were updated to model explicit grants instead of relying on absent fields; negative fixtures remain explicitly compartment-less. The positive review regression now also asserts the exact clearance decision is persisted in reviewer qualification audit metadata (`required_clearance`, `effective_clearance`, compartment, risk and data class).

This is test-contract alignment and audit-coverage improvement, not a relaxation of production checks. The new and updated tests remain authored, not executed.


## 14. Author identity binding for reviewer conflict checks — 2026-11-29

The reviewer resolver now receives an explicit verified task-author identity rather than relying exclusively on the task queue's current assignment:
- For `review_submission`, the scheduler reads the current PENDING `task_submissions.agent_id` inside the same `BEGIN IMMEDIATE` transaction before resolving the reviewer. That persisted submission author is used for self-review and Academy-evaluator conflict exclusions.
- For final `complete`, the verified task lease owner (`agent_id`) is passed as the task author.
- The reviewer and the reviewer-qualification evaluator must each be distinct from the artifact author. This remains separate from organization-wide conflict-of-interest assessment.
- The regression now simulates `task_queue.assigned_agent_id` changing after submission while the persisted submission author remains `agent-a`; an assessment by that original author must still be rejected.

This closes a queue-assignment-vs-artifact-authorship ambiguity on the existing review path. The regression remains authored, not executed.


## 15. Queue reassignment cannot rewrite artifact authorship — 2026-11-29

The artifact-author rule is now regression-tested across a simulated task-queue reassignment:
- A task is submitted by `agent-a`, then its `task_queue.assigned_agent_id` is changed to `agent-b`.
- The persisted submission author remains `task_submissions.agent_id=agent-a`.
- `review_submission` loads that PENDING submission row inside the transaction and supplies its author identity to the shared resolver.
- `agent-a` is denied as reviewer despite the reassignment; a reviewer whose qualification was evaluated by `agent-a` is also denied.
- `complete` binds reviewer independence to the verified task lease owner.

This ensures a later mutable assignment does not rewrite who produced the artifact. The test is authored, not executed.


## 16. Final-acceptance qualification conflict regression — 2026-11-29

The same task-author/evaluator exclusion is now explicitly exercised on the terminal acceptance path:
- The worker claims a task and owns its lease.
- The task author is set as evaluator for the reviewer's current Academy audit evidence.
- `TaskScheduler.complete` must reject the evaluator before writing `task.accepted`.
- The task remains RUNNING, and the original lease owner/token remain intact.

Regression: `test_task_author_cannot_certify_final_acceptance_evaluator`. It is authored and not yet executed.
