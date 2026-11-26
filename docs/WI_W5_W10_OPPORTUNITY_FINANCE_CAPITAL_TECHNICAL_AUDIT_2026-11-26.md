# W5–W10 technical reality audit — Opportunity, Studio, Economy, Finance, Token and Capital
Date: 2026-11-26  
Source snapshot: PR #14 `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`  
Audit mode: static source, test-path and wave-record inspection; no tests executed  
Budget: EUR 0 new spend

## Executive assessment

W5–W10 contain a wide range of real domain primitives. They should not be described as empty or purely conceptual. However, the current evidence supports **local implementation foundations and bounded internal workflows**, not a functioning revenue business, public marketplace, autonomous DAO, statutory finance department, token launch or live investment operation.

All six wave closure records explicitly say sequencing closure only / not accepted, and tests are not executed. The PR #20 master acceptance registry also continues to show 0/18 accepted CAPs.

## 1. W5 — Opportunity & Revenue Intelligence

### Existing implementation
- `src/wi/opportunity_registry.py`, `aqil_experiment_registry.py`, `experiment_governance.py`, `aqil_research_pipeline.py`, `resource_budgets.py`, `venture.py`, `venture_asset_intake.py`.
- Commercial evidence, buyer and experiment primitives in `commercial_evidence.py`.
- Immutable evidence and reviewer records, source hashes/expiry, budget ceilings, cost/refund integrity and Owner-gated workflow foundations.
- Venture lifecycle is evidence dossier → validation plan → prototype → review → Owner pilot decision.

### Boundary/gaps
- `CommercialEvidenceLedger` itself accepts low-level `actor_id` strings. The session-bound commercial service/HTTP façade must be the only untrusted entry point; direct module use is a trusted internal API and requires boundary tests.
- Several approval references in low-level services are audit strings, not necessarily canonical decision resolution.
- Discovery schedule, real source coverage/freshness, verified external bounty scope, buyer interviews/WTP, actual isolated sandbox, consented pilot, lawful jurisdiction review, contract/invoice/collection/refund and decision-to-outcome linkage remain open.
- No buyer contact, payment, paid research, bounty testing, provider activation or revenue is established.

### Evidence/tests
Source tests include `test_opportunity_registry.py`, `test_aqil_experiment_registry.py`, `test_experiment_governance.py`, `test_commercial_evidence.py`, `test_venture_studio.py`, `test_resource_budgets.py`. Authored, NOT EXECUTED.

## 2. W6 — Business Studio & Marketplace

### Existing implementation
- `BusinessStudioWorkspace` is FGT-session authenticated and explicitly reports zero verified external capabilities.
- `MarketplaceJobContracts` creates immutable, zero-budget drafts; provider dossier must be in FGT-reviewed but unverified state; approval leaves activation/external contact disabled.
- `MarketplaceDeliverableAssurance` requires authenticated reviewer sessions and review scope; acceptance/payment are not granted by review alone; disputes require FGT resolution.
- Asset lifecycle, asset review, release readiness, commercial catalogue, orders, subscriptions, channel governance and customer-success primitives exist.

### Boundary/gaps
- CAP-07 External Agent Marketplace is NOT_STARTED in PR #20 acceptance. Internal job-contract/assurance primitives are not a live marketplace.
- No verified provider identity, external onboarding, legal/license diligence, public listing, provider contact, work dispatch, settlement, payment, refund or customer-support channel is active.
- Customer-success intake authentication and provider event verifier are residual gaps.
- Provider capabilities are recorded dossiers, not proof of actual provider capability or legal status.

### Evidence/tests
`test_business_studio.py`, `test_marketplace_job_contracts.py`, `test_marketplace_deliverable_assurance.py`, `test_external_provider_registry.py`, `test_commercial_orders.py`, `test_customer_success.py`. Authored, NOT EXECUTED.

## 3. W7 — Agent DAO & Contribution Economy

### Existing implementation
- `AgentContributionProjection` and `ContributionIntegrityAnalyzer` read the canonical EventLedger under verified FGT Owner session.
- Projection explicitly reports `INDEPENDENTLY_ASSESSED_NOT_EXTERNAL_VERIFIED`, no financial value and no permission changes.
- Policy and reward simulator modules are non-financial; no separate contribution ledger, wallet, token balance or payable is established.

### Boundary/gaps
- No accepted CAP-08 and no operational DAO.
- Need a canonical immutable contribution assessment/appeal/supersession lifecycle, route-level principal binding, broader provenance, anti-collusion calibration, independent review and fairness evaluation.
- Reward simulator output is not a payment, entitlement or financial obligation. No automatic award execution.
- A reviewer's assigned skill/role is not proof of actual independent human review.

### Evidence/tests
`test_agent_contribution_projection.py`, `test_contribution_integrity.py`, `test_agent_economy_policies.py`, `test_agent_reward_simulator.py`. Authored, NOT EXECUTED.

## 4. W8 — Financial Operations

### Existing implementation
- `DoubleEntryBook` uses integer minor-unit values, balanced journal validation, idempotency keys, immutable posted journals, reversals, trial balance and integrity verification.
- `CommercialSettlementReconciliation` separates Owner statement intake, Agent review and FGT match approval; reports explicitly say the source is not bank-verified.
- Cash-flow, treasury compartment, tax-obligation, accounting documents, accounting policies, chart templates and period-close foundations exist.

