# WI Agent Runtime, Model Adapter and Prompt-Loop Reality Audit — Batch 11

**Date:** 2026-11-26  
**Implementation baseline:** PR #14 branch `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Prompt protocol baseline:** audit branch `audit/wi-code-reality-and-closure-plan`, protocol SHA `7552214f5a20b07a91186539bcdc7d69aa74cccf`  
**Scope:** runtime kernel, provider/model gateway, activation config/runbook and engineering prompt loop. Read-only inspection.

## 1. Runtime kernel: real, but one-shot rather than autonomous GPT loop

`src/wi/runtime.py` implements a substantial authenticated execution kernel:
- HMAC runtime sessions bound to registered agent identity, runtime version, nonce, expiry and durable revocation state;
- agent and session revocation, key rotation and stale-key rejection;
- task claim bound to assigned agent, department and required skill;
- model selection through evidence-bearing ModelGateway;
- provider adapter and data-class enforcement;
- bounded prompt/context (24 KiB), output tokens (1–4096), provider daily quota and optional resource budget reservations;
- ACL-filtered retrieval of context marked as untrusted evidence, not instructions;
- cancellation checkpoints;
- tool execution through host-registered ToolDefinition plus exact policy grants, idempotency and uncertain-outcome protection;
- content-addressed artifacts, output persistence and AWAITING_REVIEW;
- independent review by a different principal with audit/independent-review skill;
- controlled retry after rejection and no automatic replay of uncertain tool outcomes.

**Reality:** this is a genuine task execution kernel, not just documentation. It can execute one task request and can execute a bounded parallel set of assigned tasks using its existing API. It does not implement a general multi-step GPT agent loop that autonomously plans, selects tools, observes tool results, reasons again and continues until a goal is met. No such plan→tool→observation→reason loop was found in the inspected production runtime.

**Closure:** keep the existing one-shot task mode as the safe baseline. If a multi-step agent loop is required, implement a separate capability with structured plan/action/observation state, per-step policy re-evaluation, task-lease binding, cancellation, strict step/iteration/token/time/compute ceilings, tool schemas, untrusted tool-output handling, durable checkpointing, retry/compensation semantics and independent final review. Never let the model author or approve its own permissions.

## 2. RUNTIME-01 — Empty principal manifest does not raise; it returns a non-executable prepared host

**Evidence:** `config/runtime_principals.json` contains an empty `principals` list. In `build_runtime_host`, enabled entries are validated; with no entries, `principals=[]`, `agent_execution_ready=False`. If no model adapters are configured, `provider_execution_ready=False`, and `worker_execution_ready=False`; no worker pool is constructed. The factory still assembles and returns `status="PREPARED_NOT_STARTED"`.

**Document conflict:** `OWNER_ACTIVATION_RUNBOOK.md` line 51 says “The host factory refuses an empty manifest ... or missing free model adapter.” This is not the inspected factory behavior. The factory refuses invalid enabled principals/credentials/assessment evidence, but an empty list and an empty model adapter set result in a prepared, non-executable host rather than a construction exception.

**Risk:** the runbook overstates validation behavior and an operator could misinterpret successful construction as proof that a pilot is ready.

**Closure:** change the runbook to say that empty manifest/no adapter produce a prepared host with `agent_execution_ready=false`, `provider_execution_ready=false`, `worker_execution_ready=false`, `worker_supervisor=null`. Add a build-runtime-host integration test for empty manifest, no adapters, one valid principal/no adapters, adapters/no principal and fully eligible principal+adapter+protected storage.

## 3. RUNTIME-02 — Owner identity mismatch in activation runbook is a hard failure

**Evidence:** `runtime_host.py` defaults `WI_OWNER_ID` to `FGT` and `validate_runtime_owner_identity` rejects any configured value other than `FGT`. `tests/test_runtime_host.py` explicitly asserts that `owner` is rejected. The runbook tells PowerShell users to set `WI_OWNER_ID="owner"`.

