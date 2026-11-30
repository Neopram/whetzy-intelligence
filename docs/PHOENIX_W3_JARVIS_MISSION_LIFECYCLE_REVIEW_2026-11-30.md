# PHOENIX — JARVIS mission lifecycle end-to-end review (W3)

**Baseline:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Scope:** Founder Direct Line → JARVIS surface → MissionContract → plan → FGT approval → dispatch → runtime → artifact → independent review → mission-level closure/delivery.  
**Mode:** remote source, configuration, UI, tests and PR diff inspection. No local execution, HTTP request, model call, runtime, worker, provider or browser test.

## 1. Executive conclusion

WI has a substantial **structured mission kernel**. It can verify a Founder-authored source message, prepare a digest-bound MissionContract, compile explicitly supplied tasks into an inert plan, persist that plan for approval, dispatch an exact digest under a live FGT Owner session, execute queued work through the canonical runtime, and submit an artifact for independent review.

It does **not yet demonstrate one complete JARVIS product workflow** from natural-language Founder instruction to interpreted intent, clarifying questions, human-readable plan, FGT ratification, dispatched work, reviewed deliverable and final JARVIS response.

The distinction matters:

- JARVIS MissionContract preparation accepts an already structured proposal. It does not interpret the Founder message body.
- The UI has a JARVIS executive dashboard and a generic Owner-to-agent Direct Line, but no UI caller for MissionContract proposal, MissionPlan proposal or exact-digest dispatch.
- The generic Direct Line message-processing bridge generates a conversational model reply. It does not invoke the MissionContract/plan bridge.
- The task-level execution and review lifecycle exists, but the inspected scheduler/runtime path does not automatically advance or close the parent MissionStore mission after all tasks are accepted.
- The proposed PR #47 retry hardening is directionally good, but its replay check does not yet verify all durable evidence of prior approval/dispatch.

**Disposition:** FOUNDATION PRESENT / END-TO-END JARVIS WORKFLOW NOT COMPLETE / NOT ACCEPTED.

## 2. Source and configuration map

| Component | Current-main evidence | Responsibility |
|---|---|---|
| Founder Direct Line | `src/wi/coordination.py` | Durable, authenticated message storage, digest and ledger evidence |
| Owner-to-agent conversational bridge | `src/wi/owner_coordination_bridge.py` | Explicitly process one Owner message and request one model-generated reply |
| JARVIS MissionContract service | `src/wi/jarvis_mission_contracts.py` | Verify FGT source message and build structured, non-authorizing contract |
| MissionPlan bridge | `src/wi/mission_plan_contract_bridge.py` | Validate supplied tasks against contract envelope and delegate persistence |
| Canonical dispatcher | `src/wi/mission_plan_dispatcher.py` | Persist inert plan; separately approve exact digest and queue tasks |
| Task scheduler | `src/wi/scheduler.py` | Lease tasks, persist submissions and enforce independent review |
| Agent runtime | `src/wi/runtime.py` | Execute tasks with session, clearance, skill, context, provider and budget gates |
| Mission state store | `src/wi/missions.py` | Mission status transitions and Owner approval records |
| Host composition | `src/wi/runtime_host.py`, `src/wi/mission_control.py` | Construct canonical services and attach prepared host |
| UI | `ui/index.html`, `ui/app.js` | Owner Direct Line and JARVIS executive dashboard |

Relevant current-main line anchors:
- Mission Control GET `/api/missions`: `mission_control.py` around line 2177.
- JARVIS contract/plan routes and direct plan proposal/dispatch: around lines 3180–3260.
- Owner coordination process: around line 3984.
- MissionPlanDispatcher proposal: around line 238; dispatch: around line 273.
- TaskScheduler claim: around line 193; submit-for-review: around line 299; review: around line 445; independent completion: around line 507.
- AgentRuntime task execution: around line 390; mailbox reply: around line 711; review wrapper: around line 908.
- RuntimeHost constructs MissionStore, TaskScheduler and MissionPlanDispatcher together around line 543.

## 3. Reconstructed lifecycle

### Stage A — Founder Direct Line message

