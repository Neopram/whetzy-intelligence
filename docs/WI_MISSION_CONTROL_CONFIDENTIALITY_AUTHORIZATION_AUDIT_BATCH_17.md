# WI Mission Control Confidentiality and Authorization Audit — Batch 17

**Date:** 2026-11-26  
**Baseline:** PR #14 branch `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Sources:** `src/wi/mission_control.py`, `tests/test_mission_control.py`, route inventory.  
**Mode:** read-only code/test inspection.

## 1. Threat boundary: loopback is not user authentication

The handler checks Host against `127.0.0.1`, `localhost` and `[::1]`. This prevents ordinary remote-host access through a non-loopback Host header, but it does not authenticate the local process making the request. Any other local process able to connect to the loopback port can issue HTTP GETs. Therefore sensitive projections still require application-level Owner/Agent authorization.

Positive controls observed:
- CSP, no-store, nosniff, no-referrer headers;
- HTTP access logging disabled to avoid logging request targets;
- loopback Host validation;
- Owner bearer rate limiting (20 failed attempts per client/minute);
- several Owner/Agent routes verify bearer role and service-level scope.

These controls do not substitute for route-level authorization.

## 2. MC-SEC-01 — Sensitive GET routes are reachable without a bearer token

The following routes are returned before the Owner/Agent authentication branches in `do_GET`:
- `/api/whetzy/summary` and `/api/whetzy/proposals`;
- `/api/operations/plans`, `/api/ventures`, `/api/research/summary`;
- `/api/academy/competency-audit`, `/api/learning/summary`;
- `/api/runtime/runs`, `/api/presence`, `/api/agents/{id}/events`;
- `/api/agents`, `/api/tasks`, `/api/missions`;
- `/api/events`;
- additional roadmap, departments, provider readiness and office projections.

The data sensitivity varies by route, but the code makes the projections locally reachable without FGT or Agent identity.

**Test evidence:** `tests/test_mission_control.py::test_agents_endpoint_returns_registered_profile` explicitly calls `/api/agents` without a token and expects profile metadata. There is a per-agent event test that checks event payload omission, but it does not protect the general `/api/events` route.

## 3. MC-SEC-02 — Full event payload disclosure

`GET /api/events` returns the last 100 ledger events including `e.payload`. Ledger payloads can contain internal evidence references, business decisions, task context or other metadata. The route has no Owner/Agent bearer check in the inspected handler.

**Severity:** P0 for confidentiality until the event payload schema is proven to contain no sensitive content. Hash-chain integrity does not make event payloads safe to disclose.

**Required closure:**
1. Require FGT Owner authentication for the full event stream.
2. Provide a separate public-local aggregate endpoint only if necessary, with an explicit field allowlist and no event payload.
3. Add unauthenticated 401, Agent 403, Owner 200, and redaction tests.
4. Test that arbitrary event payload fields and secrets never appear in public projections.

## 4. MC-SEC-03 — Task, mission and agent projections disclose internal operational metadata

- `GET /api/tasks` returns task assignment, department, required skill, lease expiry, attempt counters and raw `last_error`.
- `GET /api/missions` returns acceptance criteria, approval-required flag and `approval_ref`.
- `GET /api/agents` returns role, department, runtime version, profile version and full profile metadata JSON.
- `GET /api/presence` returns agent status/location/mission derived from events.
- `GET /api/runtime/runs` returns agent/provider/model IDs and artifact hashes.
- `GET /api/operations/plans`, `/api/ventures`, `/api/research/summary`, `/api/whetzy/proposals` expose internal business or product records.

These fields can disclose internal strategy, operational state, evaluation/clearance metadata, approval references, error paths or artifact identifiers.

**Required closure:** FGT-authenticate full projections. If the UI needs a public-local dashboard, expose a separately constructed minimal aggregate view with explicit data-class approval. Never return raw `last_error`, `approval_ref`, arbitrary metadata or ledger payloads to unauthenticated callers.

## 5. MC-SEC-04 — Authorization policy is inconsistent across route families

- Some Owner and Agent routes return 401 for missing credentials and 403 for wrong role.
- Some POST handlers catch `PermissionError` together with `ValueError` and return 400, obscuring forbidden vs malformed.
- Some GET handlers return 503 for missing optional services, which is appropriate, but raw exception text is sometimes returned.
- POST rejects a supplied cross-origin Origin but permits an absent Origin. Bearer auth is an additional control, but browser-origin semantics should be explicit.
- `GET /api/health` is intentionally public-local and exposes event count/history validity/runtime state; it should remain a small allowlisted readiness projection.

**Required closure:** centralize exception-to-HTTP mapping and response redaction:
- 401 invalid/missing session;
- 403 authenticated but unauthorized;
- 400/422 malformed or invalid domain input;
- 404 missing record;
- 409 idempotency/state conflict;
- 503 unavailable optional dependency;
- generic 500 with correlation ID for unexpected failures, details only in protected logs.

Require valid same-origin Origin for browser state-changing requests, while keeping bearer authentication mandatory. Test absent/null/malformed/cross-origin Origin and non-browser clients explicitly.

## 6. MC-SEC-05 — UI route-string overlap is not contract coverage

The route inventory finds 154 literal endpoint strings in `ui/app.js` and all 154 strings somewhere in the Mission Control handler. This does not establish:
- correct HTTP method;
- required bearer token and role;
- request schema and unknown-field rejection;
- response schema and UI parsing;
- error-state handling;
- empty/unavailable-service behavior;
- replay/idempotency;
- persistence/audit behavior.

The static route inventory records 198 unique method/path patterns. 83 patterns have no matching literal path in `test_mission_control.py`; some may be covered indirectly, but that relationship is not yet demonstrated.

**Required closure:** generate a route contract matrix with one row per method+path pattern and fields for auth role, capability scope, compartment/data class, request schema, response schema, UI consumer, test method(s), audit event, idempotency, rate/body limits and failure mapping. Every route must be explicitly tested or formally marked intentionally unexposed/obsolete.

## 7. Priority backlog

| ID | Priority | Closure |
|---|---|---|
| MC-SEC-01 | P0 | Require auth or explicit minimal projection for every non-public route |
| MC-SEC-02 | P0 | Protect full event payloads; redact by default |
| MC-SEC-03 | P0 | Protect task/mission/agent/presence/run/business projections |
| MC-SEC-04 | P1 | Standardize status/error mapping, Origin and redaction |
| MC-SEC-05 | P1 | Complete all 198 route contracts and tests; map 83 unmatched patterns |
| MC-SEC-06 | P1 | Add loopback multi-process threat tests and local port exposure documentation |

## 8. Acceptance criteria

- No sensitive business, agent, task, mission, presence, research, Whetzy or event data is returned without the correct authenticated principal.
- Public health/office endpoints have a documented allowlist and contain no identifiers, raw payloads, errors, secrets, approval refs or sensitive metadata.
- Every route has a test for missing credentials, wrong role, malformed payload, service unavailable and correct authorized behavior where applicable.
- Every error response is sanitized and carries a correlation ID; detailed traces remain protected.
- The UI displays unavailable/forbidden states without falling back to unauthenticated data.
- Browser E2E confirms auth expiry, revocation, navigation and no data leakage after logout.

No code or policy was changed in this batch. No tests were executed. The findings are static and must be confirmed by test execution on the pinned SHA.
