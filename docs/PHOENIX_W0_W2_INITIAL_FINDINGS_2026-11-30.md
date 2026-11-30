# PHOENIX — Initial W0/W1/W2 Findings (Read-only tranche)

Repository: Neopram/whetzy-intelligence  
Inspected ref: main@d9b7c076606086d26bfb819629fb058b9ece387a  
Programme branch: program/phoenix-adaptive-audit-2026-11-30  
Mode: remote source/document inspection only  
Tests/runtime: NOT EXECUTED / NOT STARTED  
Disposition: provisional until exact-SHA local verification and independent review.

## 1. Executive conclusion

W0's exact-main baseline is captured. WI already contains substantial specialized audit work and implementation. Phoenix must reconcile and verify that work, not restart the programme or create a competing architecture.

The current main is newer than some audit documents embedded in it. The exact-main W0 reconciliation document still opens with the older fd4426... / 802-path snapshot, while main is d9b7c076... / 810 tree entries. PR #48 proposes a refresh; PR #52 separately proposes the scorecard rebase. Neither is merged. This is a documentation governance and sequencing issue, not permission to merge either PR.

## 2. Confirmed baseline facts

| Item | Exact observation |
|---|---|
| Main SHA | d9b7c076606086d26bfb819629fb058b9ece387a |
| Recursive tree | 810 entries; 785 blobs; response not truncated |
| Tracked files | 334 Python, 174 Python test files, 5 JS/TS/TSX, 79 JSON, 347 Markdown, 9 PowerShell, 2 YAML, 1 TOML |
| Mission Control | src/wi/mission_control.py, 4,833 lines |
| Main UI | ui/index.html, 139,427 characters; 141 button tags, 135 unique button IDs |
| UI application | ui/app.js, 191,684 characters; 142 addEventListener occurrences and 61 named functions |
| Mission Control tests | tests/test_mission_control.py, 2,917 lines and 121 test methods |
| Runtime principals | config/runtime_principals.json: empty principal list; activation disabled by default |
| Whetzy GitHub App | config/whetzy_github_app.json: enabled=false, NOT_CONFIGURED; one-repository read-only permission contract |
| Model catalogue | Empty-by-default policy; candidate entries disabled, not terms/quota verified |
| Research provider | Tavily declared DISABLED_UNTIL_OWNER_SETUP |
| Deployment | config/deployment_profile.json: PREPARED_NOT_PROVISIONED, loopback-only by default |
| README status | Executable core in development, not production-verified; host PREPARED_NOT_STARTED; workers/providers dormant |

Counts are inventory, not capability acceptance, test execution, runtime operation or production readiness.

## 3. W0 — baseline and PR reconciliation

### PHX-GOV-01 — Server-side main-branch protection is unverified (P1 governance gate)

The live GitHub branch metadata for main reports protected=false at the exact baseline SHA. However, the branch-protection endpoint returned 403 (integration permission unavailable) and the repository-rulesets endpoint returned 403 (GitHub plan/access restriction). Therefore server-side protection is UNVERIFIED; the metadata flag alone is not enough to conclude that no applicable ruleset exists. Phoenix has not changed repository settings. Our no-direct-main-write rule is a programme policy regardless of the external setting.

**NÉMESIS question:** can a rushed contributor or automation bypass review and mutate main despite the documented policy?

**Decision:** keep all Phoenix writes on the isolated programme branch and never write main. Recommend Owner-approved repository rules requiring PR-based changes, blocking force-push and deletion, and requiring appropriate review. Do not change GitHub settings in this read-only tranche. Because current CI runs fail before steps, do not configure required status checks until the runner/verification path is understood; otherwise the repository may become unmergeable without useful checks.



The following open Draft PRs were observed against main:

| PR | Topic | Head | State |
|---|---|---|---|
| #47 | Mission proposal idempotency | d7d12d5... | OPEN / DRAFT |
| #48 | W0 and verification-document refresh | b590e94... | OPEN / DRAFT |
| #49 | Whetzy Mission Control read-boundary audit | a9e41ab... | OPEN / DRAFT |
| #50 | Mission Control Whetzy POST namespace guard | a3d43a4... | OPEN / DRAFT |
| #51 | FGT-invoked single-file Whetzy read route | 55ff4af... | OPEN / DRAFT |
| #52 | Horas/scorecard adversarial rebase | 52f24dc... | OPEN / DRAFT |
| #53 | Model competence benchmark protocol | a26b3e5... | OPEN / DRAFT |
| #54 | Model reconnaissance/defensive doctrine | d5aebc4... | OPEN / DRAFT |

