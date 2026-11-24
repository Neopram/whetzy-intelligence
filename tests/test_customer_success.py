import hashlib,sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.customer_success import CustomerSuccessService,CustomerSuccessError
class Owner:
 def verify(self,t):
  if t!="ok": raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class CustomerSuccessTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.s=CustomerSuccessService(self.db,owner_sessions=Owner(),owner_id="FGT")
  self.ref=hashlib.sha256(b"customer-ref").hexdigest()
 def tearDown(self): self.tmp.cleanup()
 def test_case_minimizes_identity_and_escalates_privacy(self):
  x=self.s.open_case(customer_ref_hash=self.ref,category="PRIVACY",severity="NORMAL",summary="Data request")
  self.assertTrue(x["escalation_required"])
 def test_raw_customer_identity_rejected(self):
  with self.assertRaises(CustomerSuccessError):
   self.s.open_case(customer_ref_hash="person@example.com",category="OTHER",severity="LOW",summary="x")
 def test_owner_required_to_update(self):
  x=self.s.open_case(customer_ref_hash=self.ref,category="BILLING",severity="HIGH",summary="Refund query")
  with self.assertRaises(PermissionError):
   self.s.update_case(owner_session="bad",case_id=x["case_id"],status="ESCALATED",evidence_ref="e",decision_note="review")
 def test_terminal_case_cannot_reopen(self):
  x=self.s.open_case(customer_ref_hash=self.ref,category="PRODUCT",severity="LOW",summary="Bug")
  self.s.update_case(owner_session="ok",case_id=x["case_id"],status="RESOLVED",evidence_ref="e",decision_note="fixed")
  with self.assertRaises(CustomerSuccessError):
   self.s.update_case(owner_session="ok",case_id=x["case_id"],status="IN_PROGRESS",evidence_ref="e2",decision_note="reopen")
if __name__=="__main__": unittest.main()
