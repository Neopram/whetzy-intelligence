# WI single-release integration ledger — 2026-11-28

**Repository:** `Neopram/whetzy-intelligence`  
**Integration branch:** `integration/wi-single-release-2026-11-28`  
**Base:** `main` at `bb51d49097b9f0c00734f32b4b05570a9b5349ec`  
**Status:** active Draft release candidate; no merge, deployment, runtime activation or test-pass claim.  
**Owner authority:** FGT.

## 1. Purpose

This ledger records the actual source-PR disposition and file/feature integration into one canonical branch. It distinguishes:
- merged to `main` already;
- integrated into the single-release candidate;
- preserved as historical/superseded design;
- excluded from the operational release with a reason;
- not yet verified.

It is not a declaration of production readiness.

## 2. Source PR inventory and disposition

| PR | State at snapshot | Disposition in single-release candidate |
|---:|---|---|
| #1 | Closed, not merged | Superseded by #2; its branch is behind main with no unique commits. Historical record retained. |
| #2 | Merged to main | Already in base history; no re-merge. |
| #3 | Merged to `architecture/evolution-memory-control-room`, not main | Ported its unique isometric renderer, projection test, roadmap and relevant UI/CI changes manually into this candidate. |
| #4 | Merged to `architecture/evolution-memory-control-room`, not main | Its completion program is preserved under `docs/archive/PR4_100_PERCENT_INSTITUTIONAL_COMPLETION.md`; PR #20 is the active master baseline. |
| #5 | Merged to main | Already in base history; AQIL foundation retained. |
| #6 | Merged to main | Already in base history; research/signal foundation retained under existing risk boundaries. |
| #7 | Merged to main | Already in base history; institutional mission retained. |
| #8 | Open Draft; originally non-mergeable | Knowledge engine backend, safe ingestion, configs, tests, Owner-authenticated read-only API, UI observatory and HTTP regression test ported manually. |
| #9 | Merged to main | Already in base history; Whetzy stewardship foundation retained. |
| #10 | Open Draft | Runtime kernel capability is represented by later #14/#24 tree. Its 42 unique commits relative to the #14 common ancestor were checked: no source paths exist only on #10; the current integrated versions have more implementation symbols and expanded tests. Older test intents were matched to newer equivalent/stronger cases. No blind cherry-pick. |
| #11 | Open Draft | Its Venture Foundry, operations and research stack is in the #13/#14 ancestry included by #24. |
| #12 | Open Draft | Its coordination and bounded-autonomy stack is in the #13/#14 ancestry included by #24. |
| #13 | Open Draft | Confirmed ancestor of #24; compare reports #24 ahead with zero commits behind #13. Included through #24. |
| #14 | Open Draft | Confirmed direct base of #24; included as the institutional operating platform. |
| #15 | Open Draft | Model orchestration module, policy, docs and tests ported. Eight unique acceptance items G1-11 through G1-18 merged into the canonical acceptance registry. Provider activation remains disabled pending trusted secret storage, terms, quotas and live E2E evidence. |
| #16 | Open Draft | Contribution ledger, policy template, tests and Founder Wealth/Agent Economy contract ported. No wallet, payout or settlement authority added. |
| #17 | Open Draft | Token Launch & Market Intelligence config/docs ported. |
| #18 | Open Draft | Decimal-hardened token agent implementation and tests selected as the final source version, replacing the older #17 source/test blobs. Paper-only; no live orders, minting, custody, signing or publication. |
| #19 | Open Draft | Conflicts with #20 on the master document and wave ordering. Original document and wave registry preserved in `docs/archive/PR19_*`; its active config path removed. #20 is canonical: W8 Financial Operations, W9 Token Readiness. |
| #20 | Open Draft | WI 2.0 master transformation, acceptance registry, crosswalk, founder-wealth and behavioral-science docs, and acceptance tests ported. Its overlapping README/verifier files were not allowed to overwrite the later #24 versions. |
| #21 | No PR in API inventory | No corresponding open PR record found. |
| #22 | Open Draft | Multichain wallet/trading/event-token specification and template ported as DESIGN_ONLY, zero-budget, read-only research/paper mode. No wallet or venue connected; no live execution. |
| #23 | Open Draft | 91 changed paths inventoried. Audit docs, transformation acceptance config and tests ported from its branch tree; overlapping README and verifier files preserved from #24. |
| #24 | Open Draft | Primary runtime/scheduler/engineering stack integrated as the initial merge commit onto current main. Subsequent consolidation and new UI/docs changes continue on the integration branch. |

## 3. Non-PR branch audit

The repository exposed 25 branches at the audit snapshot.

- `architecture/evolution-memory-control-room`: contained 21 commits and 10 changed paths not present in main. Relevant PR #3/#4 content is now represented in the candidate; newer #24 UI/runtime files were preserved and the 3D module was adapted rather than copying the old full UI wholesale.
- `feat/virtual-headquarters-3d`: source branch for PR #3; its renderer and test are represented in the candidate.
- `program/100-percent-institutional-completion`: source branch for PR #4; its program is preserved in the archive.
- `demo/public-preview`: 14 unique commits and 7 files under `demo/`. Its README explicitly states that identities, missions and RPG activity are fictional, localStorage-backed and disconnected from WI runtime/Whetzy. It is not a PR and is not included in the operational release candidate; keep it as a separate optional static demo until separately reviewed and deliberately deployed.
- `bootstrap/phase-00`: no commits ahead of main; no unique changes to port.
- Merged PR branches #2, #5, #6, #7 and #9 are behind main at the snapshot; their changes are already in the base history.
- The other open-PR branches are represented in the PR disposition table above.

## 4. Material conflict decisions

### PR #19 versus PR #20

PR #19's wave registry places Token Readiness at W8 and Financial Operations at W9. PR #20's master transformation explicitly resolves this dependency in the safer order: Financial Operations at W8, Token Readiness at W9. The #19 source is preserved as historical evidence only. There must be one active registry and one canonical master document.

### PR #10 versus #14/#24

PR #10 has 42 commits not in #14's ancestry. However, the current #14/#24 tree contains all paths touched by #10, and the compared core modules have expanded implementations. The current test suite contains more tests and newer equivalents for the older policy, owner-authentication, runtime quota and scheduler checkpoint cases. This is a semantic supersession decision, not a claim that all 42 commit diffs have been independently proven equivalent. The final review must keep this item visible.

### PR #8 versus current Mission Control

PR #8's original Mission Control/UI was based on an older prototype. Only its knowledge service, allowlisted fetch adapter, feed parser, configs and tests were ported as source files. Its read-only observatory API was adapted to current Owner-session authentication and current Mission Control. The current Headquarters UI received the observatory projection without replacing the later runtime, finance or governance screens.

### PR #3 versus current Headquarters

The original PR #3 app/index/style files were not copied wholesale because they predate the current 179k-character app and larger Mission Control interface. The independent `ui/office-3d.js` renderer and `tests/test_office_renderer.js` were ported; current `ui/app.js` and `ui/index.html` were adapted with 3D/2D mode, camera rotation/reset controls and renderer integration. The current manual-only CI workflow gained a Node renderer contract test; the PR #3 workflow itself was not copied.

