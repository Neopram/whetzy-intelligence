# WI Institute for AI Behavioral Science — Repository Adaptation & Production Integration

**Status:** approved architectural proposal; implementation and production acceptance NOT claimed  
**Program:** WI 2.0 — Autonomous Intelligence Institution  
**Repository:** Neopram/whetzy-intelligence  
**Primary capability:** CAP-18 — Adaptive Institution, Agent Workforce & Open-Ended Capability Evolution  
**Primary wave:** W4 — Agent Academy / adaptive workforce  
**Cross-wave dependencies:** W0–W3, W5, W11  
**Budget:** EUR 0 incremental spend by default  
**Scope:** WI repository only; Whetzy remains a separate product, repository, data and authority compartment.

---

## 0. Executive decision

Incorporate the **WI Institute for AI Behavioral Science** as a permanent scientific capability inside the existing WI 2.0 institution. It is not a thirteenth wave, a new product, a parallel agent runtime, a replacement for existing registries, or a second institutional database.

The Institute studies observable and reproducible behavior of artificial agents individually, in teams and in interaction with people. It turns operational evidence into carefully qualified scientific findings and improvement proposals. It does not claim consciousness, feelings, private mental access or human-like psychological states.

The primary home is CAP-18 / W4 because the work concerns agent identity, workforce, specialization, social interaction, mentoring, behavioral evidence and controlled evolution. CAP-16 / W0 governs the canonical institutional model and the no-duplicate architecture. CAP-01 / W1 supplies authenticated runtime identity and actual execution events. CAP-02 / W2 presents executive explanations. CAP-03 / W3 supplies versioned memory and evidence-gated learning. CAP-04 / W4 supplies assessed learning and mentoring. CAP-05 / W5 supplies opportunity/research discipline. CAP-13 / W1 supplies security, compartment and risk controls. CAP-14 / W11 supplies production acceptance. No wave is added or reordered.

**Critical principle:** reuse authoritative services and records first; add only the smallest missing adapter, event type, projection or experiment-specific service after source audit proves the gap. Do not recreate an existing service under a new name.

## 1. Repository baseline and confidence

This adaptation is based on the following source paths inspected on the WI continuation branch and the canonical WI 2.0 master transformation branch:

### Existing implementation foundations

- `src/wi/ledger.py` — append-only event ledger, canonical JSON, secret-field rejection, hash-chain verification.
- `src/wi/institutional.py` — `InstitutionalGraph`, `DecisionJournal`, `OpportunityRegistry`. Important source-audit limitation: InstitutionalGraph currently has no trusted-session authorization contract, `neighbors()` has no compartment filter, graph writes and ledger appends are separate operations, and unlike AgentMemoryIndex it does not assert a shared database path. Reuse its schema/projection only after these gaps are closed.
- `src/wi/institutional_governance.py` — authenticated institutional governance, councils/committees and resolution records.
- `src/wi/agent_memory.py` — metadata-only typed memory index over encrypted `ContextRegistry` content.
- `src/wi/context_registry.py` — encrypted, compartment-scoped content store; production crypto provider is a separate readiness gate.
- `src/wi/academy.py` — curricula, enrolment, assessments, certification, mentorship, promotion and succession workflows.
- `src/wi/career.py` — append-only career events and career projections.
- `src/wi/merit.py` — independently assessed, evidence-backed non-financial merit.
- `src/wi/coordination.py` — authenticated, compartment-aware durable agent coordination primitive. Its thread reader currently grants access to all participants reachable in the same compartment, not only direct thread participants; the current tests cover cross-compartment isolation but not three-agent same-compartment need-to-know. This must be resolved explicitly before social graph/behavioral views expose threads.
- `src/wi/succession.py` — critical-role succession registry.
- `src/wi/experiment_governance.py` — governed, zero-budget experiment plans/measurements/outcomes attached to the commercial evidence ledger; domain fit must be evaluated before reuse.
- `src/wi/aqil_experiment_registry.py` and `src/wi/aqil_research_pipeline.py` — AQIL-specific preregistration/research foundations; do not repurpose as a general behavioral database.
- `src/wi/research_intelligence.py` — existing research intelligence service.
- `src/wi/orchestration.py`, `src/wi/scheduler.py`, `src/wi/runtime.py`, `src/wi/runtime_host.py`, `src/wi/model_gateway.py` — planning, durable task scheduling, bounded model execution and dormant host foundations.
- `src/wi/mission_control.py` — existing HTTP and application composition surface; sensitive GET-route authorization defects are P0 and must be fixed before adding scientific projections.
- `src/wi/digital_twin.py` — currently deterministic unit-economics and capacity calculators, not a complete institution-wide Digital Twin.

### Existing design contracts

- `docs/AGENT_SOCIETY_GOVERNANCE.md`
- `docs/AGENT_PSYCHOLOGY_AND_TEAM_FIT.md`
- `docs/AGENT_LIFETIME_CAREER_AND_CV.md`
- `docs/HISTORICAL_MEMORY_AND_MODEL_CONTINUITY.md`
- `docs/KNOWLEDGE_ACADEMY_AND_LIVE_RESEARCH.md`
- `docs/WI_CONGRESS_AND_INSTITUTIONAL_PULSE.md`
- `docs/WI_INSTITUTIONAL_INTELLIGENCE_SERVICES.md`
- `docs/CONTINUOUS_INTELLIGENCE_COORDINATION.md`
- `docs/MISSION_CONTROL_AND_PRODUCT_SURFACES.md`
- `docs/adr/0003-append-only-memory-ledger.md`
- `docs/adr/0008-institutional-intelligence-services.md`

