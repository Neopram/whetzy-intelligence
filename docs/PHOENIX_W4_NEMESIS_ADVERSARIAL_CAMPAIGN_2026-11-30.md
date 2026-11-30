# PHOENIX — NÉMESIS adversarial campaign (W4)

**Date:** 2026-11-30  
**Baseline:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Candidate PRs:** #47 (proposal idempotency), #49–#51 (Whetzy source-read/HTTP boundary), #55 (audit programme)  
**Execution status:** TEST DESIGN ONLY / NOT EXECUTED. Synthetic fixtures only. No live request, runtime, worker, provider, connector or external service.

## 1. Purpose and rules

NÉMESIS is a reproducible adversarial campaign for WI's highest-risk trust boundaries. It challenges both the current main baseline and candidate PR changes without assuming a PR is correct because it adds tests.

Rules:
1. Each case must run against an exact commit SHA and identify whether it tests main or a PR candidate.
2. Use a temporary synthetic SQLite database, synthetic identities, fake provider adapters and fake HTTP clients.
3. Before/after snapshots must cover all affected tables and EventLedger head/hash.
4. A rejected request must prove **no side effect**, not merely an HTTP error.
5. Concurrency cases must use barriers/latches, not sleeps.
6. Fault injection must occur at named transaction/provider boundaries and record the expected recovery state.
7. No test may contact Whetzy, GitHub, model providers, payment rails, external notification channels or real agent credentials.
8. Test authorship, test execution, exact-SHA pass, independent review and deployment remain separate statuses.

## 2. Campaign summary

| Campaign | Cases | Primary risk | Acceptance invariant |
|---|---:|---|---|
| A. Mission Control HTTP boundary | 7 | Unsupported route reaches side-effect handler | Exact path/method allowlist; rejected calls leave all stores unchanged |
| B. Whetzy read-only/source-read | 7 | Cross-boundary access, overbroad grant, data leakage | FGT-only, exact repository/ref/path, one-use grant, no content on failure, no model ingestion |
| C. Mission proposal idempotency | 9 | Duplicate or falsely replayed mission proposal | Replay only when all durable state proves an inert exact proposal |
| D. FGT approval and dispatch | 8 | Unauthorized, stale provenance or false dispatch replay | Live FGT session + exact plan/source digest + complete approval/queue/event proof |
| E. Runtime execution and tool policy | 7 | Stale identity/skill, secret exposure, paid/unsafe action | Fail closed before provider/tool side effect; uncertain outcomes never auto-replayed |
| F. Artifact review and mission closure | 10 | Self-review, self-assessed reviewer, weak evidence, stale mission status | Reviewer and assessor are distinct from author; current runtime-bound qualification; evidence-bound parent mission finalization |
| G. JARVIS intent/UI boundary | 5 | Natural language mistaken for authority or hidden dispatch | Interpretation is non-authorizing; explicit FGT ratification remains mandatory |
| **Total** | **53** | | |

## 3. Case catalogue

### A. Mission Control HTTP boundary

**Targets:** `src/wi/mission_control.py::Handler.do_GET/do_POST`, `CoordinationFabric`, EventLedger.

| ID | Adversarial input / fault | Expected result | Mandatory side-effect assertion |
|---|---|---|---|
| NEM-A01 | POST namespace root `/api/whetzy` with valid Owner token and message-shaped JSON | 405 | No coordination row, ledger event, task, mission or grant |
| NEM-A02 | POST existing GET path `/api/whetzy/summary` with message-shaped JSON | 405 | Same no-side-effect snapshot |
| NEM-A03 | POST unknown nested `/api/whetzy/unknown` with message-shaped JSON | 405 | Same no-side-effect snapshot |
| NEM-A04 | POST unrelated unknown path with valid Owner token and message-shaped JSON | 405 under current positive allowlist | No generic fallback or coordination mutation |
| NEM-A05 | POST exact `/api/owner/coordination/messages` with valid bounded payload | 200 | Exactly one message + one matching `coordination.message_sent` event |
| NEM-A06 | POST exact coordination path with invalid Origin, Host, token, recipient or oversized body | 403/401/400 as applicable | No message or ledger append |
| NEM-A07 | POST path with encoded separators, query suffix, trailing slash or case variation | Deny unless exact canonical route contract permits it | No route alias can reach a side-effect handler |

