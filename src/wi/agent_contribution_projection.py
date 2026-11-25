"""Read-only, evidence-linked contribution projection over the canonical EventLedger.

No second contribution ledger, token balance, wallet, payable or permission grant is
created. Merit remains non-financial recognition only.
"""
from __future__ import annotations
from typing import Any
from .ledger import EventLedger

class ContributionProjectionDenied(PermissionError): pass

class AgentContributionProjection:
 def __init__(self,*,ledger:EventLedger,owner_sessions:Any,agent_ids:list[str],owner_id:str="FGT"):
  if ledger is None or owner_sessions is None or owner_id!="FGT": raise ValueError("FGT Owner authority and canonical EventLedger required")
  if not isinstance(agent_ids,list) or any(not isinstance(x,str) or not x.strip() for x in agent_ids): raise ValueError("agent_ids must be a list of identities")
  self.ledger=ledger;self.owner_sessions=owner_sessions;self.agent_ids=tuple(dict.fromkeys(agent_ids));self.owner_id=owner_id
 def _owner(self,token):
  try: ident=self.owner_sessions.verify(token)
  except Exception as exc: raise ContributionProjectionDenied("Authenticated FGT Owner session required") from exc
  if getattr(ident,"owner_id",None)!=self.owner_id: raise ContributionProjectionDenied("Only FGT may view institutional contribution evidence")
 def snapshot(self,*,owner_session:str,limit_agents:int=100,events_per_agent:int=1000)->dict[str,Any]:
  self._owner(owner_session)
  if isinstance(limit_agents,bool) or not isinstance(limit_agents,int) or not 1<=limit_agents<=200: raise ValueError("limit_agents must be 1..200")
  if isinstance(events_per_agent,bool) or not isinstance(events_per_agent,int) or not 1<=events_per_agent<=5000: raise ValueError("events_per_agent must be 1..5000")
  agents=[]
  for agent_id in self.agent_ids[:limit_agents]:
   events=self.ledger.list_events(aggregate_id=agent_id,limit=events_per_agent)
   contributions=[]
   for event in events:
    if event.event_type!="merit.assessed": continue
    payload=event.payload
    flags=payload.get("integrity_flags",[])
    void=payload.get("tier")=="VOID" or bool(flags)
    contributions.append({
     "event_id":event.event_id,"at":event.timestamp_utc,"evaluator_id":event.actor_id,
     "department":event.domain,"tier":payload.get("tier","UNKNOWN"),
     "score":payload.get("score"),"non_financial_points":payload.get("non_financial_points",0),
     "dimensions":payload.get("dimensions",{}),"weights":payload.get("weights",{}),
     "sample_size":payload.get("sample_size",0),"evidence_refs":payload.get("evidence_refs",[]),
     "integrity_flags":flags,"rubric_version":payload.get("rubric_version"),
     "evidence_state":"VOID_INTEGRITY_FLAG" if void else "INDEPENDENTLY_ASSESSED_NOT_EXTERNAL_VERIFIED",
     "permissions_changed":False,"financial_value":None})
   valid=[x for x in contributions if x["evidence_state"]!="VOID_INTEGRITY_FLAG"]
   agents.append({
    "agent_id":agent_id,"contribution_count":len(contributions),
    "independently_assessed_count":len(valid),
    "void_count":len(contributions)-len(valid),
    "non_financial_points":sum(int(x["non_financial_points"] or 0) for x in valid),
    "sample_size_total":sum(int(x["sample_size"] or 0) for x in valid),
    "latest_assessment_at":contributions[-1]["at"] if contributions else None,
    "contributions":contributions,
    "reputation_scalar":"NOT_COMPUTED",
    "authority_effect":"NONE","financial_entitlement":"NONE"})
  return {"as_of":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(timespec="seconds"),
   "source":"CANONICAL_APPEND_ONLY_EVENT_LEDGER","agents":agents,
   "totals":{"agents_included":len(agents),
    "assessments":sum(x["contribution_count"] for x in agents),
    "independent_assessments":sum(x["independently_assessed_count"] for x in agents),
    "void_assessments":sum(x["void_count"] for x in agents),
    "non_financial_points":sum(x["non_financial_points"] for x in agents)},
   "policy":{"transferable_points":False,"token_balances":False,"cash_or_payables":False,
    "permissions_from_merit":False,"owner_reserved_actions":True,
    "external_provider_or_whetzy_contributions":False}}