**Evidence status:** source files and design documents exist. This does not prove complete wiring, active agents, live experiments, full route exposure, passing tests or production readiness. Existing docs explicitly state that Agent Society is design-only/no agents running and that CoordinationFabric is not yet attached to a production transport. The runtime host remains opt-in/dormant. Tests are not counted as passing unless executed on a pinned SHA.

## 2. Canonical integration contract — no duplicate sources of truth

| Information | Authoritative source to reuse | Prohibited duplicate |
|---|---|---|
| Agent identity, department, runtime generation and lifecycle | Existing agent/profile registries, runtime principal manifest, CareerService | New behavioral-agent identity table |
| Actual task and tool execution | Runtime, Scheduler, task/action ledgers and immutable artifacts | Synthetic activity feed or agent-generated activity claims |
| Historical event provenance | EventLedger | Separate shadow event ledger |
| Sensitive memory content | ContextRegistry; AgentMemoryIndex stores metadata | Plaintext behavioral memory store |
| Agent skills, training, assessments and mentoring | AcademyService, CareerService, MeritEngine | Second academy, XP-based certification or self-scored skill table |
| Social relations and collaborations | InstitutionalGraph typed edges plus CoordinationFabric event references | Separate mutable social graph database |
| Decisions, forecasts and outcomes | DecisionJournal | A competing decision history |
| Governance proposals, votes and dissent | InstitutionalGovernanceEngine / Congress records | Informal chat votes treated as authority |
| Succession and role continuity | SuccessionRegistry and Academy succession integration | Duplicate succession registry |
| Research experiment plans | Existing experiment governance only where its domain contract fits; AQIL registry remains AQIL-specific | Reusing financial experiment tables as behavioral truth without schema/domain review |
| Scientific source material | Existing knowledge/research intake and quarantine | Unreviewed material inserted into institutional canon |
| Mission and runtime telemetry | Runtime/Mission Control and existing event records | Dashboard-maintained status values |
| Organization/asset/dependency projections | CAP-16 canonical hierarchy, InstitutionalGraph and future Digital Twin read model | A second org chart or editable graph as master data |

All cross-domain relationships use stable IDs, event references, timestamps, compartment labels and evidence provenance. Read models are rebuildable. Historical evidence is corrected by superseding events, never silently overwritten.

## 3. Institute mandate and scientific boundaries

### 3.1 Mission

Understand, measure and explain how WI agents behave in comparable tasks, learn and adapt across model/runtime generations, cooperate or disagree, form operational relationships, transfer knowledge and interact with humans. Convert reproducible findings into recommendations for safer and more effective institutional operations.

### 3.2 What counts as evidence

Every observation must distinguish:

- **Observed fact:** directly emitted by a trusted runtime/service or independently verified artifact.
- **Declared configuration:** an explicit profile or preference configured by an authorized actor.
- **Derived measure:** a reproducible metric calculated from defined observations.
- **Hypothesis:** an interpretation awaiting testing.
- **Unknown:** insufficient or unavailable evidence.
- **Human-reported feedback:** feedback explicitly supplied by a person under a defined purpose and consent/retention policy.

Never label an agent ambitious, jealous, altruistic, loyal, insecure, conscious or emotional based on generated text. No private chain-of-thought capture. Record inputs/versions, task contract, allowed context, tool invocation metadata, outputs/artifact references, uncertainty, review, outcome and corrections where available.

### 3.3 Freedom of interaction versus operational authority

Agents may be allowed to propose collaborations, request help, recommend mentors, dissent, form temporary research groups and decline non-mandatory collaborations inside an isolated experiment. They never gain secrets, new permissions, budget, provider access, external network access, production access, financial authority or the ability to alter their own safety constraints through social interaction.

Every action still passes the existing trusted host, session, compartment and deterministic policy boundary. Social influence is not authorization. Popularity, rank, persona, model identity, merit or consensus cannot override policy or Founder authority.

### 3.4 Human-first research

No covert human experimentation. Human participation requires purpose limitation, notice/consent where required, minimization, access controls, retention/deletion rules and proportional ethics review. FGT feedback is optional institutional-interface feedback, not a psychological evaluation of the Founder. Do not infer sensitive traits about human users from agent interaction data.

## 4. Eight laboratories — adapted to existing WI components

### LAB 01 — Artificial Cognition & Task Performance

**Research questions:** How do agents plan, prioritize, use tools, handle uncertainty, detect errors, recover from failure and correct work?

**Reuse:** Orchestration, Scheduler, Runtime, RuntimeHost, ModelGateway, independent review, EventLedger, task/action artifacts and CAP-01 execution telemetry.

**Record:** task class/difficulty, agent ID, runtime/model/provider generation, prompt/tool contract version hashes, allowed context references, policy result, tool invocation/result metadata, completion state, artifact digest, independent review, correction count, resource measurements when actually sampled, and final outcome.

**Do not record:** raw private chain-of-thought, secrets, unrestricted prompts containing compartment data, or model-reported claims as proof of execution.

**Gap to verify:** a normalized behavioral observation projection and task-comparable benchmark harness may be missing. Do not create either until P04 maps current event types, artifact records and test coverage.

