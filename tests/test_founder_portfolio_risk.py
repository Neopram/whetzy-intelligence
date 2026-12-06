from __future__ import annotations
import unittest
from decimal import Decimal
from types import SimpleNamespace
from wi.founder_portfolio_risk import FounderPortfolioRiskAnalytics, FounderPortfolioRiskError

class FakeReconciliations:
 def __init__(self,report):self.report=report;self.owner_sessions=None
 def read_reconciliation(self,*,owner_session,reconciliation_id):
  if owner_session!="owner":raise PermissionError()
  return self.report

class FounderPortfolioRiskTests(unittest.TestCase):
 def setUp(self):
  self.report={"status":"OWNER_PREPARED_NOT_INDEPENDENTLY_RECONCILED","source_sha256":"a"*64,
   "records":[
    {"record_type":"POSITION","provenance_state":"SOURCE_REPORTED","amount":"120.00","currency":"EUR",
     "subject_ref":"ABC","issuer_ref":"ISSUER-A","asset_class":"EQUITY","liquidity_state":"UNKNOWN"},
    {"record_type":"POSITION","provenance_state":"STALE","amount":"80.00","currency":"EUR",
     "subject_ref":"XYZ","issuer_ref":"ISSUER-B","asset_class":"EQUITY","liquidity_state":"ILLIQUID"},
    {"record_type":"POSITION","provenance_state":"UNKNOWN","amount":None,"currency":"EUR"},
    {"record_type":"POSITION","provenance_state":"DISPUTED","amount":"500.00","currency":"USD"}]}
  owner=SimpleNamespace(database="/tmp/wi-operating.sqlite3")
  reconciliations=FakeReconciliations(self.report)
  reconciliations.owner_sessions=owner
  self.service=FounderPortfolioRiskAnalytics(owner_sessions=owner,
   reconciliation_registry=reconciliations)
 def test_currency_exposure_and_concentration_are_separate(self):
  result=self.service.analyze(owner_session="owner",reconciliation_id="r1")
  self.assertEqual(result["exposure_by_currency"]["EUR"]["gross_exposure"],"200.00")
  self.assertNotIn("USD",result["exposure_by_currency"])
  self.assertEqual(result["data_quality"]["unknown"],1)
  self.assertEqual(result["data_quality"]["disputed"],1)
  self.assertEqual(result["data_quality"]["stale_included"],1)
  equity=[x for x in result["concentration"] if x["dimension"]=="asset_class"][0]
  self.assertEqual(equity["share_pct"],"100.0000")
 def test_owner_defined_stress_shock_uses_decimal_arithmetic(self):
  result=self.service.analyze(owner_session="owner",reconciliation_id="r1",scenarios=[
   {"scenario_id":"stress-1","dimension":"issuer_ref","group":"ISSUER-A","shock_pct":"-25"}])
  impact=result["stress_scenarios"][0]["currency_impacts"][0]
  self.assertEqual(impact["scenario_impact"],"-30.00")
  self.assertEqual(Decimal(impact["scenario_net_exposure"]),Decimal("90.00"))
 def test_float_shock_and_out_of_bounds_shock_are_rejected(self):
  with self.assertRaises(FounderPortfolioRiskError):
   self.service.analyze(owner_session="owner",reconciliation_id="r1",scenarios=[
    {"scenario_id":"bad","dimension":"issuer_ref","group":"ISSUER-A","shock_pct":-10.0}])
  with self.assertRaises(FounderPortfolioRiskError):
   self.service.analyze(owner_session="owner",reconciliation_id="r1",scenarios=[
    {"scenario_id":"bad","dimension":"issuer_ref","group":"ISSUER-A","shock_pct":"-101"}])
 def test_invalid_owner_and_unreconciled_state_fail_closed(self):
  with self.assertRaises(PermissionError):
   self.service.analyze(owner_session="agent",reconciliation_id="r1")
  self.report["status"]="REJECTED"
  with self.assertRaises(FounderPortfolioRiskError):
   self.service.analyze(owner_session="owner",reconciliation_id="r1")

if __name__=="__main__":unittest.main()
