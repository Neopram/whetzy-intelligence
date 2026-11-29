# WI — Master transformation execution chain (WI-only extraction)

Date: 2026-11-28  
Owner / final authority: Founder / Owner (FGT)  
Repository scope: Neopram/whetzy-intelligence only  
Canonical release line: PR #25, integration/wi-single-release-2026-11-28  
Status: implementation continuation; not release acceptance

## 1. Purpose and scope boundary

This document extracts WI-specific requirements from the combined WI × Whetzy directive and converts them into an executable institutional work chain. It does not import Whetzy product implementation tasks into WI. Whetzy-specific curriculum, learner journeys, billing, browser code execution, adaptive-learning validation, content licensing and product UI work remain outside this repository's implementation scope.

WI may maintain a read-only, least-privilege integration contract for Whetzy. The product remains independently operable, with separate repository, data, credentials, customers, billing, release authority and production controls. WI is not a mandatory runtime dependency for Whetzy.

## 2. Non-negotiable operating rules

1. Evidence states stay distinct: EXISTS, IMPLEMENTED, INTEGRATED, TEST_AUTHORED, TEST_EXECUTED, TEST_PASSED, SECURITY_REVIEWED, OPERATIONAL and PRODUCTION_VERIFIED are not interchangeable.
2. Documentation, static inspection, test presence, mergeability and profile counts do not prove execution or acceptance.
3. FGT approval remains required for merge to main, deployment, external contact/publication, paid services, contracts, financial actions, custody, token issuance, live trading, destructive migrations and access to real personal data.
4. Unknown identity, compartment, scope, approval, budget, provenance or environment means deny/defer.
5. Zero-budget-first: no paid provider, hosted runner, compute, subscription, data feed or automatic paid fallback without approval.
6. Agent identity, role, rank, curriculum, certificate or model capability never grants runtime principal status, clearance, tools, budget or authority.
7. Headquarters presence, mission progress, revenue, customers, provider connectivity and agent activity must derive from persisted, authenticated evidence or be explicitly labelled profile/design-only.
8. No direct Whetzy production database connection, learner PII, billing credentials, student records, production writes or release authority is granted to WI.
9. PR #25 remains the canonical WI release candidate. This work does not modify the Whetzy repository.
10. Tests may be authored and wired into verifiers, but are reserved for the clean local final run as requested; do not label them executed or passed in this session.

## 3. WI-only scope extracted from the master directive

### 3.1 Repository, architecture and documentation truth
- Reconcile branch/PR ancestry, source provenance, candidate diffs and exact HEADs.
- Inventory source, config, schemas, migrations, tests, scripts, workflows, assets and documentation.
- Detect stale/contradictory/duplicate documentation, stubs, dead routes, uncalled modules, unsafe defaults, TODOs, silent exception paths and untested side effects.
- Maintain one canonical index, release ledger, acceptance registry and current continuation handoff; archive rather than erase useful history.
- Map requirements to modules, callers, tests, risk, acceptance controls and evidence.

### 3.2 Identity, governance and authorization
- Verify Owner/Agent authentication, session binding, revocation, key rotation, C0–C5 clearance and R0–R5 action risk as separate dimensions.
- Audit every Mission Control route and service façade; derive actor identity from verified sessions, not request-body actor IDs.
- Require target-bound, digest-bound, time-valid FGT ratification for reserved venture/release actions; prevent docket reuse and preserve append-only decision history.
- Keep C5 and OWNER-RESERVED non-delegable; preserve kill switches and default-deny behavior.
- Verify governance docket visibility is scoped to authenticated seats and bodies.

### 3.3 Runtime, scheduler and recovery
- Verify lifecycle admission, READY gating, bounded start/stop, worker registration, shutdown drain, lease retention, cancellation and process ownership.
- Trace every scheduler, queue, dispatcher, supervisor, claim/complete/fail, retry and reconciliation caller.
- Reconcile RESERVED budgets after interruption; separate estimates from measured cost; enforce idempotency before replay.
- Add tests for multi-process races, duplicate delivery, lease expiry, process termination, dead-letter, partial writes, restart and uncertain external actions.
- Do not activate workers or providers as a side effect of verification.