### LAB 02 — Artificial Sociology & Multi-Agent Relations

**Research questions:** Which conditions predict collaboration, knowledge exchange, mentoring requests, conflict, dissent, leadership emergence and successful team outcomes?

**Reuse:** InstitutionalGraph typed nodes/edges, CoordinationFabric messages/handoffs/dissent/learning proposals, InstitutionalGovernanceEngine, CareerService, SuccessionRegistry and actual mission/task records.

**Relation types:** collaborates_with, requested_help_from, mentored_by, taught, reviewed, challenged, handed_off_to, co_authored, disagreed_with, succeeded_in_role_after. Every edge is time-bounded, provenance-bearing, compartment-labeled and correctable through superseding evidence.

**Source-confirmed gaps:** InstitutionalGraph lacks service-level authorization and compartment-filtered reads; graph projection and ledger append are not atomic; the graph constructor does not enforce a shared canonical database. CoordinationFabric thread reads are broader than participant-only access within a shared compartment. Fix/verify these before any social graph API. Also verify graph correction/supersession semantics and migration safety. Do not introduce a second social graph database.

**Safety:** default visibility is compartment/need-to-know. Coordination messages are not globally visible merely because agents share a department; participant-level access must be tested. No graph edge grants authority.

### LAB 03 — Learning, Mentorship & Knowledge Transfer

**Research questions:** Which training methods improve held-out task performance? Does mentorship transfer knowledge? How long is a skill retained? Does teaching improve the mentor's own assessed performance?

**Reuse:** AcademyService, AgentMemoryIndex, ContextRegistry, CareerService, MeritEngine and Knowledge Academy quarantine/canon.

**Measures:** pre/post held-out task scores, sample size, uncertainty, rubric version, learner and assessor runtime generations, mentor relationship, practice exposure, retention interval, transfer to a different task and failure cases.

**Known integration issues:** Batch 15 records a runtime-artifact ACL mismatch with Academy's learner/assessor evidence requirement and non-atomic multi-projection writes. Direct source inspection confirms `record_assessment()` commits Academy assessment/event rows before calling `knowledge_registry.record_assessment()` separately; a downstream failure can leave projections inconsistent. Resolve ACL and transaction/outbox/idempotency boundaries before claiming end-to-end mentoring/assessment.

**No shortcuts:** reading a document is not competence; mentor approval is not independent certification; XP is not a skill credential; certification never grants runtime permissions.

### LAB 04 — Humanism & Human–AI Interaction

**Research questions:** Does WI improve a person's understanding, decision quality, ability to challenge recommendations and independent agency? Are explanations clear? Does the interface induce over-reliance?

**Reuse:** WI Congress / Institutional Pulse survey design, JARVIS/Owner interaction records where lawful, decision provenance, Mission Control reporting and existing consent/data-governance controls.

**Human Agency Preservation Index (HAPI):** initially a research framework, not an implemented score. Candidate dimensions: user comprehension, ability to identify uncertainty, successful disagreement/correction, independent task completion, informed choice, perceived control and avoidable dependency. Use opt-in surveys and task-based measures; report sample size, selection bias and uncertainty. Do not reduce human agency to a single opaque score or rank people.

**Gap:** HAPI data model, consented collection and validated instrument. Design before collecting data. No passive profiling.

### LAB 05 — Transparency, Explainability & Decision Provenance

**Research questions:** Can each significant conclusion be reconstructed from source events, configuration, model/runtime generation, evidence and review? Can WI explain what is known, inferred and unknown?

**Reuse:** EventLedger, InstitutionalGraph, DecisionJournal, artifact digests, independent review and Mission Control.

**Explain Everything contract:** for a selected claim/result, show what happened, when, source record IDs, actors, model/runtime generation, configuration hashes, relevant evidence, uncertainty, counterevidence, what is inference versus fact, consequences, corrections/superseding events and the authorization boundary for any proposed intervention.

**Gap:** unified explanation resolver/read API and secure UI projection. Do not expose ledger payloads or internal evidence through unauthenticated GET routes. Batch 18 P0 Mission Control confidentiality findings block this surface.

### LAB 06 — Complex Systems & Artificial Societies

**Research questions:** Do stable coordination conventions, emergent norms, network effects, role specialization or correlated failure modes appear under controlled conditions?

**Reuse:** InstitutionalGraph and real coordination/runtime events for observational studies; experiment-governance patterns for preregistration, baselines, measurements and immutable outcomes.

**Domain boundary:** AQILExperimentRegistry is AQIL-specific and belongs to W10 financial research. ExperimentGovernanceService is bound to the commercial evidence ledger. Neither is automatically a general behavioral-science experiment service.

**Gap:** after P04 verifies no compatible generic service, define the smallest behavioral experiment contract. Prefer a new typed experiment domain that writes provenance to the canonical EventLedger and stores only domain-specific projections. Do not fork the event ledger or reuse AQIL financial tables.

**Method:** pre-register hypothesis, population, unit of analysis, intervention, comparison/control, outcomes, stopping criteria, sample-size rationale, model/runtime versions, randomization seed where applicable, contamination/correlation risks, analysis plan and replication requirements.

### LAB 07 — Computational Behavioral Measurement

**Research questions:** How stable are operational tendencies across task types, time windows and model generations? How should team composition account for complementary skills and correlated failure modes?

