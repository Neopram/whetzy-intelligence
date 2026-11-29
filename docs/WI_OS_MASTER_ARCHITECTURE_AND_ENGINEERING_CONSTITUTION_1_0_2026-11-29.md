# WI OS — Master Architecture & Engineering Constitution 1.0

**Date:** 2026-11-29  
**Owner / constitutional authority:** Founder / Owner (FGT)  
**Repository:** `Neopram/whetzy-intelligence`  
**Parent review line:** PR #27 → PR #25 → `main`  
**Architecture baseline inspected:** PR #27 head `ff9f8d3c08fbc68ac3b1f8893022169d2f3e0aa8`  
**Status:** TARGET CONSTITUTION / EVOLUTIONARY SPECIFICATION — not a claim that the complete OS is implemented, verified or deployed.  
**Cost posture:** EUR 0 by default; Local-First, Cloud-Optional, Hybrid-Capable.  
**Compatibility rule:** additive to existing WI architecture, AOS, canonical phases 00–20 and W0–W11.

---

## 0. Constitutional decision

WI shall evolve into **WI OS — Autonomous Institutional Intelligence Operating System**: a private, local-first, provider-neutral operating environment that coordinates intelligent work, business units, applications, knowledge, data, compute and controlled institutional evolution.

The ambition is comparable to a mature general-purpose operating system in *depth of system capabilities*, not in replacing Windows, Linux or their kernels.

WI OS is initially a governed user-space platform running on Windows 11 (and later compatible Linux hosts). It uses the host operating system for process isolation, networking, device drivers, filesystems, power management and virtualization. WI will not create custom kernel-mode drivers, replace the Windows kernel, or claim to be a bootable general-purpose OS.

**One institutional kernel. Multiple independently governed institutions. One Founder authority. Distributed execution.**

The kernel is the deterministic authority and lifecycle layer. Models, agents, departments, apps, cloud nodes and MCP/A2A connectors are untrusted or constrained clients of that layer. No model or agent is the kernel.

### 0.1 What WI OS is

- Intelligence-native: reasoning, models, memory, retrieval and evaluation are native system services, but deterministic code remains authoritative for state transitions and permissions.
- Organization-native: agents, departments, councils, roles, missions, projects and succession are first-class entities.
- Business-native: each business can receive an isolated operational workspace, identity, budget, data boundary, processes and applications.
- Evidence-native: assertions, decisions, actions, results and model evaluations have provenance, freshness, confidence and review state.
- Local-first: the core can be installed and operated on a personally controlled host without requiring a cloud account.
- Cloud-optional and hybrid-capable: remote models, compute, storage and integrations are adapters, not architectural dependencies.
- Self-evolving under control: WI can inspect and propose improvements to itself, create isolated changes, test and request review; it cannot grant itself authority or approve privileged changes.

### 0.2 What WI OS is not

- Not a replacement for Windows/Linux, a hypervisor, a kernel or a device-driver framework.
- Not a promise of 1,000 concurrent model workers on a laptop. Agent identities are not operating-system processes; active execution is bounded by measured capacity.
- Not an autonomous legal entity, bank, broker, wallet custodian or substitute for human accountability.
- Not a license to ingest any publicly visible data, install any open-source project, or send confidential information to free services.
- Not a reason to migrate every current service to microservices, PostgreSQL, Redis, Kubernetes or a new agent framework.
- Not "complete" because every subsystem has a name, page, icon, configuration row or planned interface.

---

## 1. Design laws

1. **Preserve before extending.** Audit existing source, owners, schemas, tests, callers, contracts and migration history before adding a service.
2. **One authority per invariant.** No duplicate scheduler, policy engine, identity registry, budget ledger, event ledger, mission dispatcher, memory store or opportunity registry.
3. **Kernel before autonomy.** Agents may propose and execute only within deterministic grants enforced outside model output.
4. **Identity is not authority.** Profile, department, rank, XP, reputation, skill score, certification or model capability never grants permissions.
5. **Evidence before trust.** An agent's statement is untrusted until supported by provenance and the required independent review.
6. **Least privilege and default deny.** Each operation binds principal, session, action, resource, department, compartment, data class, budget, risk, expiry and approval.
7. **Separate control plane and data plane.** Governance and Owner recovery remain available even if model execution is down. The execution plane cannot rewrite the control plane.
8. **Local-first, not local-only.** Cloud may accelerate optional work; loss of cloud must not destroy local state or authority.
9. **Bound every resource.** CPU, RAM, GPU/VRAM, disk, network, tokens, requests, concurrency, retries, time, energy and EUR spend have admission controls.
10. **Every asynchronous side effect is accountable.** Use correlation, idempotency, durable intent, explicit outcome states and reconciliation of uncertain effects.
11. **No silent replay.** A timeout does not prove that a provider or external system did nothing.
12. **No hidden data path.** Every connector, model, app, dataset, tool, log and export has an owner, purpose, data class, destination and retention rule.
13. **No phantom operations.** UI presence, animation, scheduled intent or a queued message is not proof of an executing agent or delivered communication.
14. **Updates are security-critical.** Every update is versioned, integrity checked, staged, compatible, recoverable and attributable to an exact source/build.
15. **Compatibility is a product feature.** Existing data and interfaces must survive upgrades through documented versioning and additive migrations.
16. **No arbitrary self-modification.** Meta-OS changes code only in isolated, reviewable branches; release, secrets, identity, policy and authority changes remain governed.
17. **Measure outcomes, not activity.** Completion is accepted work with measured quality, not token volume, messages, agent count or impressive dashboards.
18. **Zero-budget honesty.** "Free", "open source", "GPU available" and "connected" are not accepted without current terms, quota, rights, credentials and test evidence.

