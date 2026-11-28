# WI W4 Agent Academy, Profile Bootstrap and Runtime Eligibility Audit — Batch 15

**Date:** 2026-11-26  
**Code baseline:** PR #14 implementation branch at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Scope:** AcademyService, profile bootstrap, runtime principal eligibility, skill assessment evidence, career/merit/succession and integration paths.

## 1. AcademyService — authenticated assessment and certification foundation

`src/wi/academy.py` implements a substantial service:
- Owner-authenticated curriculum publication, certificate issue/revocation, mentorship assignment, promotion review and succession administration;
- Agent-authenticated enrollment, assessment, promotion proposal, merit assessment and succession readiness assessment;
- curriculum version immutability and certification prerequisites;
- assessor must hold academy-assessor/review/audit skill and be different from learner;
- assessment requires exact rubric dimensions and bounded scores;
- evidence must reference distinct completed learner runtime results in the correct mission/task/department;
- each evidence result must bind to an encrypted artifact digest;
- certification re-verifies evidence, requires a passed assessment and Owner issuance;
- mentorship requires shared department, PUBLIC compartment, mentor skill and an active certificate;
- promotion and succession are descriptive; they do not directly change runtime permissions;
- certificate revocation records stale career-skill events.

This is a strong domain-service foundation. The 9 declared `test_academy.py` methods cover curriculum versioning, prerequisites, independent assessment, forged evidence, rubric validation, mentorship, descriptive promotion/succession and permission separation. They are NOT EXECUTED.

## 2. W4-01 — Fresh roster bootstrap is broken against current ProfileStore contract

**Evidence**
- `config/agents.json` contains 39 profiles; every one has `runtime_version="unassigned"`.
- `ProfileStore.create` explicitly rejects `runtime_version == "unassigned"`, even though bootstrap profiles are supposed to exist before runtime activation.
- `bootstrap_agents` passes the registry's runtime_version unchanged to `ProfileStore.create`; it therefore fails on the first new profile with the current 39-agent roster.
- The only bootstrap test `tests/test_bootstrap.py::test_bootstrap_is_idempotent_and_agents_are_not_claimed_running` uses `runtime_version="unassigned"` and expects success, so it is predicted to fail at the first call.
- On a subsequent run for an existing profile, `bootstrap_agents` calls `store.set_metadata(..., actor_id="WI")`; that legacy method now always raises `PermissionError` (“Unauthenticated metadata mutation is disabled”).
- The test expects the second run to be idempotent and a third run with changed non-privileged metadata to increment metadata_version. The current bootstrap code cannot satisfy that contract.
- `cli.py` exposes only `init` and `verify-history`; `wi init` creates an empty ledger and does not invoke `bootstrap_agents`.
- Mission Control exposes profile metadata/version operations but no initial profile-create route. The documented manual bootstrap call is the only evident roster seed path.

**Reality:** a clean database cannot be initialized with the 39 configured profiles using the documented bootstrap function. This blocks normal runtime activation because RuntimeHost requires each enabled principal to match a registered `agent_profiles` row and assigned runtime version.

**Closure:**
1. Allow bootstrap profiles to be created with `runtime_version="unassigned"` (they remain non-running/non-authoritative).
2. Add a dedicated, restricted bootstrap metadata reconciliation method that only updates allowlisted non-authority metadata and is idempotent; do not re-enable the general legacy raw-actor mutation method.
3. Add a CLI `bootstrap-roster` command or make `wi init` explicitly run idempotent roster bootstrap after database initialization.
4. Test clean initialization, repeated no-op initialization, metadata update, corrupted registry, partial failure/recovery and zero runtime principals.
5. Keep runtime version assignment as a separate FGT-authenticated, approval-evidenced operation.

## 3. W4-02 — Runtime activation requires independently assessed skills, but the Academy evidence path cannot access runtime artifacts

**Evidence**
- `AgentRuntime.execute_one` persists runtime results through `ArtifactVault.put_runtime`.
- `ArtifactVault.put_runtime` hardcodes `allowed_agents=[agent_id]`; only the author agent is in the artifact ACL (Owner can separately use `get_owner`).
- `ArtifactVault` has no supported ACL-share/grant method, and Mission Control exposes no artifact-share route.
- `AcademyService._verify_evidence` requires both learner and independent assessor IDs to be in the artifact's `allowed_agents_json`, then calls `artifact_vault.get(..., agent_id=assessor_id)`.
- The Academy test helper manually creates artifacts with `allowed_agents=[learner, assessor]`; it does not use the production `AgentRuntime.execute_one → put_runtime` path.
- Therefore real runtime artifacts created by the current runtime path are not readable by the independent assessor required by Academy.

