# WI JARVIS MissionContract v1 — input, validation and non-authorizing proposal schema

**Date:** 2026-11-29  
**Status:** contract proposal; deterministic compiler implementation is the next code tranche.  
**Authority:** FGT owns approval; JARVIS prepares proposals.

## 1. Purpose

MissionContract is the typed boundary between Founder intent and the existing WI MissionPlanDispatcher. It prevents a natural-language request from being treated as an executable task without explicit scope, deliverables, acceptance and resource constraints.

This is not a new mission database and not a replacement for MissionStore, build_plan or MissionPlanDispatcher. It is a deterministic, side-effect-free executive contract that prepares validated data for those existing services.

## 2. Input contract

Required:
- mission_id and founder_request_id;
- SHA-256 of the original request record (not a copy of the message body);
- title, objective and department;
- compartment and data_class;
- explicit scope_in and scope_out;
- at least one deliverable with identifier, description and acceptance criteria;
- acceptance_tests;
- risk level R0–R4 and proposed autonomy tier T0–T4;
- allowed_tools (empty is valid);
- prohibited_actions;
- resource_limits with bounded concurrency, model calls, wall clock, context tokens, artifact bytes and EUR spend;
- created_at with timezone.

Optional:
- deadline with timezone;
- assumptions and open_questions;
- reserved_actions;
- requested work packages.

Do not place raw secrets, credentials, wallet data or private source bodies in the contract. The original Founder message remains in its authenticated channel; the contract carries only its correlation ID and hash.

## 3. Mandatory invariant fields

The compiler adds:
- schema_version;
- status READY_FOR_OWNER_REVIEW or HOLD_FOR_CLARIFICATION;
- contract_digest over canonical JSON;
- owner_approval_required = true;
- dispatch_permitted = false;
- authorization_effect = NONE;
- invariant prohibitions for T4, financial custody/execution, policy/permission mutation, unapproved Whetzy writes and unapproved paid infrastructure.

A READY_FOR_OWNER_REVIEW contract is not approved, dispatched, or guaranteed to have eligible agents. It simply has enough structured information for the next policy/team/plan proposal.

## 4. HOLD conditions

The contract must remain HOLD_FOR_CLARIFICATION when:
- material open_questions remain;
- a reserved T4/external/irreversible action is requested;
- the requested autonomy tier is T4;
- budget or spend ceiling is above EUR 0;
- reserved action/tool/permission requirements have not been separately granted;
- required information is absent or ambiguous.

The v1 builder rejects malformed required data and returns HOLD only for well-formed but unresolved requests. It must not infer approvals from assumptions, prior chats or JARVIS model output.

## 5. Resource envelope

Resource units are bounded, explicit and non-authorizing:
- max_parallel_tasks;
- max_model_calls;
- max_wall_clock_seconds;
- max_context_tokens;
- max_artifact_bytes;
- max_eur_spend.

Defaults remain small and max_eur_spend defaults to 0. Increasing a ceiling is not permission to spend; a positive EUR ceiling forces HOLD until an independently validated Owner budget grant exists. No paid resource is provisioned by contract creation.

## 6. Integration sequence

1. Founder Direct Line authenticates FGT and retains the original request.
2. JARVIS interpreter produces proposed fields and declares uncertainty.
3. Deterministic builder validates fields and hashes MissionContract.
4. JARVIS displays the contract plus assumptions, unanswered questions, resource envelope and digest.
5. The existing policy and MissionPlanDispatcher validate department/compartment/skills/clearance and produce the task DAG.
6. FGT reviews and approves the exact plan digest through the canonical OwnerSessionAuthority route.
7. Only then may dispatcher queue tasks; contract status itself never triggers dispatch.

## 7. Definition of done

- Deterministic canonical digest and schema version.
- Validation and negative tests for malformed fields, duplicate identifiers, secrets, budget, reserved actions and open questions.
- No database/network/provider/ledger side effects.
- Existing mission dispatcher remains the sole dispatch authority.
- Contract data can be safely stored without copying the Founder message body.

 
## 8. Implementation status — evolution branch 2026-11-29