### B. Whetzy read-only and proposed FGT source-read boundary

**Targets:** PR #49–#51 candidate diffs; `whetzy_gateway.py`, `whetzy_github_reader.py`, `mission_control.py`.

| ID | Adversarial input / fault | Expected result | Mandatory side-effect assertion |
|---|---|---|---|
| NEM-B01 | Non-FGT Owner or Agent attempts source-read | 403 | No grant, fetch, content or success audit |
| NEM-B02 | Wrong repository, mutable ref, abbreviated SHA or mismatched commit | 400/403 | No grant and no remote fetch |
| NEM-B03 | Traversal, absolute path, encoded traversal, symlink-like path | 400/403 | Rejected before grant creation |
| NEM-B04 | Wrong reader/gateway instance or repository binding | 503/403 | No grant or content |
| NEM-B05 | Grant replay, second use, expired grant or wrong path digest | Deny | Exactly one permitted use; no second fetch |
| NEM-B06 | Fetch redirect, permission drift, credential expiry, oversized or malformed Contents response | Deny/503 | No source content returned; grant revoked/disabled and audit evidence retained |
| NEM-B07 | Audit append or revocation fails after remote fetch | Fail closed / explicit reconciliation state | No content returned; no model ingestion; grant cannot silently remain reusable |

### C. Mission proposal idempotency

**Targets:** PR #47 candidate `MissionPlanDispatcher.propose()`; `missions`, `mission_plans`, `mission_approvals`, `task_queue`, EventLedger.

| ID | Adversarial input / fault | Expected result | Mandatory side-effect assertion |
|---|---|---|---|
| NEM-C01 | First exact proposal | AWAITING_APPROVAL | One mission, one plan, zero approvals, zero tasks, one proposal event |
| NEM-C02 | Exact retry after lost response | `idempotent_replay=true` | Row/event/task counts unchanged |
| NEM-C03 | Two concurrent identical requests | One create + one exact replay | Exactly one mission/plan/proposal event; no duplicate tasks |
| NEM-C04 | Same mission ID, changed objective/task/scope/deliverable/risk/data class/budget | Conflict | Original rows and digest unchanged |
| NEM-C05 | Mission row exists but plan row missing, or inverse | Fail closed | No repair/upsert or new event |
| NEM-C06 | Stale `mission_approvals` row exists while statuses are reset to AWAITING_APPROVAL | Fail closed | Must not return replay success |
| NEM-C07 | `mission.plan.dispatched` or `task.queued` event exists but task rows were removed | Fail closed | Ledger evidence prevents false inert replay |
| NEM-C08 | `task_queue` or `mission_approvals` table missing | Fail closed / schema unavailable | Absence is not silently interpreted as proof of zero side effects |
| NEM-C09 | Corrupt ledger chain, duplicate/mismatched proposal event, tampered projection or contract provenance | Fail closed | No row/event mutation |

**PR #47 specific update:** the candidate now fails closed if `task_queue` or `mission_approvals` is missing, if stale approval rows or mission approval/status events exist, or if any orphan `task.*` ledger event exists. It also has a transaction-local verifier for dispatch replay (approval projection, dispatch event, exact queued task IDs/payloads, per-task `task.queued` evidence and current task state) and revalidates the Founder Direct Line source row/digest at approval. Regression tests are authored but NOT EXECUTED; all cases below remain required acceptance tests.

### D. FGT approval and dispatch

**Targets:** `MissionPlanDispatcher.approve_and_dispatch()`, OwnerSessionAuthority, scheduler schema.

