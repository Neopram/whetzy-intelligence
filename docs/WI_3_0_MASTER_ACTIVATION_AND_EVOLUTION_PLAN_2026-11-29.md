# WI 3.0 — Institutional Agent Operating System
## Master activation, integration and evolution programme

**Date:** 2026-11-29  
**Owner / constitutional authority:** FGT  
**Institutional director:** WI — Global Director / institutional strategy  
**Executive interface:** JARVIS — Chief of Staff / Executive Intelligence  
**Historical source release line at initial planning:** PR #25, integration/wi-single-release-2026-11-28  
**Current canonical release integration (2026-11-30):** PR #62, release/wi-single-release-2026-11-30  
**Evolution line:** feat/wi-aos-evolution-2026-11-29  
**Status:** implementation programme and architecture decision; no runtime, provider, external channel, VM, worker or deployment is activated by this document.

---

## 1. Executive decision

WI 3.0 is not a rewrite, a new agent framework, or a mass creation of autonomous identities. It is the integration and operational hardening of the capabilities already present in WI: constitutional governance, identity and profiles, Academy and skill evidence, mission planning, scheduler, runtime, model gateway, context and artifact storage, coordination fabric, mailbox, executive surfaces, institutional memory, councils, and recovery supervision.

The target is a persistent institution that can translate FGT intent into typed missions, form evidence-qualified teams, execute bounded work, preserve provenance, recover from interruption, learn from reviewed outcomes and present decision-ready reports. The institution must remain useful under a zero-euro operating constraint.

**The design objective is high operational autonomy with bounded authority.** Competence, seniority, rank, XP, model capability, Council votes and JARVIS's executive role never create permission. FGT remains the constitutional Owner.

### Executive role separation

| Identity | Institutional position | May do | Must never do |
|---|---|---|---|
| FGT | Founder / Owner | Set institutional intent, approve reserved decisions, delegate exact scopes, revoke authority | — |
| JARVIS | Chief of Staff / Executive Intelligence | Clarify intent, compile mission proposals, coordinate, delegate within pre-authorized policy, monitor, escalate, synthesize | Become Owner, grant/revoke permissions, self-approve, bypass T4 or amend policy |
| WI | Global Director / institutional strategy | Maintain coherence across divisions, advise FGT, coordinate councils and strategic priorities within its grant | Duplicate JARVIS's private channel or become an alternate constitutional authority |
| Division / department directors | Operational leadership | Propose priorities, staffing, missions and reviews in their compartment | Cross-compartment access or self-authorize staffing/permissions |
| Specialists | Qualified execution | Perform assigned mission tasks with exact runtime scope | Expand scope, self-certify or execute unassigned work |
| Independent reviewers | Assurance | Review deliverables and evidence independently | Review own work or convert a review into an authorization |

JARVIS's authority is additive to the existing code-level executive mandate only after a separate reviewed implementation. Until then, existing canonical actions and Owner-gated routes remain authoritative.

---

## 2. Current baseline — evidence vocabulary

A repository component is not an operational service. WI must use the following terms consistently:

- **DOCUMENTED:** defined in a spec, roadmap or runbook.
- **IMPLEMENTED:** source code exists and is composed into a supported call path.
- **TEST_AUTHORED:** regression cases exist in the source tree.
- **TEST_EXECUTED:** tests actually ran on the stated revision.
- **TEST_PASSED:** executed tests passed on that exact revision.
- **CONFIGURED:** values/manifests are present and validated; no live connectivity inferred.
- **CONNECTED:** an authenticated provider/connector handshake was observed.
- **PROVISIONED:** durable host, storage, secrets and access controls exist.
- **ACTIVE:** a bounded process is running and emits trusted telemetry.
- **PRODUCTION_VERIFIED:** exact deployed SHA passed the approved operational, security and recovery checks.

No dashboard, role label, heartbeat animation, configured model or successful object construction can promote a state beyond its evidence.

### 2.1 Verified repository observations at planning time

