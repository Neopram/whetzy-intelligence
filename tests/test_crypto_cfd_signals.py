"""Tests for scientific crypto-CFD signal research; no broker or order path exists."""
import unittest
from datetime import datetime, timedelta, timezone

from wi.crypto_cfd_signals import (
    CFDContract, Candle, block_bootstrap_projection, build_crypto_cfd_signal,
    evaluate_binary_forecasts, validate_candles,
)


def make_candles(count=90, *, step=0.002, start=None):
    start = start or datetime.now(timezone.utc) - timedelta(minutes=count)
    result = []
    price = 100.0
    for index in range(count):
        close = price * (1 + step * (1 if index % 3 else -0.25))
        result.append(Candle(
            timestamp=(start + timedelta(minutes=index)).isoformat(),
            open=price, high=max(price, close) * 1.001,
            low=min(price, close) * 0.999, close=close, volume=1000.0 + index,
        ))
        price = close
    return result


def make_contract():
    now = datetime.now(timezone.utc).isoformat()
    return CFDContract(
        underlying_symbol="BTC-USD", provider_symbol="BTCUSD.CFD",
        quote_currency="USD", quote_source="fixture-provider",
        quote_asof=now, underlying_reference_asof=now,
        terms_ref="fixture:contract-terms:v1",
        provider_quote_price=100.10, underlying_reference_price=100.0,
        spread_bps_round_trip=8.0, commission_bps_round_trip=0.0,
        slippage_bps_round_trip=4.0, overnight_financing_bps_per_day=2.0,
        provider_basis_bps=1.0, margin_rate=0.5,
    )


