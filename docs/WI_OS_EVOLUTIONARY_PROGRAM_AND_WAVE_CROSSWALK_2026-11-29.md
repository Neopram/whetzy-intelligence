# WI OS — Evolutionary Programme, Wave Crosswalk & Acceptance Plan

Date: 2026-11-29  
Parent: WI OS Master Architecture & Engineering Constitution 1.0  
Release ancestry: this branch → PR #27 → PR #25 → main  
Status: additive programme overlay; no existing roadmap denominator is replaced.  
Budget: EUR 0 by default.

## 1. One roadmap, multiple views

WI currently has multiple valid planning views:
- Canonical transformation phases 00–20 in docs/ROADMAP.md.
- Institutional waves W0–W11 and their acceptance records.
- Agent Operating System waves AOS-0–AOS-11.
- WI 3.0 stages A–F.
- WI OS programmes WI-OS-00–WI-OS-12 defined here.

They describe different dimensions of the same transformation, not independent completion denominators. Never add, average or use them to manufacture a combined percentage. An OS programme may reference an existing work item but does not close it. Each existing acceptance record remains authoritative for its own gate.

### Canonical precedence

1. Founder authority and security policy.
2. Current code, exact repository SHA, schemas and executed evidence.
3. Canonical acceptance registry and existing W0–W11 / phases 00–20.
4. This WI OS programme as an architectural crosswalk.
5. Historical plans, snapshots and proposals.

A later document may correct an earlier status but must preserve the historical observation and explain the evidence that supersedes it.

## 2. WI OS programme index

| Programme | Scope | Existing anchors | Initial state |
|---|---|---|---|
| WI-OS-00 | Constitution, inventory, architecture ownership, compatibility and source of truth | PR25/27, W0 audit, GDI inventory | Constitution documented; evidence audit continues |
| WI-OS-01 | Founder authority, identity directory, kernel boundaries and process lifecycle | ExecutiveAuthority, sessions, policy, RuntimeHost | Foundations exist; integrated assurance pending |
| WI-OS-02 | Scheduler, tasks, memory, storage, filesystem, resource governor and persistence | MissionStore, TaskScheduler, EventLedger, ResourceBudgetLedger, ContextRegistry, ArtifactVault | Foundations exist; exact verification pending |
| WI-OS-03 | HAL, model/provider drivers, IPC, network and distributed nodes | Provider adapters, CoordinationFabric, Mailbox, service runners, VIL | Partial; no cluster/VM operation claimed |
| WI-OS-04 | Isolation, Zero Trust, secrets, data compartments, application and worker sandbox | PolicyEngine, clearance, encryption adapters, host security | Partial; host keys and deployment assurance remain blockers |
| WI-OS-05 | Cognitive engine, Context Composer, knowledge, data rights, evaluation and learning | AOS, GDI, KnowledgeStore, Memory, CIF, Academy | Partial; verification and E2E remain |
| WI-OS-06 | Organization, JARVIS, dynamic teams, opportunity and business engines | Founder Direct Line, MissionContract, Venture Foundry, divisions, AQIL | Partial; executive intake-to-dispatch incomplete |
| WI-OS-07 | Desktop shell, Mission Control, Virtual HQ, universal search and accessibility | Existing web UI, Mission Control routes, Headquarters projection | Partial; desktop-grade UX and browser E2E incomplete |
| WI-OS-08 | SDK, API/CLI, app manifests, package and compatibility ecosystem | Service contracts, schemas, API routes | Specify/integrate incrementally |
| WI-OS-09 | Observability, diagnostics, incident response, SLOs, backup and recovery | EventLedger, telemetry, supervisor, watchdog, vault | Foundations exist; proof drills open |
| WI-OS-10 | Update, servicing, migration, signing, rollback and lifecycle | Git release flow, schemas, migration scripts, build provenance | Specify; no self-updater assumed |
| WI-OS-11 | Meta-OS controlled self-inspection and self-evolution | Existing evolution proposals and verification scripts | Design; no self-deploying authority |
| WI-OS-12 | Integrated certification, exact-SHA verification, private deployment and operation | All mandatory profile gates | Not certified |

This is a work breakdown structure, not a mandate to create 13 independent services.

## 3. Six execution stages

### Stage A — Govern, reconcile and establish the truth
Programmes: WI-OS-00 and governance parts of WI-OS-01/04/09.

