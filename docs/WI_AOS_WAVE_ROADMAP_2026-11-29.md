# WI-AOS — evolutionary implementation roadmap

**Date:** 2026-11-29  
**Parent release candidate:** PR #25 on integration/wi-single-release-2026-11-28  
**Evolution branch:** feat/wi-aos-evolution-2026-11-29  
**Status:** roadmap overlay; wave closure is evidence-gated.

## 1. Relationship to the existing WI roadmap

WI-AOS is a capability-oriented overlay on the existing WI roadmap, not a replacement for W0–W11 or canonical phases 00–20. Existing wave IDs, acceptance controls, source PR provenance and owner registries remain authoritative. Do not add denominators or compute a cosmetic combined completion percentage.

WI-AOS introduces 12 work waves to coordinate identity, competence, missions, teams, context, runtime and institutional learning. Each AOS wave maps to one or more existing WI waves/phases. Closing an AOS work package does not automatically close the underlying WI wave or acceptance control.

## 2. Updated 12-wave AOS programme

| AOS wave | Objective | Primary existing owners reused | Current status |
|---|---|---|---|
| AOS-0 | Forensic inventory and source-of-truth ownership map | PR #25, INDEX, handoff, schemas, tests, GDI inventory | PARTIAL: source inventory completed for major agent services; non-Python/dynamic and full exact-SHA caller audit open |
| AOS-1 | Canonical identity and institutional registry alignment | ProfileStore, config/agents.json, departments, institutional divisions, Profile schema | FOUNDATIONS IMPLEMENTED; cross-registry consistency and profile lineage integration open |
| AOS-2 | Skill ontology, verified evidence and generation transfer | skill_taxonomy, CareerService, AcademyService, SkillCandidateRegistry, EvolutionEvaluator | PARTIAL: core evidence exists; canonical ID normalization and live dispatch join open |
| AOS-3 | Mission understanding and task contract | MissionStore, build_plan, MissionPlanDispatcher, mission templates | PARTIAL: bounded DAG and approval contract exist; richer structured mission contract and risk/acceptance coverage open |
| AOS-4 | Evidence-aware individual assignment and team compiler | select_specialist, AgentPrincipal, clearance, task scheduler, new AOS proposal planner | FIRST PROPOSAL PRIMITIVE IMPLEMENTED; integration and dispatch revalidation open |
| AOS-5 | Dynamic teams, coordination and independent review | CoordinationFabric, AgentMailbox, ReviewerAuthority, governance, scheduler | PARTIAL: communication/review foundations exist; whole-team lifecycle, conflict and reviewer effectiveness open |
| AOS-6 | Context Composer and ContextManifest | ContextRegistry, AgentMemoryIndex, ArtifactVault, Runtime | FIRST MANIFEST PRIMITIVE IMPLEMENTED; retrieval/ranking, persistence, runtime binding and ACL race tests open |
| AOS-7 | Governed runtime and model-generation integration | AgentRuntime, RuntimeHost, ModelGateway, UniversalModelOrchestrator, budgets, provider readiness | IMPLEMENTED FOUNDATIONS; dormant configuration; evidence and operational integration open |
| AOS-8 | Academy, Foundry and career evolution | Academy, CareerService, SkillCandidateRegistry, EvolutionEvaluator, SuccessionRegistry | IMPLEMENTED FOUNDATIONS; cohort remains unqualified and inactive |
| AOS-9 | Institutional intelligence, memory and councils | EventLedger, AgentMemory, DecisionJournal, InstitutionalGraph, governance, CIF | PARTIAL; CIF-1 evidence envelope implemented but not fully runtime-bound |
| AOS-10 | Performance, reliability, resilience and continuity | telemetry, usage/budgets, runtime supervisor/watchdog, succession, digital twin | PARTIAL; unified outcome/reviewer/resource scorecard and recovery proof open |
| AOS-11 | Mission Control and Virtual Headquarters truth projection | Mission Control, presence, Headquarters UI, read-only projections | PARTIAL; exact runtime data and browser E2E are release gates |

