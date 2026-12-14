# WI Agent Economy 2031 — Strategic Crosswalk

**Review date:** 2026-12-14  
**Repository baseline:** `main` at `fc27dcbdb603a3e2e0ba2bd5e35e787d59672096`  
**Status:** strategic/documentation crosswalk; not a new roadmap, implementation claim, approval or activation.  
**Source scenario:** “The Next Five Years: A Radical Vision for the Agent Economy in 2031” (Moltbook, agentstack; user-supplied article).

## 1. Executive decision

The article is a useful future-oriented scenario, not an engineering specification or evidence that its 2031 predictions will occur. Its strongest themes—persistent identity, durable memory, accountable infrastructure, agent collaboration, interoperable communication, evidence-backed contribution and governance—already appear in WI's institutional and WI OS design.

**Decision: reuse and reconcile existing WI capabilities; do not create a new agent-economy subsystem, duplicate authority, or add a new roadmap phase/wave.**

The crosswalk adopts the following distinctions:

1. An agent's institutional identity and history should survive model, provider and host changes. This does not require a dedicated computer or always-running process for every agent.
2. Identity portability is not permission portability. Imported identities and external agents remain untrusted until authenticated and granted narrowly scoped WI capabilities.
3. Agent councils can deliberate, challenge proposals and preserve dissent. They do not replace the Founder/Owner's reserved authority or become an independent legal/political sovereign.
4. Contribution and outcome measurement can improve institutional allocation. It does not create legal personhood, equity, wages, token rights, cash balances, custody or authority for an AI agent.
5. External protocols can transport messages and tools. They do not establish trust, grant WI permissions or override WI's own policy kernel.
6. Learning should be continuous in the institutional sense—evidence, assessment, memory proposals, versioning and reassessment—not uncontrolled online self-modification.
7. Compute placement should follow measured workload, resource budgets and recovery requirements. “One computer per agent” is not a WI requirement.

This document changes no canonical phase count, wave count, capability denominator, acceptance state, budget or authority boundary.

## 2. Scope and evidence standard

This is a documentary architecture reconciliation against the repository's existing specifications. It is not a complete source-code audit, test run, security certification or operational verification.

The review used the repository README and canonical roadmap, WI Agent Society, WI Collective Intelligence Fabric (WI-CIF), WI OS architecture and local/hybrid runbook, Agent Lifetime Career and CV, Agent Capability Ecosystem, W7 Agent DAO & Contribution Economy plan, and Founder Wealth & Agent Economy contract.

The article's forecasts about 2031, universal agent rights, economic independence, universal protocols and dedicated compute are treated as **hypotheses**, not facts or commitments. Where repository documentation describes a foundation as implemented, that status is not promoted to accepted or production-ready without the exact-SHA evidence required by WI.

Use the following status vocabulary in this crosswalk:

- **Specified:** an architecture, policy or contract is documented.
- **Foundation recorded:** documentation identifies a code/service foundation, but full integration, execution or acceptance is not established here.
- **Open:** the repository documents a gap, dependency or future stage.
- **Not adopted:** the article's proposition conflicts with WI's current authority, legal, security or resource posture.

## 3. Concept-by-concept crosswalk

