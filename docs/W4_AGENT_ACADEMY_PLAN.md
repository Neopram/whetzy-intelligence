# W4 — Agent Academy & Competency Institution Plan

**Status: IMPLEMENTATION SCOPE CLOSED FOR SEQUENCING — NOT ACCEPTED / NOT PRODUCTION READY**  
**Dependency:** W3 foundation closed for sequencing; MEM-01..MEM-10 remain IN_PROGRESS.  
**Authority:** FGT remains the sole constitutional Owner. Academy status never grants execution permissions.

## Objective

Build an evidence-backed Academy that recruits, trains, assesses, certifies, mentors and develops WI agents. It must make institutional competence measurable without confusing training progress, reputation, XP, rank, certifications or votes with security authority.

## Packages

1. **W4.1 — Canonical Academy model (ACA-01):** versioned skill taxonomy, competency levels, certification definitions, prerequisites, learning objectives, rubrics, validity windows and issuer policy. Reuse the existing skill/profile registries; no duplicate identity store.
2. **W4.2 — Curriculum registry (ACA-02):** versioned courses, modules, lessons, deterministic objectives, required evidence and assessment blueprint. Changes are append-only and content-addressed.
3. **W4.3 — Enrollment and learning paths (ACA-03):** agent enrollment, prerequisite checks, assigned mentors, progress and due dates; no autonomous assignment of security roles.
4. **W4.4 — Assessment engine (ACA-04):** deterministic assessment manifests, attempt records, scoring, anti-replay, rubric versions, question provenance and explicit NOT_ASSESSED / IN_PROGRESS / PASSED / FAILED states. Do not invent results or claim tests ran.
5. **W4.5 — Competency evidence ledger (ACA-05):** link assessment outcomes to canonical missions, runtime artifacts, reflections and independently reviewed work. Evidence has provenance, freshness and confidence; self-report alone is not certification.
6. **W4.6 — Certification lifecycle (ACA-06):** issue, renew, expire, suspend and revoke certificates with immutable issuer, evidence, rubric and curriculum references. Certification does not alter AgentPrincipal, clearance or delegation scopes.
7. **W4.7 — Mentorship and apprenticeship (ACA-07):** mentor assignment, supervised practice, feedback and conflict-of-interest controls. Mentors cannot approve their own work or override Owner authority.
8. **W4.8 — Rank and promotion proposals (ACA-08):** transparent competency/rank evidence, promotion proposals, succession readiness and appeal/dissent. No automatic promotion and no authority gain.
9. **W4.9 — Council and governance integration (ACA-09):** integrate existing deliberation/voting and conflict-of-interest services; quorum and votes are advisory. No parallel governance registry and no vote can override FGT-reserved decisions.
10. **W4.10 — Mission Control Academy workspace (ACA-10):** Owner and agent views for curriculum, enrollment, evidence, assessments, certifications, mentors, rank proposals, succession and expiry; show missing/stale/unverified states explicitly.

## Required sequence

1. Read-only audit of existing skills, Academy, learning, assessment, governance and Mission Control modules.
2. Map existing schemas and endpoints to ACA-01..ACA-10; identify canonical sources and gaps.
3. Implement shared versioned schemas and migrations without duplicate registries.
4. Implement curriculum, enrollment and deterministic assessment records.
5. Implement evidence ledger and certificate lifecycle.
6. Implement mentorship, rank/promotion and succession proposals.
7. Integrate governance with advisory-only boundaries.
8. Add authenticated Mission Control API/UI.
9. Author regression tests and update acceptance evidence; do not execute tests or CI until all implementation waves are complete.

## Non-negotiable controls

- Academy progress, XP, badges, certifications, ranks, council votes and mentor status never grant runtime permissions.
- AgentPrincipal and authorization policy remain the only runtime permission source; all capability changes remain Owner-controlled and separately approved.
- No self-certification, self-review, fabricated assessment outcomes or simulated agent activity.
- Certification requires canonical evidence and independent review; failures and dissent remain visible.
- Default-deny for missing, stale or unverified evidence.
- No paid APIs, external notifications, production execution, financial actions, token operations or Whetzy control changes.
- Tests may be authored, but NOT EXECUTED. No CI, merges or deployments until all waves are complete.


## Implementation progress — 2026-11-25

### Existing-system audit

The repository already contained `KnowledgeRegistry` (`training.py`), `CareerService`, `MeritEngine`, `SuccessionRegistry`, `competency_audit.py` and a mentorship policy. These were foundations, not a complete secure Academy:

- KnowledgeRegistry source/mentor/assessment methods accepted reviewer IDs and policy booleans as arguments; they needed an authenticated service boundary.
- CareerService already recorded career evidence but did not provide curriculum, enrollment or certification lifecycle.
- MeritEngine scored evidence dimensions but did not itself authenticate assessors.
- SuccessionRegistry used a configured Owner ID string and mutable candidate state; the new Academy wrapper authenticates FGT and adds append-only Academy succession events.
- The existing competency audit was a plan/projection, not a completed assessment or certificate.
- Mission Control had no authenticated Academy curriculum, enrollment, certification or mentorship APIs.