All are separate proposals. No merge or PR state change was performed. PR #48 and #52 both touch Horas/trabajo.md and docs/INDEX.md; review their combined diff and merge sequence before proposing integration. PR #52 says the historical 40-row percentages are not a valid current completion metric; its 214-control and 18-CAP counts are dated baselines, not exact-SHA acceptance.

The branch audit/wi-live-main-reconciliation-2026-11-30 is 12 commits ahead of main and contains a W0 refresh; PR #48 points to that branch. The branch audit/wi-code-reality-and-closure-plan is heavily diverged (297 ahead, 26 behind) and must not be used as a release base or blindly merged. The W0 wave branch is also diverged (10 ahead, 4 behind). Branch existence is not acceptance.

W0 disposition:
- Exact main and tree baseline: CAPTURED.
- PR inventory and draft state: CAPTURED.
- Historical registry/scorecard limitations: CAPTURED from main and PR #52.
- W0 documentation in main: STALE in at least the opening snapshot; PR #48 contains a proposed correction.
- Test execution and Windows/runtime evidence: NOT ESTABLISHED.
- W0 phase: PARTIALLY CLOSED FOR REMOTE INVENTORY; NOT ACCEPTED.

## 4. W1 — documentation reality

The repository has 347 Markdown files. docs/INDEX.md already defines an authority hierarchy: current operational guidance first, followed by architecture/domain specifications and historical snapshots. It warns that the index is navigation, not an authority override.

Existing audit corpus to reuse:
- Batches 01–05: code, documentation, tests/CI, config/schema and core doc/code reconciliation.
- Batch 18: later code reality and security/runtime findings.
- W0 batches 36–41: repository snapshots, docs inventory, capability crosswalk and test-method traceability.
- Mission Control route inventory/matrix and route review batches 52–60.
- E2E/loop audit, scheduler call-graph/recovery audit, license/dependency audit.
- Domain-specific JARVIS, memory, Academy, governance, finance/AQIL, Headquarters, Whetzy and Agent Operating System audits.

These are not all current. Several pin historical branch SHAs and some findings are later superseded. Phoenix will maintain a report-to-current-source supersession map. Preserve each historical finding, then add a current-SHA disposition and evidence reference.

Confirmed contradiction: docs/WI_W0_LIVE_MAIN_RECONCILIATION_2026-11-30.md at main currently opens with fd4426... and 802 paths. Actual main is d9b7c076... and the recursive tree has 810 entries. A later addendum in PR #48 contains the 810-path snapshot. The main-branch document needs an additive current-head correction, but Phoenix will not duplicate or overwrite PR #48 before comparing it.

W1 decision: create a document authority/supersession ledger, not another narrative roadmap. For each existing audit record source SHA, inspected paths, scope, status, later superseding commits/PRs, current applicability and open verification.

## 5. W2 — source reality and first adversarial observations

### 5.1 Mission Control route inventory is stale

The existing route inventory and 198-route matrix are pinned to historical implementation branches/SHA. The current main handler is 4,833 lines. A static scan of current source found 301 distinct string literals beginning /api/ across the handler. This is NOT a normalized route count: it includes prefixes, nested branch checks, duplicates across handlers and string references. The historical 198 method/path matrix cannot be assumed current.

A second static extraction separated method bodies and stripped query strings. It found 139 distinct GET-side API path literals and 191 distinct POST-side API path literals, with 29 literal paths appearing in both method bodies and 301 unique base-path strings across both. These remain literal-string counts, not normalized route-pattern counts: prefix branches, nested branch checks, dynamic identifiers and duplicate comparisons still require AST-aware normalization. The earlier scan also counted 138 GET-side and 151 POST-side path-condition lines; those are condition counts, not endpoint counts. A proper source-aware extractor must normalize exact paths, prefixes, method, branch reachability, guard and terminal handler before a new route count is published.

NÉMESIS question: can a route be added to the handler without appearing in the matrix, test crosswalk, UI consumer map and permission contract?

Decision: regenerate the route matrix from exact main before making coverage claims. Do not copy the historical 198 as the current count.

### 5.2 UI control-to-handler crosswalk is not established

