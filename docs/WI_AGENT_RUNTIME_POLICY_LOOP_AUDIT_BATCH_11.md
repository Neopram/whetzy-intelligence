# WI Agent Runtime, Tool-Calling and Policy Reality Audit — Batch 11

**Date:** 2026-11-26  
**Code baseline:** PR #14 implementation branch at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Scope:** PolicyEngine, AgentRuntime, RuntimeHost tool registration, Mission Control call paths and prompt-loop distinction. Read-only inspection.

## 1. What is implemented

### Deterministic policy foundation
`src/wi/policy.py` implements:
- default-deny exact grants bound to agent, mission, compartment, resource and operation;
- positive call quota and expiry checks;
- prohibited/unknown R5 and FGT-reserved action marker denial;
- R3/R4 exact-action approval bound to action digest, target, scope, payload digest, amount/quantity caps, one-time nonce and approver session nonce;
- verification that the approving Owner session remains unexpired and unrevoked;
- append-only policy audit and ledger append in the same SQLite transaction;
- legacy actor-ID grant/revoke/approval methods explicitly disabled.

This is a strong deterministic policy foundation.

### Runtime execution foundation
`src/wi/runtime.py` implements:
- HMAC agent sessions with expiry and revocation;
- mission/task scheduling and fenced leases;
- bounded one-task model generation;
- model/data-class/resource-budget checks;
- encrypted artifact persistence and independent review;
- idempotent tool action records and uncertain-outcome blocking;
- bounded parallel execution and mailbox replies.

### Tool registry
`build_runtime_host` starts with `tools={}`. It registers only one optional tool, `public-web-research`, and only if `research_provider_catalog.json` marks Tavily ENABLED. In the inspected config Tavily is disabled and the knowledge-source allowlist is empty, so the active tool registry is empty.

## 2. AGT-01 — AgentRuntime is currently a one-shot task generator, not a GPT tool-calling loop

**Evidence**
- `AgentRuntime.execute_one` selects one model, calls `adapter.generate(...)` once, validates returned text, stores one artifact and submits it for independent review.
- It does not parse a structured tool-call response, plan multiple steps, call `execute_tool`, inspect tool results, continue reasoning or produce a final multi-step completion.
- `generate_mailbox_reply` is also one model call and returns one reply.
- `WorkerSupervisor` can repeat bounded task opportunities when explicitly started, but each task still uses the one-shot `execute_one` path.
- `RuntimeSupervisor` is Owner-invoked and bounded; it is not an autonomous GPT planning loop.
- The model adapter contract returns text/usage/citations, not a structured tool-call protocol.

**Reality:** WI has a bounded model-task execution kernel and a separate tool-execution method, but not an integrated autonomous plan/act/observe/reason GPT loop. The documented 36-phase prompt protocol is an engineering workflow for GPT-assisted repository work; it is not implemented as the production WI agent runtime.

**Closure:** if a runtime agentic loop is desired, design it as a separate explicit capability:
1. structured model response schema (final / tool_call / clarification / blocked);
2. server-owned tool registry and schema validation;
3. session-verified identity and exact mission/task binding;
4. deterministic policy authorization before every tool call;
5. idempotency, cancellation, bounded steps/tokens/time/cost;
6. tool result treated as untrusted evidence and fed back as data, never instructions;
7. maximum step count and loop detection;
8. independent review before final artifact acceptance;
9. full trace and per-step audit evidence;
10. Owner gate for all R3/R4 or reserved actions.
Keep the current one-shot mode as a safe fallback.

## 3. AGT-02 — Tool execution method is not connected to Mission Control or task loop

**Evidence**
- `AgentRuntime.execute_tool` exists in `runtime.py`.
- The inspected `mission_control.py` contains no call to `execute_tool` and no `/api/agent/tools/execute` route.
- `execute_one` does not call `execute_tool`.
- No LLM tool-call parser or dispatcher is present in the inspected provider response contract.
- RuntimeHost has no external tool-registry injection parameter; it builds an empty dict and adds only optional Tavily.

**Reality:** `execute_tool` is a callable internal method, not a complete agent tool API or active autonomous tool loop. With current configuration, the registry is empty and no agent can execute a tool through the normal Mission Control flow.

**Closure:** do not expose a generic tool endpoint until the full tool-call protocol, strict schema, FGT/Agent authorization, compartment binding and replay/failure model are designed. Add one narrowly scoped read-only tool first and test it end-to-end before expanding.

## 4. AGT-03 — R3/R4 approval creation is not wired into execution

**Evidence**
- `PolicyEngine.approve_action_authenticated` creates a one-time approval and returns `approval_ref`, `nonce`, action digest and approver session reference.
- No call to `approve_action_authenticated` exists in Mission Control, RuntimeHost or AgentRuntime outside the policy module/tests.
- No Owner API route creates a policy exact-action approval.
- `AgentRuntime.execute_tool` constructs `Action` without `approval_ref`, `approval_nonce`, `target_id` or `scope`; it cannot carry the exact approval required by `PolicyEngine.authorize` for R3/R4.
- The runtime action API has no parameters for these fields.

**Reality:** direct PolicyEngine unit tests demonstrate exact-action approval, but the application path cannot create and consume an R3/R4 approval. Current runtime tool execution is effectively limited to R0–R2 actions, and only if a capability grant/tool exists. Reserved actions remain non-delegable.