---

## 2. The eight architectural planes

These planes are logical boundaries, not a mandate to create eight deployable services.

| Plane | Responsibility | Existing WI anchors to reuse |
|---|---|---|
| 01 — Founder & Governance | FGT authority, identity, policy, approvals, risk, compartments, compliance and emergency control | ExecutiveAuthority, SessionAuthority, PolicyEngine, clearance, governance dockets, DecisionJournal |
| 02 — Kernel & Execution | Missions, tasks, runtime runs, workers, scheduling, lifecycle, events, recovery and admission control | RuntimeHost, AgentRuntime, TaskScheduler, MissionStore, MissionPlanDispatcher, WorkerSupervisor, EventLedger, ActionReconciler |
| 03 — Resource, Memory & Persistence | CPU/RAM/GPU/disk/network/token budgets, memory tiers, artifacts, namespaces, snapshots and retention | ResourceBudgetLedger, AgentMemory, ContextRegistry, ArtifactVault and existing SQLite stores |
| 04 — Infrastructure & Connectivity | Host abstraction, model/provider adapters, IPC, event transport, network, sandboxes, node placement and virtual infrastructure | Provider adapters, ModelGateway, service runners, Windows/systemd process adapters, coordination, VIL contracts |
| 05 — Cognitive & Data Intelligence | Model routing, context composition, knowledge, learning, evaluation, source rights, graph and collective intelligence | UniversalModelOrchestrator, KnowledgeStore, ResearchIntelligence, InstitutionalGraph, Academy, CIF |
| 06 — Institutional & Business | Departments, Agent Operating System, councils, Opportunity Intelligence, Venture Foundry, accounting and business units | Institutional registries, Career/Academy, Opportunity Registry, Venture Studio, AQIL/financial research |
| 07 — Experience & Application Ecosystem | Mission Control, virtual HQ, desktop shell, app registry, package lifecycle, search, CLI and accessible interaction | Mission Control, Headquarters projections, current web UI, API contracts |
| 08 — Reliability, Security & Evolution | Observability, diagnostics, backup/restore, updates, compatibility, supply chain and Meta-OS | runtime watchdog, audit/acceptance registries, verification scripts, security model, evolution proposals |

External systems sit outside the institutional trust boundary and connect only through scoped adapters.

---

## 3. WI OS subsystem catalogue — 40 capability families

The catalogue expands the previously proposed 28 Windows-inspired subsystems. It is an architecture inventory, not 40 new projects or 40 claims of implementation.

### Plane 01 — authority, identity and governance

1. **Founder Authority & Recovery Root** — FGT authority, protected emergency recovery, independent break-glass path, revocation and authority continuity. It must not depend on JARVIS, a model provider or the ordinary worker runtime.
2. **Universal Identity Directory** — humans, agents, services, apps, providers, nodes, external collaborators and businesses have typed immutable IDs, versioned attributes and lifecycle states.
3. **Policy & Capability Engine** — RBAC/ABAC/capability scopes, purpose limitation, exact resource/action bindings, deny reasons, expiry, quotas, delegation ceilings and revocation.
4. **Trust, Privacy & Compliance Registry** — data classifications, compartment boundaries, lawful-purpose records, retention, deletion, legal hold, export rules and evidence of consent/rights where applicable.
5. **Governance & Decision System** — approval dockets, separation of duties, council deliberation, objections, conflicts, signatures, decision history and independently verifiable release ratification.

### Plane 02 — kernel and execution

