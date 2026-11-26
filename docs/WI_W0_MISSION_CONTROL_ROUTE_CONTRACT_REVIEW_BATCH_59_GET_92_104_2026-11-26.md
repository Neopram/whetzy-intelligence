# WI W0 — Mission Control Route Contract Review — Batch 59 (GET 92–104)

**Observed:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Current implementation HEAD:** `5b8907227e884697a60d864754e4d059f3043b33`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`

## 1. Route-pattern reviews

| Matrix row | Method / pattern | Guard and identity | Data/response | UI consumer | Test evidence | Static disposition |
|---:|---|---|---|---|---|---|
| 92 | GET `/api/owner/mailbox/outbox` | Owner session and OWNER principal; prepared runtime mailbox required | Owner outbox limited to 100 messages | No UI literal | `test_agent_mailbox_http_send_inbox_outbox_and_owner_oversight` sends as Agent and reads Owner outbox, checks message ID | **PARTIAL** — positive Owner oversight flow; no empty/limit/compartment/at-rest encryption HTTP test |
| 93 | GET `/api/owner/coordination/inbox` | Owner session; CoordinationFabric required | Owner inbox, limit 100 | `ui/app.js:240` | No direct GET inbox test | **GAP** — UI consumer without HTTP response/empty/ACL test |
| 94 | GET `/api/owner/coordination/thread/{correlation_id}` | Owner session; correlation ID URL-decoded and passed to CoordinationFabric.thread | Thread messages, limit 100 | `ui/app.js:233,1659` | `test_owner_can_queue_authenticated_message_to_registered_agent` POSTs message then GETs thread and asserts recipient/body | **PARTIAL** — positive thread read; invalid/foreign correlation, ACL and confidentiality-at-rest tests missing |
| 95 | GET `/api/owner/runtime/supervisor/runs` | Owner session; prepared runtime host and supervisor required | Recent supervisor runs, limit 50; 503 if supervisor absent | No UI literal | No direct test | **GAP** — no HTTP contract for empty runs, missing supervisor, stale runs or Owner denial |
| 96 | GET `/api/owner/governance/decisions/{docket_id}/journal` | Owner session; prepared runtime host and InstitutionalGovernanceEngine required | Append-only decision journal for one docket; 503 if engine absent, 404 unknown docket, 400 invalid docket | `ui/app.js:1549` | No direct GET journal test | **GAP** — route matrix records only a generic prefix; parameterize and add decision-journal ACL/provenance tests |
| 97 | GET `/api/owner/executive/notifications/policy` | Owner session; ExternalNotificationPolicy required | Policy snapshot; 503 if not attached | `ui/app.js:1512` | No direct HTTP test | **GAP** — UI consumes route but no HTTP test for disabled channels, allowlist or no-send state |
| 98 | GET `/api/owner/executive/briefing` | Owner session; ExecutiveBriefing service required; optional date query | Briefing plus available boolean; 503 absent service, 400 invalid date | `ui/app.js:1512` | No direct HTTP test | **GAP** — no route-level deterministic/immutable/date/fallback/provenance assertion |
| 99 | GET `/api/owner/executive/alerts` | Owner session; ExecutiveAlertQueue required; optional status/severity/limit | Alert list + summary; external_delivery=DISABLED | `ui/app.js:1511` | No direct HTTP test; service-level executive-alert tests exist | **GAP** — UI consumes route but no HTTP auth/filter/disabled-delivery contract test |
| 100 | GET `/api/owner/executive/telemetry` | Owner session; ExecutiveTelemetry required | Owner telemetry snapshot; 503 absent service | `ui/app.js:1511` | No direct HTTP test; service-level telemetry tests exist | **GAP** — no HTTP freshness/source-unavailable/error contract |
| 101 | GET `/api/owner/jarvis/authority` | Owner session; ExecutiveAuthority required | Owner authority snapshot; 503 absent service | `ui/app.js:1511` | No direct HTTP test; service-level authority tests exist | **GAP** — no HTTP response/permission boundary test |
| 102 | GET `/api/executive/summary` | Durable Owner session via route-specific check; not normalized through common OWNER_PRE_GUARD | Counts for missions/tasks/runs/review; coordination, Whetzy integration, history integrity and runtime state | `ui/app.js:239` | `test_executive_summary_requires_and_accepts_durable_owner_session` checks 401/200, owner_id, Whetzy not_connected, autonomy=1, no verified connectivity/business metrics; revoked-session test denies | **PARTIAL** — direct session and truthful Whetzy projection; route-specific auth should be reconciled with common Owner guard |
| 103 | GET `/api/runtime/resources` | Common Owner pre-guard; verified OWNER principal | CPU/memory/disk resource snapshot; sensitive paths hidden; CPU utilization may be null | `ui/app.js:1760` | `test_runtime_resource_endpoint_is_read_only_and_path_safe` checks CPU/memory/disk, sensitive_paths_exposed=false and utilization null | **PARTIAL** — direct read-only/path-safety test; platform-specific errors and memory/disk units need schema tests |
| 104 | GET `/api/runtime/status` | Common Owner pre-guard; verified OWNER principal | Kernel AVAILABLE_IN_CODE, executor NOT_ATTACHED_TO_MISSION_CONTROL, live_model_adapters=0, execution_enabled=false | `ui/app.js:1760` | `test_runtime_status_is_explicitly_inactive_without_host_adapter` checks exact inactive state and empty runtime runs | **PARTIAL** — direct truthful inactive-state test; does not prove a running executor |

## 2. Route matrix and path corrections

1. Row 94 must be parameterized as `/api/owner/coordination/thread/{correlation_id}`, not a bare trailing-slash endpoint.
2. Row 96 is not a generic decisions prefix. The successful GET requires a docket identifier and the ` /journal` suffix: `/api/owner/governance/decisions/{docket_id}/journal`.
3. Row 96's UI consumer calls the complete journal path; the matrix's current generic prefix loses the required suffix and parameter.
4. Row 102 uses a route-specific durable Owner session check rather than the common normalized OWNER_PRE_GUARD. It has a direct test, but its security contract should be aligned/documented.
5. The Owner mailbox outbox GET has a test but no UI consumer. The agent inbox has a UI consumer but its HTTP test only validates the recipient flow; neither route closes encryption-at-rest.
6. Rows 97–101 are all UI-consumed but have no direct Mission Control HTTP tests. Service-level tests are not route-level evidence.

## 3. Security, runtime and confidentiality findings

- Owner mailbox outbox and coordination inbox/thread expose confidential message content. Prior Cycle 4.1 audit identified CoordinationFabric subject/body/evidence_json stored plaintext in SQLite and no production encryption provider configured in RuntimeHost factory. These routes must remain restricted and the confidentiality blocker must be closed before sensitive coordination is considered production-safe.
- Coordination thread route decodes correlation ID but does not validate it locally; service must enforce exact ID shape, participant/Owner scope and not-found behavior.
- Runtime supervisor runs is a read-only projection of an attached supervisor. A missing supervisor returns 503; no test proves service attachment or persistence across restart.
- Governance journal GET must be scoped to a verified Owner decision and exact docket ID; no direct route test proves the journal cannot disclose another docket.
- External notification policy route is a snapshot, not a send capability. The absence of a send path and disabled allowlist must remain explicit.
- Executive briefing, alerts, telemetry and authority are UI-backed but have no route-level tests. Missing services should surface unavailable states without fabricated data.
- Executive alerts has separate POST acknowledge/assign actions. GET response correctness does not validate those mutation endpoints.
- Executive summary reads database counts and ledger integrity. It must not be interpreted as runtime execution, external connectivity or Whetzy business activity.
- Runtime resources/status accurately show local resources and an inactive executor. Resource telemetry is not a live production observability stack.

## 4. Required remediation backlog

| ID | Priority | Required work |
|---|---|---|
| MC-GET-060 | P1 | Parameterize coordination thread route and add invalid/foreign correlation ID tests |
| MC-GET-061 | P1 | Parameterize governance journal route with docket_id and /journal suffix; add Owner/docket ACL tests |
| MC-GET-062 | P1 | Add direct HTTP tests for notification policy, briefing, alerts, telemetry and JARVIS authority |
| MC-GET-063 | P1 | Verify disabled notification channels/allowlists and no outbound send side effect through the HTTP boundary |
| MC-GET-064 | P1 | Close CoordinationFabric at-rest encryption/provider wiring before exposing confidential inbox/thread/outbox in production |
| MC-GET-065 | P1 | Add direct Owner inbox and supervisor-runs tests including missing-service 503 |
| MC-GET-066 | P2 | Normalize/document /api/executive/summary durable Owner session contract with common Owner pre-guard |
| MC-GET-067 | P2 | Add resource units/platform fallback and runtime-status schema/version assertions |

No source correction is made in this batch; remediation remains proposed pending implementation review.

## 5. W0 task updates

- Task 9 (code-to-requirement): **PARTIAL** — 13 further GET patterns traced to Owner services and runtime/exec projections.
- Task 10 (test-to-requirement): **PARTIAL** — 6 executive/coordination routes lack direct HTTP tests; two parameterized paths need correction.
- Task 11 (gap backlog): **UPDATED** — confidentiality, journal scope, notification and executive route tests recorded.
- Task 12 (dependencies): **PARTIAL** — CoordinationFabric, RuntimeSupervisor, InstitutionalGovernanceEngine, ExternalNotificationPolicy, ExecutiveBriefing, ExecutiveAlertQueue, ExecutiveTelemetry and ExecutiveAuthority dependencies pinned.
- Task 13 (document verification): pending post-commit fetch.

## 6. Safety

Read-only inspection only. No source, tests, UI, config or route matrix was changed. No tests/CI executed. No external notifications, financial actions, agent activation, live runtime executor or Whetzy repository access occurred. No merge/rebase/retarget/force-push/main write.

**Result:** GET rows 92–104 reviewed. Executive routes are UI-backed but untested at HTTP boundary; coordination confidentiality remains a cross-cycle blocker. W0 remains IN_PROGRESS / NOT ACCEPTED.