**Closure:** keep R3/R4 blocked until a separate Owner-authenticated approval route and immutable approval handoff are implemented. Bind approval to exact agent, mission, tool, operation, target, scope, canonical payload digest, numeric limits, expiry and nonce. Never accept approval fields from model-generated payload without server-side Owner verification.

## 5. AGT-04 — Capability grants lack bounded lifetime and automatic lifecycle revocation

**Evidence**
- `grant_authenticated` validates that expiry is in the future but does not impose a maximum TTL or maximum `max_calls`.
- The grant record does not store a runtime-version/tool-schema digest or Owner session nonce.
- No call site to `revoke_authenticated` exists in Mission Control, RuntimeHost or AgentRuntime.
- No observed hook automatically revokes grants on task completion, mission closure, agent suspension, model/runtime change or kill switch.
- Policy documentation says access should be revoked on task completion/model change/anomaly/agent suspension and unused grants should expire.
- Current policy tests intentionally create grants expiring in 2099, proving the implementation permits very long-lived grants.

**Reality:** grants are exact in identity/mission/compartment/resource/operation and bounded by max calls, but their time horizon is effectively Owner-selected with no hard cap; lifecycle revocation is manual and not integrated.

**Closure:**
1. impose an Owner-configured maximum TTL by risk class (shortest for R2/R3; R4 requires one-time approval and session binding);
2. cap max_calls and validate ID lengths;
3. bind grants to principal/runtime version and tool-definition digest;
4. invalidate grants when agent/profile/runtime/tool schema/mission status changes;
5. revoke automatically at mission/task completion where intended;
6. add a reconciliation sweep for expired/invalid grants and ledger evidence;
7. keep explicit Owner revoke and global kill switch as immediate overrides.

## 6. AGT-05 — Runtime tool calls do not pass cooperative cancellation

`execute_tool` calls `definition.adapter.execute(input=input)` without a cancellation event or timeout contract. The task-generation path supports cooperative cancellation, but the separate tool method does not. No tool is currently enabled, so this is a latent integration gap rather than an observed live operation.

**Closure:** define adapter protocol with timeout, cancellation token, bounded input/output and explicit side-effect uncertainty. If a tool cannot be interrupted safely, persist its in-flight state and require manual reconciliation; never retry automatically.

## 7. AGT-06 — Tool authorization does not currently bind to a task lease

`execute_tool` authenticates the Agent session and checks a grant against mission ID, but its API accepts a caller-supplied `mission_id` rather than a scheduler task/lease token. It creates an idempotency record, but does not prove that the agent currently owns an active task lease for that mission. The current task-generation and tool-execution paths are separate.

**Closure:** if tools are integrated into task execution, require a scheduler-issued task ID and fenced lease token; derive mission ID from the leased task, not the caller. Bind policy decision, action request, budget reservation, tool result and audit event to the same task/run/correlation ID. Prevent an agent from reusing a mission grant outside its active task context.

## 8. AGT-07 — Policy test coverage does not cover grant lifecycle/TTL/tool integration

`tests/test_policy.py` contains 13 declared methods covering default deny, exact scope/quota, expiry, Owner authentication, R3/R4 exact approvals, nonce/target/scope, Decimal limits, reserved actions, Owner session revocation and R5 denial. It does not test:
- maximum grant TTL or maximum call count;
- automatic grant revocation on task/mission/agent/runtime change;
- grant binding to tool-definition digest;
- Mission Control grant/revoke/approval routes;
- R3/R4 approval propagation through `AgentRuntime.execute_tool`;
- task-lease binding;
- cancellation/timeout/uncertain tool side effects;
- empty tool registry behavior through HTTP/UI.

All 13 methods are NOT EXECUTED in this audit.

## 9. Required implementation order

1. Decide whether WI needs a runtime tool-calling loop now or only after the code-complete audit; do not imply it already exists.
2. Keep the tool registry empty by default and current providers disabled.
3. Add grant/revoke Owner API only after TTL, tool-version and lifecycle rules are defined.
4. Bind tool calls to scheduler task leases and exact mission.
5. Implement R0/R1 read-only tool path and end-to-end tests first.
6. Implement exact R3/R4 approval route and propagation only after independent security review.
7. Add cancellation, timeouts, idempotency, uncertainty reconciliation and per-step audit.
8. Keep reserved financial, custody, production, legal, ownership and signing actions FGT-only/non-delegable.

## 10. Status

- Deterministic policy engine: `IMPLEMENTED_FOUNDATION`
- Agent session authority: `IMPLEMENTED_FOUNDATION`
- One-shot task execution: `IMPLEMENTED_FOUNDATION`
- Worker/supervisor lifecycle: `IMPLEMENTED_BUT_DORMANT_BY_DEFAULT`
- Runtime tool registry: `EMPTY_WITH_CURRENT_CONFIG`
- Tool execution method: `INTERNAL_METHOD_NOT_INTEGRATED`
- R3/R4 approval: `POLICY_UNIT_TESTED_NOT_WIRED_TO_RUNTIME`
- Autonomous GPT tool-calling loop: `NOT_IMPLEMENTED`
- Test execution: `NOT_PERFORMED`

No source changes, tools, providers or external actions were enabled by this audit.
