# WI JARVIS — Executive operating contract and channel convergence

**Date:** 2026-11-29  
**Status:** existing local executive surface implemented in code; autonomous mission compilation and external channel transports remain future integration work.  
**Authority:** FGT is constitutional Founder / Owner. JARVIS is Chief of Staff, not Owner. WI remains Global Director.

## 1. Executive model

JARVIS is the single Founder-facing operational interface. It receives FGT intent, converts it into structured proposals, coordinates teams and returns evidence-backed results. It does not become an alternative constitutional authority and does not inherit rights from WI's director role.

WI retains institution-wide strategy, division coherence and advisory responsibility. JARVIS owns executive intake, mission synthesis, operational follow-through and escalation. If the two disagree, they preserve the dissent and escalate to FGT; neither may outvote or override the Owner.

## 2. What exists now

The repository already has:
- ExecutiveAuthority, a fixed JARVIS principal bound to authenticated constitutional Owner FGT;
- read-only GET /api/owner/jarvis/authority;
- a Founder-facing in-app coordination surface in Mission Control;
- Owner inbox, thread, send and acknowledge operations;
- an explicit POST /api/owner/coordination/process bridge that processes one selected Owner message through an attached runtime host and returns the agent-authored reply;
- CoordinationFabric with authenticated identity/compartment checks and event metadata;
- persistent AgentMailbox with recipient claim, acknowledgement, expiry/retry and reply correlation;
- an explicit mailbox processing worker/supervisor, constructed dormant;
- mission/task scheduler and task handoff primitives.

Message body storage, event metadata and task state are distinct. The coordination fabric is not a task scheduler, the mailbox is not the Owner's external messenger and the UI is not a worker.

## 3. What does not exist as an activated service

- JARVIS is not a permanently connected voice or chat daemon.
- The current Owner message processing is an explicit single-message request, not an autonomous mission agent loop.
- The mission compiler from arbitrary FGT natural language to validated MissionContract/AssignmentPlan/DAG is not yet a complete end-to-end path.
- The team proposal/reviewer primitives are not yet a fully composed lifecycle with independent review scheduling.
- Telegram, email, Discord, Slack, WhatsApp, SMS and push transports are not connected in the inspected executive runtime.
- No always-on service process, model provider or worker pool is active by virtue of the source existing.
- No external notification should be interpreted as an authorization or approval.

## 4. Communication planes and ownership

| Plane | Canonical responsibility | Store / API owner | Non-responsibility |
|---|---|---|---|
| Founder Direct Line | FGT ↔ JARVIS, in-app request/response | Existing coordination store + Owner routes | External notification, task completion or permission grant |
| CoordinationFabric | Agent-to-agent and institutional messages, handoff, dissent, decision request | CoordinationFabric | Task lease, provider execution, Owner approval |
| AgentMailbox | Durable recipient inbox, claim/ack, expiry/retry and reply correlation | AgentMailbox | Global chat UI or authority |
| Mission/Task plane | Objective, DAG, dependency, assignment, lease, result and review state | MissionStore / TaskScheduler / MissionPlanDispatcher | Conversational transcript |
| EventLedger | Append-only audit metadata and correlation | EventLedger | Message-body store or mutable current-state projection |
| External notification adapters | Optional outbound alert and report delivery | New isolated adapters, future | Approval, identity bootstrap or privileged command execution |

Every mission correlation chain should be navigable across planes without copying sensitive bodies into the ledger.

## 5. JARVIS request lifecycle (target)