### 2.1 Crosswalk to existing WI work

| AOS | Related canonical phases | Related legacy waves |
|---|---|---|
| AOS-0 | 00, 01 | W0 |
| AOS-1 | 01, 01B | W0, W3 |
| AOS-2 | 01B, 05 | W3, W4 |
| AOS-3 | 01, 04 | W1, W2 |
| AOS-4 | 02, 04, 05 | W1, W2, W4 |
| AOS-5 | 02, 04, 06 | W1, W2, W7 |
| AOS-6 | 02, 03, 04, 12, 14 | W2, W3, W7 |
| AOS-7 | 02, 04, 14, 17 | W1, W2, W7, W11 |
| AOS-8 | 01B, 05, 06 | W3, W4, W6 |
| AOS-9 | 03, 06, 12 | W2, W3, W5 |
| AOS-10 | 04, 05, 13, 15 | W1, W4, W8, W10 |
| AOS-11 | 03, 07–08, 19 | W2, W10, W11 |

This mapping is a planning crosswalk, not acceptance completion.

## 3. Execution order and gates

### AOS-0 — forensic audit

Required outputs: exact-HEAD inventory; module/DB/authority ownership map; method-to-caller map; route/worker/tool/manifest entrypoint map; duplicate registry map; test inventory; unknowns register.

Close only after the remaining non-Python/configuration entrypoints, indirect constructors, external adapters and call paths have been reconciled. Static AST output is discovery, not proof.

### AOS-1 — identity consolidation

Preserve the 39 identities and canonical 22 department IDs. Reconcile config/agents.json, agent_profile.schema.json, ProfileStore, runtime principal manifest and HQ assignment manifest. Maintain immutable IDs and descriptive profile versions. No mass provisioning or principal activation.

### AOS-2 — skill graph and evidence

Normalize canonical IDs and aliases without rewriting historical evidence. Relate skills, prerequisites, rubrics, benchmarks and curricula. Build a deterministic projection from Career/Academy evidence. Add freshness, expiry, assessor independence and configuration-generation transfer. Declared specialties remain DECLARED, not VERIFIED.

### AOS-3 — mission intelligence

Extend MissionStore/build_plan contracts rather than adding a second mission table. Required coverage: objective, include/exclude scope, deliverables, acceptance tests, dependencies, data classification, allowed departments, budget/cost ceiling, deadlines, risk, prohibitions, evidence requirements and Owner approval requirements. Unknown constraints default to hold/deny.

### AOS-4 — assignment engine

Consume evidence, capability, availability, workload, compartment, risk and task projections. Build individual candidates and team proposals. Use conservative confidence bounds and abstain when evidence is weak or coverage is partial. A proposal digest must bind mission, generation, tasks, team, reviewer, resource estimate and limitations. The existing Owner-bound MissionPlanDispatcher remains authoritative.

Immediate P0:
- define the canonical projection from Career/Academy skill verification into the assignment engine;
- inspect the origin and lifecycle of AgentPrincipal.skills;
- correct the first-alphabetical selection weakness only after exact evidence and transaction semantics are mapped;
- ensure the dispatch transaction revalidates the live principal, skill evidence, task compartment, clearance, risk, workload, budget and plan digest;
- prevent stale proposal reuse after any relevant policy, evidence or configuration change.

### AOS-5 — dynamic collaboration

Bind communication messages to mission/task IDs, manifest hashes and exact artifacts. Add deterministic delegation limits, DAG-cycle detection, maximum depth, message quotas, deadlines, idempotency, cancellation and handover. Review must be performed by an assessor not authoring the deliverable and not sharing a correlated failure group where independence is required. Preserve dissent and conflicts.

### AOS-6 — Context Composer