Work:
- Freeze and record live refs for main, PR25, PR27 and child branches.
- Maintain source-PR provenance and a no-loss integration ledger.
- Map each critical invariant to one canonical owner, schema, writer, readers, tests and acceptance control.
- Inventory Python, TypeScript, JavaScript, shell, workflow, config, migration, database, HTTP route, CLI, process and external-adapter entrypoints.
- Reconcile historical status language, especially old AOS P0 statements.
- Establish threat model, data classification and compartment boundaries.
- Define the exact local profile and resource ceiling.

Exit gate A:
- Exact-SHA repository inventory and owner map.
- Roadmap crosswalk checked for duplicate denominators.
- Critical stores, transaction boundaries and authority owners mapped.
- Historical stale statements explicitly superseded.
- No unexplained destructive migration or omitted source branch.

### Stage B — Secure local OS core
Programmes: WI-OS-01, WI-OS-02, WI-OS-04, WI-OS-09.

Work:
- Harden local installation, host identity, secret injection and loopback access.
- Complete deterministic kernel control plane: identity, policy, process/session/task semantics, budgets and event trace.
- Reconcile same-database transaction invariants and multi-process behavior.
- Add offline-safe behavior and outbox semantics.
- Complete backup/restore and startup/shutdown recovery.
- Integrate service lifecycle adapters only after host-level threat review.
- Keep local model optional; kernel must run without an LLM.

Exit gate B:
- Local loopback Mission Control and core services are reproducibly installable.
- No model/provider required for policy, storage, approval or recovery.
- Offline tests prove local operations continue and external side effects are held safely.
- Backup restore, secrets, revocation and graceful shutdown are demonstrated.
- No public listener or cloud dependency is introduced.

### Stage C — Governed intelligence and executive execution
Programmes: WI-OS-05 and WI-OS-06.

Work:
- Verify current Academy/evidence integration.
- Close reviewer assignment, independence, conflict, workload, expiry and reassignment lifecycle.
- Complete JARVIS request → structured MissionContract → assumptions/questions → plan preview → FGT approval → existing dispatcher → task/review/outcome lifecycle.
- Integrate context provenance and source rights.
- Implement model routing against actual privacy, quota, cost and benchmark evidence.
- Build councils/adversarial challenge with source diversity and preserved dissent.
- Integrate proactive opportunity scanning as a research pipeline, not an unrestricted autonomous business agent.

Exit gate C:
- One bounded end-to-end mission can be accepted and reviewed under real authorization.
- Every claim and artifact has traceable source/context/model/runtime lineage.
- Reviewer is distinct and qualified; reviewer conflict and capacity are handled.
- No LLM output can self-approve, set policy or dispatch beyond the Owner-approved scope.

### Stage D — Desktop and institutional applications
Programmes: WI-OS-07 and WI-OS-08.

Work:
- Upgrade Mission Control into a usable Desktop Environment.
- Implement permission-aware universal search.
- Provide Process Monitor, Event Explorer, Resource Monitor, Knowledge Explorer, App Launcher, Settings, Diagnostics, Update and Recovery workspaces.
- Connect every card/status to persisted events or real telemetry.
- Provide 2D and 3D Headquarters without requiring 3D for critical operations.
- Define app manifests, versioned APIs, install/update/disable/uninstall lifecycle and compatibility promises.
- Provide accessible keyboard, focus, contrast and screen-reader paths.

Exit gate D:
- Core operations work in accessible 2D views and supported browsers.
- No fake agent presence or simulated model status.
- App permissions are granted separately from installation.
- All rendered states are source-backed and show stale/unknown data clearly.

### Stage E — Hybrid, private and distributed infrastructure
Programmes: WI-OS-03 plus deployment portions of WI-OS-04/09/10.

Work:
- Start with a fake/test node adapter and local process manager.
- Add optional local container/sandbox runtime if the threat model requires it.
- Add provider health/latency/terms/retention/quota adapters.
- Only then evaluate remote private nodes or a VPN-protected deployment.
- Add workload placement, node enrollment, heartbeat, fencing, drain, quarantine and recovery.
- Treat MCP/A2A as adapter protocols, not authority layers.
- Add OpenTelemetry export only after event and metrics semantics are defined.
- Keep free GPU notebooks/Spaces as manual research, never persistent workers. Current checked options: Hugging Face ZeroGPU (Free quota 5 min/day in the current published table), Kaggle free GPU notebooks with limited/queued availability, and Colab Free with dynamic non-guaranteed availability. GPU.ai MCP's surfaced provisioning path is paid; gpyou MCP is read-only inventory/pricing. No service is connected or provisioned. See the Local-First runbook for data and execution controls.

