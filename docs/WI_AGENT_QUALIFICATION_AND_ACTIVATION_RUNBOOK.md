# WI Agent Qualification and Controlled Activation Runbook

**Status:** activation procedure, not authorization. **Owner:** FGT. **Default:** no agent principals, no running workers, no external capabilities.

## 1. Hard preconditions

Do not start enrollment or runtime activation until:
1. Exact integration SHA passes JSON/config integrity, Python compilation, full unit/HTTP suite and required recovery/concurrency tests.
2. Trusted host has protected secret handling, encrypted artifact storage, context prerequisites, durable database/ledger and bounded shutdown.
3. The selected model/provider has verified current terms, data policy, availability, zero-cost quota (or explicitly approved budget), held-out benchmark evidence and an allowed data class. No paid fallback.
4. Role charter, home department, allowed compartments, required skills, task scope, supervisor and kill-switch path are explicit.
5. Mentor and assessor have independent skill evidence, available capacity and compartment compatibility; neither is the learner or author of the work being assessed.
6. FGT approves the exact cohort, model/runtime, scope, data class, budget and expiry.

If any item is missing, status is BLOCKED. Configuration is not consent.

## 2. Qualification sequence

### Q0 — Registry integrity
Run from a clean checkout:
    python scripts/wi_institutional_roster_audit.py --pretty
    python scripts/verify_wi.py

Review the reported SHA, counts, errors and exit code. This audit is static and does not prove execution readiness.

### Q1 — Profile and role charter
Review the permanent agent ID, mandate, home department, reporting line, proposed mentor, declared traits, specialties, career seed and target skills. Separate declared style from measured work behavior. Resolve identity, department and room references before enrollment.

### Q2 — Academy learning
Use the existing Academy service and canonical curriculum IDs. Enrollment must be performed by an authenticated eligible agent principal; do not write directly to Academy tables to simulate enrollment. Resolve prerequisites within the principal's authorized department scope.

### Q3 — Practice and evidence
Assign bounded practice missions. Persist attributable runtime results and artifacts. Assessment requires learner/assessor identity, runtime generation, task provenance, artifact hash and ACL that already allows both parties, rubric and benchmark version, sample size derived from verified evidence, and limitations/uncertainty.

No self-assessment or mentor self-certification. Failed assessments and corrections remain in the record.

### Q4 — Independent assessment and certification
An independently authorized assessor evaluates evidence. Academy certificates are scoped to skills and have validity/expiry/revocation. Certification is not a permission grant and does not create an AgentPrincipal.

### Q5 — Owner-controlled principal grant
Only after qualification, propose a principal with immutable agent ID and approved runtime version; exact home department(s) and skill IDs; C0-C4 clearance and explicit compartments; action-risk limits and exact-scope grants; data classification, budget/quota, expiry and revocation path.

C5, Owner identity, secret custody, wallet signing, policy administration and unbounded delegation are never agent grants. Create the principal only through the Owner-authenticated administration path and approved manifest.

### Q6 — Shadow activation
Start with one bounded, reversible internal mission. No shell, arbitrary network, repository write, Whetzy production write, customer contact, external publication, payment, custody or live trading. Review every output independently. Keep the ability to stop new tasks and drain running work.

### Q7 — Headquarters presence
Only after a valid runtime principal and trusted heartbeat producer exist:
- assign an explicit room in config/headquarters_presence_assignments.json;
- emit presence from the authenticated runtime, never the UI;
- retain runtime generation, mission/correlation and timestamp provenance;
- mark stale telemetry as last-confirmed/offline, never live.

### Q8 — Cohort expansion
Expand only after the pilot's exact acceptance criteria pass and FGT reviews cost, reliability, quality, safety, collaboration and workload. Do not bulk-activate all 39 profiles.

## 3. First proposed cohort order (not activated)

1. **WI Core execution/verification cohort:** Mission Orchestrator, System Improver and Security Guardian, with Independent Auditor as a separate review candidate. Qualification and assessor readiness are required before any principal is created.
2. **Whetzy product cohort:** Bugs Bunny, Lola Bunny, Road Runner and Pixel, only within the Whetzy boundary and read-only stewardship first. Any product write remains Owner-approved.
3. **Financial Intelligence research cohort:** Bulma, Vegeta, Quanta and Piccolo for public-data research, model validation and paper-only analysis. No live trading or wallet access.
4. **Business Ventures & Revenue pilot:** select AI Automation Studio or another zero-cost experiment only after its lead, offer, customer problem, risk, data boundaries, cost model and Owner approval are established.
5. Add remaining specialist cohorts only after role-specific evidence and independent review.

This is sequencing advice, not a pre-assignment or privilege grant.

## 4. Business Ventures staffing rules

