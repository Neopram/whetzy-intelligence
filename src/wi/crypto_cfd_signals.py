"""Scientific, research-only projections for crypto CFD reference instruments.

This module produces historical-bootstrap scenario frequencies, never calibrated
probabilities or trading instructions. It has no broker, wallet, order or capital API.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import math
import random
from statistics import mean, stdev
from typing import Iterable, Sequence


@dataclass(frozen=True)
class Candle:
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class CFDContract:
    underlying_symbol: str
    provider_symbol: str
    quote_currency: str
    quote_source: str
    quote_asof: str
    underlying_reference_asof: str
    terms_ref: str
    provider_quote_price: float
    underlying_reference_price: float
    spread_bps_round_trip: float
    commission_bps_round_trip: float
    slippage_bps_round_trip: float
    overnight_financing_bps_per_day: float
    provider_basis_bps: float = 0.0
    margin_rate: float | None = None

    def validate(self, *, as_of: str | None = None) -> None:
        required = (self.underlying_symbol, self.provider_symbol, self.quote_currency,
                    self.quote_source, self.quote_asof, self.underlying_reference_asof, self.terms_ref)
        if any(not isinstance(value, str) or not value.strip() for value in required):
            raise ValueError("CFD identity, quote provenance and contract terms are required")
        quote_time = _parse_time(self.quote_asof)
        reference_time = _parse_time(self.underlying_reference_asof)
        cutoff = _parse_time(as_of) if as_of is not None else datetime.now(timezone.utc)
        if quote_time > cutoff or reference_time > cutoff:
            raise ValueError("Provider and underlying reference timestamps cannot be after the research as-of time")
        prices = (self.provider_quote_price, self.underlying_reference_price)
        if any(not math.isfinite(value) or value <= 0 for value in prices):
            raise ValueError("Timestamped provider and underlying reference prices must be positive and finite")
        costs = (self.spread_bps_round_trip, self.commission_bps_round_trip,
                 self.slippage_bps_round_trip, self.overnight_financing_bps_per_day,
                 self.provider_basis_bps)
        if any(not math.isfinite(value) or value < 0 for value in costs):
            raise ValueError("CFD costs and absolute provider basis must be finite and non-negative")
        if self.margin_rate is not None and (
            not math.isfinite(self.margin_rate) or not 0 < self.margin_rate <= 1
        ):
            raise ValueError("margin_rate must be a fraction in (0, 1]; it is metadata only")


def _parse_time(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Timestamp is required")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Timestamp must be ISO-8601") from None
    if result.tzinfo is None:
        raise ValueError("Timestamp must include a timezone")
    return result.astimezone(timezone.utc)


def validate_candles(candles: Sequence[Candle], *, as_of: str) -> list[Candle]:
    cutoff = _parse_time(as_of)
    if len(candles) < 2:
        raise ValueError("At least two candles are required")
    previous = None
    clean: list[Candle] = []
    for candle in candles:
        timestamp = _parse_time(candle.timestamp)
        if timestamp > cutoff:
            raise ValueError("Future candle detected; look-ahead data is prohibited")
        if previous is not None and timestamp <= previous:
            raise ValueError("Candles must have unique, strictly increasing timestamps")
        values = (candle.open, candle.high, candle.low, candle.close, candle.volume)
        if any(not math.isfinite(value) for value in values):
            raise ValueError("Candle values must be finite")
        if min(candle.open, candle.high, candle.low, candle.close) <= 0 or candle.volume < 0:
            raise ValueError("Prices must be positive and volume non-negative")
        if candle.high < max(candle.open, candle.close, candle.low):
            raise ValueError("Candle high is inconsistent with OHLC values")
        if candle.low > min(candle.open, candle.close, candle.high):
            raise ValueError("Candle low is inconsistent with OHLC values")
        clean.append(candle)
        previous = timestamp
    return clean


def _log_returns(closes: Sequence[float]) -> list[float]:
    return [math.log(current / previous) for previous, current in zip(closes, closes[1:])]


def _percentile(values: Sequence[float], probability: float) -> float:
    if not values or not 0 <= probability <= 1:
        raise ValueError("Percentile requires values and probability in [0, 1]")
    ordered = sorted(values)
    position = probability * (len(ordered) - 1)
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def _rsi(closes: Sequence[float], period: int = 14) -> float | None:
    if len(closes) <= period:
        return None
    changes = [current - previous for previous, current in zip(closes, closes[1:])]
    gains = [max(change, 0.0) for change in changes[-period:]]
    losses = [max(-change, 0.0) for change in changes[-period:]]
    avg_gain = mean(gains)
    avg_loss = mean(losses)
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


def _ewma_volatility(returns: Sequence[float], decay: float = 0.94) -> float:
    if not returns:
        return 0.0
    center = mean(returns)
    variance = 0.0
    for value in returns:
        variance = decay * variance + (1.0 - decay) * (value - center) ** 2
    return math.sqrt(max(variance, 0.0))


def block_bootstrap_projection(
    closes: Sequence[float], *, horizon_bars: int, paths: int = 5000,
    block_size: int = 5, seed: int = 17, prior_strength: float = 120.0,
) -> dict:
    """Create conditional historical scenario frequencies using a moving-block bootstrap.

    Returns are centered before resampling and a shrunk historical drift is added back.
    The output is not a calibrated forecast until separately evaluated walk-forward.
    """
    if horizon_bars < 1 or paths < 100 or block_size < 1 or prior_strength < 0:
        raise ValueError("Invalid projection parameters")
    returns = _log_returns(closes)
    if len(returns) < 30:
        raise ValueError("At least 31 closes are required for bootstrap research")
    historical_mean = mean(returns)
    shrunk_drift = historical_mean * len(returns) / (len(returns) + prior_strength)
    centered = [value - historical_mean for value in returns]
    rng = random.Random(seed)
    scenarios: list[float] = []
    for _ in range(paths):
        path: list[float] = []
        while len(path) < horizon_bars:
            start = rng.randrange(0, len(centered))
            for offset in range(block_size):
                path.append(centered[(start + offset) % len(centered)] + shrunk_drift)
                if len(path) == horizon_bars:
                    break
        scenarios.append(sum(path))
    positive = sum(value > 0 for value in scenarios)
    negative = sum(value < 0 for value in scenarios)
    flat = paths - positive - negative
    lower_tail = [value for value in scenarios if value <= _percentile(scenarios, 0.05)]
    return {
        "paths": paths,
        "horizon_bars": horizon_bars,
        "block_size": block_size,
        "seed": seed,
        "historical_return_observations": len(returns),
        "shrunk_drift_per_bar": shrunk_drift,
        "scenario_frequency_up": positive / paths,
        "scenario_frequency_down": negative / paths,
        "scenario_frequency_flat": flat / paths,
        "expected_log_return": mean(scenarios),
        "q05_log_return": _percentile(scenarios, 0.05),
        "q50_log_return": _percentile(scenarios, 0.50),
        "q95_log_return": _percentile(scenarios, 0.95),
        "expected_shortfall_95_log_return": mean(lower_tail) if lower_tail else None,
        "calibration_status": "NOT_CALIBRATED_WALK_FORWARD_REQUIRED",
        "interpretation": "Historical-bootstrap scenario frequencies, not objective probabilities or price targets.",
    }


def evaluate_binary_forecasts(probabilities: Sequence[float], outcomes: Sequence[int],
                              *, bins: int = 10) -> dict:
    """Evaluate pre-registered binary forecasts; outcomes must be 0 or 1."""
    if len(probabilities) != len(outcomes) or not probabilities:
        raise ValueError("Forecasts and outcomes must have equal non-zero length")
    if bins < 2:
        raise ValueError("At least two calibration bins are required")
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p in probabilities):
        raise ValueError("Probabilities must be finite and in [0, 1]")
    if any(outcome not in (0, 1) for outcome in outcomes):
        raise ValueError("Binary outcomes must be 0 or 1")
    brier = mean((p - y) ** 2 for p, y in zip(probabilities, outcomes))
    epsilon = 1e-12
    log_loss = -mean(y * math.log(max(p, epsilon)) + (1-y) * math.log(max(1-p, epsilon))
                     for p, y in zip(probabilities, outcomes))
    ece = 0.0
    bin_rows = []
    for index in range(bins):
        lower = index / bins
        upper = (index + 1) / bins
        selected = [(p, y) for p, y in zip(probabilities, outcomes)
                    if lower <= p < upper or (index == bins - 1 and p == 1)]
        if selected:
            avg_probability = mean(p for p, _ in selected)
            observed_frequency = mean(y for _, y in selected)
            ece += len(selected) / len(probabilities) * abs(avg_probability - observed_frequency)
            bin_rows.append({"lower": lower, "upper": upper, "count": len(selected),
                             "mean_forecast": avg_probability, "observed_frequency": observed_frequency})
    return {"count": len(probabilities), "brier_score": brier, "log_loss": log_loss,
            "expected_calibration_error": ece, "bins": bin_rows}


def build_crypto_cfd_signal(
    candles: Sequence[Candle], contract: CFDContract, *, as_of: str,
    horizon_bars: int, holding_days: float, max_data_age_seconds: int = 300,
    minimum_history: int = 60, minimum_edge_frequency: float = 0.60,
    paths: int = 5000, seed: int = 17, bars_per_year: int | None = None,
    max_quote_age_seconds: int = 300, max_quote_skew_seconds: int = 5,
) -> dict:
    """Build a non-personalized research card. Never emits entry, stop, size or order."""
    cutoff = _parse_time(as_of)
    contract.validate(as_of=cutoff.isoformat())
    clean = validate_candles(candles, as_of=cutoff.isoformat())
    if holding_days < 0 or not math.isfinite(holding_days):
        raise ValueError("holding_days must be finite and non-negative")
    if bars_per_year is not None and (
        isinstance(bars_per_year, bool) or not isinstance(bars_per_year, int) or bars_per_year <= 0
    ):
        raise ValueError("bars_per_year must be a positive integer assumption")
    if not 0.5 < minimum_edge_frequency < 1:
        raise ValueError("minimum_edge_frequency must be between 0.5 and 1")
    latest_time = _parse_time(clean[-1].timestamp)
    quote_time = _parse_time(contract.quote_asof)
    reference_time = _parse_time(contract.underlying_reference_asof)
    age_seconds = (cutoff - latest_time).total_seconds()
    quote_age_seconds = (cutoff - quote_time).total_seconds()
    reference_age_seconds = (cutoff - reference_time).total_seconds()
    quote_skew_seconds = abs((quote_time - reference_time).total_seconds())
    if min(max_data_age_seconds, max_quote_age_seconds, max_quote_skew_seconds) < 0:
        raise ValueError("Freshness and quote-skew limits must be non-negative")
    if quote_skew_seconds > max_quote_skew_seconds:
        status = "UNSYNCED_QUOTES"
    elif age_seconds > max_data_age_seconds or quote_age_seconds > max_quote_age_seconds or reference_age_seconds > max_quote_age_seconds:
        status = "STALE_DATA"
    elif len(clean) < minimum_history:
        status = "INSUFFICIENT_HISTORY"
    else:
        status = "RESEARCH_ONLY"
    if status != "RESEARCH_ONLY":
        return {
            "status": status,
            "signal_classification": "UNAVAILABLE",
            "instrument": contract.provider_symbol,
            "underlying": contract.underlying_symbol,
            "as_of": cutoff.isoformat(),
            "source_candle_asof": clean[-1].timestamp,
            "data_age_seconds": age_seconds,
            "provider_quote_asof": contract.quote_asof,
            "provider_quote_age_seconds": quote_age_seconds,
        "underlying_reference_age_seconds": reference_age_seconds,
        "quote_skew_seconds": quote_skew_seconds,
            "underlying_reference_age_seconds": reference_age_seconds,
            "quote_skew_seconds": quote_skew_seconds,
            "reason": "Stale, unsynchronized or insufficient data suppresses all scenario projections.",
            "projection": None,
            "execution_enabled": False,
            "personalized_advice": False,
        }
    closes = [candle.close for candle in clean]
    returns = _log_returns(closes)
    if len(returns) < 30:
        return {"status": "INSUFFICIENT_HISTORY", "instrument": contract.provider_symbol,
                "underlying": contract.underlying_symbol, "reason": "At least 31 closes are required.",
                "execution_enabled": False}
    projection = block_bootstrap_projection(closes, horizon_bars=horizon_bars, paths=paths, seed=seed)
    observed_basis_bps = abs(math.log(contract.provider_quote_price / contract.underlying_reference_price)) * 10000.0
    effective_basis_bps = max(contract.provider_basis_bps, observed_basis_bps)
    total_cost_bps = (
        contract.spread_bps_round_trip + contract.commission_bps_round_trip
        + contract.slippage_bps_round_trip + effective_basis_bps
        + contract.overnight_financing_bps_per_day * holding_days
    )
    cost_log_return = math.log1p(total_cost_bps / 10000.0)
    # Bootstrap quantiles are log returns. The expected scenario return is reduced by the
    # conservative round-trip cost assumption; this is a model input, not a provider quote.
    net_expected_log_return = projection["expected_log_return"] - cost_log_return
    short_expected_log_return = -projection["expected_log_return"] - cost_log_return
    gross_up_frequency = projection["scenario_frequency_up"]
    gross_down_frequency = projection["scenario_frequency_down"]
    # Recreate seeded scenarios to count the fraction clearing round-trip costs.
    distribution = _scenario_values(closes, horizon_bars=horizon_bars, paths=paths, seed=seed)
    long_frequency = sum(value > cost_log_return for value in distribution) / paths
    short_frequency = sum(value < -cost_log_return for value in distribution) / paths
    if status != "RESEARCH_ONLY":
        bias = "UNAVAILABLE"
        status_reason = "Data freshness or sample-size gate failed."
    elif long_frequency >= minimum_edge_frequency and net_expected_log_return > 0:
        bias = "LONG_HYPOTHESIS"
        status_reason = "Historical scenarios clear the configured cost hurdle; independent validation remains mandatory."
    elif short_frequency >= minimum_edge_frequency and short_expected_log_return > 0:
        bias = "SHORT_HYPOTHESIS"
        status_reason = "Historical scenarios clear the configured cost hurdle; independent validation remains mandatory."
    else:
        bias = "NO_CLEAR_EDGE"
        status_reason = "Evidence does not clear the configured cost hurdle."
    latest_close = closes[-1]
    q05 = latest_close * math.exp(projection["q05_log_return"])
    q50 = latest_close * math.exp(projection["q50_log_return"])
    q95 = latest_close * math.exp(projection["q95_log_return"])
    annualized_vol = (_ewma_volatility(returns) * math.sqrt(bars_per_year)
                      if bars_per_year is not None and bars_per_year > 0 else None)
    recent_momentum = math.exp(sum(returns[-min(20, len(returns)):])) - 1.0
    rsi = _rsi(closes)
    return {
        "status": status,
        "status_reason": status_reason if status == "RESEARCH_ONLY" else "Data freshness or sample-size gate failed.",
        "signal_classification": bias,
        "instrument": contract.provider_symbol,
        "underlying": contract.underlying_symbol,
        "quote_currency": contract.quote_currency,
        "as_of": cutoff.isoformat(),
        "quote_source": contract.quote_source,
        "provider_quote_price": contract.provider_quote_price,
        "underlying_reference_price": contract.underlying_reference_price,
        "observed_absolute_basis_bps": observed_basis_bps,
        "quote_asof": contract.quote_asof,
        "source_candle_asof": clean[-1].timestamp,
        "data_age_seconds": age_seconds,
        "provider_quote_age_seconds": quote_age_seconds,
        "bars": len(clean),
        "horizon_bars": horizon_bars,
        "holding_days_assumption": holding_days,
        "features": {"rsi_14": rsi, "momentum_20_bar": recent_momentum,
                     "ewma_volatility_per_bar": _ewma_volatility(returns),
                     "annualized_volatility_assumption": annualized_vol,
                     "annualization_status": "EXPLICIT_BARS_PER_YEAR_REQUIRED" if bars_per_year is None else "ASSUMPTION_SUPPLIED"},
        "projection": projection,
        "price_scenarios": {"q05": q05, "median": q50, "q95": q95,
                            "warning": "Conditional scenario envelope, not a guaranteed range or target."},
        "net_expected_log_return_by_direction": {
            "long_after_cost": net_expected_log_return,
            "short_after_cost": short_expected_log_return,
        },
        "cost_model": {
            "spread_bps_round_trip": contract.spread_bps_round_trip,
            "commission_bps_round_trip": contract.commission_bps_round_trip,
            "slippage_bps_round_trip": contract.slippage_bps_round_trip,
            "provider_basis_bps_assumption": contract.provider_basis_bps,
            "observed_absolute_basis_bps": observed_basis_bps,
            "basis_bps_used": effective_basis_bps,
            "overnight_financing_bps_per_day": contract.overnight_financing_bps_per_day,
            "holding_days_assumption": holding_days,
            "total_round_trip_cost_bps": total_cost_bps,
            "net_expected_log_return_after_cost_assumption": net_expected_log_return,
        },
        "scenario_frequencies_after_cost": {
            "long_hypothesis": long_frequency,
            "short_hypothesis": short_frequency,
            "minimum_edge_frequency": minimum_edge_frequency,
            "calibration": "NOT_CALIBRATED",
        },
        "contract_terms_ref": contract.terms_ref,
        "margin_rate_metadata_only": contract.margin_rate,
        "invalidation": [
            "data becomes stale or provider quote diverges beyond the approved tolerance",
            "market regime or volatility state leaves the validated domain",
            "spread, slippage, financing or basis costs exceed the registered model",
            "independent validation fails or a kill criterion is triggered",
        ],
        "limitations": [
            "Historical bootstrap frequencies are not calibrated probabilities.",
            "No CFD entry, stop, target, leverage, position size or suitability advice is produced.",
            "Provider-specific terms and quotes must be independently verified and timestamped.",
            "This output is research-only and cannot be submitted to a broker.",
        ],
        "execution_enabled": False,
        "personalized_advice": False,
    }


def _scenario_values(closes: Sequence[float], *, horizon_bars: int,
                     paths: int, seed: int) -> list[float]:
    """Internal deterministic replay matching block_bootstrap_projection defaults."""
    returns = _log_returns(closes)
    historical_mean = mean(returns)
    shrunk_drift = historical_mean * len(returns) / (len(returns) + 120.0)
    centered = [value - historical_mean for value in returns]
    rng = random.Random(seed)
    scenarios = []
    for _ in range(paths):
        path = []
        while len(path) < horizon_bars:
            start = rng.randrange(0, len(centered))
            for offset in range(5):
                path.append(centered[(start + offset) % len(centered)] + shrunk_drift)
                if len(path) == horizon_bars:
                    break
        scenarios.append(sum(path))
    return scenarios