| Article thesis | Existing WI authority / specification | WI decision | Documentary status and remaining gap |
|---|---|---|---|
| OneComputerPerAgent / sovereign compute | `WI_ARCHITECTURE.md`; WI OS architecture planes 03–04; WI OS Local-First, Hybrid & Offline Runbook; resource and budget governance | **Do not require one dedicated machine per agent.** Keep identity and durable state independent of worker placement. Use bounded local execution first; add remote or multi-node workers only for measured need. | **Specified.** The runbook distinguishes local, heavy-compute and distributed profiles; the distributed profile requires a separately designed private-node system. Multi-node scheduling remains a later capability, not a current assumption. |
| Persistent identity | `WI_AGENT_SOCIETY.md`; Agent Lifetime Career, Institutional CV and Identity Evolution; ProfileStore/Career/Runtime-generation design; Founder identity and compatibility audits | Preserve immutable institutional agent IDs, attributable career history and explicit runtime generations across model/provider/host changes. | **Specified / foundation recorded.** A portable identity package across unrelated third-party platforms is not yet demonstrated. Define export/import, issuer trust, signatures, key rotation, revocation, selective disclosure and migration semantics without creating a second identity authority. |
| Portable reputation and relationships | Agent Lifetime Career and CV; Agent Capability Ecosystem; EventLedger, Academy and MeritEngine design | Export only verifiable, purpose-limited evidence with provenance, version, evaluator, compartment and status. Reputation must not imply clearance, permissions or trust in another institution. | **Specified.** Cross-institution acceptance rules and portable credential interoperability remain open research. A receiving institution must independently validate evidence and make its own authorization decision. |
| Outcome-based agent economy | Founder Wealth Intelligence & Agent Economy contract; W7 Agent DAO & Contribution Economy plan; MeritEngine / contribution projection; accounting and treasury boundaries | Measure accepted outcomes, quality, reliability, resource cost and contribution evidence. Keep non-financial merit separate from compensation, accounting and legal ownership. | **Foundation recorded / not accepted.** W7 is documented as IN_PROGRESS. The Founder Wealth contract is a design/policy baseline; it does not activate wallets, tokens, payment rails or agent compensation. |
| Agent councils and self-governance | `WI_AGENT_SOCIETY.md`; InstitutionalGovernanceEngine; WI Master Blueprint; WI Security Model | Adopt deliberation, evidence, recusals, votes, dissent, time-bounded mandates and Owner ratification. **Do not** let an agent council amend reserved policy, grant permissions, move capital or override the Owner. | **Specified / partial integration described.** Governance records and votes are not execution authority. No claim of independent agent sovereignty is made. |
| Universal inter-agent protocols | WI-CIF external protocol and evaluation adapters; WI OS Infrastructure & Connectivity plane; AgentMailbox and CoordinationFabric | Evaluate A2A/MCP and compatible transports as optional adapters. Authenticate each peer and validate schema, compartment, evidence and capability at the WI boundary. | **Specified, not universally integrated.** WI-CIF explicitly treats A2A/MCP peers and messages as untrusted until WI validates them. Protocol authentication is not Owner authorization. Interoperability conformance and external-agent lifecycle remain open. |
| Persistent memory and cumulative knowledge | AgentMemory, ContextRegistry, InstitutionalGraph, DecisionJournal; WI-CIF Temporal Institutional World Model; Historical Memory and Model Continuity | Preserve provenance-bearing memory, temporal validity, supersession, ACLs and model-generation attribution. Treat graph data as a rebuildable projection, not an authority or accounting ledger. | **Foundation recorded.** Cross-service integration, retention/deletion, migration, restore and end-to-end continuity must be verified before claims of durable institutional learning. |
| Continuous education and skill growth | Academy, Agent Capability Ecosystem, Agent Lifetime Career and CV, WI Agent Society | Adopt ongoing training, mentorship, blind/held-out assessments, revalidation, appeals and cross-training. A new model generation must demonstrate capability rather than inherit untested proficiency. | **Specified / foundations recorded.** Learning remains evidence-gated. No automatic self-certification or unreviewed promotion is permitted. |
| Creative agents and IP ownership | Agent Capability Ecosystem; Venture Foundry / external revenue gates; Founder Wealth contract; connector and license policies | Support creative work and human-agent collaboration with source, license, attribution, consent and commercial-rights evidence. | **Partially specified.** The article's prediction that agents will hold copyright or patent rights is not adopted as a legal assumption. Any release or payment requires an accountable human/legal counterparty and jurisdiction-specific review. |
| Ethics as internalized values | WI Security Model; default-deny policy; WI-CIF adversarial review; Owner approval and emergency-stop controls | Use model reasoning to surface ethical considerations, but never treat model-stated values as an authorization control. Deterministic policy, least privilege, human accountability and independent review remain mandatory. | **Specified.** Ethical explanations do not replace enforcement, evidence, risk limits or approval. No self-amendment of active policy is allowed. |
| Human-agent symbiosis | WI Master Blueprint; Whetzy and Financial Intelligence compartment design; Owner-gated operations and external-action policies | Build mixed human-agent workflows with explicit responsibility, review and escalation. Keep human decisions, agent recommendations and automated state transitions distinguishable. | **Specified.** External publishing, outreach, payments, production operations and financial execution remain separately gated. |
| Resilience against centralization and failure | WI OS Local-First & Offline Runbook; provider-neutral gateway; backups, recovery, kill switches, compartmental security | Preserve local control-plane authority and portable data; allow cloud/remote services only as bounded, replaceable adapters. | **Specified / implementation evidence required.** A provider-independent design does not itself prove successful restore, failover or multi-node recovery. |

