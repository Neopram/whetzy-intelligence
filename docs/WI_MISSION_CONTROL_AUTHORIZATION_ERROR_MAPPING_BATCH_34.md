# WI Mission Control Authorization Error Mapping — Batch 34

**Date:** 2026-11-26  
**Implementation PR:** [#14](https://github.com/Neopram/whetzy-intelligence/pull/14)  
**Implementation head inspected:** `4ba091814b27bba6f8f6f630306d78f7c41eb5e6`  
**Audit PR:** [#23](https://github.com/Neopram/whetzy-intelligence/pull/23)  
**Mode:** bounded HTTP status/error-response correction and static inspection. Tests were not executed.

## 1. Finding

Mission Control had many route handlers catching `(ValueError, PermissionError)` together and returning HTTP 400. This misclassified authorization failures as malformed requests. Several handlers also returned the raw `PermissionError` string, potentially disclosing internal service details.

A related governance-journal route grouped `KeyError` with validation and permission failures and returned 400 for missing records.

## 2. Change implemented in PR #14

### HTTP-ERROR-01 — distinguish authorization and validation

Across the inspected Mission Control handlers, 56 combined `(ValueError, PermissionError)` blocks that returned 400 were split:
- `PermissionError` returns HTTP 403 with a generic `Permission denied` response;
- `ValueError` remains HTTP 400 with the existing validation message.

Three combined handlers that returned 403 for both ValueError and PermissionError were split so validation errors return 400 and authorization errors return 403.

One governance-journal handler now distinguishes:
- PermissionError → 403;
- KeyError → 404 `Record not found`;
- ValueError → 400.

### HTTP-ERROR-02 — permission detail redaction

Twelve `except PermissionError as exc` handlers that emitted `str(exc)` now return a generic permission response. A follow-up static scan found:
- no remaining combined exception tuples containing PermissionError in Mission Control;
- no remaining PermissionError handlers returning raw `str(exc)`;
- no remaining PermissionError handlers mapped to HTTP 400 in the inspected source.

This is not yet a full exception-redaction audit: ValueError and RuntimeError responses still require route-by-route review to distinguish safe user validation text from internal provider/service errors.

## 3. Acceptance update

PR #20 CAP-13 now requires consistent 401/403/400/404 classification and sanitized permission/internal errors. No capability status changed.

## 4. Verification and non-claims

- Static source transformation and follow-up scan: performed.
- Unit/HTTP tests: not executed.
- GitHub Actions workflow-run lookup for exact PR #14 head `4ba091814b27bba6f8f6f630306d78f7c41eb5e6`: empty workflow-run list.
- No live HTTP test, browser test, full suite or CI result is claimed.
- No capability accepted, no wave closed, no merge/deployment/provider activation, no financial action and no Whetzy repository access occurred.

## 5. Remaining work

1. Add HTTP regression tests proving 401 for missing/invalid session, 403 for valid principal with insufficient authority, 400 for invalid payload, and 404 for absent records on representative Owner and Agent routes.
2. Review remaining ValueError and RuntimeError response text for provider secrets, filesystem paths, raw SQL details, internal identifiers and exception-chain leakage.
3. Add correlation IDs to error responses and structured server-side logs without logging tokens, request bodies, secrets or private evidence.
4. Execute the full Mission Control route suite on a pinned PR #14 checkout.