## 5. Integration batches recorded

1. Base merge: current main + #24 tree, with a two-parent integration commit. Four main-only foundational files were compared against the #24 versions; the #24 versions contained the identifiable main sections/controls and extended them.
2. WI 2.0: 98 paths from #20/#23 plus the #19 wave registry initially ported; the #19 registry was subsequently archived and removed from the active config path.
3. Model/economy/token: 17 additive paths from #15/#16/#17/#18/#22; 8 G1 acceptance items added to the 213-item canonical registry.
4. Knowledge: 13 backend/config/doc/test paths from #8, plus Owner-authenticated API, UI observatory, styling and HTTP contract test.
5. Headquarters: #3 renderer and test added; #3/#4 documentation preserved; current UI and manual CI adapted.
6. Business Ventures & Revenue: institutional division and single-release strategy documents created earlier in this branch and indexed.

## 6. Current safeguards

- `main` remains unchanged.
- All source PRs remain open/closed in their original states; no source PR was merged or closed by this integration work.
- No force-push or history rewrite was used.
- PR #19's conflicting config is not active.
- Wallets, custody, private keys, live trading, token issuance, money movement, paid providers, outbound customer actions, Whetzy writes and production deployment remain disabled.
- Runtime/worker startup is not performed.
- GitHub Actions remains manual-only. No CI run was triggered by this integration work.
- The new integration branch has not had its Python suite, Node syntax checks, browser E2E, recovery/concurrency, security or backup/restore tests executed.

## 7. Release candidate gates

The branch may become the one final PR only after:
1. Full file/commit provenance matrix and independent review of the remaining high-risk overlaps.
2. JSON/schema validation and Python/Node syntax checks.
3. Full unit/HTTP/integration suite on exact candidate SHA.
4. Browser E2E for Mission Control, knowledge observatory and 2D/3D Headquarters interactions.
5. SQLite multi-process race, interruption/recovery, migration and rollback tests.
6. Independent security/privacy/financial-control/research review.
7. Whetzy isolation and no-live-trading/custody negative tests.
8. Backup/restore, kill switch, startup/shutdown and operational runbooks.
9. Exact SHA release manifest and explicit FGT merge/deployment approval.

A Draft PR is a review vehicle, not permission to merge or deploy. The final release must be one PR to main and one Owner-approved deployment, with the deployed SHA matching the approved candidate.

## 7. Agent institution, Academy and Business Ventures staffing batch — 2026-11-28

The following artifacts are now part of the candidate branch:

- Institutional division overlay for WI Institutional Operations and WI Business Ventures & Revenue; Whetzy stays a separate portfolio business.
- Six Business Ventures studios with 23 candidate-pool references, all roles unassigned/vacant and current assignments empty.
- Academy curriculum expansion from 4 to 46 records (42 additions).
- Learning-path manifest covering all 39 registered profiles with home-department courses and proposed mentor IDs.
- Read-only integrity audit script, corresponding unit tests and unified-verifier integration.
- Agent institution/Academy implementation document and controlled-activation runbook.
- W4 Academy plan, documentation index, master continuation execution program and single-release plan updated.

Static remote-content reconciliation was performed against the branch registries: 39/39 profiles are represented; all curriculum, skill, prerequisite, department, mentor, studio candidate and room references resolve; no new agent or department identity was created.

The staffing pools are non-binding capability candidates only. No person/agent has been appointed to the new division; the Commercial Director and studio leads remain vacant. The 39 learning paths are NOT_ENROLLED / NOT_ASSESSED / PROFILE_ONLY. Runtime principals, Headquarters presence assignments and enabled models remain zero.

The new Python audit and its unit tests are authored but not executed. This batch does not authorize runtime, worker, provider, financial, customer-facing, Whetzy-write or deployment activity.


## 8. Additional reconciliation — existing Business Ventures registry and acceptance ID repair

A deeper tree inspection found that the candidate already contained canonical registries from the existing engineering stack:
- `config/institutional_divisions.json`
- `config/venture_studio_staffing.json`

These already define WI Institutional Operations, WI Business Ventures & Revenue, the six commercial studios, shared-service mappings, vacant commercial-director/studio leads, no active staffing assignments and EUR 0 default budget. They also preserve Whetzy as a separate portfolio business and Financial Intelligence as research/paper-only.

To avoid creating competing sources of truth, the temporary duplicate `wi_institutional_division_model` config/schema was removed. The regression test now validates the existing canonical registries, and structural schemas were added at `config/institutional_divisions.schema.json` and `config/venture_studio_staffing.schema.json`.

A separate pre-existing acceptance registry defect was found in the #24 source tree: two different controls shared ID `G6-16`. The external-provider identity/capability dossier control was renumbered to `G6-20`, preserving the venture/product governance control as `G6-16` and preserving the global `GOV-11` mirror. The registry now contains 213 records with unique IDs. Regression coverage already asserts ID uniqueness.


## 9. Candidate structural checks performed (not a test-suite pass)

On the candidate branch:
- All 67 versioned `config/*.json` files were fetched and parsed successfully.
- `config/master_continuation_acceptance.json` contains 213 records and 213 unique IDs after the G6-20 correction.
- The archived PR #19 wave registry also parses as JSON.
- `ui/app.js`, `ui/office-3d.js` and `tests/test_office_renderer.js` passed isolated V8 parse-only checks. This is syntax validation, not Node's test runner.
- The isometric renderer module was loaded in an isolated V8 context with a minimal room/agent fixture. It produced room, desk and agent markup, the floor label, and a different projection after camera yaw changed. This is a focused renderer smoke check, not browser E2E.
- UI integration was statically checked: the renderer script loads before `app.js`; the 2D/3D toggle, camera controls, SVG canvas and Knowledge Observatory DOM anchors exist; current JS references the renderer and Owner knowledge endpoints.
- The manual-only workflow was checked to have `workflow_dispatch` and no `push` or `pull_request` trigger.

Not performed:
- Python compileall or unittest discovery;
- Node `--check`/Node test runner on an actual Node runtime;
- browser E2E or accessibility tests;
- SQLite process-race, recovery, migration/rollback, backup/restore;
- security red-team or live provider round trips.

These checks do not change the Draft/release-blocked status.


## Final single-release status and acceptance reconciliation — 2026-11-28

At the 8bae2632dd40a6531d7eeadea00286aac9f7d4e3 snapshot, PR #25 was OPEN / DRAFT / unmerged, targeting main@bb51d49097b9f0c00734f32b4b05570a9b5349ec. GitHub reported 2,603 commits ahead, 0 behind, 507 changed files, +90,307/-1,151 and mergeable=true. No PR-triggered workflow run was associated with that exact SHA.

The current open-PR inventory is 16: PR #25 plus 15 source PRs. Five source PRs are merged into main (#2, #5, #6, #7, #9); #3/#4 were merged only into architecture/evolution-memory-control-room and their unique accepted work is ported; #1 is closed unmerged/superseded. Do not close the 15 source PRs until final verification and merge.

