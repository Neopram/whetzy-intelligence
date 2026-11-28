# WI continuation handoff — 2026-11-28

**Repository:** `Neopram/whetzy-intelligence`  
**Branch:** `wi/engineering-engine-bootstrap-2026-11-26`  
**PR:** #24 — OPEN, DRAFT, unmerged.  
**Base:** `feature/master-continuation-execution-program` (base SHA observed: `5b8907227e884697a60d864754e4d059f3043b33`).  
**Code snapshot audited before this session's verifier/docs changes:** `6f72ddea671ed4f3319015b7219e77462fe7a953`.  
**Source and verification baseline audited:** `6f72ddea671ed4f3319015b7219e77462fe7a953`. **Latest verified branch head before this final handoff refresh:** `f574eb82971bc4518bbb8ea6e39b62dd6ab94077`. This status-note refresh itself advances the branch; always obtain the live PR head before running tests.

## 1. Session result

This session investigated local test execution, reviewed the PR branch's code, test inventory, CI workflow and operational documentation, verified the presence/absence of browser E2E infrastructure, checked the documented and implemented loops, and added a unified local verifier plus two continuity documents.

### Verification tooling changes

- Added `scripts/verify_wi.py` (initial implementation commit `50396ec1b1c7fd5f63c8cd183f88660967bfc0e1`; refinement commit `b7a092a659f2bfacc7d5a72b3a5c68ab2bfb7034`).
- `scripts/verify_wi.ps1` is now a Windows PowerShell wrapper for the unified runner (commit `5db9ce5ec8c97d48e56adc0ce784fdf8334e20ad`).
- `scripts/verify_local.py` remains as a backward-compatible wrapper, no longer a divergent second implementation (commit `659382f4d2758144e6c199c95a191281e9573675`).
- `.wi-verification/` is ignored so local evidence does not pollute the working tree (commit `ff9cb2df858c855cd8a77da1c88eab51624c425d`).
- GitHub Actions `.github/workflows/ci.yml` calls the same runner, so local and hosted validation share one test entry point (commit `315f2dd207947a7ab6b8783fcebbc563e269c7dd`). It is now `workflow_dispatch`-only to prevent automatic hosted runs (commit `c295e45ab124b56e550f98d1fc9477de74c3ac44`).
- Added `docs/WI_E2E_COVERAGE_AND_LOOP_AUDIT_2026-11-28.md` (commit `5dbe299d1f8f7a94119c13bbe0edd7fe77a406e6`).
- Updated `docs/LOCAL_VERIFICATION.md` to document the single runner, exact-SHA flow, exit codes and explicit browser E2E gap (commit `51c628ffb2379a52069301f46cfccc4334c513d5`).
- Updated `docs/INDEX.md` and `README.md` to point to the current audit/runbook/handoff (commits `661cf2e47f78c6d9a9bbc62cb08348f4b329d3d3` and `8e7b4cddf4f82ff9adf2c5fc60bf7e298d8c622e`).
- Set Actions to manual-only after 23 automatic push/PR workflow runs were created during the first commit batch; all concluded failure. Two sampled jobs had no step summaries/logs. The exact billing impact is unknown; no further automatic run is associated with the later branch head. See the E2E audit.
- Refined the verifier to suppress large static-inventory JSON dumps while retaining report summaries (commit `65bef6d3e54521c2f9208c0d26c32665e46eabe4`).
- Set the hosted workflow to `workflow_dispatch` only (commit `c295e45ab124b56e550f98d1fc9477de74c3ac44`); the runbook records the manual-only policy (commit `905a8913c07e053caff8ae15b318490e7d708a54`).
- Updated the E2E/loop audit with the 23 automatic workflow-run outcomes and trigger correction (commit `96d3ee8ea7bab9fd853c695f5a56bd97bddddaa4`).

The runner performs Python 3.12+ and Node 20+ checks, Python compilation, config JSON validation, Headquarters JavaScript syntax validation, both read-only source inventories and full Python `unittest` discovery. It writes a summary to `.wi-verification/latest.json`, including exact HEAD, branch, dirty-tree state, environment versions, stage results and test count. It does not write raw test logs, credentials or provider data.

The runner detects browser E2E configuration but does not install packages or browsers. Until a Playwright dependency, config and browser test files are added, it reports `CORE_PASS_BROWSER_E2E_GAP`; `--require-browser-e2e` returns non-zero while that gap remains. A dirty working tree also prevents an exact-SHA result from being accepted. Static inventory JSON is captured internally and summarized, rather than dumped to the console.

## 2. Source audit findings

- PR #24 contains a real Python runtime, dependency-aware scheduler, task execution, Mission Plan Dispatcher, budget ledger/reconciliation, clearance controls, Mission Control routes and dormant supervisors.
- The Mission Plan Dispatcher writes tasks directly inside the mission/approval/ledger SQLite transaction. This preserves atomic dispatch but makes it a second task-queue writer. Full differential validation against every `TaskScheduler.enqueue()` invariant remains open.
- Runtime execution requires authenticated sessions, clearance/compartment checks and budget-ledger availability. Missing budget controls fail closed before task claim/execution.
- The 150-path Mission Control UI/backend crosswalk is static source evidence, not proof of browser behavior or persisted end-to-end outcomes.
- The read-only AST scanner has explicit heuristic limits: dynamic/reflection calls, generated SQL and non-Python writers can be missed.
- Fault injection at every external-call/settlement boundary, multi-process SQLite race tests, provider cost/invoice metering, full lifecycle idempotency and independent security review remain blockers.

## 3. Test and CI status — do not overstate

**No tests were executed in this session.** GitHub Actions run `46117905043` failed with no step summaries and no logs URL; the log endpoint returned `404 BlobNotFound`. Prior run `46019430997` had the same no-step/no-log evidence. During the first commit batch, 23 automatic push/PR run records were also created; all concluded failure, and sampled jobs exposed no steps/logs. Exact billing impact is unknown. Actions is now manual-only, and no new run is associated with the later branch head. These results do not establish that test assertions passed or failed. No test PASS is claimed.