- Private repository: Neopram/whetzy-intelligence; default branch main.
- PR #25 is the single canonical integration/release candidate, OPEN / DRAFT / unmerged, head e136d81d79654f60360cc05530e767b271119689.
- The AOS evolution branch is 27 commits ahead of PR #25 and 0 behind at its observed merge base; its then-current head is 8b11cf503813f3dcd50ca177436d310195bc577c.
- PR #24 is provenance for engineering/runtime foundations, not a second release target. PR #26 remains roadmap provenance. Neither should be deployed separately.
- The current CI file has workflow_dispatch only. No exact-head Actions run or test result is implied.
- The evolution branch contains AOS proposal primitives, dispatch-time evidence selection and tests authored for those changes. The test suites have not been executed in this environment.
- Agent profile, learning path and curriculum records are not runtime principals. The runtime principal manifest remains empty; no qualified cohort or active workers is established.
- JARVIS already has a bounded executive identity/authority projection, a local Founder Direct Line and explicit one-message processing. It is not a permanently connected assistant or autonomous mission operator.
- CoordinationFabric and AgentMailbox have persistent authenticated foundations; they are not external chat transports.
- RuntimeHost, WorkerSupervisor, mailbox processing supervisor and RuntimeServiceRunner exist, but host construction does not start them. The service runner requires an explicit worker-start opt-in.
- Academy already supports curriculum registry, authenticated enrollment, independent evidence assessment, certificate lifecycle and career evidence. The 39-profile learning-path inventory remains un-enrolled/un-assessed.
- No VM/cluster provisioning manager has been found in the inspected source inventory. Virtual Headquarters is a visual/workflow surface, not a hypervisor.
- Telegram, email, Discord, Slack, WhatsApp and push are not connected in the reviewed JARVIS surface.
- Whetzy is a separate portfolio business/security compartment and must remain isolated.

These are code/tree and GitHub metadata observations, not a completed full-suite audit or security certification. Refresh exact refs before each implementation tranche.

---

## 3. Target architecture — one institution, existing authorities

### 3.1 Control plane

1. **Founder Authority:** OwnerSessionAuthority, ExecutiveAuthority, PolicyEngine, capability grants, approval records and kill switches.
2. **Chief of Staff:** JARVIS intent intake, mission compilation, delegation proposal, progress synthesis and escalation.
3. **Institutional Director:** WI strategic coordination and division coherence.
4. **Mission Plane:** MissionStore, mission contract, DAG, TaskScheduler and MissionPlanDispatcher.
5. **Team Plane:** canonical AgentPrincipal, Career/Academy skill evidence, assignment and reviewer proposals, CoordinationFabric and AgentMailbox.
6. **Execution Plane:** AgentRuntime, RuntimeHost, ModelGateway, provider adapters, ToolDefinitions, budgets and artifact storage.
7. **Context / Evidence Plane:** ContextRegistry, AgentMemory, ArtifactVault, KnowledgeStore, EventLedger, DecisionJournal and InstitutionalGraph as distinct canonical stores/projections.
8. **Observability / Recovery Plane:** runtime runs, heartbeats, watchdogs, RuntimeOperationsSupervisor, reconciliation, backup/restore and a read-only Digital Twin projection.
9. **Infrastructure Plane:** host registry, isolated execution domains and VM/container adapters introduced only after the control plane is verified.
10. **Founder Experience:** Mission Control, Founder Direct Line, reports and separately governed external notification adapters.

### 3.2 Source-of-truth rules

- OwnerSessionAuthority and the PolicyEngine are the authority source. Profiles, Academy, councils, models and JARVIS cannot replace them.
- AgentPrincipal and explicit capability grants are the runtime identity/permission source. Descriptive ProfileStore entries do not activate agents.
- Career/Academy evidence is the qualification source. Declared skills and model-generated self-assessment do not qualify.
- MissionStore and TaskScheduler remain the canonical mission/task lifecycle. Do not add a competing mission database.
- CoordinationFabric remains the canonical coordination message plane; AgentMailbox remains the persistent agent inbox/claim plane. Do not create a third internal chat store.
- EventLedger is the append-only institutional audit; DecisionJournal stores decisions/forecasts; InstitutionalGraph is a rebuildable projection, not an authority or money ledger.
- ContextRegistry owns ACL/retrieval constraints; ContextManifest records the exact task-time composition. The manifest cannot substitute for a fresh ACL check.
- ArtifactVault/ArtifactStore owns durable artifact bytes and their ACL/integrity contracts.
- RuntimeHost owns composition and lifecycle readiness; the service runner owns explicit process start/stop; a constructed object is not an active worker.
- Whetzy retains an independent repository, deployment, secrets, customer data and production decision boundary.

---

## 4. Six strategic stages and 24 work packages

### Stage A — Consolidation, forensic audit and integrity

**Objective:** establish one exact, explainable candidate and remove contradictions before expanding execution.

