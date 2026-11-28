# WI 2.1 — Institutional-wide wave assessment and execution baseline
Date: 2026-11-26  
Assessment type: repository-wide static assessment, branch/acceptance reconciliation and execution plan  
Authority: Founder / Owner (FGT)  
Budget: EUR 0 new spend  
Scope: `Neopram/whetzy-intelligence` only. Whetzy product repository, customer data, funds and production systems remain out of scope.

## Executive assessment

WI has substantial implementation depth, especially in the PR #14 continuation stack, but it is not yet a verified autonomous institution or a production-ready application. The correct characterization is **broad implementation foundations, uneven integration, no reproducible test baseline, and zero accepted transformation capabilities**.

The current state must not be reduced to either "mostly finished" or "nothing works":
- The implementation branch contains real Python services, a large test suite, governance/runtime components, financial/commercial foundations and a functioning 2D Headquarters prototype.
- The master acceptance registry still records 0/18 accepted capabilities. Authored tests are not executed tests.
- Several stacked branches have stale dependency bases. The PR #14, #20 and #23 histories are not a single integrated tree.
- The CI failures inspected so far terminate before any visible workflow step because GitHub reports runner ID 0 / no runner / zero steps. The platform-side cause remains unconfirmed.
- W11 and CAP-14 remain blocked pending exact-SHA executable verification, security, recovery and production controls.
- The virtual office is an interactive 2D projection with event-backed presence foundations. A true 3D office, live multi-agent workforce, drag-and-drop layout editor and complete operational room surfaces are not established.

**Acceptance truth:** 0/18 CAP accepted; 16 IN_PROGRESS, CAP-07 NOT_STARTED, CAP-14 BLOCKED. Waves W0–W10 are IN_PROGRESS; W11 is BLOCKED. These are registry statuses, not measured percentage completion.

## 1. Pinned repository snapshot

### Branches and pull requests

| PR | Branch | Base | Head SHA (short) | State | Assessment |
|---|---|---|---|---|---|
| #8 | feature/knowledge-evidence-engine | main | 3962bbfdf18c | Draft, open | Non-mergeable; isolate conflict/dependency review |
| #10 | feature/agent-runtime-execution-kernel | main | 2003636562d6 | Draft, open | Runtime foundation; #11 base is stale |
| #11 | feature/autonomous-operations-layer | #10 branch | 5b9d763256bc | Draft, open | Non-mergeable; base SHA does not match current #10 head |
| #12 | feature/continuous-intelligence-coordination | #11 branch | 5296279df29c | Draft, open | Stacked; base matches current #11 head |
| #13 | feature/ten-leap-institutional-platform | #12 branch | 36840f7c4444 | Draft, open | Stacked; base matches current #12 head |
| #14 | feature/master-continuation-execution-program | #13 branch | 92ebebbc5a0a | Draft, open | Main implementation continuation; tests authored, not executed |
| #15 | feature/universal-llm-orchestration | #14 branch | 2a6145880e71 | Draft, open | Non-mergeable; base SHA is older than current #14 head |
| #16 | feature/founder-wealth-agent-economy | #14 branch | b2fd694a1442 | Draft, open | Non-mergeable; base SHA is older than current #14 head |
| #17 | feature/token-launch-market-agent | #16 branch | 59bcfec53f61 | Draft, open | Stacked on #16 |
| #18 | feature/token-agent-decimal-hardening | #17 branch | 4c37ae813792 | Draft, open | Stacked on #17 |
| #19 | feature/wi-2.0-master-transformation | main | e5c8bfc98592 | Draft, open | Duplicate master-program candidate; conflicting wave registry |
| #20 | program/wi-2.0-master-transformation | main | 916a6c7e887b | Draft, open | Canonical acceptance-registry candidate |
| #23 | audit/wi-code-reality-and-closure-plan | #20 branch | 5ab447d518e6 | Draft, open | Audit/documentation branch; base SHA is stale |

All 13 listed PRs are open Drafts and none is merged. PR mergeability is not evidence of code correctness or test success.

### Important dependency divergence

