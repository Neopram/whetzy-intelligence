# W3–W4 technical reality audit — Memory, Evolution and Agent Academy
Date: 2026-11-26  
Source snapshot: PR #14 `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`  
Audit mode: static source/test inspection; no tests executed  
Budget: EUR 0 new spend

## Executive assessment

W3 and W4 contain substantive, security-conscious foundations. Their sequencing closure records are honest that the waves are not accepted and tests have not run. The code review confirms several strong controls, but it also identifies two important W4 evidence/atomicity gaps that should be resolved before acceptance.

**W3:** memory indexing/retrieval, source provenance, reflection review and evolution-candidate evaluation are implemented foundations. Runtime candidate execution remains unavailable without an attested sandbox adapter. Tests are authored, not executed.

**W4:** curriculum versioning, learner enrollment, evidence-bound independent assessment, certificates, mentorship, descriptive promotion and succession foundations exist. The authored tests cover a meaningful set of negative and atomicity cases. However:
1. Certificate and succession `approval_ref` values are stored as caller-supplied non-empty strings; the reviewed code does not resolve them to a persisted, FGT-ratified approval record bound to the exact decision.
2. Certificate issuance commits the certificate and ledger event, then writes the CareerService event in a separate operation. A failure/crash between those operations can leave the certificate issued without the corresponding career event.

Neither issue proves a currently exploitable authorization bypass, because the service also verifies the Owner session. They are acceptance gaps against a stronger canonical-approval and atomic cross-projection contract.

## 1. W3 source map and positive controls

| Component | Source | Confirmed static controls |
|---|---|---|
| Agent memory | `src/wi/agent_memory.py` | Trusted Owner and runtime session authorities required; Owner identity fixed to FGT; encrypted ContextRegistry remains content store; exact department/compartment matching; allowlist and expiry checks; data-class ceiling defaults to PUBLIC; metadata digest; transactional indexing/review |
| Runtime source verification | `src/wi/agent_memory.py` | Episodic/runtime-result records checked against mission, task assignment, run, persisted event and encrypted artifact digest |
| Retrieval | `src/wi/agent_memory.py` | Authenticated principal department scope, exact compartment, approved review state, agent allowlist, ContextRegistry data-class/ACL retrieval |
| Reflections | `src/wi/reflections.py` | Authenticated Agent session; mission/task/run/agent binding; exact artifact hash and persisted event; encrypted artifact read/write; no self-review; reviewer requires review/audit skill |
| Evolution candidates | `src/wi/skill_candidates.py` | Authenticated author/reviewer; assigned-skill constraint; immutable candidate and append-only event tables; self-review denied; evaluation report remains explicitly unverified |
| Evolution evaluator | `src/wi/evolution_evaluator.py` | FGT Owner session; strict preflight attestation shape; no candidate execution when sandbox is absent/unattested; exact run attestation verification |

### W3 acceptance gaps

- `EvolutionEvaluator` defaults to no sandbox adapter; candidate execution correctly fails closed. A real, independently attested OS/WASM sandbox and rollback path are not established.
- The reflection artifact is written before the reflection row/event transaction. The encrypted vault handles ordinary exceptions, but a process crash between file write and database commit can leave an orphan; reconcile this with the W1 vault recovery package.
- Full memory-source reconciliation, contradiction resolution, deduplication, export/recovery and legal-hold restore need integration tests and independent review.
- Complete API abuse, compartment isolation, revocation, retention and migration tests have not been executed.

## 2. W3 test inventory

Reviewed tests:
- `tests/test_agent_memory.py`
- `tests/test_reflections.py`
- `tests/test_evolution_evaluator.py`
- `tests/test_skill_candidates.py`

Observed coverage includes authenticated retrieval boundaries, Owner review/revocation, source-linked reflections, artifact/event exactness, self-review denial, candidate scope, no authority mutation and fail-closed sandbox behavior.

The tests use test-only cipher implementations and local temporary SQLite databases. This is appropriate for unit-level contracts but does not prove production key management, OS isolation, crash recovery or real runtime integration.

**Execution:** NOT EXECUTED. No PASS claim.

## 3. W4 source map and positive controls

| Component | Source | Confirmed static controls |
|---|---|---|
| Academy | `src/wi/academy.py` | Trusted Owner/Agent sessions; immutable curriculum versions and digest conflict detection; authenticated enrollment; prerequisite gates |
| Assessment evidence | `src/wi/academy.py` | Canonical runtime events, run records, learner task assignment, encrypted artifact hashes, expiry and learner/assessor ACL |
| Independent assessment | `src/wi/academy.py` | Assessor skill and department scope; self-assessment denial; fixed rubric dimensions; transactionally linked Academy/skill/EventLedger projections |
| Certificates | `src/wi/academy.py` | FGT Owner session; passed assessment revalidation; expiry; revocation; explicit `permissions_changed: false` |
| Mentorship | `src/wi/academy.py` | Owner-gated assignment; certified skill and mentoring scope; same-department checks; PUBLIC-only compartment; workload/evidence checks |
| Career | `src/wi/career.py` | Append-only career timeline; skill evidence and assessor attribution; appointments reject clearance/permission fields |
| Succession | `src/wi/succession.py` | Candidate must pass independent readiness; FGT Owner ratification; role permissions explicitly separate |
| Skill candidate/evolution | `src/wi/skill_candidates.py` | Candidate families are descriptive; no self-review; no direct permission mutation |