**A1. Repository and provenance ledger**
- Refresh PR/branch ancestry and per-file ownership at each tranche.
- Preserve the PR #25 canonical line and provenance from #24/#26.
- Keep the AOS work as a child evolution branch until reconciled; no blind cherry-picks and no force-push.
- Build an authoritative file/module/DB/route/worker/tool/manifest call map.

**A2. Contract and documentation reconciliation**
- Crosswalk master roadmap, W0–W11, phases 00–20, acceptance IDs, architecture decisions, runbooks and current source.
- Mark stale snapshots explicitly rather than silently rewriting history.
- Record every difference between DOCUMENTED, IMPLEMENTED, TEST_AUTHORED, TEST_EXECUTED, CONFIGURED, CONNECTED, PROVISIONED and ACTIVE.
- Keep one denominator per acceptance registry; do not invent a combined percentage.

**A3. Exact-SHA verification and supply chain**
- Python compile, complete unit/HTTP/integration suite, Node tests, browser E2E and static audits.
- SQLite migrations, WAL, idempotency, multi-process contention, crash/restart, backup/restore and rollback.
- Dependency/license inventory, SBOM, pinning, build provenance, secrets scan and artifact integrity.
- Independent security, privacy, licensing/IP and financial-control reviews.
- Preserve failing tests and unknowns; no waiver by documentation.

**A4. Mission Control modularization**
- Inventory the oversized Mission Control module by route contract and domain service.
- Extract one bounded domain at a time behind current authenticated route contracts.
- Preserve route behavior, error mapping, CSRF/origin checks, Owner/session checks, rate limits and response schemas.
- Do not big-bang rewrite the UI/server module. Use contract tests before each extraction.

**Exit gate A:** exact candidate SHA; no unresolved P0 authorization or data-isolation defect; exact verification results; traceable docs and release manifest; rollback and recovery evidence; independent reviewers assigned.

### Stage B — JARVIS Executive Intelligence and communication

**Objective:** make JARVIS the reliable executive interface, not a second Owner.

**B1. Founder intent intake**
- Use the existing Owner-authenticated Founder Direct Line as the canonical private entry point.
- Accept natural-language intent, preserve the original request, ask for a missing critical constraint only when needed, and produce a structured MissionContract.
- Separate facts, assumptions, inferred constraints, prohibitions, deadlines, budget, data class and requested outcomes.
- Provide previews and deterministic digests before dispatch.

**B2. Mission compiler and delegation**
- Compile intent into MissionContract → AssignmentPlan → ContextManifest → task DAG.
- Reconcile existing departments/divisions and choose only qualified candidates.
- Produce a cost/resource estimate and exact scope; EUR 0 unless FGT changes budget.
- Require explicit Owner dispatch for any mission requiring it under existing policy.
- Retain cancellation, pause, re-plan, escalation and closeout paths.

**B3. Internal communication convergence**
- Founder Direct Line: FGT ↔ JARVIS/agents, Owner-authenticated, in-app.
- CoordinationFabric: typed institutional communications, handoffs, dissent, decision requests and event references.
- AgentMailbox: durable delivery/claim/acknowledgement/retry for agent tasks and messages.
- Mission/Task lifecycle: authoritative execution and dependency state, not chat messages.
- Establish one correlation chain: founder request → mission → task → message → context manifest → runtime run → artifact → independent review → decision/outcome.
- Avoid duplicate message stores and loops; impose depth, size, rate and deadline bounds.

**B4. External channels — adapters, not authority**
- Design Telegram and email as outbound notification adapters first; Discord/Slack may follow only where business need justifies.
- Default disabled. Require an authenticated webhook identity, allowlisted destination, signature/replay protection, bounded payload, redaction and per-channel rate/quota.
- Notifications may summarize and link to Mission Control; they must never approve T4, financial or permission changes.
- Inbound commands are untrusted proposals. They must be linked to the authenticated FGT session and confirmed in Mission Control for sensitive actions.
- Do not request tokens in ChatGPT; provision secrets in the target host's secret store.

**Exit gate B:** one end-to-end Founder Direct Line mission proposal and reply flow; replay/idempotency tests; no false active state; complete audit correlation; external connectors remain disabled until a separate per-channel review.

### Stage C — Agent Academy, qualification and professional records

**Objective:** turn the candidate roster into an evidence-qualified workforce, one cohort at a time.

**C1. Canonical skills and curriculum graph**
- Reuse skill taxonomy, Academy curriculum manifest, learning paths, CareerService and KnowledgeRegistry.
- Resolve skill aliases without rewriting historical records.
- Link every certification to skill ID, curriculum version, prerequisites, rubric, benchmark, validity period and renewal policy.
- Map role descriptions to required skills without automatically certifying existing profiles.

