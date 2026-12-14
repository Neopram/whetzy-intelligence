# PHOENIX — W2 route boundary and mission lifecycle review

**Repository:** Neopram/whetzy-intelligence  
**Inspected baseline:** main@d9b7c076606086d26bfb819629fb058b9ece387a  
**Review branch:** program/phoenix-adaptive-audit-2026-11-30  
**Mode:** remote source and PR diff inspection only  
**Tests/runtime:** NOT EXECUTED / NOT STARTED  
**Disposition:** provisional source findings; no production exploit or operational behavior is claimed.

## 1. Executive result

The first W2 pass confirms that three areas need to be reviewed as connected control paths rather than separate feature PRs:

1. Mission Control POST dispatch and Whetzy namespace isolation.
2. FGT-invoked Whetzy source retrieval, grant lifecycle and audit behavior.
3. JARVIS proposal creation, retry/idempotency and the missing intent-to-plan UI bridge.

No source changes on main were made. PRs #47 and #49–#51 remain separate, open Draft proposals and must be reviewed together where their control boundaries overlap.

## 2. Findings

### PHX-W2-07 — Whetzy POST namespace lacks an explicit early guard; fallthrough claim withdrawn

**Severity:** defense-in-depth / maintainability review; no demonstrated vulnerability  
**Evidence:** main@d9b7c076..., `src/wi/mission_control.py::Handler.do_POST`, especially lines 2193–2203 and 3152–3177 (line numbers at inspected baseline).

The first PHOENIX draft incorrectly inferred that an unsupported `POST /api/whetzy/...` could reach the generic coordination-message fallback. A complete control-flow review disproves that claim:

1. `do_POST()` rejects KnowledgeStore POSTs early (around line 2201).
2. The preceding explicit Agent routes each either handle the request and return or continue.
3. Before Owner token parsing and the generic fallback, the handler checks `request_path not in { ... }` against a positive allowlist of Owner mutation routes (around line 3152). A path absent from that set receives `405 Mutation is not exposed` and returns.
4. `/api/whetzy` and all `/api/whetzy/*` paths are absent from that allowlist on current main.
5. The generic `recipient_id` / `subject` / `body` fallback is therefore reachable only for an allowlisted route that has no earlier dedicated branch; the intended route is `/api/owner/coordination/messages`.

**Corrected finding:** current main already denies unsupported Whetzy POST paths through the general positive allowlist. No source evidence supports the earlier claim that an unknown Whetzy path can be interpreted as a coordination message. The earlier PHX-W2-07 vulnerability wording and any implied exploitability are withdrawn.

**Why an explicit namespace guard may still be useful:** a dedicated early `/api/whetzy` 405 guard would make the read-only contract locally obvious, protect against future broadening or reordering of the generic allowlist, and provide a clear regression boundary. That is defense-in-depth and code clarity, not a fix for a demonstrated current-main fallthrough.

**PR disposition:** PR #50's explicit guard should be reviewed as defense-in-depth, not as remediation of a confirmed current-main exploit path. PR #51 needs its exact source-read exception reviewed against the current positive allowlist. #50 and #51 overlap in the dispatcher and must not be merged unchanged together. Any accepted change should preserve: unsupported Whetzy POST → 405; unrelated unsupported POST → 405 under current main's positive allowlist (do not claim 404 unless the selected patch intentionally changes that contract); only exact documented routes reach side effects.

**Acceptance:** add regression cases for namespace root, existing GET-only paths, unknown nested paths, and message-shaped bodies; assert 405 and unchanged coordination/EventLedger/task state. Also assert that only the exact Owner coordination route reaches CoordinationFabric. Tests are authored evidence only until executed on the exact candidate SHA.

### PHX-W2-08 — Owner-invoked source-read route changes the trust model from the original audit proposal

**Severity:** P1 integration boundary  
**Evidence:** PR #49 audit; PR #51 changes to mission_control.py, whetzy_gateway.py, whetzy_github_reader.py, runtime_host.py and tests.