### Boundary/gaps
- A balanced journal proves arithmetic consistency, not legal ownership, actual bank cash, statutory accounting, tax treatment or distributable profit.
- No authenticated bank API or independent statement authenticity proof. A hash binds supplied bytes; it does not prove a bank issued them.
- No qualified entity/jurisdiction accounting and tax approval, accepted chart of accounts/opening balances, VAT/FX treatment or independent audit.
- Backup/restore, migration and period-close recovery drills remain outstanding.
- Low-level accounting primitives are trusted internal modules; all exposed HTTP/Owner actions need verified FGT session and transaction/idempotency tests.
- No cash movement, custody, payment, withdrawal or treasury execution.

### Evidence/tests
`test_accounting.py`, `test_commercial_reconciliation.py`, `test_financial_operations_workspace.py`, `test_financial_recovery.py`, `test_accounting_period_close.py`, `test_tax_obligations.py`, `test_treasury_compartments.py`. Authored, NOT EXECUTED.

## 5. W9 — Token Readiness

### Existing implementation
- FGT-only `TokenReadinessRegistry` stores immutable charter, legal/issuer dossiers, revisions and decisions.
- The module explicitly has no chain, wallet, signer, mint, transfer, sale, exchange or publication adapter.
- Token paper market uses Decimal values, immutable market/order records and paper-only semantics; no exchange or wallet adapter.
- Disclosure and contract specifications are readiness evidence, not deployment.

### Boundary/gaps
- Counsel evidence is not legal clearance; issuer dossier is not verified ownership; internal review is not external legal/security audit.
- No chain compile/deploy, signer, custody, wallet, transfer, listing, sale, fundraising, token issuance or agent ownership.
- Decimal/property/adversarial tests, replay/concurrency, domain separation and independent security review remain open.
- A token readiness decision must not be interpreted as permission to launch.

### Evidence/tests
`test_token_readiness.py`, `test_token_contract_specs.py`, `test_token_disclosures.py`, `test_token_paper_market.py`, `test_tokenomics_scenarios.py`. Authored, NOT EXECUTED.

## 6. W10 — Founder Wealth & Capital Intelligence

### Existing implementation
- `FounderWealthBoundary` enforces FGT-only Owner access and denies Founder personal compartment access to agents by default.
- `FounderPortfolioSnapshotRegistry` requires a separate personal database from WI_OPERATING, FGT Owner sessions and a dedicated FGT-owned encrypted vault; immutable metadata and event records.
- Snapshot intake fails closed when an approved encryption provider is unavailable.
- `AQILPaperPortfolio` is an FGT-authenticated Decimal paper-only portfolio; source data snapshots are marked unverified simulation input.
- Founder and institutional portfolio paths are designed as distinct compartments; brokerage/banking/wallet/custody/signing/orders/transfers remain disabled.

### Boundary/gaps
- No bank/brokerage/exchange/wallet connector or account access; no licensed live market-data feed.
- No verified ownership/balance proof, price provenance, liabilities, taxes or personal investment performance.
- Institutional research needs reproducible out-of-sample backtests, slippage/fees, survivorship/look-ahead controls, benchmark data rights, model-risk review and independent reproduction.
- Founder snapshot writes span encrypted artifact storage and registry transaction; crash/reconciliation testing is required to detect orphaned artifacts or missing metadata.
- No buy/sell recommendations, guaranteed returns or live investment execution.

### Evidence/tests
`test_founder_wealth_boundary.py`, `test_founder_portfolio_snapshots.py`, `test_founder_portfolio_reconciliation.py`, `test_founder_portfolio_risk.py`, `test_aqil_paper_portfolio.py`, `test_aqil_risk_governance.py`. Authored, NOT EXECUTED.

## 7. Cross-wave findings

1. **Approval reference semantics:** multiple modules store non-empty approval/evidence strings; each must be classified as an audit reference, a verified canonical decision, or an external proof. Never conflate them.
2. **Session boundary:** low-level domain modules often accept actor strings by design. Only authenticated Mission Control/RuntimeHost service façades may expose them to untrusted callers. Route tests must verify that identity is derived from the verified session, not caller JSON.
3. **Atomicity:** file + SQLite writes and multi-projection domain actions require injected-failure and process-kill tests. A successful unit transaction does not prove cross-resource recovery.
4. **No production claims:** providers, customers, cash, market data, tokens, live agents and external services remain disabled/unverified unless a specific source proves otherwise.
5. **No test execution:** all visible test files remain authored inventory, not acceptance evidence.

## 8. Required close order

| Priority | Work | Gate |
|---|---|---|
| P0 | Reproducible exact-SHA verification baseline | No test-level status until executed |
| P1 | Authenticated façade and canonical approval-reference audit | Every route binds verified FGT/Agent principal and exact action |
| P1 | W6 CAP-07 external-agent job contract, disputes, licensing and identity | Remains NOT_STARTED until independent design/security/legal evidence |
| P1 | W8 accounting and reconciliation invariants | Independent evidence authenticity + qualified review + crash recovery |
| P1 | W10 compartment and artifact recovery | Cross-database/file crash/reconcile tests |
| P2 | W5 real source/experiment/consent lifecycle | No spend or outreach under current zero-budget authority |
| P2 | W7 contribution fairness/appeals | No financial entitlements or permissions |
| P2 | W9 token security/legal readiness | No deployment/issuance until separate FGT authorization |
| P2 | W10 out-of-sample research validation | Paper-only; no personal asset execution |

## 9. Scope and status

- Static source and test inventory only.
- No source code changed in this audit.
- No tests executed or PASS claims.
- No external providers, accounts, payment, wallet, deployment or money movement activated.
- No Whetzy repository access or changes.
- No main writes, merges, rebases, retargets or force pushes.

**W5–W10:** substantial foundations; NOT ACCEPTED. W6 CAP-07 remains NOT_STARTED. Financial, token and wealth functions remain research/evidence/simulation boundaries, not live operations.
