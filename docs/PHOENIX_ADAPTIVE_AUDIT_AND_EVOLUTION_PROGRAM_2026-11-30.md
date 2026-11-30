# PHOENIX — Adaptive Audit, Adversarial Review & Safe Evolution

**Programme owner:** Founder / Owner (FGT)  
**Repository:** `Neopram/whetzy-intelligence`  
**Baseline:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Programme branch:** `program/phoenix-adaptive-audit-2026-11-30`  
**Mode:** adaptive, evidence-led, preserve-first  
**Initial authority:** read-only investigation; additive programme artifacts on this isolated branch only  
**Status:** W0 baseline captured; W1/W2 investigation in progress; no product-code changes authorized by this programme record.

## 1. Mission

Reconstruct what WI claims to be, what the current source actually implements, what is integrated, what has been tested, what has operated, and what is resilient. Challenge every material assumption and user-visible capability. Produce evidence-backed decisions and an adaptive, dependency-aware closure programme. Preserve valuable work; do not rebuild merely to simplify the audit.

Phoenix is an audit and evolution programme, not a second product or a replacement architecture.

## 2. Binding decisions

1. **Scope: complete WI.** Include institutional purpose, documentation, source, configuration, schemas, tests, UI, routes, agents, security, runtime, deployment, Whetzy boundary, financial/research compartments, licensing, costs and operational dependencies.
2. **Execution: adaptive.** Use dependency and risk findings to reorder work. Do not follow a rigid phase list when evidence identifies a more urgent blocker.
3. **Preservation: default.** No destructive edits, file deletion, history rewriting, force-push, branch deletion, production activation or credential changes as part of audit.
4. **Repository safety:** never write to `main`; use isolated branches and reviewable PRs for additive reports and approved remediations. Do not merge without explicit FGT approval. The GitHub branch metadata reports protected=false, but the branch-protection and repository-rulesets endpoints were inaccessible (403). Treat server-side enforcement as UNVERIFIED; FGT should inspect repository Settings. Do not mutate repository settings during the read-only tranche.
5. **Initial audit: read-only.** Existing source and documentation are inspected at pinned SHAs. The only initial write is this programme's additive documentation on its own branch.
6. **Evidence discipline:** distinguish DOCUMENTED, IMPLEMENTED, INTEGRATED, TESTED, OPERATIONAL and RESILIENT. A test declaration is not a test result; an Actions failure with no step/log evidence is UNOBSERVABLE, not an assertion failure.
7. **Independent challenge:** Architect proposes; NÉMESIS attacks; Auditor verifies. These are review roles, not claims of independent consciousness or independent model instances. The author of a change cannot be its sole acceptance authority.
8. **Founder-reserved decisions:** deletion/retirement, security-policy changes, permission expansion, external writes, credential/provider activation, deployments, DNS, publishing, payments, money movement, wallet custody/signing, live trading and merge/release require explicit FGT authorization.
9. **Whetzy remains a separate trust boundary.** No Whetzy repository writes or credentials are permitted under Phoenix. Read-only integration must remain opt-in, narrow-scope and separately approved.
10. **Zero-budget-first.** Do not activate paid services or consume hosted CI allowances without explicit approval. Prefer local verification and fakes.
11. **No fabricated completion.** Unknowns remain UNKNOWN; blockers remain BLOCKED; historical states retain their dates and source SHAs.

## 3. Evidence model

Each finding must include:
- stable finding ID and severity;
- exact repository SHA, path, symbol/route/control and relevant line or test reference;
- claim under review and observed source behavior;
- adversarial scenario and counterargument;
- reproducible verification method and result (or explicit NOT RUN);
- impact, affected dependants and security/trust boundary;
- recommended disposition: KEEP, IMPROVE, REFACTOR, INTEGRATE, DEFER, REPLACE or RETIRE;
- confidence and unresolved assumptions;
- owner decision requirement, rollback/disable plan and next action.

Capability maturity is recorded as separate dimensions, not one blended percentage:
- design/contract;
- implementation;
- integration/wiring;
- test execution;
- operational evidence;
- resilience/recovery.

Allowed states: NOT_STARTED, DOCUMENTED, IMPLEMENTED, INTEGRATED, TESTED, OPERATIONAL, RESILIENT, BLOCKED, UNKNOWN. State promotions require exact-SHA evidence and the relevant acceptance criterion. Historical scorecards are retained as history and never silently recalculated.

## 4. Review identities

### Architect — constructive review
Explains intent, traces implementation and dependencies, proposes the smallest safe change, identifies preservation constraints and writes acceptance criteria.