The repository already had a local Python `unittest` suite, including HTTP contract tests. There is no browser E2E harness in the audited branch: no root/UI `package.json`, no `tests/e2e/`, no Playwright config, and no Playwright/Selenium/Puppeteer browser test files were found. Existing route matching and HTTP handler tests are not browser E2E.

## 4. Looping audit

Three distinct layers must stay separate:

1. **Institutional loop — specified:** `discover → research → qualify → decide → assign → execute → review → deliver → measure → account → learn`.
2. **Capability evolution — governed proposal workflow:** gap proposal → evidence → role charter → duplication check → sandbox → tests → independent audit → council → Owner ratification → shadow period → bounded activation. This does not authorize self-modifying code or self-granted permissions.
3. **Runtime loops — source implemented, dormant by default:** `RuntimeOperationsSupervisor` (watchdog/schedule/retention) and `AgentMailboxProcessingSupervisor` (bounded mailbox polling) have real loops, lifecycle checks and cooperative shutdown. `WorkerSupervisor` is another explicitly managed service. `RuntimeSupervisor` is an Owner-invoked bounded tick, not continuous supervision.

The complete eleven-stage institutional loop is not yet demonstrated end to end. A prepared host is not an operating institution.

## 5. Safe local execution — Windows

Do not overwrite local changes. Inspect the working tree first:

```powershell
cd "$HOME\whetzy-intelligence"
git status --short --branch
git fetch origin
git switch wi/engineering-engine-bootstrap-2026-11-26
git pull --ff-only
git rev-parse HEAD
```

The branch must be clean for exact-commit acceptance. Then:

```powershell
.\scripts\verify_wi.ps1
Get-Content .wi-verification\latest.json
```

To make absence of browser E2E a hard failure:

```powershell
.\scripts\verify_wi.ps1 --require-browser-e2e
```

The full report is local and ignored by Git. Record the SHA and summary in the PR/status document; do not paste secrets or raw provider payloads.

## 6. Next-session order

1. Read this handoff and `docs/WI_E2E_COVERAGE_AND_LOOP_AUDIT_2026-11-28.md`.
2. Read the live PR #24 head and base; do not rely on historical SHAs in older status snapshots.
3. Obtain the user's local verification report from `.wi-verification/latest.json` or execute on a trusted local clone if available. Fix failures and rerun on the new exact SHA.
4. Implement a browser E2E harness in an isolated test environment (likely Playwright) covering Owner auth, dispatch, dependent tasks, artifact acceptance, budget recovery, runtime lifecycle and persisted Headquarters projection.
5. Complete dispatcher-vs-scheduler differential tests, multi-process/concurrency tests and fault-injection recovery tests.
6. Independently review lifecycle authorization/idempotency, clearance, secret boundaries, HTTP security and migrations.
7. Keep PR #24 Draft and unmerged until the gates above have evidence. Do not start providers, agents, workers, paid services or financial operations as part of verification.

## 7. Safety and branch disposition

No merge, rebase, force-push, retarget, production activation, external write, Whetzy repository write, provider activation, paid spend, money movement or live trading was performed by this audit. `main` was not modified. PR #24 remains Draft and unmerged. All claims in this file are scoped to source inspection and repository metadata unless accompanied by a separate exact-SHA execution report.


## Institutional structure and single-release consolidation — 2026-11-28

Added and indexed:
- `docs/WI_INSTITUTIONAL_STRUCTURE_AND_BUSINESS_VENTURES_REVENUE.md`: establishes WI Institutional Operations and WI Business Ventures & Revenue as distinct accountability layers; defines six commercial studios; reuses existing departments rather than duplicating department/security IDs; preserves Whetzy isolation and Financial Intelligence research/trading boundaries; defines venture economics and stage gates.
- `docs/WI_PR_CONSOLIDATION_AND_SINGLE_RELEASE_PLAN_2026-11-28.md`: records the live open-PR snapshot, dependency topology, source-PR classification and a phased process to create one canonical integration PR and one controlled deployment.
- `docs/INDEX.md` links both documents.

### Live PR snapshot observed through GitHub API

15 open PRs: #8, #10–#20 (excluding #21), and #22–#24. #24 remains Draft and targets feature/master-continuation-execution-program. #23 is based on the WI 2.0 program branch. #8 and #10 are independent main-based feature branches; #15/#16 are siblings based on #14; #19/#20 are main-based program branches; #17/#18/#22 form the token/wealth stack. Exact heads and bases are recorded in the consolidation plan and must be refreshed before integration.

This snapshot is not yet a complete repository-wide disposition: PRs #1–#7 and #9, merged/closed PRs, all no-PR branches, tags and releases still require a provenance audit. Do not close or archive source PRs before their unique accepted changes are represented in the canonical branch or formally rejected.

### Important disposition

No branches were merged, rebased, force-pushed, retargeted or deployed. No test suite was run. PR #24 remains Draft. The new documents define the target and procedure; they do not prove the commercial division is implemented or the repository is ready for a single release. Preserve the Owner approval gate for final merge and deployment.


## Single-release integration execution handoff — 2026-11-28

A separate candidate branch has been created and populated:
- `integration/wi-single-release-2026-11-28`
- Base main SHA: `bb51d49097b9f0c00734f32b4b05570a9b5349ec`
- It contains the #24 engineering/runtime base plus accepted/reconciled portions of PRs #8, #15–#20, #22–#23 and the previously stranded #3/#4 Headquarters changes.
- Exact current HEAD must be fetched from GitHub before continuing.

Key integrations:
- WI 2.0 canonical baseline from #20; #19 conflicting wave registry/document archived, with W8 Financial Operations and W9 Token Readiness authoritative.
- Knowledge engine #8 manually adapted to current Mission Control owner-authenticated read-only routes, current UI, and regression tests.
- Model orchestration #15 with acceptance controls G1-11 through G1-18.
- Founder economy #16, paper token agent #17/#18, and multichain design-only specification #22.
- Isometric Headquarters renderer from #3 integrated into current UI with 2D fallback, camera controls and Node renderer test. #4's 100% completion program is archived as historical, not treated as active proof.
- Business Ventures & Revenue institutional structure and source PR provenance ledger.