**Reality:** following the runbook exactly causes RuntimeHost construction to raise `RuntimeHostUnavailable`. The tests and runtime agree with each other; the runbook is stale.

**Closure:** update the runbook's command to `$env:WI_OWNER_ID = "FGT"`, and scan every script, config, docs example and test fixture for inconsistent Owner IDs. Preserve lower-case `owner` only in isolated legacy/test fixtures that explicitly do not represent the current FGT identity.

## 4. RUNTIME-03 — Provider adapter code exists, but model catalog and runtime principals are deliberately disabled

**Evidence:**
- `src/wi/providers.py` contains fixed-host OpenAI-compatible HTTPS adapters, Gemini/Groq/OpenRouter and loopback Ollama support, bounded transport, no redirects, response limits, cancellation and public-data defaults.
- `configured_model_adapters` only constructs adapters when catalog entries are explicitly `enabled=true` and `available=true`, and credentials are available (except local Ollama).
- `config/model_catalog.json` has candidates disabled/unavailable with unverified quota/terms/benchmark evidence.
- `config/runtime_principals.json` has no active principals.
- `build_runtime_host` therefore reports no provider/agent/worker execution readiness on this default config.
- The model gateway requires evidence/terms/quota/benchmark and data-class compatibility; no paid fallback is intended.

**Reality:** provider transport implementation exists, but there is no active, verified provider/model/agent configuration in this baseline. Ollama support is code, not proof that Ollama is installed, a model is pulled, the endpoint responds or the selected model passes WI evaluation.

**Closure:** add a repeatable, opt-in local provider qualification procedure. Capture provider/model identity, endpoint reachability, actual terms/quota, retention/data-use review, benchmark dataset/version, output quality, latency, context limits, error/cancellation behavior and cost. Only then enable one PUBLIC-only model. Do not send personal Founder, customer, financial account, private Whetzy or confidential WI data to a provider without a separate approved data-processing route.

## 5. RUNTIME-04 — Activation runbook has additional sequencing ambiguity

The runbook says:
- Mission Control first queues messages to registered profiles, while agent replies/active worker sessions are not enabled until the authenticated agent inbox/runtime host is integrated;
- later, it describes a separate runtime host, explicit WorkerSupervisor start and fresh short-lived sessions.

This can be read as if Mission Control automatically starts the runtime, but it does not. The runtime factory returns PREPARED_NOT_STARTED and does not start worker loops. A trusted operator must explicitly start the host lifecycle and attach/start the approved supervisor. The default empty principal/model config cannot form a worker pool.

**Closure:** rewrite the runbook as a strict state transition:
1. Owner-only Mission Control available, no active agent execution.
2. Owner bootstrap and profile/assessment evidence.
3. Principal grant and approved model/provider qualification.
4. Runtime host prepared, readiness checks recorded.
5. Owner explicitly starts host lifecycle.
6. Only if `worker_execution_ready=true`, Owner attaches and starts WorkerSupervisor.
7. Monitor, revoke/stop, drain and recover with recorded evidence.
Do not describe a registered profile as an active agent.

## 6. PROMPT-01 — The 36-phase GPT prompt protocol is an engineering workflow, not an installed WI agent feature

`WI_AUTONOMOUS_GPT_PROMPT_LOOP_PROTOCOL.md` defines a reusable advanced prompt anatomy, roles, bounded repair loops, evidence handoff, no self-approval for high-risk changes and 36 prompt phases across the 12-wave program. It explicitly states:
- maximum three repair iterations per atomic package;
- the authoring implementer cannot independently approve high-risk work;
- no prompt may rewrite its own system prompt, security policy, approval rules or Owner authority;
- every loop has token/time/compute/file/change ceilings;
- a same-model sequential role switch is not independent review;
- no prompt phase can declare launch readiness without final P31–P36 evidence;
- the protocol is not the current WI production runtime and the runtime does not have the multi-step autonomous loop described above.