### 3.4 Agent Institution, Academy and Headquarters
- Reconcile canonical departments, divisions, 39 profile records, 46 curricula, learning paths, mentors, candidate staffing and room mappings.
- Preserve the six Business Ventures studios as functional units, not duplicate departments.
- Keep candidates unassigned, Academy unenrolled/unassessed and runtime principals/presence disabled until separate evidence and FGT authorization.
- Make Academy assessment and skill-evidence persistence atomic or recoverable through a transactional outbox.
- Enforce runtime artifact ownership/ACL, evidence provenance, independent assessors and certificate lifecycle.
- Make Headquarters presence derive from authenticated runtime events; profile-only states must not appear online.

### 3.5 Business Ventures & Revenue
- Treat WI Business Ventures & Revenue as a first-class division, separate from WI Institutional Operations and portfolio companies such as Whetzy.
- Reuse existing Research, Engineering, Creative, Growth, Finance, Governance and QA departments; do not duplicate IDs.
- Maintain six studios: AI Automation, Market Intelligence, Digital Solutions, Creative & Growth, Business Intelligence as a Service, and Digital Products & Micro-SaaS.
- Require evidence-backed opportunity → ICP/problem → offer → price/cost → delivery capability → legal/privacy review → pilot → QA → invoice/collection → retention stages.
- Distinguish candidate talent, draft missions, verified capability, active customer, booked revenue and collected cash.
- Keep budgets at EUR 0; no outreach, publishing, contract, invoice, payment or paid spend without FGT approval.

### 3.6 Financial, token and capital intelligence
- Treat accounting/reconciliation as internal evidence systems; balanced entries do not prove bank cash, legal ownership or tax correctness.
- Keep Founder Wealth, WI operating funds, Agent Economy and portfolio businesses in separate compartments and ledgers.
- Keep market research and portfolio analytics read-only/paper-only. No wallet custody, keys, signing, transfers, token issuance, sale, exchange listing or live trading.
- Require external legal/accounting review for statutory, tax, issuer, investment or regulated conclusions.

### 3.7 WI ↔ Whetzy boundary contract
- Allowlisted repository metadata/code/docs/tests/config/migrations/workflows only where explicitly approved.
- Aggregate or pseudonymized product metrics only; no learner-level PII by default.
- Proposals must include hypothesis, evidence, paths, risk, cost, test plan and rollback.
- Any future execution bridge writes only to an isolated feature branch and opens a PR; it cannot merge or deploy.
- Whetzy must remain fully functional when WI is unavailable.
- The present implementation state is a read-only/design boundary; no production connector is assumed active.

## 4. Crosswalk: legacy 12 waves to canonical phases 00–20

The 12-wave registry and canonical roadmap are different planning taxonomies. They must not be added together or used as interchangeable denominators.

| Canonical phase | Primary WI domain | Related legacy wave(s) | Closure evidence |
|---|---|---|---|
| 00 | Baseline, repository governance, division isolation | W0 | exact refs/PR graph, inventory, decision log, threat model |
| 01 | Core ledger, profiles, mission lifecycle | W0, W1, W3 | integrity, schema, lifecycle and restore evidence |
| 01B | Career, CV, skill ontology and continuity | W3, W4 | attributable evidence, version history, no self-certification |
| 02 | Clearance, compartments, capabilities, approvals | W0, W1, W7 | positive/negative auth tests, revocation, kill-switch evidence |
| 03 | Mission Control, Founder inbox, HQ | W2, W8 | route coverage, persisted projections, browser E2E |
| 04 | JARVIS, model gateway, runtime and scheduler | W1, W2, W7 | lifecycle, DAG, budgets, cancellation, recovery and model gates |
| 05 | Academy, Society, evaluation and succession | W4, W8 | enrollment, assessment, artifact ACL, independent review, career projection |
| 06 | Councils, leadership, Agent Foundry | W3, W4, W5, W6 | quorum, ratification, appeals, sandbox and succession evidence |
| 07–08 | Whetzy read-only intelligence and bounded improvement workflow | W0, W10 | scoped contract, no-PII/no-write tests, graceful degradation |
| 09–11 | External communities, Creative & Media, Growth/Commercial | W5, W6, W9 | terms/rights/privacy, draft-only workflows, outreach approval gates |
| 12 | Institutional graph, decisions, opportunities, public-data research | W2, W3, W5, W9 | provenance, freshness, forecast scoring, reproducibility |
| 13, 13A–13C | Digital twin, quant research and paper workbench | W8, W9, W10 | point-in-time data, out-of-sample, net-of-costs, paper-only tests |
| 14 | Owner Desk, vault and connector catalog | W1, W7, W10 | secret isolation, SSRF/egress, scopes, quotas and revocation |
| 15 | Treasury, reconciliation and reserves | W8, W9, W10 | idempotent journals, reconciliation, recovery, independent review |
| 16 | Owner-only wallet watch/reward research | W9, W10 | no agent keys/signing, evidence and legal/tax review |
| 17 | Optional providers and resource expansion | W1, W7, W11 | terms, quota, cost, ROI and Owner approval |
| 18 | Production/live capability governance | W11, W12, W13 | independent review, exact-SHA proof, explicit authorization |
| 19 | WI↔Whetzy operating alignment | W10, W12, W13 | contract/E2E/isolation/release/rollback evidence |
| 20 | Venture Foundry & External Revenue Operations | W5, W6, W9 | verified capability, buyer evidence, unit economics, pilot and Owner ratification |

