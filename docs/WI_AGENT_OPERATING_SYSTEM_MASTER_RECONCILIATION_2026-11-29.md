# WI Agent Operating System — forensic reconciliation and evolution plan

**Date:** 2026-11-29  
**Repository:** Neopram/whetzy-intelligence  
**Canonical release line:** PR #25, integration/wi-single-release-2026-11-28  
**Evolution branch:** feat/wi-aos-evolution-2026-11-29  
**Inspected PR head:** e136d81d79654f60360cc05530e767b271119689  
**Decision owner:** FGT  
**Status:** source reconciliation plus first side-effect-free planning primitives; no runtime activation and no test execution.

## 1. Executive conclusion

WI-AOS should be built as the operating model of the existing WI institution, not as a second agent framework, registry, permission system, scheduler, memory database, model router or Mission Control application.

The repository already has substantial foundations: versioned agent profiles; a 39-profile roster, 22 departments and 46 curricula; a broad skills taxonomy; career/evidence, Academy, mentor and succession services; mission planning and an Owner-approved dispatcher; authenticated AgentRuntime and model routing; compartment-aware encrypted ContextRegistry and AgentMemory; CoordinationFabric and AgentMailbox; contribution/merit/economy foundations; InstitutionalGraph, DecisionJournal and governance dockets; a virtual Headquarters projection; and the WI Collective Intelligence Fabric proposal.

The important gap is not a lack of components. It is the missing evidence-backed integration contract between them.

The highest-value gaps established by this inspection are:

1. Assignment and dispatch are not yet evidence-complete. The current dispatcher checks provisioned principal department, declared principal skill and clearance, then chooses the alphabetically first eligible principal. It does not visibly consult the canonical career/Academy skill evidence, optimize a mission-wide team or bind a genuinely independent reviewer at the dispatch boundary.
2. Runtime context is ACL-checked and correctly labelled untrusted, but it is supplied through explicit context references. A complete, immutable per-task context manifest (identity/configuration generation, model choice, evidence references, tool schema hashes, data ceiling and token budget) is not yet a first-class runtime artifact in the inspected execution path.
3. The proposal's 16 capabilities already exist in fragments with several different maturity states. Without an explicit capability-to-owner crosswalk, a new AOS layer would duplicate existing truth and create synchronization debt.
4. Metrics, calibration, reviewer effectiveness, cost, resource use, policy compliance and actual institutional outcomes need a unified evidence projection. The existing specifications and service fragments are not equivalent to an operational, validated performance system.
5. The skill taxonomy and configuration-generation lifecycle need canonical identifier, freshness and transfer rules. A new model, prompt, tool or context pack should not silently inherit all old competence evidence.
6. Mission decomposition, task dispatch, runtime execution, tool use, collaboration, review, memory promotion and Headquarters presence must be joined by durable trace/correlation identifiers and recoverable state transitions. A UI representation must never create the appearance of an action that did not occur.

The first new code tranche adds a pure, bounded team-proposal planner and a hash-addressed context-manifest builder. It is deliberately not wired into the production dispatcher or runtime: the remaining trust and data-source contracts must be settled first. The current WI execution authorities remain unchanged.

## 2. Baseline and confidence

### 2.1 Repository snapshot

At audit start, GitHub reported PR #25 OPEN / DRAFT / unmerged / mergeable, branch head e136d81d79654f60360cc05530e767b271119689, 3,961 commits ahead of main and zero behind, 586 changed files, 114,839 additions and 1,537 deletions. The repository tree at that commit contained 733 files and the recursive tree response was not truncated.

PR #25 had zero submitted reviews, zero review threads and no PR workflow run associated with the inspected head. The only configured CI workflow inspected is workflow_dispatch-only. No tests were executed in this work session.

These are GitHub metadata and source-tree observations, not proof of test success, security acceptance or production readiness. Re-fetch the live PR head before every subsequent code tranche.

### 2.2 Agent-universe counts

The current dossier records:
- 39 registered agent profiles;
- 22 canonical departments;
- 46 Academy curricula and 39 agent-specific learning-path records;
- zero runtime principals;
- zero Headquarters presence assignments;
- zero enabled/available model candidates.

The roster, curriculum and department counts are repository-configured inventory facts. The records themselves describe candidates and declared roles, not operational agents, verified competence, active staffing, live model calls or actual presence. All runtime principal and presence manifests remain empty.

### 2.3 Evidence vocabulary

This document uses the following distinctions:

- **EXISTS:** a source/config/schema/document artifact is present.
- **IMPLEMENTED:** code implements a bounded portion of the capability.
- **INTEGRATED:** a real caller invokes that capability through the canonical path.
- **TEST_AUTHORED:** regression source exists.
- **TEST_EXECUTED / TEST_PASSED:** actual execution evidence exists for the exact revision.
- **OPERATIONAL:** a real host/service is running with attributable activity.
- **PRODUCTION_VERIFIED:** exact deployed revision and production checks are evidenced.

The AOS review is source inspection and implementation planning. It does not promote any feature to TEST_EXECUTED, TEST_PASSED, OPERATIONAL or PRODUCTION_VERIFIED.

## 3. Reconciliation of all 16 proposed capabilities