**Implemented in main.**

The Owner UI sends a message to `POST /api/owner/coordination/messages`. The route reaches the generic fallback only because this exact path is in the positive Owner mutation allowlist. CoordinationFabric validates the principal, recipient, message type, priority, subject/body bounds and communication compartment; stores the message; computes a canonical payload SHA-256; and appends `coordination.message_sent` metadata in the same SQLite transaction.

The message body is retained in the local coordination store; the ledger carries metadata and digest, not the full body. The source message can therefore be verified later without treating the message body as authority.

### Stage B — conversational response (not MissionContract interpretation)

**Implemented as a separate optional path.**

The UI's `owner-process-message` action calls `POST /api/owner/coordination/process`. Mission Control requires an attached prepared runtime host and an authenticated Owner. `OwnerCoordinationBridge.process_one()` verifies the Owner, checks that the original message belongs to the Owner's thread, resolves an explicitly enabled runtime principal, issues that agent's runtime session, and calls `AgentRuntime.generate_mailbox_reply()`.

The reply generator:
- treats the message as untrusted input, not a system instruction;
- selects a model through ModelGateway;
- requires a configured adapter, public-data approval, positive daily limit and ResourceBudgetLedger;
- persists a bounded artifact and sends a deterministic reply message;
- blocks automatic replay when provider outcome is uncertain.

This is a conversational response path. It does not call `JarvisMissionContractService.prepare()`, `JarvisMissionPlanBridge.propose_plan()`, or `MissionPlanDispatcher`.

**Configuration detail:** `config/agents.json` contains 39 configured identities, including `WI` and `mission-orchestrator`, but no `JARVIS` agent identity. The Direct Line's recipient set is runtime principals from this configuration/host, so the current canonical agent configuration does not establish a JARVIS chat principal. The UI's “JARVIS · Executive Intelligence” label is a dashboard surface, not proof of a separate JARVIS runtime agent.

### Stage C — MissionContract preparation

**Structured service implemented; intent interpretation absent.**

`POST /api/owner/jarvis/mission-contract/propose` requires:
- verified Owner principal with `actor_id == FGT`;
- exact payload keys `founder_request_id` and `proposal`;
- attached ExecutiveAuthority;
- a Founder source message authored by FGT and addressed to JARVIS;
- a valid source payload digest, exactly one matching `coordination.message_sent` ledger event and a valid full EventLedger chain.

The proposal must already contain required structured fields: objective, department, compartment, scope-in/out, deliverables, acceptance tests, data classification, risk, autonomy tier, allowed/prohibited actions, resource limits and creation time, with optional assumptions, open questions, work packages and related fields.

The pure contract builder validates schema and digest. The service marks the source as verified only after the Owner/source/ledger checks, then asks ExecutiveAuthority to authorize the non-dispatching `DRAFT_PLAN/PREPARE` action. It returns `PROPOSAL_PREPARED`, `dispatch_permitted=false`, `mission_persisted=false`.

**Missing:** no model/intent adapter transforms the original natural-language body into this structured proposal; no ambiguity extraction, assumption provenance, question loop or evidence-linked interpretation artifact is produced here. The service does not itself persist a mission.

### Stage D — MissionPlan bridge and inert proposal

**Structured bridge implemented; UI integration absent.**

`POST /api/owner/jarvis/mission-plan/propose` requires FGT Owner and exact `founder_request_id`, `proposal`, `tasks` payload. The bridge:
- calls the source-verifying contract service;
- returns HOLD without persistence if the contract is not READY;
- requires the department/compartment to match canonical dispatch policy;
- requires each task to map to included `scope_ref` and declared `deliverable_refs`;
- enforces task data-class and risk ceilings;
- requires global and deliverable acceptance criteria to be covered;
- validates the DAG and exact maximum antichain width against `max_parallel_tasks`;
- delegates to the canonical MissionPlanDispatcher.

The dispatcher persists mission and plan in `AWAITING_APPROVAL` and appends `mission.plan.proposed` in one SQLite write transaction. The canonical plan JSON includes the contract snapshot, task graph and task-to-contract bindings; the plan digest commits to that content.

