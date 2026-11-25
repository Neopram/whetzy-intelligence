# W4 — Agent Academy & Competency Institution Plan

**Status: NEXT IMPLEMENTATION WAVE**  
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
