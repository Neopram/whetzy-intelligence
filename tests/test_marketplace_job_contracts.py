import sqlite3,tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from types import SimpleNamespace
from wi.external_provider_registry import ExternalProviderRegistry
from wi.marketplace_job_contracts import MarketplaceJobContracts,MarketplaceJobError

class Owner:
 def __init__(self,database):self.database=str(Path(database).resolve())
 def verify(self,t,*,_connection=None):
  if t!="owner": raise PermissionError()
  if _connection is None or not _connection.in_transaction:
   raise AssertionError("Owner verification must remain inside the consuming transaction")
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def __init__(self,database):self.database=str(Path(database).resolve())
 def verify(self,t,*,_connection=None):
  if t!="reviewer": raise PermissionError()
  if _connection is None or not _connection.in_transaction:raise AssertionError("Reviewer verification must remain inside the consuming transaction")
  return {},SimpleNamespace(agent_id="QA",departments=("quality-assurance",))
class MarketplaceJobTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner=Owner(self.db);self.runtime=Runtime(self.db)
  self.providers=ExternalProviderRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)
  self.jobs=MarketplaceJobContracts(self.db,owner_sessions=self.owner,provider_registry=self.providers)
  p=self.providers.register_provider(owner_session="owner",display_label="Candidate",legal_entity_ref="legal:1",
   accountable_person_ref="person:1",jurisdiction_code="GR",legal_status_ref="legal:2",tax_status_ref="tax:1",
   terms_acceptance_ref="terms:1",privacy_review_ref="privacy:1",data_processing_role="NONE")
  self.provider_id=p["provider_id"]
  c=self.providers.record_capability(owner_session="owner",provider_id=self.provider_id,
   capability_name="public-review",version=1,
   scope={"allowed_tools":["read_document"],"allowed_data_classes":["PUBLIC"],"deliverable_types":["review_report"]},
   evidence_refs=["cap:evidence"],expires_at=(datetime.now(timezone.utc)+timedelta(days=30)).isoformat())
  self.capability_id=c["capability_id"]
  self.providers.review_capability(agent_token="reviewer",capability_id=self.capability_id,
   decision="APPROVE_DOSSIER",rationale="Evidence review",evidence_ref="review:evidence",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  self.providers.approve_capability(owner_session="owner",capability_id=self.capability_id,
   approval_evidence_ref="FGT:capability-approval")
 def tearDown(self): self.tmp.cleanup()
 def create(self,**kwargs):
  payload={"owner_session":"owner","provider_id":self.provider_id,"capability_id":self.capability_id,
   "title":"Review public documentation","task_scope":"Review a public document and return a factual report.",
   "deliverable_types":["review_report"],"acceptance_criteria":["Cite evidence","No personal data"],
   "deadline":(datetime.now(timezone.utc)+timedelta(days=10)).isoformat(),"budget_minor":0,"currency":"EUR",
   "confidentiality_ref":"confidentiality:terms","ip_license_ref":"ip:terms","cancellation_ref":"stop:terms"}
  payload.update(kwargs);return self.jobs.create_draft(**payload)
 def test_job_draft_is_zero_budget_and_never_activated_by_approval(self):
  draft=self.create()
  self.assertEqual("DRAFT_NOT_AUTHORIZED",draft["status"])
  approved=self.jobs.approve_draft(owner_session="owner",job_id=draft["job_id"],approval_evidence_ref="FGT:job-approval")
  self.assertEqual("OWNER_APPROVED_NOT_ACTIVATED",approved["status"])
  self.assertEqual("DISABLED",approved["activation"])
  self.assertEqual(0,self.jobs.list_jobs(owner_session="owner")[0]["budget_eur"])
 def test_nonzero_budget_and_capability_scope_expansion_are_rejected(self):
  with self.assertRaises(MarketplaceJobError): self.create(budget_minor=1)
  with self.assertRaises(MarketplaceJobError): self.create(deliverable_types=["payment_processing"])
 def test_unactivated_job_can_be_cancelled_and_terms_are_immutable(self):
  draft=self.create()
  with sqlite3.connect(self.db) as db:
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("UPDATE marketplace_job_contracts SET title='changed' WHERE job_id=?",(draft["job_id"],))
  cancelled=self.jobs.cancel_draft(owner_session="owner",job_id=draft["job_id"],
   evidence_ref="FGT:cancel",reason="scope withdrawn")
  self.assertEqual("CANCELLED",cancelled["status"])
if __name__=="__main__": unittest.main()
