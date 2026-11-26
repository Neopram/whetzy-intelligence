# WI W10 Founder Wealth and AQIL Code Reality Audit — Batch 13

**Date:** 2026-11-26  
**Code baseline:** PR #14 implementation branch at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Scope:** Founder personal compartment, encrypted snapshots, reconciliation, risk analytics, institutional market data, experiment registry, research pipeline, paper portfolio and independent risk governance.

## 1. W10.1 — Compartment boundary

`FounderWealthBoundary` separates `FOUNDER_PERSONAL` from `WI_INSTITUTIONAL_RESEARCH` and denies agent access by default. It is a useful policy boundary and is used by Owner-authenticated Mission Control routes. The boundary helper's lower-level static authorization method accepts identity/role values, but all data-bearing snapshot/reconciliation/risk services independently verify the FGT Owner session.

**Reality:** the compartment separation is implemented as a local service contract; it does not mean personal assets have been imported or that a real account connector exists.

## 2. W10.2 — Personal snapshots are encrypted-provider gated

`FounderPortfolioSnapshotRegistry`:
- uses a dedicated personal database and encrypted artifact vault;
- requires a verified FGT Owner session;
- records a snapshot digest, source-as-of, currency, account pseudonym and retention expiry;
- has DB triggers preventing update/delete of snapshot metadata;
- stores raw source payload only inside the encrypted vault;
- refuses creation/read if the approved encryption provider is unavailable;
- reports that agents have no access.

**Gaps:**
- RuntimeHost does not inject a production encryption provider by default.
- HTTP tests use `HttpTestCipher`, a reversible byte-reversal test adapter explicitly documented as unsuitable for production.
- No actual bank/broker/wallet import exists; source payloads are manually supplied.
- No target-Windows DPAPI or other production crypto provider was exercised.
- Snapshot metadata is committed after vault insertion; a later metadata failure can leave an orphaned encrypted artifact requiring reconciliation.
- Export/deletion/retention operations are not a complete user-facing lifecycle; immutable metadata intentionally remains.

**Closure:** inject a reviewed production encryption adapter, prove key custody/rotation/recovery on the target Windows profile, add orphan-artifact reconciliation, and test source import only after a separate provider/data-rights review.

## 3. W10.3 — Reconciliation preserves provenance but does not independently reconcile holdings

`FounderPortfolioReconciliationRegistry` supports SOURCE_REPORTED, STALE, MANUALLY_ENTERED, DERIVED, DISPUTED and UNKNOWN records. It verifies source JSON-pointer values against digests for source-reported/stale records, preserves unknowns rather than inventing amounts, binds reports to immutable source snapshots and stores the report in the encrypted vault.

**Gaps:**
- Status is explicitly `OWNER_PREPARED_NOT_INDEPENDENTLY_RECONCILED`.
- No account import, custodian statement parser, bank/broker/wallet connector or independent statement verification exists.
- DERIVED records require a formula string, input record IDs and evidence digest, but the code does not execute the formula or recompute the output amount/quantity.
- Derived inputs must exist in the same report and cannot self-reference, but there is no cycle detection for multi-record dependency graphs.
- Reconciliation metadata and reconciliation-event tables do install DB triggers preventing update/delete, matching the snapshot immutability boundary; this protects records but does not independently validate their contents.
- Vault artifact write and reconciliation metadata/event inserts are not one atomic transaction; orphan artifact recovery is required.

**Closure:** define a deterministic formula DSL and recomputation engine, enforce an acyclic derivation graph, independently reconcile source statements and balances, add immutable triggers and transactional outbox/orphan recovery. Keep UNKNOWN/DISPUTED amounts unvalued until evidence arrives.

## 4. W10.4 — Decimal portfolio risk analytics are deterministic helpers, not a verified personal portfolio assessment

`FounderPortfolioRiskAnalytics` uses Decimal arithmetic for position aggregation, concentration, liquidity and scenario analysis, and it labels FX conversion NOT_PERFORMED, ownership NOT_VERIFIED, tax UNASSESSED and transactions DISABLED. It consumes an Owner-prepared reconciliation; it does not connect to financial accounts or validate legal ownership.

**Closure:** add reviewed price/FX provenance, valuation timestamps, liquidity assumptions, corporate actions, fee/tax assumptions, concentration and stress validation, and independent finance review. Never call the result a verified net-worth or investment recommendation while input records remain unverified.

## 5. W10.5 — Institutional market-data catalog is metadata only

`InstitutionalMarketDataCatalog` records provider/dataset metadata, rights status, coverage, freshness, source digest and approval state. The code does not download, normalize, store or stream market-data payloads. `config/market_coverage.json` has 39 asset classes and 41 strategy families but zero data sources; the research provider catalog remains disabled.

**Closure:** rights-cleared point-in-time source, corporate-action treatment, timestamp/timezone conventions, immutable raw data snapshots, revision lineage, missing-data policy and source outage behavior must exist before research execution. A catalog entry is not a data feed.

## 6. W10.6 — Experiment registry preregisters hypotheses; it does not run experiments

`AQILExperimentRegistry` records hypothesis, strategy/code digest, dataset manifest, training/validation/holdout windows, leakage controls and pre-registration state. It marks execution disabled and refuses to represent a registered experiment as run or validated. Immutable DB triggers are present for experiment manifests.

**Closure:** preserve pre-registration before any execution. Bind code/container/dependency hashes, dataset snapshot hashes, configuration, seed and output artifacts; prevent post-hoc changes; record all failed/aborted runs.

## 7. W10.7 — Research pipeline prepares blocked run plans; no backtest engine is executed

