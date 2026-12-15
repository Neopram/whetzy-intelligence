import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from wi.ledger import EventLedger
from wi.agent_contribution_projection import AgentContributionProjection,ContributionProjectionDenied

class Owner:
 def __init__(self,database):
  self.database=str(Path(database).resolve());self.owner_id="FGT";self.revoked=False
 def verify(self,t,*,_connection=None):
  if t!="owner" or self.revoked: raise PermissionError()
  if _connection is not None and not _connection.in_transaction: raise PermissionError()
  return SimpleNamespace(owner_id="FGT",nonce="owner-session")

class ContributionProjectionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.sqlite"
  self.ledger=EventLedger(self.db);self.owner=Owner(self.db)
  self.projection=AgentContributionProjection(ledger=self.ledger,owner_sessions=self.owner,
   agent_ids=["agent-a","agent-b"],owner_id="FGT")
 def tearDown(self): self.tmp.cleanup()
 def add(self,agent,evaluator,tier,points,flags=None):
  return self.ledger.append(actor_id=evaluator,actor_version="auditor:v1",domain="core",
   event_type="merit.assessed",aggregate_id=agent,correlation_id=agent,payload={
    "score":0.91,"tier":tier,"non_financial_points":points,
    "dimensions":{"correctness":1.0},"weights":{"correctness":1.0},
    "sample_size":12,"evidence_refs":["artifact:sha256:abc"],
    "integrity_flags":flags or [],"rubric_version":"1.0.0","permissions_changed":False})
 def test_projection_uses_canonical_ledger_and_keeps_void_separate(self):
  self.add("agent-a","auditor","GOLD",91)
  self.add("agent-a","auditor","VOID",0,["fabricated_evidence"])
  result=self.projection.snapshot(owner_session="owner")
  a=next(x for x in result["agents"] if x["agent_id"]=="agent-a")
  self.assertEqual(2,a["contribution_count"])
  self.assertEqual(1,a["independently_assessed_count"])
  self.assertEqual(1,a["void_count"])
  self.assertEqual(91,a["non_financial_points"])
  self.assertEqual("NOT_COMPUTED",a["reputation_scalar"])
  self.assertFalse(result["policy"]["transferable_points"])
  self.assertFalse(result["policy"]["permissions_from_merit"])
 def test_constructor_rejects_owner_authority_bound_to_another_database(self):
  other=Owner(Path(self.tmp.name)/"other.sqlite")
  with self.assertRaises(ValueError):
   AgentContributionProjection(ledger=self.ledger,owner_sessions=other,
    agent_ids=["agent-a"],owner_id="FGT")
 def test_projection_revalidates_owner_inside_canonical_ledger_transaction(self):
  original=self.owner.verify;transactions=[]
  def verify(token,*,_connection=None):
   if _connection is not None:
    self.assertTrue(_connection.in_transaction)
    transactions.append(_connection)
   return original(token,_connection=_connection)
  with patch.object(self.owner,"verify",side_effect=verify):
   self.projection.snapshot(owner_session="owner")
  self.assertEqual(len(transactions),1)
 def test_owner_revocation_between_preflight_and_projection_read_is_fenced(self):
  original=self.owner.verify
  def revoke_after_preflight(token,*,_connection=None):
   identity=original(token,_connection=_connection)
   if _connection is None:self.owner.revoked=True
   return identity
  with patch.object(self.owner,"verify",side_effect=revoke_after_preflight):
   with self.assertRaises(ContributionProjectionDenied):
    self.projection.snapshot(owner_session="owner")
 def test_owner_authentication_and_bounded_limits(self):
  with self.assertRaises(ContributionProjectionDenied):
   self.projection.snapshot(owner_session="bad")
  with self.assertRaises(ValueError):
   self.projection.snapshot(owner_session="owner",limit_agents=0)
  with self.assertRaises(ValueError):
   self.projection.snapshot(owner_session="owner",limit_agents=True)
if __name__=="__main__": unittest.main()
