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
