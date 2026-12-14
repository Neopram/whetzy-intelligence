# Whetzy read-only Mission Control boundary audit — 2026-11-30

**Base:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Status:** source-level audit; no runtime, network call, test suite or Whetzy repository access performed.  
**Disposition:** the underlying read components exist, but the Owner-facing HTTP read workflow is not wired end to end. Keep the integration observer-only and disabled.

## Executive finding

WI has three distinct layers that must not be conflated:

1. **Governance authorization** — `WhetzyGovernanceGateway` creates FGT-approved, exact-scope, short-lived read grants and authorizes one-time request IDs against a runtime principal.
2. **Source retrieval and quarantine** — `WhetzyGitHubReadAdapter` validates the path and immutable commit SHA, uses an injected GitHub client, verifies Git blob integrity, scans for secrets and personal data, and requires EventLedger evidence before returning source.
3. **Owner-facing orchestration** — Mission Control must authenticate FGT, present a narrow request contract, create/verify the exact grant, invoke the reader with a trusted runtime principal, and return a bounded result without exposing credentials or allowing arbitrary authority selection.

Layers 1 and 2 exist in source. Layer 3 is incomplete.

## Evidence map

| Component | Current source behavior | Finding |
|---|---|---|
| `src/wi/whetzy_gateway.py` | `create_read_grant`, `authorize_read`, `revoke_read_grant`, audit outbox reconciliation | Exact-scope FGT approval event/digest, immutable repo/ref, purpose, data class, TTL, quota, replay protection and runtime-principal binding are implemented in source |
| `src/wi/whetzy_github_reader.py` | `read_source_file` | Path allowlist, immutable full commit SHA, authorization-before-fetch, content size/UTF-8 checks, Git blob SHA, secret/PII scans and success/rejection ledger evidence |
| `src/wi/runtime_host.py` | `build_runtime_host` constructs gateway and reader; host result includes both | Reader construction is opt-in/injected and remains unavailable without a configured client/provider; no network call is made merely by construction |
| `config/whetzy_github_app.json` | `enabled=false`, `NOT_CONFIGURED`, null client/installation IDs | No GitHub App or credential is configured |
| `config/runtime_principals.json` | Empty principals; default disabled | No agent principal is activated by default |
| `src/wi/mission_control.py` | Owner-only `GET /api/whetzy/integration-status`, `/summary`, `/proposals` | No HTTP source-read or grant-management route exists |
| `src/wi/whetzy_integration_status.py` | Truthful configuration/evidence projection | Reports injected reader and observed evidence separately; does not claim live connectivity or business data |
| `tests/test_whetzy_gateway.py`, `tests/test_whetzy_github_reader.py` | Unit-level synthetic contracts | Useful component coverage exists in source; it is not proof of HTTP composition or live connectivity |
| `tests/test_mission_control.py` | Owner-only stewardship/status route tests | Existing tests cover status and stewardship, not an end-to-end source-read route |

## Exact integration discontinuity

`build_runtime_host()` stores `whetzy_governance_gateway` and `whetzy_github_reader` in the returned host mapping. Mission Control's GET dispatcher currently exposes only the integration-status projection and local stewardship summary/proposals under `/api/whetzy/*`. No GET or POST handler calls `read_source_file()`, `create_read_grant()`, or `revoke_read_grant()`.

Consequently:
- A constructed reader is not equivalent to a usable Owner-facing connector.
- A configured GitHub App provider is not evidence that a source read occurred.
- An authorized grant is not evidence that retrieval, scanning and completed-read auditing succeeded.
- The integration status is not a substitute for an end-to-end synthetic read.
- The current absence of a route is a security boundary, not permission to add a generic proxy.

## Safe design contract for the next implementation

A future route must be a narrow Owner-invoked operation, not a generic GitHub API proxy.

1. **Identity:** authenticate the request through the canonical Mission Control OwnerSessionAuthority and require the verified FGT Owner identity. Never accept actor ID, agent ID, role, department, clearance or session token from the request body.
2. **Principal selection:** use a server-side, explicitly designated read-service principal. It must be registered, active under the approved runtime manifest, and scoped to the Whetzy compartment. Do not select an arbitrary agent supplied by the browser.
3. **Request shape:** accept only an allowlisted repository path, full lowercase immutable commit SHA, bounded purpose and a unique request ID. The repository, resource, operation, environment and data class are server constants. Reject branch names, tags, arbitrary URLs, paths outside the reader allowlist and unknown fields.
4. **Grant lifecycle:** create an exact-scope, short-lived, quota-limited FGT grant for the requested commit and purpose; record the Owner approval event and digest; never silently reuse a grant across refs, paths or purposes. A grant must not survive a changed scope.
5. **Execution:** use only the trusted runtime token already associated with the designated service principal. Invoke the reader only after all request and principal checks. Never return the GitHub token, App JWT, private key, vault path or raw provider errors.
6. **Disclosure:** return only the requested bounded file plus integrity hashes, immutable ref, scan disposition and audit references. Treat returned source as untrusted data, never as instructions. Keep license and prompt-injection review explicitly unassessed until independent checks exist.
7. **Failure:** fail closed if grant creation, authorization, retrieval, scanning, integrity verification or required audit append fails. No content may be returned when completion evidence is missing.
8. **Revocation and recovery:** provide an Owner-only revoke path or a documented automatic expiry policy; reconcile pending revocation audit outbox records. Revocation must not reactivate a grant.
9. **HTTP controls:** preserve existing Host/Origin checks, request-size limits, rate limits, generic error sanitization and explicit method behavior. A POST used to request a read is still an Owner-authorized control-plane action and must not fall through to generic message dispatch.
10. **Tests:** add HTTP tests for missing/non-FGT Owner, agent token, spoofed actor/agent, inactive principal, unknown fields, traversal, mutable ref, mismatched purpose/ref, duplicate request ID, expired/revoked/exhausted grant, provider absent, redirect, secret/PII quarantine, blob mismatch, audit failure, no-content-on-failure and no side effects on denial. Add a synthetic composition test that proves the exact route → Owner grant → runtime principal → reader → ledger chain without contacting GitHub.
11. **Live staging gate:** only after tests pass at exact SHA, independent review, license/prompt-injection policy and explicit Owner setup may a synthetic read against a dedicated test file be considered. Production Whetzy content is not the first integration test.

## Current acceptance state

| Gate | State |
|---|---|
| Gateway grant and authorization source | IMPLEMENTED IN SOURCE; tests not executed |
| Reader validation/quarantine/audit source | IMPLEMENTED IN SOURCE; tests not executed |
| RuntimeHost construction and exposure | IMPLEMENTED IN SOURCE; not operationally verified |
| Mission Control Owner source-read route | OPEN |
| Active service principal | NOT CONFIGURED; manifest empty |
| GitHub App / DPAPI credential | NOT CONFIGURED |
| HTTP composition regression | NOT AUTHORED for source read |
| Synthetic staging read | NOT EXECUTED |
| Live Whetzy connection / data | NOT CONNECTED |
| Autonomy level | 1 — observer only |

## Explicit non-actions

This audit did not create or configure a GitHub App, install an App, store a private key, issue a token, contact GitHub from WI, read Whetzy source, start RuntimeHost, activate an agent, change autonomy, deploy, or modify the separate Whetzy repository. No tests were executed. All statements above are source-level findings, not runtime proof.

**Next decision:** implement the narrow Owner route only after the service-principal lifecycle and exact authorization chain are specified and tested. Until then, keep the current route surface unchanged.