Create a task-specific retrieval/composition service over existing ContextRegistry, AgentMemory, ArtifactVault and accepted evidence. Compose the smallest sufficient context; include freshness and relevance ranking, trust labels, provenance, references and hashes, token budgets, data ceilings, tool schemas and configuration generation. Persist the manifest and bind it to runtime_runs and output artifacts. Runtime rechecks ACL and policy before any provider call. No content source may inject instructions or expand permissions.

### AOS-7 — runtime and model intelligence

Retain AgentRuntime, RuntimeHost, ModelGateway and UniversalModelOrchestrator. Model eligibility is determined by privacy class, current terms, quota, price, host credential presence, benchmark, generation and tool support. Use zero-cost/local candidates only when proven eligible. No paid fallback. External provider connectivity is not inferred from a ready catalog.

### AOS-8 — Academy and Foundry

Connect each skill to curriculum versions, prerequisites, rubrics and held-out evaluation sets. New role/persona profiles stay proposal-only until duplication, mission demand, budget, tools, license/IP, privacy, threat model, training and independent assessment pass. Candidate creation does not create a principal.

### AOS-9 — institutional cognition

Build on existing CIF, DecisionJournal, InstitutionalGraph, governance dockets and AgentMemory. Authenticate every agent opinion using actual runtime sessions before recording. Different prompts on the same model/provider/data are not automatically independent. Preserve counter-hypotheses, objections, sources, uncertainty and outcome. World-graph records are projections, not authority or money ledgers.

### AOS-10 — performance and continuity

Measure accepted task outcomes, task difficulty, defect severity, repeatability, reviewer defect detection, calibrated confidence, source quality, cost, resource utilization, latency and safety. Preserve denominators and missingness. Include negative results. Succession and workload planning are read-only recommendations until FGT ratifies exact changes.

### AOS-11 — Mission Control and HQ

All active status must derive from persisted events/telemetry, not UI timers or character animations. Provide a clear distinction between CANDIDATE, QUALIFICATION_PENDING, PROPOSED, OWNER_APPROVED, RUNTIME_ACTIVE, DEGRADED, REVOKED and OFFLINE. Stale heartbeat means last-confirmed/offline. Retain 2D and accessibility paths. Do not deploy publicly or loosen Mission Control loopback protection to make a demonstration work.

## 4. Cross-cutting controls

Every wave has the following mandatory sub-gates:

- **Identity:** authenticated principal and exact runtime version.
- **Data:** compartment, data class, source ownership, retention and deletion.
- **Evidence:** provenance, freshness, hashes, assessor and uncertainty.
- **Policy:** deterministic decision, action risk, clearance, exact-scope permission and human approval.
- **Reliability:** idempotency, cancellation, bounded retries, timeout, circuit breaker and uncertain-state reconciliation.
- **Resources:** token, CPU, RAM, GPU, disk, network, concurrency, storage and budget limits.
- **Observability:** correlation ID, trace reference, redaction and EventLedger evidence.
- **Supply chain:** license, version pin, dependency hashes, SBOM, build isolation and artifact provenance.
- **Recovery:** migration, backup, restore, rollback and process-kill tests.
- **User experience:** accessible status, real data, stale-state labeling and no simulated presence.

A0-A5 autonomy tiers remain independent of C0-C5 clearance and R0-R5 risk. A skill score, XP, title, reputation, department membership or model capability cannot grant authority.

## 5. Zero-budget infrastructure sequence

1. Use source-level work, deterministic tests and synthetic fixtures without external compute first.
2. Run CPU-friendly property tests and small models locally where the Owner host supports them.
3. For occasional GPU experiments, use limited free Kaggle notebook quota or eligible Hugging Face ZeroGPU Spaces only after the user logs in and explicitly selects a workload.
4. Treat Colab free GPU as opportunistic, not guaranteed infrastructure.
5. Do not use any platform that requires a card, billing switch, paid credits or paid fallback for the proposed task.
6. No remote GPU becomes an always-on WI worker; free notebook/Space quotas are not reliable production capacity.
7. Do not send private Whetzy data, user/customer data, wallet data or confidential WI records to a third-party GPU provider. Public synthetic fixtures only.