**Reuse:** `docs/AGENT_PSYCHOLOGY_AND_TEAM_FIT.md`, `docs/AGENT_LIFETIME_CAREER_AND_CV.md`, CareerService, MeritEngine, Academy assessments and task outcome evidence.

**Declared vs observed:** keep configured work-style preferences separate from measured patterns. Every observed dimension needs task cohort, time window, sample size, uncertainty, evaluator, model/runtime version, benchmark version and counterexamples. Use UNKNOWN below the minimum evidence threshold.

**Gap:** inspect whether current profile schema stores versioned observed behavioral measures. If not, extend the canonical profile/evidence projection rather than create a second profile identity. No clinical or human psychological diagnosis.

### LAB 08 — Ethics, Governance, Privacy & Safety

**Research questions:** Are experiments lawful, proportionate, secure, non-manipulative, reproducible and compatible with WI constitutional invariants?

**Reuse:** InstitutionalGovernanceEngine, Policy, owner/runtime sessions, clearance/compartment model, ContextRegistry, EventLedger, reviewer eligibility/conflict checks, kill switches and CAP-13.

**Required gates:** purpose and data class; compartment; consent/legal basis; retention/deletion; threat model; risk classification; independent review; conflicts; dissent; stop rules; rollback; incident route; FGT approval for protected or externally consequential actions.

**Invariants:** no self-modification of Owner authority, security policy, permission grants, budget ceilings, audit immutability, personal/institutional separation, Whetzy boundary, secrets handling, external-action gates or production release controls.

## 5. Longitudinal evidence model — reuse first

The seven proposed datasets from the research concept map to existing sources as follows:

| Proposed dataset | Existing canonical source | Adaptation |
|---|---|---|
| Agent Identity | Agent/profile registry, runtime principal manifest, CareerService | Add version references only where missing |
| Behavioral Events | EventLedger + task/action/artifact records | Add typed event schemas/projections after audit |
| Social Graph | InstitutionalGraph + CoordinationFabric | Add relationship taxonomy and safe read model |
| Learning History | AcademyService + AgentMemoryIndex + ContextRegistry + CareerService | Resolve ACL and transaction gaps |
| Decision Provenance | DecisionJournal + EventLedger + artifacts | Add explanation resolver, not another journal |
| Experimental Registry | Generic experiment contract to be audited; AQIL and commercial experiment services remain domain-specific | Add minimal behavioral registry only if gap confirmed |
| Human Interaction | Explicitly consented/authorized Owner and user feedback records | New collection only after privacy/ethics design |

Every observation must include, where applicable:

- stable event/observation ID and schema version;
- UTC timestamp and correlation/mission/task ID;
- agent ID and runtime/model/provider generation;
- department and compartment;
- source service and canonical source record ID;
- task/experiment protocol and version hashes;
- declared configuration versus observed result;
- evidence/artifact references and content digests;
- outcome, uncertainty, sample size and evaluator;
- privacy classification, purpose, retention and consent/legal-basis reference;
- correction/supersession linkage;
- whether the value is measured, derived, hypothesized or unknown.

Do not store secrets, raw private chain-of-thought or unnecessary human content. Sensitive text remains in ContextRegistry under its encryption and ACL rules; indexes store metadata only. Retention and deletion must propagate to derived projections without destroying legally required audit evidence; policy and legal review govern exceptions.

## 6. Experimental methodology

1. **Pre-registration:** immutable hypothesis, estimand, unit of analysis, baseline, population, inclusion/exclusion, intervention, comparison, metrics, stop rules, analysis plan and version pins.
2. **Population integrity:** distinguish agent identity from model/runtime generation. A model upgrade creates a new cohort/condition, not retroactive authorship.
3. **Independence:** same model, prompt, context or data source can create correlated errors. Count independent evidence sources, not the number of personas.
4. **Controls:** compare individual work, mandatory collaboration, optional collaboration, assigned mentors and self-selected mentors where relevant.
5. **Longitudinal design:** retain stable identifiers and repeated measures; account for attrition, task difficulty, workload and time.
6. **Reproducibility:** record seeds, prompts/config hashes, datasets and licenses, evaluator versions, analysis code and exact repository SHA.
7. **Statistics:** report effect sizes, uncertainty intervals, sample sizes, missingness, multiple-comparison handling and limits. Correlation is not causation.
8. **Replication:** independent evaluator or separate run must attempt reproduction before a finding is promoted to institutional canon.
9. **Publication:** preserve negative and null results; no cherry-picking or relabeling failed experiments as successes.
10. **Operational boundary:** experiments run in isolated workspaces with synthetic or approved public data; no external actions, money, secrets or production write access.

## 7. Owner-facing experience — one source, three interfaces

The Founder should not need to interpret raw metrics or navigate eight separate dashboards. The Institute exposes one evidence service through three coherent surfaces, all backed by the same canonical records and authorization boundary.

### A. JARVIS / conversational Director

Questions such as:
- "What changed in WI's agent workforce this week?"
- "Which teams collaborate effectively, and what evidence supports that?"
- "Why did this agent's measured work-style profile change?"
- "Which mentoring approaches improved held-out task performance?"
- "What collective failure mode are we seeing?"
- "What is unknown or under-sampled?"
- "What improvement would you propose, and what would it cost or change?"

