import sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.accounting import DoubleEntryBook
from wi.accounting_policy_registry import AccountingPolicyRegistry
from wi.accounting_chart_templates import AccountingChartTemplateRegistry,ChartTemplateError

class Owner:
 def __init__(self,database): self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is not None and not _connection.in_transaction: raise AssertionError("Owner auth must share chart transaction")
  if t!="owner" or self.revoked: raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def __init__(self,database): self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is not None and not _connection.in_transaction: raise AssertionError("Reviewer auth must share chart transaction")
  if t!="reviewer" or self.revoked: raise PermissionError()
  return {},SimpleNamespace(agent_id="ACCOUNTANT",departments=("accounting",))
class ChartTemplateTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner=Owner(self.db);self.runtime=Runtime(self.db);self.book=DoubleEntryBook(self.db)
  self.policies=AccountingPolicyRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)
  p=self.policies.create_policy(owner_session="owner",entity_key="WI_OPERATING",version=1,
   legal_entity_evidence_ref="entity:legal",jurisdiction_code="GR",fiscal_year_start="01-01",
   accounting_basis="ACCRUAL",functional_currency="EUR",reporting_currency="EUR",
   accountant_review_ref="accountant:review",tax_adviser_review_ref="tax:review")
  self.policies.review_policy(agent_token="reviewer",policy_id=p["policy_id"],decision="APPROVE_POLICY_DRAFT",
   rationale="review",evidence_ref="review:evidence",conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  self.policies.approve_internal_bookkeeping(owner_session="owner",policy_id=p["policy_id"],approval_evidence_ref="FGT:policy")
  self.policy_id=p["policy_id"]
  self.templates=AccountingChartTemplateRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   accounting=self.book,policy_registry=self.policies)
 def tearDown(self): self.tmp.cleanup()
 def accounts(self):
  return [
   {"account_code":"1000","name":"Cash and bank","account_type":"ASSET","normal_balance":"DEBIT"},
   {"account_code":"2000","name":"Accounts payable","account_type":"LIABILITY","normal_balance":"CREDIT"},
   {"account_code":"3000","name":"Owner equity","account_type":"EQUITY","normal_balance":"CREDIT"},
   {"account_code":"4000","name":"Revenue","account_type":"REVENUE","normal_balance":"CREDIT"},
   {"account_code":"5000","name":"Operating expenses","account_type":"EXPENSE","normal_balance":"DEBIT"}]
 def test_owner_revocation_is_checked_inside_chart_draft_and_approval(self):
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.templates.create_draft(owner_session="owner",policy_id=self.policy_id,template_name="blocked",
    version=1,accounts=self.accounts(),source_evidence_ref="coa:source")
  self.owner.revoked=False
  t=self.templates.create_draft(owner_session="owner",policy_id=self.policy_id,template_name="approved",
    version=1,accounts=self.accounts(),source_evidence_ref="coa:source")
  self.templates.review(agent_token="reviewer",template_id=t["template_id"],decision="APPROVE_TEMPLATE",
   rationale="review",evidence_ref="review:evidence",conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.templates.approve_template(owner_session="owner",template_id=t["template_id"],approval_evidence_ref="FGT:approval")
 def test_reviewer_revocation_is_checked_inside_chart_review(self):
  t=self.templates.create_draft(owner_session="owner",policy_id=self.policy_id,template_name="review-blocked",
   version=1,accounts=self.accounts(),source_evidence_ref="coa:source")
  self.runtime.revoked=True
  with self.assertRaises(PermissionError):
   self.templates.review(agent_token="reviewer",template_id=t["template_id"],decision="APPROVE_TEMPLATE",
    rationale="review",evidence_ref="review:evidence",conflict_of_interest=False,conflict_declaration_ref="conflict:none")
 def test_template_requires_independent_review_and_does_not_seed_accounts(self):
  t=self.templates.create_draft(owner_session="owner",policy_id=self.policy_id,template_name="WI operating base",
   version=1,accounts=self.accounts(),source_evidence_ref="coa:source")
  self.assertEqual("DRAFT",t["status"])
  self.templates.review(agent_token="reviewer",template_id=t["template_id"],decision="APPROVE_TEMPLATE",
   rationale="Independent account taxonomy review",evidence_ref="coa:review",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  approved=self.templates.approve_template(owner_session="owner",template_id=t["template_id"],approval_evidence_ref="FGT:coa")
  self.assertEqual("APPROVED_TEMPLATE_NOT_APPLIED",approved["status"])
  self.assertFalse(approved["accounts_seeded"])
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0])
 def test_invalid_account_type_normal_balance_and_duplicate_codes_rejected(self):
  accounts=self.accounts();accounts[0]["normal_balance"]="CREDIT"
  with self.assertRaises(ChartTemplateError):
   self.templates.create_draft(owner_session="owner",policy_id=self.policy_id,template_name="bad",version=1,
    accounts=accounts,source_evidence_ref="coa:source")
  accounts=self.accounts();accounts.append(dict(accounts[0]))
  with self.assertRaises(ChartTemplateError):
   self.templates.create_draft(owner_session="owner",policy_id=self.policy_id,template_name="dup",version=1,
    accounts=accounts,source_evidence_ref="coa:source")
if __name__=="__main__": unittest.main()