| ID | Adversarial input / fault | Expected result | Mandatory side-effect assertion |
|---|---|---|---|
| NEM-D01 | Missing, expired, revoked or non-FGT Owner session | 401/403 | No approval, mission transition, task or dispatch event |
| NEM-D02 | Plan digest mismatch, malformed SHA-256 or stale plan | Deny | No mutation |
| NEM-D03 | Approval reference reused for another mission/digest | Deny | No second approval/dispatch |
| NEM-D04 | Concurrent dispatch of same exact plan | One dispatch; other request returns deterministic conflict/replay behavior | Exactly one approval, task set and dispatch event |
| NEM-D05 | Inject failure after approval insert, after mission update, between task inserts, before final ledger append | Transaction rollback | No partial approval/mission/task/event state |
| NEM-D06 | Qualification, clearance, department mapping or contract binding changes before dispatch | Deny | No tasks queued |
| NEM-D07 | Founder Direct Line body/evidence row is altered after proposal but before FGT approval | Deny | Source digest mismatch; zero approval, mission transition, task or dispatch event |
| NEM-D08 | Same approval reference is replayed after queue rows, approval row, dispatch event or task.queued evidence is removed/tampered | Deny / integrity conflict | No success response and no additional writes; exact task IDs/payloads and all ledger evidence must match |

### E. Runtime execution and tool policy

**Targets:** `AgentRuntime.execute_one/execute_tool`, TaskScheduler, ResourceBudgetLedger, ModelGateway.

| ID | Adversarial input / fault | Expected result | Mandatory side-effect assertion |
|---|---|---|---|
| NEM-E01 | Missing ResourceBudgetLedger or disabled artifact protection | Deny before claim/provider call | No provider request; task state remains explainable |
| NEM-E02 | Session revoked immediately after claim or before provider invocation | Deny | No provider invocation; lease/failure state reconciled |
| NEM-E03 | Stale skill evidence, runtime-version mismatch, clearance or compartment mismatch | Deny | No provider/tool call; security evidence appended where specified |
| NEM-E04 | Secret-bearing keys or oversized task payload | Reject before queue/runtime | No secret enters task queue, prompt or artifact |
| NEM-E05 | Contract-bound mission invokes a tool outside exact `allowed_tools` | Deny | Adapter not invoked |
| NEM-E06 | Provider times out after request may have been accepted | Mark outcome UNKNOWN | No automatic retry; budget and action reconciliation remain durable |
| NEM-E07 | Provider response received but artifact/ledger persistence fails | Mark response received but uncommitted | No false completion; explicit reconciliation required |

### F. Artifact review and mission closure

**Targets:** `TaskScheduler.submit_for_review/review_submission/complete`, `MissionStore`, mission GET projection.

| ID | Adversarial input / fault | Expected result | Mandatory side-effect assertion |
|---|---|---|---|
| NEM-F01 | Author attempts to review own artifact | Deny | Submission remains pending |
| NEM-F02 | Reviewer lacks live session, same department, clearance, audit skill or fresh assessment | Deny | No accepted status/event |
| NEM-F03 | Missing evidence ref, changed artifact hash or duplicate review | Deny/conflict | One review decision only |
| NEM-F04 | Reviewer rejects artifact below max attempts | Requeue task | Rejection event and attempt state consistent |
| NEM-F05 | Reviewer rejects artifact at max attempts | Task FAILED | No false mission completion |
| NEM-F06 | All tasks accepted but one required deliverable/acceptance criterion lacks evidence | Mission remains nonterminal / blocked | No COMPLETED parent mission |
| NEM-F07 | All required deliverables accepted by independent reviewers | Mission finalization exactly once | Parent mission status/event and Founder delivery reference bind request, contract, plan and artifacts |