The master continuation acceptance registry has 213 records and 213 unique IDs. G6-16 remains Venture and product decision governance; G6-20 is External Provider Identity and Capability Dossiers. A dedicated regression assertion protects both identities. Status totals are 3 PASS, 135 IN_PROGRESS, 73 NOT_STARTED, 2 BLOCKED and 0 WAIVED; no status was promoted due to file integration alone.

The current WI 2.1 wave table contains 12 waves (W0–W11): W0–W10 IN_PROGRESS, W11 BLOCKED. All 12 wave gates remain open under the full completion definition; 11 subsequent wave gates remain after W0 closes.

Business Ventures & Revenue remains an institutional division overlay with six studios and 23 candidate references, but no appointed Director, studio lead or active assignment. The 39 agent paths remain NOT_ENROLLED / NOT_ASSESSED / PROFILE_ONLY. Whetzy remains separate. Runtime principals, Headquarters presence and enabled model providers remain zero.


## 10. PR changed-path traceability pass

Changed-file inventories were fetched for every PR number #1–#24. #21 has no PR record. The 23 PRs with records account for 869 per-PR changed-path entries; 864 paths exist exactly in the candidate tree. The five non-exact path cases are all explicitly reconciled:

| PR | Path not present under original spelling | Reconciliation |
|---:|---|---|
| #3 | `docs/WI_WHETZY_INTEGRATION_BOUNDARY.md` | Preserved as `docs/archive/PR3_WI_WHETZY_INTEGRATION_BOUNDARY.md`. |
| #4 | `docs/100-percent-institutional-completion.md` | Preserved as `docs/archive/PR4_100_PERCENT_INSTITUTIONAL_COMPLETION.md`; #20 remains the active completion baseline. |
| #7 | `docs/WI_WHetzy_PRODUCT_STEWARDSHIP.md` | This mixed-case duplicate existed in main but is removed by the later #24 tree. The candidate retains canonical `docs/WI_WHETZY_PRODUCT_STEWARDSHIP.md`, whose decision pipeline includes post-release evaluation. This also avoids case-collision problems on Windows filesystems. |
| #19 | `config/wi_2_0_transformation_waves.json` | Preserved as `docs/archive/PR19_wi_2_0_transformation_waves.json`; not active because its W8/W9 ordering conflicts with #20. |
| #24 | `docs/WI_WHetzy_PRODUCT_STEWARDSHIP.md` | Intentional deletion of the same mixed-case duplicate; canonical uppercase path remains. |

All other changed paths from #1–#24 are present in the candidate tree. This is path-presence accounting, not proof that every source line or behavior is semantically equivalent. PR #10's divergent 42-commit history remains a focused semantic-review item as recorded above.


## 11. High-risk activation flags reviewed

Static inspection of the integrated configuration confirmed:
- Model provider candidates default disabled; zero-budget mode is enabled; paid fallback and paid-model activation are reserved/false.
- Model orchestration reserved actions for purchases, provider account creation, spend-limit increases, paid models, wallet signing, live trading, money movement and production deployment are false.
- Token-launch template disables mainnet deployment, mint/burn, public/private sale, exchange listing, live buy/sell orders, wallet custody/signing, fundraising, paid ads and automatic external publication.
- Multichain template has `live_trading.enabled=false`, both chain live-execution flags false, all listed venue live-execution flags false, mainnet token creation false and wallet/live-trading kill switches enabled. Paper mode is a simulation setting, not a live-order authorization.
- Wallet manifest has `live_execution.enabled=false` and `transaction_signing_by_agents=false`; owner wallet signing is required for any separately approved future action.
- Knowledge ingestion is public-read-only, default source disabled and source allowlist empty.
- Whetzy integration keeps WI ownership/custody/equity claims false, read-only repository access, disabled product/business intelligence sources pending privacy/provider review, separate ledgers/accounts and no money movement. Production writes and customer-impacting actions remain Founder-reserved.

These are configuration inspections only; negative runtime tests and external security review remain required.


## 12. PR #10 focused test-intent reconciliation

The current candidate's test files were compared against the #10 source branch for owner authentication, policy, runtime, scheduler and reconciliation:
- Owner authentication: all six source test intents remain represented; the tampered/wrong-owner case is retained under a clearer name, and the implementation explicitly validates the `wi-owner` audience.
- Policy: all seven source tests remain; exact-action approval is strengthened with authenticated session binding, target/scope/nonce binding, Decimal amount limits, reserved-action denial and revoked-session tests.
- Runtime: all 17 source tests remain; the candidate expands coverage for bounded retries, cancellation before provider invocation, clearance checks, resource-budget reservation/settlement, artifact-vault fail-closed behavior and mailbox budgets.
- Scheduler: all 11 source tests remain; the candidate adds rollback-on-audit-failure cases for each durable transition, concurrent claimant exclusion, fenced leases, idempotent reconciliation, dependency gating and qualified-reviewer checks.
- Reconciliation: all nine source tests remain; the candidate adds shared-ledger fail-closed behavior, in-progress/uncertain action inventory and atomic tool-budget reconciliation.

This supports treating #10's 42 divergent commits as superseded by the later integrated tree, rather than replaying older implementations over newer runtime contracts. It remains source-level comparison only; the candidate's tests have not been executed.


## 13. CI cost-control verification

The candidate contains one GitHub Actions workflow: `.github/workflows/ci.yml`. Its only trigger is `workflow_dispatch`; there are no `push` or `pull_request` triggers. The workflow list was checked and the GitHub Actions API reported zero runs for the integration branch at the time of inspection. No Actions minutes were intentionally consumed by this consolidation work.


## 14. Single-deployment cutover preparation

`docs/WI_SINGLE_RELEASE_CUTOVER_RUNBOOK.md` is now indexed. It defines one staged deployment from the merged PR #25 SHA, exact-SHA verification, backup/migration, smoke/E2E, one Owner-approved promotion, source-PR closure only after traceability, and rollback.

A deployment topology blocker is explicit: Mission Control currently binds to loopback only and rejects non-loopback hosts. No public deployment target is assumed. Do not expose the prototype directly to the internet or remove the loopback guard. Remote deployment requires a separately reviewed private network/reverse-proxy design, TLS, trusted-origin/CSRF controls, session-secret management and threat-model approval.


## 15. One-commit release strategy

Repository metadata confirms `allow_squash_merge=true`. Since the goal is one unified release commit on `main`, the recommended final operation is Squash and merge of PR #25 after all gates pass. This consolidates the 2,600+ candidate/source commits into one mainline commit while preserving the original PRs, branch refs and this provenance ledger for audit. This is a recommendation only; no merge was performed.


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
- Venture Foundry requires venture:<id> and venture-stage:<target> for OWNER_DECISION, APPROVED_PILOT, REJECTED and PARKED. The docket/digest is preserved in append-only decision history, and stage update plus EventLedger event are written in one SQLite transaction.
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


## Canonical roadmap and WI-only master chain reconciliation — 2026-11-28

