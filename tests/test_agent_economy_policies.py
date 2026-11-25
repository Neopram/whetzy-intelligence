import sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.agent_economy_policies import AgentEconomyPolicyRegistry,AgentEconomyPolicyError

class Owner:
 def verify(self,t):
  if t!="owner": raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class PolicyRegistryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.registry=AgentEconomyPolicyRegistry(self.db,owner_sessions=Owner())
 def tearDown(self): self.tmp.cleanup()
 def create(self,**kwargs):
  p={"owner_session":"owner","policy_name":"merit-recognition","version":1,
   "max_agent_share_percent":40,"min_assessments":1,"minimum_sample_size":5,
   "policy_evidence_ref":"policy:evidence","supersedes_policy_id":None}
  p.update(kwargs);return self.registry.create_policy(**p)
 def test_policy_is_versioned_nonfinancial_and_requires_owner_approval(self):
  p=self.create()
  self.assertEqual("DRAFT",p["status"])
  self.assertFalse(p["transferable"])
  approved=self.registry.approve_for_simulation(owner_session="owner",policy_id=p["policy_id"],approval_evidence_ref="FGT:policy-approval")
  self.assertEqual("APPROVED_FOR_SIMULATION_ONLY",approved["status"])
  row=self.registry.get_policy(owner_session="owner",policy_id=p["policy_id"])
  self.assertEqual(0,row["financial_value_minor"])
  self.assertEqual(0,row["tokenization"])
  self.assertEqual(0,row["permission_grants"])
 def test_monotonic_versions_and_suspension_are_append_only(self):
  p=self.create()
  with self.assertRaises(AgentEconomyPolicyError): self.create()
  self.registry.approve_for_simulation(owner_session="owner",policy_id=p["policy_id"],approval_evidence_ref="FGT:approval")
  self.registry.suspend_policy(owner_session="owner",policy_id=p["policy_id"],evidence_ref="FGT:suspend",reason="policy review")
  self.assertEqual("SUSPENDED",self.registry.get_policy(owner_session="owner",policy_id=p["policy_id"])["status"])
  with sqlite3.connect(self.db) as db:
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("UPDATE agent_economy_policies SET max_agent_share_percent=90 WHERE policy_id=?",(p["policy_id"],))
if __name__=="__main__": unittest.main()
