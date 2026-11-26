# WI Career, Memory, Merit & Succession Service Boundary Audit — Batch 20

**Date:** 2026-11-26  
**Source baseline:** PR #14 continuation branch `feature/master-continuation-execution-program`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Scope:** P04 semantic source review and P06 method/test contract review for career, merit, succession, legacy LearningMemory, Academy consumers and governance.  
**Mode:** static inspection only; no source changes, no tests executed.

## 1. Executive result

The Institute can reuse meaningful existing career, merit, Academy, memory and succession foundations. However, several service classes accept caller-supplied identity strings rather than verifying trusted sessions themselves. Some are safe only when called behind a trusted authenticated façade. The audit must map every consumer and ensure no HTTP/UI route exposes these primitives directly.

The legacy `LearningMemory` module is not a suitable canonical store for the Institute: it is a raw-ID proposal/promotion primitive, lacks trusted session verification, does not enforce append-only projection rows and is not connected as the active agent memory retrieval system. The canonical memory path remains AgentMemoryIndex + ContextRegistry.

## 2. Source-confirmed service boundaries

### CAREER-01 — CareerService accepts caller-supplied actor identity

Source: `src/wi/career.py`

- `CareerService.record()` accepts `agent_id`, `actor_id`, `actor_version`, department and payload as strings.
- It validates event type and selected payload fields, but does not receive or verify an Owner/Agent session.
- It appends to EventLedger under the supplied actor ID.
- `institutional_cv()` reads up to 10,000 events for an aggregate and returns their payloads in the projection.

The career event ledger is valuable and the module correctly separates rank/position/skill from permissions, but the service is not independently authenticated.

**Required closure:** inventory all callers. Keep writes behind Academy/Owner/runtime trusted-session façades or add an explicit verified-principal dependency to the service. Never accept a raw `actor_id` from an HTTP body as identity. Protect CV reads by Owner or agent-self/authorized compartment scope and redact payload fields by data class. Add spoofed actor, unauthorized read and cross-compartment tests.

### MERIT-01 — MeritEngine accepts evaluator identity as data

Source: `src/wi/merit.py`

- `MeritEngine.assess()` accepts `evaluator_id` and `actor_version` as caller-provided strings.
- It rejects self-assessment and requires evidence references, sample size and all rubric dimensions.
- It does not verify that evaluator_id is an authenticated agent, qualified assessor, independent reviewer or authorized for the department.
- It records non-financial points and explicitly records `permissions_changed=False`, which is a correct boundary.

**Required closure:** all calls must be behind authenticated assessor verification (AcademyService currently provides an assessor-session wrapper with scope checks). Either enforce trusted principal verification in MeritEngine or make the façade-only boundary explicit and unbypassable. Add unauthorized evaluator, wrong department, stale credential, conflict and correlated-review tests. Merit never grants access or authority.

### SUCCESSION-01 — SuccessionRegistry uses raw Owner/actor identifiers

Source: `src/wi/succession.py`

- `create_role()`, `add_candidate()` and `assess_readiness()` accept raw actor/assessor strings.
- `appoint_successor()` checks `owner_id == self.owner_id`, but both are strings; this is not authentication.
- The module records evidence refs/sample size/runtime version and separates succession from permissions, which is correct.
- Projection writes and EventLedger appends are separate operations in create/add/assess/appoint paths.
- Candidate rows are updated in place; there is no append-only candidate assessment history table in this service.

**Required closure:** use AcademyService or a trusted Owner/runtime session façade for all mutations. Bind the assessor identity and evidence to a verified session and qualified scope. Make assessment history append-only; role current-state can remain a projection. Use shared transaction or outbox/idempotent reconciliation for ledger events. Add forged-owner, forged-assessor, repeated assessment, failure-between-writes and stale candidate tests.

### LEARNING-01 — Legacy LearningMemory is not the canonical memory service

Source: `src/wi/learning_memory.py`