- Ported the documentation-only source changes from PR #26 into the canonical PR #25 candidate: docs/ROADMAP.md now defines the institutional roadmap through phase 20, including Venture Foundry & External Revenue Operations; root WI_ROADMAP.md is a compatibility pointer to the canonical document.
- Added docs/WI_MASTER_TRANSFORMATION_EXECUTION_CHAIN_2026-11-28.md, extracting WI-specific requirements, excluding Whetzy product implementation, mapping legacy W0–W11 to canonical phases 00–20, and resuming the interrupted governance/runtime/Academy/HQ/venture/finance work.
- PR #26 remains open as provenance; its changes have been ported, not merged. PR #25 remains the sole WI release candidate.
- Baseline: PR #25 HEAD 06371c99703f54ee88235e2c7402cdb05494b007, base main bb51d49097b9f0c00734f32b4b05570a9b5349ec, 2,738 commits ahead / 0 behind, 518 changed files. Refresh before subsequent writes or verification.
- Documentation reconciliation only. No tests executed, no acceptance status promoted, no runtime/provider/agent/financial action activated, no merge/deployment and no Whetzy repository modification.

## G6-16 release approval target-binding defect and correction — 2026-11-28

Source inspection identified a mismatch between the intended governance contract and ReleaseReadinessService: the service called require_owner_ratified_resolution without required_evidence_refs, so any ratified docket could pass the governance check regardless of the exact version/manifest being approved. The service now computes the canonical manifest digest first, requires both release-version:<version_id> and release-manifest-sha256:<digest>, validates the returned proof fields and inserts under BEGIN IMMEDIATE. Existing unique indexes enforce one-time docket and version consumption; duplicate use maps to ReleaseReadinessError. Tests cover exact proof, mismatched proof and docket reuse. Tests are authored, not executed.

## W4 Academy transactional corrections — 2026-11-28

Reconciled the historical W4 audit against current PR #25 source. Dormant profile bootstrap and assessment-to-skill projection are already corrected in the current tree. The interrupted continuation then found that Academy certificate issuance referenced undefined career_evidence_ref and committed the certificate before the career projection. Fixed by using the verified assessment evidence reference and CareerService.record_in_transaction inside the same SQLite transaction. Certificate revocation now writes stale-skill career events in the same transaction as the revocation. Added failure-injection tests for both issue and revoke rollback. W4-02 reviewer artifact access remains open; no broad department ACL was introduced. Tests authored, not executed.

## W4-02 scoped Academy artifact review access — 2026-11-28

Implemented an Owner-only, per-artifact/per-review-case grant workflow. EncryptedArtifactVault now records immutable grant metadata plus append-only GRANTED/REVOKED events, validates enabled qualified assessor principal and department, caps expiry to seven days/artifact expiry, revalidates the grant on read and records review grant/case provenance. AcademyService consumes grants for evidence review and Mission Control exposes Owner-only grant/revoke endpoints. Tests added for vault scope/revocation and HTTP authorization. No broad ACL was introduced. Tests remain authored, not executed; end-to-end runtime evidence and independent security review remain open.

## Continuation update — 2026-11-28 (current GitHub snapshot)

- PR #25 remains OPEN / DRAFT / unmerged / mergeable=true.
- Branch: integration/wi-single-release-2026-11-28.
- HEAD: f6fa7518f083344809cccf1ab7edc4e17e13119f.
- Base main: bb51d49097b9f0c00734f32b4b05570a9b5349ec.
- Comparison: 2,776 commits ahead, 0 behind.
- PR diff: 521 files, +94,652 / -1,274.
- Exact-HEAD GitHub workflow runs: none returned.
- Source PR #26 remains OPEN and unmerged; its two roadmap documents are ported to PR #25, preserving the source PR for provenance.
- No tests executed. All newly added tests remain TEST_AUTHORED. No merge/deploy or runtime/provider/agent/financial activation occurred. Whetzy repository was not modified.

## Mission Control route delta — Academy review grant API — 2026-11-28

Added POST /api/owner/academy/artifact-review-grants and POST /api/owner/academy/artifact-review-grants/revoke. They use the existing POST Origin check, Owner authentication, AcademyService Owner façade and EncryptedArtifactVault authority checks. Direct HTTP test covers Owner grant/revoke and Agent denial. Historical 198-route count is not presented as current; exact full recount remains a gate. Test authored, not executed.

## Acceptance registry and remaining wave count — 2026-11-28

Parsed current config/master_continuation_acceptance.json: 213 unique controls; PASS 4 (G0-01, G0-02, G0-04, G0-06), IN_PROGRESS 140, NOT_STARTED 67, BLOCKED 2 (G1-16, G1-17), WAIVED 0. No tests were executed and no statuses were promoted in this continuation. W0 remains open; W0–W10 are IN_PROGRESS and W11 BLOCKED. Twelve legacy waves remain unclosed; eleven remain after W0 closure.

W4-02 follow-up hardening: exact payload keys enforced on both Owner endpoints, duplicate active grants rejected, newest grant event authoritative, and no fallback to older grants after revocation. Regression tests added; not executed.


## Scheduler recovery hardening — 2026-11-28

The single-release candidate now closes two recovery gaps found during the repository-wide scheduler continuation:

1. `TaskScheduler.owner_release_after_reconciliation` rejects requeue while any primary reservation for the task or auxiliary reservation correlated to the task/mission remains `RESERVED`. The checks and queue transition share one `BEGIN IMMEDIATE` transaction.
2. `OwnerSessionAuthority.verify` supports a caller-owned SQLite connection. The authenticated release path verifies the session, current signing-key fingerprint, nonce and revocation state inside the same transaction that changes the task state, eliminating the check/revoke race.

Added regression coverage in `tests/test_scheduler.py` and `tests/test_owner_auth.py` for primary and auxiliary reservation gates, successful release after settlement, transaction-bound session verification and revoked-session denial. All three new test methods are authored but NOT EXECUTED.

Acceptance controls G1-05 and G1-07 were updated with evidence; both remain IN_PROGRESS. Registry totals remain 214 unique controls: 4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED, 0 WAIVED. No Actions run, test suite, real migration, crash/restart test, two-process contention test, HTTP/browser E2E or independent review was performed. No merge, deployment, runtime/provider/worker activation, paid spend or financial action occurred.


## Queue-writer parity continuation — 2026-11-28

- `TaskScheduler.enqueue` now revalidates the persisted parent mission status and department, plus dependency existence and same-mission membership, inside `BEGIN IMMEDIATE` before insertion. The earlier MissionStore read is a fast precheck only.
- The intentional direct `MissionPlanDispatcher` queue writer now applies the same secret-bearing payload validator as `TaskScheduler.enqueue`, enforces the 32 KiB task payload cap and bounds the assigned principal ID. It preserves the atomic mission approval + mission transition + task batch + ledger transaction.
- Added regressions for stale parent-state rejection and direct-writer validator failure rollback.
- Total new test methods in the scheduler recovery/parity continuation: five across `tests/test_owner_auth.py`, `tests/test_scheduler.py` and `tests/test_mission_plan_dispatcher.py`. All are authored, NOT EXECUTED.
- Acceptance G1-05 remains IN_PROGRESS; registry remains 214 unique controls (4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED, 0 WAIVED). No acceptance state was promoted.
- Full differential equivalence of both queue writers, two-process race tests, crash/restart fault injection, real migration checks and exact-SHA suite remain open. No Actions run, merge or deployment occurred.