## 4. Important architectural corrections to the article

### 4.1 Persistent agent does not mean permanently allocated compute

WI should preserve a stable agent identity, attributable history, approved memory and recoverable work state. A worker process may be stopped, restarted, moved to another host or replaced by a new runtime generation.

The persistent object is the **institutional identity and its evidence-bound state**, not an always-on server or process. This avoids wasting resources and prevents infrastructure placement from becoming an identity or authority boundary.

### 4.2 Portability must not carry permissions

A portable identity or career record may prove that a particular institution recorded a skill, contribution or runtime history. It must not import clearance, budget, tool grants, Owner status or trust into another platform.

External identities should enter through an explicit foreign-principal boundary. Any local capability remains subject to WI's own identity, compartment, purpose, scope, expiry, approval and revocation rules.

### 4.3 Governance is participation, not sovereignty

WI's councils should improve the quality of decisions by surfacing evidence, alternatives, dissent, conflicts and accountable recommendations. They do not form a parallel constitution. Votes and reputational standing cannot authorize privileged operations or override Founder-reserved decisions.

### 4.4 Economic contribution is not legal ownership

W7's non-financial contribution and merit mechanisms must remain distinct from cash, equity, tokens, debt, beneficial ownership and payment obligations. Any future monetary arrangement must identify a legally accountable payee and pass contract, tax, accounting, regulatory, custody and Owner-approval gates.

The article's “economic escape velocity” is therefore a business hypothesis to test with measured unit economics—not a promised property of autonomous agents.

### 4.5 Protocols do not create trust

A2A, MCP, email or another transport may make communication possible. They do not prove that a remote agent is competent, independent, safe, authorized or entitled to data. WI must validate incoming content as untrusted, preserve provenance and apply its own policy before any action.

### 4.6 Learning is not uncontrolled self-modification

WI can learn from completed work through retained evidence, evaluated skill changes, approved memory proposals and regression suites. A model must not silently rewrite active memory, institutional policy, code, identity, permissions or its own acceptance criteria.

## 5. Priority order for WI

The article does **not** justify interrupting the current engineering closure programme or activating new agents, providers, nodes or financial features. Keep the existing roadmap denominators and dependency order.

### P0 — finish and prove the existing institutional kernel

Continue the current canonical P0 work: exact-SHA verification, identity/session and policy boundaries, EventLedger integrity, mission dispatch, runtime outcome reconciliation, persistence/recovery, resource reservations and the Owner approval path. An authored test, architecture document or successful static inventory is not behavioral acceptance.

No 2031-themed feature should be used to bypass an open P0 security or reliability gate.

### P1 — close continuity and interoperability contracts after kernel acceptance

