# AQIL — Crypto Derivatives Signal Science & Projection System
**Product surface:** Crypto CFD Signal Observatory  
**Mode:** research-only; historical replay and paper observation  
**Status:** architecture and initial deterministic research engine; no live feed or broker  
**Division:** Apex Quantitative Intelligence Lab (AQIL)  
**Independent assurance:** Whis / Financial Independent Audit

## 1. The ambition

Build a scientific signal laboratory for crypto-linked CFDs—not a signal-selling chatroom and not a directional bot. Its output is a reproducible research card that explains the market state, evidence, scenario distribution, costs, uncertainty, invalidation and review history.

The system must be comfortable publishing **NO CLEAR EDGE**, **INSUFFICIENT EVIDENCE**, **STALE DATA** or **MODEL DISAGREEMENT**. Silence is preferable to a fabricated edge.

It will study instruments such as BTCUSD, ETHUSD and other crypto-linked CFDs only after each provider-specific contract is identified and its terms, quote source, data rights, costs and legal classification are reviewed. The underlying crypto spot/perpetual market and the CFD provider's own quote are separate data objects. Never assume they are identical.

## 2. Research architecture — nine interacting cells

1. **Signal Command & Research Registration:** preregisters hypotheses, instrument, horizon, target, features, benchmark, holdout and expiry.
2. **Price/Flow Observatory:** multi-venue spot/perpetual prices, trades, order-book imbalance, spread, depth, liquidation and open-interest context where lawful and licensed.
3. **Quantitative Forecasting:** time-series baselines, robust statistics, Bayesian shrinkage, volatility models, bootstrap scenarios and calibrated ensembles.
4. **Regime & Event Intelligence:** volatility/trend/liquidity regimes, macro calendar, exchange events, token unlocks and event-time contamination.
5. **CFD Contract & Provider Science:** provider symbol mapping, contract size, quote currency, spread, financing, commission, trading hours, price basis, margin metadata, adjustment and terms version.
6. **Cross-Asset & Derivatives Intelligence:** BTC/ETH beta, dominance, correlations, basis, funding, options skew/term structure and cross-asset stress.
7. **Risk & Scenario Command:** gap risk, liquidity discontinuity, spread expansion, overnight financing, adverse provider basis, model uncertainty and kill criteria.
8. **Independent Red Team & Model Validation:** leakage, multiple testing, regime fragility, alternative explanations, clean-room reproduction and calibration review.
9. **Decision Journal & Forecast Tournament:** immutable pre-outcome forecasts, forecast scoring, dissent, model versions and decay tracking.

Research authors cannot validate their own work. Risk and independent verification have veto rights over research promotion, not market execution powers.

## 3. Signal product: one card, complete provenance

Each signal card should include:

- Instrument identity: underlying, CFD provider symbol, quote currency, provider, contract version and product classification.
- Snapshot: as-of timestamp, latest candle, provider quote timestamp, source delay, market session and missing-data status.
- Research hypothesis: direction hypothesis, horizon, thesis, counter-thesis and invalidation conditions.
- Market state: multi-timeframe returns, realized/EWMA volatility, ATR, RSI, trend strength, volume surprise, spread/depth, funding/basis, open interest and event proximity where available.
- Projection: conditional scenario frequencies, median and quantile range, expected shortfall, assumptions and sample size.
- Costs: spread, commission, slippage, provider basis, overnight financing and any other applicable charges.
- Evidence quality: source provenance, licensing, data completeness, outlier checks, model version, code hash and reproducibility manifest.
- Statistical quality: walk-forward sample, calibration status, Brier score, log loss, reliability bins, confidence intervals and benchmark comparison.
- Risk: stress scenarios, gap assumptions, volatility regime, liquidity, provider divergence, data/model risks and kill criteria.
- Independent review: desk decisions, reviewer identity/qualification, dissent, chamber state and expiry.
- Lifecycle: IDEA → REGISTERED → RESEARCH → VALIDATION → PAPER_ONLY / REJECTED / RETIRED.

The card must never show a naked BUY/SELL command. Use LONG_HYPOTHESIS, SHORT_HYPOTHESIS, NO_CLEAR_EDGE, MODEL_DISAGREEMENT, STALE_DATA or INSUFFICIENT_EVIDENCE. It must not emit a personal entry, stop, take-profit, leverage, position size or suitability statement.

## 4. Mathematical research stack