- Constructor accepts a non-empty `owner_id` string; no OwnerSessionAuthority or RuntimeSessionAuthority is injected.
- `propose()` accepts raw author_id and writes a proposal row, then appends the ledger event separately.
- `review()` accepts raw reviewer_id; it prevents author self-review and requires two positive reviewers before owner promotion, but does not verify reviewer identity, qualification, independence or conflicts.
- `promote()` checks a raw owner_id string against configured owner_id, not a trusted session.
- Proposal/review/memory version tables do not have append-only update/delete triggers; promotion mutates proposal status and prior active version flags.
- Database path equality with EventLedger is not enforced; writes and ledger appends are not atomic.
- `list_memory()` filters by supplied reader_id and compartments but does not verify the reader principal.
- Existing docs/audit state say the module is a legacy primitive used for aggregate counts; its proposal/review/promote path is not connected to the active app.

**Required closure:** do not wire this module into the Institute. Reuse AgentMemoryIndex + ContextRegistry as canonical. If legacy records must be migrated, create a one-way audited migration with source IDs and hashes. Mark the legacy service as non-production/unsupported for writes until it is either hardened or retired. Do not duplicate its schema in a new behavioral store.

### ACADEMY-02 — Academy is the trusted façade, but cross-service atomicity remains incomplete

Source: `src/wi/academy.py`

- AcademyService requires OwnerSessionAuthority, runtime SessionAuthority and ArtifactVault.
- `_verify_evidence()` checks learner-attributed runtime events, completed mission/task/run, encrypted artifact state/hash, expiry, learner and assessor ACL membership.
- `record_assessment()` verifies an authenticated assessor session and prevents self-assessment; it writes Academy records and ledger event transactionally.
- It then calls KnowledgeRegistry.record_assessment separately, creating a multi-projection failure window (Batch 19).
- The documented artifact ACL mismatch means actual runtime-created artifact access may not include the assessor, while tests manually create broader ACLs.

**Required closure:** fix the artifact-sharing/assessment authorization contract without broadening artifact ACL by default. Use a scoped one-time evidence grant or an atomic assessment evidence workflow, bound to learner, assessor, artifact, skill, purpose and expiry. Add a test that uses a real runtime-produced artifact with its actual ACL, not a hand-crafted broader fixture. Add idempotent recovery if KnowledgeRegistry write fails.

### GOV-01 — InstitutionalGovernanceEngine is a stronger reference pattern

Source: `src/wi/institutional_governance.py`

- Constructor requires trusted Owner and runtime session authorities.
- It checks configured constitutional Owner identity against the runtime Owner.
- It validates configured agents and uses explicit session verification for privileged operations.
- Its governance journal and votes have append-only/immutability triggers and conflict-of-interest/self-vote protections in tests.
- A governance resolution remains a record; it does not grant runtime permissions or execute external actions.

Reuse this authentication and governance pattern where applicable, without copying the governance engine or treating votes as authorization.

## 3. Static test inventory and contract coverage

| Test file | Methods | What is covered | Remaining gaps |
|---|---:|---|---|
| `tests/test_institutional_governance.py` | 18 | Full governance/Owner ratification, decision alternatives/dissent/outcomes, append-only journal, forged Owner ID, registered agents, author abstention, vote immutability, concurrency, recusals and one-time ratification | Full service/route matrix, restart/revocation, cross-compartment evidence and end-to-end UI flows |
| `tests/test_career.py` | 5 | Lifetime CV, runtime generations, self-certification, position/clearance separation, failed migration | Authenticated actor binding, CV self-read ACL, cross-compartment payload redaction, invalid event provenance |
| `tests/test_merit.py` | 4 | Non-financial recognition, self-assessment, invalidation flags and dimension/evidence requirements | Authenticated evaluator, assessor qualifications, conflict/correlation and department scope |
| `tests/test_succession.py` | 3 | Independent readiness, Owner ratification semantics and permission separation | Authenticated Owner/assessor, append-only assessment history, DB/ledger atomicity and recovery |
| `tests/test_learning_memory.py` | 3 | Two independent raw-ID reviews, summary counts and rejection | Authenticated identities, append-only rows, atomic writes, ACL, retention, replay and migration |
| `tests/test_academy.py` | 9 | Authenticated Academy sessions, evidence checks, mentor assignment, self-assessment denial, promotion/succession semantics | Actual runtime artifact ACL path, KnowledgeRegistry atomicity and restart/recovery |
| `tests/test_agent_memory.py` | 16 | Owner/Agent sessions, encrypted ContextRegistry, scope/data class, append-only index, supersession, revocation | Full application retrieval wiring and all derived-index deletion/retention paths |