## SQLite concurrency and migration hardening — 2026-11-28

Schema initialization/additive migrations in EventLedger, TaskScheduler, MissionPlanDispatcher, ResourceBudgetLedger and ActionReconciler now serialize under `BEGIN IMMEDIATE`. Authenticated ActionReconciler resolution now verifies the Owner session inside the same transaction as action/budget/audit reconciliation.

Five new regression methods cover concurrent budget oversubscription, concurrent idempotency, concurrent legacy schema upgrade, competing task claims and transaction-bound Owner auth. They are authored, NOT EXECUTED. G1-05/G1-07 remain IN_PROGRESS; registry remains 214 unique controls. Multi-process, process-kill, WAL backup/restore, migration-matrix, disk-full, exact-SHA suite and independent review remain open. No Actions run, merge or deployment occurred.


**Additional reconciliation-auth fence — 2026-11-28:** `ActionReconciler.resolve_authenticated` now passes the Owner session authority into the reconciliation operation and verifies it on the same active `BEGIN IMMEDIATE` connection used for action status, auxiliary budget disposition, reconciliation record and ledger writes. This closes the session-revocation race for action reconciliation as well as scheduler release. A regression asserts that the verifier receives an active transaction; authored, NOT EXECUTED. Owner-authenticated history reads are still separate read paths and require a distinct revocation/privacy review.


**SQLite backup/restore regression authored — 2026-11-28:** `tests/test_resource_budgets.py` now creates a committed reservation in the live WAL database, uses Python SQLite's online `Connection.backup()` API to create a backup and restore copy, then checks `PRAGMA integrity_check`, the restored reservation, its audit event and the ledger hash chain. This is a regression test only; it has NOT BEEN EXECUTED and does not provide an operational backup schedule, retention policy, off-host copy, encryption-at-rest proof or restore drill.


**Acceptance note — G9-07:** concurrency and SQLite WAL backup/restore regression coverage is now indexed as authored evidence, but G9-07 remains NOT_STARTED. No load-test, multi-process, process-kill or operational restore-drill result is claimed.


## 2026-11-28 — Multi-process SQLite and audit-failure continuation

Added spawn-based six-process budget contention and deterministic reservation/audit rollback regressions in `tests/test_resource_budgets.py`; both are authored, NOT EXECUTED. Canonical detail is `docs/WI_SQLITE_MULTIPROCESS_AND_AUDIT_FAILURE_CONTINUATION_2026-11-28.md`. G1-07 remains IN_PROGRESS; G9-07 remains NOT_STARTED. No acceptance PASS, hosted Actions run, merge, deployment or runtime/financial activation is claimed.


## 2026-11-28 — Abrupt SQLite process termination coverage

Added an authored, NOT EXECUTED spawn/os._exit regression at two points inside the real resource-budget reservation transaction. It checks SQLite integrity and atomic rollback after reopening. This is not host/power-loss recovery evidence. G1-05/G1-07 remain IN_PROGRESS; G9-07 remains NOT_STARTED. Canonical detail: `docs/WI_SQLITE_MULTIPROCESS_AND_AUDIT_FAILURE_CONTINUATION_2026-11-28.md`.


## 2026-11-28 — Historical SQLite migration matrix

Added `tests/test_sqlite_migration_matrix.py` with three legacy-schema fixtures covering ResourceBudgetLedger, TaskScheduler and ActionReconciler additive columns. Tests assert legacy row preservation and idempotent second initialization; AUTHORED, NOT EXECUTED. This is not an exhaustive historical WI schema inventory. Canonical matrix: `docs/WI_SQLITE_HISTORICAL_MIGRATION_MATRIX_2026-11-28.md`. G1-05 remains IN_PROGRESS; G9-07 remains NOT_STARTED.


### MissionStore transaction-boundary finding — 2026-11-28

Source review found that `MissionStore.create()`, `record_owner_approval()` and `transition()` append to EventLedger and mutate mission rows in separate operations. The constructor permits distinct mission and ledger SQLite paths (also reflected in `tests/test_missions.py`), so no shared SQLite atomicity can be claimed. Authenticated mission approval verifies its Owner session before the write path, leaving concurrent revocation semantics unproven. This was documented as an open G1-05 gap in `docs/WI_SQLITE_HISTORICAL_MIGRATION_MATRIX_2026-11-28.md`; no behavior or constructor contract was silently changed. Remediation requires either a same-database contract and caller migration or a durable cross-database outbox/reconciliation design, plus transaction-consistent Owner auth.


## 2026-11-28 — MissionStore atomicity remediation

MissionStore now enforces a same-file contract with EventLedger and OwnerSessionAuthority; mission create/approval/transition and audit append share one `BEGIN IMMEDIATE` transaction. Authenticated Owner verification is performed on that transaction's connection. RuntimeHost already uses one database for these services. Added failure-injection and Owner-revocation-boundary regressions in `tests/test_missions.py` (12 methods), AUTHORED, NOT EXECUTED. G1-05 remains IN_PROGRESS.


### MissionStore concurrency regressions — 2026-11-28

Added two barrier-synchronized two-thread tests in `tests/test_missions.py`: concurrent transitions from the same initial state must yield one committed transition and one rejected stale transition with exactly one audit event; concurrent creation of the same mission ID must yield one row and one creation event. Both assert ledger-chain validity. The test module now has 14 methods. These regressions are AUTHORED, NOT EXECUTED and do not establish multi-process/host stress.


## 2026-11-29 — SQLite schema-object and constraint inventory continuation

Extended the read-only engineering inventory to emit source-located schema facts for recognized SQL string literals: table, index and trigger names, plus FOREIGN KEY, REFERENCES, CHECK, UNIQUE, NOT NULL and PRIMARY KEY declarations. Added a regression fixture covering all recognized fact kinds and the summary count.

Canonical implementation: scripts/wi_engineering_audit.py. Regression: tests/test_wi_engineering_audit.py. Migration/interpretation notes: docs/WI_SQLITE_HISTORICAL_MIGRATION_MATRIX_2026-11-28.md.

This improves discovery coverage only. It does not inspect live sqlite_master state, prove that foreign_keys is enabled on every connection, validate referential integrity, compare schema versions, or establish historical compatibility. Dynamic SQL and indirect DDL remain possible blind spots. The scanner and regression are AUTHORED — NOT EXECUTED; no acceptance PASS is inferred. G1-05 remains IN_PROGRESS and G9-07 remains NOT_STARTED.


## 2026-11-29 — Static SQL execution-site discovery

