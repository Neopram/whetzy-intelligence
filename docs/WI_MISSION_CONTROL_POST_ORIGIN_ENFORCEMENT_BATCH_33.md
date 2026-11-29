# WI Mission Control POST Origin Enforcement — Batch 33

**Date:** 2026-11-26  
**Implementation PR:** [#14](https://github.com/Neopram/whetzy-intelligence/pull/14)  
**Implementation head inspected:** `0534bd5e862985a44bc0db9755b7035220c077ba`  
**Audit PR:** [#23](https://github.com/Neopram/whetzy-intelligence/pull/23)  
**Mode:** bounded HTTP request-origin hardening and regression-test authoring. Tests were not executed.

## 1. Finding

Mission Control's POST handler rejected a supplied cross-origin Origin, but treated a missing Origin as acceptable. A browser-originated cross-site form/request must not be able to reach a state-changing local endpoint merely because the request omitted the Origin header.

Mission Control is a browser-facing loopback application and its browser POSTs naturally carry an Origin header. The API now requires that signal rather than silently accepting its absence.

## 2. Change implemented

### HTTP-ORIGIN-01 — same-origin Origin is mandatory

In `src/wi/mission_control.py::Handler.do_POST`:
- missing Origin returns HTTP 403 before route dispatch or request-body parsing;
- the Origin must use the local HTTP scheme and have a netloc exactly matching the request Host;
- paths, query strings, fragments and userinfo are rejected;
- foreign or malformed Origin values return HTTP 403.

Loopback Host validation remains defense-in-depth; it does not replace Owner/Agent authentication. Bearer authentication remains separately required by protected route handlers.

### HTTP-ORIGIN-02 — tests and fixtures updated

File: `tests/test_mission_control.py`
- The common POST test helpers now send the exact local Origin.
- Direct POST tests were updated to send Origin when testing authentication behavior, so they reach the intended auth branch.
- `test_owner_post_requires_same_origin_even_with_valid_session` verifies that both missing Origin and a foreign Origin return HTTP 403 even when a valid Owner session is supplied.
- The Owner coordination test now uses a revocable Owner session instead of relying on the long-lived bootstrap bearer for ordinary API authentication.

## 3. Acceptance update

PR #20 CAP-13 now requires every Mission Control POST to reject missing, malformed or cross-origin Origin before request parsing or mutation, with HTTP regression coverage.

No capability status changed. The programme remains `IN_PROGRESS`, with zero accepted capabilities.

## 4. Verification and non-claims

- Static source review: performed.
- Regression tests: authored, not executed.
- GitHub Actions workflow-run lookup for exact PR #14 head `0534bd5e862985a44bc0db9755b7035220c077ba`: empty workflow-run list.
- No local HTTP server test, browser test, full suite or CI result is claimed.
- No capability accepted, no wave closed, no merge/deployment/provider activation, no financial action and no Whetzy repository access occurred.

## 5. Next bounded work

1. Execute Mission Control route tests against a pinned PR #14 checkout.
2. Run a browser-level same-origin/cross-origin test against the actual UI origin and configured loopback host.
3. Review all POST route error handling for consistent 401/403/400/503 mapping and sanitized errors.
4. Preserve explicit Origin requirements for local automation clients; callers outside a browser must provide the exact configured Origin deliberately.
