import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.ledger import EventLedger
from wi.agent_contribution_projection import AgentContributionProjection,ContributionProjectionDenied

class Owner:
 def verify(self,t):
  if t!="owner": raise PermissionError()
  return SimpleNamespace(owner_id="FGT")

class ContributionProjectionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.sqlite"
  self.ledger=EventLedger(self.db);self.owner=Owner()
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
 def test_owner_authentication_and_bounded_limits(self):
  with self.assertRaises(ContributionProjectionDenied):
   self.projection.snapshot(owner_session="bad")
  with self.assertRaises(ValueError):
   self.projection.snapshot(owner_session="owner",limit_agents=0)
if __name__=="__main__": unittest.main()