| # | Proposed capability | Existing WI assets inspected | Assessment at inspected head | Remaining evolution |
|---|---|---|---|---|
| 1 | Identity & Personality | config/agents.json; agent_profile.schema.json; src/wi/profiles.py; Agent Directory and psychology specification | IMPLEMENTED in versioned descriptive profiles; runtime population remains dormant | Reconcile JSON roster and ProfileStore as seed/read model; add complete lineage to mission/runtime generation; keep declared style separate from observations |
| 2 | Skill Intelligence & Graph | config/skill_taxonomy.json; competency_audit.py; skill_candidates.py; career.py; Academy; InstitutionalGraph | PARTIAL | Normalize canonical skill IDs and duplicated taxonomy concepts; define prerequisites/relations; bind verified evidence to assignment; make graph a projection, not a second authority |
| 3 | Intelligent Assignment | orchestration.py build_plan/select_specialist; MissionPlanDispatcher; AgentPrincipal; Career/Academy | PARTIAL / P0 GAP | Replace first-alphabetical selection with evidence-aware candidate evaluation, capacity and policy-aware whole-team proposal; revalidate evidence and policy at exact dispatch |
| 4 | Dynamic Teams | missions.py; orchestration.py; MissionPlanDispatcher; scheduler; CoordinationFabric | PARTIAL | Add bounded mission-team proposal, roles, reviewer independence, workload, replacement and closeout projections; do not make a new task queue |
| 5 | Context Composer | ContextRegistry; AgentMemoryIndex; Runtime.execute_one; MissionPlanDispatcher task payload | PARTIAL / P0 GAP | Create reproducible per-task ContextManifest; evidence relevance/ranking, freshness, data ceilings, source trust, token budget, tool schema hashes and tamper detection; runtime must re-check ACLs |
| 6 | Agent Memory Architecture | ContextRegistry; AgentMemoryIndex; LearningMemory; reflections; Historical Memory doctrine | PARTIAL | Map identity, episodic, semantic, procedural, working and institutional memory to existing owners; preserve encrypted content store, provenance, ACL, retention, review and correction |
| 7 | Academy & Career | AcademyService; curriculum manifest; learning paths; CareerService; mentoring | IMPLEMENTED foundations; runtime cohort unqualified | Improve skills-to-curriculum links and evidence transfer; certification and career remain separate from permission grants |
| 8 | Agent Foundry | SkillCandidateRegistry; EvolutionEvaluator; Agent Academy; expandable org spec | PARTIAL | Use proposal → duplication check → charter → curriculum/evaluation → sandbox → independent review → Owner ratification; no auto-principal provisioning |
| 9 | Communication & Collaboration | CoordinationFabric; AgentMailbox; mailbox worker | IMPLEMENTED foundations; integration maturity unverified | Define message envelopes, correlation, acknowledgement, idempotency, task binding, conflict escalation and ACL-safe payload references |
| 10 | Performance Intelligence | Agent metrics/evaluation specification; EvolutionEvaluator; contribution projection; DecisionJournal; runtime telemetry | PARTIAL | Unified versioned metric vector with denominators, confidence, task difficulty, evaluator agreement, outcome horizon, cost, reviewer defect detection and Goodhart controls |
| 11 | Governance & Security | Owner/SessionAuthority; PolicyEngine; clearance; ResourceBudgetLedger; EventLedger; governance dockets; kill switches | IMPLEMENTED core controls; end-to-end gates open | Preserve separation of identity, skill, clearance, action risk, autonomy tier, budget and approval; add negative end-to-end tests across new AOS paths |
| 12 | Agent Economy & Recognition | agent_economy.py; agent_contribution_projection.py; merit/reward simulator | PARTIAL | Keep virtual and evidence-based; reputation/XPs must never grant competence, appointment, clearance or permission; avoid financial/token coupling |
| 13 | Councils & Collective Intelligence | InstitutionalGovernanceEngine; DecisionJournal; InstitutionalGraph; WI-CIF; evidence envelope | PARTIAL / CIF-1 foundations | Runtime-bind real opinions to sessions; model correlation and conflicts; retain dissent; require separate policy and Owner decisions |
| 14 | Succession & Continuity | SuccessionRegistry; CareerService; continuity.py; runtime revocation and key-rotation reconciliation | IMPLEMENTED foundations; caller/recovery review remains | Add mission handover and dependency concentration projections; keep appointment ratification separate from permission changes |
| 15 | Runtime & Model Intelligence | AgentRuntime; RuntimeHost; ModelGateway; UniversalModelOrchestrator; provider adapters/readiness | IMPLEMENTED foundations; dormant by configuration | Keep provider adapters replaceable; add generation-bound eval evidence, context manifest link, safe routing and cost/quota proof; no fallback to paid models |
| 16 | Agent Digital Twin | digital_twin.py; presence.py; headquarters projection; institutional graph | PARTIAL | digital_twin.py currently provides deterministic scenario calculations, not a full agent twin; add read-only projection of real profile, mission, skills, runtime, telemetry and career state |

### 3.1 Identity and declared personality are not competence

ProfileStore stores immutable profile versions and distinguishes declared style from observed dimensions. Its metadata guard rejects permissions, clearance, tools, capabilities, authority, budget, autonomy and runtime-state fields. The roster's specialties and personality descriptions are seeds. They do not prove ability, emotional states, availability or authorization.

AOS should extend the profile's versioned descriptive history rather than introducing a second Agent Registry.

### 3.2 Skill graph and evidence

The taxonomy defines multiple domains and L0–L5 levels; it also explicitly says self-certification is false and rank does not grant permissions. Competency audit output is an assessment plan, not measured skill. Career events support evidence-linked verification with rubric, benchmark, assessor, runtime version, sample size and evidence reference. Academy supports course enrollment, assessment, certification, mentorship and promotion proposals.

The missing contract is the authoritative join across:
- canonical skill identifier and taxonomy version;
- evidence record and underlying artifact/result;
- rubric and benchmark version;
- assessor authority and independence;
- sample size, uncertainty, time validity and expiry;
- agent runtime/configuration generation;
- explicit transfer evidence for a new generation.

RuntimeHost currently consumes the canonical skill_assessments table when constructing principals. The assignment layer must reuse that projection and the Career status trail, then revalidate freshness at dispatch. It must not infer verification from a profile label or from AgentPrincipal.skills alone.