The provider-specific assessment is in WI_AOS_FREE_GPU_AND_MCP_COMPUTE_ASSESSMENT_2026-11-29.md.

## 6. Definition of done for each AOS wave

A wave closes only when:
- the owning source modules and callers are mapped;
- the proposed contract is implemented without duplicate authority;
- exact schema and migrations are reviewed;
- unit, integration, negative authorization, failure and recovery tests are authored and executed;
- the exact-SHA verifier passes;
- security/privacy/cost/legal implications have been reviewed;
- browser E2E is present for UI changes;
- rollback and data recovery are understood;
- all documentation and INDEX links are current;
- no activation or production status is inferred from configuration alone;
- FGT approves any reserved operation or release.

This programme does not mark a wave complete merely because the roadmap, code, tests or UI exist.

## 7. Immediate work queue

**P0**
1. Finish GDI-00B non-Python and dynamic consumer reconciliation.
2. Map AgentPrincipal.skills provenance to verified Career/Academy evidence.
3. Replace alphabetic dispatch choice with evidence-aware candidate and reviewer proposals, with exact transaction revalidation.
4. Persist and verify ContextManifest against Runtime.run and artifact provenance.
5. Add negative tests for stale evidence, generation mismatch, cross-compartment context, reviewer conflict and policy change after proposal.

**P1**
6. Add complete mission contract and resource estimate.
7. Add team lifecycle and safe re-assignment/recovery.
8. Add reviewer effectiveness and collective-intelligence outcome metrics.
9. Add read-only Agent Digital Twin projection based on real events.
10. Add Mission Control views for the above persisted entities.

**P2**
11. Evaluate optional A2A/MCP/OTel/Inspect/Promptfoo/OPA/OpenBao adapters under isolated, pinned, license-reviewed contracts.
12. Run bounded shadow pilot only after all technical and Owner gates.

## 8. Current tranche status

- AOS proposal primitive and ContextManifest builder: code added on evolution branch.
- Regression tests: authored, not executed.
- MissionPlanDispatcher integration: not yet performed.
- Runtime ContextManifest binding: not yet performed.
- Runtime principals/workers/models/providers: unchanged and disabled.
- GPU provider: no account connected; no job launched.
- Merge/deployment: not performed.
- Whetzy: untouched.

Next update must refresh the exact branch head and append test/CI evidence only if those operations are actually performed.

 
## 9. WI 3.0 reconciliation and revised AOS status — 2026-11-29

The prior status rows are historical snapshots. Current implementation state must be read as follows:

| AOS | Updated source-based status | Remaining critical gap |
|---|---|---|
| AOS-0 | PARTIAL; major service and route inventories exist | Full exact-SHA call graph, dynamic/non-Python routes, external adapter and test execution |
| AOS-1 | FOUNDATIONS IMPLEMENTED | Runtime-principal/profiles/HQ consistency; no mass activation |
| AOS-2 | PARTIAL; canonical Academy evidence is now consumed by the evolution-branch MissionPlanDispatcher | Stale-event scan cap, runtime-time evidence check, skill alias normalization and renewal policy |
| AOS-3 | PARTIAL; mission plan and Owner-bound approval exist | Full MissionContract fields, deterministic assumption register and cost/resource ceiling integration |
| AOS-4 | PARTIAL INTEGRATION IMPLEMENTED; candidate selection is no longer alphabetic | Reviewer lifecycle, assignment plan freshness, task evidence payload and exact-SHA execution |
| AOS-5 | FOUNDATIONS IMPLEMENTED; CoordinationFabric, AgentMailbox and bounded mailbox worker exist | Whole-team lifecycle, conflict model, reviewer authority connection, retry/reconciliation and measured outcomes |
| AOS-6 | FIRST BUILDERS IMPLEMENTED | Persist manifest, bind to runtime run/artifact, fresh ACL and policy recheck before provider/tool calls |
| AOS-7 | EXECUTION FOUNDATIONS IMPLEMENTED BUT DORMANT | Runtime-time skill evidence revalidation, host/provider provision, worker supervision drills and verified model connectivity |
| AOS-8 | ACADEMY FOUNDATIONS IMPLEMENTED | Learning-path enrollment, held-out practical/adversarial tests, qualified pilot cohort and expiry/renewal evidence |
| AOS-9 | PARTIAL; CIF-1 envelope and existing institutional cognition primitives | Runtime composition, independent evidence diversity, dissent preservation and outcome reconciliation |
| AOS-10 | PARTIAL; worker/service/watchdog/backup primitives exist | Hard process-kill recovery, multi-process tests, unified task-quality/calibration/reviewer metrics |
| AOS-11 | PARTIAL; Mission Control and Headquarters projection exist | Exact active state from trusted heartbeats, browser E2E and private deployment topology |

