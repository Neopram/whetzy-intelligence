"""Credential presence and provider activation status without exposing secrets or probing hosts."""
from __future__ import annotations
import json,os
from pathlib import Path
_ENV={"GroqCloud":"WI_GROQ_API_KEY","OpenRouter":"WI_OPENROUTER_API_KEY","OpenRouter / NVIDIA":"WI_OPENROUTER_API_KEY","Google Gemini":"WI_GEMINI_API_KEY","Ollama Local":None}
def provider_readiness(catalog_path:str|Path,environment=None)->dict:
 env=environment if environment is not None else os.environ
 catalog=json.loads(Path(catalog_path).read_text(encoding="utf-8"))
 rows=[]
 for item in catalog.get("models",[]):
  provider=item.get("provider","unknown");key=_ENV.get(provider)
  rows.append({"provider":provider,"model_id":item.get("model_id"),
   "credential_configured":bool(env.get(key)) if key else None,
   "activation":"ENABLED" if item.get("enabled") is True and item.get("available") is True else "DISABLED_IN_CATALOG",
   "free_quota_verified":bool(item.get("free_quota_remaining",0)>0 and item.get("terms_verified") is True),
   "benchmark_version":item.get("benchmark_version","not_evaluated"),
   "data_classes":item.get("allowed_data_classes",[]),
   "note":"Credential presence is not a connectivity, quota, terms or model-quality check."})
 return {"status":"CONFIGURATION_ONLY","providers":rows,
  "enabled_models":sum(1 for x in rows if x["activation"]=="ENABLED"),
  "secret_values_exposed":False}


def research_provider_readiness(catalog_path:str|Path,environment=None)->dict:
 env=environment if environment is not None else os.environ
 catalog=json.loads(Path(catalog_path).read_text(encoding="utf-8"))
 providers=[]
 for item in catalog.get("providers",[]):
  key=item.get("credential_env")
  providers.append({"provider":item.get("provider"),"credential_configured":bool(env.get(key)) if key else None,"activation":item.get("status","DISABLED"),"free_credits_per_month":item.get("free_credits_per_month"),"no_credit_card_required":item.get("no_credit_card_required"),"allowed_data_classes":item.get("allowed_data_classes",["PUBLIC"])})
 return {"status":"CONFIGURATION_ONLY","providers":providers,"secret_values_exposed":False}
