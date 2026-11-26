"""Multiple-testing and block-bootstrap tools for quantitative research.

Inputs must already be point-in-time, net-of-cost observations. Outputs are
research diagnostics, not investment advice or evidence of deployable alpha.
"""
from __future__ import annotations

import math
import random
from statistics import mean, stdev
from typing import Sequence


def _validate_returns(values: Sequence[float], minimum: int = 2) -> None:
    if len(values) < minimum:
        raise ValueError(f"At least {minimum} observations are required")
    if any(not math.isfinite(value) for value in values):
        raise ValueError("Returns must be finite")


def benjamini_hochberg(p_values: Sequence[float], *, alpha: float = 0.05) -> dict:
    """Benjamini-Hochberg false-discovery-rate correction."""
    if not p_values or not 0 < alpha < 1:
        raise ValueError("Non-empty p-values and alpha in (0, 1) are required")
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p in p_values):
        raise ValueError("p-values must be finite and in [0, 1]")
    indexed = sorted(enumerate(p_values), key=lambda item: item[1])
    count = len(indexed)
    q_values = [1.0] * count
    running = 1.0
    for rank in range(count, 0, -1):
        original_index, p_value = indexed[rank - 1]
        running = min(running, p_value * count / rank)
        q_values[original_index] = min(1.0, running)
    rejected = [q <= alpha for q in q_values]
    return {
        "method": "BENJAMINI_HOCHBERG",
        "alpha": alpha,
        "hypothesis_count": count,
        "q_values": q_values,
        "rejected": rejected,
        "rejected_count": sum(rejected),
        "warning": "FDR control relies on dependence assumptions; correlated strategy trials require additional care.",
    }


def holm_bonferroni(p_values: Sequence[float], *, alpha: float = 0.05) -> dict:
    """Holm step-down family-wise error correction."""
    if not p_values or not 0 < alpha < 1:
        raise ValueError("Non-empty p-values and alpha in (0, 1) are required")
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p in p_values):
        raise ValueError("p-values must be finite and in [0, 1]")
    indexed = sorted(enumerate(p_values), key=lambda item: item[1])
    count = len(indexed)
    adjusted = [1.0] * count
    running = 0.0
    for rank, (original_index, p_value) in enumerate(indexed):
        running = max(running, min(1.0, (count - rank) * p_value))
        adjusted[original_index] = running
    rejected = [value <= alpha for value in adjusted]
    return {
        "method": "HOLM_BONFERRONI",
        "alpha": alpha,
        "hypothesis_count": count,
        "adjusted_p_values": adjusted,
        "rejected": rejected,
        "rejected_count": sum(rejected),
    }


def moving_block_mean_interval(net_returns: Sequence[float], *, block_size: int,
                               iterations: int = 5000, seed: int = 17,
                               confidence: float = 0.95) -> dict:
    """Circular moving-block bootstrap interval for mean net return per period."""
    _validate_returns(net_returns, minimum=30)
    if isinstance(block_size, bool) or not isinstance(block_size, int) or not 1 <= block_size <= len(net_returns):
        raise ValueError("block_size must be an integer within the sample length")
    if iterations < 500 or not 0.5 < confidence < 1:
        raise ValueError("iterations must be >=500 and confidence must be in (0.5, 1)")
    rng = random.Random(seed)
    n = len(net_returns)
    means = []
    for _ in range(iterations):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n)
            sample.extend(net_returns[(start + offset) % n] for offset in range(block_size))
        means.append(mean(sample[:n]))
    means.sort()
    tail = (1.0 - confidence) / 2.0
    lower_index = int(tail * (iterations - 1))
    upper_index = int((1.0 - tail) * (iterations - 1))
    observed = mean(net_returns)
    return {
        "observations": n,
        "block_size": block_size,
        "iterations": iterations,
        "seed": seed,
        "observed_mean_net_return_per_period": observed,
        "confidence_level": confidence,
        "bootstrap_interval": [means[lower_index], means[upper_index]],
        "bootstrap_fraction_positive_mean": sum(value > 0 for value in means) / iterations,
        "interpretation": "Block-bootstrap uncertainty diagnostic; not a calibrated probability of future profitability.",
    }


def probabilistic_sharpe_ratio(returns: Sequence[float], *,
                               benchmark_sharpe_per_period: float = 0.0) -> dict:
    """Finite-sample PSR approximation using skewness and excess kurtosis."""
    _validate_returns(returns, minimum=30)
    if not math.isfinite(benchmark_sharpe_per_period):
        raise ValueError("benchmark Sharpe must be finite")
    n = len(returns)
    avg = mean(returns)
    volatility = stdev(returns)
    if volatility == 0:
        return {"observations": n, "sharpe_per_period": None, "psr": None,
                "status": "ZERO_VARIANCE"}
    centered = [value - avg for value in returns]
    m2 = mean(value ** 2 for value in centered)
    m3 = mean(value ** 3 for value in centered)
    m4 = mean(value ** 4 for value in centered)
    skew = m3 / (m2 ** 1.5) if m2 > 0 else 0.0
    excess_kurtosis = m4 / (m2 ** 2) - 3.0 if m2 > 0 else 0.0
    sharpe = avg / volatility
    variance_term = (
        1.0 - skew * sharpe + ((excess_kurtosis + 2.0) / 4.0) * sharpe ** 2
    )
    if variance_term <= 0:
        raise ValueError("PSR variance term is non-positive; sample is unsuitable")
    z_score = (sharpe - benchmark_sharpe_per_period) * math.sqrt(n - 1) / math.sqrt(variance_term)
    psr = 0.5 * (1.0 + math.erf(z_score / math.sqrt(2.0)))
    return {
        "observations": n,
        "mean_net_return_per_period": avg,
        "volatility_per_period": volatility,
        "sharpe_per_period": sharpe,
        "skewness": skew,
        "excess_kurtosis": excess_kurtosis,
        "benchmark_sharpe_per_period": benchmark_sharpe_per_period,
        "z_score": z_score,
        "psr": psr,
        "warning": "PSR is an approximation; it does not correct selection bias from multiple trials or replace out-of-sample testing.",
    }