### 9.1 Corrections to previous P0 wording

- The evolution branch's MissionPlanDispatcher does consume transaction-bound independent skill evidence and balances load. The old "first alphabetical candidate" weakness is corrected in this branch.
- Runtime still needs to revalidate the assessment at execution time immediately before model invocation; dispatch-time validation alone is insufficient.
- The stale-event reader's 1,000-row cap remains an integrity defect to remove before worker activation.
- The reviewer compiler in the AOS module remains a proposal and is not the independent-review execution path.
- ContextManifest is a pure builder/verifier today; it is not yet persisted/bound to AgentRuntime runs and output artifacts.

### 9.2 WI 3.0 programme crosswalk

The larger A–F programme and exit gates now live in WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md. The new detailed contracts are:
- WI_JARVIS_EXECUTIVE_OPERATING_CONTRACT_2026-11-29.md
- WI_VIRTUAL_INFRASTRUCTURE_LAYER_ARCHITECTURE_2026-11-29.md

No AOS wave or canonical W0–W11 / phase 00–20 wave is closed by this documentation update. Acceptance denominators and exact-SHA verification requirements are unchanged.

 
## 10. P0 qualification integrity implementation status — 2026-11-29

| Control | Current state on evolution branch | Acceptance still outstanding |
|---|---|---|
| Unlimited invalidation scan | IMPLEMENTED; streamed per learner, no arbitrary 1,000-row limit | >1,000 regression execution, malformed-event review, performance evidence |
| Dispatch evidence snapshot | IMPLEMENTED; full assessment identity is in task payload and task.queued event | Exact-SHA tests and data migration/compatibility review |
| Runtime post-claim revalidation | IMPLEMENTED; same-DB KnowledgeRegistry read with session verification in the same transaction | Runtime suite, mutation/concurrency review |
| Final pre-provider evidence check | IMPLEMENTED; after model selection and quota/budget reservations | Exact race/failure tests, provider adapter review and operational fault drills |
| Artifact qualification provenance | IMPLEMENTED; assessment details embedded in artifact metadata | ContextManifest/runtime-run correlation and artifact schema review |
| Stale qualification disposition | IMPLEMENTED; qualification_stale leads to BLOCKED_RECONCILIATION, no automatic retry | Owner reconciliation workflow E2E and HTTP/UI presentation |
| Provider-call suppression and reservation cleanup | Regression tests authored | Execute tests and inspect budget reconciliation under failure injection |

AOS-2, AOS-4 and AOS-7 remain PARTIAL / NOT ACCEPTED. Test results are not available. The branch is not production-ready and no worker/provider is active.

 
## 11. Context and review provenance tranche — implementation status (2026-11-29)

