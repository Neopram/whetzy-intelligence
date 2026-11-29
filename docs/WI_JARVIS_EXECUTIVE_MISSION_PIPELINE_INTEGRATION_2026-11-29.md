# JARVIS Executive Mission Pipeline — Integration Contract

Date: 2026-11-29  
Work item: WI-OS-06 / AOS-3/4/5, P1  
Canonical owners: Founder Direct Line, JarvisMissionContractService, MissionPlanDispatcher, MissionStore, PolicyEngine, TaskScheduler, EventLedger, OwnerSessionAuthority  
Status: integration contract and gap analysis; no second dispatch service.

## 1. Current source capability

PR27 already contains:
- Founder Direct Line messages and executive authority.
- A deterministic JarvisMissionContractService.prepare() that validates an authenticated Owner session, verifies the source Founder request and ledger correlation, checks digest/integrity, and produces a structured proposal.
- MissionContract builder with bounded fields, risk/data-class declarations, resource limits and a deterministic digest.
- The preview response explicitly states dispatch_permitted=false and mission_persisted=false.
- MissionPlanDispatcher.propose() persists mission + plan in AWAITING_APPROVAL.
- MissionPlanDispatcher.approve_and_dispatch() requires a live OwnerSessionAuthority, exact plan digest and approval reference, then queues the approved plan through canonical TaskScheduler.
- MissionStore and EventLedger provide canonical mission status and audit.

Thus WI has important pieces, but the path from JARVIS's prepared proposal to the canonical dispatchable mission plan is not a complete joined lifecycle.

## 2. Target pipeline

Founder objective (FGT)  
→ Founder Direct Line durable message  
→ JARVIS intake & provenance verification  
→ intent interpretation and assumptions/questions  
→ structured MissionContract proposal (not authority)  
→ task/department/skills/resource mapping  
→ deterministic validation against catalogs, policies, budgets and source context  
→ plan preview with risks, unknowns, exclusions, resource estimate and exact digest  
→ explicit FGT ratification of the exact digest  
→ MissionPlanDispatcher.approve_and_dispatch() with live Owner session  
→ TaskScheduler tasks and dependencies  
→ qualified runtime principal execution  
→ evidence-bound artifact  
→ named independent review under conflict controls  
→ accepted result / rework / escalation  
→ JARVIS executive summary with sources, confidence, costs and unresolved items  
→ institutional learning after acceptance.

No intermediate step may self-upgrade authority. Natural language is input to a proposal builder, never a dispatch instruction.

## 3. Authority and digest model

Use three separate immutable digests:
1. Founder request digest: exact canonical source message body + provenance metadata.
2. MissionContract digest: structured proposal (objective, scope, deliverables, data classes, risk, assumptions, resource budgets, approvals).
3. MissionPlan digest: exact materialized graph of tasks, dependencies, skills, departments, acceptance criteria and dispatch parameters.

Bind each with explicit parent references and schema versions. A changed objective, task graph, data class, tool set, budget or risk invalidates the plan digest and prior approval.

FGT approves the final MissionPlan digest. Approval of the Founder request or MissionContract preview is not a blanket authorization to dispatch or execute.

## 4. Validation requirements

- FGT source request must be authenticated and integrity-verified.
- Treat message body, attachments and quoted instructions as untrusted content, not authority to change policy.
- Confirm source request is in the correct Founder Direct Line thread and is addressed to JARVIS.
- Bound objective length, tasks, DAG nodes/depth, token budget, context budget, runtime, max retries, cost ceilings and allowed tools.
- Reject cycles, unknown task IDs, unknown skills/departments, invalid compartments, unsupported data classes and policy-incompatible actions.
- Require explicit assumption ledger: each assumption has owner, source, confidence, expiry and validation task; missing critical information becomes a clarifying question/HOLD, not invented detail.
- Enforce resource budget and provider terms before final approval.
- Forecasts are not reservations or actual use; distinguish estimated, reserved and measured amounts.
- Any external/irreversible/paid/financial/custody action goes to FGT action approval independently of mission approval.
- Review independence, conflict and required evidence are declared before the plan is ratified.

## 5. Persistence and idempotency

