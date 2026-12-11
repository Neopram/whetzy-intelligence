import hashlib,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.accounting_policy_registry import AccountingPolicyRegistry
from wi.tax_obligations import TaxObligationRegistry,TaxObligationError


class Owner:
 def __init__(self,database):self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if t!="owner" or self.revoked:raise PermissionError()
  if _connection is None or not _connection.in_transaction:raise PermissionError("Owner verification requires active transaction")
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def __init__(self,database):self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if t!="reviewer" or self.revoked:raise PermissionError()
  if _connection is None or not _connection.in_transaction:raise PermissionError("Runtime verification requires active transaction")
  return {},SimpleNamespace(agent_id="TAX_REVIEWER",departments=("accounting","legal-compliance"))
class TaxObligationTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner,self.runtime=Owner(self.db),Runtime(self.db)
  self.policies=AccountingPolicyRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,owner_id="FGT")
  p=self.policies.create_policy(owner_session="owner",entity_key="WI_OPERATING",version=1,
   legal_entity_evidence_ref="entity:legal",jurisdiction_code="GR",fiscal_year_start="01-01",
   accounting_basis="ACCRUAL",functional_currency="EUR",reporting_currency="EUR",
   accountant_review_ref="accountant:review",tax_adviser_review_ref="tax:adviser")
  self.policies.review_policy(agent_token="reviewer",policy_id=p["policy_id"],decision="APPROVE_POLICY_DRAFT",
   rationale="Policy review",evidence_ref="policy:review",conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  self.policies.approve_internal_bookkeeping(owner_session="owner",policy_id=p["policy_id"],approval_evidence_ref="FGT:policy")
  self.policy_id=p["policy_id"]
  self.service=TaxObligationRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   policy_registry=self.policies,owner_id="FGT")
 def tearDown(self):self.tmp.cleanup()
 def create(self,**overrides):
  p={"owner_session":"owner","policy_id":self.policy_id,"obligation_type":"VAT_RETURN",
   "jurisdiction_code":"GR","period_ref":"2026-Q4","due_date":"2026-12-31","currency":"EUR",
   "source_stated_amount_minor":25000,"counterparty_ref_hash":None,
   "source_evidence_ref":"tax:source","source_document_sha256":hashlib.sha256(b"tax source").hexdigest(),
   "adviser_review_ref":"tax-adviser:reference","idempotency_key":"tax:2026-Q4:VAT"}
  p.update(overrides);return self.service.create_draft(**p)
 def test_tracking_requires_independent_review_and_fgt_approval_without_tax_determination(self):
  d=self.create()
  self.assertEqual("DRAFT_UNASSESSED",d["status"])
  r=self.service.review(agent_token="reviewer",obligation_id=d["obligation_id"],decision="ACKNOWLEDGE_SOURCE",
   rationale="Source deadline reviewed",evidence_ref="review:source",conflict_of_interest=False,
   conflict_declaration_ref="conflict:none")
  self.assertEqual("REVIEWED_NOT_FGT_APPROVED",r["status"])
  approved=self.service.approve_tracking(owner_session="owner",obligation_id=d["obligation_id"],
   approval_evidence_ref="FGT:tracking")
  self.assertEqual("APPROVED_FOR_TRACKING_ONLY",approved["status"])
  self.assertEqual("UNASSESSED",approved["tax_treatment"])
  row=self.service.list_obligations(owner_session="owner")[0]
  self.assertEqual("UNASSESSED",row["tax_treatment"])
  self.assertEqual("DISABLED",row["filing"])
 def test_jurisdiction_must_match_approved_entity_policy(self):
  with self.assertRaises(TaxObligationError):
   self.create(jurisdiction_code="IT")
 def test_idempotency_binds_full_obligation_payload(self):
  first=self.create()
  again=self.create()
  self.assertTrue(again["idempotent"])
  with self.assertRaises(TaxObligationError):
   self.create(source_evidence_ref="different:source")
 def test_idempotent_create_returns_current_status_after_tracking_approval(self):
  draft=self.create()
  self.service.review(agent_token="reviewer",obligation_id=draft["obligation_id"],
   decision="ACKNOWLEDGE_SOURCE",rationale="Source verified",evidence_ref="review:source",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  approved=self.service.approve_tracking(owner_session="owner",obligation_id=draft["obligation_id"],
   approval_evidence_ref="FGT:tracking")
  self.assertEqual("APPROVED_FOR_TRACKING_ONLY",approved["status"])
  retry=self.create()
  self.assertTrue(retry["idempotent"])
  self.assertEqual(draft["obligation_id"],retry["obligation_id"])
  self.assertEqual("APPROVED_FOR_TRACKING_ONLY",retry["status"])
  self.assertEqual("UNASSESSED",retry["tax_treatment"])
  self.assertEqual("DISABLED",retry["filing"])
  self.assertEqual("DISABLED",retry["payment"])

 def test_owner_authentication_required(self):
  with self.assertRaises(PermissionError):
   self.service.list_obligations(owner_session="forged")
 def test_owner_revocation_is_checked_for_the_read_transaction(self):
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.service.list_obligations(owner_session="owner")
 def test_reviewer_revocation_is_checked_for_the_review_transaction(self):
  draft=self.create()
  self.runtime.revoked=True
  with self.assertRaises(PermissionError):
   self.service.review(agent_token="reviewer",obligation_id=draft["obligation_id"],decision="ACKNOWLEDGE_SOURCE",
    rationale="Source reviewed",evidence_ref="review:source",conflict_of_interest=False,
    conflict_declaration_ref="conflict:none")
 def test_authorities_must_share_the_canonical_database(self):
  other=Owner(str(Path(self.tmp.name)/"other.sqlite"))
  with self.assertRaises(ValueError):
   TaxObligationRegistry(self.db,owner_sessions=other,runtime_sessions=self.runtime,
    policy_registry=self.policies,owner_id="FGT")
if __name__=="__main__":unittest.main()
