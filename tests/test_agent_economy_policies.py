import sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from wi.agent_economy_policies import AgentEconomyPolicyRegistry,AgentEconomyPolicyError

class Owner:
 def __init__(self,database):
  self.database=str(Path(database).resolve());self.owner_id="FGT";self.revoked=False
 def verify(self,t,*,_connection=None):
  if t!="owner" or self.revoked: raise PermissionError()
  return SimpleNamespace(owner_id="FGT",nonce="owner-session")
class PolicyRegistryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner=Owner(self.db)
  self.registry=AgentEconomyPolicyRegistry(self.db,owner_sessions=self.owner)
 def tearDown(self): self.tmp.cleanup()
 def create(self,**kwargs):
  p={"owner_session":"owner","policy_name":"merit-recognition","version":1,
   "max_agent_share_percent":40,"min_assessments":1,"minimum_sample_size":5,
   "policy_evidence_ref":"policy:evidence","supersedes_policy_id":None}
  p.update(kwargs);return self.registry.create_policy(**p)
 def _revoke_after_preflight(self):
  original=self.owner.verify
  def verify(token,*,_connection=None):
   identity=original(token,_connection=_connection)
   if _connection is None: self.owner.revoked=True
   return identity
  return verify
 def test_owner_revocation_between_preflight_and_policy_mutations_is_fenced(self):
  with patch.object(self.owner,"verify",side_effect=self._revoke_after_preflight()):
   with self.assertRaises(PermissionError): self.create()
  with sqlite3.connect(self.db) as db:
   self.assertEqual(db.execute("SELECT COUNT(*) FROM agent_economy_policies").fetchone()[0],0)
  self.owner.revoked=False
  policy=self.create()
  with patch.object(self.owner,"verify",side_effect=self._revoke_after_preflight()):
   with self.assertRaises(PermissionError):
    self.registry.approve_for_simulation(owner_session="owner",policy_id=policy["policy_id"],approval_evidence_ref="FGT:approval")
  self.owner.revoked=False
  self.assertEqual(self.registry.get_policy(owner_session="owner",policy_id=policy["policy_id"])["status"],"DRAFT")
  self.registry.approve_for_simulation(owner_session="owner",policy_id=policy["policy_id"],approval_evidence_ref="FGT:approval")
  with patch.object(self.owner,"verify",side_effect=self._revoke_after_preflight()):
   with self.assertRaises(PermissionError):
    self.registry.suspend_policy(owner_session="owner",policy_id=policy["policy_id"],evidence_ref="FGT:suspend",reason="review")
  self.owner.revoked=False
  self.assertEqual(self.registry.get_policy(owner_session="owner",policy_id=policy["policy_id"])["status"],"APPROVED_FOR_SIMULATION_ONLY")
 def test_constructor_rejects_owner_authority_bound_to_another_database(self):
  other=Owner(Path(self.tmp.name)/"other.sqlite")
  with self.assertRaises(ValueError):
   AgentEconomyPolicyRegistry(self.db,owner_sessions=other)
 def test_privileged_reads_revalidate_owner_inside_their_transactions(self):
  policy=self.create()
  original=self.owner.verify
  transactions=[]
  def verify(token,*,_connection=None):
   if _connection is not None:
    self.assertTrue(_connection.in_transaction)
    transactions.append(_connection)
   return original(token,_connection=_connection)
  with patch.object(self.owner,"verify",side_effect=verify):
   self.registry.get_policy(owner_session="owner",policy_id=policy["policy_id"])
   self.registry.list_policies(owner_session="owner")
  self.assertEqual(len(transactions),2)
 def test_owner_revocation_between_preflight_and_policy_reads_is_fenced(self):
  policy=self.create()
  with patch.object(self.owner,"verify",side_effect=self._revoke_after_preflight()):
   with self.assertRaises(PermissionError):
    self.registry.get_policy(owner_session="owner",policy_id=policy["policy_id"])
  self.owner.revoked=False
  with patch.object(self.owner,"verify",side_effect=self._revoke_after_preflight()):
   with self.assertRaises(PermissionError):
    self.registry.list_policies(owner_session="owner")
  self.owner.revoked=False
  self.assertEqual(self.registry.get_policy(owner_session="owner",policy_id=policy["policy_id"])["status"],"DRAFT")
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
