# Whetzy Mission Control POST namespace isolation — 2026-11-30

**Status:** source guard and regression authored on a review branch; tests NOT EXECUTED.  
**Scope:** WI Mission Control only. No Whetzy repository access or connector activation.

## Finding

Mission Control's `do_POST()` had an explicit early 405 guard for `/api/knowledge` and nested paths, preventing those requests from reaching the generic coordination-message fallback. The equivalent guard was absent for the Whetzy observability namespace.

After explicit route handlers, the POST controller has a generic fallback that reads `recipient_id`, `subject` and `body` and calls `CoordinationFabric.send()`. Therefore, an unknown `POST /api/whetzy/...` carrying a valid message-shaped body could be interpreted as a coordination message instead of being rejected as an unsupported Whetzy operation.

This is a source-level routing vulnerability. No evidence of exploitation or persisted side effects was found; no runtime request was sent during this audit.

## Remediation

The early POST dispatcher now rejects both the exact `/api/whetzy` namespace and every nested `/api/whetzy/*` path with HTTP 405. In addition, the generic coordination-message fallback is now reachable only through the exact `/api/owner/coordination/messages` route; every other unmatched POST returns 404.

The existing KnowledgeStore guard remains intact. No Whetzy POST route is currently authorized; any future Owner-invoked read operation must be introduced as a separately specified exact route and must not remove the namespace default-deny behavior.

## Regression contract

`test_whetzy_http_namespace_rejects_posts_before_generic_message_dispatch` submits a message-shaped payload to:
- `POST /api/whetzy`
- `POST /api/whetzy/summary`
- `POST /api/whetzy/not-a-route`

The Whetzy requests must return 405 and an unrelated unsupported route must return 404. The test snapshots EventLedger and coordination-message row counts before and after all requests and requires exact equality, proving that rejected requests do not create a generic message or ledger event.

## Verification state

- Source and regression changes are authored.
- GitHub compare confirms exactly five intended files; patch inspection confirms the early 405 guard precedes generic dispatch and the regression asserts unchanged EventLedger/message counts.
- Tests are NOT EXECUTED; no CI PASS is claimed.
- No local Mission Control server was started.
- No Whetzy source, credentials, App, installation token or external endpoint was accessed.
- No runtime, worker, agent, provider, wallet, finance, deployment or autonomy level was changed.

## Follow-up

Retain the Whetzy namespace guard and exact generic-message route allowlist as default-deny invariants when future Mission Control routes are designed. The future route must be explicitly allowlisted before this guard and must have its own exact payload, FGT identity, service-principal, grant, quota, audit and failure contracts.
