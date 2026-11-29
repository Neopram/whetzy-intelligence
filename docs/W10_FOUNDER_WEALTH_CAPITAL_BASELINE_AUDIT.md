# W10 — Founder Wealth & Capital Intelligence
## Baseline audit — 2026-11-25

**Repository:** `Neopram/whetzy-intelligence`
**Branch:** `feature/master-continuation-execution-program`
**Observed HEAD before this audit:** `daddd8784456c8ba1149af58413ba866aa285fa5`
**PR:** #14, Draft/Open/Unmerged
**Budget:** EUR 0 new spend
**Audit type:** read-only tree, source, configuration and architecture inspection. No tests, CI, provider probes, wallet connections or account access were performed.

## 1. Authoritative scope and sequencing

The canonical 12-wave sequence in the WI 2.0 master transformation candidate on PR #20 places W10 after W9 Token Readiness and before W11 Production Integration. W10 is **Founder Wealth & Capital Intelligence** and contains two isolated research workstreams:

1. Founder Personal-Portfolio Intelligence — private, owner-controlled, read-only personal portfolio records and risk/decision support.
2. Institutional Capital Intelligence — AQIL market data, quantitative research, backtesting, hypothetical portfolio construction and paper trading.

PR #20 is Draft/unmerged and is used only as a planning reference. This W10 plan does not import its acceptance registry or change the 12-wave count. The current branch's Gate 5 / AQIL work is a foundation for the institutional half of W10, not a reason to create a competing quant lab.

## 2. Existing foundations observed

| Area | Existing artifact | What it provides | Material gap |
|---|---|---|---|
| Quant research charter | `docs/QUANTITATIVE_INTELLIGENCE_LAB.md` | AQIL desks, research lifecycle, statistical controls, independent model risk and paper-only ambition | Design document; no evidence of an operational end-to-end research pipeline |
| Digital-asset boundary | `docs/AQIL_DIGITAL_ASSET_EXECUTION_AND_RISK_CHARTER.md` | Research tiers, wallet boundary, no-key/no-agent-signing policy and execution-risk requirements | No approved wallet, venue or RPC adapter; no live data or execution |
| Quant policy | `config/quant_lab_policy.json` | Research-only mode, prohibited actions, promotion gates and mandatory metrics | Policy/configuration is not runtime enforcement proof |
| Market coverage | `config/market_coverage.json` | Broad asset/strategy taxonomy and explicit disabled live trading/order/leverage/withdrawal flags | Taxonomy is not coverage, licensed data or venue connectivity |
| Wallet boundary | `config/wallet_connection_manifest.json` | Disabled-by-default, read-only candidate protocols, no seed phrase/private key collection, Owner signing | No wallet provider, chain allowlist, RPC, account or read-only adapter is connected |
| Research provider catalog | `config/research_provider_catalog.json` | Disabled public-research provider candidate and bounded policy metadata | No credential/provider is configured; current quota/terms need fresh verification before any use |
| Statistics | `src/wi/quant_statistics.py` | FDR correction, Holm-Bonferroni, block bootstrap and PSR diagnostics | Standalone functions; no canonical experiment/run manifest or independent reproduction workflow |
| Portfolio risk | `src/wi/portfolio_risk.py` | Descriptive concentration and user-supplied stress arithmetic | Float-based, EUR-only, caller-supplied rows; no provenance, as-of timestamps, prices, liabilities, covariance, liquidity or ownership proof |
| Research intelligence | `src/wi/research_intelligence.py` | Source/claim/evidence registry and independent evidence review primitives | Not an instrument master, licensed market-data store or quant experiment registry |
| Token paper market | `src/wi/token_paper_market.py` | Token-specific Decimal virtual market simulation | Must not be treated as a general multi-asset portfolio or brokerage simulator |
| Financial operations | `src/wi/financial_operations_workspace.py` | FGT-only read-only view over canonical WI_OPERATING ledgers | Explicitly excludes Founder-personal assets and does not establish cash, bank authenticity, tax or distributable profit |

## 3. Critical architectural findings

