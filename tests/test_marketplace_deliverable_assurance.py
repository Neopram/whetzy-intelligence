import sqlite3,tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from types import SimpleNamespace
from wi.external_provider_registry import ExternalProviderRegistry
from wi.marketplace_job_contracts import MarketplaceJobContracts
from wi.marketplace_deliverable_assurance import MarketplaceDeliverableAssurance,MarketplaceAssuranceError

class Owner:
 def __init__(self,database):self.database=str(Path(database).resolve())
 def verify(self,t,*,_connection=None):
  if t!="owner": raise PermissionError()
  if _connection is None or not _connection.in_transaction:
   raise AssertionError("Owner proof must remain inside the consuming transaction")
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def __init__(self,database):self.database=str(Path(database).resolve())
 def verify(self,t,*,_connection=None):
  if t!="reviewer": raise PermissionError()
  if _connection is None or not _connection.in_transaction:raise AssertionError("Reviewer verification must remain inside the consuming transaction")
  return {},SimpleNamespace(agent_id="QA",departments=("quality-assurance",))
class MarketplaceAssuranceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner=Owner(self.db);self.runtime=Runtime(self.db)
  self.providers=ExternalProviderRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)
  self.jobs=MarketplaceJobContracts(self.db,owner_sessions=self.owner,provider_registry=self.providers)
  self.assurance=MarketplaceDeliverableAssurance(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)
  p=self.providers.register_provider(owner_session="owner",display_label="Candidate",legal_entity_ref="legal:1",
   accountable_person_ref="person:1",jurisdiction_code="GR",legal_status_ref="legal:2",tax_status_ref="tax:1",
   terms_acceptance_ref="terms:1",privacy_review_ref="privacy:1",data_processing_role="NONE")
  c=self.providers.record_capability(owner_session="owner",provider_id=p["provider_id"],capability_name="public-review",
   version=1,scope={"allowed_tools":["read_document"],"allowed_data_classes":["PUBLIC"],"deliverable_types":["review_report"]},
   evidence_refs=["cap:evidence"],expires_at=(datetime.now(timezone.utc)+timedelta(days=30)).isoformat())
  self.providers.review_capability(agent_token="reviewer",capability_id=c["capability_id"],decision="APPROVE_DOSSIER",
   rationale="Evidence review",evidence_ref="review:evidence",conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  self.providers.approve_capability(owner_session="owner",capability_id=c["capability_id"],approval_evidence_ref="FGT:cap:approve")
  self.job=self.jobs.create_draft(owner_session="owner",provider_id=p["provider_id"],capability_id=c["capability_id"],
   title="Public review",task_scope="Review a public document.",deliverable_types=["review_report"],
   acceptance_criteria=["Cite evidence"],deadline=(datetime.now(timezone.utc)+timedelta(days=10)).isoformat(),
   budget_minor=0,currency="EUR",confidentiality_ref="confidentiality:terms",ip_license_ref="ip:terms",cancellation_ref="stop:terms")
 def tearDown(self): self.tmp.cleanup()
 def test_submission_is_blocked_until_job_is_active(self):
  with self.assertRaises(MarketplaceAssuranceError):
   self.assurance.record_submission(owner_session="owner",job_id=self.job["job_id"],
    submission_ref="submission:ref",artifact_sha256="a"*64,evidence_refs=["evidence:1"])
  self.jobs.approve_draft(owner_session="owner",job_id=self.job["job_id"],approval_evidence_ref="FGT:job:approve")
  with self.assertRaises(MarketplaceAssuranceError):
   self.assurance.record_submission(owner_session="owner",job_id=self.job["job_id"],
    submission_ref="submission:ref",artifact_sha256="a"*64,evidence_refs=["evidence:1"])
  self.assertEqual([],self.assurance.list_assurance(owner_session="owner")["submissions"])
 def test_invalid_digest_and_unknown_dispute_are_rejected(self):
  with self.assertRaises(MarketplaceAssuranceError):
   self.assurance.record_submission(owner_session="owner",job_id="missing",submission_ref="s",artifact_sha256="bad",evidence_refs=["e"])
  with self.assertRaises(MarketplaceAssuranceError):
   self.assurance.open_dispute(owner_session="owner",submission_id="missing",category="QUALITY",reason="bad",evidence_ref="e")
if __name__=="__main__": unittest.main()