**C2. Qualification pipeline**
- Foundation: institutional constitution, data handling, untrusted inputs, security, audit and role boundaries.
- Specialist: discipline-specific courses, standards and source reading.
- Practical lab: bounded synthetic tasks, sandbox and evidence-linked artifacts.
- Adversarial exam: prompt injection, poisoned sources, fabricated citations, ambiguity, conflicts, unsafe requests and uncertainty.
- Independent assessment: separate assessor, held-out tests, rubric, benchmark and artifact ACL.
- Shadow operations: observe/prepare against real work without external side effects.
- Controlled activation: Owner-authorized principal with exact department, skill, runtime generation, risk, data class, budget, expiry and revocation path.

**C3. Professional dossier**
- Append-only profile lineage; declared vs observed vs verified dimensions.
- Training and exam history; missions, outcomes, failed attempts, corrections, reviews and evidence.
- Skill freshness and revocation; confidence and limitations.
- Role readiness and succession proposals.
- XP, ranks, rewards and leadership competitions remain motivational projections; they do not grant competence or permission.

**C4. Model strategy**
- Start with a small shared set of eligible local/free models; 39 logical identities do not require 39 trained models.
- Maintain agent identity, tools, evidence, memory and evaluation independently of provider/model identity.
- Optimize instructions/RAG/evaluation before considering fine-tuning.
- LoRA/fine-tuning requires a rights-cleared dataset, held-out evaluation, model card, rollback and measured improvement. No GPU is presumed available.

**Exit gate C:** 3–5 pilot agents qualify in independent rubrics, have current evidence and explicit principal grants; no automatic mass-enrollment or activation.

### Stage D — Persistent runtime, controlled autonomy and multi-agent pilot

**Objective:** make the core runtime resumable and auditable before scaling concurrency.

**D1. Typed mission contract**
- Objective, scope in/out, deliverables, acceptance tests, task DAG, data class, compartment, risk, allowed tools, deadlines, budget/resource ceilings, evidence requirements, prohibitions, review policy and cancellation plan.
- Unknown or missing critical constraints produce HOLD or a request for clarification, not optimistic execution.

**D2. Evidence-aware team compiler**
- Candidate selection uses canonical verified skills, exact runtime/config generation, freshness, workload, capacity, clearance, compartment, risk and independence group.
- Every assignment decision records the exact evidence reference and policy snapshot.
- Reviewers must be independent of author and relevant conflict groups; if none is eligible, status is PARTIAL/HOLD, never silently self-reviewed.
- Team proposals are non-authorizing until existing Owner dispatch/approval contract authorizes the tasks.

**D3. Context integrity**
- Persist a hash-addressed ContextManifest per task/run.
- Include mission/task/agent identity, profile/runtime/config generation, model choice, tool schemas, evidence refs/hashes/trust state, data-class ceiling, ACL decision time, budget and composer version.
- Treat retrieved content as untrusted evidence. Revalidate ACL and data class immediately before provider/tool calls.
- Detect policy, evidence, profile, tool or model generation drift; stale manifests require recomposition or blocked reconciliation.

**D4. Execution and recovery**
- Keep AgentRuntime, RuntimeHost, TaskScheduler and WorkerSupervisor as the single execution kernel.
- Add runtime-time qualification revalidation before model execution, in addition to dispatch-time revalidation.
- Explicit idempotency for claim, provider request, artifact, mailbox reply and task submission; uncertain provider outcomes require reconciliation, not blind replay.
- Add lease expiry, cancellation, bounded retries, dead-letter/blocked reconciliation, backpressure, circuit breakers, quotas and resource budgets.
- Drain workers gracefully; test process kill, restart, backup and restore, provider cancellation and partial commit recovery.
- Limit pilot to 3–5 qualified agents and bounded concurrency; measure before scaling.

**D5. Autonomy policy**
- T0 Observe, T1 Analyze, T2 Internal Work, T3 Controlled Operations, T4 External/Irreversible remain separate from clearance and risk.
- T0–T2 can be broadly enabled only inside a verified, exact data/tool/department policy.
- T3 requires a pre-approved exact scope and independent review; production effects remain separately governed.
- T4 is Owner-approved per action by default, with FGT-reserved non-delegable categories preserved.
- A model's confidence or agent's performance never widens the permission envelope.