Extended scripts/wi_engineering_audit.py to inspect SQL arguments passed to execute, executemany and executescript. The conservative resolver handles literal SQL, simple concatenation through statically assigned names and f-strings with dynamic expressions represented by placeholders; it records source-located DDL execution sites and schema facts. Added regression coverage for concatenated CREATE TABLE and f-string CREATE INDEX.

This is static discovery only. It does not evaluate Python, resolve arbitrary helpers/imported constants/control flow, prove runtime SQL validity, inspect sqlite_master or establish historical compatibility. Regression coverage is AUTHORED / NOT EXECUTED. No acceptance gate is promoted.


## 2026-11-29 — Connection-local SQLite foreign-key enforcement

Source review found that PRAGMA foreign_keys is connection-local: several stores declared REFERENCES constraints but only enabled enforcement during initialization or on selected methods. Centralized connection creation for InstitutionalGraph, DecisionJournal, OpportunityRegistry, VentureFoundry, CommercialOrderService, FounderPortfolioSnapshotRegistry and FounderPortfolioReconciliationRegistry. Every connection now enables foreign_keys and a 10-second busy timeout before use. Existing compliant factories in EventLedger, InstitutionalGovernanceEngine, DoubleEntryBook, KnowledgeStore, ContributionLedger, CommercialSettlementReconciliation and AssetRegistry are included in regression coverage.

Added tests/test_sqlite_foreign_key_connection_policy.py with connection-level enforcement, invalid-child-insert and static no-bypass checks. AUTHORED — NOT EXECUTED. The audit remains bounded to the listed stores; exhaustive REFERENCES discovery, live foreign_key_check, historical orphan remediation and exact-SHA test execution remain open. No acceptance gate is promoted.


## 2026-11-29 — Expanded SQLite REFERENCES connection-policy remediation

Extended the connection-local foreign-key audit beyond the first tranche. Added centralized _connect() factories to CommercialCatalogService, MarketplaceJobContracts, SubscriptionOperations, AQILExperimentRegistry, AQILPaperPortfolio, AQILResearchPipeline, ExternalProviderRegistry, TokenReadinessRegistry, TokenPaperMarketEngine, TokenDisclosureRegistry and TokenomicsScenarioEngine. The factories enable PRAGMA foreign_keys=ON and set busy_timeout=10000 on every opened connection, including read paths. Existing factories in ProductLifecycle, AssetDevelopmentEngine, AssetReviewService and TokenLaunchAgent are included in the regression inventory.

Added tests/test_sqlite_foreign_key_connection_policy.py covering 29 stores/factories (source inventory) with per-connection PRAGMA assertions, invalid-child-insert rejection and AST checks that prohibit bypassing the designated _connect() factory. The test is AUTHORED — NOT EXECUTED. The source audit is still bounded to inspected modules; complete REFERENCES discovery, live foreign_key_check, legacy orphan reconciliation and exact-SHA execution remain open. No acceptance gate is promoted.


## 2026-11-29 — Third SQLite foreign-key enforcement tranche

The 126-module source audit identified six additional relational stores that lacked per-connection foreign-key enforcement: AccountingDocumentRegistry, ChannelGovernanceService, CustomerSuccessService, OwnerGrantedReviewerAuthority, ScheduleRegistry and SuccessionRegistry. Added _connect() factories to all six, with foreign_keys=ON and busy_timeout=10000. SchedulePoller now delegates every database connection to ScheduleRegistry._connect(), avoiding a second connection policy on the shared ledger database.

Expanded tests/test_sqlite_foreign_key_connection_policy.py from 29 to 38 store factories and added an AST guard for SchedulePoller. This is authored regression coverage only; no tests, scripts or CI were run. The source scan covered all 126 changed src/wi Python modules for literal REFERENCES / FOREIGN KEY declarations. Dynamic SQL, external/runtime-created schemas, legacy orphan rows, foreign_key_check, and end-to-end ledger recovery remain unverified. No acceptance gate is promoted.


## 2026-11-29 — Read-only historical SQLite integrity auditor

Added scripts/audit_sqlite_foreign_key_integrity.py. It opens explicitly supplied SQLite database files in URI mode=ro and inventories integrity_check, foreign_key_check, table columns, foreign-key definitions/actions, indexes and triggers. It never mutates the database. Added three regression methods covering healthy schemas, historical orphan detection without repair, and missing-file behavior. AUTHORED — NOT EXECUTED. The tool has not been run against WI data; locating and inventorying actual local historical databases remains a prerequisite. This diagnostic does not establish a clean database or acceptance PASS.


### Regression inventory correction — 2026-11-29

A final cross-check of all literal REFERENCES declarations found three already-centralized factories that had been omitted from the test inventory: CommercialEvidenceLedger, AgentMailbox and PrototypeDossierService. Added all three to both the per-connection runtime policy test and the AST no-bypass contract. The connection-policy regression now covers 38 factories/stores, plus the SchedulePoller delegation guard. This corrects the earlier 35-store inventory count; tests remain AUTHORED — NOT EXECUTED.


## 2026-11-29 — Static SQLite transaction/EventLedger triage tooling

Added scripts/audit_sqlite_transaction_ledger_coverage.py to inventory static domain DML and EventLedger append call sites by enclosing function. It separates candidate transactional append_in_transaction paths from plain append calls beside writes and from domain writes with no same-function ledger call. These are review queues only; no defect or atomicity conclusion is inferred from static proximity. Added three synthetic regression tests. AUTHORED — NOT EXECUTED. The scanner has not yet been run against the full candidate tree, so no counts or findings are claimed. Manual call-graph, connection identity, outbox, cross-function transaction and failure-path review remains required.


### Transaction integrity continuation — 2026-11-29

- Re-verified the seven primary InstitutionalGovernance mutation paths against the live session-revocation race. Owner/runtime authority is now rechecked on the same `BEGIN IMMEDIATE` connection used for each domain mutation and EventLedger append.
- Serialized direct-DDL schema initialization for PublicWebResearch and WhetzyGovernanceGateway.
- Added a PublicWebResearch regression for preserving the daily quota reservation when the external adapter times out; corrected the RuntimeAdministration session-revocation audit-failure regression so it injects failure at the actual `append_in_transaction` boundary and restores the method safely.
- These tests are AUTHORED / NOT EXECUTED. The static transaction auditor has not been run. No acceptance gate is promoted; Whetzy remains read-only, PR #25 remains Draft/unmerged, and all final exact-SHA validation is deferred to the approved local phase.


### InstitutionalGovernance full writer authorization closure — 2026-11-29

The governance auth-boundary tranche now covers all 17 reviewed mutation methods, not only the initial seven. Each method verifies its Owner/runtime authority on the active SQLite transaction connection before writing, and commits the domain/journal change with its EventLedger event. Independent implementation reviewer eligibility is checked within that same transaction. Added an AST contract regression for all 17 methods; AUTHORED / NOT EXECUTED. Read-only governance endpoints and future writers remain in the follow-up audit.


### Runtime revocation, review atomicity and key-rotation safeguards — 2026-11-29