Current HTML contains 141 button tags: 135 have unique IDs and six navigation buttons use data-floor/class selectors without IDs. The UI scripts are loaded in order: office-3d.js, app.js, wealth-capital.js. Static binding inspection found 120 button IDs bound directly in app.js; wealth-capital.js directly binds six more and binds nine additional AQIL controls through bindJsonAction, accounting for all 135 identified button IDs. The six no-ID navigation buttons are covered by the [data-floor] and .floor-button,.division-link delegated/class selectors. This is positive source-wiring evidence, not proof that each button's endpoint, payload, permission, persistence and UI result work end-to-end.

ui/app.js contains 142 event-listener registrations and 61 named functions; wealth-capital.js adds eight registrations. Static scan found 176 unique API path literal strings in app.js (162 after query strings are stripped) and 198 unique API literal strings in the Mission Control test file (185 normalized base paths). All 162 UI base paths appeared in the current handler's literal inventory. Ten normalized test path strings were not found in handler literals; these are dynamic/fixture/invalid-path candidates and require review, not automatic defect classification.

NÉMESIS question: for each control, does the visible promise match the actual request method, endpoint, payload, authorization, persisted state change, error state and resulting UI refresh?

Decision: build a per-control ledger: HTML element/ID → JS event handler → API method/path → handler branch → service method → persistence/event → authorization → test → rendered state. The first static binding pass closes the question of whether the 135 ID buttons have a source-level listener, but not their behavioral contracts. Dynamic selectors and delegated listeners must be traced explicitly.

### 5.3 Positive security/architecture controls observed

- GET has a common Owner gate for Whetzy, institution, operations, research, runtime and knowledge namespaces plus explicit protected routes; the source includes /api/coordination/summary in the protected set. Do not repeat the older unauthenticated-summary finding without checking the current guard.
- POST rejects disallowed Host and missing/foreign Origin before route dispatch/body parsing.
- POST /api/knowledge and descendants fail closed with HTTP 405 before generic message/route fallback.
- MissionPlanDispatcher requires the configured Owner identity for proposal creation; dispatch requires a live Owner session against the same database, exact plan digest, stored plan digest recalculation, valid EventLedger chain, and a matching Owner proposal event. It has idempotent replay behavior when the same approval reference is repeated.
- RuntimeHost lifecycle, worker supervisor, scheduler, agent runtime, EventLedger and provider adapters are present as source components.

These are source-level controls, not exact-SHA test results or proof of production behavior.

### 5.4 JARVIS mission lifecycle — strong foundations, missing interpretation/UI bridge

The current source implements a meaningful, safety-conscious backend chain:
- JarvisMissionContractService authenticates FGT, verifies the Founder Direct Line source row and its digest against the append-only CoordinationFabric/EventLedger record, and builds a structured MissionContract.
- The pure MissionContract builder explicitly states that it does not parse natural language, authenticate a person, query policy, create missions, approve spend, dispatch tasks or call a model.
- The service accepts a separate structured proposal object. It verifies the source message exists and is authentic, but the code does not derive or semantically compare that proposal to the natural-language body. Therefore source provenance is verified, not the semantic correctness of an interpretation.
- JarvisMissionPlanBridge validates explicit task-to-scope and task-to-deliverable mappings, risk/data ceilings, all acceptance criteria and maximum DAG concurrency, then creates an inert plan.
- MissionPlanDispatcher requires an authenticated Owner session, exact stored digest, valid EventLedger chain and matching proposal event before atomic approval/queueing.
- TaskScheduler and AgentRuntime implement durable leases, qualification/clearance rechecks, budgets, cancellation, review and uncertain-side-effect handling. Tests are authored for many of these controls.

The shipped UI assets (index.html, app.js, wealth-capital.js and office-3d.js) contain no static references to the MissionContract proposal, MissionPlan proposal or plan-dispatch endpoints. The API exists, but no current Headquarters client path to those endpoints was found in the shipped UI assets. The exact browser route remains to be verified.

Relevant test modules contain 14 MissionContract tests, 9 bridge tests and 20 dispatcher tests. They are source-authored regression tests, NOT executed in this tranche.

**NÉMESIS challenge:** if the Founder sends an ordinary-language instruction, what component converts it into the structured proposal and task DAG, how are assumptions/questions exposed, and how does the Founder review the exact digest before dispatch? Current source establishes the validation/dispatch backend, not the complete intent-understanding and UI workflow.