Read next:
1. `docs/WI_SINGLE_RELEASE_INTEGRATION_LEDGER_2026-11-28.md`
2. `docs/WI_PR_CONSOLIDATION_AND_SINGLE_RELEASE_PLAN_2026-11-28.md`
3. `docs/WI_VIRTUAL_HEADQUARTERS_ROADMAP.md`

The integration branch has not had a test suite executed. CI remains manual-only and no run was triggered. All source PRs remain in their original states. `main` remains unchanged. No runtime, workers, providers, wallet, live trading, Whetzy writes or deployment were activated. Keep the candidate Draft until exact-SHA verification, independent reviews and FGT release approval are complete.

## Agent Institution / Academy / Business Ventures continuation — 2026-11-28

### Current integration candidate
- Canonical candidate branch: integration/wi-single-release-2026-11-28.
- Main baseline observed: bb51d49097b9f0c00734f32b4b05570a9b5349ec.
- Immediately before this handoff update, integration HEAD was 9c037e111d280b4cf6cba4d7f94f93f5b8b031bc.
- Comparison observed 2,594 commits ahead of main and 0 behind. Re-fetch the live head before tests or further writes.
- main was not modified.
- PR #24 remains OPEN / DRAFT / unmerged, at head 3e9f28370ca866f5306a781362fd8ed1c552ecbd, targeting feature/master-continuation-execution-program. It is not the canonical integration branch and must not be retargeted or merged as a shortcut.

### Completed in this continuation
- Added config/institutional_divisions.json for WI Institutional Operations and WI Business Ventures & Revenue as non-authorizing division overlays. Whetzy remains an independent portfolio business.
- Added config/venture_studio_staffing.json for six studios and 23 non-binding candidate profile references. Commercial Director and studio leads remain vacant; active assignments are empty; EUR 0 default.
- Expanded config/academy_curriculum.json from 4 to 46 curricula (42 additions), including role/department curricula and all six commercial studio tracks.
- Added config/agent_academy_learning_paths.json mapping all 39 profiles to home-department learning paths. All remain NOT_ENROLLED / NOT_ASSESSED / PROFILE_ONLY.
- Added scripts/wi_institutional_roster_audit.py and tests/test_wi_institutional_roster_audit.py.
- Added the roster audit stage to scripts/verify_wi.py.
- Added docs/WI_AGENT_INSTITUTION_AND_ACADEMY_IMPLEMENTATION_2026-11-28.md and docs/WI_AGENT_QUALIFICATION_AND_ACTIVATION_RUNBOOK.md.
- Updated W4_AGENT_ACADEMY_PLAN.md, docs/INDEX.md, MASTER_CONTINUATION_EXECUTION_PROGRAM.md, WI_PR_CONSOLIDATION_AND_SINGLE_RELEASE_PLAN_2026-11-28.md and WI_SINGLE_RELEASE_INTEGRATION_LEDGER_2026-11-28.md.

### Static reconciliation performed
- 39 unique profiles; all 39 have exactly one learning-path record.
- 22 department IDs remain canonical; no new identity or department was created.
- 46 Academy curriculum records; all referenced departments, skills, prerequisite certificates and mentor identities resolved in remote-content reconciliation.
- Six studio definitions; all 23 candidate references, capability departments and commercial curricula resolved.
- All profile Headquarters room references resolve to the current office layout.
- Runtime principals remain 0; Headquarters presence assignments remain 0; enabled/available model candidates remain 0.

This is static configuration reconciliation only. The new Python audit and test suite were not executed. The full Python/HTTP suite, browser E2E, recovery/concurrency, security and backup/restore gates remain open.

### Next execution chain
1. Fetch the live integration HEAD; run scripts/wi_institutional_roster_audit.py --pretty.
2. Run scripts/verify_wi.py on a clean Python 3.12 / Node 20 checkout; retain exact SHA, output and exit code.
3. Fix any audit/test failures before accepting the new config.
4. Finish Academy tests for authenticated enrollment, prerequisite checks, artifact ACLs, independent assessors, certificate lifecycle and mentor compartment boundaries.
5. Verify model/provider terms, quota, benchmarks, encrypted storage, context, session authority and host shutdown before considering a small Owner-approved cohort.
6. Ratify studio leadership and cross-department support only after qualification and compartment review; run one zero-budget internal pilot.
7. Update the integration ledger and single-release traceability matrix, then continue exact-SHA full release verification.

No agents, workers, providers, paid services, external customer actions, Whetzy writes, trades, wallet operations or deployment were started. Do not treat 39 profiles as 39 operating agents.


### Candidate PR and structural verification update

- Single-release Draft PR #25 is open against `main`: https://github.com/Neopram/whetzy-intelligence/pull/25.
- Candidate branch: `integration/wi-single-release-2026-11-28`. Fetch its live HEAD before further work.
- All 67 versioned `config/*.json` files parsed successfully in static GitHub-content validation.
- The master acceptance registry contains 213 records with unique IDs. The duplicate external-provider `G6-16` from the #24 source tree was renumbered to `G6-20`.
- Canonical Business Ventures division/studio registries are `config/institutional_divisions.json` and `config/venture_studio_staffing.json`; their schema files and regression test are included. A temporary duplicate model config was removed.
- These are static structural checks only. Python compile, unit/HTTP suite, Node syntax, renderer test, browser E2E and integration/fault tests have NOT been executed.


## Unified release snapshot and final wave count — 2026-11-28