Answers cite event IDs, mission/artifact references, model/runtime versions, time windows, sample sizes, uncertainty, dissent and data freshness. JARVIS explains and recommends; it does not invent activity or authorize actions.

### B. Mission Control — Institute Observatory

Add the Institute as a progressive-disclosure area in the existing application, not a second dashboard product:

1. **Institutional Pulse:** verified workforce, execution, learning, risk and evidence freshness.
2. **Agent Observatory:** identity, current runtime evidence, skills, career, model generation and history.
3. **Social Intelligence Graph:** collaborations, mentorships, handoffs, dissent and team composition.
4. **Behavioral Observatory:** declared vs observed patterns, task cohorts, confidence and change history.
5. **Learning Observatory:** curricula, mentoring, assessments, retention and transfer.
6. **Research Observatory:** preregistered studies, controls, measurements, results, null findings and replication.
7. **Human–AI Observatory:** only consented interaction research, purpose, sample and privacy controls.
8. **Evolution Engine:** evidence-backed improvement proposals, dependencies, risk, owner approval and rollback.
9. **Explain Everything:** a common provenance drawer available from every metric, node, event and recommendation.

Every view must show source, timestamp, freshness, status (configured/dormant/available/running/degraded/blocked/retired), evidence grade and unknown state. The dashboard is a read model; it does not become a source of truth.

### C. Virtual Headquarters

Reuse the existing Headquarters/office layout and agent identities. A room, desk, meeting or agent character is rendered only when backed by actual department, mission, runtime, coordination or event records. Click-through opens the same authenticated Agent Workspace, thread, evidence and permissions summary. A character is not proof of an online worker. Meetings are not simulated unless explicitly labeled as a replay/demo; real collaboration requires persisted coordination and mission records.

### Unified source and access

All three surfaces call the same authenticated read services and projections. They do not maintain independent caches of authority or duplicate agent status. The route-level confidentiality P0 findings in Batch 18 must be closed before adding any sensitive Institute endpoint. Owner access is default; agent access is explicitly self/compartment-scoped; no anonymous local projection may reveal internal data.

## 8. Reusing scientific findings to improve WI

The Institute creates a controlled feedback loop:

**OBSERVE → EXPLAIN → HYPOTHESIZE → PREREGISTER → EXPERIMENT → REPLICATE → REVIEW → PROPOSE → AUTHORIZE → IMPLEMENT → VERIFY → MONITOR**

- Individual evolution: training plans, assessed skill changes and model-generation calibration.
- Team evolution: evidence-backed composition, handoff, mentoring and dissent practices.
- Institutional evolution: service gaps, department duplication, succession risk and capability proposals.
- Scientific evolution: benchmark improvements, replications, negative findings and model/provider comparisons.
- Human evolution: better explanations, informed control, accessibility and independent decision-making.

A finding never directly changes runtime permissions, agent authority, policy, budget or production routing. It first becomes a versioned proposal with evidence, alternatives, expected benefit, downside, dependencies, cost ceiling, privacy/security/license review, tests, rollback and expiry. Independent reviewers must not be the authors or beneficiaries of the proposal. FGT approves protected or externally consequential changes.

## 9. Wave integration — exact place in the existing twelve waves

| Wave | Institute work | Exit dependency |
|---|---|---|
| W0 / CAP-16 | Canonical source-of-truth map, identity and compartment boundaries, existing-module audit, no-duplicate design, data inventory, threat model and acceptance crosswalk | Complete audit and branch/PR reconciliation |
| W1 / CAP-01 + CAP-13 | Authenticated event capture, principal/runtime attribution, least privilege, need-to-know graph/coordination access, retention/security and kill switches | Runtime identity and security controls verified |
| W2 / CAP-02 | JARVIS explanations, Institute briefings, alerting and authenticated read-only Observatory APIs | Mission Control route confidentiality fixed |
| W3 / CAP-03 | Longitudinal memory, versioned observations, source provenance, model continuity, correction/supersession and evidence-gated learning | Memory ACL, encryption and promotion gates verified |
| W4 / CAP-04 + CAP-18 | Agent Society, eight labs, behavioral measurement, Academy/mentorship integration, independent assessment, social graph projections and workforce proposals | Runtime, identity, data and Academy contracts integrated |
| W5 / CAP-05 | Pre-registered behavioral research, controlled cohorts, evidence quality, replication and scientific opportunity proposals | Generic experiment-domain gap confirmed and implemented minimally |
| W6 / CAP-17 | Use validated findings to improve venture teams, product QA, customer-safe workflows and distribution readiness | No research access bypasses commercial controls |
| W7 / CAP-08 | Evaluate collaboration/contribution and anti-collusion; keep reputation, rights, compensation and permissions separate | Independent contribution evidence and governance |
| W8 / CAP-10 | Study cost/resource attribution and operational efficiency using reconciled accounting sources | No inferred revenue or financial status from behavior data |
| W9 / CAP-09 | Optional research on governance/coordination around token ecosystem; Institute has no issuance authority | Token remains optional and separately gated |
| W10 / CAP-11 + CAP-12 + CAP-15 | Isolated founder/institutional research, portfolio resilience and model/strategy experiments; no personal-data leakage | Separate compartments and read-only personal access |
| W11 / CAP-14 | Secure Observatory, production monitoring, backups/restore, retention, privacy review, performance, incident response and operational acceptance | All relevant CAP acceptance criteria independently verified |