This is a meaningful architecture choice: no parallel scheduler or second dispatch authority is introduced.

### Stage E — FGT approval and dispatch

**API boundary implemented; UI ratification flow absent.**

`POST /api/owner/missions/plan/dispatch` requires exact keys `mission_id`, `plan_digest`, `approval_ref`. It verifies the configured Owner identity, active Owner session in the same database, exact stored plan digest, canonical JSON hash, EventLedger chain, exactly one matching proposal event, contract provenance, task bindings, current skill evidence, department/compartment/risk clearance and scheduler schema.

Within one transaction it inserts the mission approval, transitions the mission row to QUEUED, inserts the tasks, records `task.queued` events, marks the plan DISPATCHED and appends `mission.plan.dispatched`. No worker is started by the proposal or dispatch handler itself.

**Missing:** no current UI action builds the structured proposal, shows the human-readable plan/digest, records FGT ratification and calls the exact-digest dispatch endpoint. The API exists, but the user-facing governance path is not demonstrated.

### Stage F — Runtime execution

**Task-level runtime kernel implemented.**

RuntimeHost constructs AgentRuntime, TaskScheduler, MissionStore and MissionPlanDispatcher against the same SQLite database. AgentRuntime requires a ResourceBudgetLedger before task claim, verifies the live runtime session, claims an assigned task, checks department/skill, clearance/compartment, current Academy evidence, model eligibility, adapter data-class policy, context ACL/freshness/integrity and resource limits.

For contract-bound missions, the runtime verifies the persisted plan and contract digests, requires DISPATCHED state and enforces the exact contract `allowed_tools` list at the tool execution boundary. Provider calls and external tools are separate from mere mission approval.

The task output is stored as a content-addressed artifact with citations, skill evidence and a ContextManifest. The scheduler records `task.submitted_for_review` and `runtime.result.persisted` in the same transaction that changes the task to AWAITING_REVIEW.

### Stage G — independent review

**Task-level review implemented.**

The scheduler requires a live runtime session for the reviewer, a different identity from the author, same task department, adequate clearance/compartment/risk/data class, an audit or independent-review skill and a current canonical skill assessment. Caller-supplied reviewer labels cannot override the verified session. ACCEPT marks the submission accepted and task COMPLETED; REJECT requeues within attempt budget or marks it FAILED. The ledger records the reviewer identity, qualification and artifact hash.

**Remaining limitation:** the inspected path enforces reviewer independence from the task author, but does not demonstrate a mission-wide reviewer reservation, full conflict-of-interest graph, or independent reviewer allocation before FGT dispatch approval.

### Stage H — mission-level closure and delivery

**Not demonstrated as an integrated lifecycle.**

The canonical MissionPlanDispatcher sets the mission row to QUEUED when dispatching. TaskScheduler and AgentRuntime update task/task-submission/runtime-run records. In the inspected canonical path, neither `TaskScheduler` nor `AgentRuntime` calls `MissionStore.transition()` to advance the parent mission through RUNNING, AWAITING_REVIEW, COMPLETED, FAILED or BLOCKED after task execution/review.

`GET /api/missions` returns the parent mission row's stored status. Consequently, the parent mission can remain QUEUED while its child tasks move through RUNNING, AWAITING_REVIEW and COMPLETED. `MissionStore.transition()` exists, but its lifecycle integration into this dispatcher/scheduler/runtime path was not found in the reviewed source.

Also not demonstrated: a canonical mission result aggregator that verifies every required deliverable, acceptance criterion and reviewer outcome, then publishes a final JARVIS response tied to the Founder request, contract digest, plan digest and artifact evidence.

This is a lifecycle integration gap, not proof that task-level execution/review is absent.

## 4. UI evidence

The UI has two distinct surfaces:

1. **JARVIS Executive Intelligence dashboard** in `ui/index.html` around line 599. The corresponding `ui/app.js` refresh logic reads:
   - `/api/owner/jarvis/authority`
   - `/api/owner/executive/telemetry`
   - `/api/owner/executive/alerts`
   - `/api/owner/executive/briefing`
   - `/api/owner/executive/notifications/policy`

   It can generate an executive briefing through `/api/owner/executive/briefing/generate`. This is a read/briefing/alert workspace.