1. Authenticate FGT Owner session; preserve original request and correlation ID.
2. Classify intent: query, research, mission proposal, existing mission control, or reserved action.
3. Parse objective, desired outcome, deadlines, budget, departments, allowed data classes, prohibited actions and acceptance requirements.
4. Resolve canonical source-of-truth state; mark unknown/stale/unavailable data explicitly.
5. Produce a MissionContract and list assumptions/questions.
6. Compile an AssignmentPlan with qualified specialists, independent reviewer proposal, resource envelope and context requirements.
7. Present the digest-bound plan to FGT; do not dispatch until existing policy says the exact Owner approval is present.
8. Dispatch transactionally through MissionPlanDispatcher.
9. Observe tasks, worker heartbeat, mailbox and coordination events; detect stale leases, conflicts, blocked work and deadlines.
10. Request clarification, recovery or a new approved plan instead of silently expanding scope.
11. Collect artifacts, independent review, counterarguments and outcome evidence.
12. Deliver a report with sources, decisions, limitations, unresolved blockers and next recommendation.

A model response alone is not a mission result. A successful provider call alone is not a reviewed deliverable.

## 6. Boundaries

JARVIS may observe, analyze, coordinate, prepare and recommend within explicitly granted compartments. It may not:
- grant/revoke capability, alter policy or runtime principals;
- appoint itself or another deputy;
- spend money, sign contracts, hire or contact customers;
- deploy production, publish externally or commit legal/IP/ownership changes;
- access out-of-scope confidential data;
- operate wallets, custody keys, sign transactions, move funds, issue tokens or live trade;
- write to Whetzy without a separately reviewed exact-scope integration grant.

T4 remains explicit FGT approval per consequential action. Notifications and chat messages never satisfy T4 approval.

## 7. External channel adapter policy

### Phase 1 — outbound only
Telegram/email adapters may be designed for alerts, reports and approval reminders. Their defaults are disabled. They require a separate host-side secret store, exact bot/mail sender identity, destination allowlist, TLS/webhook signature validation, replay protection, idempotency, rate limits, redaction and retention policy.

### Phase 2 — inbound untrusted proposal
Inbound messages are untrusted input. They may create a draft request only. They must not issue Owner sessions, dispatch sensitive work, change policy, or approve money/production actions. Sensitive decisions return to authenticated Mission Control.

### Phase 3 — additional channels
Discord/Slack/WhatsApp/SMS/push are added only after the transport has a documented purpose, privacy/retention review, scoped credentials, rate/abuse controls and a maintained support path. Do not connect all channels merely for feature count.

## 8. Executive quality contract

Each JARVIS response should distinguish:
- verified fact vs inference vs recommendation;
- live/current vs stale vs historical vs unavailable;
- proposal vs approved dispatch vs executing vs completed vs independently accepted;
- agent capability vs permission;
- planned resources vs consumed usage and EUR cost;
- unresolved objections and confidence limits.

The executive dashboard must never show an agent as online solely because its profile exists or because a worker object was constructed.

## 9. Implementation sequence

JARVIS-0: documentation/API/authority reconciliation and end-to-end call map.  
JARVIS-1: typed MissionContract intake and deterministic digest.  
JARVIS-2: safe team/reviewer plan and resource estimate.  
JARVIS-3: Owner-confirmed dispatch to existing task scheduler.  
JARVIS-4: progress observer, escalation and report synthesis from persisted evidence.  
JARVIS-5: outbound Telegram/email adapter contracts, disabled by default.  
JARVIS-6: pilot with 3–5 qualified agents after runtime recovery and independent review.

Each phase requires exact-SHA tests, no cross-compartment leaks, replay/idempotency, stale evidence handling, audit correlation and rollback. Existing JARVIS W2 records remain historical provenance; this contract does not mark W2 acceptance controls closed.

 
## 10. MissionContract builder status — 2026-11-29

The deterministic `build_mission_contract()` primitive is now implemented in `src/wi/agent_operating_system.py`. It validates a structured proposal, original request hash, explicit scope in/out, deliverables, acceptance tests, data class, risk/autonomy, allowed tools, prohibitions, deadline and bounded resource envelope. It emits READY_FOR_OWNER_REVIEW or HOLD_FOR_CLARIFICATION, an integrity digest, owner_approval_required=true, dispatch_permitted=false and authorization_effect=NONE.