A deterministic pure builder is now implemented as `build_mission_contract()` in `src/wi/agent_operating_system.py`, with regression tests in `tests/test_agent_operating_system.py`.

Implemented validations and invariants:
- bounded identifiers, objective, title, department and compartment;
- original Founder request correlation ID plus SHA-256 only; no raw request body in MissionContract;
- explicit non-empty scope_in and scope_out;
- unique deliverable identifiers, bounded acceptance criteria and explicit global acceptance tests;
- data class PUBLIC/INTERNAL/CONFIDENTIAL/RESTRICTED and risk R0–R4 validation;
- autonomy tier T0–T4 validation;
- wildcard tool grants rejected;
- resource ceilings bounded and EUR spend preserved without rounding (including positive sub-cent amounts);
- non-zero EUR spend, T4, reserved actions and open questions produce HOLD;
- invariant prohibitions, Owner approval requirement, no-dispatch bit, authorization_effect NONE and deterministic digest.

**Not implemented by this builder:** natural-language interpretation, live Founder Direct Line route integration, database persistence, PolicyEngine evaluation, team candidate retrieval, model/provider calls, MissionStore creation or task dispatch. The caller must provide structured fields. This is a safe preparation primitive, not a fully autonomous JARVIS workflow.

Regression cases are AUTHORED / NOT EXECUTED. The builder is not yet a registered route or a production service. MissionPlanDispatcher remains the only task dispatch authority.

 
## 9. Founder Direct Line API proposal — next integration contract

The intended endpoint is `POST /api/owner/jarvis/mission-contract/propose`.

Required envelope:
- `founder_request_id`: exact message ID already present in the authenticated Founder Direct Line;
- `proposal`: object containing only the structured v1 fields described above (never the request body or a claimed authority grant).

Processing:
1. Existing Owner authentication resolves the token.
2. The service independently verifies the coordination principal is the configured constitutional Owner FGT.
3. It reads the exact stored coordination message by ID and verifies it was sent by FGT. It uses the message's stored payload SHA-256; it never trusts a caller-supplied request hash.
4. It derives a deterministic proposal mission ID from the source request ID.
5. The pure builder validates the structured proposal and produces the contract.
6. ExecutiveAuthority records the permitted JARVIS action `DRAFT_PLAN / PREPARE` against the request/contract digests. This is a mandate audit check, not an execution or authority grant.
7. The service returns the structured proposal and digest to FGT. No MissionStore insert, task creation, dispatcher call, runtime call, provider call or external delivery occurs.

Failure behavior:
- unknown message, non-Owner sender, invalid source hash, wrong principal or revoked Owner session: deny;
- malformed contract fields: HTTP 400;
- missing prepared authority/runtime service: HTTP 503;
- request not found: HTTP 404;
- mission contract status HOLD: return HOLD; do not dispatch;
- READY_FOR_OWNER_REVIEW: still requires a separate plan proposal/Owner approval through the existing canonical dispatcher.

This route is a preview API. It does not interpret arbitrary natural language. That remains a separate untrusted-input/LLM-assisted feature and must preserve citations, assumptions, and an explicit human review step.

 
## 10. API implementation status — 2026-11-29

The proposal service and endpoint are now implemented on the evolution branch:
- `src/wi/jarvis_mission_contracts.py` — `JarvisMissionContractService.prepare()`;
- `src/wi/mission_control.py` — `POST /api/owner/jarvis/mission-contract/propose`.

The service requires the configured Owner identity FGT, reads the exact source message from the same canonical CoordinationFabric database, recomputes the full canonical message payload digest, rejects changed content or a non-Founder sender, creates a deterministic mission proposal ID, builds the contract, and records the allowed `DRAFT_PLAN / PREPARE` mandate check through ExecutiveAuthority.

HTTP result handling: malformed proposal 400; missing Founder request 404; source integrity conflict 409; non-Owner or denied mandate 403; missing executive authority 503.

