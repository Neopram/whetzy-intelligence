# WI W0 — Mission Control Route Contract Review — Batch 54 (GET 27–39)

**Observed:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Current implementation HEAD:** `5b8907227e884697a60d864754e4d059f3043b33`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`  
**Academy service blob:** `bf4317b0ec4d2f9f647442a42b17f0288bddfe0b`

## 1. Route-pattern reviews

| Matrix row | Method / pattern | Guard and identity | Data/response | UI consumer | Test evidence | Static disposition |
|---:|---|---|---|---|---|---|
| 27 | GET `/api/owner/academy/summary` | Owner route authentication; prepared host and Academy service required | Academy summary counters (curricula, enrollments, assessments, certificates, mentorships, promotions) | `ui/app.js:1426,1435` | `test_academy_curriculum_enrollment_and_progress_are_session_bound` asserts curricula=4 | **PARTIAL** — summary count covered; other counters and no-service response need direct tests |
| 28 | GET `/api/owner/academy/curricula` | Owner route; Academy service required | Latest curriculum versions and metadata | `ui/app.js:1426,1441` | No direct GET Owner curricula assertion | **GAP** — UI consumes route but HTTP response schema/content not tested |
| 29 | GET `/api/owner/academy/enrollments` | Owner route; Academy service required | Enrollment records with agent/curriculum/state | `ui/app.js:1427,1442` | Academy HTTP test asserts Owner sees enrolled agent after Agent enrollment | **PARTIAL** — one positive flow; empty, limits, missing service and cross-agent data tests needed |
| 30 | GET `/api/owner/academy/assessments` | Owner route; Academy service required | Assessment projections, including learner, skill, state, score, assessor and evidence sample metadata | `ui/app.js:1427,1443` | No direct GET assessment assertion | **GAP** — route output drives certificate UI actions but has no direct HTTP body contract |
| 31 | GET `/api/owner/academy/certifications` | Owner route; Academy service required | Certificate/certification records, state, level, expiry and record references | `ui/app.js:1428,1445` | No direct GET certification assertion | **GAP** — no route-level positive/negative data test; issuance/revocation POSTs are separate contracts |
| 32 | GET `/api/owner/academy/mentorships` | Owner route; Academy service required | Learner/mentor, state, department and mentor evidence reference | `ui/app.js:1428,1446` | No direct GET mentorship assertion | **GAP** — service-level tests do not establish HTTP route response/ACL behavior |
| 33 | GET `/api/owner/academy/promotions` | Owner route; Academy service required | Promotion proposals and state, including pending Owner review | `ui/app.js:1429,1447` | No direct GET promotion assertion | **GAP** — UI displays approval/rejection actions; GET schema and action boundary need route tests |
| 34 | GET `/api/owner/academy/succession-roles` | Owner route; Academy service required | Succession role/readiness projection | `ui/app.js:1429,1448` | No direct GET succession-role assertion | **GAP** — no HTTP body/empty/missing-service test |
| 35 | GET `/api/owner/evolution/evaluator` | Owner route; EvolutionEvaluator must be attached | Evaluator status; current default is UNAVAILABLE and execution_enabled=false | `ui/app.js:293,302–303` | `test_evolution_evaluator_status_is_owner_only_and_execution_fails_closed` asserts disabled/unavailable | **PARTIAL** — status boundary tested; route does not prove a sandbox or execution adapter exists |
| 36 | GET `/api/owner/evolution/evaluations` | Owner route; EvolutionEvaluator must be attached | Owner-only evaluation history list | `ui/app.js:293` | No direct GET evaluations assertion | **GAP** — list payload, empty state, limits and service-unavailable behavior lack HTTP test |
| 37 | GET `/api/owner/reflections` | Owner route; ReflectionJournal must be attached | Owner-only reflection list | `ui/app.js:291,294` | Owner projection test checks status 200 only | **GAP** — no content, provenance, ACL or pagination assertion |
| 38 | GET `/api/owner/reflections/{reflection_id}` | Owner route; URL-decodes ID, rejects empty/slash and calls ReflectionJournal.get(owner_token, id) | Single reflection with exact run/artifact/event provenance | No direct UI literal in inspected UI | No direct HTTP detail test; service-level reflection tests exist | **GAP** — matrix's trailing-slash prefix should be parameterized; route-level missing/foreign/invalid-ID tests required |
| 39 | GET `/api/coordination/summary` | Common Owner pre-guard via exact path allowlist | Coordination service/transport state and message count; read-only | `ui/app.js:1717` | `test_coordination_summary_reports_transport_not_attached` asserts AVAILABLE_IN_CODE, NOT_ATTACHED, messages=0; shared 401/403/200 auth matrix | **PARTIAL** — truthful unattached state tested; no live transport or real agent presence is implied |

## 2. UI behavior and service dependencies

- `refreshAcademy()` requests eight Owner Academy projections (rows 27–34) using `safeOwnerRequest`. The wrapper returns per-request error state, so one unavailable endpoint should not prevent the remaining projections from rendering.
- Academy UI escapes displayed fields with `esc()`. It also renders certificate issue/revoke and promotion controls, but those are separate POST contracts and must not be inferred from GET route correctness.
- `refreshMemoryEvolution()` requests Owner memory, profile, skill candidate, reflection and evolution projections separately and displays unavailable state where an individual response is absent.
- Evolution evaluator status is intentionally UNAVAILABLE and execution-disabled; a populated evaluations list is not proof that candidate execution is enabled.
- Coordination summary deliberately reports the code service as available while transport is NOT_ATTACHED. It must not be presented as live agent communication.

## 3. Security, response and integration findings

1. **All rows are Owner-only.** Academy/evolution/reflection routes are under the exact Owner route set and use a verified Owner token; missing attached service maps to 503, invalid record/identifier to 404/400 as implemented.
2. **The UI correctly treats each projection as independently fallible.** Verify safeOwnerRequest error mapping and ensure no stale prior data remains presented as current after a failed refresh.
3. **Academy route coverage is uneven.** Only summary and enrollments have direct Owner GET response assertions; curricula, assessments, certifications, mentorships, promotions and succession roles are UI-consumed but lack direct route tests.
4. **Evolution evaluator is fail-closed.** Test confirms execution disabled and default unavailable; the route must remain a status projection, not an execution control.
5. **Evolution evaluations and reflections are Owner projections.** Their list/detail APIs require direct HTTP tests for provenance, data minimization, missing-service state and unknown IDs.
6. **Reflection detail is parameterized.** The matrix's trailing-slash pattern should be rewritten as `/api/owner/reflections/{reflection_id}`.
7. **Coordination summary is not transport connectivity.** The direct test correctly asserts NOT_ATTACHED and zero messages; do not infer a live coordination fabric from AVAILABLE_IN_CODE.
8. **No writes occur on these GETs.** Academy certification issue/revoke, promotion review and other changes are separate POST routes requiring their own authorization, exact approval and transaction contracts.

## 4. Required remediation backlog

| ID | Priority | Required work |
|---|---|---|
| MC-GET-020 | P1 | Add direct Owner Academy GET tests for curricula, assessments, certifications, mentorships, promotions and succession roles |
| MC-GET-021 | P1 | Add missing-service 503 and malformed/unknown response tests for each Academy projection |
| MC-GET-022 | P1 | Add direct GET evaluations list test, including empty/unavailable and Owner denial |
| MC-GET-023 | P1 | Parameterize reflections detail route and add direct detail/unknown-ID/invalid-ID tests |
| MC-GET-024 | P1 | Add reflection list/detail response provenance and privacy assertions at HTTP boundary |
| MC-GET-025 | P2 | Add coordination summary stale/unavailable/error-state tests and UI refresh behavior |
| MC-GET-026 | P2 | Ensure UI clears stale projection data when an individual safeOwnerRequest fails |
| MC-GET-027 | P1 | Keep Academy GET and certificate/promotion POST contracts separate in route matrix and acceptance mapping |

No source correction is made in this batch; remediation remains proposed pending implementation review.

## 5. W0 task updates

- Task 9 (code-to-requirement): **PARTIAL** — 13 further GET patterns traced to service methods and UI consumers.
- Task 10 (test-to-requirement): **PARTIAL** — direct vs service-level vs auth-only coverage distinguished.
- Task 11 (gap backlog): **UPDATED** — six Academy projection gaps, evolution/reflection route gaps and coordination-state limitations recorded.
- Task 12 (dependencies): **PARTIAL** — Academy, EvolutionEvaluator, ReflectionJournal and CoordinationFabric boundaries pinned.
- Task 13 (document verification): pending post-commit fetch.

## 6. Safety

Read-only inspection only. No source, tests, UI, config, route matrix or policy was changed. No tests/CI executed. No runtime worker, external transport, customer contact or Whetzy repository was connected. No merge/rebase/retarget/force-push/main write.

**Result:** GET matrix rows 27–39 reviewed. Most UI-backed Academy projections still lack direct HTTP contract tests. W0 remains IN_PROGRESS / NOT ACCEPTED.