### NÉMESIS — adversarial review
Attempts to falsify purpose, correctness, security, reliability, usability, economic value and operational claims. It must challenge the Architect's proposal and its own assumptions. It may recommend blocking, not independently delete or disable production functionality.

### Auditor — evidence referee
Checks exact source and tests, distinguishes facts from inference, reproduces safe static checks, rejects unsupported status promotions and records limitations. A separate human review remains required for high-risk acceptance.

## 5. Adaptive phases and exit gates

| Phase | Scope | Exit evidence |
|---|---|---|
| W0 — Baseline and preservation | exact main SHA/tree, branches, PRs, CI metadata, local-vs-remote limitations, historical baselines | pinned snapshot; changes and pending PRs accounted for; no main mutation |
| W1 — Documentary reconstruction | mission, constitution, ADRs, roadmaps, requirements, policies, registries, handoffs, contradictions and supersession | document authority map; contradiction register; no unresolved ambiguity hidden |
| W2 — Source reality | package/module inventory, entry points, callers, dependency graph, routes, UI actions, schemas, tests and dead/unwired paths | source-to-contract and route-to-handler crosswalk with coverage gaps |
| W3 — Architecture and trust boundaries | runtime, scheduler, workers, persistence, model/provider gateway, memory, connectors, divisions and deployment | verified architecture/data-flow maps; threat boundaries and single points of failure |
| W4 — NÉMESIS adversarial campaign | abuse cases, fail-open paths, identity/ACL bypass, replay, race, stale evidence, prompt injection, SSRF, data leakage, false UI state, cost abuse | severity-ranked attack register with reproduction or explicit unverified status |
| W5 — UX and operation surface | every route, page, button, form, state transition, API contract, authorization and error path | UI/API inventory linked to handlers, permissions, side effects, idempotency, recovery and tests |
| W6 — Decision and backlog | resolve findings, dependencies, alternatives, effort bands and owner gates | decision register and ranked backlog; no automatic retirement |
| W7 — Safe consolidation | approved doc/contract alignment and narrowly scoped fixes | isolated PRs, regression coverage, rollback plan and independent review |
| W8 — Operational vertical slices | local runtime, JARVIS request-to-result, worker lifecycle, memory, model routing, Whetzy read-only boundary | real end-to-end results with explicit authority, audit trail and bounded resources |
| W9 — Verification and resilience | exact-SHA suite, browser E2E, security, concurrency, crash/restart, backup/restore | reproducible evidence bundle; critical findings closed or explicitly blocking |
| W10 — Controlled operation | Owner-configured local/private environment, monitoring, cost controls and synthetic missions | time-bounded operational observation under explicit FGT limits |
| W11 — Acceptance and continuous evolution | capability acceptance, final scorecard, residual risk and maintenance | FGT ratification of core; future vision separately scoped and not falsely marked complete |

Phases may run in parallel only where dependencies and evidence boundaries permit. Critical security and data-integrity findings pre-empt feature work.

## 6. Required audit coverage

- Mission, institutional constitution, decision rights and business thesis.
- All source packages, Python modules, scripts, schemas, configuration and dependency manifests.
- All Mission Control routes, UI screens, forms and interactive controls.
- RuntimeHost, principal identity, agent execution, scheduler, workers, task dispatch, reviewer independence and event ledger.
- Memory, context, knowledge registry, artifact vault, academy, skills and evaluation.
- Model catalogue, providers, routing, quota, cost metering and fallback.
- Whetzy read-only connector and compartment isolation.
- Financial research, accounting, AQIL, token/wallet and capital boundaries; paper/research only unless separately authorized.
- Headquarters, presence, agent society, dashboards and projection-vs-real-state semantics.
- CI, packaging, Windows bootstrap, Cloudflare/private access, backups, logs, observability and recovery.
- Licensing, legal dependencies, external-source rights, privacy and resource economics.

## 7. Existing evidence to reuse — do not restart or duplicate

