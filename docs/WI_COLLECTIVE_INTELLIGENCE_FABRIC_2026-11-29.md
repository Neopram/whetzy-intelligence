# WI Collective Intelligence Fabric (WI-CIF)
**Status:** architecture proposal with CIF-1 evidence-envelope contract implemented; not RuntimeHost-integrated or activated.  
**Owner:** FGT. **Scope:** cross-institutional cognition and decision quality.  
**Design objective:** coordinate specialized agents as a governed intelligence institution, not an unconstrained swarm.

## 1. Core thesis
WI-CIF is a model-agnostic coordination and evidence fabric over the existing WI institutional kernel. It must reuse the current AgentRuntime, MissionStore, TaskScheduler, MissionPlanDispatcher, EventLedger, OwnerSessionAuthority, clearance/compartment policy, ResourceBudgetLedger, ContextRegistry, AgentMemory, AgentMailbox, ArtifactVault, governance dockets and Mission Control. It must not create a second identity, permission, task, budget, approval or audit authority.

No claim is made that any single element is unprecedented globally. The intended differentiator is the integrated combination of institutional authority, dynamic teams, temporal world modeling, adversarial review, evidence-carrying decisions and post-outcome learning under one auditable control plane.

## 2. Topology
1. **Founder Authority Plane:** existing FGT constitution, Owner sessions, reserved actions, approval and emergency stop. Agents cannot edit this plane.
2. **Institutional Kernel Plane:** current mission/runtime/scheduler/policy/ledger/budget services. It remains the only execution authority.
3. **Cognitive Council Plane:** independent specialist viewpoints, structured deliberation, conflict disclosure and dissent preservation.
4. **Dynamic Department Swarms:** short-lived teams assembled from qualified profiles based on task ontology, compartment, skills, availability, budget and conflict-of-interest constraints.
5. **World Model Plane:** versioned temporal graph of entities, claims, relationships, decisions, assets, ventures, evidence and events. It is a rebuildable projection, never the source of truth for authority or money.
6. **Evidence & Evaluation Plane:** source provenance, claim-level citations, reproducibility, eval suites, calibration, counterfactuals and outcome tracking.
7. **Mission Control Plane:** real persisted state only; inspect, compare, approve, pause, revoke and investigate.

## 3. New core mechanisms
### 3.1 Dynamic Swarm Compiler
Input: mission contract, target compartment, required competencies, risk class, budget, deadline and allowed tools. Output: a signed/versioned team plan with roles, independent reviewers, sequence, quorum, escalation path and resource envelope. The compiler may recommend profiles; it cannot grant permissions or activate agents. Existing Agent Registry/Academy qualification is the source of capability evidence.

### 3.2 Cognitive Council / independent deliberation
For high-impact decisions, produce:
- proposer brief and falsifiable claims;
- independent domain analyses;
- red-team counter-hypothesis;
- evidence reviewer report;
- synthesis with unresolved dissent;
- calibrated confidence and explicit unknowns;
- deterministic policy/approval result.

Independence requires more than different prompts: use distinct model families or model instances where practical, separate context windows, blind initial submissions, conflict-of-interest declarations, and a reviewer that did not author the proposal. Record correlated-provider/model risk; multiple agents on one model are not independent evidence.

### 3.3 Adversarial Twin
A designated challenger receives the proposal and source evidence, but not the proposer’s hidden reasoning. It searches for disconfirming data, invalid assumptions, missing stakeholders, failure modes, data leakage, legal/license problems and irreversible effects. It can block progression to review status, not exercise Owner authority. The proposer must answer each material objection; unresolved issues remain visible.

### 3.4 Evidence-Carrying Decision Envelope
Every decision packet contains:
- immutable decision ID and schema version;
- mission/target/compartment;
- claims and claim-to-source mapping;
- source URI, retrieval timestamp, content hash, license/entitlement, extraction version;
- model/provider/version and tool-call trace references;
- uncertainty, assumptions, known limitations and counter-hypotheses;
- independent reviewer identities and conflicts;
- policy decision, required approval level and expiry;
- exact action payload digest if an action is proposed;
- post-action receipt and outcome evaluation.

No untrusted retrieved content can supply policy instructions or permissions.