### W4 tests reviewed

`tests/test_academy.py` covers:
- curriculum enrollment and prerequisites;
- immutable curriculum digest and malformed assessment rejection;
- independent assessment and forged evidence denial;
- assessment/skill projection rollback;
- self-assessment denial;
- mentor evidence and PUBLIC-only boundaries;
- mentorship/career rollback;
- descriptive promotion/succession and no permission changes;
- succession projection rollback;
- certificate revocation without AgentPrincipal mutation.

These are valuable authored tests; none were executed in this session.

## 4. W4 issue A — approval references are not resolved

### Certificate issuance

In `src/wi/academy.py` `issue_certificate`:
- verifies the FGT Owner session;
- validates that `approval_ref` is a non-empty bounded string;
- stores that string in the certification event and EventLedger payload;
- revalidates the passed assessment evidence.

The reviewed method does not resolve `approval_ref` to an immutable persisted Owner decision or verify a decision digest/scope/status/expiry/revocation. The test `test_independent_assessment_and_owner_issued_certificate_do_not_grant_skills` passes the literal `fgt-approval:academy-1`.

### Succession ratification

In `src/wi/succession.py` `appoint_successor_in_transaction`:
- requires `owner_id == configured owner`;
- checks the candidate is READY;
- requires a non-empty `approval_ref`;
- changes the incumbent and appends the ratification event.

It does not resolve that reference to a canonical FGT-ratified decision. The test uses the literal `fgt-approval:succession-1`.

### Required remediation

Introduce a shared typed decision-reference resolver (or reuse the canonical institutional governance decision service) that verifies:
- decision ID exists and is immutable;
- ratifier is the verified FGT Owner;
- decision state is ratified/active and not expired/revoked;
- exact subject, assessment/certificate or succession role/candidate match;
- scope and payload digest match the requested action;
- decision is one-time/consumable where policy requires;
- the reference and resolution evidence are appended atomically with the target action.

Keep this distinct from the authentication session itself: a verified Owner session authenticates the actor; the persisted decision authorizes the specific institutional action.

## 5. W4 issue B — certificate/career atomicity

In `issue_certificate`, the certificate row, certification event, enrollment event and `academy.certification.issued` ledger event are committed inside one SQLite transaction. After that transaction closes, the method calls `CareerService.record`, which appends `career.skill.verified` in a separate operation.

If that second operation fails or the process stops between commits, the certificate remains issued while the career projection lacks its corresponding verified-skill event.

Required remediation:
- use `CareerService.record_in_transaction` with the same database connection;
- write certificate, certificate event, enrollment event, career event and EventLedger events in one transaction;
- add injected-failure tests after each write and assert all-or-nothing rollback;
- add idempotent retry/reconciliation tests for any already persisted legacy split state.

Do not attempt an automatic backfill without FGT-reviewed source evidence.

## 6. W4 issue C — succession projection model

`SuccessionRegistry` stores the current incumbent and candidate readiness in mutable rows, while Academy also appends succession events. The closure record already identifies that a fully reconstructable event-sourced projection remains outstanding.

Required remediation:
- make the append-only event stream authoritative;
- derive current role/candidate state from the event stream or a rebuildable projection;
- test replay/rebuild, duplicate event, concurrent appointment, rollback and migration;
- keep appointment organizational only; no automatic role-to-permission mutation.

## 7. Priority and sequencing

| Priority | Package | Status | Dependency |
|---|---|---|---|
| P0 | Reproducible verification baseline | BLOCKED | Exact-SHA checkout and executable environment |
| P1 | Canonical FGT decision resolver for Academy approvals | DESIGNED_REQUIRED | InstitutionalGovernanceEngine decision schema and W1 runtime-admission decision work |
| P1 | Atomic certificate + CareerService + EventLedger transaction | REMEDIATION_REQUIRED | Shared SQLite transaction; focused rollback tests |
| P1 | Event-sourced succession projection | REMEDIATION_REQUIRED | Existing Academy/succession event model |
| P1 | W3 encrypted artifact orphan reconciliation | REMEDIATION_REQUIRED | W1 ArtifactVault crash-recovery work |
| P2 | Real sandbox adapter and attestation | BLOCKED | Free local OS/WASM isolation and independent verification |
| P2 | End-to-end Academy/Memory API and browser tests | NOT_EXECUTED | Baseline execution and test runner |

Do not mark W3 or W4 accepted from these static findings. Their previous closure records mean sequencing may continue, not that controls passed.

## 8. Scope

- No source code changed in this audit.
- No tests executed.
- No services, sandbox, providers or deployments activated.
- No merge, rebase, retarget, force push or main write.
- No change to Founder authority or Whetzy boundaries.