PR #49 originally recommended a server-designated, active Whetzy read-service principal. PR #51 instead implements a direct FGT Owner-invoked read path. The current proposed route:
- obtains the Owner token from the HTTP boundary and requires verified role=OWNER, actor_id=FGT;
- checks the exact injected reader/gateway binding and repository identity;
- accepts only path, commit_sha and reason, with a 4,000-byte request cap;
- validates path and full immutable commit before creating a grant;
- creates a one-call, five-minute grant for Neopram/whetzy, bound to the commit and path digest in the purpose;
- invokes read_source_file_for_owner, writes source-read audit evidence, revokes the grant and returns model_ingestion_allowed=false;
- rejects the route with 503 if the connector is not configured.

This is a coherent alternative for an explicitly human-operated observer. It avoids activating an agent principal merely to let FGT inspect one file. However, it is a deliberate change from PR #49's service-principal design and needs an explicit ADR/decision: direct Owner observation only, no agent delegation, no background reads, no model ingestion.

**Existing test evidence (authored, not executed):**
- tests/test_whetzy_gateway.py has 30 test methods covering Owner-only grant creation, exact repository/ref/purpose/environment scope, data-class/resource restrictions, mutable refs, replay, quota, expiry, revocation, audit-outbox recovery, ledger/database integrity, approval digest/event tampering, direct FGT authorization and rejection of agent grants on the Owner path. The direct FGT path test verifies one-use replay denial.
- tests/test_whetzy_github_reader.py has 17 test methods covering path traversal, immutable refs, secret/PII quarantine, blob integrity, size limits, mandatory audit, redirect denial, permission drift, credential expiry, repository binding and direct Owner read provenance.
- tests/test_mission_control.py has 130 test methods on PR #51's branch, including Owner source-read success with a fake client, missing-reader 503, non-FGT denial, path traversal before grant creation and Whetzy namespace no-side-effect behavior.

**Remaining acceptance gaps (not a claim that the underlying unit behavior is absent):**
- HTTP composition tests for missing/invalid Content-Length, malformed JSON, unknown fields, wrong content type and request-size boundaries;
- concurrent duplicate Owner reads, concurrent session revocation and database contention at the full HTTP→gateway→reader boundary;
- direct-Owner-specific expiry/revocation/audit-outbox recovery tests, including grant cleanup when fetch or final audit fails;
- malformed Contents API response variants and an explicit no-content assertion for each failure after remote fetch but before successful audit/revocation;
- document scanner limitations and false-negative risk; regex scanning cannot certify absence of all secrets/PII;
- verify the finally/revocation path and outbox recovery preserve a disabled grant if revocation audit append fails.

All referenced tests are AUTHORED / NOT EXECUTED. General gateway/reader unit coverage must not be confused with full HTTP composition or live GitHub App verification.

**Disposition:** KEEP as a candidate, but do not activate or connect. First record the Owner-direct design decision and close the remaining composition/negative tests using synthetic clients only. PR #49 is a pre-implementation audit and should be tagged PARTIALLY_SUPERSEDED if #51 is later accepted; its threat/test requirements remain useful.

### PHX-W2-09 — Mission proposal creation is not idempotent on current main

**Severity:** P1 reliability / duplicate-work prevention  
**Evidence:** main@d9b7c076..., src/wi/mission_plan_dispatcher.py::MissionPlanDispatcher.propose; proposed correction PR #47.

Current main rejects any existing mission ID. The JARVIS contract bridge derives deterministic mission identity from Founder request/proposal evidence, so a client retry after a lost response can receive “Mission ID already exists” even when the exact inert proposal was already committed. Dispatch replay and proposal-creation replay are distinct; existing dispatch idempotency does not solve this proposal boundary.

PR #47 adds exact replay only while both mission and plan remain AWAITING_APPROVAL. It checks same Owner/department, unchanged mission projection, byte-identical canonical plan and digest, no queued tasks, one matching proposal event, contract/Founder provenance and valid EventLedger chain. Changed content, partial records or tampered evidence fail closed.

**Review notes:** the proposed checks are directionally strong. Before acceptance, test the full transaction under two concurrent identical submissions, a lost HTTP response, partial commit simulation, a malformed/missing task_queue table, tampered proposal event payload, unexpected approval row, ledger corruption and changed contract bindings. Ensure the caller returns the same proposal without a second event or task. No test execution is claimed.