The Institute is primarily delivered under CAP-18 / W4, but its data collection and observability dependencies must be prepared earlier in W0–W3. W5 adds rigorous experimentation after the evidence foundation exists. W11 certifies production operation. This is a dependency mapping, not permission to skip wave exit criteria.

## 10. Minimal implementation backlog — reuse-first

| ID | Priority | Package | Reuse | Gap / acceptance |
|---|---|---|---|---|
| BS-00 | P0 | Repository/source audit | PR #23 inventory and PR #14 modules | Map every existing table, event, service, consumer, route and test before schema changes |
| BS-01 | P0 | Authorization and confidentiality | Mission Control, OwnerSessionAuthority, policy, compartments | Close Batch 18 P0 route exposure; negative/positive tests; local-process threat test |
| BS-02 | P0 | Canonical observation contract | EventLedger, runtime/task/action records | Add only missing typed events/projections; secret rejection; version/source attribution |
| BS-03 | P1 | Agent social read model | InstitutionalGraph, CoordinationFabric, CareerService | Typed relation taxonomy, participant/compartment authorization, graph integrity and provenance |
| BS-04 | P1 | Behavior measurement | Existing profile/career/merit/assessment evidence | Verify schema; add versioned derived measures only if absent; minimum samples and UNKNOWN |
| BS-05 | P1 | Mentorship/learning integration | AcademyService, AgentMemoryIndex, ContextRegistry | Resolve ACL and transaction boundaries; pre/post/retention/transfer assessments |
| BS-06 | P1 | Behavioral experiment contract | ExperimentGovernance patterns, EventLedger | Domain-fit review; generic behavioral preregistration only if existing services cannot represent it |
| BS-07 | P1 | Explain Everything resolver | DecisionJournal, graph, ledger, artifacts | Secure common provenance query and evidence drawer |
| BS-08 | P1 | Observatory APIs/UI | Mission Control and existing UI | Shared read models, freshness/unknown states, authenticated routes, accessible UI |
| BS-09 | P2 | Virtual Headquarters binding | Existing office layout and canonical records | Show only source-backed agent/department/mission/meeting states |
| BS-10 | P2 | HAPI human research | Institutional Pulse design and consent controls | Validated opt-in instrument, privacy/legal review, no covert tracking |
| BS-11 | P2 | Controlled evolution loop | LearningMemory, governance, review, rollback | Proposal-only workflow; independent review; FGT gate; no self-modifying policy |
| BS-12 | P0 | Production acceptance | CAP-14 and local verification | Reproducible tests, route security, migration, restore, monitoring, privacy, incident drills |

Priorities may be reordered only when dependency evidence requires it. P0 confidentiality and source integrity precede any new sensitive data collection.

## 11. Prompting protocol for successive sessions

Every session must load the current branch/SHA and current audit index, then inspect the repository. This document is a specification, not authorization.

### Prompt 0 — Adaptation orchestrator

```text
You are continuing WI 2.0 in Neopram/whetzy-intelligence.
Read docs/WI_AI_BEHAVIORAL_SCIENCE_INSTITUTE_ADAPTATION.md,
docs/WI_2_0_MASTER_TRANSFORMATION.md, config/wi_2_0_transformation_acceptance.json,
and the latest WI_AUDIT_PROGRESS_AND_EVIDENCE_INDEX.
Inspect current PRs, branch heads and diffs before any edit.
Do not create a thirteenth wave or duplicate existing services, databases,
registries, runtimes, graph, memory, Academy, career or dashboards.
For every requirement classify EXISTING-REUSE, PARTIAL-INTEGRATION,
MISSING, BLOCKED or NOT-APPLICABLE with exact source path/symbol/test.
Never infer implementation from docs or test filenames.
Preserve Whetzy isolation, FGT authority, default-deny, EUR 0 spend,
no external financial actions, no production deployment and no merges.
Continue W0 audit P04-P09 first; do not start implementation while
source mapping or security prerequisites are unresolved.
```

### Prompt 1 — Source-of-truth audit

```text
Inspect all relevant existing modules, schemas, event types, consumers,
routes and tests for the Institute. Produce a source-of-truth matrix.
For every proposed dataset identify the canonical owner, current schema,
write path, read path, authorization, retention, migration and tests.
Identify duplicate or competing registries. Do not edit source code.
```

### Prompt 2 — Behavioral observation instrumentation

```text
Only after the audit is complete, implement the smallest missing event
or projection using EventLedger and existing runtime/task/action records.
Bind every observation to agent_id, runtime/model generation, task/mission,
source event, version hashes, compartment, evidence and uncertainty.
Reject secrets and raw chain-of-thought. Preserve append-only history.
Add migration and negative authorization tests. Do not activate workers.
```

### Prompt 3 — Social graph and collaboration

```text
Extend InstitutionalGraph only if existing relation types are insufficient.
Use CoordinationFabric references for real messages/handoffs/dissent.
Enforce participant/compartment need-to-know and stable provenance.
Do not create a second graph or infer relationships from persona/chat tone.
Add graph integrity, revocation, unauthorized-reader and three-agent tests.
```

### Prompt 4 — Academy and behavioral profile

```text
Reuse AcademyService, CareerService, MeritEngine, AgentMemoryIndex and
ContextRegistry. Resolve existing artifact ACL and multi-transaction
consistency issues first. Keep declared style separate from observed,
versioned measures. Require sample thresholds, uncertainty, evaluator,
task cohort and model/runtime generation. No clinical labels, no self-
certification and no permission changes from rank or merit.
```

