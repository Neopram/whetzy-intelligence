# JARVIS Mission Lifecycle Read Projection

**Status:** additive implementation candidate on an isolated child branch of PR #58.  
**Base:** `feat/jarvis-owner-mission-workbench-2026-11-30@b0ffd632795f418564c671a7426574fbb2d66220` (live PR #58 head at rebase).  
**Verification:** tests authored; NOT EXECUTED.  
**Authority:** FGT-only saved-plan read route; no state mutation.

## 1. Why this exists

The JARVIS workbench can persist a digest-bound plan and, after explicit FGT approval, atomically insert its tasks into the canonical queue. The scheduler subsequently changes task states through lease claims, submissions, independent reviews, acceptance, failure, cancellation and reconciliation.

The existing `MissionStore.transition()` state machine is not called by those scheduler transitions. Therefore a parent mission can remain `QUEUED` while its child tasks are already running, awaiting review, accepted or blocked.

This change does **not** silently repair or conceal that condition. It makes the discrepancy visible.

## 2. Read-only projection

The FGT saved-plan detail response adds a `lifecycle` object for dispatched plans. It is computed from the same SQLite read transaction that verifies the plan and dispatch evidence.

The projection:

- Requires the current task queue's task IDs to match the approved plan manifest exactly.
- Rejects duplicate, missing, unexpected or unsupported task rows.
- Reports the observed queue state separately from the persisted parent mission state.
- For `AWAITING_REVIEW`, requires a matching pending `task_submissions` row for the current attempt and assigned principal.
- For `COMPLETED`, requires a corresponding independent `task.accepted` event or an independent-review acceptance event tied to an accepted submission and matching artifact hash.
- Binds the qualification to the reviewer principal and task author: the qualification's `evaluator_id` must be distinct from both, and its `runtime_version` must match the ledger event actor version. Here `evaluator_id` identifies who assessed the reviewer; it is not the reviewer who authored the event.
- Exposes `parent_status_sync` as `IN_SYNC`, `STALE` or `REVIEW_REQUIRED`.
- Reports `READY_FOR_FOUNDER_REVIEW` only when every expected task is completed and has qualifying acceptance evidence.

The response deliberately reports `finalization_performed: false`. It never changes `missions.status`, task rows, approvals or ledger events.

## 3. Projection states

| Projection state | Meaning |
| --- | --- |
| `QUEUED` | All expected tasks remain queued. |
| `RUNNING` | At least one task is running and no higher-priority blocked/failure state applies. |
| `AWAITING_REVIEW` | At least one task has a matching pending submission. |
| `READY_FOR_FOUNDER_REVIEW` | Every expected task is completed with independent acceptance evidence. |
| `BLOCKED_RECONCILIATION` | At least one task requires explicit Owner reconciliation. |
| `PARTIAL_FAILURE` | A failed task coexists with queued, running or review work. |
| `FAILED` | At least one task failed and no active task remains. |
| `PARTIAL_CANCELLATION` | A cancelled task coexists with active work. |
| `CANCELLED` | A cancelled task exists and no active task remains. |

These are projection labels, not new persisted MissionStore states.

## 4. Important limits

This is a read model, not the mission lifecycle write model.

It does not:

- Transition a parent mission to `RUNNING`, `BLOCKED`, `AWAITING_REVIEW`, `FAILED` or `COMPLETED`.
- Create a final mission acceptance or FGT sign-off.
- Start RuntimeHost, workers, models, providers or tools.
- Fetch artifact bytes or independently re-hash external artifacts. Evidence references and hashes are checked as persisted records; a reference is not proof that its external target is accessible or genuine.
- Guarantee that a task marked `RUNNING` has a healthy live worker. It reports the canonical queue row.
- Convert a successful read into production readiness.

## 5. Next implementation gate

The next source change must connect scheduler state transitions to parent-mission state reconciliation **inside the same SQLite transaction** as the task mutation and ledger event. It must handle idempotency, retries, rejection, cancellation, lease expiry and explicit Owner reconciliation. The allowed MissionStore transition graph must be reconciled before introducing automatic parent transitions.

Mission-level result acceptance must remain a separate, explicit gate. Child-task acceptance alone is not permission to claim that the Founder has accepted the overall mission or its deliverables.

## 6. Verification required

The new unit tests cover queued, running, awaiting-review, missing review evidence, direct acceptance, review acceptance, exact task-manifest mismatch, self-assessed reviewers, task-author assessors and stale reviewer runtime versions. Mission Control regression assertions cover the FGT read route and stale-parent signal.

**All new tests are authored, not executed.** The current repository's recent hosted PR workflows have returned jobs without assigned runners or steps, so no CI test pass is claimed. Exact-SHA local verification and browser E2E remain required.
