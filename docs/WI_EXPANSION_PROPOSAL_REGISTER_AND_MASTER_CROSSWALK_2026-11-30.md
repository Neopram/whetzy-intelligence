# WI — Approved Expansion Register and Master Crosswalk

**Version:** 1.0  
**Decision date:** 2026-11-30 (Europe/Athens)  
**Repository:** `Neopram/whetzy-intelligence` only  
**Canonical integration candidate:** [PR #62](https://github.com/Neopram/whetzy-intelligence/pull/62)  
**Baseline reviewed:** `58def577c3618c5dc5b5fca4de736cab64891455`  
**Status:** **APPROVED FOR ROADMAP PLANNING AND DOCUMENT RECONCILIATION — NOT IMPLEMENTATION, SPEND, ACTIVATION OR RELEASE APPROVAL**

## 1. Purpose and scope

This register adopts the WI-specific expansion inventory as a governed planning baseline. It reconciles overlapping roadmap, WI-AOS, WI 3.0, Global Data Intelligence (GDI), quantitative research, JARVIS, Virtual Infrastructure Layer (VIL), Agent Academy/Foundry and future-division proposals.

The purpose is to preserve the ideas while preventing duplicate registries, runtimes, databases, schedulers, permission systems, ledgers, UI control planes or acceptance denominators. A proposal may have substantial source code already. Its status must therefore be recorded as a **capability gap**, not presumed to be a missing module.

The inventory source is the WI repository state identified above plus the proposal inventory reviewed on 2026-11-30. It is not a claim that every proposal has been independently re-audited line by line in this update.

### 1.1 Explicit repository boundary

This document governs **WI Intelligence only**. It does not import Whetzy's D01–D15 product capability catalog, Whetzy Cognitive Engine (WCE), Whetzy educational UX backlog, or Whetzy assurance dimensions into WI. Those belong to the separate Whetzy repository and its own authority, data, deployment and release process.

WI may maintain a narrowly scoped, read-only and independently authorized Whetzy integration boundary. Whetzy's code, credentials, data, customer records, release approvals and operating budget remain separate. No write permission or shared production authority is inferred.

## 2. Approval and status semantics

The Founder directive in this conversation approves the following items **for inclusion in WI planning, architecture reconciliation and dependency-ordered backlog**:

1. The 16-capability WI-AOS taxonomy and its 12-wave integration programme.
2. The six WI 3.0 strategic stages and the correctly counted **24** work packages A1–F4.
3. The 20-domain GDI taxonomy, its 15-layer target architecture and **11** work packages GDI-00–GDI-10.
4. The five `DOCUMENTED_ONLY` records in the global capability matrix, preserving the paired Cognitive Council / Adversarial Twin concepts.
5. The JARVIS executive-intelligence expansion, Agent Society/Academy, VIL, collective/adversarial/counterfactual decision capabilities, financial research programmes and future-division portfolio.
6. Cross-cutting proposals for source rights, privacy, security, cost, reliability, resilience, recovery, observability, anti-abuse, provider governance and external interfaces.

“Approved” means **accepted as planned scope**. It does not authorize implementation against production data, new dependencies, new accounts, external access, credentials, non-zero spend, provider/worker activation, deployment, external communications, publication, payments, custody or live financial actions. Those require their own technical evidence and explicit action-level Owner approval.

Use these maturity labels without collapsing them:
- `DOCUMENTED_ONLY`: architecture/proposal exists; no complete integrated implementation demonstrated.
- `PARTIAL`: some implementation exists; contract, wiring, completeness or acceptance remains.
- `IMPLEMENTED`: bounded code exists; tests and integration may still be unproven.
- `INTEGRATED`: a supported caller uses the component; this is not test or operational proof.
- `TEST_AUTHORED`, `TEST_EXECUTED`, `TEST_PASSED`: distinct evidence states tied to an exact SHA.
- `CONFIGURED`, `CONNECTED`, `PROVISIONED`, `ACTIVE`, `PRODUCTION_VERIFIED`: distinct operational states requiring direct evidence.

No percentage is calculated by adding overlapping domains, capabilities, waves, stages, divisions or work packages.

## 3. WI-AOS — canonical 16-capability integration taxonomy

WI-AOS is an evolutionary integration layer over existing WI services. It is not a second agent framework. The following 16 capabilities are retained:

| # | Capability | Existing foundation identified | Planned completion focus |
|---:|---|---|---|
| 1 | Identity & Personality | Versioned ProfileStore/roster and identity/session foundations | Profile lineage, descriptive-vs-observed-vs-verified separation, configuration generation and runtime consistency |
| 2 | Skill Intelligence & Graph | Skill taxonomy, Career/Academy evidence, competency audit and InstitutionalGraph | Canonical IDs, prerequisites/relations, freshness, transfer evidence and graph projection |
| 3 | Intelligent Assignment | Mission planning, dispatcher, principal and qualification evidence | Evidence-aware candidate ranking, capacity/load, policy revalidation at dispatch and execution |
| 4 | Dynamic Teams | Mission DAG, dispatcher, scheduler and CoordinationFabric | Team roles, multi-agent optimization, workload, substitutions, independent reviewers and closeout |
| 5 | Context Composer | ContextRegistry, AgentMemory and ArtifactVault | Task-scoped context selection, ACL/provenance/freshness, token ceiling and reproducible ContextManifest |
| 6 | Agent Memory Architecture | ContextRegistry, AgentMemoryIndex, learning memory, EventLedger and DecisionJournal | One ownership map for episodic, semantic, procedural, working and institutional memory; no duplicate stores |
| 7 | Academy & Career | Academy curricula, assessments, CareerService, mentorship and succession | Qualification cohorts, held-out practical/adversarial exams, verified dossiers, expiry and appeals |
| 8 | Agent Foundry | SkillCandidateRegistry, EvolutionEvaluator and Academy foundations | Proposal, duplication/IP/security review, sandbox evaluation, independent assessment and Owner ratification |
| 9 | Communication & Collaboration | CoordinationFabric, AgentMailbox and mission/task lifecycle | Typed envelopes, handoffs, idempotency, correlation, conflict escalation and ACL-safe payloads |
| 10 | Performance Intelligence | Runtime telemetry, evaluator/contribution records and DecisionJournal | Versioned multidimensional metrics, calibration, reviewer effectiveness, cost and institutional outcomes |
| 11 | Governance & Security | Owner/SessionAuthority, PolicyEngine, clearance, budgets, EventLedger and kill switches | End-to-end enforcement, negative tests, audit, separation of identity/skill/clearance/risk/autonomy/approval |
| 12 | Agent Economy & Recognition | Contribution, merit and reward-simulation foundations | Evidence-based virtual recognition; no XP/rank-to-skill, appointment or permission escalation |
| 13 | Councils & Collective Intelligence | Governance dockets, DecisionJournal, InstitutionalGraph and CIF/evidence-envelope foundations | Authenticated independent viewpoints, quorum, dissent, conflicts, source diversity and outcome review |
| 14 | Succession & Continuity | SuccessionRegistry, CareerService, key rotation and continuity foundations | Handover, dependency concentration, recoverability and separate appointment/permission decisions |
| 15 | Runtime & Model Intelligence | AgentRuntime, RuntimeHost, ModelGateway and provider adapters | Safe routing, generation-bound benchmark, quota/cost evidence and runtime supervision; dormant until gated |
| 16 | Agent Digital Twin | Deterministic business twin calculators, presence and HQ projections | Rebuildable read-only agent projection from real profile, evidence, mission, runtime, telemetry and career events |

These are not 16 nonexistent modules. Source inspection recorded identity/governance/runtime/Academy/collaboration/succession foundations as implemented or integrated in bounded areas; skill graph, assignment, teams, context, memory, Foundry, performance, economy, collective intelligence and agent twin remain partial or require integration. Exact maturity must be taken from the current source/capability matrix and verification evidence, not from this taxonomy alone.

### 3.1 Five matrix records formally marked DOCUMENTED_ONLY

The current `WI_GLOBAL_CAPABILITY_MATRIX_2026-11-29.json` contains five `DOCUMENTED_ONLY` records. One record groups two related concepts; GDI is the fifth record:

| Matrix record | Concepts retained | Primary AOS / WI 3.0 alignment |
|---|---|---|
| 1 | Cognitive Council + Adversarial Twin | AOS-9; WI 3.0 F1; governance and independent review |
| 2 | Dynamic Swarm Compiler | AOS-4/AOS-5; WI 3.0 D2 |
| 3 | Counterfactual Decision Lab | AOS-9/AOS-10; WI 3.0 F1/F3 |
| 4 | Institutional Learning Tribunal | AOS-9/AOS-10; WI 3.0 F1/F3 |
| 5 | Global Data Intelligence (GDI) | AOS-9/AOS-10; WI 3.0 F2; canonical roadmap phases 12–14 and 17–19 |

The first matrix record deliberately preserves Cognitive Council and Adversarial Twin as related but separable responsibilities. Do not fork duplicate council, reviewer, decision, metrics or governance authorities.

## 4. WI-AOS — 12 integration waves

The 12 waves are integration workstreams, not 12 new capabilities to add to the 16-capability count:

| Wave | Name | Principal scope | Main dependencies / roadmap crosswalk |
|---|---|---|---|
| AOS-0 | Forensic Audit | Modules, callers, contracts, routes, databases, workers, evidence and ownership | Canonical phase 00; WI 3.0 Stage A |
| AOS-1 | Identity Consolidation | Canonical identities, profiles, departments, runtime generations | Phases 01, 01B, 02; Stage C/D |
| AOS-2 | Skill Graph & Evidence | Skills, prerequisites, rubrics, evidence, expiry and transfer | Phase 01B/05; Stage C |
| AOS-3 | Mission Intelligence | MissionContract, objectives, scope, deliverables, risk, acceptance and constraints | Phase 04; Stage B/D |
| AOS-4 | Assignment Engine | Evidence-aware agent and team selection, reviewers, capacity and policy | Phases 04–06; Stage D |
| AOS-5 | Dynamic Collaboration | Coordination, handoffs, review, conflicts, lifecycle and recovery | Phases 03–06; Stage B/D |
| AOS-6 | Context Composer | Context, memory, provenance, ACL, ContextManifest and token limits | Phases 01–04/14; Stage D |
| AOS-7 | Runtime & Model Intelligence | Runtime, models, providers, tools, quotas, budgets and supervision | Phases 04/14/17/18; Stage D/E |
| AOS-8 | Academy & Foundry | Qualification, curriculum, career, evolution proposals and sandboxing | Phases 01B/05/06/20; Stage C/F |
| AOS-9 | Institutional Cognition | Memory, knowledge, councils, evidence envelopes and decisions | Phases 06/12/13/20; Stage F |
| AOS-10 | Performance & Continuity | Quality, cost, calibration, resilience, recovery and succession | Phases 01/02/04/12–18; Stage D/F |
| AOS-11 | Mission Control & HQ | Founder control, Headquarters projections, audit and presence | Phases 03/07/14/19; Stage A/B/F |

The AOS-0–11 denominator remains **12**. AOS acceptance gates remain exact-SHA and evidence based; no wave closes because its name appears in this register.

## 5. WI 3.0 — six stages, 24 work packages

WI 3.0 remains the integration programme for the institution:

- **Stage A — Consolidation, forensic audit and integrity:** A1 repository/provenance ledger; A2 contract/documentation reconciliation; A3 exact-SHA verification/supply chain; A4 Mission Control modularization.
- **Stage B — JARVIS Executive Intelligence and communication:** B1 Founder intent intake; B2 mission compiler/delegation; B3 internal communication convergence; B4 external channel adapters.
- **Stage C — Agent Academy, qualification and professional records:** C1 canonical skills/curriculum graph; C2 qualification pipeline; C3 professional dossier; C4 model strategy.
- **Stage D — Persistent runtime, controlled autonomy and multi-agent pilot:** D1 typed MissionContract; D2 evidence-aware team compiler; D3 context integrity; D4 execution/recovery; D5 autonomy policy.
- **Stage E — Virtual Infrastructure Layer:** E1 provider-neutral host/image/workload/placement contracts; E2 placement/isolation; E3 lifecycle/recoverability.
- **Stage F — Continuous institution, collective intelligence and measurable outcomes:** F1 Collective Intelligence Fabric; F2 Global Data Intelligence; F3 performance and digital twin; F4 Foundry and succession.

**Count reconciliation:** A1–A4 (4) + B1–B4 (4) + C1–C4 (4) + D1–D5 (5) + E1–E3 (3) + F1–F4 (4) = **24 work packages across six stages**. The legacy title/statement “18 work packages” is an arithmetic/documentation error and is superseded by this reconciled count. The six stages and 24 packages are a separate programme denominator; they are not added to AOS-0–11 or canonical phases 00–20.

## 6. JARVIS — executive intelligence expansion

JARVIS is the executive interface and Chief of Staff, never a second constitutional Owner. Retain the following complete scope:

1. Founder Direct Line intake and preservation of the original request.
2. Natural-language mission interpretation.
3. Structured extraction of intent, objectives and desired outcomes.
4. Extraction of assumptions, constraints, prohibitions, deadlines and uncertainty.
5. Prompt-injection and malicious-instruction detection for untrusted input.
6. Typed MissionContract with scope-in/scope-out, deliverables and acceptance criteria.
7. Deterministic digest and contract provenance.
8. Mission DAG compilation and dependency validation.
9. AssignmentPlan and evidence-aware staffing proposal.
10. Whole-team selection by verified skills, capacity, compartment, risk and workload.
11. Independent reviewer selection/reservation and conflict detection.
12. Capacity, budget and resource estimates.
13. ContextManifest composition and evidence binding.
14. Persistent mission/task tracking.
15. Status Observer based on durable events and trusted heartbeat.
16. Reports citing observed events, artifacts, tests and unresolved uncertainty.
17. Pause.
18. Cancel.
19. Replan.
20. Escalate blocked dependencies.
21. Recovery/reconciliation for uncertain outcomes.
22. Idempotent communication/handoffs.
23. Mission closure and retrospective.
24. Full Mission Control lifecycle UX and approval handoff.
25. External notification adapters with disabled-by-default, per-channel authorization.

**Current candidate distinction:** PR #62 includes bounded FGT Founder Direct Line and structured MissionContract/plan proposal, Owner-gated dispatch and read-only lifecycle projection. It does not establish a complete natural-language interpreter, team/reviewer compiler, runtime-wide mission budget enforcement, continuous supervision loop or enabled external channels. Proposals remain non-authorizing until the canonical Owner dispatch/policy path approves them.

## 7. Agent Society, Academy, Foundry and leadership

Preserve the following proposed capabilities as one connected qualification/lifecycle programme, not as separate agent registries:

1. Institutional foundation curriculum.
2. Specialty curriculum.
3. Synthetic labs.
4. Practical assessments.
5. Adversarial examinations.
6. Independent assessment.
7. Pilot cohorts.
8. Shadow operations.
9. Controlled principal activation after all gates.
10. Versioned professional profiles.
11. Training and examination history.
12. Evidence-backed competency dossiers.
13. Agent CVs.
14. Professional dossiers and role readiness.
15. Mentoring.
16. Performance review.
17. Evidence-based promotion proposals.
18. Succession.
19. Knowledge transfer.
20. Runtime generation continuity.
21. Cross-training.
22. Leadership competitions.
23. Virtual recognition tied to verifiable contributions.
24. Evaluation appeals and correction.

Fine-tuning/LoRA and shared models remain research options only. They require rights-cleared data, separation of train/validation/holdout sets, a model card, reproducible benchmark improvement, rollback and explicit resource/budget approval. Model identity does not replace agent identity or evidence.

## 8. Virtual Infrastructure Layer (VIL)

VIL is a separate infrastructure abstraction above the host/runtime boundary, not a claim that WI has a hypervisor or cloud cluster. Its 25 proposed elements are:

1. Host contract.
2. Image contract.
3. Workload contract.
4. Placement contract.
5. ResourceEnvelope.
6. SecretBinding.
7. NetworkPolicy.
8. Snapshot.
9. Health.
10. Drain.
11. Recovery.
12. Local adapter.
13. Deterministic test adapter.
14. Optional Hyper-V adapter.
15. Optional libvirt/Proxmox adapter.
16. Optional cloud adapters.
17. Department isolation.
18. Compartment isolation.
19. CPU/RAM/disk/network/GPU placement.
20. Egress deny-by-default.
21. Environment lifecycle and recovery.
22. Snapshot restore.
23. Secret rotation.
24. Host quarantine.
25. Worker recovery.

VM/cloud adapters are future candidates, not selected dependencies. Host placement or remote compute must never bypass existing identity, mission, ACL, budget, egress, approval or recovery controls.

## 9. Global Data Intelligence — GDI

GDI is a cross-institutional data capability, not a new department and not a set of direct provider calls.

### 9.1 Twenty data domains

1. Financial Markets.
2. Macro and Central Banks.
3. Crypto and Blockchain.
4. DeFi.
5. Energy and Commodities.
6. Trade and Logistics.
7. Companies.
8. Startups and Venture.
9. News and Events.
10. Defensive Cyber Intelligence.
11. Climate and Weather.
12. Geospatial and Satellite.
13. Demography and Society.
14. Work and Skills.
15. Science and Research.
16. Technology and Open Source.
17. Consumer and Digital Demand.
18. Regulation and Compliance.
19. Agriculture and Food.
20. Infrastructure and Connectivity.

### 9.2 Fifteen target architecture layers

1. Source Registry.
2. Dataset Registry.
3. Rights and Entitlements.
4. Connector and Acquisition Gateway.
5. Ingestion Orchestrator.
6. Provenance.
7. Temporal Archive.
8. Normalization.
9. Data Quality Engine.
10. Temporal Integrity.
11. Entity Resolution.
12. Signals.
13. Departmental Data Gateway.
14. Retention and Revocation.
15. Monitoring and Cost Controls.

These are target responsibilities to be implemented by extending/linking current KnowledgeStore, PublicWebResearch, SafeWebFetcher, feed ingestion, ResearchIntelligence, ExternalProviderRegistry, InstitutionalMarketDataCatalog, AQIL and InstitutionalGraph only where a field/caller/rights crosswalk proves the gap. Do not create duplicate registries or merge separate stores without a reviewed migration contract.

### 9.3 Eleven GDI work packages

| Package | Scope |
|---|---|
| GDI-00 | Source/caller/rights reality audit |
| GDI-01 | Canonical contracts, schemas and rights matrix |
| GDI-02 | Registry/Gateway foundation |
| GDI-03 | Official macro/open statistics |
| GDI-04 | Company filings and selected market data |
| GDI-05 | Blockchain and DeFi research |
| GDI-06 | News and events |
| GDI-07 | Weather, climate, geospatial, energy and agriculture |
| GDI-08 | Science, technology, cyber and regulation |
| GDI-09 | Entity resolution, temporal graph and signals |
| GDI-10 | Department gateway, resilience and operations |

**Count correction:** GDI-00 through GDI-10 inclusive is **11** packages, not 10. The existing GDI plan table already enumerates all 11; the prose/count label is corrected here. These packages map to canonical phases 00, 02–04, 12–14, 17–19 and WI 3.0 F2; they do not create an additional roadmap denominator.

### 9.4 GDI hard gates

Public/free/reachable does not mean licensed for retention, commercial use, redistribution or model training. Dataset-level purpose, territory, retention, department, operation and time-window entitlements remain default-deny. Source provenance, point-in-time semantics, quality, expiry, revocation, quotas, cost and backup/restore are mandatory. Current bounded search/feed/fetch/market-data/graph foundations do not prove a global acquisition pipeline. Providers remain disabled until a separate reviewed activation.

## 10. Financial intelligence and quantitative research

The approved planning portfolio retains these 15 capability areas:
1. Financial Intelligence.
2. Market Research.
3. Paper Portfolios.
4. Backtesting.
5. Holdout Evaluation.
6. Risk Engine.
7. Stress Testing.
8. Scenario Analysis.
9. Signal Observatories.
10. Capital Allocation Research (research only, not capital movement).
11. Financial Digital Twin.
12. Forecasting.
13. Out-of-sample validation.
14. Portfolio research.
15. Position analysis and financial reconciliation.

Supporting operations include a Treasury ledger, reserves, receipts and an Owner-only read-only Wallet Watch. These are separately governed records/surfaces, not a live execution system.

Three specialized quantitative programmes remain distinct:
- **Apex Quantitative Intelligence Lab (AQIL):** preregistered experiments, locked holdouts, multiple-testing controls, independent validation and reproducibility.
- **Crypto CFD Signal Observatory:** time-safe data, calibrated walk-forward forecasting and paper-only research journal; no order route.
- **Local Quantitative Research Workbench:** browser-based CSV diagnostics and chronological baselines; no persistence or trade signals unless separately designed and approved.

No item above authorizes live trading, custody, wallet signing, on-chain transactions, transfers or movement of funds. Those remain Owner-reserved and separately gated.

## 11. Venture Foundry and future institutional divisions

The future portfolio contains **10 candidate divisions**. Candidate status is not a constituted department, staffing decision, customer commitment or budget allocation:

1. Whetzy Learning Systems — education product, learning science, product and monetization; separately operated.
2. Financial Intelligence — research, quant, risk and paper-only portfolio analysis.
3. Creative & Cinematic Studio — research, scripts, storyboards, video, voice, editing and localization.
4. Global Growth & Distribution — SEO, acquisition, partnerships, community and retention.
5. Research & Innovation Lab — agent, learning, AI and software research/prototypes.
6. Venture Foundry — discovery, validation and incubation of new products/businesses.
7. Enterprise Operations — finance operations, vendors, compliance coordination, support and continuity.
8. Data & Intelligence — datasets, analytics, forecasting and decision intelligence.
9. Security & Trust — threat intelligence, privacy, authorized testing, resilience and governance.
10. Education & Talent Academy — internal agent curricula, rubrics and verified skills.

### 11.1 Shared institutional operating functions — not extra divisions

These 15 shared functions support candidate divisions but do not increase the division count:

1. Business Studio.
2. Venture Studio.
3. CRM.
4. Customer Success.
5. Product Management.
6. Sales Operations.
7. Partnerships.
8. Marketing.
9. Content Production.
10. Media Distribution.
11. Treasury.
12. Accounting.
13. Budget Management.
14. Resource Allocation.
15. Institutional Reporting.

The incubation lifecycle remains:

`Signal → Thesis → Discovery → Validation → Prototype → Pilot → Business Case → Council Review → Owner Ratification → Bounded Launch → Scale or Sunset`

Each opportunity must include buyer/problem evidence, falsifiable assumptions, alternatives, legal/IP and privacy risks, owner, capped time/cost, a next experiment, kill criteria, independent review and opportunity cost. No agent signs contracts, receives money, commits the Owner or launches a venture.

## 12. Other cross-institutional strategic proposals

Preserve these as capability families and connect them to existing canonical owners:

1. Communities and external applications: observe first; staged, terms-compliant interaction only after review.
2. Creative and media research/production/distribution with rights, privacy and publication approval.
3. Growth, marketing, partnerships, CRM and commercial operations with human-reviewed outreach.
4. Owner Desk as the Founder-facing command and decision surface.
5. Provider Vault for credentials and secrets, using the approved host secret boundary.
6. Universal Connector Catalog with contracts, entitlements, health, quota, revocation and allowlists.
7. Treasury and capital-allocation research; reconciliation and reserve visibility, not delegated money movement.
8. Agent Digital Twin as a rebuildable projection of real evidence/events, not an animation or source of authority.
9. Institutional Graph as a temporal/provenance projection, not a replacement ledger.
10. Decision Journal with pre-outcome predictions, confidence and outcome calibration.
11. Collective Intelligence Fabric with authenticated independent views and preserved dissent.
12. Adversarial Review with conflict/independence controls.
13. Counterfactual Analysis with explicit assumptions and outcome calibration.
14. Continuity Manager for incidents, backup, restore, handover and recovery.
15. Optional integrations and resource expansion under pinned contracts and zero-budget-first review.
16. WI↔Whetzy alignment through narrow, read-only, least-privilege contracts and independent release/credential/data boundaries.

### 12.1 External interfaces and adapters

Candidate interfaces: email, Telegram, Discord, Slack, WhatsApp, SMS, A2A, MCP, OpenTelemetry and model-evaluation tooling. They are adapters, not independent authority planes. Default disabled; each requires identity, allowlisting, payload minimization, signature/replay protection, quota, audit, secret handling and an independent approval path. External inbound content is untrusted. No connector is activated by appearing in this register.

## 13. Crosswalk to the canonical WI roadmap (phases 00–20)

The canonical `docs/ROADMAP.md` phases 00–20 remain the sole top-level institutional roadmap denominator. This register does not renumber or add phases.

| Canonical phase | Expansion alignment |
|---|---|
| 00 | Constitutional controls, provenance, forensic audit, GDI-00, AOS-0, supply chain |
| 01 / 01B | EventLedger, identity, profiles, career, Academy, skill evidence, memory and continuity |
| 02 | Governance, compartments, capabilities, approval, kill switch, secret/network policy |
| 03 | Mission Control, Owner Desk, audit, HQ and institutional reporting |
| 04 | JARVIS, MissionContract, assignment, runtime, scheduler, model/provider policy and recovery |
| 05 | Agent Society, Academy, practical/adversarial qualification, mentoring and succession |
| 06 | Councils, Collective Intelligence, Agent Foundry, leadership and institutional ratification |
| 07 / 08 | Whetzy read-only boundary, product-safe telemetry and bounded improvement proposals |
| 09 | Communities/external applications, observation, terms, allowlists and injection defense |
| 10 | Creative & Media research and production, rights and publication controls |
| 11 | Growth, marketing, CRM, partnerships and external revenue operations |
| 12 | GDI discovery, institutional graph, Decision Journal, Venture Foundry and public financial research |
| 13 / 13A–13C | Digital Twin, AQIL, Crypto CFD Signal Observatory, local Quant Workbench and paper-only research |
| 14 | Provider Vault, connector catalog, source entitlements, egress and revocation |
| 15 | Treasury ledger, accounting, reserves, reconciliation and capital research |
| 16 | Owner-only wallet watch and reward research; no custody/signing by agents |
| 17 | Optional integrations, datasets, models and resource/ROI approval |
| 18 | Any live/irreversible capability: separate legal/security review and explicit FGT action approval |
| 19 | WI↔Whetzy contract alignment and end-to-end isolation/recovery certification |
| 20 | Venture Foundry, opportunity lifecycle, business validation and bounded launches |

Some proposals span several phases. The table is a dependency crosswalk, not a one-to-one assignment or completion claim.

## 14. Dependency-ordered priority and implementation policy

The planning order is approved as follows:

- **P0 — Integrity and contracts:** exact repository/caller inventory; reconcile source-of-truth ownership; identity/permissions; EventLedger; migration/recovery; release/CI/supply chain; rights and data entitlements; security, cost and privacy controls.
- **P1 — Verified institutional core:** dispatch-time and runtime-time competence revalidation; MissionContract completeness; team/reviewer lifecycle; ContextManifest persistence and run/artifact binding; JARVIS status/pause/cancel/recovery; Mission Control truthfulness; independent review.
- **P2 — Measurable institution:** Academy cohorts; performance/calibration and reviewer effectiveness; Agent Digital Twin; Collective Intelligence/Council/Adversarial Review; decision journal and counterfactual evaluation; GDI first lawful end-to-end dataset.
- **P3 — Controlled expansion:** VIL local/deterministic adapter; one bounded shadow cohort; candidate division pilots; creative/growth/community workflows; additional GDI domains; optional external adapters.
- **P4 — Reserved operations:** paid services, external publication/outreach, customer operations, payments, wallets, custody, transfers and live financial execution remain separate explicit approvals. Do not infer this authority from roadmap adoption.

Implement by extending existing canonical owners. A new component is justified only by a documented gap, a reviewed contract, a migration/compatibility plan, security analysis and exact-SHA tests. Use vertical slices and independent work only where shared contracts/dependencies are stable. Do not bulk-activate all agents or divisions.

## 15. Non-duplication rules

- One identity/session authority; one PolicyEngine/approval plane; one canonical principal/grant model.
- One mission/task lifecycle and dispatcher; do not create a second queue or mission database.
- One CoordinationFabric and AgentMailbox responsibility split; no third internal messaging store.
- ContextRegistry owns access/retrieval; ContextManifest records composition but grants no access.
- EventLedger remains append-only audit; DecisionJournal records forecasts/decisions; InstitutionalGraph is rebuildable projection.
- Academy/Career owns competence evidence; XP, rank, title and personality do not establish competence.
- Existing provider/source registries must be crosswalked before a new registry; GDI does not become direct per-department API calls.
- RuntimeHost/WorkerSupervisor/service runner retain lifecycle; an instantiated class or configured provider is not active.
- VIL cannot bypass runtime/policy/network/budget boundaries.
- Whetzy and WI retain separate repositories, databases, deployment, secrets, customer data, product decisions and approvals.

## 16. Acceptance and governance gates

Every work package requires: named owner; canonical source and caller map; typed contracts/schema; data classification and rights; threat/privacy/legal review; resource and cost envelope; migrations/rollback; unit, integration, negative authorization, concurrency/failure/recovery tests; exact-SHA verification; independent assessment; user-visible/browser E2E for UI; operational telemetry; and FGT acceptance where reserved authority applies.

AOS waves, WI 3.0 work packages and canonical phases keep separate acceptance IDs and denominators. If two frameworks describe the same work, use one implementation and cross-reference evidence. Never add progress percentages across overlapping programmes.

**No status is promoted by this planning approval.** At the 2026-11-30 baseline PR #62 is OPEN / DRAFT / unmerged; the exact candidate has unresolved verification and browser E2E gates; no production deployment or runtime activation is claimed. Preserve the release gate and keep RuntimeHost workers, principals, model/data providers, external channels, wallets, payments and live finance disabled unless separately approved.

## 17. Source documents and authority

- `ROADMAP.md` — canonical WI phases 00–20.
- `WI_AOS_WAVE_ROADMAP_2026-11-29.md` — AOS-0–11 wave sequence.
- `WI_AGENT_OPERATING_SYSTEM_MASTER_RECONCILIATION_2026-11-29.md` — 16-capability source reconciliation.
- `WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md` — A–F / 24 work-package programme.
- `WI_GLOBAL_DATA_INTELLIGENCE_MASTER_PLAN_2026-11-29.md` — GDI source, rights and acquisition plan.
- `WI_GLOBAL_CAPABILITY_MATRIX_2026-11-29.json` — evidence-state capability inventory.
- `EXPANSION_PORTFOLIO_AND_FUTURE_DIVISIONS.md` — candidate division scorecard and incubation lifecycle.
- `WI_SINGLE_RELEASE_CONSOLIDATION_2026-11-30.md` — release provenance and exact-SHA gates.

**Decision:** retain the proposals as approved WI planning scope, integrate them through the current 16-capability AOS taxonomy, six WI 3.0 stages/24 work packages and canonical phases 00–20, and execute only after each capability's independent evidence and authorization gates pass.