- `AgentRuntime.execute_one` rechecks the live session after task claim and after budget/quota reservation immediately before provider invocation. Revocation at that boundary prevents provider use and releases the reservations.
- Independent reviewer authorization/qualification is checked inside the same write transaction as task/submission review. The `runtime_runs` projection now commits or rolls back with the task and EventLedger event; the former second post-commit write was removed.
- Runtime signing-key rotation now reserves its idempotency key before external secret staging, binds Owner verification to the reservation transaction, records staging/activation/rollback failures, and moves failed rollback into `OWNER_INTERVENTION_REQUIRED`. Pending restart retry also verifies Owner authority inside its claim transaction.
- Added regression tests for provider blocking after concurrent revocation, review rollback on ledger failure, revoked reviewers, duplicate rotation IDs, stage/activation failure, and failed rollback escalation. All are AUTHORED / NOT EXECUTED.
- Open review items remain explicit: recovery of an interrupted `RESTARTING` process-manager call; uncertain external side effects once a provider/tool adapter has already been invoked; and the intended visibility/consumer contract for the unauthenticated governance metadata projections `list_bodies` / `list_seats`.
- No tests or scripts were executed; no runtime, provider, worker, financial action, Whetzy write, merge or deployment was activated.


Governance read-boundary clarification: `list_bodies()` and `list_seats()` are low-level in-process projections without their own token parameter. Their current Mission Control HTTP consumer authenticates and verifies FGT Owner authority before invoking them. Follow-up is to inventory any additional direct in-process consumers and retain the route/service trust boundary; these methods are not currently exposed as anonymous HTTP endpoints.


Interrupted key-rotation restart recovery is now explicit: Owner-only `reconcile_interrupted_restart` records ACCEPTED / NOT_ACCEPTED / UNKNOWN with evidence. UNKNOWN becomes `RESTART_OUTCOME_UNCERTAIN` and cannot be automatically retried; reconciliation is immutable/idempotent for the same evidence. Regression authored, not executed.


Key-rotation wiring now rejects any split SQLite database among the coordinator, EventLedger, OwnerSessionAuthority and SessionAuthority, preserving the shared-connection authorization invariant. Constructor regression authored, not executed.


The scheduler's direct `complete()` acceptance path now re-reads the live task lease and verifies the evaluator session/qualification on the same `BEGIN IMMEDIATE` connection, updating any `runtime_runs` projection and appending the acceptance event atomically. Also repaired three scheduler regression cleanup paths that restored `ledger.append` instead of the patched `append_in_transaction`; the completion rollback regression now covers its runtime projection. Authored, not executed.


External-action revocation boundaries are extended: task sessions are checked after provider completion before artifact publication; tool sessions are checked immediately before adapter invocation and again after return. Revocation before invocation releases the tool budget; revocation during an invoked external action leaves the request `UNCERTAIN`; provider output generated after revocation is discarded while consumed provider usage remains charged. Regressions authored, not executed.

### Key rotation external side-effect state machine — 2026-11-29

- Staging failure/timeout is now `STAGE_OUTCOME_UNCERTAIN`; Owner records FOUND / NOT_FOUND / UNKNOWN. A found staged secret is held as `STAGED_SECRET_RECOVERY_REQUIRED`, never activated automatically.
- Activation is claimed as `ACTIVATING` before the external call. Ambiguous adapter failure is held; Owner reconciliation records ACTIVATED / NOT_ACTIVATED / UNKNOWN and leaves every result in a manual recovery state.
- Restart requests are claimed as `RESTARTING` before process-manager invocation. Transport errors or malformed responses become `RESTART_OUTCOME_UNCERTAIN`; only explicit negative acknowledgement is retryable. The rule applies to initial requests and retries.
- Regression tests authored for each failure/interruption boundary; NOT EXECUTED.


External-action and resource-budget reconciliation HTTP routes now verify Owner sessions inside the same SQLite transaction as the action/budget mutation or read. Revoked sessions cannot resolve actions, inspect unresolved-action history, or reconcile resource reservations. The key-rotation reconciliation route is FGT-only, phase-dispatched, and rejects unexpected payload fields. Regressions authored, not executed.


Task-lease release and interrupted supervisor-tick reconciliation routes now use service methods that verify the live Owner session inside the same write transaction as their state transitions and EventLedger entries. Both enforce the configured Owner identity and strict request fields; revoked sessions are denied without mutation. Regressions authored, not executed.


Resource budget limit and alert-policy changes now use authenticated service methods that verify the Owner session inside the SQLite/EventLedger transaction. Provider usage calibration evidence recording has the same authenticated method. Mission Control rejects revoked sessions and unexpected fields on the budget configuration routes. Regressions authored, not executed.


Schedule registration now verifies the configured Owner session inside the schedule/EventLedger transaction. Schedule dispatch revalidates the live Owner session at both the occurrence read and immediately before queue insertion, while preserving the approved-queued-mission gate and deterministic task binding. The one-shot materialize endpoint remains a separately documented lifecycle authorization review item because the same poller also serves the explicitly started background loop. Regressions authored, not executed.


Agent-memory lifecycle writes (index, review, supersede, revoke) now verify constitutional FGT Owner sessions inside their SQLite write transactions. Revocation and context disablement remain atomic with the memory lifecycle event and EventLedger. Regression coverage authored, not executed.


Institutional ContextRegistry publication and disablement now use authenticated service methods that verify the canonical Owner session inside the context/EventLedger write transaction. Mission Control rejects noncanonical identities and unexpected payload fields; revoked sessions cannot publish or disable context. Tests authored, not executed.


Institutional context administration now has transaction-authenticated Owner paths for compartment policies, legal holds, legacy retention, retention preview/sweep and encrypted export. Batch context retrieval and access-ledger events are atomic. AgentMemory indexing and Owner reads/exports verify sessions inside their DB transactions. ReadOnlyPilot prepare, independent review, acceptance, inventory and detail use transaction-bound Owner/reviewer authorization. Executive alert reads and mutations plus ExecutiveAuthority snapshots verify FGT within their transactions. Mission Control now resolves the OwnerSessionAuthority matching each service's configured identity, fixing unresolved ambient-authority references in several authenticated routes. Regression tests authored, not executed.


Mailbox retention preview/sweep and Owner outbox reads now require a live Owner session verified inside their SQLite transaction; owner_id strings alone no longer authorize these paths. Mission Control uses the matching mailbox Owner authority. Regression tests authored, not executed.


The schedule materialize endpoint now calls poll_once_authenticated(), which verifies the configured Owner inside the poll-claim transaction and appends an owner-request event before materialization. The background loop retains its internal poll path; the HTTP action is Owner-bound. The earlier tracked materialize-route authorization exception is closed in source; tests authored, not executed.



## WI-CIF documentation + authorization read-continuation snapshot — 2026-11-29