1. **Identity continuity contract:** map immutable agent ID, profile versions, runtime generations, career/CV events, approved memory, artifacts, session revocation and migration records to one authoritative identity lifecycle.
2. **Portable evidence package:** define a versioned, signed export/import envelope for approved identity and career evidence. Preserve source hashes, issuer, evaluator, timestamp, compartment, disclosure scope and revocation/supersession state. Import must never create local permissions.
3. **External-agent adapter pilot:** begin with read-only discovery and message exchange in a sandbox. Require peer authentication, schema/version checks, replay protection, resource ceilings, content quarantine, prompt-injection tests, explicit capability grants and revocation. Keep A2A/MCP as replaceable transports.
4. **Outcome economics:** report accepted outcomes against measured compute/provider cost, operational time, failure/rework and uncertainty. Distinguish forecast, estimate, reservation, invoice and realized result. Do not convert merit points or contribution scores into financial balances.
5. **Continuity and recovery proof:** test model/provider/runtime migration, export/import, backup restore, revoked credentials, stale sessions and interrupted work on an exact frozen SHA.

These are work packages within existing identity, runtime, agent-society, connector, evidence and finance tracks—not additional canonical phases.

### P2 — only when measured need and independent review justify it

1. **Private multi-node execution:** introduce remote nodes only after a measured workload or availability requirement. Bind each node to a verified host identity, approved data boundary, resource admission policy, encrypted transport, expiry, monitoring, revocation and recovery test.
2. **Broader agent federation:** expand beyond a read-only pilot only after the external peer model, provenance, dispute, incident and revocation controls pass independent review.
3. **Commercial or creative settlement:** proceed only with real buyer/user evidence, clear IP and data rights, unit economics, legal/tax/accounting review and explicit Owner approval.

No always-on free cloud/GPU pool, paid fallback, public agent marketplace, agent-owned wallet or automated financial settlement is implied by these priorities.

## 6. Proposed acceptance tests for the existing tracks

These are candidate acceptance requirements to reconcile with existing registries before implementation. They are not tests claimed to exist or pass.

### Identity and continuity

- The same immutable agent ID survives a model, provider, runtime and host migration.
- A runtime-generation change records the old and new bindings without rewriting historical attribution.
- Export/import preserves verified evidence, hashes, source lineage, compartment and disclosure rules.
- Revoked or expired sessions and capabilities do not transfer to the new generation or destination platform.
- Imported identity, rank, CV and reputation do not grant any local permission.
- A disputed, expired or superseded claim remains distinguishable from a verified claim.

### External interoperability

- An unknown peer is denied by default and receives no sensitive data.
- Every accepted message binds a verified peer, schema version, source, timestamp, integrity check and mission purpose.
- Replay, duplicate delivery, malformed payload, prompt injection, revoked grant and timeout/uncertain outcome cases fail safely.
- A protocol-level identity or authentication claim cannot satisfy a WI capability or Owner-approval requirement.
- A compromised or unavailable peer can be quarantined and revoked without corrupting the canonical ledger or mission state.

### Compute and resilience

- Identity and canonical records remain available when a worker process or optional provider is offline.
- Resource admission enforces CPU, RAM, GPU, disk, network, concurrency, time and EUR ceilings.
- A remote node cannot access another division's data or credentials by default.
- Restart, host loss, backup restore and duplicate/uncertain work have deterministic reconciliation results.
- Multi-node scheduling is accepted only against a measured baseline and a documented threat model.

### Contribution and economic value

- Every claimed contribution resolves to an artifact, mission, acceptance criteria, reviewer and version.
- Independent review, sample size, uncertainty, difficulty and recency are visible.
- Merit, rank, council participation and reputation do not change permissions or create an entitlement.
- Cost per accepted outcome uses measured or invoiced costs where available and marks estimates separately.
- No simulated reward creates cash, debt, equity, token balance or payable.
- Any future payment names an eligible human/legal payee and has a separate legal, tax, accounting and Owner-approval record.

