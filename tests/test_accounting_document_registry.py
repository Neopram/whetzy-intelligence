import hashlib,sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.accounting_document_registry import AccountingDocumentRegistry,AccountingDocumentError

class Owner:
 def verify(self,t):
  if t!="owner": raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def verify(self,t):
  if t!="reviewer": raise PermissionError()
  return {},SimpleNamespace(agent_id="FINANCE_REVIEWER",departments=("accounting",))
class AccountingDocumentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.s=AccountingDocumentRegistry(self.db,owner_sessions=Owner(),runtime_sessions=Runtime())
 def tearDown(self): self.tmp.cleanup()
 def record(self,**kwargs):
  p={"owner_session":"owner","entity_key":"WI_OPERATING","document_type":"EXPENSE_RECEIPT",
   "counterparty_ref_hash":hashlib.sha256(b"vendor").hexdigest(),"document_reference":"receipt:001",
   "document_date":"2026-11-25","due_date":None,"currency":"EUR","source_stated_gross_minor":10000,
   "source_stated_tax_minor":None,"expense_category":"SOFTWARE","source_evidence_ref":"document:evidence",
   "source_document_sha256":hashlib.sha256(b"source document").hexdigest()}
  p.update(kwargs);return self.s.record_document(**p)
 def test_document_is_evidence_only_and_requires_review_and_fgt(self):
  d=self.record()
  self.assertEqual("RECORDED_UNCLASSIFIED",d["status"])
  self.assertFalse(d["journal_posted"])
  self.s.review_document(agent_token="reviewer",document_id=d["document_id"],decision="REVIEW_SOURCE",
   rationale="Source document reviewed","evidence_ref":"review:evidence",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  approved=self.s.approve_for_bookkeeping(owner_session="owner",document_id=d["document_id"],approval_evidence_ref="FGT:approval")
  self.assertEqual("APPROVED_FOR_INTERNAL_BOOKKEEPING_NOT_POSTED",approved["status"])
  self.assertEqual("UNASSESSED",approved["tax_treatment"])
  self.assertFalse(approved["journal_posted"])
  row=self.s.list_documents(owner_session="owner")[0]
  self.assertNotIn("counterparty_ref_hash",row)
 def test_duplicate_digest_and_wrong_entity_rejected(self):
  self.record()
  with self.assertRaises(sqlite3.IntegrityError):
   self.record(document_reference="receipt:002")
  with self.assertRaises(AccountingDocumentError):
   self.record(entity_key="WHETZY")
 def test_tax_stated_amount_does_not_become_tax_classification(self):
  d=self.record(source_stated_tax_minor=2000)
  self.assertEqual("UNASSESSED",self.s.list_documents(owner_session="owner")[0]["tax_treatment"])
if __name__=="__main__": unittest.main()
