# WI Mission Control Internal Error Sanitization — Batch 35

**Date:** 2026-11-26  
**Implementation PR:** [#14](https://github.com/Neopram/whetzy-intelligence/pull/14)  
**Implementation head inspected:** `7fcddc1e44982c465640d137125a5c16dd96548f`  
**Audit PR:** [#23](https://github.com/Neopram/whetzy-intelligence/pull/23)  
**Mode:** bounded service-error response sanitization and regression-test authoring. Tests were not executed.

## 1. Change implemented

Following Batch 34, Mission Control no longer returns raw PermissionError details and no longer maps PermissionError to 400. This batch sanitizes the remaining RuntimeError service-failure responses in the inspected handlers.

- Seven `except RuntimeError as exc` handlers that returned `str(exc)` now return a generic HTTP 503 `Service unavailable`.
- One representative Agent Academy route regression test was added: an authenticated Agent without the required assessor capability receives HTTP 403 rather than HTTP 400.

Validation errors remain HTTP 400 with their existing validation text. This preserves actionable field-level feedback while separating it from authorization and service-internal errors.

## 2. Regression coverage authored

File: `tests/test_mission_control.py`
- `test_agent_academy_permission_failure_returns_403_not_400` uses a valid Agent session lacking assessor authority and expects HTTP 403 from the merit assessment route.
- The same test helper sends a same-origin Origin header, so the request reaches the authorization branch rather than failing the Origin guard.

The test is authored, not executed.

## 3. Remaining error-surface work

Static scan still shows ValueError/TypeError validation messages returned to clients. These are currently treated as client-correctable validation errors, but require a route-by-route review to ensure they never contain:
- filesystem paths or database internals;
- provider response bodies or credentials;
- SQL fragments or raw exception chains;
- private evidence content or untrusted payload echoes.

Correlation IDs and structured server-side diagnostics are not implemented by this batch. The API should not expose internal stack traces; diagnostics need a separate redacted logging contract.

## 4. Verification and non-claims

- Static source review: performed.
- RuntimeError sanitization: implemented for seven handlers.
- Representative HTTP test: authored, not executed.
- GitHub Actions workflow-run lookup for exact PR #14 head `7fcddc1e44982c465640d137125a5c16dd96548f`: empty workflow-run list.
- No local tests, live HTTP test, browser test, full suite or CI result is claimed.
- No capability accepted, no wave closed, no merge/deployment/provider activation, no financial action and no Whetzy repository access occurred.