### 4.1 Return and volatility representation
For close prices (P_t), use log returns:
[
r_t = ln(P_t/P_{t-1})
]
Realized variance over a window:
[
RV_{t,n} = sum_{i=0}^{n-1} r_{t-i}^{2}
]
EWMA variance:
[
sigma_t^2 = lambda sigma_{t-1}^2 + (1-lambda)(r_{t-1}-mu)^2
]
Annualization is instrument/timeframe-specific and must never be guessed from an unknown candle interval.

### 4.2 Conditional scenario projection
Use moving-block bootstrap to preserve short-range dependence. Center historical returns, shrink drift toward zero, resample blocks, and aggregate over a preregistered horizon. Report quantiles and empirical scenario frequencies.

These frequencies are **not probabilities until a walk-forward calibration study demonstrates calibration**. Do not label an uncalibrated 0.70 bootstrap frequency as a 70% chance. Forecasts must be scored out of sample using Brier score, log loss, reliability diagrams, calibration error and benchmark comparison.

### 4.3 Multi-model ensemble
Candidate models may include:
- Naive random-walk / zero-drift baseline.
- EWMA and realized-volatility baselines.
- Robust trend and mean-reversion features.
- AR/ARX and state-space models.
- Bayesian dynamic regression and shrinkage.
- GARCH-family volatility models where assumptions and sample size fit.
- Regime-switching / change-point models.
- Quantile regression and conformal interval methods.
- Tree/boosting and neural sequence models only if they beat simpler baselines out of sample after costs.

Each model emits a distribution, assumptions, uncertainty and domain-of-validity. Ensemble weights are learned only on past data inside nested chronological validation. No model may vote itself into production.

### 4.4 Multiple horizons and disagreement
Research 5m/15m/1h/4h/1d only when the source's bar construction, timestamps and market session are known. Maintain separate horizon models and label their dependence. If horizons conflict, surface the disagreement rather than average it away.

### 4.5 Scientific falsification
Every registered hypothesis has:
- Null hypothesis and at least one alternative explanation.
- Predeclared target, features, sample, horizon and benchmark.
- Chronological train/validation/locked holdout.
- Purging/embargo when labels overlap.
- Placebo tests, negative controls and ablation tests.
- Multiple-testing and data-snooping corrections.
- Parameter and start/end-date sensitivity.
- Out-of-sample replication by a different research cell.
- Explicit kill conditions.

## 5. Crypto-specific state variables

Where source rights and quality permit, investigate:
- Spot/perpetual basis and cross-venue dispersion.
- Funding rate level, change, dispersion and persistence.
- Open interest level/change and price/OI divergence.
- Liquidation intensity and forced-flow clustering.
- Order-book depth, imbalance, spread and resiliency.
- Realized volatility, implied volatility, skew and term structure.
- Stablecoin liquidity and venue concentration.
- Token unlocks, supply events and protocol incidents.
- Exchange outages, maintenance, delistings and index methodology changes.

No single metric is treated as causal proof. Public on-chain data can be noisy, delayed, manipulated or misattributed; wallet labels and entity attribution require provenance and uncertainty.

## 6. CFD-specific model — do not confuse underlying with provider

A crypto CFD is a provider-defined contract referencing an underlying price. Each contract needs a versioned specification:
- Provider and exact symbol; underlying index/venue composition.
- Bid/ask convention, quote precision, tick size and contract multiplier.
- Spread schedule, commissions and minimum charges.
- Overnight financing formula, rollover time, day-count and weekend treatment.
- Price adjustments, corporate/action-like adjustments, trading hours and holiday schedule.
- Margin rate and close-out mechanics as provider metadata, not an instruction to use leverage.
- Provider quote source, timestamp, delay and outage behavior.
- Contract terms URL/document, retrieval date, hash and licensing status.

The research engine calculates a cost hurdle from explicit, timestamped assumptions. A missing cost is not zero; it makes the card ineligible. Underlying-market signals must be compared with the actual CFD quote and basis. If the provider basis or spread becomes abnormal, suppress the signal.

No universal CFD contract assumptions. Do not reuse one provider's spread, financing or margin terms for another provider or symbol.

## 7. Cost-aware research, not a fantasy backtest

Net return assumptions must account for:
- Bid/ask spread at both entry and exit.
- Commission and minimum ticket charges.
- Slippage conditional on volatility, depth and order size assumptions.
- Overnight and weekend financing; provider-specific rollover.
- Basis between reference index and provider quote.
- Funding/borrow where relevant to the reference hedge.
- Market closure gaps, rejected quotes and stop/limit execution uncertainty.
- Data delay and signal-to-observation latency.