An important existing protection must be preserved: RuntimeHost validates each enabled principal's declared skills against the latest skill_assessments projection at host construction. It requires score >= 0.8, sample_size >= 3, evaluator_id different from learner_id and an exact runtime_version match. Academy also records the assessment and skill-assessment projection in one transaction, and certificate issuance writes career.skill.verified in the same transaction. This is a genuine activation-time evidence gate.

The remaining gap is at dispatch time. MissionPlanDispatcher receives the principal snapshot built by RuntimeHost and, inside the Owner-authorized dispatch transaction, currently checks the snapshot's department/skill plus clearance/compartment/risk/data class. It does not visibly re-read the latest skill_assessments or career evidence state in that transaction, and it chooses the alphabetically first eligible principal. Therefore host-startup qualification is not equivalent to dispatch-time freshness/revocation revalidation or team optimization. AOS should reuse the existing skill_assessments/Career evidence, not invent a second evidence registry, and bind its live revalidation to the exact dispatch transaction.

### 3.3 Mission Intelligence and Assignment

build_plan validates a bounded task DAG, required_skill, data class, risk R0–R4, dependencies and acceptance criteria. MissionPlanDispatcher stores the proposal and digest, requires exact Owner approval, rechecks department/compartment policy and atomically creates tasks with ledger events.

However, the inspected dispatch path currently sorts otherwise eligible principals by agent_id and selects the first. It does not optimize the complete team or reviewer set, balance team workload, or visibly bind career evidence at dispatch. Therefore:
- task decomposition exists in a bounded structured form;
- mission contract coverage is partial;
- individual policy eligibility exists;
- dynamic team optimization and verified evidence binding remain missing;
- team approval is not team authorization.

The new pure planner proposes a team only. It never writes mission state or replaces MissionPlanDispatcher.

### 3.4 Context Composer

Runtime.execute_one requires an explicitly supplied list of context_refs. It retrieves each reference through ContextRegistry for the active agent, department and compartment, applies freshness/ACL/data-class gates, logs reads and labels the returned material UNTRUSTED_EVIDENCE. The runtime currently passes a PUBLIC maximum to this retrieval path. This is a safe limitation and must not be relaxed just to provide richer context.

The gap is the reproducible composition record, not a need to bypass ContextRegistry. A future Composer should:
1. receive a trusted mission/task and authenticated principal;
2. retrieve candidates only through authorized service methods;
3. apply relevance, provenance, freshness and data-class ceilings;
4. select the minimum sufficient set under a token budget;
5. classify instructions separately from untrusted evidence;
6. create a hash-bound manifest containing identity/configuration/model generation and reference/tool hashes;
7. pass references to Runtime, which rechecks ACL and policy immediately before use;
8. record a trace/event that ties the manifest to the runtime run and output artifact.

The manifest is evidence of what was composed, not a permission token. Retrieved content cannot modify system instructions, tool grants, clearance or routing.

### 3.5 Memory

The proposed five memory categories are useful as a taxonomy, but should not become five duplicate stores. Current AgentMemoryIndex types include EPISODIC, SEMANTIC, PROCEDURAL and WORKING; Identity remains in ProfileStore; institutional decisions and governance remain in EventLedger, DecisionJournal, InstitutionalGraph and ContextRegistry. These owners should be mapped explicitly. Every memory remains scoped, source-linked, versioned and revocable/expirable. Unreviewed generated text must not become verified institutional knowledge by default.

### 3.6 Foundry, collaboration, performance and governance

SkillCandidateRegistry is deliberately proposal-only. EvolutionEvaluator can assess candidates; it does not install code or grant authority. Agent Foundry should orchestrate these existing services and route proposals through duplicate detection, threat model, license review, sandbox evaluation, independent audit and FGT decision.

CoordinationFabric and AgentMailbox provide communication foundations. Extend their correlation and delivery contracts rather than introducing a second broker.

Metrics specifications already reject single vanity scores. AOS should retain vectors with sample size, confidence, task difficulty, model/runtime generation, evaluator independence, cost and uncertainty. Reviewer effectiveness requires measuring how often independent review identifies material defects, not merely whether reviewers return PASS.

Governance is a control plane, not one of the model's tools. A0–A5 autonomy tiers from the proposal are a separate policy vocabulary from existing C0–C5 clearance and R0–R5 action risk. Do not merge them into one number. Any autonomy tier remains a policy label; action grants are exact-scope deterministic decisions. The LLM can only escalate risk.

### 3.7 Digital Twin and Headquarters

The existing corporate digital twin calculators model deterministic business scenarios. They should not be relabelled as a live agent digital twin. A complete agent digital twin is a rebuildable, read-only projection joining ProfileStore, principal/session state, Academy/Career evidence, mission/task assignments, runtime runs, memory references, resource telemetry, decisions and HQ presence. The source of truth remains each canonical owner. UI presence must derive from authenticated runtime heartbeat with expiry; no profile or animated character should imply the agent is online.

## 4. New side-effect-free implementation in this tranche

Added:
- src/wi/agent_operating_system.py
- tests/test_agent_operating_system.py

The module contains two pure planning contracts.

### 4.1 build_team_proposal

- Uses trusted, caller-supplied task-scoped eligibility projections rather than trying to authenticate a candidate itself.
- Requires a current skill evidence record with VERIFIED state, evidence reference, rubric and benchmark versions, sample size, confidence lower bound, validity window and direct or explicitly validated configuration-generation transfer.
- Requires department, compartment, data class and risk compatibility plus runtime availability and remaining task capacity.
- Processes the most constrained tasks first and uses a deterministic bounded heuristic to balance evidence quality, available capacity and correlated-team membership.
- Selects reviewers separately. A reviewer must not be the author, must have a distinct independence group and must have its own current evidence/capacity.
- Returns NO_ELIGIBLE_AGENT, PARTIAL_COVERAGE or PROPOSED_TEAM. It cannot emit AUTHORIZED_TEAM.
- Outputs an assignment digest and explicitly states authorization_effect=NONE.