- #11 is based on #10 SHA `554ad43a9e8d`, while current #10 is `2003636562d6`. The #11 dependency is stale.
- #15 and #16 are based on #14 SHA `668f17945ff2`, while current #14 is `92ebebbc5a0a`. Both sibling branches require explicit reconciliation before integration.
- #17 and #18 remain stacked on #16 and #17 respectively.
- #23 targets #20 but its recorded base SHA is `7977412a1ddf`, while current #20 head is `916a6c7e887b`. #23 is not a clean child of the current #20 tip. Do not merge, rebase or retarget automatically.
- #19 and #20 both add `docs/WI_2_0_MASTER_TRANSFORMATION.md`. #19's wave registry places token readiness before Financial Operations; #20's dependency-safe canonical order is W8 Financial Operations then W9 Token readiness. Preserve #20 as the canonical candidate; keep #19 history intact pending Owner disposition.

### Tree inventory (exact commit trees)

| Ref | Files | Python | Tests | Markdown | Config/schema |
|---|---:|---:|---:|---:|---:|
| main `bb51d49097b9` | 201 | 64 | 32 | 91 | 37 |
| PR #14 `92ebebbc5a0a` | 490 | 278 | 142 | 150 | 51 |
| PR #20 `916a6c7e887b` | 205 | 65 | 33 | 93 | 38 |
| PR #23 `5ab447d518e6` | 263 | 65 | 33 | 152 | 37 |

Counts are path inventory only. They do not measure feature completeness, correctness, runtime activity or production readiness. Trees were complete (not truncated) in the returned GitHub tree responses.

### Baseline freshness issue

The PR #20 acceptance file still identifies main baseline `3390553a993cfed5b0e81482a9c477b0021bdc23` from 2026-11-24, but current main is `bb51d49097b9f0c00734f32b4b05570a9b5349ec`. Refreshing the baseline requires a reviewed, exact comparison; do not silently rewrite the historical audit reference.

## 2. Canonical 12-wave status

The following status reproduces the PR #20 acceptance registry at SHA `916a6c7e887b3d1601d18f81725763cade89d07d`.

| Wave | Name | Registry | Assessment and next closure evidence |
|---|---|---|---|
| W0 | Audit & consolidation | IN_PROGRESS | Branch graph, duplicate master docs, stale baselines and CI cause require a reconciled canonical graph, source/test crosswalk, exact acceptance baseline and no-loss integration plan. |
| W1 | Institutional runtime | IN_PROGRESS | Broad runtime, identity, policy, scheduler, mailbox, departments and supervisor foundations exist on stacked branches. Need exact-SHA tests, trusted production key/provider configuration, crash/revocation/replay tests, authenticated office integration and bounded pilot evidence. |
| W2 | JARVIS executive intelligence | IN_PROGRESS | Owner console, executive endpoints, coordination and mailbox paths exist. Need full route contract/security tests, verified real runtime integration, durable briefings/alerts/approval workflow and UI browser/accessibility verification. |
| W3 | Memory & controlled evolution | IN_PROGRESS | Memory/context/index and evolution foundations exist. Need compartment encryption, lifecycle/retention, retrieval authorization, source quarantine, provenance, migration/rollback and adversarial isolation tests. |
| W4 | Agent Academy | IN_PROGRESS | Academy, profile, skills and career/succession foundations exist. Need end-to-end learner/mentor/assessor workflow, immutable evidence, artifact ACL tests, independent calibration and verified credential lifecycle. |
| W5 | Opportunity Engine | IN_PROGRESS | VentureFoundry, sourced opportunities, experiments and commercial evidence foundations exist. Need real source provenance, qualification/review, zero-budget experiments, stop rules, reproducible measurement and outcome reconciliation. |
| W6 | Business Studio & Marketplace | IN_PROGRESS | Business Studio and commerce foundations exist; CAP-07 external marketplace is NOT_STARTED. Need isolated product lifecycle, legal/license/privacy checks, external-agent identity/escrow-free job contracts and provider-independent settlement evidence. |
| W7 | Agent DAO & contribution economy | IN_PROGRESS | Contribution projections/policies and governance foundations exist. Need immutable contribution ledger, verified identity at route boundary, anti-collusion, appeals, independent review and reward simulation; no token or financial rights. |
| W8 | Financial Operations | IN_PROGRESS | Accounting, commercial orders, bank-reference reconciliation and revenue assurance foundations exist. Need journal invariants, source authenticity, idempotent imports, statement reconciliation, tax/FX treatment, cash/treasury compartment and full end-to-end tests. |
| W9 | Token readiness | IN_PROGRESS | Token design/market research and numeric hardening branches exist. Readiness is not issuance: legal classification, utility evidence, contract threat model, independent audit, allocation/vesting validation and Owner approval remain open. No issuance or wallet signing. |
| W10 | Founder Wealth & Capital Intelligence | IN_PROGRESS | Personal and institutional research compartments and paper research foundations exist. Need compartment isolation, encrypted persistence, reproducible backtesting, out-of-sample validation, benchmark/data licensing, risk reporting and explicit read-only source evidence. |
| W11 | Production integration | BLOCKED | No exact-SHA local verification baseline, no accepted security/recovery evidence, no production deployment controls or operational drills. Hosted CI is optional; a reproducible local runner is mandatory. |