Counts are static test method declarations. No test execution or pass claim is made.

## 4. Institute-specific reuse decisions

1. Use CareerService for the attributable professional timeline only after write/read authorization is bound to trusted principals.
2. Use AcademyService for learning/mentoring workflows after resolving artifact ACL and multi-projection consistency.
3. Use AgentMemoryIndex + ContextRegistry for longitudinal memory; do not activate legacy LearningMemory's raw-ID API.
4. Use MeritEngine for non-financial contribution evidence only through an authenticated, independent evaluator façade.
5. Use SuccessionRegistry through trusted Owner/assessor façades; retain a separate permission-provisioning decision.
6. Use InstitutionalGovernanceEngine for proposals, dissent, votes and ratification; governance consensus never grants permissions.
7. Do not treat agent work-style measures, merit points, career rank or social graph centrality as authority, skill certification or human-like psychological states.

## 5. P04/P06 status after Batch 20

P04 source inspection advanced for institutional governance, career, merit, succession, legacy learning memory, Academy and AgentMemoryIndex. P06 test-contract review advanced for the corresponding test files. This is still a selected-module audit; it does not complete the 135-module semantic review or 1,015-method traceability.

P07 remains partial across 198 HTTP patterns. P08 remains partial across configuration/schema consumers. P09 remains partial; the Institute mapping covers 9 CAPs but does not reconcile all 205 historical controls. P10 not executed. No application code changes, test execution, CI, merge, deployment, provider activation or Whetzy access occurred.

## 6. Next audit targets

- Trace every consumer/call site for CareerService, MeritEngine, SuccessionRegistry and LearningMemory; confirm trusted façades and no direct HTTP bypass.
- Inspect KnowledgeRegistry transaction contract and Academy's failure recovery.
- Inspect institutional graph mutation/read consumers and Mission Control routes.
- Continue module-by-module P04/P06, then finish P07/P08/P09 before any source implementation.

## 7.1 Consumer-trace refinement — trusted Academy façade observed

A subsequent caller trace on the same pinned source confirms:
- RuntimeHost constructs CareerService, MeritEngine and SuccessionRegistry and passes them into AcademyService.
- The inspected AcademyService call sites invoke CareerService only after authenticated Owner/Agent or assessor session verification.
- SuccessionRegistry create/add/appoint calls are wrapped by AcademyService Owner authentication; readiness assessment is wrapped by AcademyService assessor authentication and evidence verification.
- MeritEngine.assess is called through AcademyService after _agent(assessor_token), assessor-skill qualification and _verify_evidence().

This is a positive architectural boundary: the current primary application path uses AcademyService as a trusted façade. The service primitives themselves remain unauthenticated and must not be exposed directly by new HTTP routes, plugins, scripts or future Institute APIs. P04 still needs a complete repository-wide call-site inventory to prove there are no other callers. The identified Academy multi-projection transaction and actual artifact ACL issues remain open.
## 7.2 KnowledgeRegistry assessment persistence

Source: src/wi/training.py::KnowledgeRegistry.record_assessment.

- KnowledgeRegistry writes skill_assessments to its database, then appends the academy.skill_assessed EventLedger event separately.
- It accepts evaluator_id and actor_id as caller-supplied strings and does not verify a trusted session itself.
- RuntimeHost constructs KnowledgeRegistry on the canonical WI database and injects it into AcademyService; the inspected production call is from AcademyService after assessor session, skill-scope and runtime-artifact evidence verification.
- AcademyService and KnowledgeRegistry both persist an assessment representation. The second write is not part of AcademyService's transaction, and the ledger append inside KnowledgeRegistry is a separate transaction from the skill_assessments row.

Required closure: keep KnowledgeRegistry behind AcademyService; unify assessment persistence under one transaction or an idempotent outbox/reconciliation contract; bind both representations to the same immutable assessment ID, source evidence, assessor runtime generation and event ID; add failure injection/replay tests.