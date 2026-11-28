# W4 baseline audit — Agent Academy

**Date:** 2026-11-25  
**Branch:** `feature/master-continuation-execution-program`  
**PR:** #14 — draft, open, unmerged  
**Audit mode:** source inspection; no tests or runtime activation.

## Existing foundations found

- `src/wi/training.py`: `KnowledgeRegistry` for source quarantine, mentorship assignments and skill assessments.
- `src/wi/career.py`: append-only career events, skill verification and descriptive career states.
- `src/wi/merit.py`: weighted non-financial merit scoring.
- `src/wi/succession.py`: role/candidate readiness and successor ratification.
- `src/wi/competency_audit.py`: competency assessment plan/projection.
- `config/skill_taxonomy.json`: canonical skill catalog.
- `config/mentorship_policy.json`: mentor constraints and workload policy.

## Gaps before W4

These modules were not, by themselves, an authenticated Academy. Source/mentor/assessment methods accepted reviewer identifiers or policy booleans from callers. Merit scoring accepted caller-provided dimensions without authenticating an independent assessor. Succession used a configured Owner ID rather than an Owner session. There was no immutable versioned curriculum registry, authenticated enrollment, certificate lifecycle or Academy Mission Control workspace.

## Current W4 implementation

See `src/wi/academy.py`, `config/academy_curriculum.json`, `src/wi/runtime_host.py`, `src/wi/mission_control.py`, `ui/index.html` and `ui/app.js`.

The new service wraps existing registries behind Owner/agent sessions, verifies evidence against the event ledger, completed mission/task/runtime records and encrypted artifact ACL/hash, computes rubric scores deterministically, and records certificates, mentorship, promotion and succession decisions without changing AgentPrincipal permissions.

## Explicit limitations

- Assessment artifact ACL must already include both learner and assessor. No automatic data-access expansion.
- Current assessment mode is independent evidence review; no broad automated exam bank yet.
- Mentorship is PUBLIC-only until clearance and sanitization policy is reviewed.
- Council voting integration remains open and advisory.
- SuccessionRegistry still has mutable current-state rows, with Academy append-only events as an audit overlay.
- Tests and CI have not been executed. No services, agents, providers or deployments have been activated.