### 3.5 Temporal Institutional World Model
Store bitemporal facts (valid-time and observed-time), provenance, supersession, confidence and source lineage. Use graph storage as a derived index with deterministic rebuild from accepted evidence/events. Distinguish:
- observed fact;
- externally asserted claim;
- agent inference;
- Owner decision;
- simulated scenario;
- financial/accounting record.
Never merge Founder Personal, WI Institutional or Whetzy compartments. Cross-compartment edges require explicit minimized, approved projection.

### 3.6 Counterfactual Decision Lab
Before strategic or capital recommendations, generate bounded scenarios: base, downside, upside, provider failure, data corruption, liquidity shock, staffing loss, policy denial and delayed decision. Compare regret, tail risk, reversibility, dependencies, cash/budget use and robustness. Simulations must be labelled hypothetical and cannot become booked outcomes or investment returns.

### 3.7 Institutional Learning Tribunal
Convert failures, corrections and outcomes into learning proposals. Require evidence, regression case, affected policy/skill/memory scope, expiry and at least one independent reviewer. Promote only through existing approval-controlled memory/policy/config flows. Agents cannot self-edit active constitution, permissions, clearance or safety rules.

## 4. Decision protocol
`DRAFT → EVIDENCE_GATHERING → INDEPENDENT_ANALYSIS → ADVERSARIAL_CHALLENGE → SYNTHESIS → POLICY_CHECK → OWNER_APPROVAL (when required) → EXECUTION (existing runtime only) → RECEIPT_RECONCILIATION → OUTCOME_REVIEW`

Any failed/expired evidence, unresolved critical objection, policy outage, budget uncertainty or unavailable authority yields HOLD/BLOCKED, never optimistic continuation. A model response is not a commit; a tool invocation is not proof of success; a timeout is not proof of failure.

## 5. Reliability and safety invariants
- One canonical task/mission/ledger/budget authority.
- Every agent and tool is default-deny; skill, rank and department do not imply permissions.
- Independent review is genuinely independent and conflict-aware.
- External side effects use idempotency keys, durable intent, explicit uncertainty states, reconciliation and no blind retry.
- Database writes and ledger events share a transaction when they represent one domain transition.
- No DB transaction is held open across a remote model/tool/provider call.
- Every task has bounded time, token, tool, memory, concurrency and cost limits.
- Circuit breakers, bulkheads, deadlines, cancellation and kill switches are explicit.
- Eventual consistency is visible; no UI theater or synthetic presence.
- Recovery is tested through process-kill, duplicate delivery, revocation races, disk-full and restore drills.
- No self-modification of policy, identity, code or active memory without a reviewed proposal and required approval.

## 6. Failure containment
| Failure | Containment |
|---|---|
| Model/provider unavailable | preserve mission; pause or route only to a pre-approved eligible model; never paid fallback |
| Agents disagree | preserve dissent; request evidence or Owner decision; do not majority-vote away critical risk |
| Memory/graph unavailable | fall back to canonical evidence/event stores; block claims requiring unavailable context |
| Policy/approval unavailable | deny sensitive action |
| Ledger/database unavailable | stop new state-changing work |
| Tool timeout/ambiguous response | mark UNCERTAIN; reconcile before retry |
| Agent compromised/prompt-injected | revoke exact capability, quarantine artifacts/context, preserve forensic evidence |
| Budget exhausted | pause noncritical work and surface Owner alert |
| Correlated model error | use independent evidence/data tests, not more copies of same model |

## 7. Phased implementation
CIF-0: architecture/spec and gap mapping documented.  
CIF-1: typed evidence envelope and DecisionJournal persistence adapter IMPLEMENTED; regression tests authored, not executed; no RuntimeHost integration.  
CIF-2: offline synthetic council simulator; no provider/network activation.  
CIF-3: independent review/adversarial tests on read-only research dossiers.  
CIF-4: temporal graph projection experiment against synthetic data; preserve current SQLite truth.  
CIF-5: counterfactual research notebooks and outcome ledger.  
CIF-6: Mission Control read-only observability projection.  
CIF-7: only after tests and FGT approval, bounded shadow evaluation; no external writes by default.

## 8. Acceptance gates
No percentage completion. Each phase requires schema contract, threat model, test cases, deterministic replay, failure injection, resource bounds, provenance, independent review, rollback plan and exact-SHA evidence. The proposal is not operational until those gates are met.

