"""W10.4 Decimal-only descriptive exposure and owner-defined stress scenarios."""
from __future__ import annotations
from collections import defaultdict
from decimal import Decimal, InvalidOperation, localcontext
import hashlib, json, re
from datetime import datetime, timezone
from typing import Any
from .founder_portfolio_reconciliation import FounderPortfolioReconciliationRegistry

class FounderPortfolioRiskError(ValueError): pass
_DECIMAL=re.compile(r"-?(?:0|[1-9][0-9]{0,37})(?:\.[0-9]{1,18})?")
_DIMENSIONS={"subject_ref","issuer_ref","asset_class"}

def _d(value,field):
 if not isinstance(value,str) or not _DECIMAL.fullmatch(value):
  raise FounderPortfolioRiskError(f"{field} must be a bounded decimal string")
 try: result=Decimal(value)
 except InvalidOperation as exc: raise FounderPortfolioRiskError(f"{field} is invalid") from exc
 if not result.is_finite():raise FounderPortfolioRiskError(f"{field} must be finite")
 return result

def _fmt(value): return format(value,"f")

class FounderPortfolioRiskAnalytics:
 """Computes source-bound descriptive exposure; never recommends or submits trades."""
 def __init__(self,*,owner_sessions:Any,reconciliation_registry:FounderPortfolioReconciliationRegistry,owner_id="FGT"):
  if owner_sessions is None or reconciliation_registry is None or owner_id!="FGT":
   raise ValueError("FGT Owner and portfolio reconciliation services are required")
  if owner_sessions is not reconciliation_registry.owner_sessions:
   raise ValueError("Risk analytics must share the reconciliation registry's canonical Owner authority")
  self.owner_sessions=owner_sessions;self.reconciliations=reconciliation_registry;self.owner_id=owner_id
 def analyze(self,*,owner_session,reconciliation_id,scenarios=None):
  # The reconciliation read owns the transaction-bound Owner check. A separate
  # preflight verification would reintroduce a revocation race and adds no authority.
  report=self.reconciliations.read_reconciliation(owner_session=owner_session,reconciliation_id=reconciliation_id)
  if report.get("status")!="OWNER_PREPARED_NOT_INDEPENDENTLY_RECONCILED":
   raise FounderPortfolioRiskError("Only owner-prepared, source-bound reconciliation reports are supported")
  records=report.get("records")
  if not isinstance(records,list):raise FounderPortfolioRiskError("Reconciliation records are unavailable")
  positions=[r for r in records if r.get("record_type")=="POSITION"]
  quality={"position_records":len(positions),"included":0,"unknown":0,"disputed":0,
   "stale_included":0,"missing_amount":0,"missing_currency":0,"missing_liquidity_classification":0}
  by_currency=defaultdict(lambda:{"gross":Decimal(0),"net":Decimal(0),"count":0,"stale":0})
  groups=defaultdict(lambda:{"gross":Decimal(0),"net":Decimal(0),"count":0})
  dimensions=("subject_ref","issuer_ref","asset_class")
  with localcontext() as ctx:
   ctx.prec=60
   for record in positions:
    state=record.get("provenance_state")
    if state=="UNKNOWN":quality["unknown"]+=1;continue
    if state=="DISPUTED":quality["disputed"]+=1;continue
    if record.get("amount") is None:quality["missing_amount"]+=1;continue
    currency=record.get("currency")
    if not isinstance(currency,str) or not re.fullmatch(r"[A-Z]{3}",currency):
     quality["missing_currency"]+=1;continue
    amount=_d(record["amount"],"position amount")
    bucket=by_currency[currency]
    bucket["gross"]+=abs(amount);bucket["net"]+=amount;bucket["count"]+=1
    if state=="STALE":bucket["stale"]+=1;quality["stale_included"]+=1
    if record.get("liquidity_state") in (None,"UNKNOWN","UNASSESSED"):
     quality["missing_liquidity_classification"]+=1
    for dimension in dimensions:
     key=record.get(dimension) or "UNKNOWN"
     group=groups[(currency,dimension,key)]
     group["gross"]+=abs(amount);group["net"]+=amount;group["count"]+=1
    quality["included"]+=1
   exposure={}
   for currency,bucket in sorted(by_currency.items()):
    exposure[currency]={"gross_exposure":_fmt(bucket["gross"]),
     "net_exposure":_fmt(bucket["net"]),"positions_included":bucket["count"],
     "stale_positions_included":bucket["stale"],"fx_conversion":"NOT_PERFORMED"}
   concentration=[]
   for (currency,dimension,key),bucket in sorted(groups.items()):
    total=by_currency[currency]["gross"]
    share=(bucket["gross"]*Decimal(100)/total) if total else Decimal(0)
    concentration.append({"currency":currency,"dimension":dimension,"group":key,
     "gross_exposure":_fmt(bucket["gross"]),"share_pct":_fmt(share.quantize(Decimal("0.0001"))),
     "positions":bucket["count"]})
   normalized_scenarios=[]
   if scenarios is None:scenarios=[]
   if not isinstance(scenarios,list) or len(scenarios)>50:
    raise FounderPortfolioRiskError("scenarios must be a list of at most 50 owner-defined shocks")
   scenario_ids=set()
   for scenario in scenarios:
    if not isinstance(scenario,dict) or set(scenario)!={"scenario_id","dimension","group","shock_pct"}:
     raise FounderPortfolioRiskError("Scenario fields must be exactly scenario_id, dimension, group and shock_pct")
    sid=scenario["scenario_id"];dimension=scenario["dimension"];group_name=scenario["group"]
    if not isinstance(sid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",sid) or sid in scenario_ids:
     raise FounderPortfolioRiskError("scenario_id must be unique and valid")
    scenario_ids.add(sid)
    if not isinstance(dimension,str) or dimension not in _DIMENSIONS or not isinstance(group_name,str) or not 1<=len(group_name.strip())<=160:
     raise FounderPortfolioRiskError("Scenario dimension or group is invalid")
    shock=_d(scenario["shock_pct"],"shock_pct")
    if shock<Decimal("-100") or shock>Decimal("500"):
     raise FounderPortfolioRiskError("shock_pct must be between -100 and 500")
    matched=defaultdict(Decimal)
    for (currency,dim,key),bucket in groups.items():
     if dim==dimension and key==group_name:matched[currency]+=bucket["net"]
    impacts=[]
    for currency,net in sorted(matched.items()):
     impacts.append({"currency":currency,"base_net_exposure":_fmt(net),
      "scenario_impact":_fmt(net*shock/Decimal(100)),
      "scenario_net_exposure":_fmt(net*(Decimal(1)+shock/Decimal(100)))})
    normalized_scenarios.append({"scenario_id":sid,"dimension":dimension,"group":group_name,
     "shock_pct":_fmt(shock),"applied":bool(impacts),"currency_impacts":impacts})
  result={"format":"WI_FOUNDER_PORTFOLIO_RISK_DIAGNOSTIC_V1",
   "reconciliation_id":reconciliation_id,"source_sha256":report.get("source_sha256"),
   "created_at":datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z"),
   "status":"DESCRIPTIVE_UNVERIFIED_NOT_INVESTMENT_ADVICE",
   "exposure_by_currency":exposure,"concentration":concentration,
   "data_quality":quality,"stress_scenarios":normalized_scenarios,
   "fx_conversion":"NOT_PERFORMED","ownership":"NOT_VERIFIED",
   "market_prices":"SOURCE_SNAPSHOT_ONLY_NOT_LIVE","liquidity":"UNKNOWN_WHERE_NOT_EVIDENCED",
   "tax":"UNASSESSED","recommendations":"NONE","transactions":"DISABLED"}
  result["analysis_sha256"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),
   ensure_ascii=False,allow_nan=False).encode()).hexdigest()
  return result