**Reality:** the prompt protocol is a strong documented operating method for GPT-assisted engineering, but it is not itself an orchestrator, queue, model session, durable workflow or active agent. It cannot run unattended solely because the markdown file exists.

**Closure:** keep the protocol as the prompt contract. Build an implementation toolchain (prompt registry, versioned templates, task queue, checkpoint store, tool allowlist, per-step authorization, evaluator, artifact evidence, retry budget and stop/approval gates) only as a separate approved engineering capability. Until then, execute prompts through the available engineering environment and record exact commit/evidence manually.

## 7. PROMPT-02 — Prompt loop acceptance requirements to make generated prompts autonomous but bounded

Each generated prompt should carry, as machine-checkable fields:
- prompt_id, version, wave/package/control IDs and target repository;
- pinned base SHA, allowed branch and explicit no-main policy;
- exact file/path allowlist and maximum changed-file/line scope;
- objective, prerequisites, source evidence and acceptance assertions;
- inspect-only vs implementation mode;
- authorized tools and denied tools;
- security/data-class/secret handling;
- token, time, compute and iteration ceilings;
- test commands and required raw outputs;
- independent auditor role and conflict-of-interest rule;
- stop conditions, escalation triggers and Owner approval requirement;
- rollback/recovery plan;
- evidence manifest with hashes, commit SHA, test results and unresolved risks.

The loop controller must re-read repository state after each implementation attempt, detect branch movement, verify the diff remains in scope, run the prescribed tests, request independent review, and write a handoff that another session can reproduce. It must not infer success from the model's narrative.

## 8. Required backlog

| ID | Priority | Work |
|---|---|---|
| RUNTIME-01 | HIGH | Correct runbook claim about empty principal/model config; add host factory integration matrix |
| RUNTIME-02 | HIGH | Correct Owner ID to FGT; search all activation examples and configs |
| RUNTIME-03 | HIGH | Qualify one local/public model/provider with current evidence before enabling |
| RUNTIME-04 | HIGH | Rewrite activation runbook as explicit non-automatic lifecycle |
| RUNTIME-05 | HIGH | Add end-to-end host→lifecycle→worker supervisor→task→review→shutdown test |
| RUNTIME-06 | HIGH | Verify encryption provider readiness, context/artifact ACLs, backup/restore and key rotation |
| PROMPT-01 | HIGH | Keep documented prompt protocol distinct from runtime capability |
| PROMPT-02 | HIGH | Define machine-readable prompt manifests and evidence schema |
| PROMPT-03 | MEDIUM | Implement a separately approved bounded GPT engineering loop, only if required |
| PROMPT-04 | HIGH | Ensure independent reviewer is a distinct identity and, for high-risk work, independent model/authority |

## 9. Status

- Runtime kernel: `IMPLEMENTED_FOUNDATION`
- Agent sessions/revocation/key rotation: `IMPLEMENTED_FOUNDATION`
- One-shot task execution and independent review: `IMPLEMENTED_FOUNDATION`
- Multi-step autonomous GPT/tool loop: `NOT_IMPLEMENTED`
- Provider adapters: `IMPLEMENTED_FOUNDATION`
- Active verified model/provider: `NONE_IN_DEFAULT_CONFIG`
- Active runtime principals: `NONE_IN_DEFAULT_CONFIG`
- Worker execution readiness on default config: `FALSE`
- Runtime host construction: `PREPARED_NOT_STARTED` (not equivalent to ready/operational)
- Prompt protocol: `DOCUMENTED_NOT_EXECUTED_AS_RUNTIME`
- Runbook Owner ID: `CONTRADICTS_RUNTIME`
- Empty-manifest statement: `CONTRADICTS_RUNTIME_FACTORY_BEHAVIOR`
- Tests: `AUTHORED_NOT_EXECUTED` in this audit.

No provider was called, no secret was read, no agent activated, no runtime host started and no test executed.