2. **Founder Direct Line** in `ui/index.html` around line 643 and `ui/app.js` around lines 1836–1854. It sends a message to a selected configured agent and can explicitly request a conversational response. The UI says the message is stored and ready for an explicitly requested response if the runtime host is attached.

A scan of all UI scripts (`app.js`, `office-3d.js`, `quant-lab.js`, `wealth-capital.js`) found no references to:
- `/api/owner/jarvis/mission-contract/propose`;
- `/api/owner/jarvis/mission-plan/propose`;
- `/api/owner/missions/plan/propose`;
- `/api/owner/missions/plan/dispatch`.

The UI therefore does not currently join the dashboard/Direct Line to the structured mission proposal and dispatch endpoints.

## 5. PR #47 — proposal idempotency review

PR #47 is a targeted and generally well-designed proposal retry improvement. It serializes proposal creation with `BEGIN IMMEDIATE` and, on an existing ID, checks both mission/plan rows, inert statuses, same Owner/department, null approval refs, unchanged mission projection, byte-identical canonical plan JSON/digest, no queued task rows when the table exists, valid EventLedger chain, exactly one matching proposal event, event payload digest/task count/order and contract/Founder provenance.

However, the replay branch does **not** currently check:
- whether `mission_approvals` contains an approval row for this mission;
- whether the ledger already contains `mission.plan.dispatched` for the mission;
- whether `task.queued` events exist for the mission even if task rows were removed;
- whether the `task_queue` table is absent (absence is currently treated as zero queued rows).

A stale/inconsistent database with mission/plan statuses reset to AWAITING_APPROVAL, task rows absent and approval/dispatch evidence still present could be returned as `idempotent_replay=true`. This is a fail-closed completeness gap in the new replay proof, not evidence that the ordinary atomic dispatch transaction partially commits.

The four new PR tests cover identical retry, changed-content collision, tampered mission projection and duplicate proposal-event evidence. They do not cover approval-row residue, dispatch/task ledger residue, missing queue table, concurrent identical retries or partial mission/plan pair. All tests remain AUTHORED / NOT EXECUTED.

**Recommendation:** do not accept PR #47 until the replay predicate also requires the approval table and queue table to exist, zero approval rows for the mission, zero dispatch event, zero task-queued events correlated to the mission, and concurrency/partial-state regression coverage. Keep exact replay only for a demonstrably inert proposal.

## 6. W3 acceptance matrix

| Lifecycle segment | Source implementation | UI integration | Current assessment |
|---|---|---|---|
| Founder message stored with digest/ledger | Yes | Yes | Implemented |
| Owner-requested conversational reply | Yes, prepared-host path | Yes | Separate from mission planning |
| JARVIS agent identity in configured runtime principals | No `JARVIS` entry in `config/agents.json` | No | Not established |
| Natural-language intent interpretation | No | No | Missing |
| Clarification/assumption loop | Structured fields exist; no intent loop | No | Missing |
| Source-verified MissionContract preview | Yes | No | API-only |
| Contract-bound task DAG | Yes | No | API-only |
| Human-readable plan and exact digest review | API returns structured plan | No | Missing UX |
| FGT exact-digest ratification/dispatch | API exists | No | API-only |
| Qualified task execution | Yes | Runtime not active in this audit | Implemented kernel, not operational proof |
| Artifact submission and independent review | Yes | No complete mission UX | Task-level kernel |
| Parent mission state aggregation/closure | Not found in inspected canonical path | No | Integration gap |
| Final accepted-result delivery to Founder/JARVIS | Not found as joined lifecycle | No | Integration gap |

## 7. Recommended sequence — additive, no rebuild