Report gross and net results side by side. Run optimistic/base/stressed cost scenarios. If cost data are missing, the model cannot promote a signal.

## 8. Risk science and scenario command

Required scenario families:
- Volatility shocks (2x/3x/5x baseline as stress assumptions, not forecasts).
- Overnight/weekend gaps and exchange reopen dislocations.
- Spread widening and liquidity disappearing.
- Venue outage, stale index, provider divergence and quote rejection.
- Funding/financing spikes and basis inversion.
- Correlation breakdown, stablecoin depeg and counterparty/venue event.
- Sudden jumps, fat tails, autocorrelation changes and regime transitions.
- Model failure, data poisoning, timestamp drift and missing bars.

Metrics: max drawdown, drawdown duration, expected shortfall, tail loss, turnover, gross/net exposure, gap sensitivity, slippage, cost share, hit/payoff distribution, calibration, capacity and uncertainty. Risk outputs are research diagnostics only. The system does not compute personal position sizes or direct users to leverage.

## 9. Agent force: specialization, challenge and tournament

Proposed role seeds (all start UNASSESSED and inactive until runtime and independent assessment exist):
- **Apex Signal Director:** coordinates hypotheses and research handoffs; no model self-approval.
- **Chronos:** time-series and multi-horizon research.
- **Volta:** volatility, tails and regime transitions.
- **Basis:** CFD provider basis, contract mechanics and financing.
- **Flux:** order flow, liquidity, funding and open interest.
- **Gauss:** Bayesian inference, statistical tests and uncertainty.
- **Skeptic:** adversarial falsification and leakage hunts.
- **Sentinel:** portfolio-level risk and kill criteria.
- **Whis:** independent validation and reproducibility.

For every asset/horizon challenge, independent teams submit sealed forecasts before the outcome. Score by Brier/log loss, calibration, net-of-costs research utility, drawdown-aware robustness and reproducibility. Use confidence intervals and minimum sample requirements. Penalize leakage, cherry-picking, hidden costs, late forecast edits and unreported failures. Rankings never grant authority.

## 10. Forecast tournament and institutional learning

Every forecast is immutable and timestamped before the target window. Store:
- Forecast distribution and model ensemble version.
- Data snapshot and feature cutoff.
- Hypothesis ID and preregistration timestamp.
- Horizon, target definition and evaluation window.
- Outcome source and its quality.
- Brier/log loss, calibration bucket and benchmark.
- Model disagreement, reviewer notes and postmortem.
- Drift and retraining decision.

Track performance by instrument, horizon, volatility regime, market session, direction, source and model family. Do not collapse all performance into one leaderboard. Use a minimum sample and uncertainty interval before ranking. Preserve retired models and forecasts to avoid survivorship bias.

## 11. Data governance and live feed onboarding

A source is not enabled merely because it has a public endpoint. Require:
- Provider identity, terms, license and permitted use.
- Whether display, storage, derived use and redistribution are allowed.
- Quote type (last, mark, index, bid, ask), timestamps and latency.
- Coverage, gaps, revisions, corporate/action adjustments and symbol mapping.
- Rate limits, availability, outage history and source concentration.
- Hashable raw snapshots and normalized transformations.
- Independent cross-check against another source when feasible.

Use a source-state enum: UNASSESSED, PUBLIC_RESEARCH_ONLY, LICENSED_RESEARCH, DELAYED_VERIFIED, LIVE_VERIFIED, STALE, REVOKED. Do not infer live status from a successful HTTP request. Start with historical/public datasets whose rights are clear; zero-budget does not authorize scraping or redistribution.

## 12. EU CFD perimeter and investor protection

The product is complex and leveraged. Before any user-facing signal distribution or commercial activity, obtain qualified Greece/EU legal review of the exact service, audience, provider and instrument. Do not assume that calling a product a perpetual, token contract or derivative removes CFD obligations.