### Capability registry (18 total)

| Capability | Wave | Registry state | Acceptance checks | Evidence references |
|---|---|---|---:|---:|
| CAP-01 Institutional runtime & departments | W1 | IN_PROGRESS | 31 | 55 |
| CAP-02 JARVIS executive intelligence | W2 | IN_PROGRESS | 20 | 23 |
| CAP-03 Memory & controlled evolution | W3 | IN_PROGRESS | 7 | 5 |
| CAP-04 Agent Academy | W4 | IN_PROGRESS | 10 | 5 |
| CAP-05 Opportunity Engine | W5 | IN_PROGRESS | 5 | 4 |
| CAP-06 Business Studio | W6 | IN_PROGRESS | 3 | 1 |
| CAP-07 External Agent Marketplace | W6 | NOT_STARTED | 3 | 0 |
| CAP-08 Agent DAO & contribution economy | W7 | IN_PROGRESS | 3 | 1 |
| CAP-09 Token ecosystem & launch readiness | W9 | IN_PROGRESS | 4 | 2 |
| CAP-10 Financial operations & accounting | W8 | IN_PROGRESS | 3 | 2 |
| CAP-11 Founder personal-portfolio intelligence | W10 | IN_PROGRESS | 3 | 1 |
| CAP-12 Institutional Capital Intelligence | W10 | IN_PROGRESS | 3 | 4 |
| CAP-13 Security, custody & risk controls | W1 | IN_PROGRESS | 23 | 24 |
| CAP-14 Production integration & recovery | W11 | BLOCKED | 10 | 11 |
| CAP-15 Founder-Owned Autonomous Wealth & Revenue Engine | W5 | IN_PROGRESS | 8 | 10 |
| CAP-16 Institutional Portfolio, Adaptive Operating Model & Digital Twin | W0 | IN_PROGRESS | 34 | 10 |
| CAP-17 Autonomous Commerce & Distribution Engine | W6 | IN_PROGRESS | 22 | 6 |
| CAP-18 Adaptive Institution, Agent Workforce & Open-Ended Capability Evolution | W4 / cross-cutting | IN_PROGRESS | 38 | 5 |

Evidence-reference counts are not independent acceptance counts. CAP-16 and CAP-18 are cross-cutting capabilities, not additional waves.

## 3. Cross-wave technical risk assessment

### P0 — verification and branch integration
1. Establish an exact-SHA local test runner; GitHub Actions currently fails before steps with `runner_id=0`, empty runner name and no step records. Root platform cause is unconfirmed.
2. Resolve the stale dependency bases before any branch integration.
3. Refresh the canonical baseline and ensure the 12-wave/18-CAP acceptance registry has one source of truth.
4. Maintain no-merge/no-main-write boundary until explicit Owner approval.