The six studios use the candidate pools in config/venture_studio_staffing.json. Candidate references are not assignments. Before appointing a lead:
- verify required curriculum and independent skill evidence;
- evaluate leadership, delivery, collaboration and conflict of interest;
- check compartment compatibility and workload capacity;
- create a venture-specific budget and kill criteria (EUR 0 until Owner-approved);
- ratify the role and mandate through FGT;
- keep customer contact, pricing, contracts, spending and launch Owner-gated.

For Business Intelligence as a Service, no customer datasets are ingested until per-client tenant isolation, consent, minimization, retention, deletion, audit and incident procedures pass independent review.

## 5. Kill switch and rollback

On any policy breach, unexpected spend, stale/replayed presence, data-boundary violation, model/provider drift or failed shutdown:
1. stop new task admission;
2. stop external fetch/adapter calls;
3. prevent additional wallet/financial preparation (live execution remains disabled);
4. drain bounded in-flight work;
5. preserve ledger, artifacts and correlation evidence;
6. revoke the exact principal/session/grant if required;
7. record the incident and FGT disposition before restart.

Do not delete failure evidence or automatically replay uncertain external actions.

## 6. Exit criteria

Candidate → Apprentice requires an enrolled, scoped learning path and supervised practice. Associate/Specialist progression requires independent held-out evidence and reliable outcomes. Executive roles require separate leadership/succession review and time-bounded FGT ratification. No career state changes security authority.

 
## 7. Runtime-time qualification enforcement — 2026-11-29

Dispatch-time verification is necessary but not sufficient: Academy evidence may be revoked or staled while a task waits in the queue. The current evolution branch therefore enforces a second verification inside AgentRuntime:

1. MissionPlanDispatcher reads the latest independent Academy assessment in the same Owner-authenticated transaction that commits plan approval and queue insertion.
2. The task payload pins assessment ID, score, sample size, evidence reference, rubric version and runtime version. The immutable task.queued event carries the same values.
3. AgentRuntime requires a canonical KnowledgeRegistry backed by the exact same resolved SQLite database as runtime, scheduler, mission store and ledger.
4. After claiming the task and checking the declared skill, department, compartment and clearance, AgentRuntime re-reads current evidence in a caller-owned BEGIN IMMEDIATE transaction and verifies the live agent session on that same connection.
5. Immediately before provider invocation, after model selection and budget/quota reservation, it repeats session and evidence validation. The validation event records assessment identity and the final provider-boundary timestamp semantics.
6. Artifact metadata carries the exact qualification used for the provider call.

A stale/missing/changed assessment, runtime-version drift, incomplete/tampered task snapshot or failed validation is mapped to qualification_stale. TaskScheduler treats this as an unknown failure and moves the task to BLOCKED_RECONCILIATION; it is not automatically retried and no provider request is made. Failed final-boundary validation releases the reserved budget and decrements the local provider-request counter before leaving the preflight.

The KnowledgeRegistry stale-event scan no longer uses the former fixed 1,000-row cap. It streams the complete set of Career stale events for the learner and fails closed on malformed events. A regression test creates a relevant stale event followed by 1,001 unrelated invalidations.

**Evidence status:** code and regression tests are present on the WI AOS evolution branch. Tests are AUTHORED / NOT EXECUTED in this environment. This is not a qualification certificate for any agent and activates no runtime principal or worker.

 
## 8. Reviewer qualification uses the canonical evidence registry — 2026-11-29

Independent review is a separate competency from execution. The review actor must be a live authenticated principal, belong to the task department, differ from the author and hold an audit/independent-review skill. This is not sufficient by itself: the selected review skill must have a current independent assessment at the exact reviewer runtime version.

The evolved TaskScheduler receives the same KnowledgeRegistry injected into AgentRuntime. During the active review transaction it calls latest_assessment_in_transaction rather than performing a raw SQL score check. This applies the same:
- evaluator differs from the candidate;
- score >= 0.80 and sample size >= 3;
- non-empty rubric and evidence reference;
- exact runtime version;
- stale-event invalidation and malformed-event fail-closed behavior.

The reviewer qualification snapshot (assessment ID, rubric, evidence reference, evaluator, score, sample size and runtime version) is captured in task.independent_review.accept/reject ledger evidence.

A stale reviewer is denied without changing the task from AWAITING_REVIEW or changing submission state PENDING. It must not be bypassed by choosing a second profile label or reusing an old session.

This does not yet allocate a named reviewer at mission dispatch time. Reviewer availability, workload reservation, conflict-of-interest groups, independence from upstream contributors and dynamic fallback remain open orchestration work. A reviewer proposal is not an authenticated reviewer appointment.

Tests are AUTHORED / NOT EXECUTED.
