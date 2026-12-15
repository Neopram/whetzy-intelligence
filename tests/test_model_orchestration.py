import tempfile
import unittest
from pathlib import Path
from wi.model_orchestration import (InferenceTask,InferenceUsageLedger,ModelCandidate,ModelRouter,
 AgentCapacity,NoEligibleProvider,ProviderCallError,QuotaExhausted,QuotaManager,QuotaPolicy,
 UniversalModelOrchestrator,WorkItem,WorkloadAllocator,credential_status)

def model(provider,quality=.8,enabled=True,quota=20,cost=0):
 return ModelCandidate(provider,"model",frozenset({"reasoning"}),frozenset({"PUBLIC"}),8192,
  quality,.9,.8,cost,cost,enabled,True,True,True,quota,"bench-1",512)
def task(**kw):
 d=dict(agent_id="agent-a",department_id="research",project_id="p1",task_id="t1",
  task_category="research",urgency="U2",importance="I1",data_class="PUBLIC",
  required_capabilities=frozenset({"reasoning"}),required_context=1000,min_quality=.5,max_cost_micros=0)
 d.update(kw); return InferenceTask(**d)
class Adapter:
 def __init__(self,error=None): self.error=error; self.calls=0
 def generate(self,**kw):
  self.calls+=1
  if self.error: raise self.error
  return {"text":"completed evidence-backed result","usage":{"input_tokens":10,"output_tokens":12}}
class OrchestrationTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); root=Path(self.tmp.name)
  self.usage=InferenceUsageLedger(root/"usage.sqlite")
  self.quota=QuotaManager(root/"quota.sqlite",QuotaPolicy(global_requests=10,
   department_requests={"research":10},agent_requests={"agent-a":10},
   project_requests={"p1":10},provider_requests={"a":10,"b":10},emergency_reserve_requests=2))
 def tearDown(self): self.tmp.cleanup()
 def test_private_data_and_unverified_models_are_rejected(self):
  with self.assertRaises(NoEligibleProvider):
   ModelRouter().route(task(data_class="CONFIDENTIAL"),[model("a")])
  bad=ModelCandidate("x","m",frozenset(),frozenset({"PUBLIC"}),1000,.9,.9,.9,
   enabled=True,available=True,terms_verified=False,quota_verified=True,quota_remaining=2)
  with self.assertRaises(NoEligibleProvider): ModelRouter().route(task(),[bad])
 def test_fallback_to_second_approved_provider(self):
  a,b=Adapter(ProviderCallError("RATE_LIMIT")),Adapter()
  engine=UniversalModelOrchestrator(router=ModelRouter(),candidates=[model("a",.95),model("b",.8)],
   adapters={"a":a,"b":b},quota_manager=self.quota,usage_ledger=self.usage,max_attempts=2)
  result=engine.execute(task=task(),prompt="public query")
  self.assertEqual(result.status,"SUCCEEDED"); self.assertEqual(result.provider_id,"b")
  self.assertEqual(result.attempts,2); self.assertEqual(a.calls,1); self.assertEqual(b.calls,1)
  with __import__('sqlite3').connect(self.quota.database) as db:
   count=db.execute("SELECT COUNT(*) FROM quota_reservations WHERE scope='global' AND status='CONSUMED'").fetchone()[0]
  self.assertEqual(count,2)
 def test_all_providers_unavailable_defers_not_fabricates(self):
  engine=UniversalModelOrchestrator(router=ModelRouter(),candidates=[model("a")],
   adapters={"a":Adapter(ProviderCallError("UNAVAILABLE"))},quota_manager=self.quota,usage_ledger=self.usage)
  result=engine.execute(task=task(),prompt="query")
  self.assertEqual(result.status,"DEFERRED"); self.assertIsNone(result.text)
  self.assertEqual(self.usage.aggregate("status")[0]["group"],"DEFERRED")

 def test_cost_ceiling_uses_estimated_per_request_token_budget(self):
  expensive=ModelCandidate("paid","m",frozenset({"reasoning"}),frozenset({"PUBLIC"}),8192,
   .9,.9,.9,1_000_000,1_000_000,True,True,True,True,10,"bench",100)
  with self.assertRaises(NoEligibleProvider):
   ModelRouter().route(task(max_cost_micros=0),[expensive])
  accepted=ModelRouter().route(task(max_cost_micros=1100),[expensive])
  self.assertEqual(accepted[0].candidate.provider_id,"paid")

 def test_quota_default_deny(self):
  closed=QuotaManager(self.usage.database,QuotaPolicy())
  with self.assertRaises(QuotaExhausted): closed.reserve(request_id="x",task=task(),provider_id="a")
 def test_emergency_reserve_is_not_spent_by_normal_work(self):
  for n in range(8): self.quota.reserve(request_id=str(n),task=task(task_id=str(n)),provider_id="a")
  with self.assertRaises(QuotaExhausted):
   self.quota.reserve(request_id="overflow",task=task(task_id="overflow"),provider_id="a")
  self.quota.reserve(request_id="emergency",task=task(task_id="incident",urgency="U0",importance="I0",emergency=True),provider_id="a")
 def test_usage_aggregation_is_metadata_only(self):
  self.usage.record(request_id="r",task=task(),provider_id="a",model_id="model",
   status="SUCCEEDED",attempts=1,input_tokens=10,output_tokens=20,latency_ms=4)
  row=self.usage.aggregate("agent_id")[0]
  self.assertEqual(row["input_tokens"],10); self.assertNotIn("prompt",row)
 def test_dual_priority_and_aging(self):
  now=1000000
  strategic=WorkItem("s","U4","I0",now,value_score=100)
  urgent_minor=WorkItem("u","U0","I4",now)
  self.assertGreater(strategic.priority_score(now),urgent_minor.priority_score(now))
  self.assertGreater(WorkItem("old","U4","I4",now-100000).priority_score(now),0)

 def test_specialist_assignment_uses_skills_capacity_and_quality(self):
  allocator=WorkloadAllocator()
  items=[WorkItem("security-review","U1","I1",1,required_capabilities=frozenset({"security"})),
         WorkItem("growth-research","U2","I2",2,required_capabilities=frozenset({"seo"}))]
  agents=[AgentCapacity("generalist",frozenset({"seo"}),quality_score=.7,reliability_score=.8),
          AgentCapacity("security",frozenset({"security"}),quality_score=.9,reliability_score=.9),
          AgentCapacity("offline",frozenset({"security","seo"}),available=False)]
  assigned=allocator.assign(items,agents)
  self.assertEqual([(x.task_id,x.agent_id) for x in assigned],
                   [("security-review","security"),("growth-research","generalist")])

 def test_allocator_skips_dependency_blocked_work(self):
  rows=[WorkItem("blocked","U0","I0",1,dependency_ready=False),WorkItem("ready","U3","I2",1)]
  self.assertEqual([x.task_id for x in WorkloadAllocator().order(rows)],["ready"])

 def test_consumed_requests_continue_to_count_against_quota(self):
  policy=QuotaPolicy(global_requests=1,department_requests={"research":5},
   agent_requests={"agent-a":5},project_requests={"p1":5},provider_requests={"a":5})
  manager=QuotaManager(self.usage.database,policy)
  reservation=manager.reserve(request_id="first",task=task(),provider_id="a")
  manager.settle(reservation)
  with self.assertRaises(QuotaExhausted):
   manager.reserve(request_id="second",task=task(task_id="second"),provider_id="a")
 def test_scoped_reservations_have_unique_rows_and_group_settlement(self):
  reservation=self.quota.reserve(request_id="grouped",task=task(),provider_id="a")
  with __import__('sqlite3').connect(self.quota.database) as db:
   rows=db.execute("SELECT id,scope,reservation_group,status FROM quota_reservations WHERE reservation_group=?",(reservation,)).fetchall()
  self.assertEqual(len(rows),5)
  self.assertEqual(len({row[0] for row in rows}),5)
  self.assertEqual({row[1] for row in rows},{"global","department","agent","project","provider"})
  self.assertTrue(all(row[3]=="RESERVED" for row in rows))
  self.quota.settle(reservation)
  with __import__('sqlite3').connect(self.quota.database) as db:
   statuses=db.execute("SELECT DISTINCT status FROM quota_reservations WHERE reservation_group=?",(reservation,)).fetchall()
  self.assertEqual(statuses,[("CONSUMED",)])

 def test_secret_presence_never_returns_value(self):
  result=credential_status("WI_TEST_PROVIDER_KEY",{"WI_TEST_PROVIDER_KEY":"topsecret"})
  self.assertTrue(result["configured"]); self.assertFalse(result["value_exposed"])
  self.assertNotIn("topsecret",str(result))
if __name__=="__main__": unittest.main()