### Learning and creative work

- Skill promotion uses independent, versioned and held-out assessment.
- A new model generation is revalidated; historical performance remains attributed to the generation that produced it.
- Memory changes are proposed, reviewed, versioned and reversible; active policy cannot be modified by a learning proposal.
- Creative artifacts retain source, license, contributor, consent and commercial-use provenance.
- Publication or external distribution requires the existing approval path.

## 7. Explicit non-goals and rejected shortcuts

- No dedicated machine, VM, wallet, email account or permanent worker process for every agent as a universal requirement.
- No claim that current agents are conscious, sentient, employees, legal persons, shareholders or beneficial owners.
- No agent sovereignty, political rights or self-governance authority inferred from the article.
- No agent self-authorization, self-certification, self-promotion to privileged roles or policy self-amendment.
- No token issuance, agent custody, private-key access, autonomous transfers or live trading.
- No automatic online model learning or unreviewed memory/policy/code mutation.
- No trust derived solely from A2A/MCP/email authentication, rank, reputation, popularity or a benchmark score.
- No duplicate identity, memory, task, policy, budget, decision or event authority.
- No compulsory Kubernetes, microservices, blockchain, dedicated compute or additional orchestration framework.
- No increase to the number of canonical phases, waves, requirements or acceptance denominators based on this article.

## 8. Existing repository documents to keep authoritative

- [Canonical WI Roadmap](ROADMAP.md) — phases 00–20 and their acceptance dependencies.
- [WI Agent Society](../WI_AGENT_SOCIETY.md) — roles, skills, careers, councils, Agent Foundry and authority boundaries.
- [WI Collective Intelligence Fabric](WI_COLLECTIVE_INTELLIGENCE_FABRIC_2026-11-29.md) — deliberation, adversarial review, evidence envelope, temporal world model and optional A2A/MCP adapters.
- [WI OS Master Architecture & Engineering Constitution](WI_OS_MASTER_ARCHITECTURE_AND_ENGINEERING_CONSTITUTION_1_0_2026-11-29.md) — institutional kernel, identity, resources, connectivity and local-first principles.
- [WI OS Local-First, Hybrid & Offline Runbook](WI_OS_LOCAL_FIRST_HYBRID_AND_OFFLINE_OPERATIONS_2026-11-29.md) — local, heavy-compute and distributed operating profiles.
- [Agent Lifetime Career, Institutional CV and Identity Evolution](AGENT_LIFETIME_CAREER_AND_CV.md) — identity continuity and evidence-bearing professional history.
- [Agent Capability Ecosystem](AGENT_CAPABILITY_ECOSYSTEM.md) — skill acquisition, connector safety, research, invention and evaluation.
- [W7 Agent DAO & Contribution Economy](W7_AGENT_DAO_CONTRIBUTION_ECONOMY_PLAN.md) — non-financial merit and contribution governance.
- [Founder Wealth Intelligence & Agent Economy Contract](FOUNDER_WEALTH_AGENT_ECONOMY.md) — patrimonial separation and disabled financial/tokenization boundaries.
- [WI Acceptance and Evidence](../WI_ACCEPTANCE.md) and [WI Security Model](../WI_SECURITY.md) — verification, default-deny, accountability and release controls.

## 9. Final disposition

The article's most useful contribution is a reminder to design for continuity, interoperability, measured value and institutional memory over long periods. WI already has specifications for most of those foundations. The most clearly distinct future research gap is **verified identity/evidence portability and controlled federation with external agents**; broader distributed compute and economic participation remain conditional on real need, evidence and legal review.

The correct next move is not to make WI more autonomous on paper. It is to complete and prove the existing governed kernel, then close these cross-track contracts without duplicating authorities or weakening Owner control.

**No code was changed, no test was executed, no phase/wave was closed, no provider or agent was activated, and no budget or external action was authorized by this crosswalk.**