### P0 — security and persistence
1. CoordinationFabric currently has a plaintext persistence path distinct from the encrypted mailbox. A production encryption provider is not configured.
2. RuntimeHost checks that an approval reference is non-empty but does not yet resolve a persisted, FGT-ratified immutable runtime-admission decision bound to the exact principal/profile/grants manifest.
3. ArtifactVault and portfolio snapshot registries span file and SQLite writes; process-kill recovery and reconciliation are not yet proven.
4. Mission Control route inventory has 198 method/path patterns. The 198-route matrix is a static contract inventory, not executed route coverage. Origin/Host checks are not authentication.
5. The 23-path Owner/Agent/anonymous GET regression suite is authored, not executed. The complete POST route policy, idempotency, transaction, audit and side-effect contracts remain to be tested.

### P1 — runtime reality
1. Prepared host and dormant worker provisioning must not be reported as running agents.
2. A profile, office desk, rank, mentor link, character or runtime_version does not establish process presence or authorization.
3. Model/provider candidates remain disabled until live terms, quotas, residency, evidence and independent benchmark requirements are met.
4. No automatic replay of uncertain external actions. Recovery requires Owner evidence and reconciliation.

### P1 — business/finance
1. Commercial quote approval is not delivery; payout evidence is not bank settlement; bank-reference matching is not bank authenticity.
2. Accounting draft/post paths must be reconciled with independently verified source statements, tax/FX treatment and immutable audit trails.
3. CAP-07 is a genuine scope gap, not an item to mark complete because the business studio exists.
4. Token design and reward simulation must not create rights, transferability, custody, issuance or implied financial claims.

### P1 — office / digital twin
1. Headquarters is a visualization/projection, not the source of truth or a runtime orchestrator.
2. Office event authenticity, replay, ordering, freshness, privacy and compartment access must be tested before movement/meeting animation is enabled.
3. The current angled 2D floor plan is not a full 3D world. 39 configured profiles are not 39 running agents.
4. All displayed state must be traceable to persisted events; ambient decoration must be visibly separate.

## 4. Verification recovery result (current)

Pinned PR #14 HEAD: `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`.

- Verifier: `scripts/verify_local.py`; Python 3.12+ and Node.js 20+.
- Checks: Python compileall; JSON parse for all config JSON; Node syntax check; standard-library unittest discovery.
- `pyproject.toml` declares Python >=3.11, while CI/verifier use Python 3.12. This needs an explicit compatibility decision/test matrix.
- CI run `45812099378`, job `139882280646`: failure before steps, runner ID 0, no runner name, zero steps, two-second duration; job logs unavailable (BlobNotFound).
- Current execution container has Python 3.13.5 and Node 22.16.0 but no WI checkout. No local verifier command was run.
- No hosted rerun or workflow_dispatch was initiated.

**Baseline: BLOCKED — no test-level result.** Tests are NOT_EXECUTED, not PASS and not test FAIL.

Detailed evidence: `docs/WI_VERIFICATION_RECOVERY_AND_BASELINE_2026-11-26.md`.

## 5. Mass closure execution strategy

Do not serialize all work behind one global CI issue. Use independent workstreams, but never bypass the tests/security gates for a dependent package.

### Workstream A — W0 and verification
- Reconcile PR graph and canonical acceptance registry.
- Resolve local checkout/execution path and Python version matrix.
- Establish baseline output and per-check results on exact SHA.
- Freeze source tree while establishing baseline.

### Workstream B — W1/W2 runtime and executive path
- Resolve runtime admission decision references and approval binding.
- Finish authenticated route contracts and POST side-effect matrix.
- Finish coordination confidentiality design and encrypted persistence.
- Complete process-kill/restart, revocation, lease, replay, idempotency and uncertain-outcome tests.
- Connect the office only to sanitized, authenticated, replayable projections.

### Workstream C — W3/W4 memory, Academy and workforce
- Complete compartmental encryption and retention migration.
- Prove Academy evidence ACL and assessor independence.
- Validate profile/department/skill/career registries against runtime consumers.
- Keep behavioral observations UNKNOWN below sample/confidence thresholds.

### Workstream D — W5/W6 commercial and opportunity
- Complete opportunity provenance, experiments and measured outcomes.
- Build CAP-07 only after the external-agent job contract, scoped identity, isolation, verification, disputes and settlement evidence are specified.
- Preserve no paid channel/customer outreach/provider activation under zero-budget mode.

