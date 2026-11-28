# WI Institute Mission Control Route Crosswalk — Batch 22

**Date:** 2026-11-26  
**Code baseline:** PR #14 continuation branch `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Scope:** P07 route-level source review for Institute-related surfaces and security prerequisites.  
**Mode:** static source inspection; no tests executed and no source changes.

## 1. Route inventory baseline

The existing route inventory documents 198 unique method/path pairs (113 GET and 85 POST), 154 endpoint literals in `ui/app.js`, and 83 route patterns without a matching literal path in `tests/test_mission_control.py`. Literal overlap does not prove method/schema/auth/UI behavior. Full route-by-route P07 remains open.

This batch narrows to routes needed by the Institute: agents, events, presence, memory, Academy, career/profile, coordination, governance, runtime status and Headquarters.

## 2. Existing Institute-relevant routes

| Method/path | Current auth in source | Data/service | Audit decision |
|---|---|---|---|
| GET `/api/agents` | None | Agent profile, role, department, runtime/profile version and metadata | P0 Owner auth; metadata is sensitive |
| GET `/api/agents/{id}/events` | None | Per-agent event metadata/history | Owner or agent-self scoped auth |
| GET `/api/events` | None | Last 100 events including complete payload | P0 Owner auth; no anonymous full payload |
| GET `/api/presence` | None | Agent floor/room/status/mission from explicit events | Owner auth or minimal aggregate allowlist |
| GET `/api/tasks` | None | Assignments, skills, retries, lease and raw last_error | P0 Owner auth; redact last_error |
| GET `/api/missions` | None | Acceptance criteria, approval-required flag and approval_ref | P0 Owner auth |
| GET `/api/runtime/runs` | None | Agent/provider/model IDs, status and artifact hashes | Owner auth |
| GET `/api/coordination/summary` | None | Message/unread/thread counts | Owner auth or explicitly approved minimal aggregate |
| GET `/api/learning/summary` | None | Legacy LearningMemory aggregate counts | Owner auth; legacy path must not become canonical |
| GET `/api/academy/competency-audit` | None | Cross-agent competency audit derived from roster/taxonomy/departments | P0 Owner auth |
| GET `/api/agent/academy/curricula` | Agent bearer + role check | Academy curricula | Keep Agent-scoped; verify service ACL and data class |
| GET `/api/agent/academy/certifications` | Agent bearer + role check | Agent certifications | Keep self-scoped |
| GET `/api/agent/academy/progress` | Agent bearer + role check | Agent learning progress | Keep self-scoped |
| GET `/api/agent/memory` | Agent bearer + role check | AgentMemoryIndex retrieval through ContextRegistry | Keep compartment/data-class/allowlist controls |
| GET `/api/owner/memory/*` | FGT Owner bearer/session | Memory summary, records, review queue, record/export | Existing protected path; verify retention/redaction |
| GET `/api/owner/profiles` | FGT Owner bearer/session | Profile version history | Existing protected path |
| GET `/api/owner/academy/*` | FGT Owner bearer/session | Academy summary, curricula, enrollments, assessments, mentorships, succession | Existing protected path; resolve ACL/atomicity |
| GET `/api/owner/reflections/*` | FGT Owner bearer/session | Reflection journal | Existing protected path |
| GET `/api/owner/evolution/*` | FGT Owner bearer/session | Evaluator/evaluation state | Existing protected path; evaluator status should not imply active self-modification |
| GET `/api/owner/governance/decisions/{id}` | Owner session | Institutional governance decision record | Existing protected path |
| GET `/api/executive/summary` | Owner bootstrap/session | Executive counts, coordination summary, ledger-chain and Whetzy integration status | Existing protected path |
| GET `/api/runtime/status` | None | Provider candidates, adapters, runs, worker/host dormant state | Owner auth or strictly minimized allowlist |
| GET `/api/runtime/resources` | None | Local CPU/RAM/disk telemetry | Owner auth or minimal public-local capacity summary |
| GET `/api/office-layout` | None | Declarative floor/room layout | May remain public-local if no presence, identity or permissions are included |
| GET `/api/health` | None | Small local health/history-chain summary | May remain public-local under strict field allowlist |
| GET `/api/whetzy/summary`, `/api/whetzy/proposals` | None | Internal Whetzy stewardship records | P0 Owner auth; Whetzy remains separate compartment |
| GET `/api/operations/plans`, `/api/ventures`, `/api/research/summary` | None | Internal plans/opportunities/research | Owner auth |

