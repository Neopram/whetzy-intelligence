import sqlite3,tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from types import SimpleNamespace
from wi.external_provider_registry import ExternalProviderRegistry,ExternalProviderError

class Owner:
 def __init__(self,database):self.database=str(Path(database).resolve());self.transaction_checks=[]
 def verify(self,t,*,_connection=None):
  if t!="owner": raise PermissionError()
  self.transaction_checks.append(_connection is not None and _connection.in_transaction)
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def __init__(self,database):self.database=str(Path(database).resolve())
 def verify(self,t,*,_connection=None):
  if t!="reviewer": raise PermissionError()
  if _connection is None or not _connection.in_transaction:raise AssertionError("Reviewer verification must remain inside the consuming transaction")
  return {},SimpleNamespace(agent_id="QA_REVIEWER",enabled=True,departments=("quality-assurance",))
class ExternalProviderRegistryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner=Owner(self.db)
  self.runtime=Runtime(self.db)
  self.s=ExternalProviderRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)
 def tearDown(self): self.tmp.cleanup()
 def provider(self):
  return self.s.register_provider(owner_session="owner",display_label="Candidate studio",
   legal_entity_ref="legal:entity:1",accountable_person_ref="person:accountable:1",
   jurisdiction_code="GR",legal_status_ref="legal:status:1",tax_status_ref="tax:status:1",
   terms_acceptance_ref="terms:accepted:1",privacy_review_ref="privacy:review:1",
   data_processing_role="NONE")
 def capability(self,provider_id):
  return self.s.record_capability(owner_session="owner",provider_id=provider_id,
   capability_name="document-review",version=1,
   scope={"allowed_tools":["read_document"],"allowed_data_classes":["PUBLIC"],"deliverable_types":["review_report"]},
   evidence_refs=["skill:evidence:1","work:evidence:1"],
   expires_at=(datetime.now(timezone.utc)+timedelta(days=30)).isoformat())
 def test_provider_dossier_is_not_identity_verification_or_access(self):
  p=self.provider()
  self.assertEqual("DOSSIER_RECORDED_NOT_VERIFIED",p["status"])
  self.assertEqual("DENIED",p["runtime_access"])
  row=self.s.list_providers(owner_session="owner")[0]
  self.assertNotIn("legal_entity_ref",row)
  self.assertEqual("NEVER_ASSIGNED",row["internal_agent_identity"])
 def test_capability_requires_verified_independent_reviewer_and_owner_approval(self):
  p=self.provider();c=self.capability(p["provider_id"])
  with self.assertRaises(PermissionError):
   self.s.review_capability(agent_token="bad",capability_id=c["capability_id"],
    decision="APPROVE_DOSSIER",rationale="review",evidence_ref="review:1",
    conflict_of_interest=False,conflict_declaration_ref="conflict:none:1")
  with self.assertRaises(ExternalProviderError):
   self.s.review_capability(agent_token="reviewer",capability_id=c["capability_id"],
    decision="APPROVE_DOSSIER",rationale="review",evidence_ref="review:1",
    conflict_of_interest=True,conflict_declaration_ref="conflict:yes:1")
  reviewed=self.s.review_capability(agent_token="reviewer",capability_id=c["capability_id"],
   decision="APPROVE_DOSSIER",rationale="Independent dossier review only",
   evidence_ref="review:1",conflict_of_interest=False,conflict_declaration_ref="conflict:none:1")
  self.assertEqual("REVIEWED_NOT_OWNER_APPROVED",reviewed["status"])
  approved=self.s.approve_capability(owner_session="owner",capability_id=c["capability_id"],
   approval_evidence_ref="founder:approval:1")
  self.assertEqual("OWNER_APPROVED_NOT_AUTHORIZED",approved["status"])
  self.assertEqual("DENIED",approved["job_authority"])
 def test_capability_versions_are_monotonic_and_scope_is_exact(self):
  p=self.provider();self.capability(p["provider_id"])
  with self.assertRaises(ExternalProviderError):
   self.s.record_capability(owner_session="owner",provider_id=p["provider_id"],
    capability_name="document-review",version=1,
    scope={"allowed_tools":[],"allowed_data_classes":[],"deliverable_types":[]},
    evidence_refs=["e"],expires_at=(datetime.now(timezone.utc)+timedelta(days=5)).isoformat())
  with self.assertRaises(ExternalProviderError):
   self.s.record_capability(owner_session="owner",provider_id=p["provider_id"],
    capability_name="unsafe",version=1,
    scope={"allowed_tools":["*"],"allowed_data_classes":["SECRET"],"deliverable_types":[],"unbounded":True},
    evidence_refs=["e"],expires_at=(datetime.now(timezone.utc)+timedelta(days=5)).isoformat())
 def test_owner_checks_are_bound_to_provider_registry_transactions(self):
  self.owner.transaction_checks.clear()
  p=self.provider();self.s.list_providers(owner_session="owner")
  c=self.capability(p["provider_id"]);self.s.list_capabilities(owner_session="owner")
  self.s.review_capability(agent_token="reviewer",capability_id=c["capability_id"],
   decision="APPROVE_DOSSIER",rationale="Independent review",evidence_ref="review:1",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none:1")
  self.s.approve_capability(owner_session="owner",capability_id=c["capability_id"],
   approval_evidence_ref="founder:approval:1")
  self.s.revoke_provider(owner_session="owner",provider_id=p["provider_id"],
   evidence_ref="revocation:1",reason="Owner test")
  self.assertEqual(len(self.owner.transaction_checks),6)
  self.assertTrue(all(self.owner.transaction_checks))
 def test_revocation_cascades_to_capabilities_and_is_audited(self):
  p=self.provider();c=self.capability(p["provider_id"])
  r=self.s.revoke_provider(owner_session="owner",provider_id=p["provider_id"],
   evidence_ref="revocation:1",reason="Founder decision")
  self.assertTrue(r["capabilities_revoked"])
  self.assertEqual("REVOKED",self.s.list_capabilities(owner_session="owner")[0]["status"])
  with self.assertRaises(ExternalProviderError):
   self.capability(p["provider_id"])
  with sqlite3.connect(self.db) as db:
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("UPDATE external_provider_events SET payload_json='{}' WHERE provider_id=?",(p["provider_id"],))
if __name__=="__main__": unittest.main()
