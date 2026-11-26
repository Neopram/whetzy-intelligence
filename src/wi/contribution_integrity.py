"""Read-only integrity signals for merit/contribution evidence.

Signals are review prompts, never automatic findings, sanctions, score changes or
permission changes. The EventLedger remains the sole source of history.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from typing import Any
from .ledger import EventLedger

class ContributionIntegrityDenied(PermissionError): pass

class ContributionIntegrityAnalyzer:
 def __init__(self,*,ledger:EventLedger,owner_sessions:Any,agent_ids:list[str],owner_id:str="FGT"):
  if ledger is None or owner_sessions is None or owner_id!="FGT": raise ValueError("FGT Owner and EventLedger required")
  if not isinstance(agent_ids,list) or any(not isinstance(x,str) or not x.strip() for x in agent_ids): raise ValueError("agent_ids must be valid identities")
  self.ledger=ledger;self.owner_sessions=owner_sessions;self.agent_ids=tuple(dict.fromkeys(agent_ids));self.owner_id=owner_id
 def _owner(self,token):
  try: identity=self.owner_sessions.verify(token)
  except Exception as exc: raise ContributionIntegrityDenied("Authenticated FGT Owner session required") from exc
  if getattr(identity,"owner_id",None)!=self.owner_id: raise ContributionIntegrityDenied("FGT Owner authorization required")
 def analyze(self,*,owner_session:str,events_per_agent:int=1000)->dict[str,Any]:
  self._owner(owner_session)
  if isinstance(events_per_agent,bool) or not isinstance(events_per_agent,int) or not 1<=events_per_agent<=5000: raise ValueError("events_per_agent must be 1..5000")
  reviews=[];evidence_owners=defaultdict(list);reviewer_counts=Counter();reviewed_pairs=set()
  for agent_id in self.agent_ids:
   for event in self.ledger.list_events(aggregate_id=agent_id,limit=events_per_agent):
    if event.event_type!="merit.assessed": continue
    reviewer=event.actor_id;reviewee=agent_id;payload=event.payload
    refs=payload.get("evidence_refs",[]) if isinstance(payload,dict) else []
    reviews.append({"reviewer_id":reviewer,"reviewee_id":reviewee,"event_id":event.event_id,
      "evidence_refs":refs,"tier":payload.get("tier"),"integrity_flags":payload.get("integrity_flags",[])})
    reviewer_counts[reviewer]+=1;reviewed_pairs.add((reviewer,reviewee))
    for ref in refs:
     if isinstance(ref,str) and ref.strip(): evidence_owners[ref].append({"reviewer_id":reviewer,"reviewee_id":reviewee,"event_id":event.event_id})
  flags=[]
  for item in reviews:
   if item["reviewer_id"]==item["reviewee_id"]:
    flags.append({"kind":"SELF_REVIEW","severity":"HIGH","event_ids":[item["event_id"]],"agents":[item["reviewee_id"]]})
  for ref,owners in evidence_owners.items():
   unique={(x["reviewer_id"],x["reviewee_id"],x["event_id"]) for x in owners}
   if len(unique)>1:
    flags.append({"kind":"DUPLICATE_EVIDENCE_REFERENCE","severity":"REVIEW","evidence_ref":ref,
      "event_ids":sorted({x["event_id"] for x in owners}),
      "agents":sorted({x["reviewer_id"] for x in owners}|{x["reviewee_id"] for x in owners})})
  reciprocal=set()
  for reviewer,reviewee in reviewed_pairs:
   if reviewer!=reviewee and (reviewee,reviewer) in reviewed_pairs:
    reciprocal.add(tuple(sorted((reviewer,reviewee))))
  for a,b in sorted(reciprocal):
   flags.append({"kind":"RECIPROCAL_REVIEW_PAIR","severity":"HIGH","agents":[a,b],"event_ids":[]})
  total=len(reviews)
  for reviewer,count in reviewer_counts.items():
   if total>=3 and count/total>0.5:
    flags.append({"kind":"REVIEWER_CONCENTRATION","severity":"REVIEW","agents":[reviewer],
      "assessment_count":count,"assessment_total":total})
  return {"source":"CANONICAL_APPEND_ONLY_EVENT_LEDGER","assessment_count":total,
   "reviewer_count":len(reviewer_counts),"flags":flags,
   "reviewer_distribution":dict(reviewer_counts),
   "policy":{"automatic_sanctions":False,"automatic_score_changes":False,
    "automatic_permission_changes":False,"human_review_required":True,
    "false_positive_warning":"Signals are triage prompts, not proof of collusion or misconduct."}}