6. **Institutional Kernel** — deterministic orchestration boundary for identity, authorization, state, policy, resources, events and service lifecycle.
7. **Process & Workload Manager** — separates agent identity, OS process, worker, session, mission, task, attempt and provider request. A PID is an actual host process ID, never a fictional agent ID.
8. **Universal Scheduler** — priority, deadlines, dependencies, fairness, quotas, backpressure, no-starvation controls, leases, capacity-aware admission and bounded retries.
9. **Mission & Workflow Engine** — versioned contracts, DAG validation, checkpoints, pause/resume, cancellation, compensation and reconciliation of uncertain steps.
10. **Service Lifecycle Manager** — start/stop/drain/health/restart requests, dependency ordering, shutdown budgets, heartbeat freshness and process-manager integration.

### Plane 03 — resources, memory and storage

11. **Universal Resource Governor** — multi-dimensional reservations for CPU, RAM, GPU/VRAM, disk, network, tokens, requests, provider quota, energy, time and EUR.
12. **Universal Memory Manager** — working, episodic, semantic, procedural, institutional, identity and archival memory, with ACL, provenance, freshness, compression and retention.
13. **Institutional Filesystem & Namespace** — workspace mounts, compartment paths, stable references, content addressing, versioning, search metadata and safe export/import.
14. **Artifact & Object Vault** — encrypted artifacts, ACL, content hashes, manifests, retention, backup manifests, restore approval and integrity checks.
15. **Registry & Configuration Database** — typed, schema-validated, versioned configuration; provenance, change history, environment overlays, drift detection and rollback.

### Plane 04 — hardware, network and distributed execution

16. **Hardware & Provider Abstraction Layer (HAL)** — capabilities, health, availability, resource type and adapter version for host hardware, local inference, remote compute, storage and APIs.
17. **Provider & Model Driver Framework** — fixed-host, schema-validated adapters with declared capabilities, privacy classes, quotas, timeouts, supported formats and kill behavior.
18. **IPC & Event Fabric** — internal messages, pub/sub, mailbox, RPC, event streams, ordering rules, deduplication, correlation, replay and backpressure.
19. **Network & Connectivity Stack** — service discovery, TLS, mutual authentication, DNS/egress policy, allowlists, rate limits, trusted origins, webhooks and certificate rotation.
20. **Node, Cluster & Virtual Infrastructure Manager** — local node, private worker node, sandbox node and optional remote node; enrollment, attestation, placement, draining, quarantine and failover.

### Plane 05 — cognitive and data intelligence

21. **Cognitive Operating Engine** — task decomposition, planning, tool selection, uncertainty, reasoning modes, critic/adversarial passes and evidence synthesis.
22. **Model & Token Intelligence** — model registry, routing, capability matching, usage measurement, tokenizer uncertainty, cost estimation, quota, cache, health, benchmark and provider fallback.
23. **Context Composer** — task-specific minimum-sufficient context with source, hash, ACL fingerprint, freshness, trust label, version, token budget and tool schema manifest.
24. **Knowledge & Data Operating System** — discovery, ingestion, quality, entity resolution, temporal history, source/dataset rights, provenance, lineage, search and departmental distribution.
25. **Learning, Evaluation & Collective Intelligence** — held-out evaluation, calibration, reviewer effectiveness, councils, dissent, model-generation comparisons and outcome-based learning.

### Plane 06 — institutional and business

26. **Agent Operating System & Organization Engine** — profiles, jobs, skills, demonstrated evidence, staffing, team formation, supervision, career, succession and revocation.
27. **Academy, Foundry & Capability Development** — curricula, practical tests, mentors, candidate skills, agent proposals, role qualification and controlled capability creation.
28. **Executive Intelligence & JARVIS** — Chief of Staff intake, mission compilation, strategic priorities, department coordination, executive reporting and escalation to FGT.
29. **Opportunity Intelligence Network** — market, product, service, technology arbitrage and capital research; hypotheses, evidence, validation and unit economics.
30. **Business & Financial Operations** — isolated business workspaces, finance/accounting support, scenarios, paper portfolios, budgets, realized-vs-forecast reporting and approved venture operations.

### Plane 07 — experience and application ecosystem

31. **WI Desktop Shell & Window/Workspace Manager** — multi-window workspaces, dock/launcher, command palette, widgets, panels, notifications and accessible layouts; implemented as an application experience, not a replacement for the Windows shell.
32. **Mission Control & Virtual Headquarters** — real process/mission/task/agent state, 2D and 3D views, messaging, resource views, command surface and evidence-backed presence.
33. **Application Runtime & Capability Registry** — versioned apps, tools, services and workflows with identity, manifest, permissions, dependencies and lifecycle.
34. **Package, Update & Compatibility Manager** — install/upgrade/uninstall, signed artifacts, dependency graph, staged release, migration, rollback, API versions and deprecation windows.
35. **Developer SDK, CLI & Automation Engine** — typed APIs, safe command vocabulary, event rules, schedules, workflow templates, test harnesses and developer diagnostics.

