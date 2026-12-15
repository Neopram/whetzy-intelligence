import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.ledger import EventLedger
from wi.agent_contribution_projection import AgentContributionProjection
from wi.agent_reward_simulator import AgentRewardSimulator,AgentRewardSimulationError
from wi.agent_economy_policies import AgentEconomyPolicyRegistry

class Owner:
 def __init__(self,database):
  self.database=str(Path(database).resolve());self.owner_id="FGT";self.revoked=False
 def verify(self,t,*,_connection=None):
  if t!="owner" or self.revoked: raise PermissionError()
  if _connection is not None and not _connection.in_transaction: raise PermissionError()
  return SimpleNamespace(owner_id="FGT",nonce="owner-session")
class RewardSimulationTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.sqlite"
  self.ledger=EventLedger(self.db);self.owner=Owner(self.db)
  self.projection=AgentContributionProjection(ledger=self.ledger,owner_sessions=self.owner,
   agent_ids=["a","b","c","d"],owner_id="FGT")
  self.policy_registry=AgentEconomyPolicyRegistry(self.db,owner_sessions=self.owner,owner_id="FGT")
  self.sim=AgentRewardSimulator(projection=self.projection,policy_registry=self.policy_registry)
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
 def test_scenarios_conserve_slots_and_capped_scenario_respects_share_limit(self):
  result=self.sim.simulate(owner_session="owner",recognition_slots=100,max_agent_share_percent=25)
  for scenario in result["scenarios"].values():
   self.assertEqual(100,scenario["total_slots"])
   self.assertTrue(all(x["recognition_slots"]>=0 for x in scenario["allocations"]))
  capped=result["scenarios"]["CAPPED_EVIDENCE_WEIGHTED"]
  self.assertTrue(all(x["recognition_slots"]<=25 for x in capped["allocations"]))
 def test_policy_simulation_requires_fgt_approval_and_never_awards(self):
  policy=self.policy_registry.create_policy(owner_session="owner",policy_name="merit",
   version=1,max_agent_share_percent=40,min_assessments=1,minimum_sample_size=1,
   policy_evidence_ref="policy:evidence")
  with self.assertRaises(AgentRewardSimulationError):
   self.sim.simulate_with_policy(owner_session="owner",policy_id=policy["policy_id"],recognition_slots=100)
  self.policy_registry.approve_for_simulation(owner_session="owner",policy_id=policy["policy_id"],
   approval_evidence_ref="FGT:policy-approval")
  result=self.sim.simulate_with_policy(owner_session="owner",policy_id=policy["policy_id"],recognition_slots=100)
  self.assertEqual("SIMULATION_ONLY_NOT_AWARD",result["status"])
  self.assertEqual("APPROVED_FOR_SIMULATION_ONLY",result["policy_status"])
  self.assertFalse(result["transferable"])
  self.assertFalse(result["token_balance_created"])
  self.assertIsNone(result["financial_value"])
  self.assertFalse(result["permissions_changed"])
 def test_boolean_simulation_parameters_are_rejected(self):
  for kwargs in (
   {"recognition_slots":True},{"max_agent_share_percent":True},
   {"min_assessments":True},{"minimum_sample_size":True}
  ):
   with self.subTest(kwargs=kwargs),self.assertRaises(AgentRewardSimulationError):
    self.sim.simulate(owner_session="owner",**kwargs)
 def test_empty_projection_returns_no_award(self):
  empty=AgentContributionProjection(ledger=self.ledger,owner_sessions=self.owner,
   agent_ids=["no-assessments"],owner_id="FGT")
  result=AgentRewardSimulator(projection=empty).simulate(owner_session="owner",recognition_slots=10)
  self.assertEqual("SIMULATION_ONLY_NOT_AWARD",result["status"])
  self.assertEqual("NO_VALID_INDEPENDENT_ASSESSMENTS",result["no_award_reason"])
  self.assertEqual(0,result["eligible_agents"])
  self.assertFalse(result["transferable"])
 def test_invalid_or_infeasible_simulation_inputs_rejected(self):
  with self.assertRaises(AgentRewardSimulationError):
   self.sim.simulate(owner_session="owner",recognition_slots=0)
  with self.assertRaises(AgentRewardSimulationError):
   self.sim.simulate(owner_session="owner",recognition_slots=100,max_agent_share_percent=10)
if __name__=="__main__": unittest.main()