- Exact branch HEAD: `785dd21db924e850e9d8e9ea53e240806214f1d4`.
- Base: `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`; compare: 3,500 commits ahead / 0 behind.
- PR #25: OPEN / DRAFT / unmerged; live GitHub Pulls API reports `mergeable=true`, `mergeable_state=clean`; 542 changed files, +104,442 / -1,486.
- New documentation: global open-source landscape, verified repository discovery catalog, WI Collective Intelligence Fabric architecture proposal, non-destructive integration blueprint, Executive Intelligence authorization audit and Institutional Governance authorization audit. README, documentation index, technology doctrine, transaction audit and continuation handoff updated.
- Source hardening: EventLedger connection-bound read helpers; ExecutiveBriefing and ExecutiveTelemetry transaction-bound Owner checks; same-database wiring checks; authenticated ResourceBudgetLedger summary and ScheduleRegistry metrics; InstitutionalGovernanceEngine Owner read APIs now transaction-bound; Mission Control passes explicit Owner tokens for governance body/seat inventories.
- Added regression methods in executive briefing, executive telemetry, resource-budget, schedule-registry and institutional-governance tests. All tests are AUTHORED / NOT EXECUTED. No static auditor, test suite, script, migration, workflow, runtime, provider or worker was executed.
- Global repo discovery is an initial source-checked shortlist, not a complete global audit. No external dependencies installed or executed. WI-CIF remains a proposal, not operational code.
- Legacy `CouncilGovernance` is not wired in RuntimeHost/Mission Control; classified LEGACY_NOT_WIRED_IN_CURRENT_RUNTIME / SECURITY_REVIEW_REQUIRED_BEFORE_REUSE.
- No Whetzy writes, financial operations, wallet actions, merge or deployment. Keep PR #25 Draft pending complete verification, independent review and explicit FGT approval.



## Technology intelligence and authorization read hardening — 2026-11-29

- Added the global technology discovery dossier and Wave B candidate catalog, evidence ledger, scorecard, capability matrix, scoped reverse-engineering report, license audit, external-project security review, WI-CIF architecture and non-destructive integration blueprint.
- No external package installed or executed. All unverified scorecard dimensions remain null; Blockscout custom license, n8n Sustainable Use License, GPL-3.0 projects and Restate BUSL-1.1 remain legal-review gates.
- Added transaction-bound read verification for ExecutiveBriefing, ExecutiveTelemetry, ResourceBudgetLedger summary, ScheduleRegistry metrics and InstitutionalGovernance docket/journal/body/seat projections. EventLedger supports caller-owned read transactions.
- Tests authored, not executed. PR #25 remains Draft and unmerged; no deployment, Whetzy writes or financial operations.



## Mission-plan dispatch Owner-session closure — 2026-11-29

- MissionPlanDispatcher approval/dispatch now requires live Owner session verification inside the atomic SQLite transaction; raw owner_id string is no longer accepted as dispatch authorization.
- Mission Control passes the matching OwnerSessionAuthority and original token. Regressions cover revoked sessions, transaction binding and split DB wiring. Authored, not executed.



## Opportunity approval service authorization — 2026-11-29

OpportunityRegistry's APPROVED transition now derives the ledger actor from a live Owner session verified in the same transaction as the status update and EventLedger append. Revoked sessions and split database authorities are rejected. Tests authored, not executed; service remains not RuntimeHost-wired.



## WI-CIF 1 evidence envelope implementation — 2026-11-29

Implemented the pure decision-envelope contract and atomic DecisionJournal persistence adapter. The envelope is evidence-carrying, compartment-bound, digestible and adversarial-review-aware; it does not carry permissions or execution authority. Runtime principal authentication and RuntimeHost integration remain open. Regression tests authored, not executed.

## Global Data Intelligence documentation integration — 2026-11-29

Added three canonical GDI artifacts to the PR #25 candidate:

- docs/WI_GLOBAL_DATA_INTELLIGENCE_AUDIT_2026-11-29.md
- docs/WI_GLOBAL_DATA_INTELLIGENCE_MASTER_PLAN_2026-11-29.md
- docs/WI_GLOBAL_DATA_SOURCE_CATALOG_2026-11-29.json

Updated the documentation index, canonical roadmap, WI-only master execution chain, README and global capability matrix. The current handoff is recorded separately.

**Disposition:** DOCUMENTATION_ONLY / DESIGN_ONLY. The read-only audit found existing bounded foundations but no unified operational global data platform. No source was connected, no credential/provider activated, no new dependency installed, no migration/schema/code change made, no test or Actions run triggered, and no GDI acceptance control promoted.

Signal Lab is recorded as a read-only discovery directory candidate, not an entitlement authority. Its MCP protocol handshake was not tested. Source candidates in the JSON catalog are not approvals; rights default to unverified unless the evidence is explicitly dataset- and purpose-specific.

The exact candidate HEAD and PR counts must be refreshed after the documentation commits. PR #25 remains Draft and must not be merged or deployed without exact-SHA verification and explicit FGT approval.


## GDI-00B and AQIL transaction-bound authorization — 2026-11-29

- Added `WI_GDI_00B_CROSSWALK_AND_AUTHORIZATION_HARDENING_2026-11-29.md` and linked it from the documentation index and GDI master plan/audit.
- AQIL market-data catalog now verifies the live Owner session inside the transaction for provider/instrument/dataset writes and snapshot reads. Provider/instrument writes use `BEGIN IMMEDIATE`.
- AQIL experiment registry now verifies Owner inside the preregistration write transaction and snapshot read transaction.
- AQIL research pipeline now verifies Owner in the experiment/dataset read transaction, re-verifies in the immutable run-plan write transaction, and verifies inside execution-status and snapshot reads.
- These AQIL services reject a mismatched OwnerSessionAuthority database path when the authority exposes one.
- Regression tests were authored for transaction-bound authorization. **No tests were executed**; exact-SHA validation remains deferred.
- No providers/connectors, payload ingestion, research execution, workers, paid services, financial operations, merge or deployment were activated. Whetzy remains untouched.


### External provider registry authorization follow-up — 2026-11-29

- External provider dossier creation, capability recording, inventory reads, Owner approval and provider revocation now verify the live Owner session inside the corresponding SQLite transaction.
- OwnerSessionAuthority database-path mismatch is rejected when the authority exposes its database path.
- Added a regression test asserting the provider registry's Owner checks are transaction-bound. Authored, NOT EXECUTED.


### GDI service-level read authorization — 2026-11-29

- Added transaction-authenticated KnowledgeStore reads: summary, source list, document list and claim list.
- Added transaction-authenticated ResearchIntelligence summary.
- Added transaction-authenticated PublicWebResearch list/detail projections.
- PublicWebResearch search now verifies Owner during quota reservation and re-verifies before result persistence.
- Mission Control passes the exact Owner token to these service facades; tests cover active transaction verification and revoked-session denial.
- Persistent OwnerSessionAuthority is preferred. A bootstrap bearer fallback is verified inside the transaction when persistent sessions are not configured, but has no per-session revocation semantics.
- Tests authored, NOT EXECUTED. No external provider activation, ingestion, merge or deployment.


- PublicWebResearch now re-verifies Owner in the final authenticated detail read before returning a just-persisted search result. A remote search already in flight cannot be undone if revocation occurs during that external read; no retry is introduced.
