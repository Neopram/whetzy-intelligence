# WI W0 — Mission Control Route Contract Review — Batch 53 (GET 14–26)

**Observed:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Current implementation HEAD:** `5b8907227e884697a60d864754e4d059f3043b33`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`  
**Wallet manifest blob:** `05e2ff89a11065ff7326ea18a8a50b8a8908f272`  
**AgentMemory service blob:** `975e0018e478fad1f50722eacc8911cc90b2c0aa`  
**LearningMemory service blob:** `7dcfdf2da25412b873ca0ff236f143f729a2a542`  
**Academy service blob:** `bf4317b0ec4d2f9f647442a42b17f0288bddfe0b`

## 1. Route-pattern reviews

| Review ID (matrix row) | Method / pattern | Guard and identity | Data/response | UI consumer | Test evidence | Static disposition |
|---:|---|---|---|---|---|---|
| 14 | GET `/api/wallet/readiness` | Common Owner pre-guard | Read-only projection of mode, permission, custody, connected=false, live_execution flag and chain allowlist from wallet manifest | `ui/app.js:1685` | Shared auth matrix only | **GAP** — manifest currently says DISABLED_UNTIL_OWNER_SETUP, READ_ONLY, NON_CUSTODIAL, live_execution=false, empty chains; add direct route assertion so config drift cannot enable or misreport it |
| 15 | GET `/api/learning/summary` | Common Owner pre-guard | Calls legacy `LearningMemory.summary()`; returns proposal/active-memory counts | `ui/app.js:1685` | `test_learning_memory_summary_endpoint` asserts proposals=0 and active_memory_versions=0; shared auth matrix | **PARTIAL / LEGACY** — read-only compatibility projection, not the canonical AgentMemoryIndex/ContextRegistry retrieval path; explicitly label/deprecate and prevent it becoming a parallel memory authority |
| 16 | GET `/api/agent/academy/curricula` | Agent bearer required; prepared runtime host and Academy service required; verified role AGENT; Academy filters by principal departments | List of latest curriculum versions visible to the authenticated agent's departments | No UI literal | `test_academy_curriculum_enrollment_and_progress_are_session_bound` verifies WI-FOUNDATIONS visible and subsequent enrollment | **PARTIAL** — route integration exercised; no explicit negative HTTP tests for wrong department, expired agent or missing attached service in this method |
| 17 | GET `/api/agent/academy/certifications` | Same Agent/session/service gates as #16 | Agent's own certification list via Academy service | No UI literal | No direct GET certification assertion found in Mission Control HTTP tests | **GAP** — add route-level positive, wrong-agent/department and no-service tests |
| 18 | GET `/api/agent/memory` | Agent bearer required; prepared host and AgentMemory service required; role AGENT; service checks exact department and compartment | Query defaults limit=20, freshness_days=30; service bounds limit 1–32 and freshness 1–3650; returns items/count with trust=UNTRUSTED_EVIDENCE and instruction_authority=false | No UI literal | `test_owner_memory_index_review_and_agent_retrieval_http` exercises pending → approved retrieval → revocation, untrusted evidence and no instruction authority | **PARTIAL** — strong integration path; add explicit HTTP malformed/oversized query and wrong-department/compartment tests |
| 19 | GET `/api/owner/memory/summary` | Owner route authentication; service must be attached | AgentMemory summary projection | `ui/app.js:290` | `test_owner_memory_and_evolution_projections_are_owner_authenticated` checks 200 only | **GAP** — body schema/content and empty/missing-service behavior not directly asserted |
| 20 | GET `/api/owner/memory/records` | Owner route authentication; service must be attached | Bounded record inventory from AgentMemoryIndex | `ui/app.js:292` | Owner projection test checks 200 only | **GAP** — no HTTP body assertions for rows, limit, redaction or state filters |
| 21 | GET `/api/owner/memory/review-queue` | Owner route authentication; service must be attached | Pending memory-review queue | `ui/app.js:290` | Memory HTTP test asserts the newly indexed memory appears in queue | **PARTIAL** — positive queue flow covered; empty/limit/unauthorized behavior relies on shared/indirect tests |
| 22a (row 22) | GET `/api/owner/memory/records/{memory_id}` | Owner route; URL-decodes ID and rejects empty ID or decoded slash; service get by Owner token | Single memory record | No direct UI literal in inspected UI | No direct GET detail assertion found | **GAP** — matrix currently lists only the generic trailing-slash prefix; exact detail pattern and direct test are missing |
| 22b (row 22) | GET `/api/owner/memory/records/{memory_id}/export` | Owner route; URL-decodes ID, rejects empty/slash, service exports linked ContextRegistry content | Owner export with content/provenance; service marks trust UNTRUSTED_EVIDENCE and instruction_authority=false | `ui/app.js:327` | Memory HTTP test exports the indexed record and checks content | **PARTIAL** — positive export path covered; negative ID/ACL, content digest and export audit assertions need direct HTTP coverage |
| 23 (row 23) | GET `/api/owner/profiles` | Owner route; profile store must be attached | Map of configured agent IDs to immutable profile-version history | `ui/app.js:291` | Owner projection test checks 200; agent denial 403 | **GAP** — no response content, exact agent roster, lineage or missing-store HTTP test |
| 24 (row 24) | GET `/api/owner/skill-candidates` | Owner route; SkillCandidateRegistry must be attached | Candidate inventory | `ui/app.js:291` | `test_agent_skill_candidate_submission_is_session_bound` submits as Agent then Owner lists and sees candidate ID | **PARTIAL** — list integration covered; body schema/limits/empty state not comprehensively tested |
| 25 (row 25) | GET `/api/owner/skill-candidates/{candidate_id} | Owner route; URL-decodes ID and rejects empty ID or decoded slash; registry get by Owner token | One immutable candidate | No direct UI literal | No direct GET detail test found | **GAP** — matrix currently lists a generic prefix, not a parameterized route; add detail test including invalid/unknown IDs |