1. **Personal and institutional separation is incomplete.** Existing financial operations are explicitly WI_OPERATING-only. Founder personal holdings must not be inserted into the WI accounting database, WI treasury, Agent Economy, token allocation or Whetzy.
2. **Portfolio analytics are descriptive only.** `portfolio_risk.py` accepts arbitrary position dictionaries, uses binary floating-point and labels its output DESCRIPTIVE_ONLY. It cannot establish that an asset is owned, current, liquid or correctly valued.
3. **Market coverage is aspirational metadata.** `market_coverage.json` lists many asset classes and strategy families while declaring data sources empty and live execution disabled. No coverage claim may be inferred from the taxonomy.
4. **Quant statistics are not a validated research factory.** The current statistical helpers do not themselves enforce preregistration, point-in-time data, holdout isolation, realistic execution costs, multiple-trial lineage or clean-room reproduction.
5. **Wallet configuration is a design manifest, not connectivity.** No wallet or exchange is connected. No keys, seed phrases, signing material or withdrawal scopes may enter WI.
6. **Token paper simulation is a separate domain.** W9 token readiness and W10 market/portfolio research must not share token ownership, balances, financial entitlements or a live execution path.
7. **No personal portfolio data was accessed.** No bank, broker, wallet, exchange, tax record, account or external personal-data connector was queried during this audit.

## 4. W10 architecture decision

W10 will use two separately permissioned data compartments and two distinct read models:

- `FOUNDER_PERSONAL`: FGT-controlled, private, owner-only; no agent access by default. Manual/imported records require explicit Owner action, source metadata, timestamp, currency, classification and retention controls. Any future connector must be read-only, individually allowlisted and separately approved.
- `WI_INSTITUTIONAL_RESEARCH`: public or properly licensed market/research data; internal research artifacts, hypotheses, datasets, simulations and paper positions. No Founder personal account identifiers or holdings are copied into this compartment.

A shared executive summary may show separately labeled aggregate status only when the Owner explicitly requests it; it must not join underlying records or cross-net balances. The W10 implementation must reuse existing AQIL and accounting evidence primitives where appropriate without placing Founder-personal assets in institutional ledgers.

## 5. Required work packages

- W10.1 — Constitutional boundary and dual-compartment model.
- W10.2 — Founder personal-portfolio source intake and immutable snapshot records.
- W10.3 — Personal holdings, cash, liabilities, fees, tax-status and performance reconciliation with unknowns preserved.
- W10.4 — Personal exposure, concentration, liquidity and stress analytics; no recommendation or action.
- W10.5 — Institutional market-data catalog, provenance, rights, freshness and quality gates.
- W10.6 — Preregistered research hypothesis and experiment registry.
- W10.7 — Reproducible backtest/walk-forward/holdout pipeline and statistical controls.
- W10.8 — General-purpose Decimal paper portfolio and simulated execution ledger, distinct from W9 token paper market.
- W10.9 — Independent portfolio/model-risk veto, scenario analysis and research decision journal.
- W10.10 — FGT Mission Control with two visibly separated workspaces, freshness/blocker reporting and disabled-action inventory.

## 6. Non-negotiable exclusions

- No brokerage/bank/exchange/wallet connection, account opening, KYC, transaction import from private accounts or public-chain wallet observation in this implementation wave.
- No private keys, seed phrases, signing, custody, deposits, withdrawals, transfers, staking, lending, leverage, short borrow, order submission, cancellation or modification.
- No live or paid data subscriptions, paid infrastructure, hosted runners or automatic paid fallback.
- No personalized buy/sell instructions, guaranteed returns, valuation promises or performance claims from incomplete data.
- No automated tax/legal classification, accounting posting, cash movement, personal/institutional cross-netting or distribution.
- No Whetzy access, customer data, Whetzy assets, IP or funds.
- No agent authority over Founder personal assets; no agent access to the personal compartment by default.

## 7. Acceptance boundary

W10 is not operational and no personal portfolio or institutional capital capability is accepted by this audit. Tests remain subject to the Founder’s all-waves-first verification rule. W10 acceptance will require reproducible tests, independent privacy/security/model-risk review, source/data-rights evidence, reconciliation controls, recovery procedures and a clear separation audit. Any future live connector or financial action requires a separate, exact Owner authorization and cannot be inferred from W10 acceptance.