Exit gate E:
- A worker can be moved or stopped without losing durable mission state.
- Node loss or provider outage is detected and bounded.
- No split-brain or duplicate side effects under the tested failure model.
- Remote access is private, authenticated and reviewed.
- A zero-cost profile remains viable if every optional provider is unavailable.

### Stage F — Meta-OS and certification
Programmes: WI-OS-10, WI-OS-11 and WI-OS-12.

Work:
- Provide release manifests, signed artifacts, migration review, staged updates and rollback.
- Meta-OS inventories and proposes changes in reviewable branches.
- Sandboxed source builds, dependency/license/SBOM scanning, test/evaluation and adversarial review.
- Collect SLO evidence, incidents, recovery and business outcome measures.
- Run a bounded pilot only after lower-stage exit gates.
- Certify a named operational profile rather than declaring the entire platform complete.

Exit gate F:
- Exact-SHA acceptance evidence, independent review, reproducible deployment, tested restore, rollback and operational ownership.
- No self-approval, policy bypass or autonomous authority escalation.
- Every excluded capability is listed with a reason and status.

## 4. Crosswalk to current roadmaps

This is a planning map, not an arithmetic equivalence.

| WI OS | Canonical phases 00–20 (related) | Existing AOS | Existing W waves (related) | WI 3.0 stages |
|---|---|---|---|---|
| WI-OS-00 | 00, 01 | AOS-0 | W0 | A |
| WI-OS-01 | 00–02, 04 | AOS-0/1/7 | W0/W1/W2 | A/B |
| WI-OS-02 | 01–04, 12, 14 | AOS-3/6/7/10 | W1/W2/W3/W7 | B/C |
| WI-OS-03 | 04, 11, 14, 17 | AOS-5/7/10 | W1/W2/W7/W11 | B/E |
| WI-OS-04 | 00–03, 14, 17 | AOS-0/6/7 | W0/W1/W7/W11 | A/B/E |
| WI-OS-05 | 03–06, 12, 13 | AOS-2/6/8/9/10 | W2/W3/W4/W5 | C/F |
| WI-OS-06 | 04–10, 16, 18, 20 | AOS-3/4/5/8/9 | W2/W4/W6/W8/W9/W10 | C/F |
| WI-OS-07 | 03, 07, 08, 19 | AOS-11 | W2/W10/W11 | D |
| WI-OS-08 | 00, 07, 11, 19 | AOS-0/11 | W0/W10/W11 | D/F |
| WI-OS-09 | 01–04, 13–17 | AOS-7/10/11 | W1/W7/W10/W11 | B/E/F |
| WI-OS-10 | 00, 01, 11, 17, 19 | AOS-0/10/11 | W0/W10/W11 | F |
| WI-OS-11 | 00–20 cross-cutting | AOS-0–11 | W0–W11 | F |
| WI-OS-12 | All required by chosen profile | All required by chosen profile | All required by chosen profile | F |

Crosswalk references identify dependencies and evidence owners. They do not inherit completion.

## 5. Next implementation queue — refreshed after PR27 source work

### Implemented in PR27 source; tests still need execution and review

- Unbounded streaming of relevant skill-staleness events; malformed relevant event payload fails closed.
- Dispatch stores exact Academy assessment identity and runtime generation in durable task payload/event.
- AgentRuntime validates Academy evidence after claim and immediately before provider call using canonical same-database KnowledgeRegistry and transaction-bound session checks.
- Stale qualification blocks to reconciliation and suppresses provider call; budget/quota reservations are cleaned up on failed final preflight.
- ContextRegistry exposes effective ACL/freshness/class-ceiling fingerprint.
- Runtime re-fetches context at provider boundary and compares exact provenance/content/ACL/policy/freshness identity.
- ContextManifest hash is linked to ArtifactVault output and runtime result ledger.
- TaskScheduler reviewer acceptance checks canonical current evidence inside review transaction.
- JARVIS structured MissionContract builder exists with scope, risk, data class, resource limits, approval/HOLD semantics and deterministic digest.

**State:** IMPLEMENTED IN SOURCE / AUTHORED TESTS / NOT EXECUTED / NOT ACCEPTED.

### Next P0 — prove and close the implemented security boundary