**Reality:** unit tests prove the Academy can assess a specially shared artifact, but the real runtime artifact creation path does not grant reviewer access. Independent assessment and the skill-assessment records needed by RuntimeHost cannot complete end-to-end from normal runtime output.

**Closure:** implement a secure, auditable reviewer ACL grant mechanism:
- reviewer identity comes from a verified independent Agent session/authority, never from model/task payload;
- the grant is bound to exact artifact digest, learner, assessor, department, data class, review purpose, expiry and review case;
- the grant is append-only and revocable; original artifact ACL is not silently rewritten;
- retrieval is logged and bounded;
- only assigned reviewers receive access;
- add an E2E test that creates a real runtime result using `put_runtime`, assigns an authorized assessor, retrieves evidence, completes Academy assessment and confirms no unrelated agent can read it.

Until this is implemented, keep Academy assessment/certification as a domain foundation, not a fully connected runtime capability.

## 4. W4-03 — Profile bootstrap, runtime version and permissions are intentionally separate, but approval references are opaque

- `ProfileStore.assign_runtime_version_authenticated` requires an FGT Owner session, expected current version, non-`unassigned` new version and non-empty `approval_ref`.
- It writes an immutable new profile version and records `runtime_activation_performed=false`.
- RuntimeHost validates profile department/runtime version against `runtime_principals.json`, requires non-empty `owner_approval_ref`, and requires each runtime skill to have an independent `skill_assessments` row with score ≥0.80, sample size ≥3 and evaluator different from learner.
- Runtime principals are currently empty, so no agent is enabled.
- Both ProfileStore and RuntimeHost only check that approval refs are non-empty; they do not resolve the ref to a ratified GovernanceEngine decision/journal record.

**Reality:** the activation gates are strong in structure, but approval references are opaque strings rather than verified governance evidence. No active runtime principal is configured.

**Closure:** make each approval reference resolve to a FGT-ratified decision ID with matching agent, profile version, department, skills, risk, expiry and policy digest. Reject unknown, revoked, mismatched or superseded decisions. Keep runtime_principals empty until this chain is verified.

## 5. W4-04 — Academy assessment writes skill eligibility in a second transaction

`AcademyService.record_assessment`:
1. verifies evidence;
2. writes `academy_assessment_attempts`, enrollment event and EventLedger event in one transaction;
3. only after that transaction commits, calls `KnowledgeRegistry.record_assessment` to write the `skill_assessments` row consumed by RuntimeHost.

If step 3 fails, the Academy assessment and ledger event persist but the skill-assessment eligibility record does not. Retrying the same assessment ID may collide with the unique assessment record. This can leave an assessment displayed as PASSED while RuntimeHost has no corresponding skill evidence.

**Closure:** move both records into one database transaction (the registries already share the same database) or use a transactional outbox with a reconciler and explicit PENDING_SKILL_EVIDENCE state. Add failure injection between the two writes and prove replay recovery.

## 6. W4-05 — Certificate, mentorship and career/succession side effects span multiple transactions

- Certificate and certification-event records are committed atomically, then `CareerService.record` is called separately to record verified skill.
- Mentorship first writes to KnowledgeRegistry, then writes Academy mentorship event/ledger, then writes two CareerService events.
- Succession/career state is spread across separate registries and EventLedger events.

**Reality:** primary records are append-only and permissions are explicitly unchanged, but derived CV/mentorship/succession projections can lag if a later side effect fails.

**Closure:** define one authoritative aggregate/event and use an outbox/reconciliation process for secondary projections. A certificate may remain authoritative if CV projection fails, but status must show projection pending and recover deterministically.

## 7. W4-06 — Low-level Career, Merit, Succession and KnowledgeRegistry methods trust their caller

`CareerService`, `MeritEngine`, `SuccessionRegistry` and `KnowledgeRegistry` accept raw actor/evaluator/reviewer IDs in their low-level methods. AcademyService is the authenticated façade and passes identities derived from verified Owner/Agent sessions. The low-level methods are internal primitives, not safe public APIs.

**Closure:** mark these primitives internal-only; prevent direct HTTP exposure; add tests that all Mission Control routes authenticate and derive actor identity server-side. Do not pass caller-supplied actor IDs from JSON.

