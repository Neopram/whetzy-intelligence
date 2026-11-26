# WI Behavioral Science Institute — Adaptation Audit Batch 19

**Date:** 2026-11-26  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Reference implementation branch:** `feature/master-continuation-execution-program`  
**Reference master-program branch:** `program/wi-2.0-master-transformation`  
**Mode:** static source, documentation and test-contract inspection; no application code changed; no tests executed.

## 1. Decision and integration location

The user's Institute for AI Behavioral Science concept is incorporated as a permanent scientific capability within WI 2.0, not as a thirteenth wave or parallel application/runtime/database.

- Primary owner: CAP-18 — Adaptive Institution, Agent Workforce & Open-Ended Capability Evolution.
- Primary wave: W4 — Agent Academy / adaptive workforce.
- Canonical architecture and no-duplicate boundary: CAP-16 / W0.
- Runtime evidence: CAP-01 / W1.
- Security and compartments: CAP-13 / W1.
- JARVIS/Owner presentation: CAP-02 / W2.
- Longitudinal memory: CAP-03 / W3.
- Academy and mentorship: CAP-04 / W4.
- Controlled research: CAP-05 / W5.
- Production acceptance: CAP-14 / W11.

The master-program branch now contains `docs/WI_AI_BEHAVIORAL_SCIENCE_INSTITUTE_ADAPTATION.md`, the Institute integration subsection in `docs/WI_2_0_MASTER_TRANSFORMATION.md`, and expanded acceptance criteria in `config/wi_2_0_transformation_acceptance.json`. These commits are on PR #20's program branch and are not yet merged into the audit branch or main. Do not treat cross-branch presence as integrated code.

## 2. Source-to-capability crosswalk (P09 partial)

| Institute concern | Canonical WI source | CAP / wave | Static status |
|---|---|---|---|
| Agent identity and actual execution | agent/profile registry, runtime, scheduler, task/action ledger | CAP-01 / W1 | Foundations exist; host dormant/opt-in and no production execution evidence |
| Executive explanation and briefing | Mission Control, JARVIS, DecisionJournal | CAP-02 / W2 | Partial; route confidentiality P0 blocks new sensitive projections |
| Longitudinal memory and model continuity | EventLedger, AgentMemoryIndex, ContextRegistry, LearningMemory | CAP-03 / W3 | Partial; encryption provider, retrieval wiring, ACL and lifecycle gates remain |
| Skills, mentoring and assessed learning | AcademyService, CareerService, MeritEngine, KnowledgeRegistry | CAP-04 / W4 | Foundations exist; ACL mismatch and multi-projection transaction issue |
| Controlled behavioral experiments | ExperimentGovernance patterns, EventLedger; AQIL registry remains AQIL-only | CAP-05 / W5 plus CAP-18 | Generic behavioral experiment contract not established; requires domain audit |
| Privacy and safety | Policy, sessions, compartments, InstitutionalGovernanceEngine, ContextRegistry | CAP-13 / W1 | Partial; Mission Control and graph service authorization defects |
| Canonical institution and Digital Twin | InstitutionalGraph, Digital Twin calculators, Venture/Asset registries | CAP-16 / W0 | Partial; existing graph is not yet a secure complete institutional twin |
| Scientific Institute and adaptive workforce | Agent Society/Career/psychology specs, graph, coordination, Academy, succession | CAP-18 / W4 | Design and service foundations exist; no operational behavioral science institution proven |
| Production operation | local verification, Mission Control, UI, backup/restore and deployment controls | CAP-14 / W11 | BLOCKED; tests have not been executed in this batch |

This is a partial crosswalk for the Institute, not completion of the full 205 historical controls → 18 CAP → 12 wave traceability exercise. P09 remains open.

## 3. Existing services: reuse decision

### Reuse directly as authoritative sources (subject to their existing acceptance gates)