1. Obtain exact-SHA reproducible verification for the complete PR27 candidate and child changes.
2. Execute focused training, dispatcher, runtime, scheduler, context and MissionContract tests; resolve failures rather than masking them.
3. Add database/process-level concurrency and failure-injection tests around evidence revocation, provider boundary, context ACL change and audit failure.
4. Review the final-boundary race: a revocation occurring after an already-started synchronous provider call cannot be retroactively stopped. Model it as an in-flight uncertain operation with durable outcome reconciliation.
5. Verify task/result/manifest records can be reconstructed after process restart and backup restore.
6. Reconcile stale AOS/3.0/README/handoff status statements so implementation is never described as absent or as verified without evidence.

### P0 design record — provider invocation outcome integrity

A specific cost/reliability defect was confirmed in the PR27 runtime: after AgentRuntime invokes a provider adapter, transport exceptions can be mapped to retryable provider_timeout/provider_unavailable even though the provider may already have processed the call. The mailbox path already treats post-invocation failures as UNCERTAIN; task execution must have equivalent semantics.

Design first: [Provider Invocation Outcome Integrity](WI_PROVIDER_INVOCATION_OUTCOME_INTEGRITY_2026-11-29.md). The implementation contract distinguishes PROVIDER_OUTCOME_UNKNOWN from PROVIDER_RESULT_UNCOMMITTED. Both must enter the existing BLOCKED_RECONCILIATION path, retain estimated budget settlement and prohibit worker self-retry. No new queue or reconciliation store is allowed. Exact tests remain mandatory.

### Next P1 — complete missing workflow integration

7. Independent reviewer lifecycle: named reservation, assignment digest, capacity, conflict-of-interest groups, session/skill revalidation, expiry, cancellation, reassignment, replacement and idempotent audit.
8. Continue JARVIS end-to-end intake: authenticated Founder Direct Line request → safe untrusted-input interpretation → structured MissionContract → open-question/assumption ledger → plan preview → Owner approval → existing MissionPlanDispatcher. The structured MissionContract-to-plan bridge, inert AWAITING_APPROVAL persistence, task scope/deliverable binding and separate FGT dispatch gate are implemented on PR #27. Remaining work includes natural-language interpretation, assumption ledger, approval/status/report UX and runtime-wide mission budgets. No direct dispatch from natural language.
9. Team lifecycle: team proposal versioning, assignment changes, DAG depth/loop bounds, budget distribution, partial failure, cancellation and result integration.
10. Opportunity pipeline: evidence-backed public research, demand hypotheses, unit economics and adversarial review; no fabricated buyers or revenue and no external outreach without approval.
11. Unify context and memory only after matching ACL, freshness, classification, token budget, retention and audit behavior.
12. Resource intelligence: distinguish reserved/estimated/measured tokens, actual invoice cost, CPU/RAM/GPU/disk/network and opportunity cost; no silent provider switch.
13. Local installation/offline: scripted user-space install, safe first-run checks, health, backup, update and offline/reconnect tests on supported Windows profiles.

### Next P2 — platform richness after real usage justifies it

14. App/package manifests and versioned SDK.
15. Universal Search across permission-scoped sources.
16. Desktop Shell / Window Manager / workspaces / accessibility.
17. Local sandbox/container or VM adapters where tested threat model requires them.
18. Private remote node and multi-node scheduling.
19. Update/servicing with signed artifacts and anti-rollback.
20. Meta-OS repository diagnostics and sandboxed self-improvement.
21. SLO, reliability, incident and chaos/fault-injection programme.

### Explicit do-not-start list

- No second task queue, skill registry, mission store, memory service, policy authority, event ledger or budget ledger.
- No compulsory Kubernetes, Redis, Postgres, Temporal, LangGraph, CrewAI or wholesale framework migration.
- No custom Windows driver or custom OS kernel.
- No 1,000 always-on agents on the personal laptop.
- No public Mission Control listener.
- No real cloud/GPU procurement, paid fallback, financial action or production launch without its own gates.

## 6. Required implementation record

Every work package must declare:
1. Stable ID and title.
2. Existing canonical owner/service reused.
3. Exact target SHA and branch.
4. Problem and source evidence.
5. Scope-in and scope-out.
6. Threat model and abuse cases.
7. Contract/schema and compatibility effects.
8. Data classification, source rights and retention.
9. Authority, session and approval checks.
10. Resource and cost envelope.
11. Transaction boundaries, idempotency, retries and unknown outcomes.
12. Observability and correlation fields.
13. Test matrix: unit, contract, integration, concurrency, negative security, fault/recovery and E2E as applicable.
14. Expected evidence artifact.
15. Rollback and migration plan.
16. Documentation/index/handoff updates.
17. Exact result state.

Missing values stay UNKNOWN. The work item cannot claim PASS by default.

## 7. Acceptance and status semantics