**Disposition:** KEEP the remediation candidate; no merge until exact-SHA tests and independent review.

### PHX-W2-10 — JARVIS validates provenance but does not yet prove semantic interpretation or user-facing plan review

**Severity:** P1 product correctness / authority transparency  
**Evidence:** current MissionContract service/builder/bridge, MissionPlanDispatcher, ui/index.html, ui/app.js, ui/wealth-capital.js; initial W2 static scan.

The backend authenticates the Founder Direct Line source row and verifies its digest/provenance. The pure contract builder explicitly does not interpret natural language, authenticate a person, query policy, create missions, approve spend, dispatch tasks or call a model. The bridge accepts a separate structured proposal and validates task/scope/deliverable bindings. The inspected shipped UI assets contain no static references to the MissionContract proposal, MissionPlan proposal or plan-dispatch endpoints.

Therefore the repository has a structured, evidence-bound proposal/dispatch foundation, but this inspection does not establish an end-to-end loop that interprets an ordinary-language Founder instruction, exposes ambiguity, previews the exact plan/digest and obtains FGT ratification through the UI.

**Disposition:** do not label JARVIS as end-to-end autonomous. Preserve the dispatcher as the sole dispatch authority. Any future intent adapter must produce a provenance-bound interpretation artifact, expose assumptions/questions, show a human-readable plan and exact digest, and require explicit FGT approval before dispatch.

## 3. PR overlap and sequencing

| PR | Current role | Relationship |
|---|---|---|
| #47 | Proposal replay/idempotency | Independent reliability fix; current main still lacks it |
| #49 | Whetzy read boundary audit | Design/test requirements; partially superseded by #51's implementation proposal |
| #50 | Whetzy POST default-deny guard | Functionally included in #51; avoid merging both unchanged |
| #51 | FGT one-file source-read route + HTTP guard | Combined implementation candidate; requires ADR and expanded tests |
| #55 | Phoenix audit programme | Holds this review; remains documentation-only |

All are open Draft/unmerged at this review. Their tests are authored, not executed. Mergeability metadata is not acceptance evidence.

## 4. CI evidence classification

For main run 46322649688, GitHub returned two failed jobs:
- Build private control-plane image
- Unified WI verification

Latest PR #55 run at this baseline: run 46358470441 for head 53bcffafeebc7bda5e3dc6e5a98d1f1bdaa35439. Both jobs completed with failure, `runner_id=0`, blank `runner_name`, and empty step arrays; the step endpoint also returned an empty list. The job-log endpoint returned `BlobNotFound`. This confirms no job step ran and no runner was assigned to those jobs. Root cause remains unobservable: do not infer a runner-pool outage, workflow syntax issue or test assertion failure. Classification: `WORKFLOW_FAILED_BEFORE_STEP_EXECUTION / ROOT_CAUSE_UNOBSERVABLE`. No workflow was manually rerun.

GitHub documents job details and logs as the evidence needed to diagnose failed steps: https://docs.github.com/en/rest/actions/workflow-jobs and https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs.

No hosted workflow was rerun in this tranche. Zero-budget-first remains in force.

## 5. Next adaptive work

1. Reconcile PR #50/#51 into one exact HTTP boundary diff; decide the Owner-direct source-read ADR explicitly.
2. Build the route-to-handler-to-service-to-auth-to-persistence-to-test crosswalk for high-risk Mission Control endpoints before publishing a normalized route count.
3. Review PR #47 as a transaction/idempotency change; add concurrency and partial-failure tests.
4. Trace the JARVIS intent-to-plan-to-review-to-dispatch path and mark the UI bridge gap.
5. Build a report-to-source supersession ledger for the existing route batches 52–60 and W0 test batches 41–51.
6. Obtain local exact-SHA verification on the Owner's Windows host. Do not infer success from authored tests or failed Actions summaries.

## 6. Non-actions and limitations

- No checkout or local execution was performed.
- No tests, verifier, browser E2E, runtime, worker or provider was started.
- No Whetzy repository, source content, credential or GitHub App was accessed.
- No main file, configuration, database or production state was changed.
- No PR was merged, closed, retargeted or force-pushed.
- All findings are based on remote source/PR diff inspection; exact-SHA runtime behavior remains unverified.
