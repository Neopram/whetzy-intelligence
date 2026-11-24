"""Tests for deterministic WI Digital Twin calculators."""
import unittest

from wi.digital_twin import SubscriptionInputs, capacity_scenario, subscription_economics


class DigitalTwinTests(unittest.TestCase):
    def test_subscription_model_exposes_every_assumption_and_cost_component(self):
        result = subscription_economics(SubscriptionInputs(
            paying_users=100, monthly_price=10, payment_fee_rate=0.05,
            fixed_fee_per_transaction=0.25, variable_cost_per_user=1,
            fixed_monthly_costs=100, refund_rate=0.02, currency="EUR"))
        outputs = result["outputs"]
        self.assertEqual(outputs["gross_revenue"], 1000.0)
        self.assertEqual(outputs["refunds"], 20.0)
        self.assertEqual(outputs["payment_fees"], 75.0)
        self.assertEqual(outputs["variable_costs"], 100.0)
        self.assertEqual(outputs["contribution"], 705.0)
        self.assertEqual(result["inputs"]["paying_users"], 100)
        self.assertIn("Tax and VAT obligations", result["exclusions"])

    def test_zero_revenue_returns_no_fake_margin(self):
        result = subscription_economics(SubscriptionInputs(
            paying_users=0, monthly_price=10, payment_fee_rate=0.05,
            fixed_fee_per_transaction=0.25, variable_cost_per_user=1,
            fixed_monthly_costs=100))
        self.assertIsNone(result["outputs"]["contribution_margin"])
        self.assertEqual(result["outputs"]["contribution"], -100.0)

    def test_rates_and_negative_costs_are_rejected(self):
        with self.assertRaises(ValueError):
            subscription_economics(SubscriptionInputs(
                paying_users=1, monthly_price=10, payment_fee_rate=1.5,
                fixed_fee_per_transaction=0, variable_cost_per_user=0,
                fixed_monthly_costs=0))
        with self.assertRaises(ValueError):
            subscription_economics(SubscriptionInputs(
                paying_users=1, monthly_price=10, payment_fee_rate=0.05,
                fixed_fee_per_transaction=0, variable_cost_per_user=-1,
                fixed_monthly_costs=0))

    def test_capacity_calculation_is_explicit(self):
        result = capacity_scenario(available_agents=4, hours_per_agent=5,
                                   focus_factor=0.75, estimated_task_hours=12)
        self.assertEqual(result["outputs"]["effective_capacity_hours"], 15.0)
        self.assertTrue(result["outputs"]["capacity_sufficient"])

    def test_capacity_rejects_invalid_focus_factor(self):
        with self.assertRaises(ValueError):
            capacity_scenario(available_agents=2, hours_per_agent=4,
                              focus_factor=1.1, estimated_task_hours=2)


if __name__ == "__main__":
    unittest.main()