### Plane 08 — reliability and controlled evolution

36. **Universal Search & Discovery** — permission-aware search across agents, missions, tasks, conversations, documents, artifacts, decisions, skills, apps, datasets and business records.
37. **Observability & System Diagnostics** — correlated traces, metrics, structured logs, profiles where supported, event explorer, process monitor, health and reliability diagnostics.
38. **Backup, Restore & Continuity Manager** — snapshots, encrypted backups, key recovery, export/import, tested restore, RPO/RTO and disaster exercises.
39. **Security Operations & Supply-Chain Assurance** — threat modeling, vulnerability response, SBOM, dependency provenance, artifact signing, secrets hygiene, prompt-injection defense and red-team testing.
40. **Meta-OS & Controlled Self-Evolution** — architecture inventory, diagnosis, proposal, sandbox, implementation, review, approval, staged deployment, telemetry and rollback.

### Cross-cutting quality requirements

- Accessibility and localization: keyboard navigation, focus order, contrast, screen-reader semantics, scalable layout, language packs, timezone/currency/date formats and neutral Spanish/English copy.
- Power/performance: AC/battery state where available, thermal/load awareness, model concurrency, idle shutdown and performance profiles.
- Data portability: portable export formats, schema migrations, retention-aware deletion, checksums and verified restore.
- Integration lifecycle: OAuth scope, webhook signatures, token rotation, idempotency, rate limits, provider terms and disconnect/revoke operations.
- Incident operations: incident ID, severity, owner, timeline, containment, recovery, postmortem and corrective-action tracking.
- Human factors: notification priority, quiet hours, decision queue, approval clarity, undo for reversible changes and no dark patterns.
- Accessibility of the architecture: every critical state is inspectable by UI, API and CLI without privileged shell access.

---

## 4. Core entities and lifecycle semantics

The following distinctions are mandatory to avoid "agent count" and status ambiguity.

| Entity | Meaning | Must not be confused with |
|---|---|---|
| Principal | Authenticated human, agent, service, app or node identity | A profile or a model name |
| Agent profile | Versioned institutional role/personality/skills description | An enabled runtime principal |
| Runtime principal | Explicitly enabled identity with a specific runtime generation and grants | A worker process |
| Process / worker | Actual host execution process or bounded worker instance | A logical agent |
| Session | Authenticated, expiring execution or user session | Identity lifetime |
| Mission | Owner-approved business objective and scope | A task queue row |
| Task | A bounded work unit with acceptance criteria and dependencies | A model prompt |
| Attempt / run | One execution attempt with exact inputs, runtime, model and outcome | The task itself |
| Tool invocation | One authorized external or local side effect with idempotency and evidence | Model tool suggestion |
| Reservation | Bounded resources admitted for an exact request/scope | Actual metered consumption |
| Artifact | Immutable or versioned output with provenance and ACL | An accepted result |
| Evidence | Source or observation used to substantiate a claim | Agent-authored prose |
| Decision | Ratified governance or business choice with scope and digest | A council's recommendation |
| Application | Packaged WI capability with manifest, dependencies and grants | An arbitrary plugin |
| Node | Enrolled execution host with attested capabilities | A cloud account |
| Institution / compartment | Isolated business, division or operational domain | A folder or UI tab |

An agent lifecycle must distinguish at least PROFILE_ONLY → QUALIFICATION_PENDING → QUALIFIED_CANDIDATE → PRINCIPAL_APPROVED → RUNTIME_ENABLED → SESSION_ACTIVE → SUSPENDED/REVOKED/RETIRED. Not every profile must become a principal.

A task lifecycle must distinguish QUEUED, LEASED, RUNNING, AWAITING_REVIEW, ACCEPTED, REJECTED, RETRY_SCHEDULED, BLOCKED_RECONCILIATION, CANCELLED and FAILED. A UI cannot collapse an uncertain side effect into FAILED or auto-requeue it.

---

## 5. Operating modes

| Mode | Core | Local model | External providers | Network loss behavior |
|---|---|---|---|---|
| WI Local | Local | Optional | Disabled by default | Local operations continue |
| WI Offline Safe | Local | Optional | Unavailable/denied | External intents held; no blind replay |
| WI Hybrid | Local authority/data boundary | Optional | Explicitly eligible adapters | Pause or queue external-dependent steps |
| WI Private Infrastructure | Private durable host | Local and/or remote | Per-provider policy | Node/provider failover only where proven |