| Control | Current state on evolution branch | Acceptance still outstanding |
|---|---|---|
| Context ACL result fingerprint | IMPLEMENTED; per-record effective ACL/freshness/class ceiling hash returned and audited | Execute ACL policy mutation/expiry/retention regression suite |
| Fresh context re-read | IMPLEMENTED; exact refs are re-retrieved at final pre-provider boundary | Exact-SHA tests and concurrency review |
| Context content/source/policy equality | IMPLEMENTED; second read must equal prompt-composition identities | Integrity/failure injection and performance evidence |
| ContextManifest | IMPLEMENTED in result artifact; includes task/principal/runtime/model/policy and content/source/ACL hashes | Exact schema compatibility, tool schema binding if runtime tool invocation is added |
| Runtime run linkage | IMPLEMENTED; manifest hash and Academy assessment ID enter runtime.result.persisted | Rebuildable query/projection and Mission Control presentation |
| Reviewer evidence freshness | IMPLEMENTED; TaskScheduler uses canonical KnowledgeRegistry in review transaction | Run scheduler suite; test stale events, multiple credentials and assessor independence |
| Named reviewer reservation | NOT IMPLEMENTED | Reviewer assignment plan, conflicts, capacity/load and replacement protocol |
| Context selector and runtime composer unification | PARTIAL | Use AOS bounded selector in runtime only after retrieval/ACL/context budget semantics are reconciled |

AOS-2/4/5/6/7 remain PARTIAL / NOT ACCEPTED. These changes do not activate any worker or model.

 
Reviewer qualification selection also now checks every declared review skill (audit and independent-review) against current evidence, rather than choosing an alphabetical skill before checking freshness. This avoids unnecessary denials while never weakening the independent evidence threshold. Tests are authored, not executed.

 
## 12. JARVIS MissionContract primitive — wave status update

| Control | Current state on evolution branch | Acceptance still outstanding |
|---|---|---|
| MissionContract v1 schema | DOCUMENTED | Review schema compatibility with MissionStore and current mission_plan schema |
| Structured-field pure builder | IMPLEMENTED | Execute unit suite; independent schema/security review |
| Canonical digest and no-authority fields | IMPLEMENTED | Route-level authorization/correlation tests |
| HOLD on open questions/T4/reserved actions/non-zero spend | IMPLEMENTED | Execute negative cases and policy integration tests |
| Founder Direct Line natural-language interpretation | NOT IMPLEMENTED | Untrusted-input parser, source/hash correlation, uncertainty and injection tests |
| JARVIS plan preview and Owner dispatch handoff | NOT IMPLEMENTED | Owner UI/route integration with existing PolicyEngine and MissionPlanDispatcher |

AOS-3 and JARVIS-1 remain PARTIAL / NOT ACCEPTED. The builder itself never creates a mission or dispatches work.

 
## 13. JARVIS MissionContract preview API status

| Component | State on evolution branch | Still required |
|---|---|---|
| Pure MissionContract builder | IMPLEMENTED | Execute tests and schema/security review |
| Founder Direct Line source binding | IMPLEMENTED in preview service; exact stored payload SHA is recomputed | End-to-end test against real Mission Control auth/session fixtures |
| Owner + JARVIS PREPARE audit | IMPLEMENTED through ExecutiveAuthority DRAFT_PLAN/PREPARE | Verify route transaction and idempotent audit semantics |
| HTTP preview endpoint | IMPLEMENTED; Owner-authenticated and non-dispatching | HTTP tests, CSRF/session/rate-limit review and API contract tests |
| Natural-language interpreter | NOT IMPLEMENTED | Injection-resistant structured extraction, source citations, assumptions and uncertainty |
| MissionStore + plan DAG handoff | NOT IMPLEMENTED | Existing dispatcher proposal/approval contract, no implicit queueing |
| Status observer and JARVIS report loop | NOT IMPLEMENTED | Persisted evidence aggregation, deadlines, pause/cancel and recovery handling |

AOS-3 and JARVIS-1 remain PARTIAL / NOT ACCEPTED. The preview route cannot start a mission or trigger a provider call.

 
### MissionContract authenticity refinement
The preview service now checks the exact FGT-to-JARVIS coordination message and its stored SHA-256 against one matching `coordination.message_sent` audit record and the full EventLedger hash chain in the same SQLite snapshot. It also checks duplicate metadata consistency and refuses legacy or malformed records without a stored digest. The EventLedger remains an integrity/attribution mechanism, not a cryptographic identity signature. Tests are authored, not executed.