Counting rule: the canonical roadmap contains 22 primary phase labels (00, 01, 01B, 02–20, with 13A–13C as named subphases); the legacy acceptance plan contains 12 waves W0–W11. A phase or wave closes only against its own acceptance criteria. Do not combine the denominators or publish a cosmetic global percentage.

## 5. Work chain and dependency order

### Chain A — Recover and finish the interrupted governance tranche
1. Reconcile governance engine, routes, Mission Control, docket and release-readiness changes already in PR #25.
2. Review target-bound decision proof, digest validation, exact resource binding, one-time docket use and append-only event behavior.
3. Review Venture Foundry state transition + decision record + EventLedger transaction boundaries.
4. Review release-readiness additive migration, legacy row preservation and approval idempotency.
5. Review agent docket seat/body authorization and all denial paths.
6. Complete route → authenticated principal → service → DB transaction → ledger → UI crosswalk.
7. Add missing tests or corrections; do not mark as passed before the final local run.

### Chain B — Runtime and data integrity
1. Scheduler caller inventory and direct queue writers.
2. Budget reservation reconciliation and uncertainty state machine.
3. Process-level concurrency and interruption recovery.
4. Shutdown/drain and lease fencing.
5. Migration, backup/restore and rollback contracts.

### Chain C — Academy and agent qualification
1. Repair profile bootstrap contract and align roster schema.
2. Make Academy assessment and skill-evidence persistence atomic/recoverable.
3. Fix runtime artifact ACL/ownership and evidence references.
4. Enforce independent assessor identity and evidence provenance.
5. Reconcile certificate/career/mentorship projections.
6. Keep principal provisioning and activation separately Owner-gated.

### Chain D — Mission Control and Headquarters
1. Audit every route and UI action against server-side session identity.
2. Verify governance docket views and Venture/release forms.
3. Verify real persisted presence and lifecycle telemetry.
4. Add browser E2E coverage in a free/local harness; no fake presence.
5. Preserve 2D fallback, keyboard/accessibility and bounded 3D rendering.

### Chain E — Business Ventures & Revenue
1. Reconcile division/studio configuration and schemas.
2. Validate mission templates, zero-budget constraints and evidence requirements.
3. Build opportunity evidence and unit-economics projections from verified inputs only.
4. Keep leadership vacant until independently qualified and FGT-ratified.
5. Run an internal synthetic/public-data pilot only after tests; no outreach or spend.

### Chain F — Finance and capital controls
1. Verify journal invariants, idempotency, reversal and period-close.
2. Verify source evidence authenticity is not overstated.
3. Test reconciliation crash recovery and compartment isolation.
4. Keep token, wallet, paper trading and Founder wealth isolated and inactive.
5. Require qualified external review for statutory/tax/legal claims.

### Chain G — WI↔Whetzy boundary and engineering bridge
1. Read-only allowlist and manifest.
2. Data minimization and aggregate metrics contracts.
3. Feature-branch-only write adapter with least-privilege credentials.
4. Evidence package and independent diff review.
5. Owner-only merge/deploy; test graceful degradation when WI is offline.

### Chain H — Final local verification and release
1. Freeze a clean candidate SHA and environment versions.
2. Run scripts/verify_wi.py and all relevant Python/HTTP tests.
3. Add/run browser E2E; if absent, record as a release blocker, not a pass.
4. Run multi-process concurrency, fault injection, migration, backup/restore and rollback.
5. Perform independent security/privacy/finance/Academy review.
6. Produce exact-SHA verification pack, SBOM/provenance where feasible, and release manifest.
7. Keep PR #25 Draft until FGT explicitly approves merge; deploy only after separate approval and topology review.

## 6. Status of the interrupted implementation tranche

