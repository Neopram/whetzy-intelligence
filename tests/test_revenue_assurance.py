import sqlite3,tempfile,unittest
from pathlib import Path
from wi.revenue_assurance import RevenueAssurance,RevenueAssuranceError
class RevenueTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  with sqlite3.connect(self.db) as d:
   d.executescript("""
   CREATE TABLE commercial_orders(order_id TEXT,currency TEXT,amount_minor INTEGER,status TEXT);
   CREATE TABLE commercial_settlements(order_id TEXT,gross_minor INTEGER,fee_minor INTEGER,net_minor INTEGER,evidence_ref TEXT);
   INSERT INTO commercial_orders VALUES('o1','EUR',1000,'SETTLED');
   INSERT INTO commercial_settlements VALUES('o1',1000,30,970,'payout:evidence');
   """)
  self.s=RevenueAssurance(self.db)
 def tearDown(self): self.tmp.cleanup()
 def test_net_contribution_is_evidence_bound_and_pre_tax(self):
  x=self.s.order_summary(order_id="o1",cost_items=[{"amount_minor":100,"currency":"EUR","evidence_ref":"cost:1"}])
  self.assertEqual(870,x["contribution_before_tax_minor"]);self.assertTrue(x["verified_settlement"])
 def test_unsettled_is_not_revenue(self):
  with sqlite3.connect(self.db) as d: d.execute("DELETE FROM commercial_settlements")
  x=self.s.order_summary(order_id="o1")
  self.assertIsNone(x["contribution_before_tax_minor"]);self.assertFalse(x["verified_settlement"])
 def test_cost_currency_mismatch_rejected(self):
  with self.assertRaises(RevenueAssuranceError):
   self.s.order_summary(order_id="o1",cost_items=[{"amount_minor":10,"currency":"USD","evidence_ref":"cost:2"}])
if __name__=="__main__": unittest.main()