This is a deterministic heuristic, not a globally optimal combinatorial team solver. Candidate evidence, policy eligibility and independence groups must be supplied by trusted projections. It does not dispatch tasks or replace the Owner approval path.

### 4.2 Context selection and manifest

The module provides select_context_references(), build_context_manifest() and verify_context_manifest().

- The selector accepts candidate metadata, not content. It applies caller-supplied ACL/freshness gates, maximum data class, relevance threshold, unique IDs, token estimates and a strict total context budget.
- It records exclusions for denied, stale, over-classified, low-relevance, over-budget and reference-limit items.
- The manifest binds mission/task/agent identity, identity version, configuration generation, Composer version, model configuration, reference hashes/trust states, tool schema/description hashes, policy constraints, data ceiling, token budget and timestamp.
- Secret-bearing model configuration fields, duplicate references/tools, invalid hashes, unknown trust labels and data-class escalation are rejected.
- The digest is deterministic; verify_context_manifest detects mutation.
- Both selector and manifest explicitly carry authorization_effect=NONE.

The selector is only a deterministic selection helper over a trusted, already-filtered candidate set. It is not an ACL authority. None of these methods fetches/decrypts references, allocates tools, authenticates the caller or grants permission. Runtime must re-check ContextRegistry, PolicyEngine, tool allowlists and budgets at use time.

### 4.3 Test source

The new regression file contains 12 test methods covering:
- successful specialist plus independent reviewer proposal;
- no candidate without VERIFIED evidence;
- direct and transfer-validated configuration-generation evidence;
- higher sample threshold for high-risk tasks;
- partial status when an independent reviewer cannot be found;
- missing or mismatched author independence group;
- aggregate capacity across multiple tasks;
- evidence expiry;
- ACL/freshness/data-class/token-budget context selection;
- deterministic manifest hash and tamper detection;
- secret rejection, including provider-prefixed key names;
- data-class escalation rejection.

These tests are **AUTHORED / NOT EXECUTED** in this work session. No acceptance or wave status is promoted.

## 5. Contracts: reconcile, do not duplicate

| Proposed contract | Canonical WI owner / evolution |
|---|---|
| MissionContract | Extend MissionStore and existing build_plan/MissionPlan fields; do not create a second mission authority |
| AssignmentPlan | Side-effect-free AOS team proposal and digest; Owner-authorized MissionPlanDispatcher remains dispatch authority |
| ContextManifest | New hash-addressed execution artifact; ContextRegistry remains encrypted content owner, AgentMemoryIndex remains metadata index, Runtime rechecks ACLs |
| AgentEvidenceRecord | Extend the existing Career/Academy evidence and artifact lineage contract; do not create a separate certification authority |

Any contract persisted as part of a state transition must use the same canonical SQLite transaction and EventLedger event as the owning state, or an explicitly designed durable outbox/inbox protocol. No long-lived database transaction may span a remote model or provider call.

## 6. Additional requirements missing or under-specified in the proposal

Before claiming the target operating system is complete, the following must be covered:

1. **Canonical IDs and schema evolution:** immutable IDs, versioned schema, alias/deprecation map and collision tests across all registries.
2. **Evidence lineage:** artifact hash, mission/task/runtime run, model/provider, prompt/configuration digest, rubric, benchmark, assessor and time validity must be resolvable.
3. **Configuration-generation policy:** identify exactly which changes create a new generation; define transfer evaluations instead of invalidating or blindly reusing all competence records.
4. **Task idempotency and recovery:** duplicate delivery, retry budget, stale leases, hard process termination, cancellation, ambiguous tool results and manual reconciliation.
5. **Team correlated failure:** model family, provider, prompt, shared source, same context pack and reviewer conflicts must influence independence claims.
6. **Statistical calibration:** avoid treating small-sample confidence as proof; choose conservative lower bounds and explicit abstention; account for task difficulty and selection bias.
7. **Context tokenization and cache safety:** actual model tokenizer or conservative estimator, max input/output budgets, cache key includes all material configuration and ACL scope; no cross-compartment cache reuse.
8. **Prompt injection and evidence trust:** separate trusted instruction plane from untrusted retrieved evidence; preserve source hashes, encoding, transformations and extraction versions.
9. **Human review and appeal:** preserve dissent, conflict disclosures, correction/appeal and evidence supersession; do not silently rewrite an agent's history.
10. **Cost and resource accounting:** CPU/RAM/GPU/network/disk, quotas, model tokens, cache, storage retention, retries and per-mission limits. EUR 0 remains the default; no paid fallback.
11. **Model/provider governance:** current terms, data processing/retention, jurisdiction, quota, availability, benchmark, outage and privacy class must all be checked.
12. **Data protection and IP:** compartment, personal data minimization, copyright/licensing, third-party model terms, deletion/retention and derived-artifact rights.
13. **Supply-chain security:** pinned dependencies, hashes, SBOM, build provenance, secrets-free install, vulnerability triage and reviewed exceptions.
14. **Observability and audit:** one correlation chain across mission, task, team proposal, context manifest, runtime run, provider, tool, artifact, review, decision and outcome.
15. **UI truth and accessibility:** all presence/status from real event projections; stale data labelled; accessible keyboard/2D alternative; no synthetic progress.
16. **Resilience and continuity:** agent/model provider loss, evaluator loss, team replacement, backup/restore, registry rebuild and operation uncertainty.
17. **Governance separation:** skills, personality, XP, career level, department, clearance, action risk, budget and exact permission grant stay distinct.
18. **External protocol threat model:** A2A/MCP peers, endpoints, tool schemas, OAuth scopes, token leakage, egress, replay, SSRF, prompt injection and revocation.
19. **Resource fairness:** avoid assignment starvation, hidden concentration, unfair workload and overloading the one best candidate; support abstention when no feasible team exists.
20. **Institutional learning quality:** learn only from accepted/attributable outcomes with negative results, reviewer detection quality and reproducible evaluation.

