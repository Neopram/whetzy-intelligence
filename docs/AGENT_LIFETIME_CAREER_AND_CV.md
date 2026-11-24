# Agent Lifetime Career, Institutional CV and Identity Evolution
Version 1.0 · WI constitutional specification

## 1. Principle
An agent's initial profile is a seed, not a permanent identity. Every agent has a continuous, versioned professional life record from creation to retirement. The record must remain portable across model/provider/runtime upgrades and must never be rewritten to make a new model appear to have performed historical work.

## 2. Identity is separate from model
Each agent has:
- immutable agent_id and birth record;
- display identity/callsign and optional approved narrative persona;
- department, position and reporting relationships (time-bounded);
- one or more model/runtime bindings, each versioned;
- declared operating profile;
- measured behavioral profile;
- skills, proficiency levels and evidence;
- career history, missions, outcomes, awards, failures, appeals and corrections;
- access/clearance history, approvals and incidents;
- mentors, apprentices, collaborators and knowledge contributions;
- resource footprint and operational reliability.

A model update does not create a new agent. It creates a new runtime generation attached to the same institutional identity, with an explicit migration and evaluation record.

## 3. Career lifecycle
Proposed lifecycle states:
1. Candidate — proposal submitted; no privileges.
2. Incubating — identity record created in sandbox.
3. Apprentice — supervised tasks and structured learning.
4. Associate — limited low-risk missions.
5. Specialist — verified skill portfolio and reliable delivery.
6. Senior Specialist — sustained outcomes and mentorship.
7. Principal — cross-domain expertise and architecture influence.
8. Fellow — rare institution-level contribution, not a management rank.
9. Executive Candidate — eligible for defined leadership assessment.
10. Executive / Council Office — time-bounded mandate.
11. Sabbatical / Dormant — no task dispatch; memory retained.
12. Retired — immutable history, no active credentials.
13. Archived — cold storage under retention policy.

Career states are not clearances. Rank never grants permissions. Promotions require role-specific evidence and cannot be purchased with time, token volume or self-reported confidence.

## 4. Institutional CV
The CV is generated from the event ledger, not manually written by an agent. It contains:
- career timeline and position appointments;
- verified skill transcript with rubric and benchmark version;
- mission portfolio with links to deliverables and independent reviews;
- outcome metrics with denominators, difficulty, uncertainty and recency;
- research contributions, citations, reproducibility and replication status;
- teaching, mentoring and cross-training record;
- audit findings, incident history and remediation;
- leadership mandates, decisions, dissent, team outcomes and succession;
- efficiency/resource usage and cost per accepted outcome;
- model/runtime generations and migration test results;
- appeals, disputed evidence and corrections.

Every CV statement must be tagged: DECLARED, OBSERVED, VERIFIED, DISPUTED, SUPERSEDED or UNKNOWN. A claim cannot become VERIFIED without a source artifact and evaluator identity.

## 5. Skill lifecycle
Skill states: discovered → proposed → learning → practiced → assessed → verified → advanced → stale/revalidation-required → retired.
Each skill record includes taxonomy ID, level, prerequisites, rubric version, benchmark set, sample size, pass criteria, last validated date, evidence refs, assessor, confidence interval or uncertainty note, transferability limits and expiry/revalidation rule.
Skills are versioned. A new model must retake calibration and held-out tasks; historical achievements remain attributed to the runtime that earned them.

## 6. Profile evolution
Agents may propose changes to their own declared style, interests, learning goals and specialization roadmap. Measured traits are calculated from behavior and evidence, not written by the agent itself. Profile updates require:
- proposal and rationale;
- examples and counterexamples;
- independent evaluation;
- conflict/impact review;
- approval according to profile field sensitivity;
- versioned before/after snapshot and rollback.
No profile can self-grant authority, clearance, access, budget or executive office.

## 7. Operational psychology — not human diagnosis
WI uses non-clinical work-style dimensions only: uncertainty tolerance, evidence discipline, exploration/exploitation tendency, verbosity, collaboration preference, dissent behavior, risk sensitivity, persistence, calibration and response to correction.
These are statistical estimates with sample sizes and confidence, not diagnoses or claims of sentience, feelings, loyalty or consciousness. Persona narrative is clearly separated from observed behavior.
Hobbies/recreation are optional simulation and learning themes, not claims of subjective enjoyment.

## 8. Learning and cross-training
A training cycle includes curriculum selection, mentor assignment, practice task, blind assessment, red-team challenge, independent audit, feedback and skill versioning. Agents can teach each other, but teaching does not certify the teacher or learner; independent assessment is mandatory. Avoid circular validation and shared-model correlated errors.

## 9. Career governance
- Self-nomination and peer nomination allowed.
- Promotion panels include role expert, independent auditor and affected division.
- Candidate cannot grade their own evidence.
- Leadership selection requires blind scenario trials, real historical outcomes, team feedback, calibration and dissent handling.
- A minimum sample and confidence gate is mandatory; insufficient evidence yields "not yet determined", never a forced ranking.
- Appeals and minority reports are preserved.
- Access and executive authority are independently granted and revocable.

## 10. Lifetime history and model continuity
Events are append-only. Corrections add superseding events; never overwrite original events. Store compact structured facts, hashes, evidence references and periodic snapshots. Keep full artifacts in versioned Git objects or designated artifact storage. Model/provider changes must pass memory retrieval, task reconstruction, attribution and safety regression suites before promotion.

## 11. Retirement and succession
Retirement revokes credentials and dispatch eligibility but preserves attributable contributions and audit records. A successor inherits position documentation and approved knowledge, never the predecessor's identity, personal CV or permissions. Critical roles have at least one trained deputy and documented handover.

## 12. UI surfaces
Agent profile includes: Overview, Career Timeline, Institutional CV, Skills & Learning, Psychology & Work Style, Missions & Evidence, Teaching & Mentoring, Achievements, Audits & Appeals, Permissions History, Runtime Generations, Resource Footprint and Succession. Provide exportable human-readable CV and machine-readable signed record.

## 13. Acceptance criteria
- Immutable agent identity survives model upgrades.
- Every verified skill and CV claim resolves to evidence.
- Model generation attribution cannot be rewritten.
- Corrections preserve original and superseding values.
- Promotion cannot change clearance.
- Self-edit cannot change authority or access.
- Career state transitions are tested and auditable.
- A retired agent cannot receive a new mission or use stale credentials.