## 2. Route matrix classification corrections

The current 198-route matrix includes three namespace/prefix or parameterized rows in this tranche:

- `GET /api/owner/academy/` is a dispatch prefix only. The bare prefix is not a successful endpoint; the successful children are summary, curricula, enrollments, assessments, certifications, mentorships, promotions and succession-roles.
- `GET /api/owner/memory/records/` is a route prefix that covers two distinct successful patterns: `/records/{memory_id}` and `/records/{memory_id}/export`. They require separate route-contract rows.
- `GET /api/owner/skill-candidates/` is a parameterized detail route and should be represented as `/skill-candidates/{candidate_id}`, not as a trailing-slash endpoint.
- The concrete `GET /api/agent/academy/progress` route exists in source and is directly exercised by `test_academy_curriculum_enrollment_and_progress_are_session_bound`, but is **absent from the 198-route matrix**.

The original matrix row 26 (`/api/owner/academy/`) is reclassified as a prefix dispatcher, not a successful endpoint; its concrete children are rows 27–34. The table above has 13 successful route patterns after splitting row 22. This confirms the matrix currently mixes exact routes, namespace prefixes and parameterized path patterns, and at least one concrete route is missing. Do not treat 198 as a final count of concrete dispatch routes until all such cases are reconciled.

## 3. Security, data and architecture findings

1. **Agent Academy routes are correctly separated from Owner reads.** They require an Agent bearer and an attached runtime-host Academy service; Academy filters curricula by the authenticated principal's departments. The route returns 503 when the service is not attached, 403 on non-Agent/permission failure and 400 on ValueError.
2. **Agent memory returns untrusted evidence, not instructions.** The handler returns `instruction_authority=false` and the service enforces exact department membership, explicit compartment, allowlisted memory types, approved state, allowed agent and freshness.
3. **Query bounds are split across layers.** Handler checks numeric strings; AgentMemoryIndex enforces numeric ranges. Add route-level tests to prove invalid/oversized query values map to the intended HTTP error.
4. **Owner memory detail/export patterns need separate contracts.** Detail, export, list and review queue have distinct data exposure and audit requirements.
5. **Legacy LearningMemory remains reachable through a UI-backed GET.** It is a summary-only route in this handler, but CAP-03 names AgentMemoryIndex/ContextRegistry as canonical. Document this route as legacy/read-only or retire it through an approved migration; do not silently treat it as canonical Institute memory.
6. **Wallet readiness is currently safe in config.** Manifest has no connected provider, no chain allowlist, no agent key access, no private-key storage, and live execution disabled. The route test must assert these returned states and avoid ever returning secrets.
7. **Profile and candidate projections are Owner-only.** Agent identity, rank, candidate state or profile metadata must not grant runtime permissions; verify service output and route consumers.
8. **Prefix handler rows distort route accounting.** The bare Academy prefix is not a concrete endpoint; memory record prefix masks two patterns; candidate prefix is a dynamic route; progress is missing from the matrix.

## 4. Required remediation backlog

| ID | Priority | Required work |
|---|---|---|
| MC-GET-010 | P1 | Add missing GET `/api/agent/academy/progress` row to route matrix |
| MC-GET-011 | P1 | Split memory detail and export into explicit parameterized route contracts |
| MC-GET-012 | P1 | Reclassify `/api/owner/academy/` as dispatch prefix, not endpoint |
| MC-GET-013 | P1 | Represent skill candidate detail as `/api/owner/skill-candidates/{candidate_id}` |
| MC-GET-014 | P1 | Add direct certification and skill-candidate detail GET tests |
| MC-GET-015 | P1 | Add direct Owner memory summary/list/profile response-schema and missing-service tests |
| MC-GET-016 | P1 | Add explicit Agent memory malformed/oversized query and scope-denial HTTP tests |
| MC-GET-017 | P1 | Add wallet readiness response test for disabled/non-custodial/empty-chain/no-live-execution state |
| MC-GET-018 | P2 | Mark LearningMemory summary as legacy compatibility projection and document migration/deprecation boundary |
| MC-GET-019 | P1 | Recompute concrete route denominator after all prefix/dynamic/missing routes are resolved |

No source correction is made in this batch; these are evidence-backed proposals for separate implementation packages.

## 5. W0 task updates

- Task 9 (code-to-requirement): **PARTIAL** — 13 further route patterns traced to service calls and exact query/identity constraints.
- Task 10 (test-to-requirement): **PARTIAL** — missing direct tests and a missing route-matrix row identified.
- Task 11 (gap backlog): **UPDATED** — route omissions, prefix misclassification, legacy memory exposure and direct test gaps recorded.
- Task 12 (dependencies): **PARTIAL** — Academy, AgentMemoryIndex, ContextRegistry, ProfileStore, SkillCandidateRegistry and wallet manifest dependencies pinned.
- Task 13 (document verification): pending post-commit fetch.

## 6. Safety

Read-only inspection only. No source, tests, UI, config, route matrix or policy was changed. No tests/CI executed. No runtime host, wallet, provider or Whetzy repository was connected. No merge/rebase/retarget/force-push/main write.

**Result:** Thirteen successful GET patterns corresponding to matrix rows 14–25 (with original row 22 split into detail/export) reviewed; original row 26 reclassified as a prefix dispatcher. The 198-route matrix requires a denominator and parameterization correction. W0 remains IN_PROGRESS / NOT ACCEPTED.