## 7. Recommended architecture boundary

WI-AOS is an orchestration and projection layer over the existing kernel:

- Founder Authority Plane: Owner identity, ratification, reserved actions and kill switch.
- Institutional Registry Plane: existing profiles, departments, skill taxonomy, career and Academy.
- Mission Planning Plane: existing MissionStore, build_plan and new team-proposal contract.
- Evidence & Context Plane: Career/Academy, ContextRegistry, AgentMemory, ArtifactVault and new ContextManifest.
- Execution Plane: existing MissionPlanDispatcher, scheduler, AgentRuntime, PolicyEngine, ResourceBudgetLedger and adapters.
- Collaboration Plane: CoordinationFabric, AgentMailbox and bounded reviewer workflows.
- Institutional Intelligence Plane: EventLedger, DecisionJournal, InstitutionalGraph, metrics and succession projections.
- Experience Plane: current Mission Control and Headquarters, read-only projection of persisted state.

Each plane has one canonical source of truth. The AOS may compose proposals and read models; it must not become a second source of identity, approval, money, task state or permissions.

## 8. Required integration gates

### AOS-0 — Baseline and ownership map
Complete path-to-owner/caller/test crosswalk and parse all config/registry schemas. Exit only when ambiguous or duplicate authority paths are listed.

### AOS-1 — Contract alignment
Map MissionContract, AssignmentPlan, ContextManifest and AgentEvidenceRecord to canonical services. Record field ownership and migration decisions. No parallel tables until an ADR proves a missing owner.

### AOS-2 — Evidence-to-principal reconciliation
Prove what AgentPrincipal.skills means, where it is derived, who can alter it and how it relates to Career/Academy verified evidence. Add negative tests for stale, wrong-agent, wrong-department, wrong-generation, expired and revoked evidence.

### AOS-3 — Dynamic team formation
Use build_team_proposal as a proposal builder only. Add property/fault tests, large candidate sets and fairness/regression checks. The dispatcher must re-check every candidate and reviewer against live policy and evidence at the exact dispatch transaction.

### AOS-4 — Context Composer
Select references through ContextRegistry authorized APIs; produce and persist ContextManifest; verify hash and generation immediately before model call; re-check ACL after revocation races; prevent cross-agent and cross-compartment cache reuse.

### AOS-5 — Runtime and model integration
Bind manifest hash to runtime_runs, model/provider generation, prompt digest, tool-call events and output artifact. Preserve public-only defaults, zero-cost gates, no paid fallback and cancellation/reconciliation semantics.

### AOS-6 — Collaboration and independent review
Bind messages and review tasks to mission/task/manifest/artifact; prove independence; preserve disagreements and reviewer effectiveness.

### AOS-7 — Academy, Foundry, career and succession
Link each skill to curriculum/rubric/benchmark/evidence; support explicit transfer validation; no automatic authority or principal creation.

### AOS-8 — Institutional intelligence
Connect outcomes to DecisionJournal and InstitutionalGraph as provenance-bearing projections. Build metrics and organizational continuity read models from canonical events.

### AOS-9 — Mission Control and Headquarters
Render actual mission/team/context/review/agent lifecycle records. No mock presence. Add browser E2E and stale heartbeat behaviour.

### AOS-10 — Controlled shadow pilot
Only after exact-SHA tests, independent review, private durable host, secret controls, rollback and FGT approval. Start with one internal, bounded, reversible mission. No Whetzy writes or live financial activity.

## 9. Non-destructive implementation rules

- Preserve PR #25 and the existing branch history. This tranche is developed on a child feature branch for review and later integration into the canonical PR.
- Do not change runtime_principals.json or headquarters_presence_assignments.json from empty.
- Do not enable provider catalogs, credentials, workers, schedulers, external ingestion, wallets, live trading, spending or outreach.
- Do not change C0–C5, R0–R5, Owner authority or current PUBLIC context ceiling to accommodate the new planner.
- Do not register AOS planning methods as model-facing tools until their input provenance and policy boundary are reviewed.
- Do not create a separate task queue, skill database, memory store, agent registry or permission engine.
- Add a new database table only after owner/contract review, explicit migration, rollback, tests and EventLedger semantics.
- Do not claim test execution, active agents, GPU connectivity or production operation from source presence.

## 10. Decision

Adopt WI-AOS as an evolutionary architecture overlay. The first implementation tranche is limited to deterministic proposal planning and context manifest integrity. The next P0 is the evidence-to-assignment boundary and exact Runtime integration, followed by full caller and route reconciliation. The broader roadmap remains gated by exact-SHA verification, independent review and a private, persistent runtime topology.

The institution's objective is not maximum headcount or autonomous self-expansion. It is a measurable increase in verified mission coverage, result quality, reliability, continuity and resource efficiency under Founder-controlled authority.

 
## 12. WI 3.0 source reconciliation — executive, messaging, Academy and runtime (2026-11-29)

This section supersedes only outdated status sentences in earlier snapshots; it does not erase historical observations or promote any acceptance control.

### 12.1 Corrected dispatch and qualification baseline