### PR #25 current snapshot at the start of this handoff refresh
- Single release PR: #25, OPEN / DRAFT / unmerged, target main.
- Integration branch: integration/wi-single-release-2026-11-28.
- Reviewed HEAD snapshot: 8bae2632dd40a6531d7eeadea00286aac9f7d4e3.
- Base main SHA: bb51d49097b9f0c00734f32b4b05570a9b5349ec.
- 2,603 commits ahead, 0 behind; 507 changed files; 90,307 additions / 1,151 deletions.
- No PR-triggered workflow run is associated with that exact SHA. Do not infer a test pass.
- Source PRs remain intact pending final verification. Five older PRs are merged to main (#2, #5, #6, #7, #9); #3/#4 were merged into a separate architecture branch and ported; #1 is closed unmerged; fifteen source PRs remain open alongside #25.

### Acceptance and duplicate-ID reconciliation
- Master continuation registry: 213 acceptance controls, 213 unique IDs.
- Current status totals: 3 PASS, 135 IN_PROGRESS, 73 NOT_STARTED, 2 BLOCKED, 0 WAIVED.
- G6-16 remains venture/product decision governance.
- G6-20 is external-provider identity/capability dossiers.
- Added a dedicated unit-test assertion so these two meanings cannot collapse into one identifier again.
- The exact-SHA test suite has not been executed; statuses remain conservative.

### Business Ventures & Revenue integration state
- Two institutional divisions are recorded: WI Institutional Operations and WI Business Ventures & Revenue.
- Six studios and 23 candidate-profile references are configured.
- Commercial Director and all six studio-lead roles remain vacant; active assignments are empty and budget defaults to EUR 0.
- Whetzy remains an independent, isolated portfolio business.
- The 39-profile learning-path map and 46 curricula remain un-enrolled and unassessed.
- Runtime principals, Headquarters presence assignments and enabled/available model candidates remain zero.

### Final wave count
The canonical WI 2.1 plan has 12 waves (W0–W11). W0–W10 are IN_PROGRESS and W11 is BLOCKED. **12 waves remain open including the active W0 consolidation wave; 11 subsequent waves remain after W0 closes.** Sequencing closure of a package does not satisfy the full wave completion rule.

### Next execution chain
1. Exact-SHA static audit, JSON validation and Python/Node verification.
2. Execute unit/HTTP/Academy/roster tests and repair any failures.
3. Add/execute browser E2E, migration, interruption/recovery, multi-process concurrency and security-negative tests.
4. Obtain independent security, privacy, finance, research and Academy reviews.
5. Verify backup/restore, shutdown, kill switch and production operating runbooks.
6. Finalize PR #25 provenance/acceptance ledger; keep it Draft until evidence is complete.
7. Obtain explicit FGT merge and deployment approval; verify deployed SHA and smoke/E2E results.
8. Close/supersede source PRs only after the canonical PR safely merges and traceability is complete.


### Deployment cutover boundary

- `docs/WI_SINGLE_RELEASE_CUTOVER_RUNBOOK.md` is the canonical one-deployment runbook and rollback procedure.
- Mission Control currently binds to loopback only. Public deployment is blocked until a private network/reverse-proxy topology, TLS, trusted-origin/CSRF controls, session-secret handling and threat-model review are completed.
- The integration PR #25 remains Draft. No CI run, full Python suite, Node test runner, browser E2E or production deployment has occurred.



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


## Continuation refresh — WI-only transformation chain — 2026-11-28

- Recovered the interrupted work from the live PR #25 tree rather than restarting. Governance engine, docket/route/UI integration, target-bound FGT ratification, Venture Foundry and release-readiness governance, additive migration, tests, and unified audit hooks are present in the candidate tree. This confirms presence/integration paths for further review, not runtime correctness or test success.
- Ported the roadmap reconciliation from source PR #26 into PR #25: canonical docs/ROADMAP.md includes the WI institutional phases through phase 20; root WI_ROADMAP.md is explicitly a compatibility pointer.
- Added the WI-only execution chain and crosswalk. It maps legacy W0–W11 to phases 00–20 without adding the denominators and excludes Whetzy product implementation tasks. Whetzy remains read-only/isolated and independently operable.
- Live PR #25 snapshot: OPEN / DRAFT / unmerged; branch integration/wi-single-release-2026-11-28; HEAD 06371c99703f54ee88235e2c7402cdb05494b007; base main bb51d49097b9f0c00734f32b4b05570a9b5349ec; 2,738 commits ahead / 0 behind; 518 changed files. Point-in-time values only.
- PR #26 remains open as a source/provenance PR; its two documentation changes are ported to #25. Do not close it until final consolidation acceptance.
- No Python/HTTP/browser E2E, concurrency, recovery, security, migration, backup/restore or operational tests were executed in this update. No status is promoted to TEST_EXECUTED/TEST_PASSED. No merge, deploy, paid provider, agent/worker activation, customer outreach, finance action or Whetzy repository write occurred.

### Immediate continuation order
1. Finish code-level review of the interrupted governance tranche at the exact live PR #25 HEAD.
2. Reconcile acceptance registry and phase/wave crosswalk.
3. Close runtime/scheduler/budget recovery and Academy transactional evidence gaps.
4. Close Mission Control/HQ route and browser-E2E coverage gaps.
5. Close finance/venture isolation and read-only Whetzy boundary contracts.
6. Prepare the final local verification pack and retain tests for the clean local execution phase.

## Code-review continuation — release governance target binding — 2026-11-28

A targeted source review of the interrupted G6-16 tranche found one real contract gap: ReleaseReadinessService verified that a docket was FGT-ratified but did not ask the governance engine to bind that decision to the exact release version and canonical manifest digest. This contradicted the documented contract and the fake governance test's required argument.

Corrected on the canonical branch:
- Governance verification now receives release-version:<version_id> and release-manifest-sha256:<canonical_digest>.
- Returned proof is checked for exact docket ID, RATIFIED/RATIFY outcome, exact binding set and a valid lowercase SHA-256 decision digest.
- Approval insert now uses BEGIN IMMEDIATE; existing unique constraints prevent reusing a version or docket; duplicate consumption is returned as ReleaseReadinessError.
- Tests now require the exact release binding, reject a mismatched proof, and reject reuse of a governance docket across release versions.

These tests remain TEST_AUTHORED, not TEST_EXECUTED. No local or CI test was run.


## Academy W4 continuation — 2026-11-28

Current source reconciliation:
- W4-01 profile bootstrap: historical defect is superseded; current ProfileStore accepts the dormant unassigned sentinel and bootstrap metadata changes are Owner-gated.
- W4-04 Academy assessment → skill evidence: already atomic in the current tree through KnowledgeRegistry.record_assessment_in_transaction.
- W4-05 certificate/career projection: corrected in this continuation. Certificate issue and revocation now append career skill events in the same SQLite transaction as their Academy records; the undefined career_evidence_ref was removed and verified assessment evidence is used.
- Added failure-injection tests for certificate issue/revocation atomicity. TEST_AUTHORED, not executed.
- W4-02 reviewer access to runtime artifacts remains open: put_runtime still defaults ACL to learner-only and Academy evidence verification requires assessor access. A narrowly scoped Owner-authorized grant/revoke path bound to exact learner, assessor, assessment/review case, department, data class and expiry is still required.

## W4-02 reviewer artifact access — 2026-11-28

Implemented a scoped Owner-controlled grant/revoke mechanism in EncryptedArtifactVault and connected it to Academy and Mission Control. Grants bind exact artifact digest, learner, assessor, department and review case; only enabled qualified department-scoped assessors qualify; expiry is capped at seven days and artifact expiry; revocation is append-only; reads are audited and capped at INTERNAL. No broad department ACL was introduced.

Added artifact-vault and Mission Control HTTP regression tests. TEST_AUTHORED, not TEST_EXECUTED. The full runtime-result-to-Academy flow and independent security review remain open.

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

## Mission Control route inventory delta — 2026-11-28

Added two Owner-only Academy artifact-review grant routes (grant and revoke) with direct HTTP regression coverage. The historical 198-pattern inventory is now at least +2 patterns; a full exact method/path recount is still required. Tests authored, not executed.

## Acceptance and wave count refresh — 2026-11-28

Current PR #25 acceptance registry: 213 unique controls; PASS 4 (G0-01, G0-02, G0-04, G0-06), IN_PROGRESS 140, NOT_STARTED 67, BLOCKED 2 (G1-16, G1-17), WAIVED 0. No new control was promoted by this continuation because no tests were executed.

All 12 legacy wave gates W0–W11 remain unclosed: W0–W10 IN_PROGRESS, W11 BLOCKED. Remaining count is 12. Once W0 is accepted, 11 subsequent waves remain.

W4-02 follow-up hardening: duplicate active grants are denied, latest grant event governs (no fallback after revocation), and Mission Control grant/revoke payloads enforce exact key sets. Tests added for duplicate grant and spoofed owner_id rejection; not executed.

## 10. Candidate snapshot after GOV-13 hardening — 2026-11-28

- Canonical PR: #25, OPEN / DRAFT / unmerged; branch integration/wi-single-release-2026-11-28.
- Candidate HEAD at this snapshot: 2f7e637ef2da9c7edc4185f8083dac0332782199; base main: bb51d49097b9f0c00734f32b4b05570a9b5349ec.
- Acceptance registry: 214 controls, 214 unique IDs; PASS 4, IN_PROGRESS 141, NOT_STARTED 67, BLOCKED 2, WAIVED 0. GOV-13 remains IN_PROGRESS.
- Project test suites, real migrations, HTTP/browser flows, concurrency and recovery tests were not executed. No Actions run was triggered.
- One isolated in-memory SQLite trigger smoke was executed: a first valid Owner ratification update was accepted; later update and deletion were rejected. This is not a project test or migration verification.
- main remains unchanged; no merge, deployment, paid service, worker/provider activation or external/financial action occurred.

Re-fetch the PR head and acceptance registry before relying on this snapshot; subsequent commits supersede it.

## Scheduler and budget recovery hardening — 2026-11-28

- Canonical PR: #25, branch `integration/wi-single-release-2026-11-28`; main remains untouched.
- Corrected expired-task Owner requeue: it now requires no unresolved mission-scoped external actions and no `RESERVED` primary reservation for the task or auxiliary reservation correlated to the task/mission.
- Authenticated Owner requeue now validates the session, signing-key fingerprint, nonce and revocation state using the same SQLite `BEGIN IMMEDIATE` connection as the queue transition.
- Changed files: `src/wi/scheduler.py`, `src/wi/owner_auth.py`, `tests/test_scheduler.py`, `tests/test_owner_auth.py`, `docs/WI_RUNTIME_SCHEDULER.md`, `docs/WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md`, and `config/master_continuation_acceptance.json`.
- Three regression tests authored in this tranche: reservation gate (primary + auxiliary + successful release after settlement), revoked Owner session denial, and transaction-bound session verification.
- Acceptance registry remains 214 controls / 214 unique IDs: PASS 4, IN_PROGRESS 141, NOT_STARTED 67, BLOCKED 2, WAIVED 0. G1-05 and G1-07 remain IN_PROGRESS; no status was promoted.
- Tests, real migrations, crash/restart fault injection, two-process SQLite contention, HTTP/browser E2E and independent security review remain NOT EXECUTED / OPEN. No Actions run was triggered.
- No runtime, workers, providers, paid services, financial operations, merge or deployment were activated. PR #25 remains the single release candidate; approval to merge is still reserved to FGT.


## Scheduler queue-writer parity follow-up — 2026-11-28

- `TaskScheduler.enqueue` now revalidates the persisted parent mission status and department, plus dependency existence and same-mission membership, inside `BEGIN IMMEDIATE` before insertion. The earlier MissionStore read is a fast precheck only.
- The intentional direct `MissionPlanDispatcher` queue writer now applies the same secret-bearing payload validator as `TaskScheduler.enqueue`, enforces the 32 KiB task payload cap and bounds the assigned principal ID. It preserves the atomic mission approval + mission transition + task batch + ledger transaction.
- Added regressions for stale parent-state rejection and direct-writer validator failure rollback.
- Total new test methods in the scheduler recovery/parity continuation: five across `tests/test_owner_auth.py`, `tests/test_scheduler.py` and `tests/test_mission_plan_dispatcher.py`. All are authored, NOT EXECUTED.
- Acceptance G1-05 remains IN_PROGRESS; registry remains 214 unique controls (4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED, 0 WAIVED). No acceptance state was promoted.
- Full differential equivalence of both queue writers, two-process race tests, crash/restart fault injection, real migration checks and exact-SHA suite remain open. No Actions run, merge or deployment occurred.


## Exact code snapshot before this status-document update — 2026-11-28

- Branch: `integration/wi-single-release-2026-11-28`; code HEAD: `e2616838af715a241a65e228ea977a52e2d2d33c`; base: `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- GitHub compare: 2,885 commits ahead / 0 behind. PR #25 remains OPEN / DRAFT / unmerged / mergeable=true; 524 changed files; 95,680 additions / 1,283 deletions.
- Exact-HEAD PR workflow runs returned: 0. Combined status endpoint was unavailable to the integration (HTTP 403); no status conclusion is inferred.
- Structural re-fetch confirmed the current source contains persisted parent-state/dependency revalidation under the write lock, the direct dispatcher payload validator and size cap, and the Owner transaction-bound verification. Acceptance JSON parses with 214 unique IDs and counts 4 PASS / 141 IN_PROGRESS / 67 NOT_STARTED / 2 BLOCKED / 0 WAIVED.
- Current test inventory in the touched files: 37 scheduler test methods, 11 MissionPlanDispatcher test methods and 10 Owner auth test methods. This is a source inventory only; none were executed in this tranche.
- The documentation commit that appends this snapshot will supersede the code HEAD above; re-fetch the branch HEAD before any final verification.


## SQLite concurrency and migration tranche — 2026-11-28

- Schema initialization and additive migration are now serialized under `BEGIN IMMEDIATE` in EventLedger, TaskScheduler, MissionPlanDispatcher, ResourceBudgetLedger and ActionReconciler.
- Owner-authenticated action reconciliation now verifies the live session on the same transaction used for action status, budget reconciliation and ledger events.
- Added five regression methods: concurrent budget cap contention, concurrent idempotent reservation, concurrent legacy budget schema upgrade, competing task lease claims and transaction-bound reconciliation Owner auth.
- Acceptance registry: 214 unique controls; G1-05 and G1-07 remain IN_PROGRESS. No acceptance control was promoted.
- Tests are authored, NOT EXECUTED. No Actions run was triggered. Process-kill, multi-process, WAL backup/restore, disk-full and full historical migration matrix remain open.


**Additional reconciliation-auth fence — 2026-11-28:** `ActionReconciler.resolve_authenticated` now passes the Owner session authority into the reconciliation operation and verifies it on the same active `BEGIN IMMEDIATE` connection used for action status, auxiliary budget disposition, reconciliation record and ledger writes. This closes the session-revocation race for action reconciliation as well as scheduler release. A regression asserts that the verifier receives an active transaction; authored, NOT EXECUTED. Owner-authenticated history reads are still separate read paths and require a distinct revocation/privacy review.


## Exact candidate snapshot — SQLite concurrency tranche — 2026-11-28

- PR #25 head at this snapshot: `cc33c6ea11e522b108ef40029faf925b3168a7f6`; base `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- PR metadata: OPEN / DRAFT / unmerged / mergeable=true; 2,907 commits ahead / 0 behind; 524 changed files; +95,943 / -1,284.
- Exact-HEAD PR workflow runs returned: 0.
- Structural checks on source files: all five schema initializers contain `BEGIN IMMEDIATE`; ActionReconciler uses transaction-bound Owner auth; 214 acceptance IDs are unique (4 PASS / 141 IN_PROGRESS / 67 NOT_STARTED / 2 BLOCKED / 0 WAIVED).
- Test inventory: 32 budget tests, 38 scheduler tests, 14 reconciliation tests. These are counts of authored test methods only; no test execution is claimed.
- The commit appending this snapshot will supersede this HEAD. Re-fetch the branch before any final verification.


**SQLite backup/restore regression authored — 2026-11-28:** `tests/test_resource_budgets.py` now creates a committed reservation in the live WAL database, uses Python SQLite's online `Connection.backup()` API to create a backup and restore copy, then checks `PRAGMA integrity_check`, the restored reservation, its audit event and the ledger hash chain. This is a regression test only; it has NOT BEEN EXECUTED and does not provide an operational backup schedule, retention policy, off-host copy, encryption-at-rest proof or restore drill.


**Acceptance note — G9-07:** concurrency and SQLite WAL backup/restore regression coverage is now indexed as authored evidence, but G9-07 remains NOT_STARTED. No load-test, multi-process, process-kill or operational restore-drill result is claimed.


## SQLite multi-process and audit-failure continuation — 2026-11-28

- Added a spawn-based six-process budget contention regression: exactly three 30-unit reservations against a 100-unit limit, three denials, three audit events and valid ledger chain are required. Child exceptions are surfaced distinctly; joins and cleanup are bounded.
- Added deterministic audit-append failure injection for a budget reservation; the test asserts both the reservation and ledger event roll back together and the existing chain remains valid.
- Added canonical detail: `docs/WI_SQLITE_MULTIPROCESS_AND_AUDIT_FAILURE_CONTINUATION_2026-11-28.md`.
- Both tests are AUTHORED, NOT EXECUTED. No PASS promotion. G1-07 remains IN_PROGRESS; G9-07 remains NOT_STARTED because this is not load testing, hard process-kill recovery or an operational restore drill.
- No Actions run, merge, deployment, worker/provider/runtime activation or financial/external operation.


### Abrupt SQLite process-termination regression — 2026-11-28

- Added `test_process_termination_recovers_budget_transaction_at_audit_boundaries` to `tests/test_resource_budgets.py`. Spawned child processes terminate abruptly with `os._exit` at two points inside the real `ResourceBudgetLedger.reserve()` transaction: after the reservation insert/before audit append, and after audit append/before commit.
- The parent reopens SQLite and asserts integrity, absence of the uncommitted reservation and event, and a valid ledger chain. This is authored, NOT EXECUTED; it is not host/power-loss or service-manager recovery evidence.
- Canonical detail: `docs/WI_SQLITE_MULTIPROCESS_AND_AUDIT_FAILURE_CONTINUATION_2026-11-28.md`. G1-05/G1-07 remain IN_PROGRESS; G9-07 remains NOT_STARTED.


### Historical SQLite migration matrix — 2026-11-28

- Added `tests/test_sqlite_migration_matrix.py` with three legacy fixtures for ResourceBudgetLedger (primary + auxiliary reservation tables), TaskScheduler (`lease_token`, `depends_on_json`, `next_attempt_at`) and ActionReconciler (four Owner reconciliation metadata columns).
- Each fixture asserts the existing row survives the additive upgrade and a second initialization is idempotent. These tests are AUTHORED, NOT EXECUTED.
- Canonical scope and gaps: `docs/WI_SQLITE_HISTORICAL_MIGRATION_MATRIX_2026-11-28.md`. This is not a full inventory of every historical WI database; MissionStore has no explicit additive ALTER migration in its inspected constructor.
- G1-05 remains IN_PROGRESS; G9-07 remains NOT_STARTED. No acceptance PASS is inferred.


### MissionStore transaction-boundary finding — 2026-11-28

Source review found that `MissionStore.create()`, `record_owner_approval()` and `transition()` append to EventLedger and mutate mission rows in separate operations. The constructor permits distinct mission and ledger SQLite paths (also reflected in `tests/test_missions.py`), so no shared SQLite atomicity can be claimed. Authenticated mission approval verifies its Owner session before the write path, leaving concurrent revocation semantics unproven. This was documented as an open G1-05 gap in `docs/WI_SQLITE_HISTORICAL_MIGRATION_MATRIX_2026-11-28.md`; no behavior or constructor contract was silently changed. Remediation requires either a same-database contract and caller migration or a durable cross-database outbox/reconciliation design, plus transaction-consistent Owner auth.


### MissionStore atomic transaction remediation — 2026-11-28

- `src/wi/missions.py` now enforces that MissionStore and EventLedger resolve to the same SQLite file. Authenticated approvals additionally require OwnerSessionAuthority to use that same file.
- `create()`, `record_owner_approval()` and `transition()` now acquire `BEGIN IMMEDIATE` and append their hash-chained event with `EventLedger.append_in_transaction()` on the same connection. Domain state and audit commit/rollback together.
- Authenticated Owner verification now runs with `owner_sessions.verify(token, _connection=db)` inside the same write transaction, fencing revocation races. RuntimeHost already supplies the shared host database to these components.
- `tests/test_missions.py` adds injected failure rollback checks for create/approval/transition, transaction-bound Owner verification, revoked-session and database-mismatch checks. 12 test methods in this file. All authored, NOT EXECUTED.
- G1-05 remains IN_PROGRESS pending execution, broader process-level stress, production migration verification and independent review.


### MissionStore concurrency regressions — 2026-11-28

Added two barrier-synchronized two-thread tests in `tests/test_missions.py`: concurrent transitions from the same initial state must yield one committed transition and one rejected stale transition with exactly one audit event; concurrent creation of the same mission ID must yield one row and one creation event. Both assert ledger-chain validity. The test module now has 14 methods. These regressions are AUTHORED, NOT EXECUTED and do not establish multi-process/host stress.


### MissionStore consumer database-contract follow-up — 2026-11-28

- Source audit confirmed RuntimeHost wires EventLedger, MissionStore, TaskScheduler, MissionPlanDispatcher and OwnerSessionAuthority to the same host SQLite file.
- Found two constructor-level holes outside the primary host wiring: TaskScheduler did not enforce equality with MissionStore/EventLedger; MissionPlanDispatcher did not enforce equality with EventLedger.
- Fixed both contracts using resolved filesystem paths. TaskScheduler now rejects either scheduler/mission or scheduler/ledger mismatch. MissionPlanDispatcher rejects dispatcher/ledger mismatch before dispatch.
- Added one regression method to each consumer test module. Current inventories: 14 MissionStore tests, 39 scheduler tests, 12 dispatcher tests. All are AUTHORED, NOT EXECUTED.
- Canonical audit: `docs/WI_MISSION_STORE_CONSUMER_DATABASE_CONTRACT_2026-11-28.md`. This closes only the two identified constructor-contract gaps; repository-wide SQLite path/schema inventory, broader dispatcher/scheduler parity, multi-process mission/dispatch tests and exact-SHA execution remain open.
- G1-05 remains IN_PROGRESS. No acceptance PASS promoted; no Actions, runtime, worker, provider, merge or deployment activated.


### Read-only SQLite inventory instrumentation — 2026-11-28

- Extended `scripts/wi_engineering_audit.py` to emit a static SQLite inventory: AST-discovered `sqlite3.connect` sites and path expressions, SQL DDL/PRAGMA string operations, and `BEGIN IMMEDIATE` / `append_in_transaction` sites.
- Added `test_sqlite_inventory_finds_connections_ddl_and_transaction_sites` to `tests/test_wi_engineering_audit.py`.
- The existing `scripts/verify_wi.py` already invokes `wi_engineering_audit.py`; the new inventory is therefore included in the existing local verification report without adding a separate runtime stage.
- Scanner and regression are AUTHORED, NOT EXECUTED. Static discovery can miss dynamic SQL, indirect connection factories and runtime-resolved paths; human reconciliation remains required. Do not treat the scanner report as a complete migration history.


### Founder / AQIL SQLite boundary continuation — 2026-11-28

- RuntimeHost source inspection confirms three separate stores: WI operating, Founder personal and AQIL institutional research. Founder portfolio risk is a read/projection service over the Founder reconciliation registry; AQIL market data, experiment, research-plan, paper-portfolio and risk-governance services share the AQIL database by constructor wiring.
- Applied defensive canonical-path consistency hardening in five constructors: schema initialization now uses the same canonical `self.database` attribute as subsequent operations in Founder reconciliation and four AQIL services. Source review does not prove a CWD-change production defect because schema initialization occurs during construction; do not count this as a confirmed bug fix.
- Changed files: `founder_portfolio_reconciliation.py`, `aqil_experiment_registry.py`, `aqil_research_pipeline.py`, `aqil_paper_portfolio.py`, `aqil_risk_governance.py`.
- Also normalized the primary RuntimeHost database argument with `Path.resolve()` before constructing dependent services, so EventLedger, MissionStore, OwnerSessionAuthority, scheduler and the operational service graph receive an absolute primary path.
- Source-level only. No tests or local scanner execution are claimed. Remaining indirect factories and other SQLite sites still require inventory/reconciliation.
- Canonical detail: `docs/WI_MISSION_STORE_CONSUMER_DATABASE_CONTRACT_2026-11-28.md`. G1-05 remains IN_PROGRESS; no acceptance PASS inferred.

### LearningMemory atomicity and EventLedger path stability — 2026-11-28

- Found a real split-commit risk in LearningMemory: proposal, review and promotion domain writes were committed separately from EventLedger.append; the constructor also permitted a separate ledger database.
- Fixed the constructor contract (same resolved database), and moved all three write paths to BEGIN IMMEDIATE plus EventLedger.append_in_transaction() on the same connection. Review status and next memory version are now read/assigned under the write lock.
- EventLedger now resolves file-backed paths at construction and rejects the private `:memory:` database explicitly. Its schema initializer and all operational methods open separate connections, so preserving the sentinel would initialize one ephemeral database and then open a different empty database for later operations. LearningMemory independently rejects `:memory:` and requires a file-backed shared database. RuntimeHost resolves its primary database once before wiring services.
- Added four authored LearningMemory regressions (split DB rejection; rollback at proposal/review/promotion audit boundaries) and one authored EventLedger relative-path/CWD regression. They are NOT EXECUTED.
- New open finding: KnowledgeRegistry has nine domain-write paths that append audit events separately and does not enforce same-database construction. Next tranche must remediate those paths atomically and add failure-injection coverage. G1-05 remains IN_PROGRESS.

### KnowledgeStore atomic writer remediation — 2026-11-28

- Enforced a shared resolved database contract between KnowledgeStore and EventLedger.
- Converted all nine knowledge domain-write paths (source register/enable/disable, document quarantine/review, claim create/evidence attach/assessment, publisher-perspective review) to BEGIN IMMEDIATE and append_in_transaction on the same connection.
- Added nine audit-failure rollback tests plus split-database rejection. tests/test_knowledge.py now has 20 methods. All are AUTHORED, NOT EXECUTED.
- Multi-process race coverage, duplicate-ingestion/replay semantics and exact-SHA execution remain open. G1-05 remains IN_PROGRESS.


### SQLite private in-memory database fail-closed correction — 2026-11-28

- Re-reviewed the EventLedger connection lifecycle: `_initialize()`, append, list and verification each open independent SQLite connections. The literal `:memory:` name is private to one connection; the initialization connection closes before later operations, so the schema/data do not persist across those connections.
- EventLedger now rejects `:memory:` with a clear ValueError and requires a file-backed database. LearningMemory independently rejects the same unsupported configuration before resolving paths. This avoids silently converting the sentinel into a filesystem path or reporting a false shared-database match.
- Added regression methods in `tests/test_ledger.py` and `tests/test_learning_memory.py`. These tests are AUTHORED, NOT EXECUTED. No repository-wide call-site sweep for direct `:memory:` use has yet been completed; remaining SQLite inventory work is still open.
- Evidence for SQLite connection-scoped private memory and the supported named shared-cache URI alternative: Python sqlite3 documentation and SQLAlchemy SQLite dialect documentation. This implementation deliberately chooses fail-closed file-backed storage rather than introducing a shared-memory URI lifecycle/anchor connection into the production ledger.


### KnowledgeStore regression discovery correction — 2026-11-28

- A follow-up inspection found the nine KnowledgeStore rollback regressions and split-database constructor regression had been appended after the module-level `if __name__ == "__main__": unittest.main()` block. They were therefore not methods of `KnowledgeStoreTests` during normal unittest discovery. The earlier statement that 20 test methods represented discoverable coverage was inaccurate.
- Moved the helper and all 10 regression methods back inside `KnowledgeStoreTests`, and moved the module entrypoint to the end of the file. Static source re-fetch now confirms 20 `test_*` methods and two helper methods in the class, with the entrypoint after them.
- This is a source-structure correction only. The module has NOT been imported or executed, so syntax, discovery and behavior still require exact-SHA local verification. Do not count the regressions as passing.


### Exact candidate snapshot after SQLite and test-discovery corrections — 2026-11-28

- PR #25 branch: `integration/wi-single-release-2026-11-28`; exact HEAD before this status append: `1ab6bad9d6e76203a51433cffeeaa061c4ac5d2b`; base `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- PR remains OPEN / DRAFT / unmerged. Latest metadata: 3,008 commits, 528 changed files, +97,315 / -1,359. GitHub PR fetch reports mergeable; no merge performed.
- Exact-HEAD PR workflow runs: 0; submitted reviews: 0.
- Structural re-fetch confirms test-method counts: KnowledgeStore 20, EventLedger 8, LearningMemory 8. These are source inventories only; tests have NOT been executed and unittest discovery has not been run.
- G1-05 remains IN_PROGRESS. The full SQLite connection/path/migration inventory, direct `:memory:` call-site sweep, multi-process domain races, recovery/migration matrix, exact-SHA verifier and independent review remain open.
- No Actions, local test execution, merge, deployment, runtime/worker/provider activation, paid spend or financial operation was triggered.