The current PR #25 tree contains the governance-related implementation tranche and tests/documentation, including institutional governance engine and Mission Control integration; docket projections and seat-scoped agent docket detail; target-bound FGT ratification for Venture Foundry transitions and product release approvals; transactional venture stage/decision/EventLedger integration; additive release-approval migration retaining legacy records; Mission Control forms and authorization/projection tests; and release-contract and institutional-roster audit scripts wired into scripts/verify_wi.py.

This is a repository-presence and integration statement based on the PR #25 tree inventory/source inspection, not proof that every path is correct. Exact-SHA Python suite, browser E2E, migration fault injection, concurrency and recovery tests remain unexecuted. Any unfinished or failing item discovered during the final local run returns to the implementation queue before acceptance.

## 7. Release candidate baseline and provenance

- Canonical PR: https://github.com/Neopram/whetzy-intelligence/pull/25, OPEN / DRAFT / unmerged.
- Branch: integration/wi-single-release-2026-11-28.
- HEAD before this documentation/code continuation batch: 06371c99703f54ee88235e2c7402cdb05494b007. The final HEAD is always the live PR metadata, because each subsequent documentation update creates a new commit.
- Base: main at bb51d49097b9f0c00734f32b4b05570a9b5349ec.
- Compare: 2,747 commits ahead, 0 behind at the refreshed comparison before the latest test addition; PR metadata then reported 520 changed files.
- Source PR #26 remains open as provenance; its two roadmap changes have been ported into PR #25. Preserve source PR history until final consolidation is accepted.
- No tests were run for this documentation reconciliation. No merge, deployment, provider activation, worker activation, external outreach or Whetzy repository write was performed.

Refresh all SHAs and counts before future work. This file is a continuation chain, not a substitute for live GitHub metadata.

## 8. Immediate next actions

1. Continue the interrupted governance review at exact live PR #25 HEAD; inspect complete code paths and add missing tests/corrections.
2. Reconcile the acceptance registry and phase/wave crosswalk.
3. Close runtime/scheduler/budget recovery and Academy transactional evidence gaps.
4. Close Mission Control/HQ route and browser-E2E coverage gaps.
5. Close finance/venture isolation and read-only Whetzy boundary contracts.
6. Prepare the final local verification pack and retain tests for the clean local execution phase.


## Academy W4 source reconciliation update — 2026-11-28

Current-head review established that two historical findings in WI_W4_ACADEMY_PROFILE_BOOTSTRAP_AUDIT_BATCH_15.md are already corrected in the PR #25 tree:
- dormant roster bootstrap accepts runtime_version=unassigned and gates metadata changes through FGT Owner authentication;
- assessment attempt, enrollment event, EventLedger event and skill-assessment projection share one SQLite transaction.

A new defect was found and corrected in this continuation:
- certificate issuance previously referenced undefined career_evidence_ref and wrote the career skill projection after the certificate transaction;
- certificate issuance now derives evidence_ref from the verified assessment evidence list and records career.skill.verified inside the same transaction;
- certificate revocation now records career.skill.staled events in the same transaction as the revocation;
- failure-injection tests cover certificate issue and revocation rollback.

W4-02 remains an open blocker: runtime artifact creation still ACLs only the learner, while Academy evidence verification requires the assessor to read the same artifact. A narrowly scoped, Owner-authorized, expiring, review-case-bound grant/revoke mechanism is required; do not broaden access to all department members. Tests have not been executed.


## W4-02 artifact reviewer access — implementation tranche added

A least-privilege review grant was implemented rather than widening runtime artifact ACLs:
- FGT-only grant/revoke façade and Mission Control routes;
- immutable grant records and append-only grant/revocation events;
- binding to artifact digest, learner, enabled qualified assessor, department and review_case_id;
- expiry capped at seven days and artifact expiry;
- assessor principal revalidation at read time, INTERNAL data-class ceiling and read audit provenance;
- Academy integration for assessment, merit and succession review cases.

Tests added in test_artifact_vault.py and test_mission_control.py. They are authored, not executed. The complete AgentRuntime → artifact → Owner grant → assessor → Academy assessment/certificate chain remains an end-to-end local verification gate.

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


## Current acceptance registry and remaining wave count — refreshed 2026-11-28