- The AOS evolution branch now integrates Career/Academy skill evidence into MissionPlanDispatcher. Owner approval, mission digest, policy checks and task creation remain in one SQLite transaction.
- Dispatch filters principals by department, declared skill, clearance, compartment, risk and data class, then reads the canonical latest skill assessment from KnowledgeRegistry using the exact same transaction/database. Evidence must be independently assessed, have score at least 0.80, sample size at least 3, non-empty rubric/evidence reference and exact runtime-version match.
- Candidate ordering now uses active task load, then evidence score/sample size and stable ID. The earlier statement that the dispatcher still chooses the alphabetically first eligible principal is obsolete for this evolution branch.
- The reviewer/team logic in agent_operating_system.py is still a proposal primitive. It is not yet a full reviewer lifecycle connected to TaskScheduler's independent review authorities.
- The AgentRuntime path still checks declared skill membership and clearance, but at this snapshot it does not revalidate the canonical Academy evidence immediately before provider invocation. A skill can become stale after dispatch. Runtime-time evidence revalidation is P0.
- KnowledgeRegistry.latest_assessment_in_transaction currently scans career.skill.staled events with a fixed 1,000-row cap. This can miss a relevant older stale event when newer unrelated events fill the window. Remove the cap with a streaming query or a proven indexed projection; fail closed on malformed relevant evidence.

### 12.2 JARVIS and communication source reality

- ExecutiveAuthority fixes JARVIS as a principal under constitutional Owner FGT and records mandate checks; the read-only authority route is not an execution or delegation-administration route.
- Mission Control exposes Owner-authenticated Founder Direct Line inbox, thread, send and acknowledge operations. The process route handles one explicitly selected Owner message through an attached host and returns an agent-authored reply. This is not an always-on autonomous chief-of-staff loop.
- CoordinationFabric, AgentMailbox and mailbox worker/supervisor exist as distinct internal layers. They must not be collapsed into a duplicate chat store or mistaken for external email/Telegram transport.
- The mailbox worker/supervisor is explicitly dormant until a ready host and a trusted service runner start it.
- A complete natural-language-to-MissionContract/AssignmentPlan/dispatch/progress synthesis path is not yet established. See WI_JARVIS_EXECUTIVE_OPERATING_CONTRACT_2026-11-29.md.

### 12.3 Academy and runtime activation

- AcademyService already supports versioned curriculum, authenticated enrollment, independent artifact-backed assessment, certification lifecycle and career evidence. The curriculum manifest and profile learning paths are not proof of completed training.
- Existing learning-path records remain candidate/proposal states; runtime_principals.json remains empty at the planning snapshot. No production workforce, model connectivity or worker activation is claimed.
- WorkerSupervisor, mailbox processing, RuntimeOperationsSupervisor and RuntimeServiceRunner are lifecycle mechanisms. Construction/provisioning does not equal process start. start_workers remains an explicit service-runner opt-in.

### 12.4 Virtual infrastructure reality

- RuntimeServiceRunner and systemd/Windows service adapters govern service processes; they are not VM provisioning or cluster management.
- No complete VM image manager, hypervisor adapter, multi-host placement, guest identity, VM-level network isolation, snapshot/recovery controller or host quarantine manager was identified in the inspected source tree.
- The Virtual Infrastructure Layer is a new bounded integration layer with provider-neutral contracts and a fake adapter first. It must not replace RuntimeHost or become a source of authority. See WI_VIRTUAL_INFRASTRUCTURE_LAYER_ARCHITECTURE_2026-11-29.md.

### 12.5 Updated P0 closure list

1. Remove the skill-stale event scan cap and add a >1,000-unrelated-events regression.
2. Persist exact dispatch evidence identity in durable task payload/event provenance.
3. Revalidate qualification in AgentRuntime just before every provider invocation; block and reconcile stale tasks without contacting a provider.
4. Add exact tests for revocation/staleness after dispatch, runtime-generation mismatch, malformed event, missing KnowledgeRegistry and budget/session rollback.
5. Connect independent reviewer proposals to the canonical review authority/scheduler lifecycle.
6. Persist/verify ContextManifest in runtime_runs and artifact provenance; manifest construction alone is not runtime binding.
7. Refresh exact-SHA suite, migration, crash, concurrency, backup/restore and security evidence; authored tests are not executed tests.

The full strategy and stage gates are maintained in WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md.

 
## 13. P0 skill-evidence integrity tranche — implemented in source (2026-11-29)

The first priority tranche in the WI 3.0 plan is now implemented on feat/wi-aos-evolution-2026-11-29:

- KnowledgeRegistry now streams all Career stale events for the learner, without the prior LIMIT 1000. Malformed stale-event JSON or a non-object payload fails closed.
- MissionPlanDispatcher persists the exact assessment ID, score, sample size, evidence reference, rubric version and runtime version in the task_queue payload. The task.queued ledger event carries matching fields.
- RuntimeHost injects its canonical KnowledgeRegistry into AgentRuntime. AgentRuntime rejects a missing registry or a registry backed by another resolved database.
- AgentRuntime validates the current independent Academy evidence once after task claim/authorization preflight and again after model selection and budget/quota reservation, immediately before the model adapter is invoked. Both validations verify the runtime session on the same SQLite transaction connection as the evidence read.
- The final-boundary validation appends runtime.skill_evidence.validated; generated artifact metadata records the exact assessment identity, rubric, evidence reference, score, sample size and runtime generation.
- A stale/changed/incomplete/mismatched qualification is mapped to qualification_stale. TaskScheduler does not recognize this as retryable or terminal, so it blocks the task in BLOCKED_RECONCILIATION. No provider invocation occurs. Any failed final preflight releases the model/compute budget reservation and removes the local provider request increment.

Regression tests AUTHORED / NOT EXECUTED:
- more than 1,000 unrelated stale events after a relevant invalidation;
- stale evidence after dispatch blocks before model selection;
- stale evidence injected after model selection is caught at the final provider boundary;
- no provider request is made and final-boundary reservations are released;
- successful artifact includes qualification identity and a validation audit event;
- dispatcher task payload and task.queued event contain the same evidence snapshot.

### Remaining limitations after this tranche