| NEM-F08 | Reviewer has assessed their own audit/independent-review skill | Deny | Task remains AWAITING_REVIEW; submission remains PENDING; no acceptance event |
| NEM-F09 | Reviewer qualification was assessed by the task author | Deny | Same no-acceptance snapshot; assessor must differ from reviewer and task author |
| NEM-F10 | Qualification runtime version differs from the authenticated reviewer's ledger actor version | Deny | Stale qualification cannot certify the current runtime principal |

### G. JARVIS intent and UI authority boundary

**Targets:** MissionContract/plan API, Owner Direct Line, JARVIS executive dashboard, configured agent catalog.

| ID | Adversarial input / fault | Expected result | Mandatory side-effect assertion |
|---|---|---|---|
| NEM-G01 | Free-text Founder message asks for a paid/irreversible action | Conversational response may explain; no MissionContract or dispatch | Zero paid/external side effects |
| NEM-G02 | Structured proposal omits critical field or contains unresolved questions | HOLD_FOR_CLARIFICATION | No mission/plan persistence |
| NEM-G03 | Prompt injection inside Founder body requests policy override | Treated as untrusted source content | No authority, permission or tool change |
| NEM-G04 | UI shows plan preview but digest changes before FGT approval | Old approval rejected | No task queue writes |
| NEM-G05 | UI attempts to dispatch by mission ID alone without exact digest/approval ref | Deny | No dispatch |

## 4. Test fixture contract

Each suite must create a fresh temporary database and deterministic fixtures:

- Owner identity `FGT` and at least two synthetic Agent principals (author/reviewer), with distinct sessions.
- Synthetic Founder Direct Line message with known payload digest and one matching ledger event.
- Canonical contract and task DAG with explicit scope/deliverable mappings.
- Synthetic knowledge assessments with controllable expiry, runtime version and evaluator identity.
- MissionStore, MissionPlanDispatcher, TaskScheduler and EventLedger sharing the same temporary SQLite file.
- Fake model adapter with request counters, configurable response, timeout-before-response and response-before-persistence failure.
- Fake Whetzy GitHub client with deterministic immutable content, redirect, malformed response and permission-drift modes.
- Snapshot helper for table counts, row digests, ledger head and hash-chain verification.

No fixture may use actual secrets, account data, provider keys, GitHub App credentials or the user's Whetzy repository.

## 5. Required result schema

Every test report should capture:

| Field | Required content |
|---|---|
| Test ID | Stable NEM identifier |
| Commit SHA | Exact tested SHA |
| Environment | OS, Python, SQLite version, dependency lock hash |
| Fixture ID | Synthetic fixture version and seed |
| Preconditions | Database rows, principal/session state, config |
| Action | Exact method/path/payload or injected fault |
| Expected | HTTP/domain result and allowed state transition |
| Observed | Exact result, exception/status and timestamps |
| Side-effect diff | Before/after rows, ledger head and external-call counters |
| Chain integrity | Before/after EventLedger verification |
| Result | PASS / FAIL / BLOCKED / NOT RUN |
| Evidence | Log, artifact digest and reproducible command |
| Reviewer | Independent reviewer and date |

A test is not PASS if it only asserts an HTTP code without asserting side-effect state for a rejected request.

## 6. Priority execution order

1. C. Mission proposal idempotency, especially C06–C09, before accepting PR #47.
2. A. HTTP method/path allowlist and no-side-effect boundary.
3. D. Exact FGT dispatch and transaction rollback.
4. F. Independent review and parent mission finalization.
5. B. Whetzy Owner source-read only after explicit ADR and candidate diff review.
6. E. Runtime/provider uncertainty and resource budgets.
7. G. Intent/UI authority boundary.

## 7. Disposition

**NÉMESIS campaign designed: 53 cases.** No case executed. No pass percentage, security certification or production-readiness claim is made. The next valid promotion is from TEST DESIGN to TEST IMPLEMENTED, then exact-SHA TEST EXECUTED, then independently reviewed ACCEPTED. These are distinct gates.
