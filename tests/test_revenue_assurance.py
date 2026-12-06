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
  with sqlite3.connect(self.db) as d:
   d.execute("ALTER TABLE commercial_settlements ADD COLUMN settlement_id TEXT")
   d.execute("UPDATE commercial_settlements SET settlement_id='st1' WHERE order_id='o1'")
   d.executescript("""
    CREATE TABLE commercial_settlement_reconciliations(
      reconciliation_id TEXT,settlement_id TEXT,statement_line_id TEXT,match_state TEXT);
    CREATE TABLE commercial_bank_statement_reviews(
      statement_line_id TEXT,review_state TEXT,reviewed_at TEXT);
    CREATE TABLE commercial_settlement_accounting_events(
      reconciliation_id TEXT,event_type TEXT);
   """)
  self.s=RevenueAssurance(self.db)
 def tearDown(self): self.tmp.cleanup()
 def test_net_contribution_is_evidence_bound_and_pre_tax(self):
  x=self.s.order_summary(order_id="o1",cost_items=[{"amount_minor":100,"currency":"EUR","evidence_ref":"cost:1"}])
  self.assertEqual(870,x["provisional_contribution_before_tax_minor"])
  self.assertTrue(x["settlement_recorded"])
  self.assertFalse(x["verified_settlement"])
  self.assertEqual("RECORDED_EVIDENCE_REFERENCE_NOT_INDEPENDENTLY_VERIFIED",x["reconciliation_status"])
 def test_unsettled_is_not_revenue(self):
  with sqlite3.connect(self.db) as d: d.execute("DELETE FROM commercial_settlements")
  x=self.s.order_summary(order_id="o1")
  self.assertIsNone(x["provisional_contribution_before_tax_minor"])
  self.assertFalse(x["settlement_recorded"])
  self.assertFalse(x["verified_settlement"])
  self.assertEqual("NO_SETTLEMENT_RECORD",x["reconciliation_status"])
 def test_order_summary_reuses_active_caller_transaction(self):
  with sqlite3.connect(self.db) as d:
   d.execute("BEGIN")
   x=self.s.order_summary(order_id="o1",_connection=d)
   self.assertEqual("EUR",x["currency"])
  with sqlite3.connect(self.db) as d:
   with self.assertRaises(RevenueAssuranceError):
    self.s.order_summary(order_id="o1",_connection=d)

 def test_settlement_arithmetic_must_reconcile(self):
  with sqlite3.connect(self.db) as d:
   d.execute("UPDATE commercial_settlements SET net_minor=971 WHERE order_id='o1'")
  with self.assertRaises(RevenueAssuranceError):
   self.s.order_summary(order_id="o1")

 def test_bank_match_and_accounting_states_remain_distinct_from_bank_verification(self):
  with sqlite3.connect(self.db) as d:
   d.execute("INSERT INTO commercial_settlement_reconciliations VALUES('r1','st1','line1','OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED')")
   d.execute("INSERT INTO commercial_bank_statement_reviews VALUES('line1','APPROVED','2026-11-25T08:00:00+00:00')")
   d.execute("INSERT INTO commercial_settlement_accounting_events VALUES('r1','JOURNAL_POSTED')")
  x=self.s.order_summary(order_id="o1")
  self.assertTrue(x["bank_match_recorded"])
  self.assertEqual(x["bank_match_state"],"OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED")
  self.assertEqual(x["bank_statement_review_state"],"APPROVED")
  self.assertEqual(x["accounting_transfer_state"],"JOURNAL_POSTED")
  self.assertFalse(x["bank_verified"])
  self.assertFalse(x["verified_settlement"])

 def test_cost_aggregation_rejects_int64_overflow(self):
  with self.assertRaises(RevenueAssuranceError):
   self.s.order_summary(order_id="o1",cost_items=[
    {"amount_minor":(1<<63)-1,"currency":"EUR","evidence_ref":"cost:max"},
    {"amount_minor":1,"currency":"EUR","evidence_ref":"cost:overflow"}])

 def test_cost_currency_mismatch_rejected(self):
  with self.assertRaises(RevenueAssuranceError):
   self.s.order_summary(order_id="o1",cost_items=[{"amount_minor":10,"currency":"USD","evidence_ref":"cost:2"}])
if __name__=="__main__": unittest.main()
