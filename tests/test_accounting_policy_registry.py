import sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.accounting_policy_registry import AccountingPolicyRegistry,AccountingPolicyError

class Owner:
 def __init__(self,database): self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is not None and not _connection.in_transaction: raise AssertionError("Owner auth must share policy transaction")
  if t!="owner" or self.revoked: raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def __init__(self,database): self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is not None and not _connection.in_transaction: raise AssertionError("Reviewer auth must share policy transaction")
  if t!="reviewer" or self.revoked: raise PermissionError()
  return {},SimpleNamespace(agent_id="ACCOUNTANT_REVIEWER",departments=("accounting",))
class AccountingPolicyTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner,self.runtime=Owner(self.db),Runtime(self.db)
  self.s=AccountingPolicyRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)
 def tearDown(self): self.tmp.cleanup()
 def create(self,**kwargs):
  p={"owner_session":"owner","entity_key":"WI_OPERATING","version":1,
   "legal_entity_evidence_ref":"entity:legal:evidence","jurisdiction_code":"GR","fiscal_year_start":"01-01",
   "accounting_basis":"ACCRUAL","functional_currency":"EUR","reporting_currency":"EUR",
   "accountant_review_ref":"accountant:review:evidence","tax_adviser_review_ref":"tax:adviser:evidence"}
  p.update(kwargs);return self.s.create_policy(**p)
 def review(self,p):
  return self.s.review_policy(agent_token="reviewer",policy_id=p["policy_id"],decision="APPROVE_POLICY_DRAFT",
   rationale="Review of policy evidence references only",evidence_ref="independent:review",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none")
 def test_owner_revocation_is_checked_inside_policy_transactions(self):
  self.owner.revoked=True
  with self.assertRaises(PermissionError): self.create()
  self.owner.revoked=False
  p=self.create()
  self.review(p)
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.s.approve_internal_bookkeeping(owner_session="owner",policy_id=p["policy_id"],approval_evidence_ref="FGT:approval")
 def test_reviewer_revocation_is_checked_inside_policy_review_transaction(self):
  p=self.create();self.runtime.revoked=True
  with self.assertRaises(PermissionError): self.review(p)
 def test_policy_authorities_must_share_database(self):
  class WrongOwner:
   def __init__(self,database): self.database=str(Path(database).resolve())
  with self.assertRaises(ValueError):
   AccountingPolicyRegistry(self.db,owner_sessions=WrongOwner(Path(self.tmp.name)/"other.sqlite"),
    runtime_sessions=self.runtime)
 def test_policy_requires_review_and_owner_approval_but_not_statutory_certification(self):
  p=self.create()
  self.assertEqual("DRAFT_UNASSESSED",p["status"])
  self.review(p)
  approved=self.s.approve_internal_bookkeeping(owner_session="owner",policy_id=p["policy_id"],approval_evidence_ref="FGT:approval")
  self.assertEqual("APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY",approved["status"])
  self.assertFalse(approved["posting_enabled"])
  self.assertEqual("NOT_CERTIFIED",approved["statutory_accounting"])
 def test_unassessed_basis_or_missing_adviser_evidence_blocks_approval(self):
  p=self.create(accounting_basis="UNASSESSED")
  self.review(p)
  with self.assertRaises(AccountingPolicyError):
   self.s.approve_internal_bookkeeping(owner_session="owner",policy_id=p["policy_id"],approval_evidence_ref="FGT:approval")
  p2=self.create(version=2,accountant_review_ref=None,tax_adviser_review_ref=None)
  self.review(p2)
  with self.assertRaises(AccountingPolicyError):
   self.s.approve_internal_bookkeeping(owner_session="owner",policy_id=p2["policy_id"],approval_evidence_ref="FGT:approval")
 def test_whetzy_and_founder_personal_entities_are_rejected(self):
  with self.assertRaises(AccountingPolicyError):
   self.create(entity_key="WHETZY")
  with self.assertRaises(AccountingPolicyError):
   self.create(entity_key="FOUNDER_PERSONAL")
 def test_policy_terms_and_review_records_are_immutable(self):
  p=self.create()
  with sqlite3.connect(self.db) as db:
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("UPDATE accounting_entity_policies SET reporting_currency='USD' WHERE policy_id=?",(p["policy_id"],))
 def test_owner_can_read_exact_policy_without_enabling_posting(self):
  p=self.create()
  result=self.s.get_policy(owner_session="owner",policy_id=p["policy_id"])
  self.assertEqual(p["policy_id"],result["policy_id"])
  self.assertEqual("WI_OPERATING",result["entity_key"])
  self.assertFalse(result["posting_enabled"])
  self.assertEqual("NOT_CERTIFIED",result["statutory_accounting"])
 def test_policy_lookup_rejects_invalid_owner_and_unknown_id(self):
  p=self.create()
  with self.assertRaises(PermissionError):
   self.s.get_policy(owner_session="attacker",policy_id=p["policy_id"])
  with self.assertRaises(AccountingPolicyError):
   self.s.get_policy(owner_session="owner",policy_id="missing-policy")
if __name__=="__main__": unittest.main()