### Workstream E — W7/W8/W9 contribution, finance and token readiness
- Verify contribution integrity and anti-collusion before rewards.
- Verify accounting invariants and reconciliation before treasury reporting.
- Token readiness remains a documentation/research/simulation state only until legal, security, independent audit and Owner gates pass.

### Workstream F — W10/W11 wealth and production
- Validate personal and institutional compartments separately.
- Backtests require out-of-sample data, cost/slippage assumptions, survivorship/look-ahead bias controls and reproducible reports.
- W11 only after test, security, backup/restore, deployment, observability and incident drills pass.

### Required closure evidence per package
1. Exact requirement/CAP/Wave mapping.
2. Exact source SHA and changed paths.
3. Real integration path (not an isolated helper).
4. Executed focused tests and complete regression output.
5. Negative/security/authorization tests.
6. Persistence, crash/restart and recovery evidence where applicable.
7. Independent review by a different reviewer or REVIEW_REQUIRED.
8. Updated docs, runbook, rollback/disable plan and residual risk.
9. Explicit ACCEPTED or BLOCKED decision. Never infer status from file counts or authored tests.

## 6. Work sequencing and concurrency

Parallelize design/audit and non-conflicting documentation, but keep code streams separated:
- W0 branch/verification work can proceed alongside W5/W6/W10 source audits.
- W1 confidentiality, approval admission and vault recovery are separate packages but share the verification gate.
- Office design/asset research can proceed in parallel; office runtime changes wait for authenticated event projection contracts.
- CAP-07 can be designed while W8/W9 are audited, but no external marketplace integration or provider account is enabled.
- Token research can proceed in parallel with W8 accounting design; token issuance cannot precede W8 and independent legal/security review.

## 7. Definition of "massively complete"

"Massive" means high-throughput, parallelized, evidence-led work—not lowering acceptance. A wave is complete only when all its mapped capabilities and exit criteria are accepted or explicitly split into separately authorized residual scope. Any disabled legal/provider/credential gate must remain visible and cannot be counted as operational.

No paid spend, no main writes, no merge, no rebase, no force push, no external money movement, no wallet signing, no token issuance, no production deployment and no Whetzy repository access are authorized by this plan.

## 8. Next immediate implementation block

1. W0: create a fresh branch/PR dependency reconciliation from current refs and resolve the verification checkout path.
2. W1: prepare narrowly scoped, testable fixes for coordination confidentiality, FGT runtime admission reference resolution and vault/snapshot reconciliation; no code acceptance until baseline/focused tests execute.
3. W2: complete the route-by-route auth/side-effect contract from the 198-row matrix.
4. In parallel, prepare the Virtual Headquarters technology evolution plan as a progressive enhancement of the existing 2D office, not a rewrite.


---

## 9. Supplemental technical audits added in this execution batch

The initial assessment is supplemented by four source-level reports and one cross-wave decision contract:

1. `docs/WI_HEADQUARTERS_IMPLEMENTATION_REALITY_AUDIT_2026-11-26.md` — exact 2D office, API/auth, presence producer integration, UI and HQ0–HQ10 reality.
2. `docs/WI_W3_W4_MEMORY_ACADEMY_TECHNICAL_AUDIT_2026-11-26.md` — memory/evolution controls, Academy evidence, certificate approval-reference gap, certificate/CareerService atomicity and succession projection gap.
3. `docs/WI_W5_W10_OPPORTUNITY_FINANCE_CAPITAL_TECHNICAL_AUDIT_2026-11-26.md` — opportunity, CAP-07, contribution economy, accounting, token readiness and Founder/institutional capital boundaries.
4. `docs/WI_CANONICAL_FGT_DECISION_REFERENCE_CONTRACT_2026-11-26.md` — reuse of InstitutionalGovernanceEngine to resolve exact FGT decisions, separate from Owner sessions and PolicyEngine tool approvals.
5. `docs/WI_HEADQUARTERS_GUIDE.md` on PR #14 was corrected in documentation-only commit `5b8907227e884697a60d864754e4d059f3043b33`: previous claims that Mission Control had no Owner authentication and all POST requests returned 405 were stale.