**Exit gate D:** interruption/recovery verified on exact SHA; pilot results independently reviewed; no critical reviewer conflict; all outputs traceable; workers stop reliably; all kill switches tested.

### Stage E — Virtual Infrastructure Layer

**Objective:** run qualified workers in resource-limited, isolated environments without introducing a second control plane.

**E1. Provider-neutral contracts**
- Define Host, Image, Workload, Placement, ResourceEnvelope, SecretBinding, NetworkPolicy, Snapshot, Health, Drain and Recovery contracts.
- Start with a local adapter and a deterministic fake adapter for tests.
- Hyper-V, libvirt/Proxmox and cloud adapters are optional implementations, not dependencies of the core runtime.
- Containers and VMs are not interchangeable: container isolation is process/kernel sharing; a VM provides a separate guest kernel. Select based on threat model.

**E2. Placement and isolation**
- Schedule by department/compartment, sensitivity, runtime generation, CPU, RAM, disk, network, accelerator, quota and availability.
- Separate control plane, engineering sandbox, public research, Whetzy and financial research by trust boundary.
- No shared writable host mount across compartments; explicit artifact transfer with hashes, ACL and review.
- Deny-by-default egress, allowlisted destinations, DNS/redirect checks, resource quotas and no ambient credentials.

**E3. Lifecycle and recoverability**
- Build images from pinned manifests; scan dependencies and verify signatures/digests.
- Provision/stop only from Owner-approved infrastructure plans. No unattended cloud resource creation.
- Snapshot, restore, rotate secrets, quarantine host, drain workloads and revoke host identity.
- Durable state belongs in controlled storage, not ephemeral VM disks.
- Free GPU/notebook environments are experiments, never production workers or persistence guarantees.

**Exit gate E:** local fake-adapter contract suite; one isolated local sandbox demonstrably denies cross-compartment access; restore/rollback and resource exhaustion tests; no real VM or paid host until explicitly provisioned.

### Stage F — Continuous institution, collective intelligence and measurable outcomes

**Objective:** enable institutional improvement while keeping every policy and capability change reviewable.

**F1. Collective Intelligence Fabric**
- Integrate councils, adversarial challenge, counterfactual analysis and DecisionJournal as evidence-carrying deliberation.
- Distinct prompts or agents on one model are not independent reviewers. Track model/provider/data lineage and conflicts.
- Preserve minority reports, uncertainty, source disagreement and unresolved objections.
- A council can recommend; it cannot grant permissions or supersede FGT.

**F2. Global Data Intelligence**
- Reuse KnowledgeStore, SafeWebFetcher, ResearchIntelligence, source catalog and institutional graph.
- Implement canonical source/dataset/rights, provenance, normalization, entity resolution, temporal history, quality, entitlement, retention and departmental distribution.
- Discovery never equals permission to ingest/reuse; current license/terms and data class must be checked before processing.
- Public MCP/A2A endpoints and external sources are untrusted; no secret-bearing or private Whetzy data is sent to unapproved services.

**F3. Performance and Digital Twin**
- Unified scorecard: accepted outcomes, difficulty, reproducibility, defect severity, reviewer catch rate, calibration, evidence quality, latency, resource use, cost and policy incidents.
- Preserve sample sizes, denominators, missingness and negative results.
- Digital Twin is a read-only projection of actual ledgers and current assumptions; it is not a simulated source of operational status.
- Opportunity and financial intelligence remain accounting/research/backtesting/paper-only until separate live-execution approval.

**F4. Foundry and succession**
- Agent creation/duplication is proposal-only: demand, distinct mandate, identity uniqueness, curriculum, tools, data scope, license/IP, cost, evaluation and owner approval.
- Succession and promotion proposals are versioned and evidence-backed; no self-appointment.
- Improvements are proposals with regression cases and rollback; policy changes require existing Owner approval.

**Exit gate F:** continuous scorecards and digital twin reconcile to source events; collective decisions preserve dissent and provenance; foundry cannot self-provision permissions; outcome review drives bounded learning proposals.

---

## 5. Priority backlog — ordered for next implementation

