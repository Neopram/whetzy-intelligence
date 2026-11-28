# WI Mission Control Internal Read API Authorization Hardening — Batch 28

**Date:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Implementation head after this package:** `5b860ce258753bd398db3cc370e128a38725dec5`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Scope:** Mission Control GET telemetry and browser client compatibility.

## 1. Change implemented

The current Mission Control `do_GET` handler exposed internal read projections to any process able to reach the loopback HTTP listener. Loopback Host validation did not authenticate the caller. The API returned agent profiles and event history, presence, missions, tasks, runtime runs and model identifiers, office layout, Whetzy stewardship summaries/proposals, institutional/operations/research data, provider readiness, Academy competency audit, wallet readiness, learning-memory summary and coordination counts.

The following changes were committed to the implementation branch:

### Server
- Added `Handler._owner_principal()` to resolve a verified bearer principal using the existing Owner authentication and rate-limiting path.
- Added a centralized Owner-only gate before internal GET routes are handled.
- Protected:
  - all `/api/whetzy/*`;
  - all `/api/institution/*`, `/api/operations/*`, `/api/research/*`, and `/api/runtime/*`;
  - provider readiness, Academy competency audit, wallet readiness, learning summary and coordination summary;
  - office layout, presence, events, agents, tasks and missions;
  - `/api/agents/{id}/events`.
- Missing/invalid Owner authentication returns 401. A valid non-Owner principal such as an Agent returns 403.
- `/api/health` remains the only explicitly allowlisted public-local diagnostic among the reviewed read endpoints; it reports coarse service/history status and does not expose agent/task/event payloads.
- Existing Owner route groups retain their existing route-level checks. Agent Academy and Agent memory routes retain their explicit Agent checks.

### Browser client
- The shared `get(path)` helper now attaches the active Owner bearer token to protected GET requests.
- Before authentication, the main refresh loads only public health and displays “OWNER SESSION REQUIRED” instead of incorrectly presenting the API as unavailable.
- After Owner bootstrap/session issuance, the UI refreshes the protected dashboard using the newly issued short-lived session.

### Regression tests authored
- Added `test_sensitive_read_apis_require_owner_and_deny_agent_principals`.
- The test matrix checks 24 sensitive GET paths for:
  - unauthenticated request → 401;
  - valid Agent session → 403;
  - valid Owner session → 200.
- Updated existing endpoint tests to use an Owner session for agent directory/history, office layout, presence, resource telemetry, tasks, Whetzy stewardship, coordination summary, learning summary, runtime status/runs, institutional/operations/research projections and Whetzy integration status.

## 2. Source changes

- `src/wi/mission_control.py` — Owner principal helper and centralized read-route guard.
- `tests/test_mission_control.py` — 24-route authorization matrix and authenticated fixtures for previously open endpoints.
- `ui/app.js` — Owner bearer propagation and pre-authentication dashboard state.

## 3. Security design decisions

- Loopback binding and Host validation remain defense-in-depth only; they are not treated as authentication.
- This package requires a verified principal with role OWNER, preserving the explicitly existing legacy Owner-session compatibility tests. It does **not** silently declare the whole identity migration complete or globally replace `owner` with `FGT`.
- FGT-only constitutional actions continue to require their existing explicit FGT checks. The separate identity reconciliation in Batch 27 remains open.
- No new public projection or new data store was introduced.
- No Whetzy repository access or data-plane integration occurred; Whetzy stewardship status remains read-only and Owner-gated.

## 4. Verification status

**Implemented in source and regression tests; not executed in this environment.**

- The commits are present on PR #14's implementation branch.
- The GitHub workflow-run lookup for the implementation head returned no PR-triggered workflow runs. The combined commit-status endpoint returned 403 from the GitHub integration, so no CI conclusion can be drawn.
- No local Python test execution, browser test, live HTTP smoke test, static type check or security test was performed.
- Do not mark CAP-01 accepted or W1 closed until the exact pinned-head tests are executed and the resulting evidence is recorded.

## 5. Remaining risks / follow-up

1. Reconcile FGT vs legacy `owner` identity composition (Batch 27); do not infer that role=OWNER alone satisfies constitutional FGT authority for every endpoint.
2. Review POST route Origin/CSRF policy and exception redaction independently.
3. Review any static asset or API response that could still leak sensitive metadata outside the protected route list.
4. Execute the full Mission Control HTTP suite, focused route matrix, and relevant Owner authentication tests against the exact head SHA.
5. Confirm the UI handles expired sessions by clearing stale authorization and presenting a reconnect state.
6. Re-run the 198-route method/path inventory after this change and ensure no new internal GET route bypasses the central policy.

## 6. Status and non-claims

- This package is a source change plus authored regression tests; tests have not run.
- No merge, deployment, external provider activation, financial operation or irreversible action occurred.
- No capability is accepted and WI is not production-ready.