### Notes on authentication labels

"Agent bearer + role check" means Mission Control verifies the bearer token and Agent role before passing the token to the service. It does not imply the endpoint is public or that the agent may read other agents' records.

"Owner bearer/session" means the route calls `_owner_token()`, then checks Owner principal where shown, and passes the verified token to the service. Some route families still need consistent 401/403/400/503 mapping and response redaction.

## 3. Missing Institute APIs

No dedicated Mission Control route was found in the inspected source for:
- InstitutionalGraph node/edge query or mutation;
- Social Intelligence Graph;
- normalized behavioral observation query;
- behavioral profile time-series/cohort comparison;
- general behavioral experiment preregistration/results/replication;
- Human Agency Preservation research;
- Explain Everything provenance resolver;
- Institute Observatory aggregate;
- authenticated Headquarters agent conversation panel based on social/behavioral evidence.

Do not add these routes before the relevant P0 confidentiality and service-level authorization defects are closed. New read routes must be projections over canonical services, not a second store.

## 4. UI surfaces versus service truth

The existing UI has agent/profile, Academy, memory, presence, runtime and Headquarters surfaces. The current static inventory records 154 endpoint literals in `ui/app.js`; this only proves strings exist in both files, not that contracts align.

For every existing/new Institute route, P07 must record:
1. exact HTTP method and path/prefix;
2. authentication mechanism and required role;
3. agent self/Owner/compartment/participant scope;
4. data class and purpose;
5. request schema, query bounds and unknown-field behavior;
6. response schema and redaction;
7. optional-service behavior (503 vs empty);
8. UI consumer and unauthorized/expired/offline states;
9. audit event and idempotency requirement for writes;
10. matching positive and negative test method(s).

## 5. Production route policy for the Institute

- All internal agent, event, task, mission, presence, coordination, Academy, memory, behavioral and research data defaults to FGT Owner authentication.
- Agent access is limited to authenticated self/explicit delegated scope.
- Same-compartment membership alone is not sufficient to read a private thread; participant/explicit delegation ACL is required unless FGT adopts a documented shared-channel policy.
- Full event payloads never appear in anonymous projections.
- Public-local endpoints are limited to health and static office layout, with explicit field allowlists.
- Loopback Host checks remain defense-in-depth and are never treated as identity.
- No UI fallback may call an unauthenticated route when Owner/Agent authorization fails.
- New Observatory endpoints must not expose graph relations until InstitutionalGraph has trusted-principal authorization and compartment-filtered queries.

## 6. P07 progress and remaining work

This batch maps the principal Institute-facing route families and their source-level authentication state. It does not complete all 198 route contracts or all 83 unmatched route/test patterns. The remaining P07 work is a complete method/path matrix for every route, including the 85 POST routes, request/response schema, CSRF/Origin, idempotency, rate/body limits, error mapping and UI consumer.

No route was changed, no test was executed and no endpoint was activated in this batch.


## 2026-11-28 route delta — Academy artifact review grants

The canonical PR #25 branch adds two Owner-only POST routes:
- /api/owner/academy/artifact-review-grants
- /api/owner/academy/artifact-review-grants/revoke

Both route through the existing authenticated Owner Academy block. The grant endpoint delegates to AcademyService, which revalidates the FGT session and invokes EncryptedArtifactVault. The vault checks enabled qualified assessor principal, department scope, exact learner-owned encrypted artifact, exact review case and bounded expiry. The revoke endpoint appends a REVOKED event without mutating the original grant. tests/test_mission_control.py contains a positive Owner / negative Agent HTTP test. The complete route matrix remains open and tests are not executed.
