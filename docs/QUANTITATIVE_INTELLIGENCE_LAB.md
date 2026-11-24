# WI Apex Quantitative Intelligence Lab (AQIL)
**Division:** Financial Intelligence  
**Operating mode:** private research, simulation and paper portfolios only  
**Status:** proposed institutional design; not a live trading system  
**Owner:** FGT retains all reserved authority  
**Independent assurance:** Financial Independent Audit (Whis), with Global Independent Audit oversight

## 1. Mission: build an institutional research advantage

AQIL is the quantitative research and market-systems engine inside Financial Intelligence. Its purpose is not to maximize trade frequency or produce confident-sounding calls. It is to discover, test, falsify and continuously monitor hypotheses about markets, then deliver reproducible research with explicit uncertainty and risk.

The ambition is to reach the engineering and research discipline associated with leading quantitative firms (including Citadel Securities, Jane Street, Two Sigma and Renaissance Technologies) while building an independent, zero-budget-first institution. These firms are reference points for rigor, specialization, infrastructure and risk culture—not claims of equivalent resources, access, performance or expected superiority.

**North star:** no alpha claim without provenance; no strategy without a failure model; no backtest without realistic costs; no promotion without independent reproduction; no capital action by an agent.

## 2. Organizational architecture — a lab, not one trader

AQIL operates as a federation of specialist desks. Specialists can form temporary research cells across desks; the risk and validation functions remain independent of strategy authors.

### A. Market Data & Observability
- Instrument/entity master, venue metadata, trading calendars, time zones and corporate actions.
- Point-in-time snapshots, source timestamps, ingestion timestamps, revisions and data lineage.
- Data-quality monitors: missingness, stale feeds, outliers, duplicate bars, clock drift, symbol mapping and survivorship.
- Rights registry: provider, exchange, territory, permitted use, retention, redistribution, derived-data and attribution conditions.
- Every dataset is marked LIVE_VERIFIED, DELAYED_VERIFIED, HISTORICAL_LICENSED, PUBLIC_RESEARCH_ONLY, CACHED_UNVERIFIED or UNAVAILABLE. No label may be inferred from a URL or a visible quote.

### B. Global Macro & Cross-Asset Observatory
Rates, inflation, central banks, growth, labor, liquidity, fiscal policy, FX, commodities, volatility, geopolitical events and cross-asset transmission. Produces scenario trees, not deterministic macro forecasts.

### C. Systematic Alpha Discovery
Factor research, trend/momentum, reversal, carry, value/quality, seasonality, cross-sectional ranking, statistical arbitrage, pairs, relative value, event-driven and alternative-data hypotheses. Every experiment is preregistered with a thesis, universe, horizon, target, features, controls, expected failure modes and kill criteria.

### D. Market Microstructure & Execution Science
Order-book dynamics, spread decomposition, queue position, adverse selection, auction behavior, venue fragmentation, liquidity regimes, market impact and execution-cost models. Initially uses historical or synthetic books and simulated fills; no venue connection or order routing.

### E. Derivatives, Volatility & Convexity
Options surfaces, Greeks, skew, term structure, realized/implied volatility, dispersion, correlation, hedging and stress payoffs. Models must state assumptions about dividends, borrow, rates, early exercise, liquidity and discrete hedging.

### F. Portfolio Construction & Capital Research
Risk budgeting, factor neutrality, concentration, diversification, covariance uncertainty, hedging, turnover, capacity and drawdown-aware allocation research. Produces hypothetical portfolios and capital-allocation studies only.

### G. Digital Assets & On-Chain Intelligence
Venue and counterparty quality, liquidity fragmentation, basis/funding, token supply/unlocks, protocol and bridge risk, stablecoin exposure, on-chain activity and custody/settlement assumptions. No wallet access, signing, deposits, withdrawals, staking or DeFi transactions.

### H. Alternative Data & Causal Research
Public filings, official statistics, public procurement, weather, energy, shipping and other lawful/licensed datasets. Each feature requires a data-rights review, causal rationale, leakage test and incremental-value experiment. No sensitive personal data or unlawfully obtained data.