- `src/wi/ledger.py` / EventLedger: historical event evidence.
- `src/wi/agent_memory.py` / AgentMemoryIndex and `src/wi/context_registry.py`: scoped memory metadata and encrypted content.
- `src/wi/academy.py`: curricula, enrolment, assessments, certification and mentorship.
- `src/wi/career.py` and `src/wi/merit.py`: career history and independently assessed non-financial merit.
- `src/wi/coordination.py`: authenticated messaging, handoffs, dissent and learning proposals.
- `src/wi/institutional_governance.py`: councils, committees and evidence-backed governance.
- `src/wi/institutional.py`: graph, decision journal and opportunity records, after security/atomicity remediation.
- `src/wi/succession.py`: critical-role succession.
- Existing runtime/scheduler/model gateway and Mission Control: real execution state and presentation.

### Do not repurpose blindly

- `src/wi/aqil_experiment_registry.py` is AQIL/financial research specific.
- `src/wi/experiment_governance.py` is coupled to the commercial evidence ledger and its domain.
- `src/wi/digital_twin.py` currently contains deterministic economics/capacity calculators, not a complete institutional Digital Twin.
- `docs/AGENT_SOCIETY_GOVERNANCE.md` is explicitly design-only and says no agents are running.
- `docs/CONTINUOUS_INTELLIGENCE_COORDINATION.md` says CoordinationFabric is not yet attached to Mission Control, a worker or external transport.

The correct approach is extend canonical contracts only where the audit demonstrates a real gap. Do not create a second graph, event ledger, agent directory, career service, Academy, memory store, experiment platform or dashboard.

## 4. New source-confirmed blockers discovered during Institute mapping

### BS-GRAPH-01 — InstitutionalGraph mutations are not authenticated

At `src/wi/institutional.py`, `InstitutionalGraph.add_node` and `add_edge` accept caller-supplied `actor_id`, defaulting to `WI`. The service has no OwnerSessionAuthority/runtime SessionAuthority verifier and does not bind mutation authority to a trusted principal.

**Impact:** an application/API layer must not expose these writes as trusted agent activity. The source service itself needs an authenticated principal contract before production use.

### BS-GRAPH-02 — InstitutionalGraph reads are not compartment-filtered

`InstitutionalGraph.neighbors(node_id, relation=None)` returns incoming/outgoing relations without a principal, compartment or access-scope argument.

**Impact:** a future Social Intelligence Graph/Explain Everything endpoint cannot safely call this method for cross-compartment data. Add authorized query methods or a secure projection service; do not rely on UI filtering.

### BS-GRAPH-03 — Graph projection and event evidence are not atomic

The graph writes to its SQLite projection, then appends to EventLedger separately. The constructor also does not enforce that its database path matches `ledger.database`, unlike AgentMemoryIndex, which explicitly enforces shared DB identity with both EventLedger and ContextRegistry.

**Impact:** split DB configuration or failure between writes can create projection/evidence divergence. Require canonical DB identity or an explicit transactional/outbox design, migration tests and rebuild verification.

### BS-COORD-01 — Coordination thread access is broader than participant-only

`CoordinationFabric.thread` builds an allowed set from the caller, Owner and all agents reachable through shared compartments, then returns messages whose sender and recipient are both in that set. An unrelated third agent in the same compartment can therefore see a thread it did not participate in.

Existing `tests/test_coordination.py::test_thread_scoped_by_compartment` tests only that an agent in a different compartment cannot see the thread. It does not test three agents in one compartment.

**Impact:** compartment equality is not equivalent to need-to-know. The Institute social graph and conversation observatory must use participant/explicit delegation ACLs, unless FGT expressly defines a shared departmental thread policy and tests it.

### BS-ACADEMY-01 — Academy assessment and KnowledgeRegistry writes span transactions

`AcademyService.record_assessment` writes assessment attempt, enrollment event and EventLedger event in a transaction, then invokes `knowledge_registry.record_assessment` afterward. The second projection is not part of the first transaction.

**Impact:** a downstream exception can leave Academy evidence without the corresponding knowledge assessment. Need an atomic shared-DB transaction or an idempotent outbox/reconciliation contract before claiming an end-to-end scientific learning record.

## 5. Test inventory and coverage reality

Static test inventory on the pinned continuation branch:

