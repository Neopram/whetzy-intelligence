# WI Mission Control HTTP Route Inventory — 2026-11-26

**Baseline:** `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Source:** `src/wi/mission_control.py` (3,462 lines)  
**Method:** static extraction of `if path ==` and `if path.startswith` route conditions from `do_GET` and `do_POST`.

## 1. Inventory totals

- Route conditions found: **200**
- Unique method + path-pattern pairs: **198**
- GET patterns: **113**
- POST patterns: **85**
- UI `ui/app.js` static endpoint strings previously compared: **154**; all 154 appeared as literals somewhere in the Mission Control handler.
- That path-string overlap does **not** prove method, request schema, response schema, authorization, error handling or browser behavior matches.

## 2. Route patterns

| Method | Line | Match | Path/prefix |
|---|---:|---|---|
| GET | 110 | exact | `/api/health` |
| GET | 115 | prefix | `/api/whetzy/` |
| GET | 116 | exact | `/api/whetzy/integration-status` |
| GET | 120 | exact | `/api/whetzy/summary` |
| GET | 122 | exact | `/api/whetzy/proposals` |
| GET | 126 | exact | `/api/institution/roadmap` |
| GET | 130 | exact | `/api/institution/departments` |
| GET | 132 | exact | `/api/operations/plans` |
| GET | 134 | exact | `/api/ventures` |
| GET | 136 | exact | `/api/research/summary` |
| GET | 138 | exact | `/api/research/providers/status` |
| GET | 140 | exact | `/api/providers/status` |
| GET | 142 | exact | `/api/academy/competency-audit` |
| GET | 144 | exact | `/api/wallet/readiness` |
| GET | 148 | exact | `/api/learning/summary` |
| GET | 161 | exact | `/api/agent/academy/curricula` |
| GET | 162 | exact | `/api/agent/academy/certifications` |
| GET | 167 | exact | `/api/agent/memory` |
| GET | 215 | exact | `/api/owner/memory/summary` |
| GET | 219 | exact | `/api/owner/memory/records` |
| GET | 223 | exact | `/api/owner/memory/review-queue` |
| GET | 233 | prefix | `/api/owner/memory/records/` |
| GET | 239 | exact | `/api/owner/profiles` |
| GET | 244 | exact | `/api/owner/skill-candidates` |
| GET | 248 | prefix | `/api/owner/skill-candidates/` |
| GET | 254 | prefix | `/api/owner/academy/` |
| GET | 257 | exact | `/api/owner/academy/summary` |
| GET | 258 | exact | `/api/owner/academy/curricula` |
| GET | 259 | exact | `/api/owner/academy/enrollments` |
| GET | 260 | exact | `/api/owner/academy/assessments` |
| GET | 261 | exact | `/api/owner/academy/certifications` |
| GET | 262 | exact | `/api/owner/academy/mentorships` |
| GET | 263 | exact | `/api/owner/academy/promotions` |
| GET | 264 | exact | `/api/owner/academy/succession-roles` |
| GET | 267 | exact | `/api/owner/evolution/evaluator` |
| GET | 271 | exact | `/api/owner/evolution/evaluations` |
| GET | 275 | exact | `/api/owner/reflections` |
| GET | 279 | prefix | `/api/owner/reflections/` |
| GET | 291 | exact | `/api/coordination/summary` |
| GET | 293 | exact | `/api/owner/research/searches` |
| GET | 298 | prefix | `/api/owner/research/searches/` |
| GET | 304 | prefix | `/api/owner/models/evidence/` |
| GET | 317 | exact | `/api/owner/runtime/retention-preview` |
| GET | 339 | exact | `/api/owner/runtime/service-status` |
| GET | 379 | exact | `/api/owner/business-studio/channels` |
| GET | 399 | exact | `/api/owner/business-studio/offers` |
| GET | 419 | exact | `/api/owner/business-studio/assurance` |
| GET | 438 | exact | `/api/owner/business-studio/jobs` |
| GET | 502 | exact | `/api/owner/finance/recovery` |
| GET | 517 | exact | `/api/owner/finance/recovery/retention-preview` |
| GET | 532 | exact | `/api/owner/finance/period-close` |
| GET | 549 | prefix | `/api/owner/finance/period-close/` |
| GET | 565 | exact | `/api/owner/finance/tax-obligations` |
| GET | 585 | exact | `/api/owner/finance/treasury-compartments` |
| GET | 605 | exact | `/api/owner/finance/operations` |
| GET | 624 | exact | `/api/owner/finance/documents` |
| GET | 640 | exact | `/api/owner/finance/accounting-controls` |
| GET | 659 | exact | `/api/owner/finance/chart-templates` |
| GET | 675 | exact | `/api/owner/finance/accounting-policies` |
| GET | 691 | exact | `/api/owner/economy/policies` |
| GET | 711 | exact | `/api/owner/economy/governance` |
| GET | 729 | exact | `/api/owner/economy/integrity` |
| GET | 748 | exact | `/api/owner/economy/contributions` |
| GET | 769 | exact | `/api/owner/token-readiness/paper-markets` |
| GET | 793 | exact | `/api/owner/token-readiness/participation` |
| GET | 815 | exact | `/api/owner/token-readiness/reviews` |
| GET | 838 | exact | `/api/owner/aqil/risk-governance` |
| GET | 857 | exact | `/api/owner/aqil/paper-portfolios` |
| GET | 876 | exact | `/api/owner/aqil/research-runs` |
| GET | 895 | exact | `/api/owner/aqil/experiments` |
| GET | 914 | exact | `/api/owner/aqil/market-data/catalog` |
| GET | 933 | exact | `/api/owner/wealth/boundary` |
| GET | 948 | exact | `/api/owner/wealth/snapshots` |
| GET | 967 | exact | `/api/owner/wealth/reconciliations` |
| GET | 986 | exact | `/api/owner/token-readiness/overview` |
| GET | 1001 | exact | `/api/owner/token-readiness/disclosures` |
| GET | 1021 | exact | `/api/owner/token-readiness/contract-specs` |
| GET | 1043 | exact | `/api/owner/token-readiness/tokenomics-scenarios` |
| GET | 1066 | exact | `/api/owner/token-readiness/issuer-dossiers` |
| GET | 1090 | exact | `/api/owner/token-readiness/legal-dossiers` |
| GET | 1112 | exact | `/api/owner/token-readiness/proposals` |
| GET | 1132 | exact | `/api/owner/business-studio/workspace` |
| GET | 1153 | exact | `/api/owner/commercial/workspace` |
| GET | 1174 | exact | `/api/owner/pilots` |
| GET | 1193 | prefix | `/api/owner/pilots/` |
| GET | 1213 | exact | `/api/owner/models/policy-evidence` |
| GET | 1234 | prefix | `/api/owner/models/policy-evidence/` |
| GET | 1257 | exact | `/api/agent/mailbox/inbox` |
| GET | 1265 | exact | `/api/owner/resource-budgets/alerts` |
| GET | 1284 | exact | `/api/owner/resource-budgets/summary` |
| GET | 1297 | exact | `/api/owner/models/evidence` |
| GET | 1309 | exact | `/api/owner/mailbox/outbox` |
| GET | 1321 | exact | `/api/owner/coordination/inbox` |
| GET | 1326 | prefix | `/api/owner/coordination/thread/` |
| GET | 1332 | exact | `/api/owner/runtime/supervisor/runs` |
| GET | 1341 | prefix | `/api/owner/governance/decisions/` |
| GET | 1354 | exact | `/api/owner/executive/notifications/policy` |
| GET | 1366 | exact | `/api/owner/executive/briefing` |
| GET | 1381 | exact | `/api/owner/executive/alerts` |
| GET | 1399 | exact | `/api/owner/executive/telemetry` |
| GET | 1411 | exact | `/api/owner/jarvis/authority` |
| GET | 1423 | exact | `/api/executive/summary` |
| GET | 1446 | exact | `/api/runtime/resources` |
| GET | 1449 | exact | `/api/runtime/status` |
| GET | 1476 | exact | `/api/runtime/runs` |
| GET | 1484 | exact | `/api/office-layout` |
| GET | 1491 | prefix | `/api/agents/` |
| GET | 1501 | exact | `/api/presence` |
| GET | 1540 | exact | `/api/events` |
| GET | 1546 | exact | `/api/agents` |
| GET | 1568 | exact | `/api/tasks` |
| GET | 1583 | exact | `/api/missions` |
| GET | 1591 | exact | `/` |
| POST | 1608 | exact | `/api/agent/aqil/risk-reviews` |
| POST | 1633 | exact | `/api/owner/aqil/risk-decisions` |
| POST | 1692 | exact | `/api/owner/aqil/research-runs` |
| POST | 1717 | exact | `/api/owner/aqil/experiments` |
| POST | 1783 | exact | `/api/owner/wealth/risk` |
| POST | 1808 | exact | `/api/owner/wealth/reconciliations` |
| POST | 1835 | exact | `/api/owner/wealth/snapshots` |
| POST | 1862 | exact | `/api/agent/token-readiness/paper-orders` |
| POST | 1887 | exact | `/api/agent/token-readiness/participation` |
| POST | 1912 | exact | `/api/agent/token-readiness/reviews` |
| POST | 1938 | exact | `/api/owner/session` |
| POST | 1950 | exact | `/api/agent/finance/documents/review` |
| POST | 1973 | exact | `/api/agent/finance/period-close/review` |
| POST | 1995 | exact | `/api/agent/finance/tax-obligations/review` |
| POST | 2017 | exact | `/api/agent/finance/treasury-compartments/review` |
| POST | 2039 | exact | `/api/agent/finance/opening-balances/review` |
| POST | 2061 | exact | `/api/agent/finance/chart-templates/review` |
| POST | 2084 | exact | `/api/agent/finance/accounting-policies/review` |
| POST | 2107 | exact | `/api/agent/business-studio/assurance/review` |
| POST | 2130 | exact | `/api/agent/business-studio/providers/capabilities/review` |
| POST | 2153 | exact | `/api/agent/business-studio/support/cases` |
| POST | 2178 | exact | `/api/agent/pilot/review` |
| POST | 2198 | exact | `/api/agent/business-studio/reviews/decision` |
| POST | 2238 | exact | `/api/agent/mailbox/send` |
| POST | 2243 | exact | `/api/agent/mailbox/claim` |
| POST | 2245 | exact | `/api/agent/mailbox/acknowledge` |
| POST | 2275 | exact | `/api/agent/skill-candidates/propose` |
| POST | 2285 | exact | `/api/agent/skill-candidates/evaluation` |
| POST | 2292 | exact | `/api/agent/reflections/create` |
| POST | 2329 | exact | `/api/agent/academy/enroll` |
| POST | 2332 | exact | `/api/agent/academy/assess` |
| POST | 2336 | exact | `/api/agent/academy/promotion/propose` |
| POST | 2340 | exact | `/api/agent/academy/merit/assess` |
| POST | 2382 | exact | `/api/owner/token-readiness/disclosures` |
| POST | 2396 | exact | `/api/owner/token-readiness/disclosures/reviews` |
| POST | 2409 | exact | `/api/owner/token-readiness/paper-markets` |
| POST | 2423 | exact | `/api/owner/token-readiness/contract-specs` |
| POST | 2438 | exact | `/api/owner/token-readiness/tokenomics-scenarios` |
| POST | 2452 | exact | `/api/owner/token-readiness/issuer-dossiers` |
| POST | 2467 | exact | `/api/owner/token-readiness/legal-dossiers` |
| POST | 2557 | exact | `/api/owner/finance/cash-flow/forecast` |
| POST | 2728 | exact | `/api/owner/economy/reward-simulation` |
| POST | 2929 | exact | `/api/owner/business-studio/ventures` |
| POST | 2973 | exact | `/api/owner/business-studio/reviews/open` |
| POST | 2986 | exact | `/api/owner/business-studio/releases/approve` |
| POST | 3000 | exact | `/api/owner/governance/decisions/context` |
| POST | 3011 | exact | `/api/owner/governance/decisions/outcome` |
| POST | 3020 | exact | `/api/owner/executive/briefing/generate` |
| POST | 3027 | prefix | `/api/owner/executive/alerts/` |
| POST | 3032 | exact | `/api/owner/executive/alerts/acknowledge` |
| POST | 3034 | exact | `/api/owner/executive/alerts/assign` |
| POST | 3036 | exact | `/api/owner/executive/alerts/resolve` |
| POST | 3038 | exact | `/api/owner/executive/alerts/lifecycle` |
| POST | 3043 | exact | `/api/owner/coordination/acknowledge` |
| POST | 3049 | exact | `/api/owner/coordination/process` |
| POST | 3058 | exact | `/api/owner/runtime/supervise` |
| POST | 3070 | exact | `/api/owner/runtime/retry-key-restart` |
| POST | 3083 | exact | `/api/owner/runtime/rotate-key` |
| POST | 3096 | exact | `/api/owner/runtime/reconcile` |
| POST | 3108 | prefix | `/api/owner/academy/` |
| POST | 3115 | exact | `/api/owner/academy/curricula/publish` |
| POST | 3117 | exact | `/api/owner/academy/certificates/issue` |
| POST | 3121 | exact | `/api/owner/academy/certificates/revoke` |
| POST | 3124 | exact | `/api/owner/academy/mentorship/assign` |
| POST | 3129 | exact | `/api/owner/academy/promotion/review` |
| POST | 3132 | exact | `/api/owner/academy/succession/roles/create` |
| POST | 3136 | exact | `/api/owner/academy/succession/candidates/add` |
| POST | 3143 | exact | `/api/owner/evolution/evaluate` |
| POST | 3153 | exact | `/api/owner/memory/index` |
| POST | 3168 | exact | `/api/owner/memory/revoke` |
| POST | 3179 | exact | `/api/owner/memory/review` |
| POST | 3190 | exact | `/api/owner/context/publish` |
| POST | 3206 | exact | `/api/owner/context/disable` |
| POST | 3218 | exact | `/api/owner/pilot/prepare` |
| POST | 3231 | exact | `/api/owner/pilot/accept` |
| POST | 3243 | exact | `/api/owner/models/probe` |
| POST | 3264 | exact | `/api/owner/models/policy-evidence` |
| POST | 3280 | exact | `/api/owner/mailbox/retention-sweep` |
| POST | 3291 | exact | `/api/owner/resource-budgets/alert-policy` |
| POST | 3305 | exact | `/api/owner/resource-budgets/set` |
| POST | 3318 | exact | `/api/owner/schedules/register` |
| POST | 3332 | exact | `/api/owner/schedules/materialize` |
| POST | 3342 | exact | `/api/owner/schedules/dispatch` |
| POST | 3357 | exact | `/api/owner/tasks/reconcile-expired` |
| POST | 3371 | exact | `/api/owner/research/search` |

## 3. Security and integration notes

- The server is designed for loopback use; startup binds to `127.0.0.1` by default.
- Host validation, same-origin POST checks, request body bounds and failed-authentication throttling are present in the handler.
- Owner and Agent roles use distinct bearer/session verification; each route still needs its own contract-level review.
- GET includes local status/projection routes as well as Owner- and Agent-authenticated routes.
- POST includes local state changes (messages, Academy records, governance context/outcome, token readiness records, finance reviews, resource budgets, schedules and runtime administration). These are not equivalent to external production writes.
- External payment, bank, wallet, exchange, Whetzy repository write, token deployment and public publishing actions remain disabled or absent.
- Whetzy status/summary/stewardship projections exist, but no Mission Control route invokes `WhetzyGitHubReadAdapter.read_source_file`.
- Institutional governance has read/journal/context/outcome routes, but not the complete docket/motion/vote/ratification lifecycle (see Batch 09).
- `MissionControlHandler` remains a large monolithic handler; route-level tests exist, but no browser E2E suite or generated OpenAPI/JSON Schema contract is present.

## 4. Required closure work

For every route pattern, create a row with:
1. exact HTTP method and path, including dynamic parameter grammar;
2. authentication class (public loopback / Owner FGT / registered Agent / service-only);
3. authorization predicate and compartment/data-class scope;
4. strict request and response schema;
5. body/parameter/rate limits and idempotency behavior;
6. service dependency and whether it is attached in default startup or only with `WI_PREPARE_RUNTIME_HOST=true`;
7. persistence and append-only event;
8. external side-effect classification (none/local/draft/external/live);
9. negative tests (unauthenticated, wrong role, cross-compartment, replay, malformed payload, unavailable service);
10. browser consumer and user-visible failure state.

Generate route contracts from code where practical; do not treat this static route extraction as security certification.

## 5. Static route-string vs HTTP test-string comparison

The `tests/test_mission_control.py` file contains 72 declared test methods and 135 distinct literal `/api/` path strings. Compared with the 198 unique method/path patterns extracted from the handler:
- 115 patterns have a matching or prefix-related literal in the HTTP test file;
- **83 patterns have no matching literal path in that test file** (35 GET and 48 POST).

This is not a statement that all 83 routes are untested: subsystem tests may exercise their services, and dynamic route construction can evade literal matching. It is a requirement for an explicit route-to-test crosswalk. These patterns should receive either a direct HTTP test or a documented reason why a service-level test is sufficient:

| Method | Source line | Route pattern |
|---|---:|---|
| GET | 126 | `/api/institution/roadmap` |
| GET | 138 | `/api/research/providers/status` |
| GET | 140 | `/api/providers/status` |
| GET | 142 | `/api/academy/competency-audit` |
| GET | 144 | `/api/wallet/readiness` |
| GET | 162 | `/api/agent/academy/certifications` |
| GET | 258 | `/api/owner/academy/curricula` |
| GET | 260 | `/api/owner/academy/assessments` |
| GET | 261 | `/api/owner/academy/certifications` |
| GET | 262 | `/api/owner/academy/mentorships` |
| GET | 263 | `/api/owner/academy/promotions` |
| GET | 264 | `/api/owner/academy/succession-roles` |
| GET | 271 | `/api/owner/evolution/evaluations` |
| GET | 379 | `/api/owner/business-studio/channels` |
| GET | 399 | `/api/owner/business-studio/offers` |
| GET | 769 | `/api/owner/token-readiness/paper-markets` |
| GET | 838 | `/api/owner/aqil/risk-governance` |
| GET | 857 | `/api/owner/aqil/paper-portfolios` |
| GET | 876 | `/api/owner/aqil/research-runs` |
| GET | 895 | `/api/owner/aqil/experiments` |
| GET | 914 | `/api/owner/aqil/market-data/catalog` |
| GET | 933 | `/api/owner/wealth/boundary` |
| GET | 948 | `/api/owner/wealth/snapshots` |
| GET | 967 | `/api/owner/wealth/reconciliations` |
| GET | 986 | `/api/owner/token-readiness/overview` |
| GET | 1001 | `/api/owner/token-readiness/disclosures` |
| GET | 1321 | `/api/owner/coordination/inbox` |
| GET | 1332 | `/api/owner/runtime/supervisor/runs` |
| GET | 1341 | `/api/owner/governance/decisions/` |
| GET | 1354 | `/api/owner/executive/notifications/policy` |
| GET | 1366 | `/api/owner/executive/briefing` |
| GET | 1381 | `/api/owner/executive/alerts` |
| GET | 1399 | `/api/owner/executive/telemetry` |
| GET | 1411 | `/api/owner/jarvis/authority` |
| GET | 1540 | `/api/events` |
| POST | 1608 | `/api/agent/aqil/risk-reviews` |
| POST | 1633 | `/api/owner/aqil/risk-decisions` |
| POST | 1692 | `/api/owner/aqil/research-runs` |
| POST | 1717 | `/api/owner/aqil/experiments` |
| POST | 1783 | `/api/owner/wealth/risk` |
| POST | 1808 | `/api/owner/wealth/reconciliations` |
| POST | 1835 | `/api/owner/wealth/snapshots` |
| POST | 1862 | `/api/agent/token-readiness/paper-orders` |
| POST | 1995 | `/api/agent/finance/tax-obligations/review` |
| POST | 2017 | `/api/agent/finance/treasury-compartments/review` |
| POST | 2107 | `/api/agent/business-studio/assurance/review` |
| POST | 2243 | `/api/agent/mailbox/claim` |
| POST | 2245 | `/api/agent/mailbox/acknowledge` |
| POST | 2285 | `/api/agent/skill-candidates/evaluation` |
| POST | 2292 | `/api/agent/reflections/create` |
| POST | 2332 | `/api/agent/academy/assess` |
| POST | 2336 | `/api/agent/academy/promotion/propose` |
| POST | 2340 | `/api/agent/academy/merit/assess` |
| POST | 2382 | `/api/owner/token-readiness/disclosures` |
| POST | 2396 | `/api/owner/token-readiness/disclosures/reviews` |
| POST | 2409 | `/api/owner/token-readiness/paper-markets` |
| POST | 2986 | `/api/owner/business-studio/releases/approve` |
| POST | 3000 | `/api/owner/governance/decisions/context` |
| POST | 3011 | `/api/owner/governance/decisions/outcome` |
| POST | 3020 | `/api/owner/executive/briefing/generate` |
| POST | 3027 | `/api/owner/executive/alerts/` |
| POST | 3032 | `/api/owner/executive/alerts/acknowledge` |
| POST | 3034 | `/api/owner/executive/alerts/assign` |
| POST | 3036 | `/api/owner/executive/alerts/resolve` |
| POST | 3038 | `/api/owner/executive/alerts/lifecycle` |
| POST | 3070 | `/api/owner/runtime/retry-key-restart` |
| POST | 3083 | `/api/owner/runtime/rotate-key` |
| POST | 3096 | `/api/owner/runtime/reconcile` |
| POST | 3115 | `/api/owner/academy/curricula/publish` |
| POST | 3117 | `/api/owner/academy/certificates/issue` |
| POST | 3121 | `/api/owner/academy/certificates/revoke` |
| POST | 3124 | `/api/owner/academy/mentorship/assign` |
| POST | 3129 | `/api/owner/academy/promotion/review` |
| POST | 3132 | `/api/owner/academy/succession/roles/create` |
| POST | 3136 | `/api/owner/academy/succession/candidates/add` |
| POST | 3190 | `/api/owner/context/publish` |
| POST | 3206 | `/api/owner/context/disable` |
| POST | 3218 | `/api/owner/pilot/prepare` |
| POST | 3280 | `/api/owner/mailbox/retention-sweep` |
| POST | 3318 | `/api/owner/schedules/register` |
| POST | 3332 | `/api/owner/schedules/materialize` |
| POST | 3342 | `/api/owner/schedules/dispatch` |
| POST | 3357 | `/api/owner/tasks/reconcile-expired` |

Do not promote route coverage from this static comparison. Every route still needs auth, payload, response, persistence, error, replay and UI-consumer mapping.

## 6. Confidentiality review — unauthenticated loopback GET projections

The following GET routes are handled before any Owner/Agent token verification. They are reachable only through the loopback-bound server and Host guard, but loopback is not equivalent to Owner authentication: other local processes can issue HTTP requests to the same port.

| Route | Current response characteristic | Review |
|---|---|---|
| `/api/whetzy/integration-status` | Whetzy autonomy/connectivity status | Likely low sensitivity; review exact projection |
| `/api/whetzy/summary` | Local stewardship summary | Owner-gate if it contains private proposal counts/metadata |
| `/api/whetzy/proposals` | Up to 100 proposal records | HIGH: review proposal content/evidence references; prefer FGT auth |
| `/api/institution/roadmap` | Ten-leap status registry | Low-to-medium; may reveal internal roadmap |
| `/api/institution/departments` | Department inventory | Review owner/control metadata |
| `/api/operations/plans` | Internal plans | HIGH: business strategy and execution state |
| `/api/ventures` | Opportunity/venture records | HIGH: commercial strategy |
| `/api/research/summary` | Research summary | HIGH if it includes unpublished findings |
| `/api/research/providers/status`, `/api/providers/status` | Provider readiness | Low-to-medium; no credentials should ever appear |
| `/api/academy/competency-audit` | Agent competency audit | HIGH: performance/evaluation information |
| `/api/wallet/readiness` | Wallet readiness projection | Low if strictly metadata; must never expose addresses/keys |
| `/api/learning/summary` | Learning metrics | Review for personal or agent performance data |
| `/api/coordination/summary` | Coordination totals | Low if aggregate only; verify no thread metadata |
| `/api/runtime/resources`, `/api/runtime/status` | Host/resource/runtime state | Low-to-medium; no paths, secrets or process arguments |
| `/api/runtime/runs` | Recent run metadata and artifact hashes | HIGH: consider Owner-only |
| `/api/office-layout` | Office layout JSON | Low; configuration only |
| `/api/agents/{id}/events` | Agent event metadata (no payload) | Review agent activity privacy |
| `/api/presence` | Agent location/status/mission | HIGH: internal activity and mission disclosure |
| `/api/events` | Last 100 events **including full event payloads** | CRITICAL: payloads may contain internal evidence, decisions, references or sensitive context; Owner-gate or expose a strict redacted projection |
| `/api/agents` | Agent profile and full metadata JSON | HIGH: clearance/compartment/role metadata; Owner-gate or minimize |
| `/api/tasks` | Task records including `last_error`, assignment and lease metadata | HIGH: raw errors may leak paths, provider details or internal state |
| `/api/missions` | Mission records including `approval_ref` | HIGH: approval references and internal acceptance state |

**Confirmed highest-priority response issue:** `GET /api/events` serializes `e.payload` for each event without an Owner/Agent check. `GET /api/tasks` returns `last_error`; `GET /api/missions` returns `approval_ref`. The current test `test_agent_history_endpoint_returns_matching_events_without_payload` checks the per-agent history route, not the general `/api/events` route.

**Closure recommendation:**
1. Default all business, agent-performance, task, mission, presence, research and Whetzy data projections to FGT Owner authentication.
2. Keep only health, static office layout and strictly non-sensitive aggregate readiness public-local.
3. For any public-local event endpoint, return an allowlisted metadata projection; never return arbitrary event payload.
4. Redact `last_error`, paths, tokens, evidence details and `approval_ref` from non-Owner projections.
5. Add negative tests proving unauthenticated access is denied and cross-compartment data is not disclosed.
6. Keep Host/loopback validation as a separate defense-in-depth layer, not a substitute for application authorization.

## 7. POST origin handling note

`do_POST` rejects a supplied Origin unless it is same-origin HTTP matching the Host header. The Origin header is optional in the current handler. Since POST actions also require bearer authentication, this is not by itself proof of a CSRF vulnerability; nevertheless, define whether browser-originated state changes must require a valid Origin and test absent, null, malformed and cross-origin cases. Do not rely on CORS alone as authorization.

## 8. HTTP authorization/error semantics

The handler currently uses inconsistent status mapping in parts of POST:
- missing/invalid Owner bearer at the shared boundary returns **401**;
- an authenticated request that fails a route/service permission check can be caught together with `ValueError` and returned as **400**;
- selected Agent POST branches similarly catch `(ValueError, PermissionError)` and return **400**;
- GET Agent routes distinguish missing bearer (**401**) from wrong role/permission (**403**).

This makes API clients unable to reliably distinguish malformed input from authenticated-but-forbidden operations. It also makes security regression assertions less precise.

**Closure:** centralize exception-to-HTTP mapping:
- missing/invalid credentials → 401;
- authenticated principal lacks role/scope/compartment → 403;
- malformed schema/invalid domain value → 400 or 422;
- missing record → 404;
- unavailable optional service/provider → 503;
- conflict/replay/idempotency conflict → 409;
- unexpected internal exception → generic 500 with correlation ID; detailed exception remains in protected logs only.

Do not return raw exception text for sensitive policy/permission failures. Add a table-driven test for every route family and role.
