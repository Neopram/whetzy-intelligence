import hashlib,sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.accounting_document_registry import AccountingDocumentRegistry,AccountingDocumentError

class Owner:
 def __init__(self,database):self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is not None and not _connection.in_transaction:raise AssertionError("Owner auth must share document transaction")
  if t!="owner" or self.revoked:raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def __init__(self,database):self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is not None and not _connection.in_transaction:raise AssertionError("Reviewer auth must share document transaction")
  if t!="reviewer" or self.revoked:raise PermissionError()
  return {},SimpleNamespace(agent_id="FINANCE_REVIEWER",departments=("accounting",))
class AccountingDocumentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner,self.runtime=Owner(self.db),Runtime(self.db)
  self.s=AccountingDocumentRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)
 def tearDown(self): self.tmp.cleanup()
 def record(self,**kwargs):
  p={"owner_session":"owner","entity_key":"WI_OPERATING","document_type":"EXPENSE_RECEIPT",
   "counterparty_ref_hash":hashlib.sha256(b"vendor").hexdigest(),"document_reference":"receipt:001",
   "document_date":"2026-11-25","due_date":None,"currency":"EUR","source_stated_gross_minor":10000,
   "source_stated_tax_minor":None,"expense_category":"SOFTWARE","source_evidence_ref":"document:evidence",
   "source_document_sha256":hashlib.sha256(b"source document").hexdigest()}
  p.update(kwargs);return self.s.record_document(**p)
 def test_owner_revocation_is_checked_inside_document_record_and_approval(self):
  self.owner.revoked=True
  with self.assertRaises(PermissionError): self.record()
  self.owner.revoked=False
  d=self.record()
  self.s.review_document(agent_token="reviewer",document_id=d["document_id"],decision="REVIEW_SOURCE",
   rationale="Source reviewed",evidence_ref="review:evidence",conflict_of_interest=False,
   conflict_declaration_ref="conflict:none")
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.s.approve_for_bookkeeping(owner_session="owner",document_id=d["document_id"],approval_evidence_ref="FGT:approval")
 def test_reviewer_revocation_is_checked_inside_document_review(self):
  d=self.record();self.runtime.revoked=True
  with self.assertRaises(PermissionError):
   self.s.review_document(agent_token="reviewer",document_id=d["document_id"],decision="REVIEW_SOURCE",
    rationale="Source reviewed",evidence_ref="review:evidence",conflict_of_interest=False,
    conflict_declaration_ref="conflict:none")
 def test_document_authorities_must_share_database(self):
  class WrongOwner:
   def __init__(self,database):self.database=str(Path(database).resolve())
  with self.assertRaises(ValueError):
   AccountingDocumentRegistry(self.db,owner_sessions=WrongOwner(Path(self.tmp.name)/"other.sqlite"),
    runtime_sessions=self.runtime)
 def test_document_is_evidence_only_and_requires_review_and_fgt(self):
  d=self.record()
  self.assertEqual("RECORDED_UNCLASSIFIED",d["status"])
  self.assertFalse(d["journal_posted"])
  self.s.review_document(agent_token="reviewer",document_id=d["document_id"],decision="REVIEW_SOURCE",
   rationale="Source document reviewed",evidence_ref="review:evidence",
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
 def test_payment_evidence_is_immutable_idempotent_and_never_bank_verified(self):
  d=self.record()
  self.s.review_document(agent_token="reviewer",document_id=d["document_id"],decision="REVIEW_SOURCE",
   rationale="Source reviewed",evidence_ref="review:payment",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  self.s.approve_for_bookkeeping(owner_session="owner",document_id=d["document_id"],approval_evidence_ref="FGT:payment-doc")
  payload={"owner_session":"owner","document_id":d["document_id"],"payment_direction":"SUPPLIER_PAYMENT",
   "payment_date":"2026-11-25","currency":"EUR","amount_minor":4000,
   "source_evidence_ref":"bank-statement:line:1",
   "source_document_sha256":hashlib.sha256(b"bank statement line").hexdigest(),
   "idempotency_key":"payment-evidence:001"}
  result=self.s.record_payment_evidence(**payload)
  self.assertEqual("RECORDED_NOT_BANK_VERIFIED",result["status"])
  self.assertFalse(result["bank_verified"])
  again=self.s.record_payment_evidence(**payload)
  self.assertTrue(again["idempotent"])
  with self.assertRaises(AccountingDocumentError):
   self.s.record_payment_evidence(**(payload|{"source_evidence_ref":"different:source"}))
  row=self.s.list_documents(owner_session="owner")[0]
  self.assertEqual(1,len(row["payment_evidence"]))
  self.assertFalse(row["bank_verified"])
  with self.assertRaises(AccountingDocumentError):
   self.s.record_payment_evidence(**(payload|{"amount_minor":7000,"idempotency_key":"payment-evidence:002"}))
  with sqlite3.connect(self.db) as db:
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("UPDATE accounting_document_payment_evidence SET amount_minor=1 WHERE payment_evidence_id=?",
     (result["payment_evidence_id"],))

 def test_payment_evidence_requires_approved_document_and_matching_direction(self):
  d=self.record()
  payload={"owner_session":"owner","document_id":d["document_id"],"payment_direction":"SUPPLIER_PAYMENT",
   "payment_date":"2026-11-25","currency":"EUR","amount_minor":100,
   "source_evidence_ref":"payment:evidence","source_document_sha256":hashlib.sha256(b"pay").hexdigest(),
   "idempotency_key":"payment-evidence:unapproved"}
  with self.assertRaises(AccountingDocumentError):
   self.s.record_payment_evidence(**payload)

 def test_tax_stated_amount_does_not_become_tax_classification(self):
  d=self.record(source_stated_tax_minor=2000)
  self.assertEqual("UNASSESSED",self.s.list_documents(owner_session="owner")[0]["tax_treatment"])
if __name__=="__main__": unittest.main()