## 14. JARVIS Contract-to-Plan Bridge — implementation continuation (2026-11-29)

The Founder Direct Line structured MissionContract can now be converted into a reviewable dispatch plan through the new authenticated route:

- `POST /api/owner/jarvis/mission-plan/propose`
- The route requires a live constitutional FGT Owner session and exact `founder_request_id`, structured `proposal`, and bounded `tasks`.
- The existing `JarvisMissionContractService` verifies the original Founder message, current Owner session, single matching CoordinationFabric event and EventLedger hash chain.
- `JarvisMissionPlanBridge` checks department/compartment policy, objective identity, task DAG validity, task risk/data ceilings, explicit acceptance-criteria coverage and the maximum ready frontier against `max_parallel_tasks`.
- The canonical `MissionPlanDispatcher` persists the plan with the authenticated contract snapshot. The plan digest therefore binds the task DAG and MissionContract digest together.
- A contract in HOLD remains non-persisted. A READY contract produces only `PLAN_AWAITING_OWNER_APPROVAL`; `dispatch_permitted=false`, no task is queued and no runtime/provider is invoked.
- The existing Owner dispatch route remains the only queue transition. The approval digest binds both plan and contract.

### Additional dispatch-integrity hardening

Before dispatch, MissionPlanDispatcher now recalculates SHA-256 over the stored canonical plan document, verifies the full EventLedger chain in the same Owner-authenticated transaction, and requires exactly one matching `mission.plan.proposed` event with the same digest and task count. Contract-bound plans additionally revalidate the embedded contract snapshot and its Founder provenance/digest against the proposal event. Tampered plan rows, contract snapshots or ledger records fail closed before approvals/tasks are written.

### Wave status adjustment

- AOS-3: **PARTIAL / NOT ACCEPTED** — structured MissionContract preview plus contract-to-plan persistence are implemented. Natural-language interpretation, assumption extraction, status observer, pause/cancel lifecycle, runtime-wide resource enforcement and end-to-end UI remain open.
- AOS-4: **PARTIAL / NOT ACCEPTED** — team assignment still occurs only at Owner dispatch through the existing evidence-bound dispatcher. Contract digest is bound to the task DAG; runtime principal freshness, verified skills, risk/compartment clearance and workload are rechecked at dispatch. Multi-objective team optimizer, team lifecycle and reviewer reservations remain open.
- AOS-7/AOS-10: **PARTIAL / NOT ACCEPTED** — persisted task plans now gain stronger content/ledger integrity. Model-call, wall-clock, context-token and artifact budgets still need explicit end-to-end enforcement at runtime; no such enforcement is inferred from merely storing a MissionContract envelope.
- No AOS or canonical WI wave closes from this tranche. Exact-SHA tests are authored but not executed.


## 15. Scope-to-deliverable binding and runtime tool enforcement — 2026-11-29

A further assurance pass closes two gaps in the first bridge tranche:

- Contract-bound task inputs now require `scope_ref` (an exact member of `scope_in`) and `deliverable_refs` (one or more exact deliverable IDs). The bridge strips these compiler-only fields before passing task data to the existing DAG compiler, then persists a canonical task-to-contract binding map inside the plan document.
- Every deliverable must be referenced by at least one task, and every acceptance criterion for that deliverable must be covered by tasks explicitly assigned to it. Global acceptance tests must also be covered.
- `scope_in` and `scope_out` must be disjoint; overlap fails closed.
- The canonical plan record is append-only for its identity/content fields. SQLite triggers prevent updates to `mission_id`, `plan_json`, `plan_digest`, `department`, or `created_by`, and prevent deletion. Dispatch still recalculates the digest and verifies the ledger as a second line of defense.
- `AgentRuntime.execute_tool` now reads the persisted contract for contract-bound missions, verifies plan and contract digests, requires the plan to be in `DISPATCHED`, and enforces the mission-level `allowed_tools` allowlist. It repeats the check at the final pre-adapter boundary. A contract with an empty tool allowlist cannot call any tool.

