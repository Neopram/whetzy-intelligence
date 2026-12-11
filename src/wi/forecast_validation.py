"""Immutable forecast registration and chronological out-of-sample evaluation.

This module evaluates already-generated research forecasts. It does not train a
model, fetch data, connect to a broker, or emit trading instructions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from statistics import mean
from typing import Sequence


def _time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


def _canonical_hash(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ForecastRegistration:
    forecast_id: str
    instrument: str
    model_id: str
    model_version: str
    forecast_asof: str
    horizon_seconds: int
    probability_up: float
    dataset_sha256: str
    preregistered_at: str
    previous_event_hash: str
    event_hash: str


@dataclass(frozen=True)
class ForecastSettlement:
    registration: ForecastRegistration
    outcome: int
    outcome_asof: str
    previous_event_hash: str
    event_hash: str


def register_forecast(*, forecast_id: str, instrument: str, model_id: str,
                      model_version: str, forecast_asof: str, horizon_seconds: int,
                      probability_up: float, dataset_sha256: str,
                      preregistered_at: str, previous_event_hash: str = "GENESIS"
                      ) -> ForecastRegistration:
    """Seal a forecast before its outcome is observable."""
    required = (forecast_id, instrument, model_id, model_version, dataset_sha256)
    if any(not isinstance(value, str) or not value.strip() for value in required):
        raise ValueError("Forecast identity, model and dataset provenance are required")
    if len(dataset_sha256) != 64 or any(c not in "0123456789abcdef" for c in dataset_sha256.lower()):
        raise ValueError("dataset_sha256 must be a SHA-256 hex digest")
    if isinstance(horizon_seconds, bool) or not isinstance(horizon_seconds, int) or horizon_seconds <= 0:
        raise ValueError("horizon_seconds must be a positive integer")
    if not math.isfinite(probability_up) or not 0 <= probability_up <= 1:
        raise ValueError("probability_up must be finite and in [0, 1]")
    forecast_time, registered_time = _time(forecast_asof), _time(preregistered_at)
    if registered_time > forecast_time:
        raise ValueError("Forecast must be registered no later than its forecast_asof")
    if not previous_event_hash:
        raise ValueError("previous_event_hash is required")
    payload = {
        "forecast_id": forecast_id, "instrument": instrument, "model_id": model_id,
        "model_version": model_version, "forecast_asof": forecast_time.isoformat(),
        "horizon_seconds": horizon_seconds, "probability_up": probability_up,
        "dataset_sha256": dataset_sha256.lower(), "preregistered_at": registered_time.isoformat(),
        "previous_event_hash": previous_event_hash,
    }
    digest = _canonical_hash(payload)
    return ForecastRegistration(**payload, event_hash=digest)


def verify_registration(record: ForecastRegistration) -> bool:
    payload = asdict(record)
    digest = payload.pop("event_hash")
    return digest == _canonical_hash(payload)


def settle_forecast(registration: ForecastRegistration, *, outcome: int,
                    outcome_asof: str) -> ForecastSettlement:
    """Append a settlement event; never mutates the original forecast registration."""
    if not verify_registration(registration):
        raise ValueError("Forecast registration hash verification failed")
    if outcome not in (0, 1):
        raise ValueError("outcome must be binary: 0 or 1")
    outcome_time = _time(outcome_asof)
    required_time = _time(registration.forecast_asof).timestamp() + registration.horizon_seconds
    if outcome_time.timestamp() < required_time:
        raise ValueError("Outcome timestamp is earlier than the registered forecast horizon")
    payload = {
        "registration": asdict(registration), "outcome": outcome,
        "outcome_asof": outcome_time.isoformat(),
        "previous_event_hash": registration.event_hash,
    }
    return ForecastSettlement(
        registration=registration, outcome=outcome, outcome_asof=outcome_time.isoformat(),
        previous_event_hash=registration.event_hash, event_hash=_canonical_hash(payload),
    )


def verify_settlement(record: ForecastSettlement) -> bool:
    if not verify_registration(record.registration):
        return False
    if record.outcome not in (0, 1):
        return False
    if record.previous_event_hash != record.registration.event_hash:
        return False
    if _time(record.outcome_asof).timestamp() < (
        _time(record.registration.forecast_asof).timestamp() + record.registration.horizon_seconds
    ):
        return False
    payload = {
        "registration": asdict(record.registration), "outcome": record.outcome,
        "outcome_asof": record.outcome_asof,
        "previous_event_hash": record.previous_event_hash,
    }
    return record.event_hash == _canonical_hash(payload)


def _brier(probabilities: Sequence[float], outcomes: Sequence[int]) -> float:
    return mean((p - y) ** 2 for p, y in zip(probabilities, outcomes))


def walk_forward_evaluate(records: Sequence[ForecastSettlement], *,
                          test_fraction: float = 0.25,
                          embargo_seconds: int | None = None) -> dict:
    """Evaluate the latest chronological holdout against train-only baselines.

    Forecasts whose outcome windows overlap the test boundary are purged. The
    caller must set embargo_seconds to at least the maximum target horizon when
    forecasts have overlapping labels. This function never tunes on the test set.
    """
    if not 0.1 <= test_fraction <= 0.5:
        raise ValueError("test_fraction must be between 0.1 and 0.5")
    if embargo_seconds is not None and (
        isinstance(embargo_seconds, bool) or not isinstance(embargo_seconds, int) or embargo_seconds < 0
    ):
        raise ValueError("embargo_seconds must be a non-negative integer")
    if len(records) < 20:
        raise ValueError("At least 20 settled forecasts are required")
    if any(not verify_settlement(record) for record in records):
        raise ValueError("Settlement chain integrity check failed")
    ids = [record.registration.forecast_id for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate forecast_id detected")
    model_versions = {
        (r.registration.instrument, r.registration.model_id, r.registration.model_version)
        for r in records
    }
    if len(model_versions) != 1:
        raise ValueError("Evaluate one instrument and one model version per validation run")
    ordered = sorted(records, key=lambda r: _time(r.registration.forecast_asof))
    forecast_times = [_time(r.registration.forecast_asof) for r in ordered]
    if any(a >= b for a, b in zip(forecast_times, forecast_times[1:])):
        raise ValueError("Forecast timestamps must be unique and strictly increasing")
    split_index = int(len(ordered) * (1.0 - test_fraction))
    if split_index < 10 or len(ordered) - split_index < 5:
        raise ValueError("Insufficient train or test observations")
    boundary = forecast_times[split_index]
    if embargo_seconds is None:
        # Conservative default: maximum registered target horizon.
        embargo_seconds = max(r.registration.horizon_seconds for r in ordered)
    cutoff = boundary.timestamp() - embargo_seconds
    train = [r for r in ordered[:split_index] if _time(r.outcome_asof).timestamp() <= cutoff]
    # Keep one full observation out of the training edge as a strict temporal
    # separation buffer, even when sparse timestamps leave no overlapping label.
    # This avoids a zero-width boundary between model selection and holdout.
    if train and len(train) == split_index:
        train = train[:-1]
    test = ordered[split_index:]
    if len(train) < 10 or len(test) < 5:
        raise ValueError("Purging/embargo leaves insufficient train or test observations")
    y_train = [r.outcome for r in train]
    y_test = [r.outcome for r in test]
    p_test = [r.registration.probability_up for r in test]
    prevalence = mean(y_train)
    baseline_climatology = [prevalence] * len(test)
    baseline_neutral = [0.5] * len(test)
    model_brier = _brier(p_test, y_test)
    climatology_brier = _brier(baseline_climatology, y_test)
    neutral_brier = _brier(baseline_neutral, y_test)
    return {
        "status": "OUT_OF_SAMPLE_EVALUATION",
        "train_count": len(train), "purged_count": split_index - len(train),
        "test_count": len(test), "test_start": boundary.isoformat(),
        "test_end": _time(test[-1].outcome_asof).isoformat(),
        "embargo_seconds": embargo_seconds,
        "train_up_prevalence": prevalence,
        "model_brier": model_brier,
        "climatology_baseline_brier": climatology_brier,
        "neutral_baseline_brier": neutral_brier,
        "brier_skill_vs_climatology": (
            1.0 - model_brier / climatology_brier if climatology_brier > 0 else None
        ),
        "brier_skill_vs_neutral": 1.0 - model_brier / neutral_brier,
        "test_outcome_up_rate": mean(y_test),
        "limitations": [
            "Single chronological holdout is not proof of durable alpha.",
            "No model fitting or hyperparameter tuning is performed here.",
            "Use multiple rolling origins, locked final holdout and independent replication.",
            "Correct horizon, label definition, costs and data provenance remain caller responsibilities.",
        ],
    }
