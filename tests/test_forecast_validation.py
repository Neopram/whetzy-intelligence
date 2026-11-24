"""Tests for sealed forecasts and chronological out-of-sample validation."""
import unittest
from datetime import datetime, timedelta, timezone

from wi.forecast_validation import (
    register_forecast, settle_forecast, verify_registration, verify_settlement,
    walk_forward_evaluate,
)


class ForecastValidationTests(unittest.TestCase):
    def make_records(self, count=40):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        rows = []
        previous = "GENESIS"
        for index in range(count):
            forecast_at = start + timedelta(hours=index)
            outcome_at = forecast_at + timedelta(minutes=15)
            outcome = index % 3 != 0
            probability = 0.7 if outcome else 0.3
            registration = register_forecast(
                forecast_id=f"forecast-{index}", instrument="BTCUSD.CFD",
                model_id="baseline-momentum", model_version="v1",
                forecast_asof=forecast_at.isoformat(), horizon_seconds=900,
                probability_up=probability, dataset_sha256="a" * 64,
                preregistered_at=forecast_at.isoformat(), previous_event_hash=previous,
            )
            self.assertTrue(verify_registration(registration))
            settlement = settle_forecast(registration, outcome=int(outcome),
                                         outcome_asof=outcome_at.isoformat())
            self.assertTrue(verify_settlement(settlement))
            rows.append(settlement)
            previous = settlement.event_hash
        return rows

    def test_forecast_is_sealed_and_settlement_is_separate_event(self):
        rows = self.make_records(20)
        self.assertNotIn("outcome", rows[0].registration.__dataclass_fields__)
        self.assertEqual(rows[0].previous_event_hash, rows[0].registration.event_hash)

    def test_settlement_cannot_precede_forecast_horizon(self):
        row = self.make_records(20)[0]
        with self.assertRaises(ValueError):
            settle_forecast(row.registration, outcome=1,
                            outcome_asof=row.registration.forecast_asof)

    def test_tampered_forecast_is_rejected(self):
        from dataclasses import replace
        row = self.make_records(20)[0]
        tampered = replace(row.registration, probability_up=0.99)
        with self.assertRaises(ValueError):
            settle_forecast(tampered, outcome=1, outcome_asof=row.outcome_asof)

    def test_walk_forward_uses_purged_chronological_holdout_and_baselines(self):
        result = walk_forward_evaluate(self.make_records(40), test_fraction=0.25)
        self.assertEqual(result["status"], "OUT_OF_SAMPLE_EVALUATION")
        self.assertGreaterEqual(result["purged_count"], 1)
        self.assertGreaterEqual(result["train_count"], 10)
        self.assertGreaterEqual(result["test_count"], 5)
        self.assertIn("climatology_baseline_brier", result)
        self.assertIn("neutral_baseline_brier", result)

    def test_duplicate_forecast_ids_are_rejected(self):
        rows = self.make_records(20)
        with self.assertRaises(ValueError):
            walk_forward_evaluate(rows + [rows[-1]])

    def test_broken_event_chain_is_rejected(self):
        from dataclasses import replace
        rows = self.make_records(20)
        broken_registration = replace(rows[1].registration, previous_event_hash="tampered")
        broken = replace(rows[1], registration=broken_registration)
        with self.assertRaises(ValueError):
            walk_forward_evaluate([rows[0], broken] + rows[2:])

    def test_small_sample_is_rejected(self):
        with self.assertRaises(ValueError):
            walk_forward_evaluate(self.make_records(10))


if __name__ == "__main__":
    unittest.main()
