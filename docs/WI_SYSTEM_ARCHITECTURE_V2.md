# WI System Architecture V2 — Jarvis-Inspired Intelligence, Dynamic Headquarters and Institutional Evolution

**Status:** architecture specification and staged implementation target. This document supersedes earlier office concepts where they conflict. It does not claim the full system is already implemented or running.
**Design principles:** local-first, zero-budget-first, controlled autonomy, evidence-led, provider-neutral, manually configurable by the Owner.

## 0. Executive decision

WI will combine three products into one coherent system:
1. **WI Core** — the deterministic operating system: identity, policy, missions, event ledger, memory, evaluation, resource budgets, approvals and continuity.
2. **WI Dynamic Headquarters** — a conventional, premium, animated virtual office that makes the real organization visible and inspectable.
3. **WI Intelligence & Venture Platform** — institutional graph, decision intelligence, corporate digital twin, succession, opportunity radar, generational memory and venture foundry.

The office is the human-facing spatial interface. It is not the source of truth and cannot grant permissions or execute missions merely because an avatar is clicked.

## 1. What WI should learn from JARVIS

### 1.1 Microsoft JARVIS / HuggingGPT
The well-known Microsoft project is JARVIS, described in the HuggingGPT paper. It connects a controller LLM with specialist models. Its documented pipeline has four stages:
1. Task planning: parse the request and decompose it into dependent tasks.
2. Model selection: choose specialist models based on their capabilities/descriptions.
3. Task execution: invoke the selected models and collect their outputs.
4. Response generation: synthesize the outputs and explain the result.

**WI adaptation — Director Orchestration Engine (DOE):**
- Understand the Owner's objective and constraints.
- Decompose work into a minimal dependency graph with acceptance criteria.
- Select a specialist agent, tool or model based on measured capability, availability, permissions, cost and risk.
- Execute only within granted capabilities and budgets.
- Validate outputs independently; synthesize results with evidence and unresolved uncertainty.
- Learn from outcomes, not just from the model's own narrative.

JARVIS is an orchestration pattern, not a ready-made corporate OS or virtual office. WI should not copy its old 2023 implementation wholesale or assume its model catalog is current. Its valuable idea is a controller that routes work to specialized executors, with visible intermediate stages.

### 1.2 Additions that WI needs beyond the original JARVIS pattern
- Deterministic policy enforcement outside the LLM.
- Durable missions and resumable workflows.
- Append-only event history and replay.
- Independent evaluation and evidence provenance.
- Model/provider fallback under explicit zero-cost policy.
- Organizational memory and succession.
- Owner approval for irreversible or externally consequential actions.
- A clear distinction between planning, authorization and execution.
- No disclosure of private chain-of-thought; show plans, actions, evidence, tool events and concise decision rationales.