1. **Close PR #47's replay-proof gap** before accepting its retry behavior.
2. **Define the mission aggregate lifecycle contract**: one canonical rule for parent mission status as child tasks are queued, running, blocked, reviewed, accepted, rejected or cancelled. Preserve MissionStore as canonical rather than creating another store.
3. **Add a deterministic result aggregator** that checks required deliverables, task acceptance, reviewer independence, artifact hashes and all contract/plan digests before marking the mission complete.
4. **Build a thin intent adapter** that produces a provenance-bound interpretation artifact from the Founder message. It must expose assumptions, confidence, unknowns and clarifying questions; it cannot approve, dispatch or execute.
5. **Add the FGT review surface**: source message, interpretation, questions, scope in/out, deliverables, tasks/DAG, skills, risk, data classification, cost/resource ceiling, prohibited actions, exact contract and plan digests, and explicit Ratify / Amend / Hold / Reject actions.
6. **Wire UI only to existing canonical services**: contract prepare → plan propose → FGT digest ratification → dispatcher. No parallel queue or approval authority.
7. **Add a mission status/delivery view** tied to durable task and review evidence.
8. **Run exact-SHA tests and browser E2E only on the Owner's authorized host**, after CI/runner evidence is restored. Use synthetic data and zero-cost mode first.

## 8. Non-actions and evidence limits

- No natural-language model was invoked.
- No MissionContract or MissionPlan was created in a live database.
- No runtime, worker, model provider, external tool, Whetzy connector or GitHub App was activated.
- No task was dispatched and no message was sent.
- No test or browser E2E was executed.
- All source statements are static inspection at the pinned main SHA; no operational behavior is claimed.

## 9. Candidate PR review update — JARVIS workbench and provenance continuity (2026-11-30)

The current-main conclusions above remain valid for the pinned baseline. A later candidate, PR #58 (`feat/jarvis-owner-mission-workbench-2026-11-30`), now adds a substantial UI/API slice without changing main:

- A virtual JARVIS recipient restricted to the FGT Owner; it is not a runtime agent or model.
- A structured human-authored MissionContract/task-DAG workbench with explicit digest review and separate FGT dispatch.
- FGT-only saved-plan list/detail reads and browser reload recovery for pending and dispatched plans.
- Clear UI language distinguishing proposal persistence, queueing and worker execution.

This closes part of the previously identified UI wiring gap. It does **not** add natural-language interpretation, ambiguity extraction, model-backed planning, automatic worker startup, task-result aggregation or parent mission closure. The correct label remains **structured human-authored workbench**, not autonomous JARVIS.

### Additional adversarial findings

1. **Count-only queue recovery was insufficient.** PR #58's initial saved-plan detail read compared only the number of queued rows with the number of planned tasks. It could not prove that the exact task IDs, payloads, dependencies, assignments and `task.queued` events corresponded to the plan. The candidate was strengthened to compare the exact task set and per-task queue/ledger evidence, and a tampered-plan-digest regression was added.
2. **Founder source provenance could drift after proposal.** MissionContract preparation verifies the original `coordination_messages` row digest and matching `coordination.message_sent` event. The dispatcher previously validated only the stored contract snapshot and proposal event at later approval time; it did not re-read the source message row. A database-level body mutation after proposal could therefore leave the stored snapshot looking valid at dispatch. PR #47 now revalidates the original FGT/JARVIS message row, recomputed digest and matching source event inside the same dispatch transaction. PR #58's saved-plan detail route also revalidates that source row before presenting a plan as recoverable.
3. **Dispatch replay could overstate the current state.** The previous replay path could return `QUEUED` based on plan status and approval reference without rechecking the durable approval, dispatch event, exact task rows and per-task ledger evidence. PR #47 now verifies these records before returning idempotent replay and includes current mission/task state in the response.

### Candidate disposition

- PR #47: updated proposal/dispatch idempotency and provenance revalidation; tests authored, NOT EXECUTED.
- PR #58: updated saved-plan queue and source-provenance recovery checks; tests authored, NOT EXECUTED.
- Both remain OPEN / DRAFT / unmerged. Recommended order if later accepted: review and verify #47 first, then verify #58 against the resulting main; #58 does not modify `mission_plan_dispatcher.py`, so it should not duplicate the dispatcher patch.
- Exact-SHA local verification, browser E2E, concurrency/fault injection, independent review and FGT acceptance remain open.