The current main already contains substantial audit work. Phoenix must reconcile and extend it, not recreate it:
- `docs/WI_W0_LIVE_MAIN_RECONCILIATION_2026-11-30.md` — live repository/acceptance/PR/Whetzy snapshot (re-fetch and update against current SHA).
- `docs/WI_CODE_REALITY_DEEP_AUDIT_BATCH_01.md` and `BATCH_18.md` — code findings and critical authorization/runtime gaps.
- `docs/WI_DOCUMENTATION_REALITY_DEEP_AUDIT_BATCH_02.md` — documentation contradictions and authority generations.
- `docs/WI_TEST_AND_CI_REALITY_AUDIT_BATCH_03.md`, `docs/WI_CONFIG_AND_SCHEMA_REALITY_AUDIT_BATCH_04.md`, `docs/WI_CORE_DOCUMENTATION_CODE_REALITY_AUDIT_BATCH_05.md`.
- `docs/WI_E2E_COVERAGE_AND_LOOP_AUDIT_2026-11-28.md`, `docs/WI_LICENSE_AND_DEPENDENCY_AUDIT_2026-11-29.md`.
- W0 batches 36–41, Mission Control route batches 52–60, and W0 test-method batches 41–51.
- Domain audits for JARVIS, memory, Academy, finance/AQIL, governance, Mission Control, Headquarters, Whetzy and Agent Operating System.
- `Horas/trabajo.md` and PR #52's adversarial scorecard rebase: use as historical and pending review evidence, not silently as main state.

Each reused report must be tagged CURRENT, PARTIALLY_SUPERSEDED or HISTORICAL against the exact source SHA and later changes.

## 8. Current exact-main baseline

At programme creation:
- Repository: `Neopram/whetzy-intelligence`, private, default branch `main`.
- Exact main SHA: `d9b7c076606086d26bfb819629fb058b9ece387a`.
- Complete recursive tree response: 810 entries, 785 blobs, not truncated.
- Blob inventory: 334 Python files, 174 Python test files, 5 JS/TS/TSX files, 79 JSON files, 347 Markdown files; also 9 PowerShell scripts, 2 YAML workflows and one TOML manifest.
- `README.md` explicitly states executable core is in development and not production-verified; host defaults PREPARED_NOT_STARTED, workers/operations polling/providers dormant.
- `WI_ACCEPTANCE.md` requires exact evidence and independent review; release blocked by critical test/security/documentation/evidence failures.
- Existing historical acceptance registries: 214 master controls and 18 WI 2.0 capabilities; do not treat historical PASS labels as exact-current-main acceptance.
- Main has open Draft PRs #47–#54 at baseline. PR #52 is the separate four-file adversarial scorecard audit; it is not merged. PR #48 contains a separate W0 refresh; #49–#51 concern Whetzy read boundary; #53–#54 model research/security. Their contents and exact heads must be reviewed before any decision.
- No local Windows execution, runtime operation, provider activation, Whetzy connection, deployment or exact-SHA test result is established by this remote inspection.

## 9. Initial priority decisions

1. Finish W0 reconciliation without duplicating PR #48/#52: compare their branch contents and evidence against exact main; do not merge them automatically.
2. W1/W2: reconcile all existing audit batches and inspect source paths changed since each report; prioritize stale claims and unreviewed/high-risk source.
3. First adversarial targets: Mission Control authorization and HTTP namespace boundaries; FGT identity/principal bootstrap; mission dispatch/review/acceptance; scheduler/worker recovery; EventLedger/SQLite integrity; provider/model invocation; Whetzy read-only isolation.
4. Defer aesthetic expansion, new departments, agent economy, token launch and live finance until core authority, mission round-trip, evidence, recovery and cost controls pass.
5. Do not execute hosted GitHub Actions merely to test whether the runner works; use the documented local zero-cost verifier first. Hosted CI use requires explicit Owner choice.
6. Do not start local services, configure credentials, create external accounts, access Whetzy, or activate Cloudflare/provider/financial capabilities as part of remote code review.

## 10. Stop conditions and completion

Stop and report before any action that would:
- write to `main`, merge/close PRs, force-push or rewrite history;
- delete/retire code or change authorization/security policy;
- access Whetzy credentials/data or widen its read scope;
- activate external providers, spend money, publish, deploy, alter DNS or move money;
- run migrations or commands with uncertain side effects;
- expose secrets or personal/customer data.

Phoenix audit is complete only when all in-scope paths have an explicit coverage status, critical/high findings have dispositions, decisions are traceable, remaining unknowns are visible, and the Founder receives a reproducible final evidence package. WI core acceptance is a separate gate requiring exact-SHA execution and FGT ratification. The full institutional vision may continue after core acceptance; it must not be used to postpone or disguise core blockers.

## 11. Continuity protocol

Every session/tranche must:
1. re-read this plan and the current baseline;
2. resolve current main SHA and branch head before inspecting source;
3. record the exact files, symbols, tests and evidence reviewed;
4. append findings and decisions without overwriting history;
5. recalculate priorities and identify the next bounded batch;
6. leave a handoff containing completed, pending, blocked and next actions;
7. never claim background work or persistence between sessions unless an actual automation is configured.

**Current programme state:** W0 inventory and exact main SHA captured. W1/W2 are active. No product source changed.