This is deliberately not a natural-language parser, route or mission creator. Founder Direct Line integration still needs authenticated request binding, structured proposal review, PolicyEngine evaluation and handoff to the existing MissionPlanDispatcher. No request is dispatched by building a MissionContract. The schema and regression suite are linked from WI_JARVIS_MISSION_CONTRACT_SCHEMA_2026-11-29.md; tests are authored, not executed.

 
## 11. Founder Direct Line MissionContract preview endpoint — 2026-11-29

Mission Control now exposes `POST /api/owner/jarvis/mission-contract/propose`. It accepts an exact Founder Direct Line message ID and a structured MissionContract proposal. It verifies the authenticated constitutional Owner FGT, checks that the source message was sent by FGT, recomputes and compares the stored coordination payload digest, validates the proposal, and records JARVIS's permitted `DRAFT_PLAN / PREPARE` action through ExecutiveAuthority.

The endpoint is non-dispatching: no mission row, task row, provider call or worker activation. It returns `dispatch_permitted=false` and `mission_persisted=false`. A malformed proposal is 400, an unknown source is 404, a tampered source is 409, a non-Owner/denied mandate is 403 and a missing executive authority is 503. It does not interpret natural language; structured fields must be supplied. Tests are authored, not executed.

 
### Source authenticity and audit-chain limitation
The preview service now requires a current FGT Owner session, a source message authored by FGT and addressed to JARVIS, a mandatory digest match, exactly one matching `coordination.message_sent` entry, matching event metadata and successful full-chain EventLedger integrity verification on the same SQLite snapshot. The pure builder alone cannot assert authenticated provenance.

The EventLedger is tamper-evident and records actor attribution; it is not itself a cryptographic identity signature. The trust boundary is the authenticated Owner session plus CoordinationFabric's verified send path, with the ledger as a correlated integrity/audit record.


## 12. Contract-to-plan integration status — 2026-11-29

JARVIS now has a non-dispatching contract-to-plan bridge. The authenticated endpoint `POST /api/owner/jarvis/mission-plan/propose` verifies the Founder Direct Line source through the existing MissionContract service, validates the task DAG against contract scope metadata, risk/data ceilings, acceptance coverage and concurrency ceiling, and persists the resulting plan through the canonical MissionPlanDispatcher.

The contract snapshot is stored inside the canonical plan document, with its own digest and Founder source reference/hash. The plan digest commits to both the task graph and the MissionContract. The MissionPlanDispatcher revalidates the stored document hash and the matching proposal EventLedger record in the same transaction that verifies the Owner session before dispatch. Thus the exact digest FGT approves includes the contract snapshot.

This is still not an autonomous interpreter or an execution grant:
- the request must already be a verified Founder Direct Line message;
- proposal and tasks must be structured input, not a free-form LLM interpretation;
- READY only means a plan may be reviewed;
- HOLD contracts do not persist a mission;
- plan proposal never queues tasks or invokes a provider;
- the existing FGT Owner dispatch action remains separate;
- model-call, wall-clock, context-token and artifact-size limits still need runtime-wide enforcement;
- tests remain authored until executed on the exact candidate SHA.


## 13. Scope and tool authority tightening — 2026-11-29

The contract-to-plan path now requires every task to reference an exact included scope item and one or more deliverables; all deliverables and their acceptance criteria must be mapped to tasks. Overlap between included and excluded scope is rejected. The task mapping is part of the digest-bound canonical plan.

For contract-bound missions, `AgentRuntime.execute_tool` enforces the MissionContract `allowed_tools` list against the persisted, digest-validated plan and rechecks it immediately before invoking the adapter. Legacy unbound missions continue through existing policy controls.

This still does not activate workers or make all resource fields enforceable. Mission-wide model-call, elapsed-time, context-token and artifact-size limits remain AOS-7/AOS-10 work.