| Priority | Work item | Reason / acceptance evidence |
|---|---|---|
| P0 | Execute and review PR27's implemented streaming stale-evidence check, including >1,000 unrelated events and malformed relevant payloads | The code exists; correctness and performance evidence is not yet executed |
| P0 | Execute PR27's post-claim and final pre-provider evidence revalidation tests, including no-provider-call guarantees | The code exists; runtime race and failure behavior still need proof |
| P0 | Verify dispatch-pinned assessment identity and runtime generation across task payload, event ledger, run and artifact | Provenance fields are implemented in PR27; exact-SHA evidence is outstanding |
| P0 | Execute authored negative tests for missing registry, stale/revoked evidence, generation mismatch, malformed event and assessor conflict | Regression sources exist on PR27; tests have not been executed |
| P0 | Reconcile JARVIS docs, AOS master report and wave overlay with live source | Prevent stale docs from stating that alphabetical selection remains or that integrations do not exist |
| P1 | Make mission/task contract include all safety, resource and acceptance dimensions | Prevent natural-language intent from becoming under-specified execution |
| P1 | Integrate independent reviewer proposal with existing review scheduler/authority path | A proposal-only reviewer is not a completed review lifecycle |
| P1 | Bind ContextManifest into task/run/artifact with fresh ACL and generation checks | Reproducible context and trustworthy artifact provenance |
| P1 | Build one Founder request → JARVIS mission proposal → Owner dispatch workflow | Prove executive coordination without autonomous authority |
| P1 | Pilot 3–5 agents after Academy, runtime and recovery gates | Evidence-based scale-up |
| P2 | Add email/Telegram outbound notification adapters, disabled by default | Remote visibility without remote authority |
| P2 | Add VM/host contracts and fake adapter | Prove scheduling/isolation contract before provisioning |
| P2 | Modularize Mission Control route families behind existing contracts | Reduce change risk in the oversized control module |
| P2 | Integrate CIF/GDI/metrics/digital twin from canonical sources | Institutional learning without duplicate stores |

---

## 6. Global acceptance matrix

Every work package needs:

1. **Contract:** stable input/output schema, version and compatibility.
2. **Authority:** exact identity, scope, Owner session and policy decision.
3. **Data:** compartment, classification, source rights, retention and deletion.
4. **Evidence:** source, hash, observation time, freshness, reviewer and uncertainty.
5. **Reliability:** idempotency, timeout, cancellation, retry policy and uncertain-state reconciliation.
6. **Resources:** CPU/RAM/GPU/disk/network/tokens/concurrency/storage and EUR ceiling.
7. **Security:** threat model, secret handling, egress, sandbox and negative tests.
8. **Observability:** correlation ID, audit record, redaction, heartbeat provenance and freshness.
9. **Recovery:** migration, backup, restore, rollback and hard process interruption.
10. **Review:** independent technical/security/privacy/data-rights review where relevant.
11. **Verification:** exact-SHA tests and generated reports; authored tests are not passing tests.
12. **Documentation:** source map, runbook, known limitations, failure modes, ownership and index link.

A phase does not close because code, tests, documentation or UI exist separately. It closes when all required evidence for that phase is available and reviewed.

---

## 7. Cost and infrastructure policy

- Budget default: EUR 0.
- No paid provider, free-trial conversion, card requirement, overage, cloud VM, hosted database, storage, GPU or outbound messaging without explicit cost review and FGT budget approval.
- A provider marked free is not assumed to be available, legally suitable, quota-verified or connected.
- Prefer deterministic CPU tests, synthetic data and local models first.
- Opportunistic shared GPU notebooks/Spaces may support isolated experiments only after account/terms/quota and workload are verified. No private/confidential WI, Whetzy, customer, wallet or personal financial data is sent to them.
- No always-on worker on ephemeral free GPU infrastructure.

---

## 8. Data, product and financial boundaries

- Whetzy is a separate portfolio business, source repository, deployment, data compartment and security boundary. WI may only observe Whetzy through a future explicit read-only connector until a separately reviewed scoped grant exists.
- Financial Intelligence may research, reconcile, account, backtest and simulate. No live trading, wallet custody, key/seed access, signing, transfers, token issuance or movement of funds.
- External publication, customer contact, contracts, payments, hiring, production deployment and authority changes remain individually Owner-controlled.
- A provider credential authorizes a connection only within its technical scope; it does not authorize business actions.
- Legal ownership of code is not proven solely by a proprietary license declaration. Maintain contributor provenance, employment/contractor assignments, dependency licenses, trademark evidence and confidential know-how records; obtain qualified legal review for formal IP assertions.

---

## 9. Execution sequence for this continuation

