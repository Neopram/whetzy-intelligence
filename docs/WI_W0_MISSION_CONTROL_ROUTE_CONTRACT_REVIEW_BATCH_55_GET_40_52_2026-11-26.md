# WI W0 — Mission Control Route Contract Review — Batch 55 (GET 40–52)

**Observed:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Current implementation HEAD:** `5b8907227e884697a60d864754e4d059f3043b33`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`

## 1. Route-pattern reviews

| Matrix row | Method / pattern | Guard and identity | Data/response | UI consumer | Test evidence | Static disposition |
|---:|---|---|---|---|---|---|
| 40 | GET `/api/owner/research/searches` | Owner session required | Read-only list of public-web research searches, limit fixed at 30 | No UI literal | No GET list test; `test_public_research_search_requires_owner_authentication` tests POST `/api/owner/research/search` instead | **GAP / FALSE TEST ASSOCIATION RISK** — POST authentication test does not cover this GET list |
| 41 | GET `/api/owner/research/searches/{search_id}` | Owner session required; ID URL-decoded and passed to PublicWebResearch.get | Single research-search record | No UI literal | No direct GET detail test | **GAP** — matrix has generic trailing-slash prefix; parameterize and test unknown/invalid IDs, provenance and Owner scope |
| 42 | GET `/api/owner/models/evidence/{evidence_id}` | Owner session and verified OWNER principal; ModelEvidenceArchive must be attached; archive scoped to principal actor_id | Integrity-checked archived model probe snapshot; content is not returned as an unbounded base64 payload | No UI literal | `test_owner_model_probe_archives_snapshot_and_exposes_integrity_checked_evidence` tests list and detail digest match, excludes snapshot_content_b64 | **PARTIAL** — positive collection/detail and digest binding tested; invalid ID, cross-owner, missing archive and tamper cases need route coverage |
| 43 | GET `/api/owner/runtime/retention-preview` | Owner session and OWNER principal; Operations retention-preview callable required | Read-only preview; default limit 500; numeric query validation; no mutations | No UI literal | `test_owner_retention_preview_endpoint_is_read_only_and_authenticated` checks unauthenticated no call, read_only, mutations_performed=false, eligible mailbox count | **PARTIAL** — strong read-only boundary; add max-limit/invalid-query and missing-service tests |
| 44 | GET `/api/owner/runtime/service-status` | Owner session and OWNER principal; read-only ProcessManager status required | Status with timeout 10s; no service control command | No UI literal | `test_owner_service_status_endpoint_is_read_only_and_authenticated` checks 401 causes no manager call, Owner call is read_only, commands_issued=false, state STOPPED | **PARTIAL** — direct read-only test; add timeout/type/error sanitization tests |
| 45 | GET `/api/owner/business-studio/channels` | FGT Owner principal; ChannelGovernance service required; limit default 50 | Channel inventory; limit parsed as integer | `ui/app.js:440` | No direct GET channel inventory test | **GAP** — UI consumes route but no positive payload/empty/limit/denial contract test |
| 46 | GET `/api/owner/business-studio/offers` | FGT Owner principal; CommercialCatalog service required; limit default 50 | Offer inventory; limit parsed as integer | `ui/app.js:439` | No direct GET offer inventory test | **GAP** — UI consumes route but no direct response/approval-state test |
| 47 | GET `/api/owner/business-studio/assurance` | FGT Owner principal; MarketplaceDeliverableAssurance service required; limit default 50 | Deliverable assurance inventory | `ui/app.js:370` | Matrix links `test_deliverable_assurance_inventory_is_owner_only_and_submission_fails_closed`, but it only checks unauthenticated GET=401 then POST submission=400; it never asserts a successful GET inventory | **GAP / FALSE TEST ASSOCIATION** — current test name overstates GET inventory coverage |
| 48 | GET `/api/owner/business-studio/jobs` | FGT Owner principal; MarketplaceJobContracts service required; limit default 50 | Job inventory | `ui/app.js:376` | Matrix links `test_marketplace_job_contract_is_zero_budget_and_not_activated`, but it creates/approves a job via POST and does not GET the jobs list | **GAP / FALSE TEST ASSOCIATION** — no successful GET list assertion |
| 49 | GET `/api/owner/finance/recovery` | FGT Owner principal; FinancialRecovery service required | Recovery snapshot: encryption provider readiness, restore state, rollback rehearsal and backup destination | `ui/app.js:834` | `test_financial_recovery_status_exposes_encryption_and_restore_boundaries` asserts provider_ready, live_restore=DISABLED, rollback=NOT_REHEARSED, destination=NOT_CONFIGURED; unauthenticated 401 | **PARTIAL** — direct fail-closed status test; no crash-recovery or backup authenticity proof |
| 50 | GET `/api/owner/finance/recovery/retention-preview` | FGT Owner principal; FinancialRecovery service required | Read-only recovery retention preview | No GET UI literal; UI calls POST restore-preview separately | No direct GET retention-preview test | **GAP** — route exists but is neither UI-consumed nor directly tested |
| 51 | GET `/api/owner/finance/period-close` | FGT Owner principal; AccountingPeriodClose service required | List up to 100 packages plus explicit FGT_APPROVAL_REQUIRED, bank_authenticity=NOT_VERIFIED, statutory_accounting=NOT_CERTIFIED | `ui/app.js:1151` | `test_period_close_packages_are_fgt_only_and_not_auto_approved` checks empty list, approval required and unauthenticated 401 | **PARTIAL** — safe status and Owner gate tested; populated list/limit/missing-service behavior not tested |
| 52 | GET `/api/owner/finance/period-close/{package_id}` | FGT Owner principal; AccountingPeriodClose service required; package ID URL-decoded | Single close package and evidence snapshot; ValueError maps to 404 | No direct GET UI literal; UI fetches list and POST approve | `test_period_close_requires_agent_review_and_fgt_final_lock` creates, reviews, FGT-closes and GETs detail; asserts CLOSED and bank_authenticity=NOT_VERIFIED | **PARTIAL** — positive detail path and explicit non-bank-verified state tested; invalid/foreign ID and service unavailable need tests |

## 2. Route matrix and test-mapping corrections

1. Matrix rows 41, 42 and 52 are parameterized detail routes, not literal trailing-slash endpoints. Record their parameters explicitly.
2. Matrix row 47 associates a test whose GET portion only verifies unauthenticated 401; its successful inventory assertion is absent.
3. Matrix row 48 associates a test that uses POST to create and approve a job; it does not GET the jobs inventory. This is not valid GET response coverage.
4. Matrix row 40 has no GET test. The similarly named public-research authentication test covers a different POST path.
5. The positive GET detail for model evidence and period close exists; the positive GET list for model evidence is also exercised, but its collection route is separately recorded at matrix row 91.
6. Business Studio UI GETs are real consumers, but channels/offers/assurance/jobs are not adequately covered by successful GET HTTP assertions.

## 3. Security and behavior findings

- Research search list/detail require Owner session but do not perform a second explicit FGT actor check in these handlers; confirm the Owner-session contract guarantees that only the constitutional Founder can hold OWNER role.
- Model evidence verifies OWNER role and scopes archive retrieval to the principal actor ID. The archive's service contract must reject unknown/foreign evidence and preserve digest integrity.
- Runtime retention preview and service-status are explicitly read-only. Their test doubles assert no process-control side effect; production adapter implementation and timeouts still need execution evidence.
- Business Studio channels/offers/assurance/jobs require both OWNER role and actor_id=FGT, unlike general Owner projections. Keep this stricter FGT boundary.
- Business Studio list limits are parsed as integers in the handler; maximum bounds must be enforced by each service and tested at the HTTP boundary.
- Financial recovery and period close require FGT Owner, not just an Owner role. Their responses correctly expose NOT_VERIFIED / NOT_CERTIFIED / DISABLED states; do not relabel these as completed financial controls.
- GET recovery retention preview is separate from the UI's POST restore-preview action. The methods and effects must not be conflated.
- Research search detail handler passes decoded IDs to service without local empty/slash validation; the service must enforce safe IDs and the route must map failures consistently.
- Model evidence detail similarly delegates identifier validation to the archive. Add explicit empty, encoded slash and unknown-ID tests.
- Period-close detail delegates identifier validation to the service; test invalid/foreign package IDs and no cross-Owner disclosure.

## 4. Required remediation backlog

| ID | Priority | Required work |
|---|---|---|
| MC-GET-028 | P1 | Add GET research-search list and detail tests; parameterize detail route |
| MC-GET-029 | P1 | Add direct GET tests for channels and offers inventories, FGT-only denial and limit bounds |
| MC-GET-030 | P1 | Correct the false GET test association for assurance; add successful inventory response assertion |
| MC-GET-031 | P1 | Correct the false GET test association for jobs; add successful jobs-list response assertion |
| MC-GET-032 | P1 | Add direct recovery retention-preview GET test and clarify its relation to POST restore-preview |
| MC-GET-033 | P1 | Add validation tests for research-search, model-evidence and period-close dynamic IDs |
| MC-GET-034 | P1 | Add missing-service, malformed-limit, upper-bound and sanitized-error tests for these Owner projections |
| MC-GET-035 | P2 | Verify OWNER role is constitutionally bound to FGT for non-FGT-specific Owner research/model/runtime routes |
| MC-GET-036 | P1 | Recompute route matrix evidence links so only tests that actually issue the GET count as GET coverage |

No source correction is made in this batch; remediation remains proposed pending implementation review.

## 5. W0 task updates

- Task 9 (code-to-requirement): **PARTIAL** — 13 further GET patterns traced to concrete service methods.
- Task 10 (test-to-requirement): **PARTIAL** — two false GET test associations identified; five GET routes have no direct success test.
- Task 11 (gap backlog): **UPDATED** — missing tests, parameterized route templates and identity/limit validation gaps recorded.
- Task 12 (dependencies): **PARTIAL** — PublicWebResearch, ModelEvidenceArchive, ProcessManager, ChannelGovernance, CommercialCatalog, MarketplaceDeliverableAssurance, MarketplaceJobContracts, FinancialRecovery and AccountingPeriodClose dependencies pinned.
- Task 13 (document verification): pending post-commit fetch.

## 6. Safety

Read-only inspection only. No source, tests, UI, config or route matrix was changed. No tests/CI executed. No payment, bank, recovery restore, channel publication, job activation, external provider or Whetzy repository access occurred. No merge/rebase/retarget/force-push/main write.

**Result:** GET rows 40–52 reviewed. Two matrix test associations are false positives, and five GET routes lack direct successful-response coverage. W0 remains IN_PROGRESS / NOT ACCEPTED.