ESMA's 24 February 2026 statement reminds firms to assess whether crypto perpetuals and similar derivatives fall within national CFD product-intervention measures. Where an instrument meets the CFD definition, relevant requirements include leverage limits, mandatory risk warnings, margin close-out, negative-balance protection and incentive restrictions. The original EU retail CFD product-intervention framework set a 2:1 leverage limit for crypto underlyings, alongside margin close-out, negative-balance protection and standardized risk warnings. ESMA's 24 February 2026 statement reiterates that derivatives marketed as perpetuals may fall within national CFD measures depending on their actual characteristics. Exact classification and current national implementation must be confirmed for each instrument/provider before any external use. [ESMA 2026 statement](https://www.esma.europa.eu/press-news/esma-news/esma-reminds-firms-their-obligations-under-cfd-product-intervention-measures) · [ESMA original leverage limits](https://www.esma.europa.eu/press-news/esma-news/esma-adopts-final-product-intervention-measures-cfds-and-binary-options).

This charter does not authorize advice, marketing, distribution, brokerage activity or execution. A disclaimer does not replace licensing or legal analysis.

## 13. Research-only safety boundary

Allowed: source research, lawful/licensed data processing, historical backtests, scenario projections, independent validation and a simulated paper journal without broker connectivity.

Prohibited: account access, broker login, order placement/modification/cancellation, leverage activation, capital allocation, deposits, withdrawals, custody, wallet signing, private keys, paid data subscriptions or paid infrastructure without separate owner-approved program.

No signal may be presented as a personal recommendation. No user risk profile, account balance or personal circumstances are used to generate a direction or size. No entry, stop, take-profit or leverage instructions are generated.

## 14. Delivery gates

- **CFD-0 Contract registry:** instrument master, provider-specific terms, data-rights and quote provenance.
- **CFD-1 Data substrate:** timestamp-safe candles, gap detection, cross-source comparison and immutable snapshots.
- **CFD-2 Statistical engine:** deterministic baselines, bootstrap scenarios, volatility and regime features.
- **CFD-3 Forecast evaluation:** walk-forward, locked holdout, Brier/log loss, calibration and multiple-testing controls.
- **CFD-4 Cost/risk engine:** provider cost schedules, stress scenarios, gap and liquidity models.
- **CFD-5 Signal Observatory:** cards, horizon comparison, uncertainty, evidence and suppression states.
- **CFD-6 Forecast tournament:** sealed pre-outcome forecasts, blind review, postmortems and model decay.
- **CFD-7 Paper observation:** shadow journal, quote reconciliation, no order transmission.
- **CFD-8 Independent assurance:** security, legal, licensing, model-risk and user-communication review.

## 15. What is implemented versus planned

The initial Python module provides deterministic moving-block bootstrap scenario frequencies, OHLCV/timestamp validation, simple features, explicit CFD cost assumptions and binary forecast scoring. Provider quote and underlying reference prices are both required with separate timestamps; observed absolute basis is calculated and incorporated conservatively into the cost hurdle. Quote timestamps must be synchronized within a configurable skew tolerance, both must be fresh, and neither may occur after the historical `as_of` cutoff. Stale or unsynchronized quotes suppress every projection. The separate `src/wi/forecast_validation.py` module seals pre-outcome forecast registrations with SHA-256 event hashes, appends settlement events without mutating the forecast, verifies chain continuity and evaluates a chronological holdout with an embargo/purge and train-only climatology and neutral baselines. This is a validation primitive, not a durable external ledger: persistence, rolling-origin orchestration and independent holdout governance remain to be built. It does not fetch data, train a model, calibrate forecasts, provide live signals or connect to a broker. The scenario frequencies are explicitly marked NOT_CALIBRATED. The richer model stack, data ingestion, UI, walk-forward harness and paper observation pipeline remain future gates.


## 16. Forecast registration and temporal validation

`src/wi/forecast_validation.py` provides immutable forecast registration, separate outcome settlement events, SHA-256 tamper checks and a chronological out-of-sample evaluator. The evaluator purges training records whose outcome windows overlap the test boundary and defaults the embargo to the maximum registered target horizon. It compares model Brier score against a training-prevalence climatology baseline and a neutral 0.5 baseline. The event chain is verified for continuity. This is an in-memory validation primitive; durable append-only storage, rolling-origin evaluation, multiple-testing correction and independent locked-holdout governance remain required before any claim of predictive edge.


## 17. Multiple-testing and strategy-selection controls

`src/wi/quant_statistics.py` adds Benjamini-Hochberg false-discovery-rate correction, Holm-Bonferroni family-wise error control, moving-block bootstrap intervals for mean net returns and a finite-sample probabilistic Sharpe approximation. These tools are deliberately separate from the signal generator. They require point-in-time, net-of-cost observations and do not establish an exploitable edge by themselves. Correlated strategy trials, non-stationarity, overlapping labels and researcher degrees of freedom remain explicit threats; the correction method and hypothesis family must be preregistered.