class CryptoCFDSignalTests(unittest.TestCase):
    def test_bootstrap_is_deterministic_and_has_distribution(self):
        closes = [c.close for c in make_candles()]
        first = block_bootstrap_projection(closes, horizon_bars=8, paths=500, seed=7)
        second = block_bootstrap_projection(closes, horizon_bars=8, paths=500, seed=7)
        self.assertEqual(first, second)
        self.assertEqual(first["calibration_status"], "NOT_CALIBRATED_WALK_FORWARD_REQUIRED")
        self.assertLessEqual(first["q05_log_return"], first["q50_log_return"])
        self.assertLessEqual(first["q50_log_return"], first["q95_log_return"])

    def test_future_candle_is_rejected(self):
        candles = make_candles()
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        with self.assertRaises(ValueError):
            validate_candles(candles, as_of=cutoff)

    def test_duplicate_or_unsorted_timestamps_are_rejected(self):
        candles = make_candles()
        candles[3] = candles[2]
        with self.assertRaises(ValueError):
            validate_candles(candles, as_of=datetime.now(timezone.utc).isoformat())

    def test_bad_ohlc_is_rejected(self):
        candles = make_candles()
        bad = candles[4]
        candles[4] = Candle(bad.timestamp, bad.open, bad.low - 1, bad.low, bad.close, bad.volume)
        with self.assertRaises(ValueError):
            validate_candles(candles, as_of=datetime.now(timezone.utc).isoformat())

    def test_signal_is_explicitly_research_only(self):
        candles = make_candles()
        result = build_crypto_cfd_signal(
            candles, make_contract(), as_of=datetime.now(timezone.utc).isoformat(),
            horizon_bars=6, holding_days=0.25, paths=500,
        )
        self.assertIn(result["status"], {"RESEARCH_ONLY", "STALE_DATA", "INSUFFICIENT_HISTORY"})
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["personalized_advice"])
        self.assertIn("NOT_CALIBRATED", result["scenario_frequencies_after_cost"]["calibration"])
        self.assertIsNone(result["features"]["annualized_volatility_assumption"])
        self.assertEqual(result["features"]["annualization_status"], "EXPLICIT_BARS_PER_YEAR_REQUIRED")
        self.assertGreaterEqual(result["provider_quote_age_seconds"], 0)
        self.assertNotIn("entry_price", result)
        self.assertNotIn("position_size", result)
        self.assertNotIn("stop_loss", result)

    def test_unsynchronized_provider_and_reference_quotes_block_projection(self):
        candles = make_candles()
        unsynced = CFDContract(**{
            **make_contract().__dict__,
            "quote_asof": (datetime.now(timezone.utc) - timedelta(seconds=30)).isoformat(),
        })
        result = build_crypto_cfd_signal(
            candles, unsynced, as_of=datetime.now(timezone.utc).isoformat(),
            horizon_bars=6, holding_days=0, paths=500, max_quote_skew_seconds=5,
        )
        self.assertEqual(result["status"], "UNSYNCED_QUOTES")
        self.assertEqual(result["signal_classification"], "UNAVAILABLE")
        self.assertIsNone(result["projection"])

    def test_stale_data_blocks_signal_classification(self):
        candles = make_candles(start=datetime.now(timezone.utc) - timedelta(days=2))
        result = build_crypto_cfd_signal(
            candles, make_contract(), as_of=datetime.now(timezone.utc).isoformat(),
            horizon_bars=6, holding_days=0, max_data_age_seconds=60, paths=500,
        )
        self.assertEqual(result["status"], "STALE_DATA")
        self.assertEqual(result["signal_classification"], "UNAVAILABLE")
        self.assertIsNone(result["projection"])

    def test_provider_quote_after_historical_cutoff_is_rejected(self):
        candles = make_candles()
        historical_cutoff = datetime.now(timezone.utc) - timedelta(minutes=2)
        future_contract = CFDContract(**{
            **make_contract().__dict__,
            "quote_asof": datetime.now(timezone.utc).isoformat(),
        })
        with self.assertRaises(ValueError):
            build_crypto_cfd_signal(
                candles, future_contract, as_of=historical_cutoff.isoformat(),
                horizon_bars=6, holding_days=0, paths=500,
            )

    def test_stale_provider_quote_blocks_signal_classification(self):
        candles = make_candles()
        old_contract = CFDContract(**{
            **make_contract().__dict__,
            "quote_asof": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
        })
        result = build_crypto_cfd_signal(
            candles, old_contract, as_of=datetime.now(timezone.utc).isoformat(),
            horizon_bars=6, holding_days=0, max_quote_age_seconds=60, paths=500,
        )
        self.assertEqual(result["status"], "STALE_DATA")
        self.assertEqual(result["signal_classification"], "UNAVAILABLE")
        self.assertIsNone(result["projection"])

    def test_provider_basis_is_calculated_from_quote_prices(self):
        candles = make_candles()
        result = build_crypto_cfd_signal(
            candles, make_contract(), as_of=datetime.now(timezone.utc).isoformat(),
            horizon_bars=6, holding_days=0, paths=500,
        )
        self.assertGreater(result["observed_absolute_basis_bps"], 0)
        self.assertGreaterEqual(
            result["cost_model"]["basis_bps_used"],
            result["observed_absolute_basis_bps"],
        )

    def test_invalid_provider_quote_price_is_rejected(self):
        invalid = CFDContract(**{**make_contract().__dict__, "provider_quote_price": 0})
        with self.assertRaises(ValueError):
            invalid.validate()

    def test_costs_are_explicit_and_non_negative(self):
        contract = make_contract()
        self.assertGreaterEqual(
            contract.spread_bps_round_trip + contract.commission_bps_round_trip
            + contract.slippage_bps_round_trip + contract.provider_basis_bps, 0
        )
        invalid = CFDContract(**{**contract.__dict__, "spread_bps_round_trip": -1})
        with self.assertRaises(ValueError):
            invalid.validate()

    def test_probability_evaluation_reports_calibration_metrics(self):
        result = evaluate_binary_forecasts([0.1, 0.8, 0.7, 0.2], [0, 1, 1, 0], bins=4)
        self.assertEqual(result["count"], 4)
        self.assertGreaterEqual(result["brier_score"], 0)
        self.assertGreaterEqual(result["log_loss"], 0)
        self.assertGreaterEqual(result["expected_calibration_error"], 0)

    def test_invalid_probability_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_binary_forecasts([1.2], [1])
        with self.assertRaises(ValueError):
            evaluate_binary_forecasts([0.5], [2])


if __name__ == "__main__":
    unittest.main()