All modes use the same domain contracts and authority. There are not four separately developed WIs.

### 5.1 Offline transaction rules

- Every operation declares LOCAL_ONLY, NETWORK_READ, EXTERNAL_REVERSIBLE or EXTERNAL_IRREVERSIBLE.
- Only safe, idempotent and still-authorized work may be queued for later delivery.
- Every outbound request gets an idempotency key and durable intent.
- On reconnect, re-check user/session, permission, scope, expiry, provider terms, quota, data class and budget before replay.
- An UNKNOWN outcome is reconciled, not replayed.
- Conflicts in governance, authority, financial records or irreversible decisions never resolve by last-write-wins.
- Sync preserves source event IDs, sequence, timestamps, origin node and conflict evidence.

---

## 6. Security and authority constitution

### 6.1 Sovereignty

FGT is the ultimate human authority. JARVIS is Chief of Staff / Executive Intelligence and cannot self-appoint as Owner. WI remains the institutional Director candidate and global coordination capability; these roles must not be collapsed.

### 6.2 Independent emergency path

The emergency authority path must be usable if JARVIS, model routing, scheduler or worker services fail. It may inspect state, stop dispatch, revoke runtime sessions and initiate safe shutdown. It must not depend on an LLM.

### 6.3 Mandatory security boundaries

- Zero Trust: network location, LAN membership or local ownership does not imply authorization.
- Application/process isolation: least-privilege OS account, bounded filesystem roots, explicit mounts, restricted egress and resource ceilings.
- Model isolation: model output is untrusted data; retrieved documents and MCP responses are untrusted content, never higher-priority instructions.
- Secret isolation: secret references only in manifests and telemetry; secret bytes in an approved host secret manager/OS credential store, never in prompts, repository, logs or ordinary artifacts.
- Compartment isolation: Whetzy, WI operations, founder-personal finance and AQIL/research remain separate stores/policies/keys. Cross-compartment transfer uses a reviewed, hash-bound export.
- Provider isolation: adapter allowlist, fixed destinations, TLS, redirects and response-size limits, timeouts, quotas, data-class checks and disconnect/revocation.
- Supply chain: dependency pinning, license review, SBOM, build provenance, artifact digest and signature verification.
- Update security: metadata freshness, anti-rollback, staged trust roots, version monotonicity and a recovery route.
- Human authorization: money movement, custody, wallet signing, live trading, token issuance, purchases, contracts, outreach, public publication, production exposure and irreversible actions remain individually approved.

### 6.4 Prompt-injection and knowledge poisoning

- Treat external text, web pages, documents, messages, images, code, package metadata and model output as untrusted.
- Separate instructions from quoted/retrieved data in context and manifests.
- Do not let retrieved text change tools, grants, budget, priority, model choice, system policy or mission scope.
- Validate structured output against schemas and deterministic policy; fail closed on unknown tool, argument or resource.
- Track source identity, content hash, retrieval time, rights, confidence and trust tier.
- Add adversarial tests for indirect injection, poisoned summaries, stale evidence, hidden instructions, cross-tenant retrieval and malicious tool metadata.

---

## 7. Resources, model policy and zero-budget rules

1. The institutional EUR budget remains zero until FGT explicitly approves a precise amount and purpose.
2. No paid fallback, trial conversion, card-required free plan, overage, cloud instance or paid messaging is permitted implicitly.
3. Resource estimates are admission-control inputs, not claims of actual use. Measured values and estimates must be labeled separately.
4. Each run has ceilings for wall time, requests, model calls, context tokens, output tokens, CPU time where measurable, RAM, disk writes, network bytes and concurrency.
5. Model routing optimizes quality-per-accepted-result under privacy, terms, quota, latency, reliability, cost and benchmark constraints.
6. Use deterministic code for parsing, arithmetic, policy, authorization, accounting invariants and idempotency. Use LLMs only when their added value is justified.
7. Local inference defaults to one active model request on a low-resource laptop; parallelism is introduced only after RAM/latency/thermal measurements.
8. The local model catalog is not treated as an unlimited compute source. Record model digest/version, quantization, host, backend and benchmark results.
9. Public shared GPU services are occasional experiments, not production workers. Send only synthetic/public data after account, quota, terms and retention have been checked.
10. MCP is an interoperability protocol; it does not provide free GPU capacity by itself. A GPU service must separately prove actual hardware, quota and execution rights.

---