### Additional cross-wave priorities
- W1: runtime admission must resolve an immutable FGT decision bound to exact principal/profile/grants manifest.
- W3: sandbox remains absent; reflection artifact write can orphan before its DB transaction under process crash.
- W4: certificate approval reference is not resolved to a canonical FGT decision; certificate and career event are separate commits; succession current-state projection is mutable.
- W5: low-level commercial evidence accepts actor strings; only the authenticated facade may expose it to untrusted callers.
- W6: CAP-07 remains NOT_STARTED; job draft and assurance primitives do not equal an activated marketplace.
- W8: balanced journal does not prove bank authenticity, statutory accounting or tax treatment.
- W10: Founder personal database and encrypted vault are separated from WI_OPERATING, but cross-resource crash reconciliation and independent out-of-sample validation remain open.
- HQ: office is 2D SVG with event projection; PresenceService-to-runtime producer integration remains unproven; Three.js is deferred until authenticated projection and replay are hardened.

These audits remain static. No source behavior or acceptance registry status was changed. The 0/18 CAP acceptance baseline and W11 BLOCKED status remain authoritative.


## Current single-release and wave revalidation — 2026-11-28

### Canonical release vehicle

PR #25 is the single Draft integration PR targeting main:
- Head: integration/wi-single-release-2026-11-28
- Exact reviewed snapshot before this documentation refresh: 8bae2632dd40a6531d7eeadea00286aac9f7d4e3
- Base: main at bb51d49097b9f0c00734f32b4b05570a9b5349ec
- GitHub comparison: 2,603 commits ahead, 0 behind.
- PR snapshot: 507 changed files, 90,307 additions, 1,151 deletions; GitHub reports mergeable=true.
- State remains OPEN / DRAFT / unmerged. Mergeability does not certify tests, security or production readiness.
- No PR-triggered workflow run was returned for the exact snapshot. Full local verification and test execution remain required.