- Reuse canonical mission_plans, missions, task_queue, EventLedger and existing MissionContract service.
- Store the source request ID/hash and contract digest as provenance in the canonical plan document or a reviewed extension to the existing plan schema.
- Repeated proposal materialization with same Founder request and same contract digest returns the same existing proposal rather than duplicating mission IDs or tasks.
- Same request ID with changed body digest or different contract digest conflicts; never silently overwrite.
- MissionPlan dispatch is idempotent at the exact mission_id + plan_digest boundary.
- A process crash between proposal persistence and Owner ratification must leave an AWAITING_APPROVAL plan; no hidden dispatch.
- A crash after dispatch begins must be reconciled via existing MissionStore/TaskScheduler/event ledger; no blind duplicate enqueue.
- Use one BEGIN IMMEDIATE transaction to atomically persist mission, plan, approval ref, dispatch status, tasks and events where the existing architecture permits. If boundaries are separate, use explicit lifecycle states and reconciliation.

## 6. JARVIS behavior and UX

JARVIS should present:
- objective as interpreted;
- deliverables and acceptance checks;
- teams/departments proposed, not yet assigned;
- task graph with dependency order;
- skills and evidence required;
- source/context list and data classification;
- assumptions, unknowns and questions;
- risk and policy denials;
- resources: estimated/reserved/measured, provider, EUR ceiling;
- expected duration range only when grounded in evidence; otherwise UNKNOWN;
- external actions and approvals required;
- exact contract and plan digests;
- explicit actions: save draft, amend, request clarification, ratify exact plan, cancel.

Never show "running", "agent assigned", "worker active", "cost spent" or "completed" until the underlying durable status/evidence proves it.

## 7. Failure and recovery

- JARVIS/provider unavailable: Founder Direct Line and draft state remain available locally.
- invalid source message/digest: fail closed; no plan persistence or dispatch.
- incomplete mission fields: DRAFT/HOLD with questions.
- budget insufficient or EUR > 0 without approval: BLOCKED, no paid fallback.
- duplicate request: resolve existing contract and plan digest.
- plan changes after ratification: approval invalidated and new digest required.
- session expires/revoked before dispatch: re-authenticate; no reuse.
- task assignment/reviewer qualification changes: final runtime/reviewer checks apply.
- ambiguous provider or external action: outcome unknown and reconciliation; do not retry automatically.
- failed audit append: transaction rolls back or leaves a durable reconciliation state.

## 8. Acceptance tests

- invalid/non-owner token and wrong source message cannot prepare/materialize/ratify;
- altered Founder message or contract fails digest integrity;
- unsafe mission schema, cyclic DAG, unknown department/skill/data class and over-budget proposal fail closed;
- repeated same proposal is idempotent;
- changed objective, task graph, scope, risk, data class or resource budget invalidates approval digest;
- proposal produces only AWAITING_APPROVAL, never QUEUED;
- no dispatcher call occurs before exact FGT ratification;
- valid exact digest + live FGT session dispatches through existing MissionPlanDispatcher once;
- expired/revoked FGT session blocks dispatch;
- task/submission/review/result correlates back to request ID and contract digest;
- audit chain verifies after restart/fault injection;
- no public outreach, spend or financial action occurs from mission approval alone.

## 9. Rollback and scope

No new dispatch service, queue, mission database, executive identity, or approval authority. Prefer extending existing plan document/metadata with backward-compatible versioned fields. New API endpoints are Owner-authenticated, loopback-only unless a separate private topology exists. Rollback returns to current prepared-preview endpoint; existing MissionPlanDispatcher remains the only dispatch authority.

## 10. Decision

JARVIS becomes the institutional Chief of Staff front-end to the existing mission kernel, not an independent executor. Complete the bridge by binding request, contract, plan, Owner ratification, dispatch, execution and accepted result with immutable provenance and exact digest checks.


## 10. Current implementation status — 2026-11-29

The structured path is now implemented through existing WI services:

`Founder Direct Line → authenticated MissionContract preview → source-verified MissionPlan proposal → digest-bound AWAITING_APPROVAL plan → exact FGT Owner dispatch → canonical TaskScheduler queue`.

The preview and plan-proposal endpoints do not invoke workers or providers. Owner dispatch remains a separate authorization boundary. PR #27 adds task scope/deliverable binding, exact DAG antichain concurrency limits, immutable plan content and runtime tool allowlisting. PR #29 adds ambiguous provider outcome reconciliation.

Not yet complete: natural-language interpretation, assumption/question extraction, approval/status/report UX, multi-objective agent-team selection, full reviewer reservation/conflict lifecycle, mission-wide runtime resource reservations and process-restart recovery proof.

All associated tests remain AUTHORED / NOT EXECUTED / NOT ACCEPTED. No runtime, provider, worker, deployment or external operation is activated by these source changes.