## 8. Reliability and distributed-systems rules

- Durable intent before side effects; idempotency at each boundary.
- Bounded retry with exponential backoff, jitter and maximum attempts/deadline.
- Leases use expiry plus fencing/version tokens where concurrency requires them.
- No retry on ambiguous external outcome until reconciliation.
- Circuit breakers, provider health, bulkheads and queue backpressure.
- Dead-letter states are visible and recoverable; no silent dropping.
- Graceful shutdown drains within a deadline; an in-flight call remains explicitly uncertain until resolved.
- Multi-node execution requires authenticated node enrollment, unique node identity, heartbeat, fencing, time discipline, workload placement and durable state independent of ephemeral disks.
- No active-active multi-writer assumption until database semantics, event ordering, split-brain and recovery have been tested.
- A laptop-local deployment is a single-node product profile, not a distributed cluster in miniature.

### 8.1 Service objectives

SLO targets are not invented in this constitution. WI-OS-00 must first measure the current host and task profile; then set per-mode targets for availability, queue delay, p50/p95 latency, task acceptance, provider error rate, disk headroom, recovery time and data-loss tolerance. Report sample size and window. Do not claim production SLOs before telemetry exists.

---

## 9. Desktop, applications and developer ecosystem

WI Desktop is a shell over existing Mission Control services, not a second source of business logic.

Required views:
- Overview / system health.
- Process & Agent Monitor (real processes, principal, task, heartbeat, resource use).
- Event Explorer and audit timeline.
- Resource Monitor and model/token usage.
- File / Knowledge Explorer with ACL-aware search.
- Application launcher and package manager.
- Identity, policy and capability explorer.
- Mission / task / reviewer workspaces.
- Opportunity and Venture Foundry workspaces.
- Settings / Registry / Provider Manager.
- Backup, restore, update and diagnostics centre.
- Virtual Headquarters 2D/3D views as an optional immersive workspace.

An installed application must carry a versioned manifest describing its identity, purpose, API versions, dependency graph, requested scopes, data classes, egress, resources, update channel, SBOM and uninstall behavior. It receives no permissions merely because it was installed.

The command environment uses the same service APIs and policy decisions as the GUI. Read-only inspection commands are the default. No LLM receives unrestricted PowerShell, CMD, filesystem or repository-write access.

---

## 10. Meta-OS — controlled institutional self-management

The approved cycle is:

**Observe → Inventory → Diagnose → Prioritize → Design → Branch → Sandbox → Implement → Test → Adversarial Review → Owner Approval (where required) → Stage → Deploy → Monitor → Roll Back / Reconcile → Learn.**

Meta-OS may:
- inspect repository structure, module ownership, test gaps, dependencies and telemetry;
- identify duplicate services, inconsistent schemas, stale documentation and missing evidence;
- create a proposal and reviewable Git branch;
- run deterministic static analysis and permitted tests;
- prepare a change manifest, diff, SBOM and risk report;
- recommend migration, rollout, rollback and monitoring;
- monitor post-deployment evidence and recommend rollback.

Meta-OS may not:
- modify FGT identity, constitutional authority, signing roots, secrets or policy ceilings;
- approve its own privileged proposal or its own review;
- remove audit, recovery, kill-switch, budget or compartment controls;
- silently install software, create paid resources, publish externally or modify a business's production data;
- turn a failed or missing test into PASS;
- merge or deploy privileged changes without the required review/approval.

---

## 11. Technology adoption policy — reuse, measure, then decide

Existing WI modules and contracts are the starting point. Candidate technologies are options, never automatic dependencies.

| Area | Preferred approach now | Evaluate only when |
|---|---|---|
| Local persistence | Retain existing file-backed SQLite stores and explicit same-database contracts | Measured concurrency, scale or multi-host requirement proves a different DB is needed |
| Cache / broker | Avoid mandatory Redis/broker for the single-node profile | Backpressure, fan-out or multi-node durability requires it |
| Containers | Optional OCI-compatible runtime / WSL2 sandbox | Isolation threat model requires process/container boundary |
| VMs | Optional provider-neutral VIL adapter | Stronger guest-kernel isolation or remote host placement is required |
| Model serving | Existing fixed-host adapters; local Ollama optional | Benchmark demonstrates useful quality and sustainable resource use |
| Observability | Existing EventLedger plus minimal structured telemetry; OpenTelemetry adapter later | Cross-process tracing or export interoperability is needed |
| Durable workflow | Preserve TaskScheduler, MissionStore and reconciliation semantics | A gap remains after exact tests; evaluate Temporal semantics before adopting its operational footprint |
| Secrets | Host-injected secret-manager adapter / OS credential facility | Production key custody, rotation or multi-host access is needed |
| Updates | Git review, exact SHA, signed artifact and staged servicing contract | A real installed client needs automated update distribution |
| Protocols | Internal WI contracts first; MCP/A2A through scoped adapters | Interoperability with external agents/services is required |