The live candidate acceptance registry contains 213 unique controls: 4 PASS (G0-01, G0-02, G0-04, G0-06), 140 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED (G1-16, G1-17), 0 WAIVED. W0 remains open. The 12 legacy wave gates W0–W11 are all unclosed: W0–W10 are IN_PROGRESS and W11 is BLOCKED. Therefore 12 wave gates remain; after W0 is accepted, 11 later gates remain. Do not equate 4 control PASS values with a completed wave.


W4-02 follow-up hardening: duplicate active grants for the same exact scope are rejected; only the newest grant event governs access, so revocation cannot fall back to an older record. Mission Control grant/revoke payloads now enforce exact key sets and reject unknown fields. Regression tests cover duplicate grants and a spoofed owner_id field; not executed.

## 12. Global Data Intelligence — cross-institutional data workstream (2026-11-29)

GDI is an extension of existing W0/W1/W10 and phases 12/13/14/17/18/19, not a new top-level wave. Its source-of-truth design and current code reality are recorded in:

- WI_GLOBAL_DATA_INTELLIGENCE_AUDIT_2026-11-29.md
- WI_GLOBAL_DATA_INTELLIGENCE_MASTER_PLAN_2026-11-29.md
- WI_GLOBAL_DATA_SOURCE_CATALOG_2026-11-29.json

### 12.1 Preserve existing boundaries

Reuse KnowledgeStore for reviewed documents/claims; PublicWebResearch for quarantined search discovery; SafeWebFetcher and feed_ingestion as bounded transport/parser primitives; ResearchIntelligence for claim/source evidence; ExternalProviderRegistry for external business-provider identity/capability onboarding; InstitutionalMarketDataCatalog for AQIL-specific manifests; AQILResearchPipeline for preregistered paper research; and InstitutionalGraph for sourced temporal relationships.

Do not treat any one of these as a global source registry or data lake. First map IDs, rights semantics, database ownership, callers, and audit transactions. In particular, keep the AQIL database separate until a reviewed cross-store contract says otherwise.

### 12.2 GDI execution chain

1. **GDI-00 — reality and overlap audit:** exact refs, code symbols, callers, schemas, tests, provider configs, source allowlists, rights and data stores.
2. **GDI-01 — canonical contract:** SourceProvider, SourceEndpoint, DatasetManifest, DatasetVersion, DatasetEntitlement, AcquisitionRun, ProvenanceRecord, DataQualityReport and access policy; no universal table.
3. **GDI-02 — registry and gateway:** authenticated, default-deny read path; dataset/purpose/department/territory/retention grants; immutable evidence and revocation.
4. **GDI-03 — macro/open statistics:** one World Bank or Eurostat dataset selected after dataset-level rights and vintage review; demonstrate the full lifecycle.
5. **GDI-04 — companies and markets:** SEC filings and selected market/reference data; distinguish fundamentals, delayed/reference/close/adjusted/intraday data.
6. **GDI-05 — crypto/DeFi:** public RPC/indexer adapters; chain identity, provider limits and no wallet/trading authority.
7. **GDI-06 — news/events:** official RSS/Atom/GDELT candidates, claim-level corroboration and source-group independence.
8. **GDI-07 — climate/geospatial/energy/agriculture:** geospatial/timezone/unit-aware contracts and dataset-specific licensing.
9. **GDI-08 — science/technology/cyber/regulation:** metadata/full-text rights separation, dependency and vulnerability provenance, legal-source monitoring.
10. **GDI-09 — entities/graph/signals:** evidence-backed entity resolution, temporal relationships, confidence, counter-hypotheses and reproducible signals.
11. **GDI-10 — department gateway/resilience:** least-privilege queries, freshness, quotas, semantic fallback, revocation, backup and recovery.

### 12.3 Non-negotiable gates

- Discovery is not approval; reachability is not quality; free is not commercial permission.
- No dataset use until the rights for the exact purpose are documented and current.
- No direct external API access by agents outside the gateway.
- No source may change agent instructions or permissions; external content is untrusted data.
- No raw payload retention unless the dataset terms permit it.
- No automatic fallback across semantically different sources.
- No live trading, wallet signing, custody, token issuance or movement of funds.
- Whetzy remains a separate read-only compartment and must operate without WI.
- No provider activation, credentials, paid service, worker, deployment or test-pass claim is implied by these documents.

### 12.4 Acceptance mapping

Proposed GDI control IDs are maintained in the GDI plan only. Do not insert or renumber the canonical 214-control registry until FGT approves the control mapping and compatibility impact. Existing W10-05/W10-06/W10-07 remain IN_PROGRESS; no control is promoted by this documentation update.