The service creates no MissionStore record and does not invoke MissionPlanDispatcher, RuntimeHost, ModelGateway or provider adapters. Its only write is the pre-existing append-only ExecutiveAuthority audit check. A successful response is an Owner-review proposal, never a dispatch confirmation.

Regression tests exist in `tests/test_jarvis_mission_contracts.py`, but remain AUTHORED / NOT EXECUTED. This API still expects structured fields and does not interpret free-form Founder text.

 
### Source verification precision
The implementation requires an authenticated current FGT Owner session, a Founder Direct Line message whose stored sender is FGT and recipient is JARVIS, a mandatory stored payload digest matching the canonical message payload, exactly one corresponding `coordination.message_sent` ledger record, matching event metadata, and a valid full EventLedger hash chain on the same SQLite read snapshot. The pure builder itself always marks source verification false; only the authenticated service changes it to true.

The EventLedger chain provides tamper-evident audit integrity and actor attribution. It is not a cryptographic signature of actor identity and is not, by itself, an authentication mechanism. Identity comes from the current Owner session and the trusted CoordinationFabric send path; the ledger provides correlated provenance/integrity evidence. A chain failure or missing/mismatched source record fails closed.


## 11. Contract-to-plan bridge implementation — 2026-11-29

The authenticated bridge is now available as `POST /api/owner/jarvis/mission-plan/propose`. It accepts the existing source-bound MissionContract fields plus a structured task DAG. It does not interpret natural language.

Before persistence, the bridge:
- requires FGT-authenticated Founder Direct Line provenance from the existing MissionContract service;
- requires the department/compartment pair to match the canonical dispatcher map;
- requires plan mission ID and objective to match the contract;
- rejects any task whose data classification or risk exceeds the contract ceiling;
- requires every global acceptance test and every deliverable acceptance criterion to appear in the task acceptance criteria;
- computes a conservative ready-frontier upper bound and rejects DAGs that exceed `max_parallel_tasks`.

A valid plan is persisted by the canonical MissionPlanDispatcher with the complete normalized contract snapshot. The canonical plan digest covers both the task DAG and contract snapshot. Response state is `PLAN_AWAITING_OWNER_APPROVAL`, `dispatch_permitted=false`, `execution_started=false`.

A contract with HOLD conditions returns without persisting a mission. Approval and queueing remain separate calls through the existing Owner-session-bound MissionPlanDispatcher.

**Runtime budget limitation:** the bridge enforces the task-DAG parallelism ceiling at proposal time. It does not yet enforce `max_model_calls`, `max_wall_clock_seconds`, `max_context_tokens`, or `max_artifact_bytes` across runtime execution. Those remain explicit AOS-7/AOS-10 acceptance items; a stored ceiling is not represented as an active runtime quota.


## 12. Task-level scope, deliverable and tool enforcement — 2026-11-29

For contract-to-plan compilation, each submitted task must include bridge metadata:
- `scope_ref`: exact string reference to one `scope_in` item; references to `scope_out` are prohibited;
- `deliverable_refs`: non-empty unique references to existing contract deliverable IDs.

The bridge removes these compiler-only fields before invoking `build_plan`, then stores the mapping inside the canonical plan document. All deliverables must be mapped, all deliverable-specific acceptance criteria must be met by tasks mapped to that deliverable, and all global acceptance tests must appear in task criteria. `scope_in` and `scope_out` must be disjoint.

The plan's immutable canonical JSON digest includes these bindings. MissionPlanDispatcher creates database triggers to prevent post-proposal plan-content changes or deletion, then still verifies the plan SHA-256 and proposal EventLedger chain at dispatch.

For contract-bound missions, AgentRuntime enforces `allowed_tools` against the persisted contract after validating the plan/contract digests and `DISPATCHED` lifecycle state; the check is repeated at the final pre-adapter boundary. Empty list means no tools. This complements, and does not replace, the existing PolicyEngine's per-action grants and resource budgets.