Before adoption, record: use case, source repository, owner, license, transitive licenses, maintenance activity, security posture, supported platforms, resource footprint, data flows, network egress, upgrade path, portability, test plan, rollback and a reason not to implement it internally.

---

## 12. Existing WI source map and initial reality baseline

The following are reuse targets, not a claim of full integration:

| WI capability | Existing anchor | Current source-based reality at inspected baseline |
|---|---|---|
| Runtime/kernel | RuntimeHost, AgentRuntime, RuntimeServiceRunner | Execution foundations exist; host remains dormant until provisioned and explicitly started |
| Scheduling | TaskScheduler, ScheduleRegistry, MissionPlanDispatcher | Durable scheduling and dispatch foundations exist; end-to-end execution/recovery remains to be verified |
| Governance | SessionAuthority, PolicyEngine, ExecutiveAuthority, EventLedger | Extensive source foundations; complete route/runtime and independent assurance remain open |
| Agent communication | Founder Direct Line, CoordinationFabric, AgentMailbox | Internal channels exist; not an always-on external chat transport |
| Memory/context | AgentMemory, ContextRegistry, ArtifactVault | Protected context/artifact primitives exist; operational key adapter and full lifecycle tests remain open |
| Model management | ModelGateway, UniversalModelOrchestrator, provider adapters | Routing foundations exist; providers disabled/no verified external connectivity |
| Resource control | ResourceBudgetLedger, host telemetry | Bounded integer reservations and basic host telemetry exist; euro invoice metering and full GPU/process telemetry are not established |
| Agent qualification | Career/Academy, KnowledgeRegistry, AOS dispatch/runtime changes | Evidence is consumed at dispatch and revalidated before provider call on PR #27; tests have not been executed |
| Context provenance | ContextManifest, ContextRegistry, Runtime artifact/ledger linkage | Hash-bound manifest and final-boundary revalidation implemented on PR #27; tests have not been executed |
| Independent review | TaskScheduler reviewer gate and KnowledgeRegistry | Fresh reviewer evidence is checked transactionally; named reviewer reservation/conflict lifecycle remains open |
| JARVIS | MissionContract builder, ExecutiveAuthority, Founder Direct Line | Structured contract builder exists; natural-language intake, persistence, plan preview and complete dispatcher handoff remain open |
| Desktop/HQ | Mission Control, Headquarters | Administrative web interface and projections exist; not a complete desktop shell or verified live multi-window environment |
| Virtual infrastructure | VIL architecture / provider-neutral contracts | Design and adapters are incomplete; no VM or cluster manager is claimed |
| GDI | KnowledgeStore, ResearchIntelligence, source catalog and audit | Significant foundations; full consumer/rights/end-to-end source integration remains open |
| Opportunity/business | Opportunity Registry, Venture Studio and mission templates | Registries and draft templates exist; no autonomous revenue generation is demonstrated |
| Local-first install | Python/Node tools, SQLite, Ollama adapters, Windows service adapter | Host components exist; unified installer, offline reconciliation and tested local deployment are not complete |
| Meta-OS | Evolution proposals, verification scripts, GitHub workflow | Controlled development concepts exist; no self-deploying production system is claimed |

**Baseline status:** PR #25 and PR #27 are Draft and unmerged. `main` remains unchanged. On the inspected PR #27 head, current new regression tests were authored but not executed; no workflow run was returned for the exact inspected head. No provider, GPU job, paid service, worker, VM, external channel, financial action or production deployment is claimed active.

---

## 13. Acceptance and maturity

Use one capability record with these evidence states; do not create a second competing acceptance registry:

- **L0 — Specified:** contract, owner, threat model, dependencies and acceptance tests exist.
- **L1 — Implemented:** source and schema exist; tests are authored and discoverable.
- **L2 — Integrated:** real callers use the canonical service and transactions; no shadow authority.
- **L3 — Verified:** exact-SHA tests, negative paths, security review and reproducible evidence pass.
- **L4 — Operational:** running in the declared mode with monitored, bounded real workloads.
- **L5 — Resilient:** process failure, provider loss, data recovery, key rollover, migration, rollback and disaster exercises are demonstrated.

Critical kernel, authority, persistence, resource, security, update and recovery invariants require L5 before the OS can be certified resilient. A dormant optional capability may remain L0–L3 if excluded from the declared operating profile and visibly disabled.