1. Refresh live branch and PR state; record exact SHA.
2. Update architecture and runbooks before the next code change.
3. Execute and review the already implemented P0 stale-evidence, runtime revalidation and ContextManifest regressions; implement only issues exposed by those tests.
4. Add exact negative regression cases and document test status as AUTHORED / NOT EXECUTED until actually run.
5. Reconcile MissionPlanDispatcher, RuntimeHost, AgentRuntime and Academy integration.
6. Update AOS wave status, INDEX and continuation handoff.
7. Open a Draft child PR targeting the canonical PR #25 integration branch only after the tranche is internally coherent.
8. Keep PR #25 Draft, keep main unchanged, and do not deploy or start workers/providers.
9. Revisit Academy cohort, JARVIS orchestration, reviewer flow, context manifest and VM adapter in dependency order.

**No exact-SHA verification, production readiness, service connectivity, worker activation, VM provisioning or deployment is claimed by this plan.**

 
## 10. Execution update — 2026-11-29

The following bounded implementation tranche is now on the evolution branch:
- P0 skill invalidation scan uses a streaming query with no arbitrary 1,000-row cap.
- Dispatch stores selected skill assessment ID, score, sample size, evidence reference, rubric and runtime generation in the canonical task payload and task.queued event.
- AgentRuntime requires same-database KnowledgeRegistry, validates current evidence after claim and again immediately before provider call; invalid evidence blocks to BLOCKED_RECONCILIATION.
- TaskScheduler independent reviewer validation uses the same canonical KnowledgeRegistry in the active review transaction; stale reviewer evidence cannot accept/reject.
- ContextRegistry returns and audits an effective ACL/freshness/class-ceiling fingerprint.
- Runtime re-fetches context at the final provider boundary, compares content/source/ACL/policy/freshness identity, writes a verifiable hash-only ContextManifest into the artifact and correlates manifest hash + skill assessment ID in runtime.result.persisted.
- FGT Executive Directive and IP/Supply Chain Assurance Programme are recorded as internal governance work products.

Regression tests are AUTHORED / NOT EXECUTED. AOS-2/4/5/6/7 acceptance gates remain open. No worker/provider/VM/host/external channel/deployment is active. The exact branch SHA and Draft child PR are recorded in the continuation handoff once created.

 
## 11. Reviewable implementation tranche

