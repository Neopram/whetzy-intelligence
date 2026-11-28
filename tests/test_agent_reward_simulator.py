import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.ledger import EventLedger
from wi.agent_contribution_projection import AgentContributionProjection
from wi.agent_reward_simulator import AgentRewardSimulator,AgentRewardSimulationError

class Owner:
 def verify(self,t):
  if t!="owner": raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class RewardSimulationTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.sqlite"
  self.ledger=EventLedger(self.db);self.owner=Owner()
  self.projection=AgentContributionProjection(ledger=self.ledger,owner_sessions=self.owner,
   agent_ids=["a","b","c","d"],owner_id="FGT")
  self.sim=AgentRewardSimulator(projection=self.projection)
  for agent,points,sample in [("a",100,20),("b",80,15),("c",40,10),("d",20,5)]:
   self.ledger.append(actor_id="auditor",actor_version="audit:v1",domain="core",
    event_type="merit.assessed",aggregate_id=agent,correlation_id=agent,payload={
     "tier":"GOLD","non_financial_points":points,"sample_size":sample,
     "evidence_refs":["evidence:"+agent],"integrity_flags":[],"permissions_changed":False})
 def tearDown(self): self.tmp.cleanup()
 def test_simulation_is_deterministic_and_non_financial(self):
  a=self.sim.simulate(owner_session="owner",recognition_slots=100,max_agent_share_percent=40)
  b=self.sim.simulate(owner_session="owner",recognition_slots=100,max_agent_share_percent=40)
  self.assertEqual(a,b)
  self.assertEqual("SIMULATION_ONLY_NOT_AWARD",a["status"])
  self.assertFalse(a["transferable"])
  self.assertFalse(a["token_balance_created"])
  self.assertIsNone(a["financial_value"])
  self.assertEqual(100,a["scenarios"]["CAPPED_EVIDENCE_WEIGHTED"]["total_slots"])
  self.assertTrue(all(x["recognition_slots"]<=40 for x in a["scenarios"]["CAPPED_EVIDENCE_WEIGHTED"]["allocations"]))
 def test_invalid_or_infeasible_simulation_inputs_rejected(self):
  with self.assertRaises(AgentRewardSimulationError):
   self.sim.simulate(owner_session="owner",recognition_slots=0)
  with self.assertRaises(AgentRewardSimulationError):
   self.sim.simulate(owner_session="owner",recognition_slots=100,max_agent_share_percent=10)
if __name__=="__main__": unittest.main()