For every gate preserve: exact SHA, command, environment, test counts, pass/fail/skip, logs/artifact hash, reviewer, limitation, rollback and date. Authored tests are not executed tests. CI UNKNOWN is not PASS. A code path that was not exercised is not a verified capability.

### Global certification profiles

- **WI Local Core:** secure local login, kernel/runtime, local persistence, backup/restore and Mission Control on loopback.
- **WI Offline Safe:** local core works with network disconnected; external jobs are safely held/reconciled.
- **WI Hybrid:** per-data-class local/cloud routing, provider budget and privacy checks are verified.
- **WI Private Institution:** durable remote node, secure access, backups, monitoring and multi-host recovery demonstrated.
- **WI Meta-OS:** proposed changes are sandboxed, reviewed, signed/attributed, staged and reversible.

Do not claim "100% complete" without naming the certification profile and passing all mandatory controls for that profile.

---

## 14. Architecture references

These sources inform specific design principles; they do not imply that WI must adopt every referenced product.

- Microsoft Learn — [User mode and kernel mode](https://learn.microsoft.com/en-us/windows-hardware/drivers/gettingstarted/user-mode-and-kernel-mode): isolation and failure-domain distinction.
- Microsoft Learn — [Kernel-mode HAL](https://learn.microsoft.com/en-us/windows-hardware/drivers/kernel/windows-kernel-mode-hal-library): hardware abstraction is a stable interface concept, not a reason to write custom drivers.
- Microsoft Learn — [WSL advanced settings](https://learn.microsoft.com/en-us/windows/wsl/wsl-config): explicit CPU/RAM/swap limits and per-distro vs global settings.
- Microsoft Learn — [WSL networking](https://learn.microsoft.com/en-us/windows/wsl/networking): localhost forwarding, NAT/mirrored modes and firewall implications.
- NIST — [SP 800-207 Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final): network location and device ownership do not grant implicit trust.
- OpenTelemetry — [What is OpenTelemetry?](https://opentelemetry.io/docs/what-is-opentelemetry/) and [signals](https://opentelemetry.io/docs/concepts/signals/): traces, metrics and logs are instrumentation/telemetry, not a backend by themselves.
- OCI — [Runtime Specification](https://github.com/opencontainers/runtime-spec): portable container lifecycle and configuration contracts.
- TUF — [Security model](https://theupdateframework.io/docs/security/): update integrity, freshness, rollback and freeze protections.
- Temporal — [Durable Execution](https://docs.temporal.io/durable-execution): crash recovery and replay semantics are useful references; adoption is not presumed.
- Hugging Face — [Spaces ZeroGPU quotas](https://huggingface.co/docs/hub/main/spaces-zerogpu): shared GPU quotas are finite and account-tier-dependent, not a persistent compute guarantee.
- Ollama — [FAQ](https://ollama.readthedocs.io/en/faq/): model placement across CPU/GPU and host resource configuration must be measured.

---

## 15. Non-destructive amendment policy

This constitution is versioned. Amendments must:
1. identify the clause and reason;
2. inspect source and downstream contracts;
3. preserve previous decision records;
4. define additive migration and compatibility;
5. include security, privacy, cost and licensing analysis;
6. add acceptance tests and rollback;
7. update the canonical roadmap, index and handoff;
8. remain a Draft PR until review and exact-SHA evidence.

**This constitution authorizes architecture and development direction. It does not activate workers, providers, cloud resources, external connectors, financial actions or production deployment.** Those remain governed by their exact runbooks and authorization gates.


## 16. Deep system assurance

The [WI OS Deep System Assurance Atlas](WI_OS_DEEP_SYSTEM_ASSURANCE_ATLAS_2026-11-29.md) adds 120 falsifiable acceptance probes across boot/configuration, authority, process lifecycle, durable scheduling, resources/models, storage/memory/context, networking/MCP, security/supply chain, applications/SDK, desktop/accessibility, observability, recovery/time and institutional/business outcomes.

The atlas is a requirements discovery and assurance map, not a second acceptance registry and not 120 separate workstreams. Every probe begins UNVERIFIED. Existing acceptance controls remain canonical; probes map to them or propose a change for review. P0 controls define Local Core requirements; P1 controls gate a real institutional pilot; P2 controls are advanced maturity items to justify through measured need.

The host-specific note reflects the current reported Windows 11 Home environment: Windows Sandbox is not a supported baseline feature. Native Windows Job Objects are a candidate for resource/process-tree containment, but they are not a complete security sandbox. See the Local-First Runbook for the supported host strategy.