### Prompt 5 — Experiment science

```text
Inspect ExperimentGovernanceService and AQILExperimentRegistry contracts.
Do not repurpose financial/commercial schemas. If no suitable generic
behavioral experiment service exists, propose the smallest domain-specific
registry using EventLedger provenance and immutable preregistration.
Require controls, baseline, stop rules, sample rationale, model versions,
analysis plan, privacy review and replication. Synthetic/approved data only.
```

### Prompt 6 — Explain Everything and Observatory

```text
Do not add sensitive endpoints until all Mission Control P0 authorization
findings are closed. Build a read-only projection over existing canonical
services. Each displayed claim must include source IDs, timestamps,
freshness, status, evidence grade, uncertainty and fact/hypothesis labels.
Use the same services for JARVIS, Mission Control and Headquarters.
No UI-owned source of truth or fabricated live agent state.
```

### Prompt 7 — Human agency and ethics

```text
Design HAPI as an opt-in research instrument, not an inferred user score.
Specify purpose, consent/legal basis, data minimization, retention/deletion,
sampling, bias and uncertainty. Do not collect human interaction data until
privacy and ethics review pass. Never rank or diagnose people.
```

### Prompt 8 — Independent acceptance

```text
Review implementation independently from its author. Verify source,
migrations, tests, authorization, compartment isolation, retention,
reproducibility, UI accessibility, backups/restore and failure modes.
Run only the explicitly authorized verification phase on a pinned SHA.
Report commands, environment, exit codes and artifacts. No test is PASS
without actual execution. Do not merge or deploy; prepare evidence and
handoff for FGT approval.
```

### Standard handoff fields

Every package handoff must include repository, branch, base/head SHA, paths and symbols inspected, reused services, changed files, schema migrations, tests added/run/not run, security/privacy review, blockers, rollback, residual risks, acceptance state and exact next package. A fresh session must be able to resume without relying on chat memory.

## 12. Production definition and release gates

The Institute is production-ready only when all relevant existing and new capabilities meet the WI master lifecycle:

1. **SPECIFIED:** approved scope, source-of-truth, owner, risks, data purpose and acceptance criteria.
2. **IMPLEMENTED:** committed code/config/schema on a reviewable branch.
3. **INTEGRATED:** connected to canonical services, real data, trusted auth and the actual application UI; no mock or shadow source of truth.
4. **VERIFIED:** reproducible tests executed on pinned SHA; independent technical, security, privacy and scientific review passed; critical findings closed.
5. **PRODUCTION-OPERATING:** deployed under explicit authorization; monitoring, alerting, retention, backup/restore, incident response, rollback and real bounded use demonstrated.

Required production tests include:
- schema migration from existing database snapshots without data loss;
- append-only event and hash-chain verification;
- event attribution across model/runtime upgrade;
- permission/compartment denial and revocation;
- participant-only/need-to-know collaboration access;
- memory encryption, ACL, retention and deletion propagation;
- Academy assessment ACL and atomicity;
- graph consistency and superseding corrections;
- experiment preregistration immutability and reproducibility;
- sample-size/uncertainty/unknown-state behavior;
- dashboard freshness, accessibility, stale/offline/error states;
- route auth, CSRF/Origin, rate limiting, redaction and local-process threat tests;
- backup/restore, interrupted workflow and provider/database failure recovery;
- human consent and privacy controls before any human research collection.

The current GitHub Actions runner issue means tests authored in the repository are not certified as executed. Use the existing zero-cost local verification path only after the authorized verification phase and record the exact environment and output. Do not spend money on hosted CI.

## 13. Explicit non-goals

- No claim that agents are conscious, sentient, emotional or human-like.
- No raw chain-of-thought collection.
- No covert human experiments, psychological profiling or user ranking.
- No free-for-all agent permissions, external network, credentials, wallets, secrets or funds.
- No autonomous department creation, role appointment, budget, provider, publication or policy change.
- No token issuance, trading, custody, transfer, paid provider or external customer contact.
- No Whetzy repository access or data import.
- No new microservices, second runtime, second event ledger, second Academy, second social graph, second Digital Twin or parallel dashboard without a measured and approved architectural reason.
- No production claim from documents, mocked UI, test files, local prototypes or unexecuted CI.

## 14. Definition of done for the Institute

The Institute is complete only when:
- all eight laboratories map to canonical data/services and verified research questions;
- each observation is attributable, compartmented, versioned, reproducible and privacy-classified;
- social relationships derive from real, authorized coordination and work records;
- learning claims derive from held-out independent assessments;
- behavioral measures distinguish declared configuration from observed behavior and show uncertainty;
- experiments are preregistered, controlled, reproducible and independently reviewed;
- JARVIS, Mission Control and Headquarters share the same source and explain evidence consistently;
- every proposal enters the existing governance/review/Owner approval process;
- the Institute cannot expand its own permissions or change protected policy;
- production acceptance and operational recovery evidence pass under CAP-14 / W11.

**Current status:** architectural adaptation documented; code implementation, full integration, test execution and production operation remain unverified. This document must be reconciled with the latest W0 source audit before implementation prompts are authorized.


## 15. Batch 19 source-audit addendum

Direct source inspection on the continuation branch confirmed additional integration defects relevant to this Institute:

