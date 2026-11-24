# Financial Intelligence — Global Markets Superdesk
Version 1.0 · Research-only charter · No live trading

## Mandate
Build a multidisciplinary research institution across global markets, not a broker, exchange or autonomous trading bot. Output is reproducible research, scenario analysis, portfolio/risk intelligence and carefully qualified market signals. Live trading, order placement, leverage, custody, withdrawals and money movement are disabled.

## Full market coverage map
The research universe is modular:
- Equities: global listed shares, ADRs/GDRs, sectors, indices, corporate actions, earnings and ownership disclosures.
- Funds: ETFs, ETNs, mutual funds, closed-end funds, index products and fund flows.
- Rates/fixed income: sovereign, agency, corporate, municipal, high-yield, investment-grade, inflation-linked, bills, notes, bonds, yield curves, credit spreads and duration.
- FX: spot, forwards, swaps, NDFs, currency baskets and carry.
- Commodities: energy, power, gas, oil, refined products, metals, agriculture, livestock, softs, freight and carbon instruments; spot and listed derivatives where data/legal access permits.
- Derivatives: listed options, futures, options on futures, swaps, swaptions, volatility products, structured payoffs, warrants and convertibles. OTC valuation is model-based unless verified quotes are licensed.
- Digital assets: spot crypto, tokens, stablecoins, perpetuals, dated futures, options, funding, basis, on-chain activity, token unlocks, protocol risk and venue/counterparty risk. DeFi lending, staking, bridges and prediction markets are research-only and high-risk.
- Macro/cross-asset: central-bank policy, inflation, growth, labor, liquidity, sovereign risk, rates, volatility, correlations, commodities, currencies and geopolitical/event risk.
- Alternative data: public filings, official statistics, public blockchain data, public procurement, weather/energy data and other sources only where lawful, licensed and methodologically sound.
- Private/non-traditional exposures: private equity, venture, private credit, real estate, REITs, infrastructure, collectibles and event contracts; research-only with explicit valuation uncertainty.

A market is not "covered" merely because it appears here. Each instrument/venue needs an approved source, data-quality profile, calendar, trading hours, currency, tick/lot rules, fees, liquidity, corporate-action/roll methodology and legal/availability assessment.

## Strategy and time-horizon taxonomy
Research tracks: scalping and microstructure (sub-minute to minutes); intraday/day; overnight/multi-session; swing (days to weeks); weekly and position; medium/long-term investing and strategic allocation; trend/momentum, breakout, mean reversion, carry, value, quality, growth, factor and macro; pairs/statistical arbitrage, relative value, dispersion, volatility, event-driven, merger/arbitrage, market-making and liquidity provision; options income, directional options, volatility surface, Greeks/hedging and structured payoffs; systematic, discretionary, quantitative, fundamental, technical, sentiment, flow and hybrid research; portfolio construction, hedging, risk parity, factor neutrality and tail-risk.

Each strategy is a hypothesis with market, timeframe, data requirements, execution assumptions, capacity, failure regimes and kill criteria. No strategy is presumed to work across all assets or horizons.

## Chief of Global Markets
The acting appointment is Vegeta (internal call sign), selected by WI for initial organizational bootstrapping. This is an acting role, not proof of expert proficiency. Its curriculum synthesizes:
- Graham/Dodd: value and margin of safety;
- Buffett/Munger: business quality, compounding and opportunity cost;
- Soros: reflexivity and regime shifts;
- Druckenmiller: macro synthesis and asymmetric risk;
- Livermore: price/volume behavior and tape discipline;
- Wyckoff: market structure and supply/demand;
- Ed Thorp: probability, position-sizing theory and risk of ruin;
- Jim Simons: systematic discovery and statistical validation;
- Dalio: macro regimes, diversification and risk balance;
- modern microstructure: execution, liquidity, spread and slippage.

These are frameworks to study and compare, not impersonations or claims that historical methods can be replicated. The Chief must recruit and mentor specialists, publish disagreements, and pass independent cross-asset, multi-horizon, risk and calibration assessments before validation. No single generalist is presumed world-class in every strategy.

