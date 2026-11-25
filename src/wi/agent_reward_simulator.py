"""Deterministic non-financial recognition simulation; never issues rewards."""
from __future__ import annotations
from typing import Any
from .agent_contribution_projection import AgentContributionProjection

class AgentRewardSimulationError(ValueError): pass

class AgentRewardSimulator:
 def __init__(self,*,projection:AgentContributionProjection,policy_registry:Any=None):
  if projection is None: raise ValueError("Canonical contribution projection required")
  self.projection=projection;self.policy_registry=policy_registry
 @staticmethod
 def _allocate(slots:int,weights:dict[str,int],cap:int|None=None)->dict[str,int]:
  eligible={k:v for k,v in weights.items() if v>0}
  allocations={k:0 for k in weights}
  remaining=slots
  while remaining>0 and eligible:
   total=sum(eligible.values())
   quotas={k:(remaining*v)//total for k,v in eligible.items()}
   remainders={k:(remaining*v)%total for k,v in eligible.items()}
   progressed=0
   for k in sorted(eligible):
    room=slots if cap is None else max(0,cap-allocations[k])
    add=min(room,quotas[k])
    allocations[k]+=add;progressed+=add
   remaining-=progressed
   eligible={k:v for k,v in eligible.items() if cap is None or allocations[k]<cap}
   if remaining<=0 or not eligible: break
   ranked=sorted(eligible,key=lambda k:(remainders.get(k,0),k),reverse=True)
   for k in ranked:
    if remaining<=0: break
    allocations[k]+=1;remaining-=1
    if cap is not None and allocations[k]>=cap:
     eligible.pop(k,None)
   if progressed==0 and not ranked: break
  return allocations
 def simulate_with_policy(self,*,owner_session:str,policy_id:str,recognition_slots:int=100)->dict[str,Any]:
  if self.policy_registry is None: raise AgentRewardSimulationError("Versioned policy registry is not attached")
  policy=self.policy_registry.get_policy(owner_session=owner_session,policy_id=policy_id)
  if policy["status"]!="APPROVED_FOR_SIMULATION_ONLY":
   raise AgentRewardSimulationError("Only FGT-approved simulation policies may be used")
  result=self.simulate(owner_session=owner_session,recognition_slots=recognition_slots,
   max_agent_share_percent=policy["max_agent_share_percent"],
   min_assessments=policy["min_assessments"],minimum_sample_size=policy["minimum_sample_size"])
  result["policy_id"]=policy_id;result["policy_version"]=policy["version"]
  result["policy_status"]="APPROVED_FOR_SIMULATION_ONLY"
  return result
 @staticmethod
 def _gini(values:list[int])->float:
  if not values or sum(values)==0:return 0.0
  ordered=sorted(values);n=len(ordered);total=sum(ordered)
  return round((2*sum((i+1)*v for i,v in enumerate(ordered)))/(n*total)-(n+1)/n,6)
 def simulate(self,*,owner_session:str,recognition_slots:int=100,max_agent_share_percent:int=25,min_assessments:int=1,minimum_sample_size:int=1)->dict[str,Any]:
  if isinstance(recognition_slots,bool) or not isinstance(recognition_slots,int) or not 1<=recognition_slots<=10000:
   raise AgentRewardSimulationError("recognition_slots must be 1..10000 non-financial recognition units")
  if isinstance(max_agent_share_percent,bool) or not isinstance(max_agent_share_percent,int) or not 10<=max_agent_share_percent<=100:
   raise AgentRewardSimulationError("max_agent_share_percent must be 10..100")
  if isinstance(min_assessments,bool) or not isinstance(min_assessments,int) or not 1<=min_assessments<=1000:
   raise AgentRewardSimulationError("min_assessments must be 1..1000")
  if isinstance(minimum_sample_size,bool) or not isinstance(minimum_sample_size,int) or not 1<=minimum_sample_size<=10000:
   raise AgentRewardSimulationError("minimum_sample_size must be 1..10000")
  source=self.projection.snapshot(owner_session=owner_session,limit_agents=200,events_per_agent=5000)
  eligible=[x for x in source["agents"] if x["independently_assessed_count"]>=min_assessments
   and x["sample_size_total"]>=minimum_sample_size and x["non_financial_points"]>0]
  weights={x["agent_id"]:max(1,int(x["non_financial_points"])*max(1,int(x["sample_size_total"]))) for x in eligible}
  equal={x["agent_id"]:1 for x in eligible}
  if not eligible:
   return {"status":"SIMULATION_ONLY_NOT_AWARD","eligible_agents":0,"recognition_slots":recognition_slots,
    "scenarios":{"EQUAL":[],"EVIDENCE_WEIGHTED":[],"CAPPED_EVIDENCE_WEIGHTED":[]},"no_award_reason":"NO_VALID_INDEPENDENT_ASSESSMENTS",
    "transferable":False,"financial_value":None}
  cap=max(1,(recognition_slots*max_agent_share_percent)//100)
  if cap*len(eligible)<recognition_slots:
   raise AgentRewardSimulationError("Share cap is infeasible for the eligible agent count")
  scenarios={
   "EQUAL":self._allocate(recognition_slots,equal),
   "EVIDENCE_WEIGHTED":self._allocate(recognition_slots,weights),
   "CAPPED_EVIDENCE_WEIGHTED":self._allocate(recognition_slots,weights,cap=cap)}
  summaries={}
  for name,allocation in scenarios.items():
   values=list(allocation.values())
   summaries[name]={"allocations":[{"agent_id":k,"recognition_slots":v} for k,v in sorted(allocation.items())],
    "total_slots":sum(values),"top_share_percent":round(max(values,default=0)*100/recognition_slots,2),
    "gini":self._gini(values)}
  return {"status":"SIMULATION_ONLY_NOT_AWARD","eligible_agents":len(eligible),
   "recognition_slots":recognition_slots,"max_agent_share_percent":max_agent_share_percent,
   "evidence_source":"CANONICAL_EVENT_LEDGER_MERIT_ASSESSMENTS","scenarios":summaries,
   "fairness_note":"Simulation only. No recognition, career event, entitlement, payment or transfer is created.",
   "transferable":False,"token_balance_created":False,"financial_value":None,
   "permissions_changed":False,"owner_approval_required_for_any_real_recognition":True}