**Decision:** classify JARVIS as a strong structured-contract/dispatch foundation with an unclosed natural-language interpretation and Mission Control integration gap. Do not claim that JARVIS currently understands arbitrary Founder instructions end-to-end. Close the gap with a separately evaluated intent adapter, provenance-bound interpretation artifact, explicit clarification state, plan preview and FGT ratification UI; preserve the existing canonical dispatcher as the sole dispatch authority.

### 5.5 Pending PRs reveal two concrete closure items and one security boundary

**PHX-SEC-01 — explicit Whetzy POST namespace guard is absent; fallthrough vulnerability claim withdrawn.** The first PHOENIX draft incorrectly inferred that an unsupported Whetzy POST could reach the generic CoordinationFabric fallback. Complete source tracing at main@d9b7c076 disproves that inference: before Owner token parsing and the generic fallback, `do_POST()` applies a positive allowlist of Owner mutation routes (around line 3152); any path not in that set receives 405 and returns. `/api/whetzy` and nested Whetzy paths are absent from the allowlist. The generic `recipient_id` / `subject` / `body` fallback is therefore not reachable from an unsupported Whetzy path. No demonstrated vulnerability is recorded.

- PR #50 proposes an explicit early Whetzy 405 guard and a constrained generic-message fallback. Review it as defense-in-depth and local contract clarity, not as a fix for a proven current-main fallthrough.
- PR #51 includes an explicit Whetzy namespace guard with an exact `/api/whetzy/source-read` exception and adds the FGT-only single-file read route. It uses a distinct `owner_invoked` grant authorization path, exact repository/ref/path scope, a one-use five-minute grant, strict payload shape, a separately opted-in DPAPI-backed GitHub App provider, bounded source retrieval, secret/PII scans, blob-integrity verification and no model ingestion.
- PR #51's direct Owner read path is not the same as agent runtime access; the gateway verifies the Owner-created grant and does not issue an agent capability.
- Main still has no source-read route and the App config remains disabled/NOT_CONFIGURED. PR tests are authored, NOT EXECUTED.

**Decision:** treat #50 and #51 as one Whetzy HTTP trust-boundary review because their dispatcher changes overlap. The namespace guard is defense-in-depth; the proposed source-read route is a new capability and trust-model decision. Do not merge both unchanged or enable the App. Review the combined route, vault bootstrap, gateway, reader, failure/revocation/audit semantics and all HTTP tests; keep the connector disabled until the Owner's separate local setup and synthetic test gate.

**PHX-MISSION-01 — exact proposal retry is not idempotent in main (P1, source-confirmed).** JarvisMissionContractService derives a deterministic mission ID from Founder request ID plus proposal digest. MissionPlanDispatcher.propose currently rejects any existing mission ID. If the first proposal committed but the HTTP response was lost, retrying the identical request returns a collision instead of the original inert proposal. PR #47 proposes a careful idempotent replay that verifies both rows, same Owner/department, unchanged canonical plan JSON and digest, no approval/dispatch advancement, no queued tasks, one matching Owner proposal event, contract/Founder provenance and a valid ledger chain before returning the existing proposal. Changed content or partial/advanced state fails closed. The branch adds regression cases, but tests are NOT EXECUTED.

**Decision:** preserve the existing no-overwrite invariant and review PR #47 as a targeted reliability correction. Do not substitute generic upsert behavior; accept only exact, fully verified inert replays.

PR reconciliation:
- #47: targeted dispatcher idempotency candidate.
- #48: current-main documentation/baseline correction.
- #49: Whetzy Mission Control boundary audit; use as design/review input for #51.
- #50: explicit namespace guard / generic-fallback hardening candidate; defense-in-depth rather than remediation of a demonstrated current-main fallthrough.
- #51: proposed FGT-only Whetzy source-read route plus the same explicit namespace guard; requires a unified trust-boundary review.
- #52: historical scorecard adversarial rebase; preserve as history, no automatic percentage.
- #53/#54: model benchmark/reconnaissance protocols; discovery and doctrine only, not provider validation or model capability evidence.

### 5.6 Operational gaps remain explicit