A capability state must be recorded independently across code implementation, schema/migration, integration, tests authored, tests executed, security/privacy review, operational proof, recovery proof, deployment profile, documentation and approval.

Use the existing L0–L5 model in the WI OS Constitution; do not make a parallel numeric score. BLOCKED requires a precise reason and an owner/action path. NOT STARTED means no implementation. UNKNOWN means evidence cannot determine the state. DEFERRED means deliberately excluded from the current profile.

## 8. Resource strategy

- Default to EUR 0.
- Prefer deterministic CPU tests, static analysis, synthetic fixtures and existing development tools.
- Start Windows-native and only add WSL2/containers when a documented dependency requires them.
- Use one local inference at a time on the current low-resource host until benchmarks justify more concurrency.
- Use external free compute for synthetic/public experiments only and only after checking current terms and quotas.
- No free GPU platform becomes a persistent worker or production dependency.
- Keep cloud and remote provider capabilities dormant unless a user-controlled account, terms, credentials, data handling, quota and cost are verified.
- A task may be deferred, reduced or performed deterministically when resources are unavailable.

## 9. Release relationship

This programme does not supersede PR25's single-release policy or PR27's AOS review. Work on this branch is a child review tranche. It must not be merged into main or deployed directly.

Any future PR opened from this branch must target the current AOS evolution branch (or its explicit successor) and remain Draft until parent/target refs, ancestry, changed files, exact-SHA tests, security, migration, privacy, cost, license and independent review are complete.

Private deployment is a later release operation under the existing cutover runbook, not an effect of this architecture document.

## 10. Decision

Adopt WI OS as a long-term, local-first institutional platform architecture with 40 capability families and 13 implementation programmes. Deliver it by deepening existing WI runtime and contracts, not by multiplying services or frameworks.

The first useful product is not a 3D campus or a large fleet of visible agents. It is a trustworthy local core that can take one Founder objective, generate a safe plan, run a small qualified team, produce an evidence-backed result, survive restart/offline conditions and show the Founder exactly what happened.

That is the minimum credible foundation on which the larger OS can compound.


### P0 implementation update — provider invocation outcome integrity

The previously documented P0 is now implemented in source on this child branch. AgentRuntime distinguishes provider invocation from a confirmed structured response and emits provider_outcome_unknown or provider_result_uncommitted as appropriate. TaskScheduler places either condition in BLOCKED_RECONCILIATION. The runtime timeout regression was updated; a second regression covers response received but artifact persistence failure. The code is not yet test-executed or accepted. See WI_PROVIDER_INVOCATION_OUTCOME_INTEGRITY_2026-11-29.md and the child handoff for exact commits. The next acceptance must verify persistence across restart, Owner-only reconciliation, budget settlement and no automatic second provider call.


### P1 design records — review and executive mission lifecycle

- [Independent Review Reservation & Conflict Controls](WI_INDEPENDENT_REVIEW_RESERVATION_AND_CONFLICT_CONTROLS_2026-11-29.md): reuse task_submissions/TaskScheduler; add bounded, hash-bound reviewer reservation only after a canonical conflict-declaration source and schema migration inventory are resolved. Existing live-session and Academy evidence checks remain mandatory. No "full conflict-cleared independence" claim until the source exists.
- [JARVIS Executive Mission Pipeline Integration](WI_JARVIS_EXECUTIVE_MISSION_PIPELINE_INTEGRATION_2026-11-29.md): the contract preview endpoint itself is non-persisting/non-dispatching; the separate authenticated mission-plan proposal endpoint persists an inert digest-bound AWAITING_APPROVAL plan through MissionPlanDispatcher. Exact FGT Owner dispatch remains separate. Natural-language interpretation and end-to-end progress supervision remain open.


### System-wide assurance overlay

The [WI OS Deep System Assurance Atlas](WI_OS_DEEP_SYSTEM_ASSURANCE_ATLAS_2026-11-29.md) contributes 120 falsifiable probes across boot/readiness, host lifecycle, identity, durable workflows, resource/model limits, data/memory, network/MCP, security/supply chain, application packages, UI/accessibility, observability, recovery/time and institutional/business outcomes. It is an assurance cross-cutting index, not a second registry; its controls map into WI-OS-00–12 and existing W0/AOS/canonical acceptance records.

Windows host refinement: the reported machine is Windows 11 Home. The baseline must not rely on Windows Sandbox. Job Objects are a candidate for worker process-tree and resource limits but are not a complete security sandbox; stronger token/filesystem/network isolation needs separate tested controls.