## 8. W4-07 — Internal certification does not itself grant runtime skills or permissions

Academy certificate issuance returns `permissions_changed=false`; tests explicitly verify that an agent's RuntimeSession principal skills remain unchanged. RuntimeHost separately requires skill assessment evidence, FGT-approved runtime version and a runtime_principals manifest entry. This is the correct separation.

**Closure:** preserve this boundary. Certification can be evidence for a later Owner-controlled skill/runtime activation, but must never auto-grant tools, clearance, budget or autonomy.

## 9. W4 status

| Capability | Code reality |
|---|---|
| Academy curricula/versioning | IMPLEMENTED_FOUNDATION |
| Enrollment/prerequisites | IMPLEMENTED_AUTHENTICATED |
| Independent assessment | IMPLEMENTED_BUT_RUNTIME_ARTIFACT_ACL_BLOCKED |
| Internal certificate issue/revoke | IMPLEMENTED_OWNER_GATED; no permissions changed |
| Mentorship | IMPLEMENTED_OWNER_GATED; PUBLIC compartment only |
| Promotion/merit/succession | IMPLEMENTED_DESCRIPTIVE_FOUNDATION |
| Profile version history | IMPLEMENTED_IMMUTABLE |
| Roster bootstrap | BROKEN_AGAINST_CURRENT_PROFILE_CONTRACT |
| Runtime activation | DISABLED; zero runtime principals |
| Academy-to-skill evidence | PARTIALLY_INTEGRATED; second transaction failure window |
| External accreditation/training | NOT_CONNECTED |

No agent was activated, no certification was issued in a live runtime, and no authority/skill was granted during this audit.


## Current-head reconciliation errata — 2026-11-28

This is a historical audit against PR #14's 2026-11-26 snapshot. Do not copy its findings forward without checking the current PR #25 tree.

- **W4-01 bootstrap contract:** superseded by current code. ProfileStore.create explicitly accepts the dormant unassigned sentinel; bootstrap_agents creates dormant profiles and uses Owner-authenticated metadata reconciliation for changes. tests/test_bootstrap.py covers idempotency, Owner gating and refusal to assign a runtime version. This is source/test presence, not executed proof.
- **W4-04 assessment/skill evidence transaction:** superseded by current code. AcademyService.record_assessment writes the Academy attempt, enrollment event, EventLedger event and KnowledgeRegistry skill-assessment projection through record_assessment_in_transaction on the same DB transaction.
- **W4-05 certificate/career projection:** partially closed by the current continuation. Certificate issuance previously referenced an undefined career_evidence_ref and committed the certificate before a separate CareerService.record call. It now uses the verified assessment evidence reference and CareerService.record_in_transaction within the certificate transaction. Revocation and career.skill.staled events are likewise in one transaction. Failure-injection regression tests were authored; not executed.
- **W4-02 runtime artifact reviewer access:** remains open. Current EncryptedArtifactVault.put_runtime still initializes allowed_agents with the learner only; AcademyService._verify_evidence requires both learner and assessor in the artifact ACL. No exact, Owner-authorized, review-case-bound grant/revoke workflow was found in the current artifact-vault API. Do not broaden ACLs to an entire department as a shortcut.
- **W4-03 canonical approval resolution:** remains a separate governance integration task. Opaque approval references must not be interpreted as verified decisions; runtime principals remain disabled pending exact target-bound FGT ratification.

Status categories: source correction PRESENT / tests AUTHORED / tests NOT EXECUTED. The historical findings above remain useful provenance, not current-head acceptance.


## Current-head W4-02 reviewer access implementation — 2026-11-28

The earlier statement that W4-02 remains unimplemented is superseded by the current PR #25 continuation. A scoped review-grant path has now been added:
- EncryptedArtifactVault persists immutable grant records and append-only grant/revoke events.
- FGT grants access to one artifact for one learner, qualified enabled assessor, department and review_case_id.
- Grants expire within seven days or at artifact expiry; reads revalidate the assessor principal and exact grant binding, enforce INTERNAL ceiling and record grant/case provenance.
- AcademyService consumes the grant for standard assessments, merit and succession review; promotion remains learner-authored.
- Mission Control exposes Owner-only grant/revoke endpoints.
- Unit and HTTP regression tests are authored.

Status is IMPLEMENTED / INTEGRATED / TEST_AUTHORED, not TEST_EXECUTED. Real AgentRuntime → Academy end-to-end execution and independent security review remain open.