- Runtime principal registry is empty and disabled by default.
- README says host is prepared but not started; workers and operations polling are dormant.
- Model catalogue candidates are disabled; no verified provider eligibility is established.
- Whetzy GitHub App provider implementation exists, but configuration is disabled/not configured. The Whetzy read route is proposed in PR #51, not present as an activated end-to-end source read in main.
- Deployment profile is prepared, not provisioned. No Windows bootstrap, runtime, backup/restore or Cloudflare Access operation was executed in this tranche.

## 6. Initial NÉMESIS register

| ID | Severity | Finding | Evidence state | Decision |
|---|---|---|---|---|
| PHX-GOV-01 | P1 | Main metadata says protected=false; protection/ruleset settings could not be inspected | UNVERIFIED (403 on settings endpoints) | FGT verifies settings; no repository settings changed |
| PHX-W0-01 | P1 | Current W0 document snapshot in main is stale versus exact main | SOURCE-CONFIRMED | Reconcile with PR #48; preserve history |
| PHX-W2-01 | P1 | Historical 198-route matrix is not a current-main inventory | SOURCE-CONFIRMED | Regenerate exact method/path matrix |
| PHX-W2-02 | P1 | UI button → handler → API → service → evidence mapping is not demonstrated by current static counts | TRACEABILITY-GAP | Build full control crosswalk |
| PHX-SEC-01 | P1 | Unsupported Whetzy POST can reach generic Owner coordination-message fallback | SOURCE-CONFIRMED; PR #50/#51 remediation authored, not tested | Review #51 as unified boundary; preserve namespace deny-by-default |
| PHX-MISSION-01 | P1 | Identical JARVIS proposal retry collides after successful persistence | SOURCE-CONFIRMED; PR #47 remediation authored, not tested | Verify exact replay invariants and test before integration |
| PHX-JARVIS-01 | P1 | Structured MissionContract/plan API is not connected to free-text interpretation or shipped UI | SOURCE-CONFIRMED | Add explicit intent adapter, provenance, clarification and FGT preview/ratification |
| PHX-OPS-01 | P0 gate | Runtime principal registry empty; host/provider defaults dormant | CONFIG-CONFIRMED | Preserve disabled state until Owner setup and acceptance |
| PHX-WHETZY-01 | P1 gate | Whetzy read path/provider remains unconfigured; route proposed in PR #51 | CONFIG/PR-CONFIRMED | Keep opt-in and read-only; review PR #49–#51 as one security boundary |
| PHX-TEST-01 | P0 gate | Exact-SHA tests and browser E2E not established by this tranche | NOT EXECUTED | Local verifier on Owner Windows host; no hosted run without approval |

Severity describes priority/gating, not proof of exploitability. No vulnerability is declared solely from a stale matrix or an unverified route.

## 7. Next adaptive work batch

1. W1-A: construct the document authority/supersession ledger from docs/INDEX.md and existing audit batches. Prioritize documents whose source SHAs predate major merged PRs.
2. W2-A: regenerate exact main GET/POST route patterns using a source-aware extractor; compare all route branches to test methods and UI path consumers.
3. W2-B: trace high-risk owner routes for runtime start/stop, mission contract/plan/dispatch, approvals, reconciliation, financial operations, token paper operations and Whetzy read.
4. W2-C: map each HTML button ID to event handler, method/path, backend service, auth and expected state transition. Start with runtime, mission/JARVIS, Whetzy and finance controls.
5. W3-A: trace the full mission lifecycle across MissionContract, dispatcher, scheduler, worker supervisor, AgentRuntime, independent reviewer, ArtifactVault and EventLedger.
6. W3-B: verify dormant/activation gates and default-deny across runtime principals, model providers, research provider, Whetzy App, deployment and external side effects.
7. Only after these source traces are reconciled, decide whether any bounded code remediation is justified. No code change is included in this report.

## 8. Verification and non-claims

- Repository reads were pinned to main@d9b7c076...
- The recursive tree response was complete and not truncated.
- Static counts and source snippets were inspected remotely.
- No local Python tests, verifier, browser E2E or mutation tests were run.
- No Mission Control server, RuntimeHost, worker, provider, connector or deployment was started.
- No secrets, credentials or Whetzy repository content were accessed.
- No source/config/test file in main was changed.
- No PR was merged, closed, retargeted or force-pushed.
- Phoenix programme documents were added only on program/phoenix-adaptive-audit-2026-11-30.

Current status: W0 remote baseline captured but not accepted; W1/W2 underway; no product-code change authorized or made.
