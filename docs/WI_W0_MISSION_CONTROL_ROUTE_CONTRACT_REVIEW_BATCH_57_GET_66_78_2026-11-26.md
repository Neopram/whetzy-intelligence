# WI W0 — Mission Control Route Contract Review — Batch 57 (GET 66–78)

**Observed:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Current implementation HEAD:** `5b8907227e884697a60d864754e4d059f3043b33`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`

## 1. Route-pattern reviews

| Matrix row | Method / pattern | Guard and identity | Data/response | UI consumer | Test evidence | Static disposition |
|---:|---|---|---|---|---|---|
| 66 | GET `/api/owner/token-readiness/reviews` | FGT Owner; TokenReadinessReviews required; limit default 100 and optional artifact_id | Review inventory, with external legal clearance explicitly NOT_PROVIDED | `ui/app.js:984` | `test_token_readiness_review_http_requires_qualified_agent_and_is_not_clearance` performs qualified Agent review then GETs Owner inventory and asserts review ID and NOT_PROVIDED | **PARTIAL** — route and review provenance exercised; empty/limit/cross-proposal cases remain |
| 67 | GET `/api/owner/aqil/risk-governance` | FGT Owner; AQIL risk-governance service required; limit default 100 | Risk-governance snapshot and research-only controls | No UI literal | No direct Mission Control HTTP test | **GAP** — no route-level auth/response/no-live-execution test |
| 68 | GET `/api/owner/aqil/paper-portfolios` | FGT Owner; AQIL paper-portfolio service required; limit default 100 | Paper portfolio positions/fills/valuation snapshot | No UI literal | No direct HTTP test; service-level paper portfolio tests exist | **GAP** — no route-level FGT gate, paper-only response or limit test |
| 69 | GET `/api/owner/aqil/research-runs` | FGT Owner; AQIL research pipeline required; limit default 100 | Research run snapshots and status | No UI literal | No direct HTTP test; service-level research pipeline tests exist | **GAP** — no route-level auth, freshness, holdout or fail-closed response test |
| 70 | GET `/api/owner/aqil/experiments` | FGT Owner; AQIL experiment registry required; limit default 100 | Registered experiments and immutable preregistration status | No UI literal | No direct HTTP test; service-level experiment registry tests exist | **GAP** — no route-level test for preregistration, approval or non-execution status |
| 71 | GET `/api/owner/aqil/market-data/catalog` | FGT Owner; AQIL market-data catalog required; limit default 100 | Provider/data catalog and readiness state | No UI literal | No direct HTTP test; service-level market-data tests exist | **GAP** — no route-level provider-disabled, data-license, freshness or secret-redaction assertion |
| 72 | GET `/api/owner/wealth/boundary` | FGT Owner; FounderWealthBoundary service required | Personal/institutional compartment boundary snapshot | No UI literal | No direct HTTP test; service-level boundary tests exist | **GAP** — no route-level compartment ACL or no-connected-source assertion |
| 73 | GET `/api/owner/wealth/snapshots` | FGT Owner; FounderPortfolioSnapshots service required; limit default 100 | Owner-only snapshot metadata inventory | No UI literal | No direct HTTP test; snapshot service tests exist | **GAP** — no route-level authorization, metadata redaction, pagination or missing-service test |
| 74 | GET `/api/owner/wealth/reconciliations` | FGT Owner; FounderPortfolioReconciliation service required; limit default 100 | Personal portfolio reconciliation inventory | No UI literal | No direct HTTP test; reconciliation service tests exist | **GAP** — no route-level data isolation, provenance or unverified-source assertion |
| 75 | GET `/api/owner/token-readiness/overview` | FGT Owner; TokenReadinessOverview required | Token readiness status, blockers and disabled launch controls | `ui/app.js:973` | No direct HTTP GET test | **GAP** — UI consumes route but no HTTP contract test for blocker completeness/kill switches |
| 76 | GET `/api/owner/token-readiness/disclosures` | FGT Owner; TokenDisclosures required; limit default 100 | Disclosure drafts, publication/launch controls and evidence state | `ui/app.js:990` | No direct HTTP GET test; service-level disclosure tests exist | **GAP** — UI consumes route but no route-level redaction, non-publication or completeness test |
| 77 | GET `/api/owner/token-readiness/contract-specs` | FGT Owner; TokenContractSpecs required; limit default 50 and optional proposal_id | Contract specifications plus signing/deployment state | `ui/app.js:986` | `test_token_contract_spec_http_is_fgt_only_and_not_deployed` POSTs a spec then GETs filtered inventory; asserts NOT_COMPILED, DISABLED and signing disabled | **PARTIAL** — positive filtered GET and no-deployment state tested; empty/limit/foreign-proposal tests remain |
| 78 | GET `/api/owner/token-readiness/tokenomics-scenarios` | FGT Owner; TokenomicsScenarioEngine required; limit default 50 and optional proposal_id | Decimal tokenomics scenarios; SIMULATION_ONLY_NOT_AWARD, issuance DISABLED, no financial entitlements | `ui/app.js:988` | `test_tokenomics_scenario_http_is_fgt_only_and_decimal` POSTs scenario then GETs filtered inventory; asserts simulation-only and no entitlements | **PARTIAL** — positive filtered GET and no-entitlement state tested; empty/limit/foreign-proposal cases remain |

## 2. Security and integration findings

1. **All 13 routes require FGT Owner identity.** Each handler checks OWNER role and actor_id=FGT; a generic Owner role is insufficient.
2. **AQIL is API-only in the current UI.** The five AQIL endpoints have no UI consumer and no Mission Control HTTP test. Service-level tests do not validate the HTTP authorization, error mapping, data minimization or route response.
3. **AQIL routes must remain paper/research only.** Paper portfolios and research runs are not exchange/broker executions; the market-data catalog does not prove a licensed/live feed. No signing, custody or live order is implied.
4. **Founder Wealth routes are API-only.** Boundary, snapshots and reconciliations have no current UI consumer and no direct HTTP test. They must preserve the separate personal compartment and FGT-only access; no bank, brokerage or market feed is connected.
5. **Token readiness UI consumes overview/disclosures/specs/scenarios/reviews.** Only reviews, contract specs and tokenomics scenarios have direct HTTP tests in this route set. Overview and disclosures are UI-backed but lack direct route assertions.
6. **Token contract specifications remain undeployed.** The direct test asserts NOT_COMPILED, signing disabled and deployment disabled; no chain, signer or wallet is attached.
7. **Tokenomics remain simulation-only.** The direct test asserts no financial entitlements; a GET list must never be treated as token balances or investor rights.
8. **Token legal review remains internal completeness only.** The review route test asserts external legal clearance NOT_PROVIDED; no internal reviewer grants regulatory clearance.
9. **All list limits are parsed by the handler and bounded by services.** Test zero, negative, oversized and duplicate query parameters at the HTTP layer; numeric parsing alone is not sufficient.

## 3. Required remediation backlog

| ID | Priority | Required work |
|---|---|---|
| MC-GET-045 | P1 | Add direct HTTP auth/response tests for all five AQIL GET routes |
| MC-GET-046 | P1 | Add direct HTTP compartment/isolation tests for Founder Wealth boundary, snapshots and reconciliations |
| MC-GET-047 | P1 | Add Token Readiness overview and disclosure GET tests for kill switches, evidence completeness and non-publication |
| MC-GET-048 | P1 | Add AQIL market-data license/freshness/disabled-provider response assertions |
| MC-GET-049 | P1 | Add paper-market/portfolio route assertions proving no exchange, broker, wallet or signing adapter |
| MC-GET-050 | P2 | Add bounded pagination and proposal/portfolio isolation tests for token readiness GET lists |
| MC-GET-051 | P1 | Preserve internal-completeness-only legal review and no-entitlement/no-deployment states in API contracts |

No source correction is made in this batch; remediation remains proposed pending implementation review.

## 4. W0 task updates

- Task 9 (code-to-requirement): **PARTIAL** — 13 further GET patterns traced to AQIL, Founder Wealth and Token Readiness service calls.
- Task 10 (test-to-requirement): **PARTIAL** — only 3 of 13 routes have direct HTTP GET assertions; 10 route-level gaps recorded.
- Task 11 (gap backlog): **UPDATED** — AQIL/wealth HTTP boundaries and token readiness route coverage gaps recorded.
- Task 12 (dependencies): **PARTIAL** — AQIL risk/portfolio/research/experiment/market-data, Founder Wealth boundary/snapshots/reconciliation and Token Readiness review/overview/disclosure/spec/scenario dependencies pinned.
- Task 13 (document verification): pending post-commit fetch.

## 5. Safety

Read-only inspection only. No source, tests, UI, config or route matrix was changed. No tests/CI executed. No exchange, broker, wallet, chain, signer, token issuance, personal bank/brokerage or Whetzy repository access occurred. No merge/rebase/retarget/force-push/main write.

**Result:** GET rows 66–78 reviewed. Ten routes lack direct HTTP GET tests; the remaining three have positive filtered/list assertions but need edge coverage. W0 remains IN_PROGRESS / NOT ACCEPTED.