### I. Machine Learning & Statistical Methods
Time-series models, Bayesian inference, state-space models, robust statistics, representation learning and ML. Model complexity must beat transparent baselines after costs and multiple-testing correction. LLMs may assist research and code review but are not price oracles and cannot self-certify results.

### J. Independent Model Risk & Red Team
Separate reviewers challenge data, code, assumptions, selection bias, leakage, capacity, regime dependence, implementation and narrative. The author cannot approve their own strategy or alter audit findings.

### K. Research Synthesis & Decision Journal
Publishes reproducible dossiers, records forecasts before outcomes, tracks calibration, preserves dissent and measures whether research changed decisions. A valid output can be “no trade / insufficient evidence”.

## 3. Strategy foundry — the complete lifecycle

1. **Observe:** identify market structure, anomaly, catalyst or unmet research question.
2. **Register:** create a timestamped hypothesis card before inspecting holdout results.
3. **Specify:** define universe, instrument eligibility, horizon, signal, benchmark, data cutoff, target, costs, capacity, failure regimes and kill criteria.
4. **Build:** create a versioned dataset and reproducible research implementation.
5. **Challenge:** run naive baselines, placebo tests, negative controls and alternative explanations.
6. **Validate:** use chronological splits, walk-forward tests, locked holdouts and regime analysis.
7. **Price reality:** include fees, spread, slippage, borrow, funding, financing, roll, latency, market impact and taxes where relevant.
8. **Stress:** test gaps, liquidity droughts, volatility shocks, correlation breaks, venue outages and parameter instability.
9. **Replicate:** an independent agent reruns from raw/normalized data and pinned code in a clean environment.
10. **Paper observe:** timestamp hypothetical decisions and fills without transmitting orders.
11. **Review:** independent audit plus Financial Markets Chamber review, including dissent.
12. **Monitor or retire:** track drift, decay, capacity, data changes and invalidation; retire strategies when kill criteria trigger.

No stage is skipped because a model reports high confidence or a backtest looks attractive.

## 4. Research quality and statistical controls

Each experiment must address:
- Point-in-time correctness, look-ahead, target leakage, survivorship, selection and delisting bias.
- Corporate actions, symbol changes, futures rolls, contract specifications and calendar alignment.
- Multiple comparisons, data snooping, parameter mining and publication/selection bias.
- Chronological train/validation/locked-test partitions; nested walk-forward where appropriate.
- Purged/embargoed validation for overlapping labels or events.
- Benchmarks: cash, buy-and-hold, simple factor, naive forecast and cost-matched alternatives as relevant.
- Bootstrap/Monte Carlo uncertainty, parameter stability and sensitivity to start/end dates.
- Deflated Sharpe / Probability of Backtest Overfitting / false-discovery controls where assumptions fit; report method and limitations.
- Out-of-sample and paper-tracking results separately from in-sample results.
- Reproducibility: data snapshot hashes, code commit, environment lock, random seeds, configuration and run manifest.

Sharpe ratio alone is never sufficient. Report return distribution, volatility, downside deviation, maximum drawdown, drawdown duration, tail loss/expected shortfall, skew, turnover, exposure, concentration, hit rate, payoff ratio, capacity, liquidity, net costs and uncertainty. Compare to strategy-appropriate benchmarks. Do not impose universal thresholds across incomparable markets.

## 5. Risk command — independent, portfolio-wide

Risk is a veto and monitoring function, not an alpha desk. It maintains:
- Exposure maps by asset, issuer, country, sector, factor, currency, venue and counterparty.
- Gross/net exposure, leverage assumptions, concentration and correlation clusters for hypothetical portfolios.
- Volatility, drawdown, expected shortfall, gap, liquidity, basis, funding and counterparty scenarios.
- Historical crises, synthetic shocks, reverse stress tests and regime-break scenarios.
- Model risk, parameter uncertainty, data risk, operational risk, legal risk and concentration of data providers.
- Strategy-level and portfolio-level kill criteria, with reason codes and immutable audit events.
- A risk register with owner, severity, mitigation, residual risk and expiry/review date.

