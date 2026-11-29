# WI W0 — Mission Control Route Contract Review — Batch 52 (GET 1–13)

**Observed:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Current implementation HEAD:** `5b8907227e884697a60d864754e4d059f3043b33`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`  
**Route matrix blob:** `c0202e56482aa841475cb9d8e88c3466902db8bf`

## 1. Snapshot revalidation

The existing 198-route matrix header pins an earlier implementation head `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`. Its three relevant file blobs (Mission Control source, HTTP tests and UI) match the exact current #14 branch blobs listed above. Therefore the source-level route line candidates in the matrix remain content-identical for this pass, but the header SHA is historical and should be updated only by an explicit snapshot addendum, not silently rewritten.

## 2. First 13 route-pattern reviews

| # | Method / pattern | Guard and identity | Data/response | UI consumer | Test evidence | Static disposition |
|---:|---|---|---|---|---|---|
| 1 | GET `/api/health` | Loopback Host only; intentionally public-local | `inspect_history(EventLedger)`; returns service/status, Owner mutation policy, chain validity/count, runtime not started, external connectors disabled. No event payload. | `ui/app.js:1743,1760` | `test_health_reports_controlled_local_runtime_state`; `test_non_loopback_host_header_is_rejected` | **PARTIAL** — public projection is minimal in source and direct test checks key fields; no response schema/version contract or execution evidence |
| 2 | GET `/api/whetzy/` | Namespace prefix is inside common Owner pre-guard | Not a concrete successful endpoint: the prefix handler falls through to 404 for this exact path | No direct UI consumer | No direct test for bare prefix | **CLASSIFICATION ERROR IN MATRIX** — record as guard namespace/catch-all, not a concrete route unless an explicit endpoint is added |
| 3 | GET `/api/whetzy/integration-status` | Common Owner pre-guard; non-Owner receives 403 | Read-only `whetzy_integration_status(runtime_host, ledger)`; reports not-connected/authority/connectivity state | No UI literal; no UI consumer | `test_whetzy_integration_status_http_endpoint_is_read_only_and_truthful`; `test_whetzy_integration_status_http_route_does_not_require_stewardship_store`; shared auth matrix | **PARTIAL** — strong negative/truthful-state assertions declared; no test execution |
| 4 | GET `/api/whetzy/summary` | Common Owner pre-guard | Read-only `WhetzyStewardship.summary()` | `ui/app.js:1760` | `test_whetzy_stewardship_endpoints_are_read_only_and_empty_by_default`; shared auth matrix | **PARTIAL** — empty default and Owner gate declared; non-empty projection/schema not deeply tested |
| 5 | GET `/api/whetzy/proposals` | Common Owner pre-guard | Read-only `WhetzyStewardship.list(limit=100)`; bounded result | `ui/app.js:1760` | `test_whetzy_stewardship_endpoints_are_read_only_and_empty_by_default`; shared auth matrix | **PARTIAL** — empty default and Owner gate declared; pagination/limit and non-empty row contract need review |
| 6 | GET `/api/institution/roadmap` | Common Owner pre-guard | Reads `config/ten_leap_status.json`; safe fallback `leaps=[]`, `production_ready=false` on read/JSON failure | `ui/app.js:1725` | Shared auth matrix only | **GAP** — no direct response-schema, stale-state or fallback test found in reviewed HTTP methods |
| 7 | GET `/api/institution/departments` | Common Owner pre-guard | Read-only `OperationsStore.department_inventory()` | `ui/app.js:1732` | `test_operations_and_research_read_only_endpoints` checks total ≥15; shared auth matrix | **PARTIAL** — only lower-bound count; no exact roster, nested AQIL, duplicate or version contract at route level |
| 8 | GET `/api/operations/plans` | Common Owner pre-guard | Read-only `OperationsStore.list_plans()` | `ui/app.js:1732` | `test_operations_and_research_read_only_endpoints` expects empty list; shared auth matrix | **PARTIAL** — empty-state tested; populated projection, filtering and schema not established |
| 9 | GET `/api/ventures` | Common Owner pre-guard | Read-only `OperationsStore.list_opportunities()` | `ui/app.js:1732` | `test_operations_and_research_read_only_endpoints` expects empty list; shared auth matrix | **PARTIAL** — empty-state tested; stage/owner/evidence projection not established |
| 10 | GET `/api/research/summary` | Common Owner pre-guard | Read-only `ResearchIntelligence.summary()` | `ui/app.js:1732` | `test_operations_and_research_read_only_endpoints` expects web fetcher NOT_CONFIGURED and automatic ingestion false; shared auth matrix | **PARTIAL** — fail-closed status asserted; provenance/freshness and non-empty result schema need tests |
| 11 | GET `/api/research/providers/status` | Common Owner pre-guard | Read-only provider-readiness projection from `config/research_provider_catalog.json` | `ui/app.js:1685` | Shared auth matrix only | **GAP** — no direct payload, secret-redaction, stale terms or disabled-provider assertion in reviewed HTTP tests |
| 12 | GET `/api/providers/status` | Common Owner pre-guard | Read-only model-provider readiness from `config/model_catalog.json` | `ui/app.js:1685` | Shared auth matrix only | **GAP** — no direct route-level payload/terms/quota/secret-redaction test found |
| 13 | GET `/api/academy/competency-audit` | Common Owner pre-guard | Read-only audit over agents, skill taxonomy and departments configuration | `ui/app.js:1685` | Shared auth matrix only | **GAP** — no direct route-level roster/competency result or malformed-config test found |

## 3. Shared guard and route-count findings

- `do_GET` checks the Host header before dispatch.
- The common Owner pre-guard includes the Whetzy, institution, operations and research prefixes plus an exact set containing provider status and Academy competency audit.
- For protected reads, source returns 401 on absent/invalid Owner session and 403 for a verified non-Owner principal. The shared test declares 24-path 401/403/200 assertions; it has not been run.
- `GET /api/health` is the deliberate public-local exception and returns a limited diagnostic projection.
- The matrix's row #2 `/api/whetzy/` is a prefix guard/catch-all, not a successful endpoint. The 198 count must be described as **method/path patterns** until all prefix rows are reconciled against actual successful dispatch branches.
- GET requests do not carry a request body. For these 13 rows, the response schema is implicit JSON and not versioned/validated with a typed schema.
- The reviewed branches are read-only and do not append business mutations to EventLedger; health reads ledger integrity.

## 4. Security and behavior findings

1. **Owner-only is the sole common role boundary for these protected reads.** There is no per-agent scope for these 12 patterns; Owner session validation is the authorization control.
2. **Host check has an IPv6 parsing mismatch.** `_host_allowed()` splits the Host header on `:` before comparing against `[::1]`; a bracketed IPv6 loopback Host becomes `[` and is rejected. This appears to be a compatibility false-negative, not an authorization bypass. The implementation or allowlist should be corrected and tested for `[::1]`, `[::1]:port`, IPv4 loopback and localhost.
3. **Roadmap fallback is safe but under-tested.** A malformed/missing roadmap silently yields a minimal non-production state; test both normal and fallback response.
4. **Provider readiness routes need direct contract tests.** Shared 401/403/200 checks do not prove disabled providers, secret redaction, terms freshness, quota or safe unknown states.
5. **The integration-status route correctly avoids dependence on the stewardship store.** Its test explicitly confirms no fabricated Whetzy metrics/agents and no connectivity claim.
6. **The UI does not consume `/api/whetzy/integration-status`.** The API is a tested diagnostic route without a current UI literal; keep it documented as API-only or add an explicit UI consumer only if required.
7. **UI literal matches are not request/response proof.** UI consumer paths were verified in `ui/app.js`; runtime execution and error/fallback behavior remain unverified.

## 5. Required remediation backlog

| ID | Priority | Required work |
|---|---|---|
| MC-GET-001 | P1 | Reclassify `/api/whetzy/` as a prefix guard, not a successful route; re-check the 198 denominator for all prefix patterns |
| MC-GET-002 | P1 | Correct/test IPv6 loopback Host parsing without broadening the allowed network surface |
| MC-GET-003 | P1 | Add direct schema/fallback tests for `/api/institution/roadmap` |
| MC-GET-004 | P1 | Add response/secret-redaction/disabled-state tests for both provider readiness endpoints |
| MC-GET-005 | P1 | Add direct competency-audit output tests, including malformed/missing configuration |
| MC-GET-006 | P2 | Define stable response schemas and error contracts for all 13 patterns |
| MC-GET-007 | P2 | Add populated projection tests for Whetzy proposals, department inventory, plans and ventures |
| MC-GET-008 | P2 | Add UI fetch/error/loading contract tests; document integration-status as API-only |
| MC-GET-009 | P1 | Execute the 13-route auth/response tests on exact SHA after a pinned clean environment is available |

No code correction is made in this batch; all items remain proposals for a separately reviewed implementation package.

## 6. W0 task updates

- Task 9 (code-to-requirement): **PARTIAL** — first 13 route patterns traced to handler branches and service calls.
- Task 10 (test-to-requirement): **PARTIAL** — direct vs shared-auth-only test evidence separated.
- Task 11 (gap backlog): **UPDATED** — one route classification error, one Host IPv6 compatibility issue and five direct-contract gaps recorded.
- Task 12 (dependencies): **PARTIAL** — operations/research/config dependencies identified; service internals remain to inspect.
- Task 13 (document verification): pending post-commit fetch.

## 7. Safety

Read-only inspection only. No source, tests, UI, config, route matrix or policy was changed. No tests/CI executed. No Whetzy repository access, external connector, provider, financial action or paid resource. No merge/rebase/retarget/force-push/main write.

**Result:** first 13 Mission Control GET patterns reviewed. The route matrix is a useful trace baseline, not a verified 198-endpoint contract. W0 remains IN_PROGRESS / NOT ACCEPTED.
