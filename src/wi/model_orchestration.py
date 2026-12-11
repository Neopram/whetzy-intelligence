"""Fail-closed provider-neutral LLM routing, quota, fallback and workload primitives."""
from __future__ import annotations
import os, re, sqlite3, time, uuid
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Protocol, Sequence

class OrchestrationError(RuntimeError): pass
class NoEligibleProvider(OrchestrationError): pass
class QuotaExhausted(OrchestrationError): pass
class DeferredInference(OrchestrationError): pass

class ProviderCallError(OrchestrationError):
    RETRYABLE={"RATE_LIMIT","QUOTA_EXHAUSTED","UNAVAILABLE","TIMEOUT","SERVER_ERROR"}
    def __init__(self, category:str):
        if category not in self.RETRYABLE | {"AUTHENTICATION","INVALID_REQUEST","INVALID_RESPONSE","UNKNOWN"}:
            raise ValueError("Unsupported provider failure category")
        self.category=category
        super().__init__(category)

@dataclass(frozen=True)
class ModelCandidate:
    provider_id:str
    model_id:str
    capabilities:frozenset[str]
    allowed_data_classes:frozenset[str]
    context_window:int
    quality_score:float
    reliability_score:float
    latency_score:float
    cost_per_million_input_micros:int=0
    cost_per_million_output_micros:int=0
    enabled:bool=False
    available:bool=False
    terms_verified:bool=False
    quota_verified:bool=False
    quota_remaining:int=0
    benchmark_version:str="not_evaluated"
    max_output_tokens:int=4096
    def __post_init__(self):
        if not self.provider_id.strip() or not self.model_id.strip(): raise ValueError("Provider/model required")
        if self.context_window<1 or self.max_output_tokens<1: raise ValueError("Invalid context/output limit")
        if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not 0<=x<=1 for x in (self.quality_score,self.reliability_score,self.latency_score)): raise ValueError("Scores must be 0..1")
        if min(self.cost_per_million_input_micros,self.cost_per_million_output_micros,self.quota_remaining)<0: raise ValueError("Negative cost/quota")

@dataclass(frozen=True)
class InferenceTask:
    agent_id:str
    department_id:str
    project_id:str
    task_id:str
    task_category:str
    urgency:str
    importance:str
    data_class:str
    required_capabilities:frozenset[str]=frozenset()
    required_context:int=1
    min_quality:float=0.0
    max_cost_micros:int=0
    emergency:bool=False
    def __post_init__(self):
        for k in ("agent_id","department_id","project_id","task_id","task_category","data_class"):
            if not getattr(self,k).strip(): raise ValueError(k+" required")
        if self.urgency not in {"U0","U1","U2","U3","U4"} or self.importance not in {"I0","I1","I2","I3","I4"}: raise ValueError("Invalid priority")
        if self.required_context<1 or self.max_cost_micros<0 or not 0<=self.min_quality<=1: raise ValueError("Invalid task limits")

class ModelAdapter(Protocol):
    def generate(self, *, model_id:str, task:InferenceTask, prompt:str, max_output_tokens:int)->Mapping[str,Any]: ...

@dataclass(frozen=True)
class RouteDecision:
    candidate:ModelCandidate
    score:float
    fallback_rank:int

@dataclass(frozen=True)
class InferenceResult:
    request_id:str
    status:str
    provider_id:str|None
    model_id:str|None
    text:str|None
    attempts:int
    fallback_reason:str|None
    usage:Mapping[str,int]=field(default_factory=dict)

def _day(): return datetime.now(timezone.utc).strftime("%Y-%m-%d")

