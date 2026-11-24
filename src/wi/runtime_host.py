"""Explicitly provisioned local runtime host; never auto-started by Mission Control."""
from __future__ import annotations
import json,os,sqlite3
from pathlib import Path
from .ledger import EventLedger
from .missions import MissionStore
from .scheduler import TaskScheduler
from .policy import PolicyEngine
from .model_gateway import ModelGateway,NoEligibleModel
from .runtime import AgentPrincipal,SessionAuthority,ArtifactStore,AgentRuntime,ToolDefinition,RuntimeDenied
from .providers import configured_model_adapters,TavilyResearchTool,ProviderUnavailable
from .profiles import ProfileStore
from .training import KnowledgeRegistry

class RuntimeHostUnavailable(RuntimeError):pass

def build_runtime_host(*,root:str|Path,database:str|Path):
 root=Path(root);database=Path(database)
 secret=os.environ.get("WI_RUNTIME_SESSION_SECRET","")
 if len(secret)<64:raise RuntimeHostUnavailable("WI_RUNTIME_SESSION_SECRET must be a random 64-character hex secret")
 try:secret_bytes=bytes.fromhex(secret)
 except ValueError:raise RuntimeHostUnavailable("WI_RUNTIME_SESSION_SECRET must be hexadecimal") from None
 if len(secret_bytes)<32:raise RuntimeHostUnavailable("Runtime session secret must contain at least 32 random bytes")
 manifest=json.loads((root/"config"/"runtime_principals.json").read_text(encoding="utf-8"))
 entries=manifest.get("principals",[])
 if not entries:raise RuntimeHostUnavailable("No runtime principals are explicitly enabled")
 department_catalog=json.loads((root/"config"/"departments.json").read_text(encoding="utf-8"))
 known_departments={item["id"] for item in department_catalog.get("departments",[])}
 skill_catalog=json.loads((root/"config"/"skill_taxonomy.json").read_text(encoding="utf-8"))
 known_skills={skill for domain in skill_catalog.get("domains",[]) for skill in domain.get("skills",[])}
 ledger=EventLedger(database);ProfileStore(database,ledger);KnowledgeRegistry(database,ledger);principals=[]
 with sqlite3.connect(database) as db:
  profiles={r[0]:(r[1],r[2]) for r in db.execute("SELECT p.agent_id,p.department,p.runtime_version FROM agent_profiles p JOIN (SELECT agent_id,MAX(profile_version) AS v FROM agent_profiles GROUP BY agent_id) latest ON latest.agent_id=p.agent_id AND latest.v=p.profile_version")}
  for item in entries:
   if item.get("enabled") is not True:continue
   agent=item.get("agent_id");version=item.get("runtime_version");departments=item.get("departments",[]);skills=item.get("skills",[])
   if agent not in profiles or not isinstance(version,str) or not version.strip() or version=="unassigned":
    raise RuntimeHostUnavailable("Runtime principal must match a registered profile and assigned runtime version")
   if profiles[agent][0] not in departments or profiles[agent][1]!=version:
    raise RuntimeHostUnavailable("Principal department/runtime version does not match the registered profile")
   if not isinstance(item.get("owner_approval_ref"),str) or not item["owner_approval_ref"].strip():
    raise RuntimeHostUnavailable("Each enabled principal requires an Owner approval reference")
   if not isinstance(item.get("owner_approval_ref"),str) or not item["owner_approval_ref"].strip():
    raise RuntimeHostUnavailable("Each enabled principal requires an Owner approval reference")
   if not departments or not skills or len(skills)>100 or len(departments)>10:raise RuntimeHostUnavailable("Principal needs bounded department and skill grants")
   for skill in skills:
    assessment=db.execute("""SELECT score,sample_size,evaluator_id FROM skill_assessments
      WHERE learner_id=? AND skill_id=? ORDER BY created_at DESC LIMIT 1""",(agent,skill)).fetchone()
    if not assessment or assessment[0]<0.8 or assessment[1]<3 or assessment[2]==agent:
     raise RuntimeHostUnavailable("Every runtime skill needs independent assessment >=0.8 with sample size >=3")
   principals.append(AgentPrincipal(agent,version,tuple(departments),tuple(skills),True))
 if not principals:raise RuntimeHostUnavailable("No principal passed runtime activation policy")
 adapters=configured_model_adapters(str(root/"config"/"model_catalog.json"))
 if not adapters:raise NoEligibleModel("No enabled, free, terms-reviewed model adapter has a host credential")
 owner_id=os.environ.get("WI_OWNER_ID","owner")
 missions=MissionStore(database,ledger,owner_id=owner_id)
 scheduler=TaskScheduler(database,ledger,missions,owner_id=owner_id)
 policy=PolicyEngine(database,owner_id=owner_id)
 tools={}
 try:
  research_catalog=json.loads((root/"config"/"research_provider_catalog.json").read_text(encoding="utf-8"))
  tavily_enabled=any(x.get("provider")=="Tavily Search" and x.get("status")=="ENABLED" for x in research_catalog.get("providers",[]))
  if tavily_enabled:
   search=TavilyResearchTool(daily_request_limit=30)
   tools["public-web-research"]=ToolDefinition("public_web_research","search","R1","KNOWLEDGE-SOURCE",search)
 except (ProviderUnavailable,OSError,json.JSONDecodeError):pass
 sessions=SessionAuthority(secret_bytes,principals)
 runtime=AgentRuntime(database=database,ledger=ledger,missions=missions,scheduler=scheduler,
  policy=policy,gateway=ModelGateway(root/"config"/"model_catalog.json"),sessions=sessions,
  model_adapters=adapters,artifacts=ArtifactStore(database.parent/"artifacts"),tools=tools)
 tokens={p.agent_id:sessions.issue(p.agent_id) for p in principals}
 return {"runtime":runtime,"sessions":sessions,"session_tokens":tokens,"agent_ids":[p.agent_id for p in principals],
  "model_adapters":sorted(adapters),"tool_adapters":sorted(tools),"status":"PREPARED_NOT_STARTED"}