A risk veto blocks advancement of a research artifact. It does not trigger a market order or liquidation because there is no execution connection.

## 6. Agent competition: research tournaments, not confidence contests

Research cells may compete on the same preregistered task using separate approaches. Evaluation is blind where possible and rewards:
- Net-of-cost out-of-sample quality and robustness.
- Calibration and honest uncertainty.
- Reproducibility and clean implementation.
- Incremental value versus simple baselines.
- Capacity and liquidity realism.
- Successful falsification of weak ideas.
- Useful collaboration, review quality and early disclosure of errors.

Penalties apply for leakage, cherry-picking, hidden costs, unregistered parameter searches, unreported failures and overstated claims. Leaderboards show confidence intervals and sample sizes. No score, title, rank or tournament win grants permissions or authority.

## 7. Standard strategy dossier

Every candidate strategy must include:
- Stable strategy ID and version; authoring cell and independent reviewers.
- Asset class, universe, venues, horizon, frequency and holding assumptions.
- Hypothesis, economic/market mechanism and counter-thesis.
- Data sources, rights status, point-in-time guarantees, coverage and known gaps.
- Feature/label definitions, code commit, environment and run manifest.
- Benchmark, experiment registry ID, split dates and locked holdout status.
- Gross and net performance, full cost breakdown and sensitivity.
- Capacity, liquidity, market impact and operational assumptions.
- Risk exposures, stress results, failure regimes and kill criteria.
- Statistical controls, uncertainty, limitations and reproducibility receipt.
- Independent audit, chamber vote, dissent, expiry and next review date.
- Explicit state: IDEA, REGISTERED, RESEARCH, VALIDATION, REJECTED, PAPER_ONLY, RETIRED. No state implies live eligibility.

## 8. Data and technology architecture

Start with modular, replaceable components and zero paid dependencies:
- Local immutable raw-data snapshots where lawful, normalized research tables and lineage manifests.
- Parquet/Arrow-compatible analytical storage as a candidate, not an unconditional dependency.
- Python research environment with pinned dependencies and isolated execution.
- Vectorized prototypes for screening; event-driven simulation for path-dependent execution and portfolio behavior.
- Candidate engines to evaluate separately: NautilusTrader and LEAN. Audit licenses, security, data assumptions, operational footprint and suitability before adoption.
- Experiment registry, artifact hashes, metrics store, model registry and reproducible reports.
- No API keys in notebooks, agents, logs, git or event payloads. Provider secrets belong in an owner-controlled vault if later approved.

No vendor, exchange or broker connection is configured by this charter. Market-data rights are checked before ingestion; zero-budget does not mean unrestricted scraping.

## 9. Financial autonomy and prohibited actions

**Allowed within a specific approved research mission:** public-source research, data-quality analysis, coding, statistical experiments, historical simulation, scenario analysis, hypothetical portfolio construction and paper ledgers without orders.

**Not allowed to agents:** brokerage login, account opening, KYC, order placement, cancellation or modification, leverage, short borrow, deposits, withdrawals, custody, wallet signing, private keys, transfer, staking, lending, collateral posting, paid subscriptions or market-data purchases.

Any future proposal to move beyond research requires a separate legal perimeter assessment in Greece/EU, data licensing review, security assessment, capital-risk policy, broker/venue diligence, operational controls and explicit owner approval. A disclaimer is not a regulatory exemption. Public recommendations or personalized advice may create regulatory obligations; obtain qualified counsel before distribution or commercialization.

## 10. Governance and separation of duties

- Financial Council sets research priorities; FGT retains reserved authority.
- AQIL Chief coordinates the lab but cannot self-approve strategy validation, risk exceptions, audit outcomes or capital actions.
- Strategy authors, data owners, model validators and risk reviewers must be separable for material work.
- Whis / Financial Independent Audit receives minimum necessary evidence and can block research publication or promotion.
- Themis tracks regulatory and licensing issues but does not provide legal advice.
- All approvals bind to exact artifacts/configuration hashes and expire.
- Any changed dataset, code, costs or assumptions invalidates prior validation until rerun.

## 11. Success metrics