The PR inventory is distinct from the wave inventory:
- 5 PRs are merged into main (#2, #5, #6, #7 and #9).
- #3 and #4 were merged into architecture/evolution-memory-control-room, not main; their accepted unique work is ported into the candidate.
- #1 is closed unmerged and superseded.
- 15 source PRs remain open (#8, #10–#20 excluding #21, and #22–#24).
- #25 is the one canonical release PR. The source PRs remain preserved until the candidate is verified and their accepted/rejected disposition is safe to close.

### Acceptance identifier reconciliation

The master continuation acceptance registry contains 213 records with 213 unique IDs. The duplicate reported in an earlier audit no longer exists:
- G6-16 remains “Venture and product decision governance”.
- G6-20 is “External Provider Identity and Capability Dossiers”.
- The generic unique-ID regression remains in tests/test_master_continuation_acceptance.py, and a dedicated regression now protects the distinct G6-16/G6-20 meanings.

Current registry status distribution:
- PASS: 3
- IN_PROGRESS: 135
- NOT_STARTED: 73
- BLOCKED: 2
- WAIVED: 0

These are acceptance-record states, not completion percentages and not evidence that tests passed. No status was promoted merely because a file was integrated.

### What the single release now contains

The candidate includes the two-division institutional model, the six Business Ventures & Revenue studios, the 39-profile Academy learning-path manifest, the 46 curricula, non-binding candidate pools and the static roster audit. Whetzy remains a separately compartmentalized portfolio business. Commercial Director and studio-lead roles remain vacant, candidate pools are not staffing assignments, EUR 0 remains the default budget, and no agent principals or model providers are enabled.

### Remaining canonical waves

The canonical roadmap has twelve waves, W0 through W11. Under the documented completion rule—integrated, independently tested, secure, operationally observed and accepted—none is fully closed in the current wave register:
- W0–W10: IN_PROGRESS
- W11: BLOCKED

Therefore 12 wave gates remain open, including the current W0 consolidation wave. Once W0 closes, 11 subsequent wave gates remain (W1–W11). Several implementation scopes have been closed for sequencing, but that is not equivalent to wave acceptance or operational completion.

W11 remains blocked by exact-SHA verification, accepted security/recovery evidence, production deployment controls and operational drills. Do not mark the overall program complete until all twelve wave gates meet their acceptance criteria and FGT approves the release.



## Institutional governance docket workspace integration — 2026-11-28

A read-only FGT docket register/detail projection has been added over the existing InstitutionalGovernanceEngine and RuntimeHost. Mission Control exposes FGT-only GET endpoints for the bounded docket inventory and a single canonical docket detail. The Headquarters executive UI renders actual persisted docket status, attendance, motions, amendments, recusals, votes, resolution and decision-journal count. It does not create meetings, attendance or decisions.

A static delivery bug was also corrected: Mission Control now serves office-3d.js and wealth-capital.js, both referenced from ui/index.html. verify_wi.py now syntax-checks all three shipped JavaScript entrypoints. HTTP regression coverage and unit tests have been authored.

Acceptance items advanced to IN_PROGRESS: G2-10, GOV-04, GOV-06 and G11-04. The acceptance test now checks the expanded canonical phase set instead of the obsolete exactly-ten-phase assertion. The actual tests have not been executed and remain reserved for final local verification.


## WI Business Ventures & Revenue Mission Control projection — 2026-11-28

Added GET /api/owner/business-ventures/division, an FGT-only read projection joining the institutional_divisions, venture_studio_staffing, agent roster and Academy learning-path registries. It returns the division mandate, six studios, candidate profiles with real enrollment/qualification states, vacant Director/studio-lead posts, zero active assignments, EUR 0 default budget and independent portfolio boundaries. It explicitly does not claim collected revenue and reports customer-contact/spend/Whetzy-write flags as disabled.

The existing W6 Business Studio workspace now renders this division projection after FGT authentication. This is an organization and staffing view only; it creates no appointments, principals, assignments or permissions. Regression coverage is authored but not executed.



## G6-16 — Institutional decision proof consumed by Ventures and product releases — 2026-11-28

The existing InstitutionalGovernanceEngine now exposes an FGT-authenticated ratification proof. VentureStudioService verifies that proof before OWNER_DECISION, APPROVED_PILOT, REJECTED or PARKED transitions; VentureFoundry stores the docket ID and digest in an append-only venture_governance_decisions table. RuntimeHost injects the same governance engine into VentureStudioService.

ReleaseReadinessService also requires a ratified FGT docket for new release approvals and persists its ID/digest beside artifact and manifest hashes. Existing approval databases are migrated additively without dropping historical records. Mission Control Venture Studio and product-release forms now collect the docket ID; the backend independently verifies the resolution.

G6-16 is IN_PROGRESS. Unit/HTTP tests are authored but not executed; migration recovery, concurrency, independent security review and browser E2E remain open. See docs/WI_GOVERNANCE_DECISION_GATES_VENTURES_RELEASES_2026-11-28.md.



## Commercial studio mission catalog — 2026-11-28

A separate config/venture_studio_mission_templates.json and JSON Schema define exactly one draft mission template for each of the six studios. Each template has a problem/customer hypothesis, scope, deliverables, evidence requirements, acceptance criteria and success metrics. All six are DRAFT_PROPOSAL with EUR 0 and no customer contact, external publication, paid spend, contracts, production deployment or Whetzy data/write access.

Mission Control's FGT-only Business Ventures projection now returns the templates and the Headquarters panel renders them as draft internal work. This does not activate workers, staff candidates or authorize delivery. Customer data remains public/synthetic only until the independent privacy/tenant-isolation gate is accepted.



## Commercial mission catalog, governance-bound execution and W0 audit update — 2026-11-28

### Business Ventures & Revenue operations blueprint
- FGT-only GET /api/owner/business-ventures/division now projects the two-division structure, six studios, 39 profile candidates and Academy status, zero staffing assignments and EUR 0 default budget.
- config/venture_studio_mission_templates.json and its JSON Schema define six DRAFT_PROPOSAL internal missions (AI automation audit, market-intelligence brief, digital-solution sandbox prototype, Creative & Growth draft kit, BI dashboard prototype and Micro-SaaS validation pack).
- Every template requires evidence and acceptance criteria; all remain EUR 0, public/synthetic/Owner-supplied non-sensitive data only, and external contact, publication, paid spend, contracts, production deployment and Whetzy data/write access stay disabled.
- Mission Control renders the studio portfolio and draft mission deliverables/metrics. It does not create assignments, customers, prices or revenue.

### G6-16 — decision proof bound to exact target
- InstitutionalGovernanceEngine.require_owner_ratified_resolution requires FGT session, RATIFIED/RATIFY decision, digest and target-specific evidence references.
- Venture Foundry requires venture:<id>, venture-stage:<target> and venture-decision-evidence:<exact_evidence_ref> for OWNER_DECISION, APPROVED_PILOT, REJECTED and PARKED. The FGT ratification must also be within the configured freshness window and not permanently invalidated. The docket/digest is preserved in append-only decision history, and stage update plus EventLedger event are written in one SQLite transaction.
- Release Readiness requires release-version:<version_id> and release-manifest-sha256:<manifest_sha256>, stores the proof beside artifact/QA/rights/manifest hashes, and enforces single-use docket IDs for release approvals. Existing approval rows are preserved by additive migration.
- Mission Control exposes the docket fields for venture transitions and release approval; backend revalidates the resolution and exact target bindings.

### Agent deliberation detail
GET /api/agent/governance/dockets/{docket_id} exposes full docket/motion/amendment/attendance/vote/recusal/resolution detail only to an authenticated Agent with an active seat in that body. Unseated access remains 403. The projection is read-only and FGT retains decision authority.

### W0 static release-contract audit
- scripts/wi_release_contract_audit.py and tests/test_wi_release_contract_audit.py check config JSON syntax, local schema $refs, acceptance contracts, local index links, duplicate literal API routes (warning-only) and ui/index.html local assets against the Mission Control allowlist.
- scripts/verify_wi.py includes this audit along with the roster/studio/missions integrity audit.
- config/mission template JSON and schema were added; prior 67-file JSON parse sweep is supplemented by parsing the two new files and refreshed acceptance/status registries. The current config catalog is 69 files. Full schema-instance validation and all tests remain part of the clean local final run.

### Acceptance and release boundary
- Master acceptance: 213 controls, 213 unique IDs; current totals 3 PASS, 137 IN_PROGRESS, 71 NOT_STARTED, 2 BLOCKED and 0 WAIVED.
- G6-16 remains IN_PROGRESS; the new venture/release governance tests are authored but not executed.
- Canonical roadmap remains 12 waves W0–W11: W0–W10 IN_PROGRESS and W11 BLOCKED. All 12 waves remain unclosed under the full definition of done; 11 waves remain after W0 closes.
- PR #25 remains the only canonical release PR to main and must stay OPEN / DRAFT until final local verification and FGT approval.
- No agents, providers, paid operations, customer outreach, Whetzy writes, wallet, live trading, merge or deployment were activated.


## Current PR #25 acceptance-registry reconciliation — 2026-11-28

The historical figures above describe the PR #20 snapshot and are not the current release-candidate denominator. The current PR #25 config/master_continuation_acceptance.json was parsed directly and contains 213 records with 213 unique IDs:

| Registry state | Count |
|---|---:|
| PASS | 4 |
| IN_PROGRESS | 140 |
| NOT_STARTED | 67 |
| BLOCKED | 2 |
| WAIVED | 0 |
| Total | 213 |

The four PASS records are G0-01, G0-02, G0-04 and G0-06. Both BLOCKED records are G1-16 and G1-17. This does not close W0: W0 still has outstanding integration, exact-SHA verification, test execution and CI/runner gates. The 12 legacy waves W0–W11 therefore remain unclosed; W0–W10 are in progress and W11 is blocked. After W0 is accepted, 11 subsequent wave gates remain.

The new governance, Academy and artifact-review tests in this continuation have not been executed and do not change these counts. No test status was promoted by documentation or static review.
