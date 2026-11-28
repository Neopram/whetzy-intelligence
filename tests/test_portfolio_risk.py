import unittest
from wi.portfolio_risk import analyze_portfolio
class PortfolioRiskTests(unittest.TestCase):
 def test_concentration_and_stress_are_descriptive(self):
  result=analyze_portfolio([{"symbol":"BTC","asset_class":"crypto","notional_eur":700},{"symbol":"ETH","asset_class":"crypto","notional_eur":300}],stress_shocks={"crypto":-0.5})
  self.assertAlmostEqual(result["asset_class_weights"]["crypto"],1.0)
  self.assertAlmostEqual(result["stress_scenarios"]["crypto"]["impact_eur"],-500)
  self.assertEqual(result["status"],"DESCRIPTIVE_ONLY")
 def test_invalid_negative_or_boolean_notional_rejected(self):
  for value in [-1,True,float("nan")]:
   with self.assertRaises(ValueError): analyze_portfolio([{"symbol":"X","asset_class":"test","notional_eur":value}])
 def test_no_portfolio_is_not_a_zero_risk_portfolio(self):
  with self.assertRaises(ValueError): analyze_portfolio([])