`AQILResearchPipeline.prepare_run` checks experiment manifest, dataset rights/status, chronological windows, embargo/purge and validation requirements. It creates a reproducible plan with explicit blockers. `execute_run` returns `BLOCKED_RESEARCH_EXECUTION_DISABLED` and does not run the strategy, calculate metrics or touch holdout data. Immutable run-plan records are stored.

**Reality:** the W10.7 code is a governance/preflight plan, not an actual reproducible backtest engine. The run-plan may include walk-forward fold metadata, but no trading simulation is performed here.

**Closure:** implement a deterministic isolated backtest runner with pinned code/environment/data hashes, no network by default, point-in-time datasets, slippage/fees/market impact, corporate actions, look-ahead/survivorship controls, walk-forward folds, locked holdout, statistical correction and independent reproduction. Keep execution disabled until a separate Owner-approved data-rights and risk gate.

## 8. W10.8 — Paper portfolio simulates local orders, not real or full market execution

`AQILPaperPortfolio` supports local paper portfolios, market snapshots and simulated buy/sell fills using Decimal amounts. It does not connect to a broker, exchange, wallet, RPC, custody provider or live order endpoint. Market snapshot provenance is marked simulation/unverified.

**Gaps:**
- It is not a full historical backtest engine; it simulates individual paper orders against manually supplied snapshot prices.
- No external market data or price feed is connected.
- Portfolio tables install immutable update/delete triggers; verify trigger coverage remains intact through future migrations and backup/restore.
- The simulator does not establish liquidity, slippage, order-book depth, FX conversion, tax, corporate actions or broker settlement realism.

**Closure:** add DB immutability and deterministic replay tests, richer market microstructure assumptions, source-bound snapshots and reconciliation. Preserve SIMULATION_ONLY and prohibit live order code in this wave.

## 9. W10.9 — Independent agent risk review exists, but external assurance and author-conflict verification remain separate

`AQILRiskGovernance.review` verifies a runtime Agent token and derives reviewer ID/departments from the authenticated session; the caller cannot simply choose another agent identity. It enforces scope-to-department eligibility, subject digest, evidence digest, conflict declaration and unique reviewer/scope constraints. A VETO blocks FGT promotion recommendation; at least two distinct scopes, reviewers and departments are required to recommend external review.

**Limitations:**
- Reviewer conflict declaration is a reviewer-supplied boolean plus evidence digest; the system does not independently verify the actual conflict statement.
- The inspected experiment manifest lookup binds experiment ID/digest but does not prove reviewer independence from the experiment author/team by comparing an immutable research-team roster.
- Owner recommendation only records `RECOMMENDED_NOT_PERFORMED`; it does not contact external counsel, auditors or security reviewers.
- External legal clearance and external security audit remain NOT_PROVIDED.
- Review and Owner-decision tables install immutable update/delete triggers; verify trigger coverage remains intact through future migrations and backup/restore.

**Closure:** bind reviewer independence to an immutable experiment team/author registry, require signed conflict declarations, enforce immutable review/decision events and keep external legal/security assurance as separate evidence objects. Internal agent review must never be represented as an external audit.

## 10. W10.10 — Mission Control UI and HTTP contracts exist, browser E2E does not

- `mission_control.py` exposes FGT-authenticated personal snapshot, reconciliation and risk routes.
- `ui/wealth-capital.js` calls scoped Owner endpoints and clears personal payload fields after submission.
- `ui/index.html` separates Founder Personal workspace and AQIL Institutional workspace.
- `tests/test_w10_founder_wealth_http.py` uses a test-only cipher and local HTTP server.
- `tests/test_w10_mission_control_contracts.py` contains static source/HTML assertions, including no live order button.
- No browser automation/E2E journey or target-Windows production crypto test is present in this audit.

**Closure:** add browser tests for FGT vs agent access, wrong Owner, empty encryption provider, payload clearing, redacted inventory, cross-compartment denial, audit failure and no live execution controls. Execute on target Windows after crypto adapter provisioning.

## 11. Cross-cutting W10 integrity gaps

1. Reconciliation, paper portfolio and risk-review records already have DB-enforced update/delete immutability; preserve trigger coverage in migrations and define correction-event semantics rather than editing history.
2. Vault artifacts and metadata rows are written in separate transactions; add outbox/reconciliation for orphan artifacts.
3. Reconciliation derived formula strings are not evaluated and multi-record cycles are not rejected.
4. Risk review agent identity is authenticated, but author/team conflict independence is not proven by a signed roster.
5. The research pipeline is deliberately blocked; do not mark W10.7 complete merely because run plans and folds are stored.
6. All W10 tests are authored only; no test execution or production crypto verification is claimed.

## 12. W10 technical status

| Package | Code reality |
|---|---|
| W10.1 compartment boundary | IMPLEMENTED_FOUNDATION |
| W10.2 encrypted personal snapshots | IMPLEMENTED_PROVIDER_GATED; no production provider |
| W10.3 reconciliation | IMPLEMENTED_OWNER_PREPARED; not independently reconciled |
| W10.4 risk analytics | IMPLEMENTED_DECIMAL_HELPERS; no verified holdings/FX/tax |
| W10.5 market-data catalog | IMPLEMENTED_METADATA_ONLY; zero feeds |
| W10.6 experiment registry | IMPLEMENTED_PREREGISTRATION; no execution |
| W10.7 research pipeline | IMPLEMENTED_BLOCKED_RUN_PLANS; no backtests executed |
| W10.8 paper portfolio | IMPLEMENTED_SIMULATION_ONLY |
| W10.9 risk governance | IMPLEMENTED_INTERNAL_AGENT_REVIEW; external assurance absent |
| W10.10 Mission Control | IMPLEMENTED_HTTP/UI_FOUNDATION; browser E2E and target-Windows verification pending |

No personal account, bank, broker, wallet, exchange, live market feed or production trading integration was connected. No real transaction was performed.
