# WI W0 — Mission Control Route Contract Review — Batch 56 (GET 53–65)

**Observed:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Current implementation HEAD:** `5b8907227e884697a60d864754e4d059f3043b33`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`

## 1. Route-pattern reviews

| Matrix row | Method / pattern | Guard and identity | Data/response | UI consumer | Test evidence | Static disposition |
|---:|---|---|---|---|---|---|
| 53 | GET `/api/owner/finance/tax-obligations` | FGT Owner principal; TaxObligations service required; limit default 100 | Obligations plus tax_determination=UNASSESSED, filing=DISABLED, payments=DISABLED | `ui/app.js:873` | `test_tax_obligations_inventory_is_fgt_only_and_unassessed` checks empty list, UNASSESSED, filing disabled and unauthenticated 401 | **PARTIAL** — explicit non-advice/non-filing contract tested; populated, malformed-limit and missing-service cases remain |
| 54 | GET `/api/owner/finance/treasury-compartments` | FGT Owner principal; TreasuryCompartment registry required; limit default 100 | Compartment list plus cash_movement/custody/withdrawals all DISABLED | `ui/app.js:913` | `test_treasury_compartment_inventory_is_fgt_only_and_non_executable` checks empty list and all three disabled states; unauthenticated 401 | **PARTIAL** — non-execution contract tested; populated compartment/limits/service errors need tests |
| 55 | GET `/api/owner/finance/operations` | FGT Owner principal; FinancialOperationsWorkspace required; limit default 100 | Read-only financial snapshot; entity WI_OPERATING_ONLY, actual cash NOT_VERIFIED, tax/VAT UNASSESSED, cash movement DISABLED | `ui/app.js:1121` | `test_financial_operations_overview_is_fgt_only_read_only_and_truthful` asserts all these states and 401 | **PARTIAL** — truthful status tested; data-source freshness and non-empty aggregation remain |
| 56 | GET `/api/owner/finance/documents` | FGT Owner principal; AccountingDocumentRegistry required | Up to 100 documents plus journal_posting DISABLED, payments DISABLED, tax_treatment UNASSESSED | `ui/app.js:1141` | `test_accounting_document_evidence_requires_agent_review_and_fgt_approval` GETs list, checks redaction of counterparty_ref_hash, and exercises separate create/review/approve/payment-evidence POSTs | **PARTIAL** — direct list and sensitive-field redaction covered; pagination, missing-service and cross-entity isolation need tests |
| 57 | GET `/api/owner/finance/accounting-controls` | FGT Owner principal; AccountingControls required | Opening balances, periods, accounting book verification, cash_movement DISABLED, bank_authenticity NOT_VERIFIED, statutory_accounting NOT_CERTIFIED | `ui/app.js:1182` | `test_opening_balance_lifecycle_is_reviewed_idempotent_and_fgt_posted` GETs snapshot after posting and checks the opening record; unauthenticated 401 | **PARTIAL** — populated read after lifecycle tested; verify null accounting book and missing service/freshness |
| 58 | GET `/api/owner/finance/chart-templates` | FGT Owner principal; AccountingChartTemplates required | Templates plus accounts_seeded=false and opening_balances=NOT_CREATED | `ui/app.js:1146` | Matrix links chart-template and opening-balance lifecycle tests, but both create via POST and do not GET the template list | **GAP / FALSE TEST ASSOCIATION** — no successful GET list assertion |
| 59 | GET `/api/owner/finance/accounting-policies` | FGT Owner principal; AccountingPolicyRegistry required | Policy list plus posting_enabled=false, tax_filing=DISABLED, statutory_accounting=NOT_CERTIFIED | `ui/app.js:1240` | Matrix links accounting-policy lifecycle tests, but they POST create/review/approve and do not GET the policy list | **GAP / FALSE TEST ASSOCIATION** — no successful GET list assertion |
| 60 | GET `/api/owner/economy/policies` | FGT Owner principal; AgentEconomyPolicyRegistry required; limit default 100 | Policy list plus policy_effect=SIMULATION_ONLY and award_execution=DISABLED | `ui/app.js:1267` | Matrix links `test_economy_policy_requires_fgt_approval_and_simulates_without_award`, which only POSTs policy create/approve/simulation; no GET list | **GAP / FALSE TEST ASSOCIATION** — no successful GET list assertion |
| 61 | GET `/api/owner/economy/governance` | FGT Owner principal; InstitutionalGovernanceEngine required | Governance bodies/seats; decision_authority=FGT_RESERVED, merit_to_permission_grant=false, votes_execute_actions=false | `ui/app.js:1272` | `test_agent_dao_governance_inventory_is_owner_only_and_preserves_fgt_authority` checks body inventory and all authority constraints | **PARTIAL** — direct content/authority test; pagination, no-service and malformed body cases remain |
| 62 | GET `/api/owner/economy/integrity` | FGT Owner principal; ContributionIntegrity required; events_per_agent default 1000 | Analysis of canonical append-only ledger; no automatic sanctions or permission changes | `ui/app.js:1282` | `test_contribution_integrity_signals_are_owner_only_and_non_automatic` asserts canonical ledger source and no automatic sanctions/permission changes | **PARTIAL** — core policy boundary tested; limit bounds, empty/large ledger and corrupted events need tests |
| 63 | GET `/api/owner/economy/contributions` | FGT Owner principal; AgentContributionProjection required; limit_agents default 100, events_per_agent default 1000 | Non-financial contribution projection; transferable_points=false and permissions_from_merit=false | `ui/app.js:1254` | `test_agent_contribution_projection_is_owner_only_and_non_financial` checks ledger source, points, NOT_COMPUTED reputation, no transfer/permission grants | **PARTIAL** — core non-financial projection tested; upper limits, voided/duplicate and pagination cases remain |
| 64 | GET `/api/owner/token-readiness/paper-markets` | FGT Owner principal; TokenPaperMarket engine required; bounded limit query | Paper-market orders/positions and simulation state only | No UI literal | No direct Mission Control HTTP test; service-level paper-market tests exist | **GAP** — no route-level authentication/response/no-live-order test |
| 65 | GET `/api/owner/token-readiness/participation` | FGT Owner principal; TokenParticipation registry required; limit query | Voluntary participation records; no token entitlement, balance or permission | `ui/app.js:982` | `test_token_participation_http_is_voluntary_revocable_and_no_entitlement` GETs proposal-scoped participation and POSTs opt-in/opt-out | **PARTIAL** — direct GET/POST flow and no-entitlement boundary tested; empty/limit/other-proposal isolation remains |

## 2. Route matrix and test-mapping corrections

Three false-positive GET test associations are confirmed:
- Row 58: chart-template tests exercise POST creation/review/approval, not GET inventory.
- Row 59: accounting-policy tests exercise POST creation/review/approval, not GET inventory.
- Row 60: economy-policy test exercises POST creation/approval/reward simulation, not GET inventory.

Row 64 paper-markets has no HTTP-level test. The existence of service-level paper-market tests does not validate the Mission Control route, its Owner/FGT gate, its query bounds or the non-live response contract.

## 3. Security, financial and economic boundaries

1. **FGT identity is explicit.** All 13 routes require OWNER role and actor_id=FGT; a generic Owner role is not sufficient.
2. **Financial operations remain read-only and unverified.** Tax determination is UNASSESSED, filing/payments disabled, bank authenticity NOT_VERIFIED, statutory accounting NOT_CERTIFIED and cash movement disabled.
3. **Treasury compartments do not imply custody.** The API explicitly returns custody, withdrawals and cash movement disabled.
4. **Accounting controls are internal bookkeeping foundations.** A verified ledger snapshot does not constitute bank reconciliation, statutory accounts, tax certification or external auditor approval.
5. **Chart templates and policies do not auto-apply.** The response flags prevent accounts seeding, posting, tax filing and statutory certification.
6. **Agent economy is simulation/non-financial.** Governance preserves FGT decision authority; merit cannot grant permissions; integrity cannot impose automatic sanctions; contribution points are not transferable.
7. **Token participation is not a right.** Opt-in/opt-out is voluntary and revocable, with no entitlement; paper markets remain a simulation route and currently lack direct HTTP test coverage.
8. **Limit validation is split.** Handlers validate numeric strings; service methods enforce upper bounds. Test the HTTP contract at both boundaries.
9. **UI GET consumers are present.** Finance operations, tax, treasury, documents, controls, chart templates, accounting policies, economy policies, governance, integrity, contributions and participation are read through Owner UI; paper-markets has no current UI consumer.

## 4. Required remediation backlog

| ID | Priority | Required work |
|---|---|---|
| MC-GET-037 | P1 | Add successful GET inventory tests for chart templates, accounting policies and economy policies |
| MC-GET-038 | P1 | Add direct paper-market HTTP tests for FGT-only auth, query bounds, paper-only state and no live execution |
| MC-GET-039 | P1 | Add missing-service, malformed-limit and maximum-limit tests across finance/economy GETs |
| MC-GET-040 | P1 | Add populated tax/treasury/financial-operations projections with explicit unassessed/disabled fields |
| MC-GET-041 | P1 | Add cross-entity and compartment isolation tests for finance documents and treasury |
| MC-GET-042 | P2 | Add ledger corruption/void/duplicate/concurrency tests to economy integrity and contribution projections |
| MC-GET-043 | P2 | Add proposal-scoped participation isolation and empty-state HTTP tests |
| MC-GET-044 | P1 | Correct the three false GET test associations in the route matrix and trace each test's HTTP method |

No source correction is made in this batch; remediation remains proposed pending implementation review.

## 5. W0 task updates

- Task 9 (code-to-requirement): **PARTIAL** — 13 further GET patterns traced to exact finance/economy/token service calls.
- Task 10 (test-to-requirement): **PARTIAL** — three false GET associations and one untested paper-market route identified.
- Task 11 (gap backlog): **UPDATED** — route tests, entity isolation, query limits and simulation-only boundaries recorded.
- Task 12 (dependencies): **PARTIAL** — tax, treasury, finance operations, accounting document/control/chart/policy, economy policy/governance/integrity/contribution and token participation/paper-market services pinned.
- Task 13 (document verification): pending post-commit fetch.

## 6. Safety

Read-only inspection only. No source, tests, UI, config or route matrix was changed. No tests/CI executed. No bank, tax authority, custody, wallet, exchange, token contract, cash movement, award, payment or Whetzy repository access occurred. No merge/rebase/retarget/force-push/main write.

**Result:** GET rows 53–65 reviewed. Three GET test associations are false positives; paper-market route lacks direct HTTP coverage. W0 remains IN_PROGRESS / NOT ACCEPTED.