- The final check establishes the evidence-validity instant immediately before provider invocation. An invalidation that occurs after this boundary while the provider request is already in flight is an in-flight revocation problem; provider cancellation and post-call reconciliation remain separate controls.
- Reviewer proposal generation is not yet wired to TaskScheduler's existing independent reviewer authority.
- ContextManifest is not yet persisted in the runtime run record/artifact and ACLs still need fresh pre-provider/tool enforcement.
- Legacy/manual queue writers without a pinned dispatch snapshot are permitted only when a current exact-runtime independent assessment exists; tasks created by MissionPlanDispatcher require the pinned fields to match.
- No exact-SHA tests, CI run, provider invocation, runtime startup, worker activation or independent review is claimed.

The P0 code changes do not close AOS-2/AOS-4/AOS-7 acceptance gates. They make the qualification invariant stronger; test execution, review and end-to-end integration are still required.

 
## 14. Runtime context provenance and reviewer qualification — 2026-11-29

### 14.1 ContextManifest is now bound to the task result path

The first runtime binding tranche now:
- re-retrieves the exact task context references immediately before provider invocation under current ContextRegistry ACL, department, compartment, data-class, expiry and freshness rules;
- computes a per-reference effective ACL fingerprint covering record state, allowed agents, compartment policy, data class ceiling, expiry and request freshness scope;
- compares the second retrieval with the metadata used to construct the prompt (source ref/hash, content hash, ACL hash, class and publication version);
- fails closed to BLOCKED_RECONCILIATION if a reference disappears, is revoked, expires, fails integrity, changes source/content/policy or exceeds freshness;
- stores a hash-addressed ContextManifest in ArtifactVault metadata, with content SHA, source SHA, ACL-policy SHA, data class, trust state, model/config generation, policy constraints, token budget and exact task/principal identity;
- records the manifest hash and skill assessment ID in runtime.result.persisted ledger metadata while the artifact itself retains the full hash-only manifest;
- does not copy retrieved content or credentials into the manifest or append raw confidential context to audit events.

The manifest's authorization_effect is NONE. It is an integrity/provenance record, never an authorization token. Retrieved records remain UNTRUSTED_EVIDENCE. The provider interface currently has no tool-schema invocation in this task path, so the manifest records an empty tool list rather than claiming tool schemas were passed to the model.

Context reads use an explicit default freshness ceiling of 365 days if a task does not carry a narrower limit. Explicit windows are bounded to 1–3650 days. Token estimation is conservative byte-length/4 approximation over composed context text; it is not a provider-tokenizer guarantee.

### 14.2 Independent review now shares the canonical skill evidence gate

TaskScheduler already required an authenticated reviewer session, department membership, identity distinct from the author, an audit/independent-review declared skill and an assessment meeting score/sample/runtime-version thresholds. The prior SQL-only reviewer read did not consume Career invalidation events.

The evolution branch now injects the same KnowledgeRegistry into TaskScheduler from AgentRuntime and resolves reviewer qualification through latest_assessment_in_transaction inside the active review transaction. The review ledger event now carries assessment ID, rubric, evidence reference, evaluator, score, sample size and runtime version. Missing, stale, malformed, self-assessed or runtime-mismatched review evidence fails closed before task_submissions/task_queue acceptance is committed.

A regression test stales reviewer audit evidence and confirms acceptance remains PENDING/AWAITING_REVIEW. The dynamic independent-review path is therefore evidence-aware; advance assignment/reservation of a specific named reviewer, reviewer load, conflict groups, and a proposal-to-scheduler reviewer lifecycle remain open.

### 14.3 Tests and activation

New tests are AUTHORED / NOT EXECUTED:
- context retrieval emits ACL policy hashes in results and context.retrieved events;
- ContextManifest includes source and ACL digests and verifies deterministically;
- runtime artifact and runtime.result.persisted event carry the manifest hash;
- context revocation injected after prompt composition suppresses provider execution and releases budget/quota;
- stale reviewer evidence blocks independent acceptance without changing the pending submission.

The implementation has not been run on this branch in a local test environment. No suite, CI, provider, worker, VM, external channel, deployment or security certification is claimed.

 
### Reviewer skill selection refinement

When a reviewer holds both audit and independent-review declared skills, the Scheduler now evaluates each candidate skill against current KnowledgeRegistry evidence and chooses a currently qualified one. A stale audit credential no longer blocks an otherwise qualified independent-review credential; if none is current, review still fails closed. Regression coverage is authored for this fallback.

 
## 15. JARVIS MissionContract API — 2026-11-29

The deterministic builder has been composed into an authenticated preview API:
- `JarvisMissionContractService` binds a structured proposal to an existing Founder Direct Line message ID.
- Owner FGT is verified by Mission Control and again by CoordinationFabric; source author must be FGT.
- The service reads the stored coordination payload, recomputes its canonical SHA-256 and compares the persisted payload digest to detect body/metadata tampering.
- The source hash is injected by the service; callers cannot supply or override it.
- ExecutiveAuthority records only the permitted `DRAFT_PLAN / PREPARE` action with request/contract digests.
- The response is non-persisting and non-dispatching: `mission_persisted=false`, `dispatch_permitted=false`.

New files: `src/wi/jarvis_mission_contracts.py`, `tests/test_jarvis_mission_contracts.py`. Mission Control route: `POST /api/owner/jarvis/mission-contract/propose`.

The API described here is the non-persisting MissionContract preview endpoint and accepts structured fields only. Separately, PR #27 now composes the source-verified contract into the canonical MissionPlanDispatcher through `POST /api/owner/jarvis/mission-plan/propose`; READY plans persist in AWAITING_APPROVAL, and a distinct exact-digest FGT Owner dispatch action is required to queue tasks. Natural-language interpretation, assumption extraction, multi-objective team selection and progress supervision remain future work. Tests AUTHORED / NOT EXECUTED.

 
### MissionContract source hardening — 2026-11-29
The Founder Direct Line preview service now requires sender FGT, recipient JARVIS, mandatory stored digest, exactly one `coordination.message_sent` record with matching actor/domain/correlation and matching duplicate metadata (recipient, message type, priority, subject, evidence count and payload digest). It validates the full EventLedger chain in the same SQLite read snapshot as the source-message row. Missing or divergent source evidence is rejected. The pure builder marks source provenance `UNVERIFIED_BY_PURE_BUILDER`; only the authenticated service can mark it verified. The EventLedger is tamper-evident and carries actor attribution, not a cryptographic signature of actor identity.