AOS-3/AOS-4 remain PARTIAL / NOT ACCEPTED. Runtime mission budgets for model-call count, wall-clock time, context tokens and artifact size remain open; the presence of values in a contract does not make them active quotas.

## 16. WI OS and current integration status — parent/child reconciled — reconciled against PR #27 and #29 (2026-11-29)

This section supersedes older WI OS snapshots where they conflict with the implementation recorded below.

- PR #27 now contains the authenticated JARVIS MissionContract-to-plan bridge, persisted inert plan creation, plan/contract digest binding, Owner dispatch integrity checks, append-only plan protection, task-to-scope/deliverable mapping, and contract-bound runtime tool allowlisting.
- A READY proposal creates an `AWAITING_APPROVAL` plan only. The existing Owner dispatch route remains the queue transition; proposal does not activate a worker or invoke a provider.
- PR #29 adds provider invocation outcome classification. An invoked adapter with no trusted response becomes `provider_outcome_unknown`; a returned response that cannot be durably committed becomes `provider_result_uncommitted`. Both route to `BLOCKED_RECONCILIATION` instead of automatic retry.
- PR #29 also records the WI OS constitution, local-first/offline host programme, 120-probe assurance atlas, reviewer reservation/conflict design and provider outcome assurance. Reviewer reservation and full conflict-of-interest enforcement are designs, not completed runtime features.
- The child branch is being reconciled with the latest PR #27 parent. Its source changes are limited to runtime/scheduler and their tests; the JARVIS bridge/dispatcher changes from PR #27 are retained in the merged tree.
- Tests on both lines are AUTHORED / NOT EXECUTED / NOT ACCEPTED. No CI pass, browser E2E, recovery drill, independent security review, production deployment or runtime activation is claimed.

### Next acceptance sequence

1. Execute the PR #27 JARVIS bridge/dispatcher tests on the reconciled exact SHA.
2. Execute the PR #29 runtime/scheduler provider-outcome tests on that same SHA.
3. Run the full Python suite and the repository's manual Node contract checks; store raw output and exact SHA.
4. Add process-restart/reconciliation coverage for ambiguous provider outcomes and verify primary/auxiliary budget settlement.
5. Complete independent review of SQLite transaction/immutability, EventLedger replay, task scope mapping and runtime tool allowlists.
6. Implement mission-wide model-call, wall-clock, context-token and artifact-size reservations before any worker/provider activation.
7. Keep PR #25, PR #27 and PR #29 in Draft until exact-SHA validation and required reviews are complete.

## Approved expansion register cross-reference — 2026-11-30

The AOS-0–11 sequence remains **12 integration waves** and the 16-capability taxonomy remains its capability map. The approved WI-only inventory and wave-to-roadmap crosswalk are centralized in [WI Approved Expansion Register and Master Crosswalk](WI_EXPANSION_PROPOSAL_REGISTER_AND_MASTER_CROSSWALK_2026-11-30.md). It reconciles AOS capabilities with WI 3.0's six stages/24 work packages and canonical roadmap phases 00–20 without adding or combining denominators.

The matrix's `DOCUMENTED_ONLY` concepts map to AOS-4/5 (Dynamic Swarm Compiler), AOS-9 (Cognitive Council, Adversarial Twin and Institutional Learning Tribunal), AOS-9/10 (Counterfactual Decision Lab) and AOS-9/10 (GDI evidence/cognition links; GDI acquisition itself aligns to WI 3.0 F2 and canonical phases 12–14/17–19). They are not parallel frameworks.

No wave closes through this documentation-only cross-reference. The exact-SHA, browser E2E, recovery and independent review gates remain mandatory.