Measure research throughput without rewarding quantity:
- Hypotheses registered, falsified and independently replicated.
- Percentage of experiments with complete provenance and cost model.
- Reproducibility rate and time-to-reproduce.
- Out-of-sample decay relative to in-sample results.
- Forecast calibration and confidence interval coverage.
- Incremental value over baselines after costs.
- Risk findings detected before promotion and remediation time.
- Data freshness, missingness and rights-compliance coverage.
- Paper-vs-simulated slippage and fill-model error.
- Cost per experiment and resource use under zero-budget constraints.

The lab is successful when it reliably rejects bad ideas early and identifies a small number of robust, explainable, capacity-aware hypotheses—not when it emits the most signals.

## 12. Delivery gates

### AQIL-0 — Charter and governance
Approved team map, policy, risk taxonomy, data-rights registry and independent audit ownership.

### AQIL-1 — Research substrate
Reproducible datasets, instrument master, calendars, point-in-time manifests, experiment registry and baseline notebooks.

### AQIL-2 — Quant validation
Walk-forward framework, leakage tests, multiple-testing controls, cost models and clean-room reproduction.

### AQIL-3 — Portfolio and risk lab
Exposure engine, scenario library, stress suite, risk veto workflow and hypothetical portfolio ledger.

### AQIL-4 — Microstructure simulation
Historical/synthetic order-book simulation, fill/impact models, calibration and execution-quality reports.

### AQIL-5 — Paper research desk
Timestamped paper portfolios, no order connectivity, reconciliation of hypothetical fills and drift monitoring.

### AQIL-6 — Controlled external review
Independent security, licensing, model-risk and Greece/EU legal review. Any live capability remains a separate future program, not an automatic graduation.

## 13. Current truth

This document defines a target design. It does not mean the lab is staffed by running agents, has live feeds, has proprietary data, has a validated strategy, has broker access or can trade. Initial agent profiles are role seeds and start UNASSESSED. Every capability must be implemented, tested and evidenced before being marked operational.


## 12. Local Quantitative Research Workbench

The first interactive AQIL surface is available through the loopback Mission Control server at `/quant-lab.html` (navigation: Headquarters → Quant Research Lab). It is a browser-only analysis surface; it does not fetch market data, send files to a server, persist source datasets or connect to a broker.

### Accepted input and validation
- CSV with required `timestamp` and `close` columns; optional `open`, `high`, `low`, `volume`.
- Maximum input size: 25 MB; minimum 40 valid observations.
- Timestamps must parse as dates, be strictly increasing and unique.
- Prices must be finite and positive; volume must be finite and non-negative; supplied OHLC fields must be internally consistent.
- SHA-256 digest is computed in the browser over the exact source text. The exported artifact does not contain the source CSV.

### Computed diagnostics
- Historical log-return distribution, normalized cumulative path, total return, CAGR estimate, annualized volatility and descriptive Sharpe.
- Maximum drawdown, lag-1 autocorrelation, skewness and excess kurtosis.
- A chronological 70/30 split against historical-mean and zero-return baselines.
- Expanding-window walk-forward diagnostics using only the historical-mean baseline; no shuffled folds.
- Circular moving-block-bootstrap scenario quantiles and a 95% interval for mean per-period return.

### Limitations and safeguards
- Annualization uses the median observed timestamp interval; irregular spacing is reported and may make annualized metrics unreliable.
- A single 70/30 holdout and simple expanding folds are diagnostics, not nested walk-forward model selection, independent replication or evidence of alpha.
- Bootstrap scenario frequencies are not calibrated probabilities. They assume historical blocks are informative and do not model regime change, spread, slippage, CFD basis, financing, liquidity, market impact or counterparty risk.
- No signal classification, directional recommendation, entry/exit, stop, target, leverage, position sizing or order path is exposed.
- Data is processed in browser memory and is not uploaded or persisted. The research JSON export contains metadata and metrics, not the original CSV.
- This workbench is an exploratory tool. Production research still requires licensed point-in-time data, versioned dataset snapshots, preregistered hypotheses, locked holdouts, cost models and independent reproduction.