## 15. WI OS architecture and current status — 2026-11-29

WI OS is adopted as a long-term additive architecture constitution, not a replacement of WI 2.0/3.0 or AOS roadmaps. It defines 40 capability families across eight planes and WI-OS-00–12 programmes. The target is a governed user-space institutional OS on Windows/Linux, with deterministic local control plane and Cloud-Optional/Hybrid/Offline operating profiles.

### Current source corrections
PR27 already contains:
- streaming Career skill invalidation validation without arbitrary 1,000-row limit;
- exact Academy evidence identity and runtime generation pinned at dispatch;
- post-claim and final pre-provider skill revalidation;
- context re-fetch and ACL/policy/freshness/content comparison at provider boundary;
- ContextManifest hash binding to ArtifactVault metadata and runtime result ledger;
- reviewer skill freshness revalidation in the review transaction;
- deterministic MissionContract preparation bound to an authenticated Founder Direct Line message.

These are IMPLEMENTED IN SOURCE / TESTS AUTHORED / NOT EXECUTED / NOT ACCEPTED. No workers or providers are activated.

### New child-tranche P0
The WI OS child branch adds provider invocation uncertainty handling: adapter-invoked/no-response is provider_outcome_unknown; response-received/not-durably-committed is provider_result_uncommitted. Both are explicitly BLOCKED_RECONCILIATION and not automatically retried. Regression tests are authored but not executed.

### Remaining gaps
- exact-SHA test execution and independent review;
- provider cancellation and restart reconciliation proof;
- named reviewer reservation/capacity/expiry/reassignment plus authoritative conflict declarations;
- full JARVIS mission-contract-to-plan-to-Owner-approval-to-dispatch lifecycle;
- local Windows installer and offline safe/reconnect tests;
- browser E2E, backup restore, fault injection, resource telemetry and private deployment evidence;
- desktop/app ecosystem, update servicing and controlled Meta-OS implementation.

See WI OS Constitution, Evolutionary Programme, Local-First Runbook, Provider Outcome Integrity, Reviewer Reservation and JARVIS Pipeline integration records.


## 16. Current implementation corrections — assignment, JARVIS and runtime — 2026-11-29

The current PR #27 parent includes the authenticated MissionContract-to-plan bridge, canonical dispatcher persistence, explicit task-to-scope/deliverable bindings, append-only plan content, exact DAG antichain limit, Owner dispatch-time revalidation and runtime MissionContract tool allowlisting. The earlier section 15 statements that mission persistence, digest-bound plan preview and dispatch handoff remain future work are superseded by this section.

The implementation remains PARTIAL / NOT ACCEPTED until exact-SHA bridge/dispatcher/runtime tests, full suite, independent review, recovery tests and end-to-end approval/status UX are completed. Natural-language interpretation, team optimizer, reviewer reservation, runtime-wide mission resource limits and progress supervision remain open.


### Skill-evidence finding superseded by later PR #27 implementation

The original source-audit findings in sections 3.2 and 3.3 correctly describe the inspected pre-implementation baseline, but are no longer the current code state for dispatch-time skill freshness:

- PR #27 now pins the selected canonical skill-assessment snapshot into the task payload and `task.queued` event during dispatch.
- AgentRuntime requires the same-database canonical KnowledgeRegistry, revalidates the evidence after task claim and again immediately before provider invocation, and blocks stale/mismatched/revoked evidence to reconciliation without calling the provider.
- TaskScheduler revalidates the independent reviewer's current Academy evidence inside the active review transaction.
- Context provenance/ACL is also re-fetched at the final provider boundary and the ContextManifest hash is linked to artifact/result metadata.

Therefore, the old statement that dispatch does not re-read skill evidence is a historical finding and is superseded by the implementation above. It remains **IMPLEMENTED IN SOURCE / TESTS AUTHORED / NOT EXECUTED / NOT ACCEPTED** until exact-SHA regression and integration runs pass.

The separate assignment finding remains open: MissionPlanDispatcher still does not optimize the complete multi-agent team against multiple objectives, reviewer independence, workload and capacity. Selecting an individually eligible principal with fresh skill evidence is not the same as a global team optimizer. Reviewer reservation/conflict lifecycle and independent verification remain pending.


## Approved WI expansion register linkage — 2026-11-30

The 16-capability AOS reconciliation remains the capability taxonomy; it is not expanded into a second registry or counted as 16 newly missing modules. The approved WI-only planning inventory and its crosswalk to AOS-0–11, WI 3.0 A–F/24 work packages and canonical phases 00–20 are maintained in [WI Approved Expansion Register and Master Crosswalk](WI_EXPANSION_PROPOSAL_REGISTER_AND_MASTER_CROSSWALK_2026-11-30.md).

Current canonical release integration is PR #62 (`release/wi-single-release-2026-11-30`). Earlier PR #25, #27 and #29 references in this document describe historical source/evolution snapshots and must not be interpreted as the active release target. Read the PR #62 consolidation record for the current candidate and acceptance evidence.

The matrix's five `DOCUMENTED_ONLY` records are preserved: Cognitive Council/Adversarial Twin, Dynamic Swarm Compiler, Counterfactual Decision Lab, Institutional Learning Tribunal and GDI. They remain proposals, even where related foundations exist. No AOS wave is accepted or closed by this planning reconciliation; the tests and release gates stated in the current consolidation record remain controlling.