class ModelRouter:
    """Hard-gate privacy, terms, quota, quality, context, capabilities and cost."""
    def route(self, task:InferenceTask, candidates:Iterable[ModelCandidate])->list[RouteDecision]:
        eligible=[]
        for m in candidates:
            if not (m.enabled and m.available and m.terms_verified and m.quota_verified and m.quota_remaining>0): continue
            if m.context_window<task.required_context or task.data_class not in m.allowed_data_classes: continue
            if not task.required_capabilities.issubset(m.capabilities) or m.quality_score<task.min_quality: continue
            estimated_cost_micros = (m.cost_per_million_input_micros * task.required_context
                + m.cost_per_million_output_micros * m.max_output_tokens + 999_999) // 1_000_000
            if estimated_cost_micros > task.max_cost_micros: continue
            score=.50*m.quality_score+.35*m.reliability_score+.15*m.latency_score
            eligible.append((score,m))
        eligible.sort(key=lambda x:(-x[0],x[1].provider_id,x[1].model_id))
        if not eligible: raise NoEligibleProvider("No model meets capability, privacy, quality, quota and budget gates")
        return [RouteDecision(m,round(score,6),i+1) for i,(score,m) in enumerate(eligible)]

@dataclass(frozen=True)
class QuotaPolicy:
    global_requests:int=0
    department_requests:Mapping[str,int]=field(default_factory=dict)
    agent_requests:Mapping[str,int]=field(default_factory=dict)
    project_requests:Mapping[str,int]=field(default_factory=dict)
    provider_requests:Mapping[str,int]=field(default_factory=dict)
    emergency_reserve_requests:int=0
    emergency_urgencies:frozenset[str]=frozenset({"U0","U1"})
    def __post_init__(self):
        vals=[self.global_requests,self.emergency_reserve_requests]
        for m in (self.department_requests,self.agent_requests,self.project_requests,self.provider_requests): vals.extend(m.values())
        if any(isinstance(x,bool) or not isinstance(x,int) or x<0 for x in vals): raise ValueError("Quota must be non-negative integer")

class QuotaManager:
    """Atomic UTC-day request reservations across all configured quota scopes.

    One request has a reservation-group ID, while every scope row receives its own
    primary key. Settlement is performed for the complete group in one transaction.
    """

    def __init__(self, database: str | Path, policy: QuotaPolicy):
        self.database, self.policy = str(database), policy
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS quota_reservations(
                id TEXT PRIMARY KEY,
                day TEXT NOT NULL,
                scope TEXT NOT NULL,
                key TEXT NOT NULL,
                request_id TEXT NOT NULL,
                emergency INTEGER NOT NULL,
                status TEXT NOT NULL,
                UNIQUE(day,request_id,scope)
            )""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(quota_reservations)")}
            if "reservation_group" not in columns:
                db.execute(
                    "ALTER TABLE quota_reservations ADD COLUMN reservation_group TEXT NOT NULL DEFAULT ''"
                )
            db.execute(
                "CREATE INDEX IF NOT EXISTS quota_idx ON quota_reservations(day,scope,key,status)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS quota_group_idx ON quota_reservations(reservation_group,status)"
            )

    def reserve(self, *, request_id: str, task: InferenceTask, provider_id: str) -> str:
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            raise ValueError("request_id must be a non-empty bounded string")
        if not isinstance(provider_id, str) or not provider_id.strip() or len(provider_id) > 128:
            raise ValueError("provider_id must be a non-empty bounded string")
        scopes = [
            ("global", "all", self.policy.global_requests),
            ("department", task.department_id,
             self.policy.department_requests.get(task.department_id, 0)),
            ("agent", task.agent_id, self.policy.agent_requests.get(task.agent_id, 0)),
            ("project", task.project_id, self.policy.project_requests.get(task.project_id, 0)),
            ("provider", provider_id, self.policy.provider_requests.get(provider_id, 0)),
        ]
        emergency = task.emergency and task.urgency in self.policy.emergency_urgencies
        reservation_group, day = str(uuid.uuid4()), _day()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            for scope, key, limit in scopes:
                used = db.execute(
                    """SELECT COUNT(*) FROM quota_reservations
                       WHERE day=? AND scope=? AND key=?
                         AND status IN ('RESERVED','CONSUMED')""",
                    (day, scope, key),
                ).fetchone()[0]
                effective = limit
                if scope == "global" and not emergency:
                    reserved = db.execute(
                        """SELECT COUNT(*) FROM quota_reservations
                           WHERE day=? AND scope='global' AND key='all' AND emergency=1
                             AND status IN ('RESERVED','CONSUMED')""",
                        (day,),
                    ).fetchone()[0]
                    effective = max(
                        0, limit - max(0, self.policy.emergency_reserve_requests - reserved)
                    )
                if used >= effective:
                    raise QuotaExhausted(scope + "_quota_exhausted")
            for scope, key, _ in scopes:
                db.execute(
                    """INSERT INTO quota_reservations
                       (id,day,scope,key,request_id,emergency,status,reservation_group)
                       VALUES(?,?,?,?,?,?,?,?)""",
                    (str(uuid.uuid4()), day, scope, key, request_id,
                     int(emergency), "RESERVED", reservation_group),
                )
        return reservation_group

    def settle(self, reservation_id: str, status: str = "CONSUMED") -> None:
        if status not in {"CONSUMED", "RELEASED"}:
            raise ValueError("Invalid settlement")
        if not isinstance(reservation_id, str) or not reservation_id.strip():
            raise ValueError("reservation_id is required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute(
                """UPDATE quota_reservations SET status=?
                   WHERE reservation_group=? AND status IN ('RESERVED','CONSUMED')""",
                (status, reservation_id),
            ).rowcount
            if changed == 0:
                # Backward compatibility for single-row reservations created before
                # reservation_group was introduced.
                db.execute(
                    """UPDATE quota_reservations SET status=?
                       WHERE id=? AND status IN ('RESERVED','CONSUMED')""",
                    (status, reservation_id),
                )

