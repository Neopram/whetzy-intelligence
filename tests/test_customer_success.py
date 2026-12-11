import hashlib,sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.customer_success import CustomerSuccessService,CustomerSuccessError

class Owner:
 def __init__(self,database):
  self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is None or not _connection.in_transaction:
   raise AssertionError("Owner authorization must share the support transaction")
  if t!="ok" or self.revoked: raise PermissionError()
  return SimpleNamespace(owner_id="FGT")

class Runtime:
 def __init__(self,database):
  self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is None or not _connection.in_transaction:
   raise AssertionError("Agent authorization must share the support transaction")
  if t!="agent" or self.revoked: raise PermissionError()
  return {},SimpleNamespace(agent_id="AGENT_SUPPORT_1",enabled=True)

class CustomerSuccessTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner=Owner(self.db);self.runtime=Runtime(self.db)
  self.s=CustomerSuccessService(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,owner_id="FGT")
  self.ref=hashlib.sha256(b"customer-ref").hexdigest()
 def tearDown(self): self.tmp.cleanup()
 def open(self,**kwargs):
  values={"agent_token":"agent","customer_ref_hash":self.ref,"category":"BILLING",
   "severity":"NORMAL","summary":"Invoice question","purpose_ref":"purpose:approved-intake","order_id":None}
  values.update(kwargs)
  return self.s.open_case(**values)
 def test_verified_agent_intake_and_privacy_escalation(self):
  x=self.open(category="PRIVACY")
  self.assertTrue(x["escalation_required"])
  self.assertEqual("AGENT_SUPPORT_1",x["intake_actor"])
  rows=self.s.list_cases(owner_session="ok")
  self.assertEqual("PRIVACY",rows[0]["category"])
  self.assertNotIn("customer_ref_hash",rows[0])
  self.assertEqual("PSEUDONYMOUS_REFERENCE_NOT_EXPOSED",rows[0]["customer_identity"])
 def test_invalid_agent_session_rejected(self):
  with self.assertRaises(PermissionError):
   self.open(agent_token="forged")
 def test_revoked_agent_session_cannot_open_case(self):
  self.runtime.revoked=True
  with self.assertRaises(PermissionError): self.open()
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM support_cases").fetchone()[0])
 def test_revoked_owner_session_cannot_update_case(self):
  x=self.open()
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.s.update_case(owner_session="ok",case_id=x["case_id"],status="RESOLVED",
    evidence_ref="e",decision_note="should not persist")
  with sqlite3.connect(self.db) as db:
   status=db.execute("SELECT status FROM support_cases WHERE case_id=?",(x["case_id"],)).fetchone()[0]
  self.assertEqual("OPEN",status)
 def test_authorities_must_share_support_database(self):
  class WrongOwner:
   def __init__(self,database): self.database=str(Path(database).resolve())
   def verify(self,t,*,_connection=None): return SimpleNamespace(owner_id="FGT")
  with self.assertRaises(ValueError):
   CustomerSuccessService(self.db,owner_sessions=WrongOwner(Path(self.db).with_name("other.sqlite")),
    runtime_sessions=self.runtime,owner_id="FGT")
 def test_missing_purpose_rejected(self):
  with self.assertRaises(CustomerSuccessError):
   self.open(purpose_ref="")
 def test_raw_customer_identity_rejected(self):
  with self.assertRaises(CustomerSuccessError):
   self.open(customer_ref_hash="person@example.com")
 def test_direct_contact_data_in_summary_rejected(self):
  with self.assertRaises(CustomerSuccessError):
   self.open(summary="Call me at person@example.com")
  with self.assertRaises(CustomerSuccessError):
   self.open(summary="Phone +30 210 123 4567")
 def test_owner_required_to_update(self):
  x=self.open(severity="HIGH")
  with self.assertRaises(PermissionError):
   self.s.update_case(owner_session="bad",case_id=x["case_id"],status="ESCALATED",evidence_ref="e",decision_note="review")
 def test_terminal_case_cannot_reopen(self):
  x=self.open()
  self.s.update_case(owner_session="ok",case_id=x["case_id"],status="RESOLVED",evidence_ref="e",decision_note="fixed")
  with self.assertRaises(CustomerSuccessError):
   self.s.update_case(owner_session="ok",case_id=x["case_id"],status="IN_PROGRESS",evidence_ref="e2",decision_note="reopen")
 def test_legal_hold_blocks_redaction(self):
  x=self.open()
  self.s.update_case(owner_session="ok",case_id=x["case_id"],status="RESOLVED",evidence_ref="e",decision_note="resolved")
  self.s.set_legal_hold(owner_session="ok",case_id=x["case_id"],enabled=True,evidence_ref="hold:evidence")
  with self.assertRaises(CustomerSuccessError):
   self.s.redact_case(owner_session="ok",case_id=x["case_id"],evidence_ref="erase:evidence",reason="privacy request")
 def test_redaction_removes_case_content_but_preserves_immutable_audit(self):
  x=self.open(summary="A generic issue")
  self.s.update_case(owner_session="ok",case_id=x["case_id"],status="CLOSED",evidence_ref="close:evidence",decision_note="resolved")
  self.s.redact_case(owner_session="ok",case_id=x["case_id"],evidence_ref="erase:evidence",reason="verified erasure request")
  row=self.s.list_cases(owner_session="ok")[0]
  self.assertEqual("[REDACTED]",row["summary"])
  self.assertIsNotNone(row["redacted_at"])
  self.assertTrue(any(e["event_type"]=="CASE_PERSONAL_DATA_REDACTED" for e in row["events"]))
  with sqlite3.connect(self.db) as db:
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("UPDATE support_case_events SET payload_json='{}' WHERE case_id=?",(x["case_id"],))
 def test_retention_preview_never_deletes_automatically(self):
  x=self.open()
  preview=self.s.retention_preview(owner_session="ok")
  self.assertEqual("DISABLED",preview["automatic_deletion"])
  with sqlite3.connect(self.db) as db:
   db.execute("UPDATE support_cases SET retention_until='2000-01-01T00:00:00+00:00',status='CLOSED' WHERE case_id=?",(x["case_id"],))
  self.s.set_legal_hold(owner_session="ok",case_id=x["case_id"],enabled=False,evidence_ref="release:hold")
  result=self.s.redact_expired(owner_session="ok",evidence_ref="retention:review")
  self.assertEqual(1,result["count"])
if __name__=="__main__": unittest.main()