### Implemented W4 foundation

- Added `src/wi/academy.py` and `config/academy_curriculum.json`.
- Seeded four versioned curriculum tracks: WI Foundations, Research Analyst, Agent Safety and Software Engineering.
- Added immutable curriculum versions and Owner-only next-version publication.
- Added agent enrollment with department and prerequisite checks.
- Added independent assessment with authenticated assessor scope, no self-assessment, completed runtime/task evidence, artifact ACL and hash verification, and deterministic mean scoring across versioned rubric dimensions. Sample size is derived from verified evidence, not caller input.
- Added Owner-only certificate issuance after revalidating evidence, expiry, revocation and CareerService skill evidence.
- Added evidence-gated mentorship, merit, promotion and succession operations. Organizational standing does not mutate runtime permissions.
- Added authenticated Owner/agent Mission Control endpoints and an Academy workspace.

### W4 carried-forward gates

- Evidence artifacts must already include both learner and assessor in their ACL; no automatic ACL expansion. An Owner-reviewed assessment-evidence sharing workflow remains open.
- Current curriculum assessments use independent evidence review, not a large automated question bank or live benchmark runner.
- Mentorship is restricted to PUBLIC compartment until a separately reviewed clearance/sanitization workflow exists.
- Council voting integration for Academy promotions remains advisory-only and is not yet connected; FGT retains the final decision.
- SuccessionRegistry's internal current-state table is still mutable; Academy append-only succession events provide an audit layer but not full event-sourced reconstruction.
- No browser automation, tests, CI, local validation or production activation has been performed. Tests are authored but NOT EXECUTED.


### W4 hardening tranche — immutable curriculum seed integrity

- Curriculum seeding now compares the canonical manifest digest against any already-persisted `(curriculum_id, version)` record. A same-version content change is rejected instead of being silently ignored by the SQL insert-or-ignore operation.
- Malformed assessment definitions are rejected with a bounded validation error before rubric fields are accessed.
- Regression cases were authored for same-version curriculum tampering and malformed assessment schema. They remain **NOT EXECUTED** under the Owner's all-waves-first verification rule.
- This hardening does not close ACA-01/ACA-02 or change any acceptance status; independent review and integrated verification remain open.


See docs/W4_IMPLEMENTATION_SCOPE_CLOSURE.md. W4 is closed for sequencing only; ACA-01..ACA-10 remain IN_PROGRESS and all listed residual gates remain open.

## Agent roster and Business Ventures qualification bridge — 2026-11-28

This is additive W4 progress only. ACA-01..ACA-10 remain IN_PROGRESS; W4 is not accepted or production-ready.

- Retained the four existing curricula and added 42 versioned curricula, bringing config/academy_curriculum.json to 46.
- Added config/agent_academy_learning_paths.json with one home-department learning path for each of the 39 registered profiles.
- Every path remains NOT_ENROLLED, NOT_ASSESSED and PROFILE_ONLY; permissions_changed=false.
- Six Business Ventures & Revenue studio curricula are seeded for future qualified staff. No current profile is assigned to those studios.
- Reused the existing AcademyService and existing identity, career and evidence registries; no parallel Academy database was created.

### Current activation blockers
- config/runtime_principals.json still contains zero principals.
- config/headquarters_presence_assignments.json remains empty.
- All model candidates remain disabled/unavailable with no positive verified quota or held-out benchmark evidence.
- Enrollment requires an authenticated eligible principal; assessment requires persisted runtime results and artifact ACLs.
- Mentorship across restricted compartments remains constrained by the existing PUBLIC-only/sanitization boundary.
- New roster audit and full Academy tests have not been executed on the final candidate SHA.

### Validation additions
- scripts/wi_institutional_roster_audit.py validates roster uniqueness, all 39 Academy paths, curriculum/skill/department/prerequisite references, mentor links, studio candidate references, Headquarters room IDs and inactive-principal/provider guards.
- tests/test_wi_institutional_roster_audit.py covers full registry consistency, missing paths, unknown candidates, accidental principal activation and department mismatch.
- scripts/verify_wi.py now invokes the read-only roster audit as part of the unified verifier.

### Sequencing
1. Run static audit and full exact-SHA verifier.
2. Complete W4 evidence ACL, independent assessor and certificate lifecycle tests.
3. Qualify a very small non-production cohort; do not activate all 39.
4. Ratify studio leadership and shared-service assignments individually.
5. Keep customer-facing operations, spending, contract/pricing commitments, Whetzy writes, live trading and wallet custody Owner-gated.

No agent, provider, worker, customer outreach, paid service or production deployment was activated by this update.