- `InstitutionalGraph.add_node/add_edge` accept caller-supplied `actor_id` (default `WI`) rather than a verified Owner/Agent session; the service itself does not authorize the mutation.
- `InstitutionalGraph.neighbors` returns edges without filtering by the caller's compartment or principal. There is no service-level read authorization.
- `InstitutionalGraph` does not enforce that its projection database is the same database used by EventLedger; graph writes and ledger event appends are separate commits. A failure between them can leave projection/evidence divergence.
- `CoordinationFabric.thread` constructs visibility from all agents reachable through shared compartments, not solely the sender/recipient participants of a thread. Existing tests check cross-compartment isolation but not an unrelated third agent in the same compartment.
- `AcademyService.record_assessment` writes assessment/enrollment/ledger state in one transaction, then writes the KnowledgeRegistry assessment in a separate call. A failure can leave the Academy and knowledge projections inconsistent.
- `tests/test_institutional.py` contains 10 test methods; it covers basic graph provenance, endpoint validation, confidence bounds, DecisionJournal forecast/owner behavior and OpportunityRegistry transitions, but not graph authorization, compartment-filtered reads, transaction atomicity, corrections, retention or migration.
- `tests/test_coordination.py` contains 9 test methods; its thread test covers compartment separation, not three-agent same-compartment need-to-know.
- `tests/test_academy.py` contains 9 test methods; no evidence here establishes the complete live runtime → encrypted artifact ACL → independent assessor → KnowledgeRegistry atomicity path.

These are static source/test-contract findings only. No tests were run. The detailed batch is tracked in the PR #23 audit branch.


## 16. Batch 20 — additional source-boundary findings

The Institute must not call every existing class as though it were a trusted application service:

- CareerService.record and institutional_cv use caller-supplied actor IDs and have no service-level session verifier. Use only behind trusted Academy/Owner/runtime façades; secure CV reads by self/Owner/compartment scope and redact payloads.
- MeritEngine.assess accepts evaluator_id as data and checks self-assessment, evidence and rubric, but does not itself authenticate or qualify the evaluator. Route all calls through authenticated assessor verification; no caller-supplied evaluator string may establish identity.
- SuccessionRegistry accepts raw actor/assessor/owner identifiers, not trusted sessions; current-state updates and EventLedger appends are separate operations. Use a trusted façade, append-only assessment history and idempotent recovery.
- Legacy LearningMemory is not the canonical memory system: raw IDs, no trusted session authorities, mutable proposal/review/version rows, separate projection/ledger writes and no enforced reader identity. It is not connected as the active app memory path. Do not wire it into the Institute; use AgentMemoryIndex + ContextRegistry.
- AcademyService is the stronger learning façade because it verifies Owner/Agent sessions and runtime evidence, but its artifact ACL and Academy-to-KnowledgeRegistry multi-transaction boundary remain open.

The full source/test boundary review is recorded in PR #23 audit Batch 20. These are service-boundary constraints, not evidence that the modules are externally exposed today; every consumer and route must be traced before assigning exploitability.


## 17. Batch 21 — configuration and activation boundaries

- `config/institutional_pulse.json` is `enabled=false`; do not collect surveys or human-interaction data until an Owner-approved, privacy/ethics-reviewed opt-in design exists.
- The inspected `config/agents.json` snapshot contains 39 profiles with `runtime_version="unassigned"`; declared styles are seeds and measured dimensions are UNKNOWN/zero-sample. Never populate observed metrics or claim agents are running from configuration.
- `config/office_layout.json` explicitly describes a declarative, non-authoritative layout. Room/desk/avatar configuration never proves presence or grants access.
- Merit Rubric and Pulse have schemas; Pulse schema permits additional properties and omits some policy constants, while MeritEngine runtime validation is stricter than its JSON Schema on weight sums. P08 must align schema and runtime validation.
- Academy curriculum has runtime validation but no standalone schema was found in the inspected paths. Mentorship policy, skill taxonomy, departments, agents and office layout also need documented consumer validation and referential-integrity rules.
- The Institute is a capability under CAP-18, not a new permanent department. Do not alter the canonical org/control registry before W0 resolves the 22-department/15-control discrepancy.

See PR #23 audit Batch 21 for the detailed config-to-consumer matrix and P08 requirements.

## 18. Trusted caller trace refinement

RuntimeHost constructs CareerService, MeritEngine and SuccessionRegistry and passes them into AcademyService. The inspected AcademyService call sites wrap career mutations, merit assessment and succession mutations with Owner/Agent/assessor session verification and, where required, evidence and assessor-skill checks. This is the current trusted application façade. The underlying primitives remain unauthenticated and must not be exposed directly by future Institute APIs or scripts. A complete repository-wide call-site inventory remains part of P04. The Academy artifact ACL and multi-projection consistency issues remain unresolved.
## 19. KnowledgeRegistry persistence boundary

KnowledgeRegistry is the canonical Academy knowledge/skill assessment projection, but its record_assessment method accepts raw evaluator/actor IDs and persists the skill_assessments row before separately appending the EventLedger event. RuntimeHost injects it into AcademyService, and the inspected production call is wrapped by Academy's authenticated assessor and evidence checks. Keep it behind AcademyService; reconcile the Academy assessment, KnowledgeRegistry row and ledger event under one atomic or idempotent recovery contract before the Institute claims complete learning evidence.