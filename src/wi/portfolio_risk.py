"""Offline portfolio exposure and stress analytics; no execution or recommendations."""
from __future__ import annotations
import math
from typing import Any

def analyze_portfolio(positions:list[dict[str,Any]],*,stress_shocks:dict[str,float]|None=None)->dict[str,Any]:
 if not isinstance(positions,list) or len(positions)>1000: raise ValueError("positions must contain at most 1000 entries")
 normalized=[];total=0.0
 for row in positions:
  if not isinstance(row,dict): raise ValueError("Each position must be an object")
  symbol=row.get("symbol");asset_class=row.get("asset_class");value=row.get("notional_eur")
  if not isinstance(symbol,str) or not symbol.strip() or not isinstance(asset_class,str) or not asset_class.strip():
   raise ValueError("Every position requires symbol and asset_class")
  if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:
   raise ValueError("notional_eur must be a finite non-negative number")
  total+=float(value)
  normalized.append({"symbol":symbol.strip(),"asset_class":asset_class.strip(),"notional_eur":float(value),
   "liquidity_bucket":str(row.get("liquidity_bucket","UNKNOWN")),"chain":str(row.get("chain","UNKNOWN"))})
 if total<=0: raise ValueError("Portfolio total notional must be positive")
 for row in normalized: row["weight"]=row["notional_eur"]/total
 by_asset={}
 for row in normalized: by_asset[row["asset_class"]]=by_asset.get(row["asset_class"],0.0)+row["weight"]
 by_symbol={}
 for row in normalized: by_symbol[row["symbol"]]=by_symbol.get(row["symbol"],0.0)+row["weight"]
 weights=list(by_symbol.values())
 hhi=sum(w*w for w in weights)
 shocks=stress_shocks or {}
 if not isinstance(shocks,dict) or len(shocks)>30: raise ValueError("Invalid stress shock set")
 stress={}
 for asset,shock in shocks.items():
  if not isinstance(asset,str) or isinstance(shock,bool) or not isinstance(shock,(int,float)) or not math.isfinite(shock) or not -1<=shock<=1:
   raise ValueError("Stress shocks must be finite fractions between -1 and 1")
  exposure=by_asset.get(asset,0.0);stress[asset]={"shock":float(shock),"portfolio_impact_fraction":exposure*float(shock),"impact_eur":total*exposure*float(shock)}
 return {"status":"DESCRIPTIVE_ONLY","portfolio_notional_eur":round(total,2),
  "position_count":len(normalized),"largest_position_weight":round(max(weights),6),
  "top_five_weight":round(sum(sorted(weights,reverse=True)[:5]),6),
  "concentration_hhi":round(hhi,6),"effective_positions":round(1/hhi,2) if hhi else 0,
  "asset_class_weights":{k:round(v,6) for k,v in sorted(by_asset.items())},
  "stress_scenarios":stress,"positions":normalized,
  "limitations":["No market prices, covariance, volatility, liquidity depth, leverage, liabilities or live wallet data were inferred.",
  "Stress shocks are user-supplied scenarios, not forecasts.","This is not personalized investment advice and does not execute trades."]}