class InferenceUsageLedger:
    """Stores operational metadata only: never prompts, completions, keys or raw provider errors."""
    def __init__(self,database:str|Path):
        self.database=str(database); Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS inference_usage(
              request_id TEXT PRIMARY KEY,occurred_at TEXT,day TEXT,agent_id TEXT,department_id TEXT,
              project_id TEXT,task_id TEXT,urgency TEXT,importance TEXT,provider_id TEXT,model_id TEXT,
              input_tokens INTEGER,output_tokens INTEGER,cost_micros INTEGER,latency_ms INTEGER,
              status TEXT,attempts INTEGER,fallback_reason TEXT,quality_score REAL,cost_is_estimate INTEGER)""")
            db.execute("CREATE INDEX IF NOT EXISTS inference_agent_day ON inference_usage(agent_id,day)")
            db.execute("CREATE INDEX IF NOT EXISTS inference_dept_day ON inference_usage(department_id,day)")
    def record(self,*,request_id:str,task:InferenceTask,provider_id:str|None,model_id:str|None,status:str,attempts:int,input_tokens:int=0,output_tokens:int=0,cost_micros:int=0,latency_ms:int=0,fallback_reason:str|None=None,quality_score:float|None=None,cost_is_estimate:bool=True):
        nums=(attempts,input_tokens,output_tokens,cost_micros,latency_ms)
        if any(isinstance(x,bool) or not isinstance(x,int) or x<0 for x in nums): raise ValueError("Usage values must be non-negative integers")
        if status not in {"SUCCEEDED","FAILED","DEFERRED"}: raise ValueError("Invalid status")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("INSERT INTO inference_usage VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (request_id,datetime.now(timezone.utc).isoformat(),_day(),task.agent_id,task.department_id,task.project_id,task.task_id,task.urgency,task.importance,provider_id,model_id,input_tokens,output_tokens,cost_micros,latency_ms,status,attempts,(fallback_reason or "")[:80] or None,quality_score,int(cost_is_estimate)))
    def aggregate(self,group_by:str="department_id",since_day:str|None=None)->list[dict[str,Any]]:
        allowed={"agent_id","department_id","project_id","provider_id","model_id","urgency","importance","day","status"}
        if group_by not in allowed: raise ValueError("Unsupported aggregation dimension")
        where="WHERE day>=?" if since_day else ""; args=(since_day,) if since_day else ()
        with closing(sqlite3.connect(self.database)) as db, db:
            rows=db.execute(f"SELECT {group_by},COUNT(*),SUM(input_tokens),SUM(output_tokens),SUM(cost_micros),SUM(latency_ms),SUM(attempts) FROM inference_usage {where} GROUP BY {group_by} ORDER BY COUNT(*) DESC",args).fetchall()
        return [{"group":r[0],"requests":r[1],"input_tokens":r[2] or 0,"output_tokens":r[3] or 0,"cost_micros":r[4] or 0,"latency_ms_total":r[5] or 0,"attempts_total":r[6] or 0} for r in rows]

class UniversalModelOrchestrator:
    """Bounded fallback over injected, already-authorized adapters; final fallback is DEFERRED."""
    def __init__(self,*,router:ModelRouter,candidates:Sequence[ModelCandidate],adapters:Mapping[str,ModelAdapter],quota_manager:QuotaManager,usage_ledger:InferenceUsageLedger,max_attempts:int=3):
        if not 1<=max_attempts<=8: raise ValueError("max_attempts must be 1..8")
        self.router,self.candidates,self.adapters=router,tuple(candidates),dict(adapters)
        self.quota_manager,self.usage_ledger,self.max_attempts=quota_manager,usage_ledger,max_attempts
    def execute(self,*,task:InferenceTask,prompt:str,max_output_tokens:int=1024,quality_evaluator:Callable[[str,ModelCandidate],float]|None=None)->InferenceResult:
        if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>24000: raise ValueError("Prompt must be 1..24000 characters")
        if not 1<=max_output_tokens<=4096: raise ValueError("Output token limit must be 1..4096")
        request_id,start=str(uuid.uuid4()),time.monotonic()
        decisions=self.router.route(task,self.candidates); attempts=0; reason=None
        for decision in decisions:
            m=decision.candidate
            if attempts>=self.max_attempts: break
            adapter=self.adapters.get(m.provider_id)
            if adapter is None: reason="ADAPTER_NOT_REGISTERED"; continue
            reservation=None
            try:
                reservation=self.quota_manager.reserve(request_id=f"{request_id}:attempt:{attempts + 1}",task=task,provider_id=m.provider_id)
                attempts+=1
                response=adapter.generate(model_id=m.model_id,task=task,prompt=prompt,max_output_tokens=min(max_output_tokens,m.max_output_tokens))
                answer=response.get("text") if isinstance(response,Mapping) else None
                if not isinstance(answer,str) or not answer.strip(): raise ProviderCallError("INVALID_RESPONSE")
                quality=quality_evaluator(answer,m) if quality_evaluator else None
                if quality is not None and (not 0<=quality<=1 or quality<task.min_quality): raise ProviderCallError("INVALID_RESPONSE")
                self.quota_manager.settle(reservation)
                usage=response.get("usage",{}) if isinstance(response,Mapping) else {}
                it=int(usage.get("input_tokens",0)) if isinstance(usage,Mapping) else 0
                ot=int(usage.get("output_tokens",0)) if isinstance(usage,Mapping) else 0
                self.usage_ledger.record(request_id=request_id,task=task,provider_id=m.provider_id,model_id=m.model_id,status="SUCCEEDED",attempts=attempts,input_tokens=it,output_tokens=ot,latency_ms=int((time.monotonic()-start)*1000),fallback_reason=reason,quality_score=quality)
                return InferenceResult(request_id,"SUCCEEDED",m.provider_id,m.model_id,answer,attempts,reason,{"input_tokens":it,"output_tokens":ot})
            except QuotaExhausted: reason="QUOTA_EXHAUSTED"; continue
            except ProviderCallError as exc:
                if reservation: self.quota_manager.settle(reservation)
                reason=exc.category
                if exc.category not in ProviderCallError.RETRYABLE: continue
            except Exception:
                if reservation: self.quota_manager.settle(reservation)
                reason="PROVIDER_ERROR" # exception text may contain credentials; never persist it
                continue
        self.usage_ledger.record(request_id=request_id,task=task,provider_id=None,model_id=None,status="DEFERRED",attempts=attempts,latency_ms=int((time.monotonic()-start)*1000),fallback_reason=reason or "NO_SAFE_FALLBACK")
        return InferenceResult(request_id,"DEFERRED",None,None,None,attempts,reason or "NO_SAFE_FALLBACK")

@dataclass(frozen=True)
class WorkItem:
    task_id:str
    urgency:str
    importance:str
    created_at_epoch:float
    deadline_epoch:float|None=None
    dependency_ready:bool=True
    required_capabilities:frozenset[str]=frozenset()
    value_score:float=0.0
    def priority_score(self,now_epoch:float|None=None)->float:
        u={"U0":1000,"U1":500,"U2":200,"U3":60,"U4":10}
        i={"I0":1000,"I1":500,"I2":200,"I3":60,"I4":10}
        if self.urgency not in u or self.importance not in i: raise ValueError("Invalid priority class")
        now=now_epoch if now_epoch is not None else time.time()
        age=min(120,max(0,(now-self.created_at_epoch)/3600*2))
        deadline=0
        if self.deadline_epoch is not None:
            left=(self.deadline_epoch-now)/3600
            deadline=250 if left<=0 else min(250,120/max(left,.5))
        return .45*u[self.urgency]+.55*i[self.importance]+age+deadline+max(0,min(100,self.value_score))

@dataclass(frozen=True)
class AgentCapacity:
    """Verified agent availability and skill evidence; model selection is independent."""
    agent_id:str
    capabilities:frozenset[str]
    available:bool=True
    current_load:int=0
    max_concurrent:int=1
    quality_score:float=0.5
    reliability_score:float=0.5
    def __post_init__(self):
        if not self.agent_id.strip() or self.current_load<0 or self.max_concurrent<1:
            raise ValueError("Invalid agent capacity")
        if self.current_load>self.max_concurrent or not 0<=self.quality_score<=1 or not 0<=self.reliability_score<=1:
            raise ValueError("Invalid agent capacity or evidence score")

@dataclass(frozen=True)
class AgentAssignment:
    task_id:str
    agent_id:str
    priority_score:float
    skill_match:float

class WorkloadAllocator:
    """Orders ready work and assigns specialists independently from model routing."""
    def order(self,items:Iterable[WorkItem])->list[WorkItem]:
        ready=[x for x in items if x.dependency_ready]
        return sorted(ready,key=lambda x:(-x.priority_score(),x.created_at_epoch,x.task_id))
    def assign(self,items:Iterable[WorkItem],agents:Sequence[AgentCapacity])->list[AgentAssignment]:
        loads={a.agent_id:a.current_load for a in agents}
        assignments=[]
        for item in self.order(items):
            required=getattr(item,"required_capabilities",frozenset())
            eligible=[a for a in agents if a.available and loads[a.agent_id]<a.max_concurrent
                      and required.issubset(a.capabilities)]
            if not eligible: continue
            def score(a):
                match=len(required)/max(1,len(a.capabilities)) if required else 1.0
                capacity=1.0-(loads[a.agent_id]/a.max_concurrent)
                return (match*.45+a.quality_score*.25+a.reliability_score*.20+capacity*.10)
            chosen=sorted(eligible,key=lambda a:(-score(a),a.agent_id))[0]
            loads[chosen.agent_id]+=1
            assignments.append(AgentAssignment(item.task_id,chosen.agent_id,item.priority_score(),round(score(chosen),6)))
        return assignments

_SECRET_ENV=re.compile(r"^[A-Z][A-Z0-9_]{2,127}$")
def validate_secret_reference(name:str)->str:
    if not isinstance(name,str) or not _SECRET_ENV.fullmatch(name): raise ValueError("Use a host-managed environment variable name")
    return name
def credential_status(name:str,environ:Mapping[str,str]|None=None)->dict[str,Any]:
    key=validate_secret_reference(name); env=os.environ if environ is None else environ
    return {"environment_variable":key,"configured":bool(env.get(key)),"value_exposed":False}