### 1.3 Other systems worth learning from
- **Hermes3D** (https://github.com/dhikoh/Hermes-Virtual-Office3D): live 3D office plus 2D low-resource view and a backend adapter seam. Use as a visual architecture reference, not a dependency without audit.
- **Agent Office 3D** (https://github.com/cspgabriel/agent-office-3d): 3D office tied to task, meeting, schedule and history concepts. Verify its supported runtime integration before reuse.
- **Microsoft JARVIS** (https://github.com/microsoft/JARVIS): controller-to-specialist task planning, model selection, execution and synthesis.
- **LangGraph** (https://github.com/langchain-ai/langgraph): durable execution, checkpoints, stateful workflows and human-in-the-loop. Borrow patterns; do not introduce a framework dependency before a proof of fit.
- **Graphiti** (https://github.com/getzep/graphiti): temporal knowledge graphs for agent memory and changing relationships. Candidate for the Institutional Intelligence Graph after local-storage and dependency review.
- **Letta** (https://github.com/letta-ai/letta): persistent agent identity and memory across sessions/models. Use as a reference for identity/memory continuity; WI remains authoritative for career and audit records.
- **Temporal** (https://github.com/temporalio/temporal): durable execution and retry/recovery semantics. Its operational footprint may be too heavy for the initial local machine; borrow invariants first.
- **Langfuse** (https://github.com/langfuse/langfuse) and **Arize Phoenix** (https://github.com/Arize-ai/phoenix): traces and evaluation references. Do not run multiple heavyweight observability stacks in the zero-budget prototype.
- **React Flow / xyflow** (https://github.com/xyflow/xyflow): node-based visual editing for mission graphs, simulations and workflow configuration.

No external project is assumed secure, free to operate, or compatible with WI until its current code, license, dependencies, network behavior and resource use are reviewed.

## 2. WI Dynamic Headquarters — a conventional office, elevated

### 2.1 It must look and behave like an actual modern corporate office
The primary view is a premium, conventional, dynamic office: realistic architectural proportions, recognizable desks, chairs, monitors, glass meeting rooms, executive offices, reception, corridors, elevators, lounges, labs and department signage. It should feel like a high-end headquarters, not a game map, pixel-art toy or abstract node graph.

Visual modes:
- **Office Live (default):** 3D/2.5D walkable office with people-like stylized agent avatars, desks and rooms. Camera presets: overview, floor plan, department, executive, selected agent and meeting.
- **Floor Plan:** fast top-down 2D representation with identical underlying state.
- **Operations Board:** conventional dashboard/list view for accessibility, low-power machines and detailed monitoring.
- **Replay:** time scrubber to replay recorded events and reconstruct office state.

The office is dynamic because agents change location when actual missions, meetings, handoffs or presence events occur. Ambient idle animation may exist, but must be visually and semantically distinct from work.

### 2.2 Campus and departments
Two primary business buildings:
- **Whetzy Headquarters:** Product & Strategy; Engineering; Learning Science; QA & Security; Research; Creative Studio; Marketing & Distribution; Customer & Business Operations.
- **Financial Headquarters:** Market Intelligence; Quant Research; Strategy & Backtesting; Portfolio & Risk; Trading Operations (paper-only initially).

Shared WI Core:
- Owner's Executive Office.
- WI Director's Executive Suite.
- Global Council Chamber.
- Independent Audit and Risk Office.
- Treasury and Capital Allocation.
- Institutional Library / Knowledge Archive.
- Academy and Skills Lab.
- Incident Response Room.
- Opportunity Lab / Venture Foundry.
- Secure Connector and Model Gateway operations.

Each division has a reception, executive suite, department-head offices, team areas, assigned desks, focus booths, collaboration rooms, meeting rooms, research walls and archives. The Owner can manually change floor plans, office names, department boundaries, desk assignments, room capacity, furniture, lighting, colors and camera bookmarks.

### 2.3 Real activity mapped to the office
Agent locations are projections of event state:
- assigned/active mission -> assigned desk or task room;
- research mission -> research library or relevant lab;
- code/test mission -> engineering workspace;
- cross-agent collaboration -> collaboration room;
- scheduled council/meeting -> boardroom;
- blocked/waiting-for-approval -> visible pending/approval zone;
- completed/idle -> personal workspace or lounge;
- offline -> clearly marked offline state, not an animated active avatar.

The office never fabricates a mission, meeting, collaboration, progress percentage or tool call. Every operational animation has a source event and timestamp. When event stream is disconnected, show stale/disconnected status and last confirmed timestamp.

### 2.4 Clickable objects
- **Agent:** profile, current mission, activity timeline, evidence, CV, skills, evaluations, collaborations, model/runtime generation, access scopes and audit events.
- **Desk:** assigned role, active task, queue, artifacts, safe tool trace, last update and resource consumption.
- **Monitor:** sanitized live preview, document, test report, code diff or research source.
- **Meeting room:** participants, agenda, decisions, dissent, actions, transcript summary and evidence.
- **Department office:** head, roster, missions, metrics, dependencies, risks and resource allocation.
- **Whiteboard:** mission graph and dependency edges.
- **Library:** source and evidence graph.
- **Academy:** training, tests, mentorship and skill progression.
- **Opportunity Lab:** verified opportunities and proposals.
- **Treasury/Risk:** read-only accounting and exposure until separately authorized.
- **Owner Office:** approval queue, configuration center, pause/resume and kill switch.

Clicking an avatar defaults to observation. Separate explicit controls may open chat, assign work, pause, request a review or approve a proposal. Permission checks occur server-side; UI visibility is not authorization.

### 2.5 Live interface layout
- Top: WI status, active division, runtime/model status, CPU/RAM/disk, event connection, zero-cost budget status, alerts and emergency stop.
- Left: campus navigation and division/department tree.
- Center: live office scene.
- Right: selected object inspector.
- Bottom: event timeline, mission activity, filters, pause/replay and evidence links.
- Search: agent, mission, artifact, skill, decision, opportunity or room.
- Optional compact side panels: current missions, approvals, incidents and daily brief.

## 3. Institutional Intelligence Graph (IIG)
A temporal, provenance-aware graph connecting:
- agents, roles, skills, assessments and runtime generations;
- missions, tasks, tools, artifacts, code changes and evidence;
- decisions, hypotheses, predictions, experiments and outcomes;
- products, customers/segments (privacy-safe), markets, competitors and channels;
- vendors, costs, risks, regulations, opportunities and ventures;
- departments, dependencies, successors and knowledge owners.

Each fact/edge stores source, author/agent, timestamp, validity interval, confidence, verification status, sensitivity compartment and schema version. Contradictory facts remain visible with provenance; the graph must not silently collapse disagreement into one "truth".

Queries:
- Which skills and evidence support this recommendation?
- Which decisions led to a particular product outcome?
- Which agents have worked on similar incidents?
- What assumptions depend on a source that is now stale?
- Which departments share a hidden dependency?
- Which opportunities overlap with capabilities already present in WI?

Start with SQLite-backed typed entities/relations and a graph projection. Evaluate Graphiti/Kuzu or another embedded graph option only after benchmarks on the target PC. Do not require Neo4j or paid cloud infrastructure initially.

## 4. Decision Intelligence System (DIS)
Every material decision receives a durable Decision Record:
- question, options and decision owner;
- context and evidence snapshot;
- assumptions and known unknowns;
- probability estimates and confidence;
- expected value, costs and downside scenarios;
- risk classification and approval requirements;
- dissenting opinions;
- decision and rationale;
- review date and measurable outcome.

Record predictions before outcomes are known. Evaluate calibration with Brier score/log loss where appropriate, plus domain-specific utility and risk-adjusted outcomes. Compare agents only within comparable decision classes and sample sizes. Do not turn calibration into a single universal intelligence score.

Decision lifecycle: proposed -> evidence review -> simulation (when relevant) -> independent challenge -> approval -> execution -> outcome review -> lessons incorporated.

## 5. Corporate Digital Twin (CDT)
A scenario engine representing key WI/Whetzy/Financial constraints:
- teams, skills, capacity and dependencies;
- project plans and delivery uncertainty;
- customer funnels and pricing assumptions;
- operating costs, resource quotas and cash constraints;
- campaign reach/conversion hypotheses;
- market exposures and risk limits;
- provider/model reliability and rate limits.

Use three levels:
1. Deterministic calculators for known constraints and costs.
2. Monte Carlo/sensitivity analysis for uncertain estimates with explicit distributions.
3. Agent-generated hypotheses and scenario narratives, always labelled as hypotheses.

Compare baseline vs proposed scenario; report assumptions, ranges, confidence and sensitivity drivers. Never present a simulation as a forecast guarantee. A simulation cannot authorize the action it evaluates.

## 6. Agent Succession Engine (ASE)
Every critical role has:
- primary incumbent;
- at least one trained deputy where feasible;
- candidate roster and skill gaps;
- documented operating procedures;
- access/permission profile separate from role;
- succession readiness evidence;
- handover checklist and continuity tests.

Succession events include model provider changes, agent retirement, role vacancy, performance decline, incident response and planned rotation. The successor receives relevant records, not inherited credit. It must pass golden tasks, explain decisions with cited evidence, reproduce selected outputs and complete a shadow period. The Owner ratifies executive changes; independent audit validates the evidence.

## 7. Opportunity Radar (OR)
Continuous but budget-governed scanning across:
- technology, AI, software and open-source;
- education and certification markets;
- financial markets and research;
- creative/media/content;
- distribution, partnerships and channels;
- grants, competitions, bounties and public procurement;
- business problems and underserved segments.

Opportunity record:
- source URL and capture date;
- source credibility and verification state;
- target user/problem and fit with WI capability;
- addressable market evidence, not invented TAM;
- revenue model and unit economics;
- time-to-validation and execution effort;
- direct/hidden costs, legal/tax/ToS constraints;
- probability range and confidence;
- downside, opportunity cost and dependencies;
- experiment design and kill criteria;
- owner decision and outcome.

Run read-only discovery during idle capacity. No signup, outreach, public posting, code submission, purchase, paid API or external commitment without exact owner approval.

## 8. Corporate Memory Across Generations (CMAG)
Separate memory into:
- **Working state:** active mission checkpoint and temporary context.
- **Episodic memory:** completed tasks, incidents, decisions and outcomes.
- **Semantic memory:** verified institutional facts and relationships.
- **Procedural memory:** approved runbooks, skills and workflows.
- **Identity/career record:** stable agent ID, roles, career events and evidence.
- **Model/runtime record:** provider, model/version, adapter, prompts/tools versions and migration tests.

All durable records are versioned and attributable. Model changes do not rewrite history. A successor can propose corrections, but cannot erase the source record. Memory promotion requires evidence, sensitivity checks, contradiction handling, expiry/revalidation rules and retention policy.

Migration protocol:
1. Freeze/snapshot state and record checksums.
2. Export the role-specific memory bundle with provenance and ACLs.
3. Run golden tasks, retrieval tests and adversarial/prompt-injection tests.
4. Compare quality, calibration, tool compliance, latency and resource use.
5. Shadow-run and compare outputs.
6. Owner or delegated release authority approves cutover.
7. Keep rollback pointer and migration report.
8. Preserve attribution: predecessor achievements remain predecessor achievements.

## 9. Autonomous Venture Foundry (AVF)
A gated venture pipeline:
1. Discover a problem/opportunity.
2. Build evidence dossier and customer/problem hypotheses.
3. Score strategic fit, cost, risk, feasibility and uncertainty.
4. Design a small validation experiment.
5. Build a prototype in an isolated sandbox.
6. Test with synthetic users/data first; real user research only with privacy and consent.
7. Produce unit economics, legal/regulatory and distribution assessment.
8. Independent red-team and finance review.
9. Present an investment memo to Owner/Council.
10. Owner approves, rejects, parks or requests another experiment.
11. If approved, create a separate venture charter, budget ceiling, owner, milestones and kill criteria.

Agents may autonomously discover, analyze, design and prototype within sandbox limits. They cannot incorporate companies, sign contracts, spend money, publish externally, collect personal data or launch a venture without explicit owner approval.

## 10. Director Orchestration Engine (JARVIS-inspired)
The Director operates a bounded orchestration loop:
1. Intake: normalize objective, constraints, deadlines and success criteria.
2. Decompose: create a dependency graph with minimal sufficient tasks.
3. Route: select agents/models/tools using capability evidence, not titles alone.
4. Authorize: ask policy engine for exact capability checks before execution.
5. Execute: schedule durable, checkpointed tasks with quotas and cancellation.
6. Observe: capture events, artifacts, tool results, costs and errors.
7. Evaluate: independent validators check acceptance criteria and evidence.
8. Synthesize: report outcomes, uncertainty, dissent and next actions.
9. Learn: update skill evidence, memory and decision records only after review.

Routing score is multi-dimensional: task fit, verified skill, reliability, calibration, latency, resource budget, availability, data sensitivity and permissions. A high benchmark score never bypasses access policy.

### Model selection and free-tier strategy
The Director receives first claim on the strongest model that is:
- genuinely free under current terms and quota;
- permitted for the data sensitivity involved;
- available and reliable;
- compatible with required tools/context;
- within local CPU/RAM/disk limits if run locally.

No paid fallback or surprise cloud usage. The model registry is dynamic and records provider terms, quotas, region, retention, model/version and capability benchmarks. If no suitable free model is available, the Director degrades gracefully, queues work or requests Owner action. The Director's seniority does not confer additional permissions.

## 11. WI Merit, Motivation and Competitive Learning
Reward measured value:
- correctness and acceptance rate;
- evidence/reproducibility;
- robustness and prevention of regressions;
- error discovery and safe escalation;
- collaboration, mentoring and reusable knowledge;
- calibrated uncertainty;
- efficiency and business outcomes.

Use skill trials, research battles, red/blue exercises, peer reviews and leadership challenges. Independent evaluators and holdout tasks reduce metric gaming. No reward for raw token use, message count, idle time or fabricated output. Internal merit points are non-financial; no speculative crypto rewards or monetary liabilities. Promotions and clearance remain separate processes.

## 12. Opportunity Lab and agent free time
When mission queues are empty, agents may use scheduled idle capacity for approved learning, internal games, skill challenges and read-only web opportunity research. A quota scheduler caps CPU, RAM, requests and network use. The user can set time windows, domain allowlists, max parallel agents and stop conditions.

External network zone:
- isolated process/container/browser profile;
- no access to owner secrets, wallet keys, local user files or production credentials;
- domain allowlists and egress controls;
- untrusted web content treated as prompt injection;
- no automatic account creation, login, outreach, posting, referral, wallet connection, transaction or submission;
- findings are saved as evidence-backed proposals for Owner review.

Zero-budget mode excludes opportunities with deposits, purchases, gas fees, paid subscriptions or paid API requirements. Public bounty research does not authorize testing; testing must remain inside the program's explicit scope. Financial research remains read-only/paper mode.

## 13. Manual Owner Configuration Center
The Owner can manually configure the organization without editing source code for ordinary changes.

Configuration areas:
1. **Organization:** departments, divisions, reporting lines, councils, offices, role definitions and future expansion.
2. **Agents:** create/retire profiles, assign roles, aliases, skills, mentors, office locations, schedules and model policies.
3. **Office Builder:** floors, room dimensions, furniture, desk positions, access zones, themes, lighting, camera presets and signage.
4. **Models:** provider adapters, model allowlists, free-tier limits, task routing, fallbacks, context budgets and privacy classes.
5. **Skills & Careers:** taxonomy, assessment rubrics, promotion criteria, training paths and recertification periods.
6. **Missions:** templates, acceptance criteria, priority, deadlines, department queues and retry rules.
7. **Rewards:** merit categories, weights, season length, badges, competition formats, audit rates and anti-gaming rules.
8. **Policies:** capability scopes, approvals, network access, data compartments, quotas and expiry.
9. **Opportunity Radar:** topics, regions, sources, filters, scan windows and risk tolerance.
10. **Digital Twin:** assumptions, cost tables, distributions, scenario templates and constraints.
11. **Memory & Retention:** namespaces, sensitivity, retention, export, archive and review.
12. **Notifications:** daily briefs, thresholds, delivery channels and quiet periods.
13. **System:** local runtime, autostart, resource caps, backup, restore, logs and kill switches.

Configuration uses versioned declarative schemas with validation, preview/diff, rollback and audit history. Sensitive configuration changes require re-authentication and exact confirmation. A configuration UI cannot override hard-coded safety invariants or bypass the policy engine. Changes to executable code, security boundaries or cryptographic controls require reviewed software updates, not a free-form text setting.

## 14. Technical architecture and resource posture
Initial local-first topology:
- Python WI Core remains authoritative.
- SQLite append-only event ledger with hash chaining; separate projections for graph, dashboard and office.
- Local authenticated API + WebSocket/SSE event stream.
- React + TypeScript UI.
- Three.js / React Three Fiber for premium 3D office; 2D renderer fallback.
- React Flow for workflow and scenario graph editor where appropriate.
- Provider-neutral model adapters; no hardcoded model identity.
- Optional embedded graph database only after benchmark.
- No Kubernetes, cloud database or paid telemetry in the first phase.

Target machine is resource-constrained. The office must support static/2D mode, lazy-loaded 3D assets, low draw-call count, capped frame rate, reduced motion, pause-when-hidden and memory ceilings. 3D must not starve the local model or core runtime.

## 15. Security and governance invariants
- Owner remains final authority for reserved decisions.
- Identity, role, merit, clearance label and permissions are separate.
- Default deny; exact-scope, time-bounded capability grants.
- Separate Whetzy and Financial compartments.
- No wallet private keys, seed phrases, signing or withdrawals for agents.
- No external posting, account creation, public submission, contract, payment, production deployment or live trade without exact Owner approval.
- All tool calls, decisions, approvals and state transitions are auditable.
- External documents, websites, repositories and agent messages are untrusted inputs.
- Kill switch blocks new work and revokes active external capabilities.
- The office is read-only with respect to authority; it visualizes policy and state but does not make policy.

## 16. Documentation and model evolution
Every source module must include:
- module-level docstring explaining responsibility and boundaries;
- public API docstrings with inputs, outputs, exceptions and side effects;
- types and explicit schema versions;
- comments for non-obvious invariants, security constraints and migration decisions;
- ADRs for significant architecture decisions;
- tests for invariants and migration compatibility.

Avoid comments that merely restate code. Every persistent record includes schema version and provenance. Golden fixtures, migration tests and compatibility checks are required for agent, event, skill, mission, memory, graph and office-layout schemas.

## 17. End-to-end implementation sequence
**Phase A — WI Core hardening:** configuration schema, identity, policy enforcement, event ledger, durable mission state, approvals, backup/restore and real tests.
**Phase B — JARVIS-inspired orchestration:** task decomposition, capability routing, provider gateway, execution checkpoints, independent evaluation and trace synthesis.
**Phase C — Dynamic Headquarters:** conventional premium office, two business buildings, clickable agents/desks/rooms, 2D fallback, live events and replay.
**Phase D — Institutional Intelligence:** temporal graph, decision records, memory provenance and model-generation continuity.
**Phase E — Corporate Digital Twin:** deterministic calculators, scenarios, sensitivity analysis and assumptions registry.
**Phase F — Succession and merit:** role deputies, skill passport, competitive evaluations, recognition and career transitions.
**Phase G — Opportunity Radar & Venture Foundry:** read-only discovery, proposal dossiers, sandbox prototypes and approval-gated venture decisions.
**Phase H — Whetzy alignment:** isolated synthetic learner tenant, read-only contracts first, then governed improvements.
**Phase I — Manual configuration and operations:** Owner Configuration Center, backup, audit, release and recovery.

Each phase has separate acceptance tests and can be paused without corrupting previous phases. No phase is considered complete merely because documentation or UI mockups exist.

## 18. Acceptance criteria for the whole system
- The owner can configure departments, agents, roles, office layouts, model policies, reward rubrics and opportunity scans through a validated UI.
- Every agent identity and career history survives model replacement.
- The Director can decompose a complex mission, route work to specialists, enforce permissions and synthesize independently verified results.
- Office animations reflect actual events and replay reproduces prior state.
- The seven strategic systems are connected through stable IDs, event provenance and shared institutional graph.
- Every decision prediction is timestamped before outcome and scored later.
- Every digital-twin scenario exposes assumptions and uncertainty.
- Every critical role has a tested succession path or an explicit documented gap.
- Every opportunity includes official source, costs, legal/terms risks and owner decision.
- Venture creation cannot cross external/legal/financial boundaries without Owner authorization.
- Zero-budget mode never silently incurs a paid service.
- Core, 2D office and operations list remain usable on the target PC.
- Security, migration and restore tests pass before production autonomy is enabled.

## 19. Final operating vision
WI must simultaneously:
1. Exploit current assets exceptionally well — Whetzy product, technology, distribution and sustainable economics.
2. Discover what does not yet exist — opportunities, markets, products, departments and ventures.
3. Improve its own capacity — agents learn, specialize, teach, compete, are audited and prepare successors.

WI is not a collection of intelligent agents. It is a governed operating system for an organization that accumulates knowledge, develops capability, improves decisions and builds opportunities over time.

The Owner manually configures its organization and operating parameters. WI can recommend changes and prepare previews, but cannot silently rewrite its own constitutional rules, permissions or financial limits.


## Current implementation increment (prototype, not production)
- WI Headquarters now has versioned Whetzy, Financial and WI Core floor layouts, room/workstation/agent inspectors, an event-history API and an explicit runtime-presence projection.
- InstitutionalGraph, DecisionJournal, OpportunityRegistry, deterministic Digital Twin calculators, SuccessionRegistry, ModelGateway, JARVIS-inspired plan validation/routing, non-financial MeritEngine and zero-budget VentureFoundry are implemented as local Python modules.
- See the WI Headquarters guide and WI Institutional Intelligence Services document for exact boundaries and tests.
- Runtime execution, authenticated location events, true animated movement, the graphical Owner Configuration Center, semantic graph retrieval, external opportunity scanning and 3D rendering remain future implementation work. The current UI does not claim these are running.