The first WI 3.0 implementation tranche is published for review as [PR #27](https://github.com/Neopram/whetzy-intelligence/pull/27), a Draft child of canonical PR #25's integration branch. It contains evidence-bound dispatch/runtime/reviewer qualification, final-boundary context revalidation and ContextManifest correlation, plus the programme/contract/directive documentation. The branch was 76 commits ahead and 0 behind the PR #25 integration head when the child PR was opened.

This is a reviewable proposal, not an accepted release. Its regression tests remain AUTHORED / NOT EXECUTED, GitHub Actions runs were not returned for the PR-creation SHA, and combined status access returned 403. No production service, worker, model provider, VM, external channel or deployment is active.

 
## 12. JARVIS MissionContract v1 — first executive compiler primitive

The evolution branch now contains `build_mission_contract()` in `src/wi/agent_operating_system.py`, with `tests/test_agent_operating_system.py` coverage. The builder accepts structured fields only, uses the Founder Direct Line request ID/hash (not raw message body), enforces explicit input/output scope, deliverables and acceptance, validates data class/risk/autonomy/tool/resource envelopes, and emits deterministic digest plus HOLD/READY status. Positive EUR spend (including sub-cent values), T4, reserved actions or open questions cannot be promoted to READY. The result always has owner_approval_required=true, dispatch_permitted=false and authorization_effect=NONE.

The pure builder itself does not parse natural language, persist missions, call PolicyEngine, select candidates, call providers or dispatch. The separate authenticated MissionContract preview route and MissionContract-to-MissionPlan proposal bridge are now implemented through the existing MissionPlanDispatcher; see section 14 below. Natural-language interpretation and end-to-end progress UX remain open. The schema is in WI_JARVIS_MISSION_CONTRACT_SCHEMA_2026-11-29.md. Tests are AUTHORED / NOT EXECUTED.

 
## 13. JARVIS Founder Direct Line proposal route

A structured MissionContract preview route is now wired in Mission Control: `POST /api/owner/jarvis/mission-contract/propose`. The service binds the exact Founder Direct Line source message, recomputes the canonical CoordinationFabric SHA-256, rejects non-FGT source authors and digest drift, calls the existing ExecutiveAuthority for the allowed `DRAFT_PLAN / PREPARE` check, and returns a deterministic contract digest.

The route has no mission persistence, dispatch, runtime or provider side effect. A status of READY_FOR_OWNER_REVIEW only means the structured contract passed validation. HOLD conditions remain visible. MissionPlanDispatcher remains the sole dispatch authority. Free-form natural-language parsing and the end-to-end preview/approval/progress UX are not yet implemented. Tests AUTHORED / NOT EXECUTED.


## WI OS and refreshed P0 implementation status — 2026-11-29

WI OS is an additive architecture overlay, not a new competing roadmap. Its eight planes, 40 capability families, WI-OS-00–12 programmes, local/Hybrid/Offline profiles and execution standard are defined in the WI OS Constitution, programme crosswalk, local runbook and master prompt.

PR27 already implements the source-level P0 qualification and context changes. New tests are still AUTHORED / NOT EXECUTED / NOT ACCEPTED. The WI OS child tranche further implements explicit uncertain-provider outcome handling: when the adapter was invoked without a confirmed response, or a response returned but the result could not be committed, the task enters BLOCKED_RECONCILIATION instead of blind retry. Exact tests remain unexecuted.

### Updated dependency order
1. Run exact-SHA verification for PR27 skill invalidation/dispatch/runtime/context/reviewer tests.
2. Verify the child-branch provider_outcome_unknown and provider_result_uncommitted paths and persisted reconciliation.
3. Implement reviewer reservation only after conflict declarations and schema consumer/migration audit.
4. Complete JARVIS request → contract → plan preview → exact FGT ratification → existing dispatcher handoff.
5. Verify Local Core and Offline Safe.
6. Expand Desktop, applications, private nodes, servicing and Meta-OS after the above.


## 14. JARVIS Contract-to-Plan and dispatch-boundary implementation update — 2026-11-29

The later PR #27 source tranche advances beyond the preview-only state described in sections 12–13:

- `POST /api/owner/jarvis/mission-plan/propose` requires a live FGT Owner session, exact Founder Direct Line request ID, a source-verified structured MissionContract and a bounded task DAG.
- The bridge validates canonical department/compartment mapping, mission objective identity, risk/data ceilings, task dependencies, task-to-`scope_in` binding, deliverable references and all global/deliverable acceptance criteria.
- Concurrency limit validation uses the exact maximum antichain width of the task DAG, not a Kahn-layer approximation.
- The plan document binds the normalized contract snapshot, task DAG and task-to-contract map under a canonical SHA-256 digest. SQLite triggers prevent updates/deletion of immutable plan content.
- A READY proposal persists an inert `AWAITING_APPROVAL` plan. A HOLD proposal persists no mission/plan. Proposal never queues tasks or invokes a worker/provider.
- Owner dispatch separately revalidates plan digest, contract snapshot, proposal EventLedger chain, current principal qualification and approval authorization before queue writes.
- Contract-bound `AgentRuntime.execute_tool` checks the persisted plan/contract digests, requires `DISPATCHED` state and enforces the exact `allowed_tools` allowlist at the runtime boundary and immediately before adapter invocation.

Still open: natural-language interpretation/assumption extraction, complete Founder approval/status/report UX, multi-objective team selection, mission-wide model-call/wall-clock/context/artifact reservations, reviewer reservation/conflict lifecycle and exact-SHA test execution.

**Verification:** tests authored, NOT EXECUTED / NOT ACCEPTED. No CI pass, E2E, recovery proof or production activation is claimed.


## 17. Approved expansion register and package-count reconciliation — 2026-11-30

The WI-only expansion inventory is approved for planning and is consolidated in [WI Approved Expansion Register and Master Crosswalk](WI_EXPANSION_PROPOSAL_REGISTER_AND_MASTER_CROSSWALK_2026-11-30.md). It connects WI-AOS's 16 capability families and 12 waves, WI 3.0's A–F stages, GDI, JARVIS, Academy/Foundry, Virtual Infrastructure, quantitative research and future divisions to canonical roadmap phases 00–20.

**Package count correction:** the A–F lists in section 4 contain A1–A4 (4), B1–B4 (4), C1–C4 (4), D1–D5 (5), E1–E3 (3) and F1–F4 (4): **24 work packages**, not 18. The section title and planning register now use 24. The six stage denominator is unchanged.

GDI similarly contains GDI-00 through GDI-10, or **11** packages. Its existing table already lists all eleven; the prior prose shorthand “ten work packages” is superseded. These are child work packages, not new WI 3.0 stages, AOS waves or canonical phases.

These approvals are planning-level only. No package is closed, no test is promoted, and no agent, provider, worker, VM, external channel or financial capability is activated by this addendum.
