# WI W0 — Mission Control Route Contract Review — Batch 60 (GET 105–113 / POST 114–117)

**Observed:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Current implementation HEAD:** `5b8907227e884697a60d864754e4d059f3043b33`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`

## 1. Route-pattern reviews

| Matrix row | Method / pattern | Guard and identity | Data/response | UI consumer | Test evidence | Static disposition |
|---:|---|---|---|---|---|---|
| 105 | GET `/api/runtime/runs` | Common Owner pre-guard; OWNER principal | Last 50 runtime run records: run/task/agent/provider/model/status/artifact hash/time | `ui/app.js:1760` | `test_runtime_status_is_explicitly_inactive_without_host_adapter` asserts empty run list only | **PARTIAL** — empty state covered; populated run, pagination and artifact metadata minimization untested |
| 106 | GET `/api/office-layout` | Common Owner pre-guard; OWNER principal | Reads `config/office_layout.json` and returns raw layout JSON; 503 only on missing/invalid JSON | `ui/app.js:1760` | `test_office_layout_is_versioned_json` checks schema_version 1.0.0, three floors and minimum rooms | **PARTIAL** — current config shape tested; route does not validate the full schema before returning any parseable JSON |
| 107 | GET `/api/agents/{agent_id}/events` | Common Owner pre-guard; decoded agent ID must be nonempty and contain no slash | Up to 100 matching actor/aggregate events; returns metadata/hash but omits event payload | `ui/app.js:160` | `test_agent_history_endpoint_returns_matching_events_without_payload` requests /events, checks matching event and no payload | **PARTIAL** — direct sanitized history path; add unknown-agent, encoded-slash and event-order tests. Matrix's bare `/api/agents/` is not a successful endpoint |
| 108 | GET `/api/presence` | Common Owner pre-guard; OWNER principal; validates event schema, actor/aggregate match, layout room and status | Latest explicit location event per agent; requires nonempty session_ref and known actor_version; returns location/status/mission/event/time | `ui/app.js:1760` | `test_presence_endpoint_uses_latest_explicit_location_event` appends an arbitrary nonempty session_ref and checks latest location | **GAP / SEMANTIC MISMATCH** — event presence is not validated against a live, unexpired, non-revoked runtime session; current test accepts an arbitrary session_ref |
| 109 | GET `/api/events` | Common Owner pre-guard; OWNER principal | Latest 100 EventLedger entries including raw `payload` and event hash | `ui/app.js:1760` | Shared auth matrix only | **P1 SECURITY GAP** — unlike agent history, this endpoint returns full payloads without redaction; may expose confidential message subjects, evidence or other sensitive event data |
| 110 | GET `/api/agents` | Common Owner pre-guard; OWNER principal | All persisted agent profile rows plus raw metadata JSON/version; this is configured roster, not active runtime presence | `ui/app.js:1760` | `test_agents_endpoint_returns_registered_profile` checks one profile, runtime version, avatar/mentorship metadata and metadata_version | **PARTIAL** — roster test exists; no exact 23-unit/39-profile contract, metadata redaction or distinction from active agents |
| 111 | GET `/api/tasks` | Common Owner pre-guard; OWNER principal | Latest 100 task rows including title, assignment, status, attempts, lease expiry and raw `last_error` | `ui/app.js:1760` | `test_task_queue_endpoint_is_sanitized_and_handles_empty_queue` checks empty list only | **P1 DATA-MINIMIZATION GAP** — test name says sanitized but does not test populated tasks; raw last_error may expose exception text/secrets |
| 112 | GET `/api/missions` | Common Owner pre-guard; OWNER principal | Latest 100 mission rows including acceptance JSON and approval_ref | `ui/app.js:1760` | Matrix links `test_mutations_remain_disabled`, but that test only POSTs and expects 405; no GET mission-list assertion | **GAP / FALSE TEST ASSOCIATION** — no successful GET body/authorization/projection test |
| 113 | GET `/` | Local static UI asset route; no Owner API authorization, but host is loopback-only | Serves index.html; static assets are handled by a separate allowlist | Root page | Many static HQ tests, including `test_static_headquarters_is_served` | **RECLASSIFY** — this is a static document route, not an API endpoint; do not include it in API-route denominator |
| 114 | POST `/api/agent/aqil/risk-reviews` | Agent bearer; verified AGENT principal; AQIL risk-governance service attached; body 1–20,000 bytes | Exact payload fields: subject type/ID/hash, review scope, decision, rationale, evidence hash, conflict flag/declaration hash; delegates to risk-governance review | No UI literal | No direct Mission Control HTTP test; service-level AQIL risk governance tests exist | **GAP** — no HTTP auth/schema/role/COI/independent reviewer/error test |
| 115 | POST `/api/owner/aqil/risk-decisions` | FGT Owner only; risk-governance service attached; body 1–12,000 bytes | Exact fields: subject type/ID, decision, rationale, evidence hash; calls owner_decide | No UI literal | No direct HTTP test; service-level governance tests exist | **GAP** — no HTTP test for FGT-only approval, evidence matching, finality or no external action |
| 116 | POST `/api/owner/aqil/research-runs` | FGT Owner only; AQIL research pipeline attached; body 1–50,000 bytes | Exact fields: experiment ID, walk-forward folds, holdout dates, purge/embargo seconds, baseline ID, random seed, reproduction commit; calls prepare_run | No UI literal | No direct HTTP test; service-level research pipeline tests exist | **GAP** — no HTTP contract for preregistered experiment binding, holdout integrity, cost assumptions or idempotency |
| 117 | POST `/api/owner/aqil/experiments` | FGT Owner only; AQIL experiment registry attached; body 1–50,000 bytes | Exact preregistration fields: key/version/hypothesis/universe/benchmark/horizon/signal/features/data cutoff/target/costs/capacity/failure modes/kill criteria/dataset IDs/source hashes/code commit/holdout commitment | No UI literal | No direct HTTP test; service-level experiment registry tests exist | **GAP** — no HTTP contract for immutable preregistration, exact dataset/source hashes, holdout commitment or duplicate keys |

## 2. Route matrix classification corrections

1. Row 107's bare `/api/agents/` prefix is not an endpoint. The actual successful route is `/api/agents/{agent_id}/events`; the matrix must use that parameterized form.
2. Row 113 `/` is a static HTML document route. It belongs in an HTTP handler/static asset inventory, not the API endpoint denominator.
3. Rows 114–117 are POST routes and require a separate mutation-risk contract. They must not be mixed into GET coverage counts.
4. Row 112's linked test is a POST-disabled test, not a GET missions test.
5. The 198 total is therefore a count of mixed HTTP method/path patterns, not 198 API endpoints. Recompute the API denominator after removing static routes, catch-all prefixes and adding parameterized routes omitted earlier.

## 3. Security, privacy and HQ reality findings

### Event and task payload exposure

- `GET /api/events` returns `e.payload` for every latest EventLedger event. This is a broader data projection than `GET /api/agents/{agent_id}/events`, which intentionally omits payload.
- Earlier Cycle 4.1 findings show CoordinationFabric subject/body/evidence_json can be persisted plaintext in SQLite and an EventLedger entry includes plaintext subject. The raw events route can therefore disclose confidential coordination payloads to any authenticated Owner principal.
- `GET /api/tasks` returns raw `last_error`. A stack trace, path, provider response or accidental secret may be exposed. The existing test only checks an empty queue, so the “sanitized” claim is unsupported.
- Proposed remediation: expose a safe event projection by default (IDs/time/actor/domain/type/aggregate/hash), omit or classify payload fields, and require a separate explicit FGT forensic export contract for any sensitive payload. Sanitize task error to bounded code/category and store detailed diagnostics in protected artifacts.

### Live presence and HQ

- The presence handler requires an explicit event with schema_version, nonempty session_ref, actor==aggregate, known actor_version and a valid room/status.
- It does **not** resolve session_ref against RuntimeHost session authority or verify that the session is current, unexpired and unrevoked.
- The HTTP test deliberately supplies an arbitrary nonempty session_ref and the endpoint accepts it. This proves event-backed last-reported location, not live presence.
- Rename the projection to “last reported presence” or add a session-authority validation adapter with revocation/expiry tests before displaying “active now”.
- GET /api/agents returns persisted profile roster, not active workers. Configured profiles must not be counted as running agents.
- GET /api/office-layout returns static layout JSON. This confirms 2D configuration, not 3D rendering or live runtime occupancy.

### AQIL mutation boundaries

- Agent risk review requires AGENT bearer and exact request keys, but route-level HTTP tests are absent. Service tests must be complemented by wrong-role, revoked-session, conflict-of-interest, duplicate-review and malformed-hash HTTP tests.
- Owner risk decision requires OWNER + actor_id=FGT and exact body fields. No HTTP test proves only FGT can record final decisions.
- Research-run preparation binds experiment, holdout window, purge/embargo, baseline, seed and reproduction commit. No HTTP test verifies these controls or that preparation cannot execute a live market action.
- Experiment preregistration carries datasets, source hashes, code commit, costs, capacity, failure modes and kill criteria. No HTTP test proves the full immutable manifest or duplicate-key behavior.
- All AQIL actions are research/paper-only; no broker, exchange, custody, token signing or live order integration is configured.

## 4. Required remediation backlog

| ID | Priority | Required work |
|---|---|---|
| MC-GET-068 | P0 | Remove raw EventLedger payload from default GET /api/events projection; classify payload data and add secret/confidentiality regression tests |
| MC-GET-069 | P0 | Sanitize GET /api/tasks last_error; add populated queue tests proving no stack trace, path, secret or provider payload exposure |
| MC-GET-070 | P1 | Validate presence session_ref against active RuntimeHost session, expiry and revocation; otherwise label last-reported presence |
| MC-GET-071 | P1 | Parameterize agent history route as /api/agents/{agent_id}/events and reclassify bare prefix |
| MC-GET-072 | P1 | Add GET /api/missions populated response/ACL/sanitization tests; remove false POST test association |
| MC-GET-073 | P1 | Add direct HTTP tests for AQIL Agent risk review and FGT risk decision endpoints |
| MC-GET-074 | P1 | Add direct HTTP tests for AQIL experiment preregistration and research-run preparation, including holdout/manifest/idempotency boundaries |
| MC-GET-075 | P2 | Validate full office-layout schema at load and add malformed-but-valid-JSON tests |
| MC-GET-076 | P2 | Separate static document/assets from API route inventory and recompute denominator |
| MC-GET-077 | P2 | Ensure roster UI labels configured profiles separately from active runtime agents |

No source correction is made in this batch; remediation remains proposed pending implementation review.

## 5. W0 task updates

- Task 9 (code-to-requirement): **PARTIAL** — final listed GETs and four AQIL POST handlers traced to exact source branches.
- Task 10 (test-to-requirement): **PARTIAL** — raw events/tasks lack populated sanitization tests; missions false test association; four AQIL POSTs lack HTTP tests.
- Task 11 (gap backlog): **UPDATED** — P0 event payload/task error exposure and stale presence semantics recorded.
- Task 12 (dependencies): **PARTIAL** — EventLedger, RuntimeHost session authority, ProfileStore, TaskQueue, MissionStore and AQIL risk/research/experiment services pinned.
- Task 13 (document verification): pending post-commit fetch.

## 6. Safety

Read-only inspection only. No source, tests, UI, config or route matrix was changed. No tests/CI executed. No AQIL experiment/review/decision was submitted; no market data, broker, wallet, exchange or Whetzy repository accessed. No merge/rebase/retarget/force-push/main write.

**Result:** rows 105–117 reviewed. Two P0 data-minimization issues and one live-presence semantic gap were found; four AQIL POST routes lack HTTP tests. W0 remains IN_PROGRESS / NOT ACCEPTED.
