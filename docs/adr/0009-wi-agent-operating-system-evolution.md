# ADR-0009 — WI Agent Operating System as an evolutionary institutional layer

- **Status:** Accepted as an architectural direction; integration gates remain open.
- **Date:** 2026-11-29
- **Owner:** FGT
- **Scope:** Neopram/whetzy-intelligence only.

## Context

The WI agent proposal identifies 16 capabilities needed to turn the current institution into an evidence-driven operating system. The inspected repository already contains implementations and specifications for many of those capabilities. Replacing them with a new agent framework or duplicating registries would create competing sources of identity, skill, task, permission, memory, approval, budget and audit truth.

## Decision

Adopt WI-AOS as a composition/orchestration layer over existing WI services.

The existing canonical services remain authoritative:
- ProfileStore and config registries own descriptive identity/profile lineage.
- CareerService and AcademyService own skill/career evidence and certification lifecycle.
- Owner/SessionAuthority, clearance and PolicyEngine own authenticated identity, clearance and action policy.
- MissionStore, MissionPlanDispatcher and TaskScheduler own mission and task state.
- AgentRuntime, ModelGateway/UniversalModelOrchestrator and adapters own governed execution.
- ContextRegistry and ArtifactVault own protected content/artifact retrieval and persistence.
- AgentMemoryIndex owns the typed memory metadata projection; the encrypted ContextRegistry remains the content store.
- CoordinationFabric and AgentMailbox own agent communication.
- EventLedger, DecisionJournal and InstitutionalGraph own attributable institutional events, decisions and derived graph knowledge.
- Academy, CareerService and SuccessionRegistry own learning, career and continuity lifecycle.
- Mission Control and Headquarters remain projections of persisted state, not independent activity authorities.

The AOS may add pure planners, contracts, projections and adapters. It may not create replacement authorities.

## Consequences

### Positive
- Existing work is retained.
- A gradual and reviewable integration path is possible.
- Runtime, policy and data compartments remain independent of model reasoning.
- New capabilities can be tested without activating agents or external services.

### Trade-offs
- The integration work is harder than wiring a single framework because each contract must respect existing transactional and authority boundaries.
- Some AOS features will remain proposals until canonical evidence sources and runtime hooks are completed.
- The current mission dispatcher and context retrieval paths need additional evidence/manifest linkage before they satisfy the full AOS target.

## Required invariants

1. A profile, personality, declared specialty, rank, XP or reputation never grants competence or permission.
2. Verified skill evidence must be attributable, current, generation-bound or supported by explicit transfer evidence.
3. Team selection is a proposal. Only the canonical Owner-approved dispatch path authorizes mission execution.
4. Context manifests prove what was selected; they do not grant access. Runtime rechecks ContextRegistry ACLs and PolicyEngine at use time.
5. Untrusted retrieved content never overrides WI policy, system instructions, tool grants or risk classification.
6. C0-C5 clearance, R0-R5 action risk and A0-A5 autonomy tiers remain separate.
7. No agent can self-provision, elevate autonomy, grant privileges or ratify its own proposal.
8. Whetzy remains an independent business/security compartment; no production writes are part of this ADR.
9. Financial intelligence remains research/paper-only; no wallet signing, custody, transfer, token issuance or live trading is enabled.
10. No paid provider, GPU host, notebook overage or hosted service can be enabled without explicit cost approval. Free quotas are finite and non-production.

## Implementation record

The first side-effect-free tranche is in:
- src/wi/agent_operating_system.py
- tests/test_agent_operating_system.py
- docs/WI_AGENT_OPERATING_SYSTEM_MASTER_RECONCILIATION_2026-11-29.md
- docs/WI_AOS_WAVE_ROADMAP_2026-11-29.md

The new planner and context manifest primitives do not authenticate, access databases, retrieve content, call models, issue grants or dispatch tasks. They are not yet integrated with MissionPlanDispatcher or AgentRuntime. Tests are authored, not executed.

## Rejected alternatives

- Rebuild WI around LangGraph, OpenAI Agents SDK, CrewAI or another framework as the system of record.
- Create a second agent registry, skill store, memory service, mission queue, permission engine, approval ledger or financial ledger.
- Bulk activate all 39 profiles.
- Let a model decide or reduce its own action-risk classification.
- Expose Mission Control publicly by weakening its loopback guard.
- Use a paid or overage GPU fallback to sustain autonomous workers.

## Revisit when

Revisit only if exact caller/schema/runtime evidence demonstrates that an existing owner cannot safely support a required capability, and a new ADR specifies migration, rollback, authority boundary, data owner and acceptance tests.