| Test file | Test methods | Coverage evidenced by names/source | Important missing evidence |
|---|---:|---|---|
| `tests/test_institutional.py` | 10 | Graph provenance/basic endpoint/confidence; decision forecast/Owner resolution; opportunity transition/terms/source validation | Graph auth, compartment read filter, shared DB enforcement, atomic write, supersession, retention, migrations |
| `tests/test_coordination.py` | 9 | Authenticated messages, idempotency, recipient inbox, compartment boundary, thread compartment, metadata-only ledger | Same-compartment nonparticipant thread access; revocation during read; retention enforcement; explicit participant ACL |
| `tests/test_agent_memory.py` | 16 | Owner/Agent auth, context allowlist, data class, append-only lifecycle, encrypted artifact evidence, supersession | Full runtime retrieval integration and retention/deletion propagation across all derived projections |
| `tests/test_academy.py` | 9 | Immutable curriculum, prerequisites, independent assessment, self-assessment denial, rubric, mentorship, descriptive promotion/succession | Actual runtime-produced artifact ACL path and Academy↔KnowledgeRegistry atomicity |
| `tests/test_merit.py` | 4 | Independent assessment, self-assessment denial, invalidation flags, evidence completeness | Calibration across task cohorts/model generations and uncertainty/sample thresholds |
| `tests/test_experiment_governance.py` | 9 | Zero-budget immutable plans, missing measurement UNKNOWN, stop rules, outcome uniqueness, evidence validation | Generic behavioral-science schema, cohort randomization, model/runtime generation, replication and causal/statistical review |
| `tests/test_succession.py` | 3 | Independent readiness, Owner ratification, permissions separation | Succession coverage and operational handover across actual runtime |
| `tests/test_mission_control.py` | 72 | Several authenticated Owner routes and static UI/API contracts | 198-route complete authorization/data-class matrix; P0 GET leaks documented in Batch 18 remain |

Counts are static method-name inventories. They do not prove execution or pass status. No tests were run in Batch 19.

## 6. Corrections to adaptation status

The Institute design can reuse a large number of existing service foundations, but its production integration is blocked by:
1. Mission Control unauthenticated sensitive GET projections (Batch 18).
2. InstitutionalGraph service-level auth and compartment read filtering.
3. Graph projection/event atomicity and canonical database enforcement.
4. Coordination thread participant/need-to-know scope.
5. Academy artifact ACL and multi-projection atomicity.
6. No verified generic behavioral experiment contract.
7. No demonstrated behavioral measurement schema with model-generation cohort, sample-size and uncertainty.
8. No verified single authenticated read model shared by JARVIS, Mission Control and Headquarters.
9. No executed local test evidence / CAP-14 production certification.

Human Agency Preservation Index remains a research design proposal only. No human data should be collected before consent, privacy and ethics review.

## 7. P04/P06 progress and remaining audit work

This batch advances semantic source review (P04) and method-to-requirement/test review (P06) for:
- institutional graph and decision journal;
- agent coordination and social-thread access;
- Academy assessment and mentorship;
- memory and behavioral evidence boundaries;
- experiment governance fit.

P07 route inventory remains partial; the 198 route/method patterns require a route-by-route auth/data-class/UI/test map. P08 configuration/schema validation remains partial. P09 is advanced only for the Institute-to-CAP crosswalk; the full legacy-control mapping remains pending. P10 remains blocked/not executed. No application source changes, tests, CI, merges, deployment, provider activation or Whetzy access occurred.

## 8. Required next actions

1. Continue P04/P06 over remaining modules, including full institutional governance, career, merit, succession, knowledge registry, memory, runtime and Mission Control consumers.
2. Finish P07 with route → method → auth → data class → response schema → UI consumer → test → audit logging.
3. Finish P08 with every JSON/schema consumer, defaults, env overrides, secret references and fail-closed behavior.
4. Finish P09 by reconciling all 205 historical controls to 18 CAPs and W0–W11 with stable IDs and no double-counting.
5. Only after W0 exit evidence and branch reconciliation, prepare implementation prompts for the P0 graph/coordination/Academy/Mission Control corrections.
6. Keep CAP-18 IN_PROGRESS and CAP-14 BLOCKED until evidence requirements pass.