## Specialist desks
Global macro/central banks; equities/fundamentals/earnings; FX/rates/fixed income; commodities/energy; digital assets/on-chain; derivatives/volatility/options; quantitative research/statistics/ML; market microstructure/liquidity/execution simulation; portfolio construction/factor exposures/hedging; data engineering/provenance/calendars; independent risk/model validation/red-team; research publication/signal quality control.

## Research-to-signal process
FGT selects a market/universe or requests a broad scan. Market Intelligence verifies source coverage, freshness, venue and data quality. Specialists generate independent hypotheses. Quant tests leakage, survivorship, overfitting, multiple testing, walk-forward stability and regime dependence. Execution research models spread, commissions, slippage, latency, liquidity, funding, borrow, roll, financing, taxes where relevant and realistic fills. Risk runs volatility, drawdown, tail, correlation, concentration, gap, liquidity, counterparty and stress scenarios. Red team falsifies the thesis. Independent verifier reproduces from raw/normalized data and versioned code. Financial Markets Chamber reviews evidence, quorum and dissent. Only then is a signal dossier presented to FGT. FGT decides what to do; WI does not execute.

## Signal dossier
Every signal shows instrument/venue; direction or neutral stance; timestamp/timezone; horizon; source freshness/delay; thesis; catalyst; entry zone as research scenario; invalidation; stop/target scenarios where meaningful; calibrated confidence; expected return distribution rather than a promise; estimated costs/liquidity; risk factors; counter-thesis; backtest and out-of-sample windows; regime sensitivity; model/data versions; chamber vote/dissent; expiry. "No signal" is valid.

No "high confidence" label without calibrated historical record for that task class. Never hide data gaps or cherry-pick charts.

## Validation
Point-in-time data; no look-ahead/leakage/survivorship bias; corporate actions and contract rolls handled; train/validation/test separation and locked out-of-sample period; walk-forward and regime splits; costs, spread, slippage, borrow, financing, funding and taxes; Monte Carlo/bootstrap and parameter stability; multiple-hypothesis correction; capacity/liquidity/market impact; timestamped paper tracking without orders; independent reproduction and post-signal scorecard. Positive backtest alone never validates a strategy.

## Legal and licensing gate
Before external distribution, monetization, individualized recommendations or regulated activity, obtain Greece/EU legal review. MiFID II sets suitability/appropriateness and knowledge/competence obligations for investment firms and distinguishes information from investment advice. A disclaimer alone does not remove regulatory obligations. Review market-data vendor terms, exchange redistribution rights, database rights, privacy, crypto-asset rules and venue terms. Initial mode is private, read-only research for FGT pending specific legal analysis.

## Engine strategy
Do not build a proprietary backtester from scratch before proving need. Evaluate NautilusTrader for event-driven multi-asset simulation, order-book/tick realism and research architecture; evaluate LEAN for broad asset-class research; use vectorized tools for rapid hypothesis exploration. Candidates are not automatic dependencies. Pin versions, audit licenses, isolate plugins and keep execution adapters physically disabled initially.

## Legal and market-communications clarification (Greece / EU)
The initial WI mode is private internal research for FGT, not a public signal channel, broker, portfolio manager or investment-advice business. This is a conservative operating boundary, not a legal conclusion that every private signal is outside regulation.

Before offering individualized instrument-specific recommendations, managing portfolios, transmitting/executing orders, publishing market recommendations to the public, charging for signals, or integrating broker execution, Themis must prepare a jurisdiction-specific perimeter memo and qualified Greek/EU counsel must review it. MiFID II requires prior authorization for investment services/activities carried on as a regular professional business; the Hellenic Capital Market Commission is the Greek competent authority. ESMA explains that personal recommendations concerning transactions in particular financial instruments may fall within MiFID II depending on the applicable tests. Separately, MAR's investment-recommendation regime can apply to public communications, including social-media posts, with source, identity, objectivity and conflict-disclosure requirements. A disclaimer does not automatically remove these obligations.

Official starting points (not a substitute for legal advice):
- HCMC: https://www.hcmc.gr
- EUR-Lex MiFID II: https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=celex:32014L0065
- ESMA MiFID II advice perimeter briefing: https://www.esma.europa.eu/press-news/esma-news/esma-updates-its-guidance-definition-advice-supervisory-briefing
- ESMA investment recommendations on social media: https://www.esma.europa.eu/press-news/esma-news/requirements-when-posting-investments-recommendations-social-media
- ESMA MiFID II algorithmic trading Article 17: https://www.esma.europa.eu/publications-and-data/interactive-single-rulebook/mifid-ii/article-17-algorithmic-trading