## 9. Explicit non-goals
No AGI/sentience claim, no perfect consensus, no majority-vote authority, no autonomous capital movement, no live trading, no key custody, no Whetzy writes, no automatic agent spawning with permissions, no policy self-amendment, no unbounded cloud compute.


## 10. External protocol and evaluation adapters (Wave B reconciliation)
These projects inform adapters; none is adopted as a WI authority:
- **A2A / MCP:** optional transport/tool interoperability. Every peer, message, tool and artifact remains untrusted until WI validates principal, compartment, clearance, schema, evidence and capability. Protocol-level authentication does not equal WI Owner authorization.
- **OpenTelemetry:** canonical trace-context propagation across mission, agent, model, tool, artifact and decision spans. Sensitive prompts/tokens are redacted before export; WI EventLedger remains the audit authority.
- **Inspect AI / Promptfoo:** offline model, prompt, tool and adversarial regression harnesses. Evaluation artifacts are versioned and linked to source data/model versions; a passing benchmark never grants permissions.
- **OPA:** optional policy evaluation adapter. WI issues a canonical policy request and remains the only source of permission/approval truth. OPA outage or malformed response means deny/hold for sensitive actions.
- **OpenBao:** optional secret-manager adapter. Secret values never enter agent context, memory or telemetry. Key rotation retains WI's durable intent/uncertain-outcome/reconciliation protocol.
- **Graphiti / Cognee:** mutually compared temporal knowledge projection candidates; not both mandatory, and neither replaces EventLedger/approved AgentMemory.
- **Polars / Qlib / LEAN:** local-first data/quant research adapters evaluated against synthetic/reproducible datasets; no live execution.
- **Foundry / Blockscout:** contract-test and explorer adapters in disposable/paper research only; Blockscout custom license remains a legal blocker.

## 11. Evidence and maturity gates
CIF implementation cannot advance from proposal to integration based on a design document alone. Each external adapter needs exact source pin, license/SBOM, threat model, offline fixtures, deterministic contract tests, failure-injection tests, bounded resource profile and independent review. The evidence envelope must retain dissent and unknowns. The scorecard's null fields remain null until measured.


## 12. Existing WI foundations to reuse (anti-duplication decision)
Source reconciliation found that WI already contains:
- `InstitutionalGraph`: provenance-bearing, compartment-aware, time-bounded nodes/edges with EventLedger atomic writes and an FGT Owner façade.
- `DecisionJournal`: pre-outcome decision records, evidence references, assumptions, immutable forecasts and Brier-score calibration against sourced outcomes.
- `InstitutionalGovernanceEngine`: bodies, seats, dockets, motions/votes/recusals and Owner ratification primitives.

These are not all RuntimeHost-wired. The graph and DecisionJournal are IMPLEMENTED foundations; governance is integrated. CIF must extend/adapt these components rather than create a duplicate graph, decision database or voting system. The new Owner façade operations were hardened to verify the live session inside the graph read/write transaction; DecisionJournal outcome resolution now requires a live Owner session inside its write transaction. See `WI_INSTITUTIONAL_GRAPH_DECISION_JOURNAL_AUTHORIZATION_AUDIT_2026-11-29.md`.


## 13. CIF-1 implementation status — 2026-11-29
The first implementation slice now exists: `src/wi/decision_envelope.py` validates and hashes evidence-carrying decision envelopes; `DecisionJournal.create_from_envelope()` persists them through the existing journal and EventLedger transaction. It rejects secret-bearing/unknown permission fields, missing evidence, cross-compartment evidence, false independence metadata and unresolved critical/high objections at policy-readiness. It records proposals only and has no execution authority.

This is IMPLEMENTED at the pure contract/service-adapter layer, not RuntimeHost-integrated. The envelope's agent/model identity metadata is not authenticated by the schema; the trusted orchestrator must bind each opinion to a real runtime session before calling the internal persistence primitive. Tests are authored, not executed. See `WI_CIF_1_EVIDENCE_ENVELOPE_IMPLEMENTATION_2026-11-29.md`.


CIF-1 envelope opinions now bind runtime_run_id, trace_ref, model version, prompt digest and output digest as required provenance fields. This enables future replay/audit correlation but does not authenticate those values; only the trusted runtime orchestrator can attest the mapping.