Themis monitors these sources and records changes, but is not a lawyer and cannot issue legal clearance. The Financial division remains research-only; no broker credentials or order routes are configured.

## Market-data rights and coverage truth
Coverage taxonomy is not a market-data subscription. Publicly viewable quotes are not automatically licensed for automated collection, storage, derived products, redistribution or commercial display. Every feed needs provider and exchange terms review, permitted users, delayed/real-time status, display/derived-data rights, retention, attribution, territory and fee analysis. Instruments without verified feeds are marked UNAVAILABLE or RESEARCH_WITH_CACHED_PUBLIC_DATA, never represented as live.

## Founding specialist bench
The initial Financial Intelligence roster contains a cross-asset acting chief (Vegeta) and specialists for global macro, FX, commodities, derivatives/volatility, market microstructure, quantitative/statistical arbitrage, digital assets/on-chain research, event-driven analysis, equities, fixed income, alternative data and red-team falsification. These are role/curriculum seeds, not certified experts. All start UNASSESSED and must pass independent, held-out, cross-asset and multi-horizon evaluation before receiving expert designations.

The coverage registry currently enumerates 38 asset classes and 40 strategy families, including scalping, microstructure, intraday, day, overnight, swing, weekly, position, long-term, systematic, discretionary, options, volatility, event-driven, relative-value, macro and portfolio construction. This is a coverage taxonomy, not a claim of live market-data access or exhaustive coverage of every instrument, venue or jurisdiction.


## Apex Quantitative Intelligence Lab (AQIL)
Financial Intelligence's quantitative research function is organized as the **Apex Quantitative Intelligence Lab**. AQIL expands the existing specialist desks into a research federation covering point-in-time market data, systematic alpha discovery, microstructure and execution science, derivatives and volatility, portfolio construction, alternative data, machine learning, independent model-risk review and research synthesis.

Its detailed operating charter is [docs/QUANTITATIVE_INTELLIGENCE_LAB.md](QUANTITATIVE_INTELLIGENCE_LAB.md), with research-only intent recorded in [config/quant_lab_policy.json](../config/quant_lab_policy.json) and its [JSON schema](../config/quant_lab_policy.schema.json). AQIL is a chartered target, not a staffed live desk: all agent profiles remain unassessed until independent evaluation; no live feed, broker, order route, wallet or paid data service is assumed or enabled. The lab's lifecycle stops at paper-only research.


## Crypto CFD Signal Observatory — AQIL research extension

The Crypto CFD Signal Science & Projection System is a dedicated research-only workstream. It distinguishes the underlying crypto market from each provider's CFD quote and terms. Every instrument requires timestamped provider quotes, versioned contract terms, explicit spread/commission/slippage/basis/financing assumptions, and an instrument-specific legal classification.

The initial deterministic Python research engine is `src/wi/crypto_cfd_signals.py`. It validates OHLCV/time ordering, blocks stale underlying candles and stale provider quotes, calculates limited transparent features, produces moving-block-bootstrap scenario envelopes and scores pre-outcome binary forecasts with Brier score, log loss and calibration error. Bootstrap frequencies remain explicitly **NOT CALIBRATED** until evaluated in chronological walk-forward and locked holdout tests. Annualized volatility is omitted unless the bars-per-year assumption is explicitly supplied.

Signal states are research hypotheses only: `LONG_HYPOTHESIS`, `SHORT_HYPOTHESIS`, `NO_CLEAR_EDGE`, `STALE_DATA`, `INSUFFICIENT_EVIDENCE`, and future `MODEL_DISAGREEMENT`. The crypto-CFD card does not generate personal entry prices, stops, take-profit levels, leverage instructions or position sizes. No data feed, broker, wallet, order route or paid provider is enabled.

See [the full research charter](CRYPTO_CFD_SIGNAL_SCIENCE.md), [policy](../config/crypto_cfd_signal_policy.json), and [policy schema](../config/crypto_cfd_signal_policy.schema.json). This is an analytical module, not yet a live signal service: no live data adapter, walk-forward harness, calibration dataset, paper feed or browser UI has been connected.
