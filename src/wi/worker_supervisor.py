"""Bounded, stoppable round-robin multi-agent worker supervisor.

The host supplies explicit authenticated sessions. Each cycle gives every eligible
agent one execution opportunity while at most max_workers calls run concurrently.
The supervisor never issues identities or starts automatically at import time.
"""
from __future__ import annotations
import threading,time,sqlite3
from pathlib import Path
from .ledger import EventLedger,utc_now
from .runtime import RuntimeCancelled
from concurrent.futures import ThreadPoolExecutor
from typing import Callable,Any
from contextlib import closing


class DurableWorkerHeartbeat:
 """Persist worker status and its audit event atomically; never starts workers."""
 required=True
 def __init__(self,*,database:str|Path,ledger:EventLedger):
  self.database=str(database);self.ledger=ledger
  if Path(self.ledger.database).resolve()!=Path(self.database).resolve():
   raise ValueError("Worker heartbeat store and ledger must share one database")
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("""CREATE TABLE IF NOT EXISTS worker_heartbeats(
    agent_id TEXT PRIMARY KEY,status TEXT NOT NULL,updated_at TEXT NOT NULL,
    sequence INTEGER NOT NULL)""")
 def __call__(self,agent_id:str,status:str)->None:
  if not isinstance(agent_id,str) or not agent_id.strip() or len(agent_id)>128:
   raise ValueError("A bounded agent identity is required")
  allowed={"WORKING","WORKED","IDLE","ERROR_BACKOFF","STOPPED"}
  if status not in allowed:raise ValueError("Unsupported worker heartbeat status")
  timestamp=utc_now()
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   row=db.execute("SELECT sequence FROM worker_heartbeats WHERE agent_id=?",(agent_id,)).fetchone()
   sequence=1 if row is None else row[0]+1
   db.execute("""INSERT INTO worker_heartbeats(agent_id,status,updated_at,sequence)
    VALUES(?,?,?,?) ON CONFLICT(agent_id) DO UPDATE SET
    status=excluded.status,updated_at=excluded.updated_at,sequence=excluded.sequence""",
    (agent_id,status,timestamp,sequence))
   self.ledger.append_in_transaction(db,actor_id=agent_id,actor_version="worker-supervisor",
    domain="operations",event_type="runtime.worker.heartbeat",aggregate_id=agent_id,
    correlation_id=f"worker:{agent_id}",
    payload={"status":status,"sequence":sequence,"timestamp_utc":timestamp})
 def recent(self,*,limit:int=32)->list[dict]:
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=128:
   raise ValueError("limit must be 1–128")
  with closing(sqlite3.connect(self.database)) as db, db:
   rows=db.execute("SELECT agent_id,status,updated_at,sequence FROM worker_heartbeats "
    "ORDER BY updated_at DESC LIMIT ?",(limit,)).fetchall()
  return [{"agent_id":r[0],"status":r[1],"updated_at":r[2],"sequence":r[3]} for r in rows]


class HeadquartersWorkerHeartbeat:
 """Atomically project trusted worker heartbeats into the Headquarters presence ledger."""
 required=True
 STATUS_MAP={"WORKING":"WORKING","WORKED":"IDLE","IDLE":"IDLE",
             "ERROR_BACKOFF":"BLOCKED","STOPPED":"OFFLINE"}
 def __init__(self,*,database:str|Path,ledger:EventLedger,presence_service:Any,
              assignments:dict[str,dict[str,str]],runtime_versions:dict[str,str]):
  self.database=str(database);self.ledger=ledger;self.presence_service=presence_service
  if Path(self.ledger.database).resolve()!=Path(self.database).resolve():
   raise ValueError("Headquarters heartbeat store and ledger must share one database")
  if not isinstance(assignments,dict) or not assignments:
   raise ValueError("Explicit Headquarters room assignments are required")
  if not isinstance(runtime_versions,dict) or set(assignments)!=set(runtime_versions):
   raise ValueError("Every explicitly assigned worker must have one runtime version")
  layout=presence_service._layout()
  for agent,location in assignments.items():
   if not isinstance(agent,str) or not agent.strip() or not isinstance(location,dict):
    raise ValueError("Invalid Headquarters agent assignment")
   floor_id=location.get("floor_id");room_id=location.get("location_id")
   floor=layout["floors"].get(floor_id) if isinstance(floor_id,str) else None
   if floor is None or room_id not in {room["id"] for room in floor.get("rooms",[])}:
    raise ValueError("Headquarters assignment must reference a configured room")
   version=runtime_versions[agent]
   if not isinstance(version,str) or not version.strip() or version.lower() in {"unknown","unassigned"}:
    raise ValueError("Concrete runtime versions are required for Headquarters assignments")
  self.assignments={k:dict(v) for k,v in assignments.items()}
  self.runtime_versions=dict(runtime_versions)
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with closing(sqlite3.connect(self.database)) as db, db:
   db.execute("""CREATE TABLE IF NOT EXISTS worker_heartbeats(
    agent_id TEXT PRIMARY KEY,status TEXT NOT NULL,updated_at TEXT NOT NULL,
    sequence INTEGER NOT NULL)""")
 def __call__(self,agent_id:str,status:str)->None:
  if agent_id not in self.assignments:raise PermissionError("Worker has no explicit Headquarters room assignment")
  if status not in self.STATUS_MAP:raise ValueError("Unsupported worker heartbeat status")
  location=self.assignments[agent_id];presence_status=self.STATUS_MAP[status]
  timestamp=utc_now()
  version=self.runtime_versions[agent_id]
  import hashlib
  session_ref="worker-supervisor-sha256:"+hashlib.sha256(
   (agent_id+":"+version+":headquarters-worker").encode("utf-8")).hexdigest()
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   row=db.execute("SELECT sequence FROM worker_heartbeats WHERE agent_id=?",(agent_id,)).fetchone()
   sequence=1 if row is None else row[0]+1
   db.execute("""INSERT INTO worker_heartbeats(agent_id,status,updated_at,sequence)
    VALUES(?,?,?,?) ON CONFLICT(agent_id) DO UPDATE SET
    status=excluded.status,updated_at=excluded.updated_at,sequence=excluded.sequence""",
    (agent_id,status,timestamp,sequence))
   self.ledger.append_in_transaction(db,actor_id=agent_id,actor_version="worker-supervisor",
    domain="operations",event_type="runtime.worker.heartbeat",aggregate_id=agent_id,
    correlation_id=f"worker:{agent_id}",
    payload={"status":status,"sequence":sequence,"timestamp_utc":timestamp})
   self.ledger.append_in_transaction(db,actor_id=agent_id,actor_version=version,
    domain=location["floor_id"],event_type="agent.location.changed",aggregate_id=agent_id,
    correlation_id=agent_id,payload={"schema_version":"1.0.0",
     "floor_id":location["floor_id"],"location_id":location["location_id"],
     "status":presence_status,"mission_id":None,"session_ref":session_ref,
     "source":"trusted-worker-supervisor","worker_status":status})
 def recent(self,*,limit:int=32)->list[dict]:
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=128:
   raise ValueError("limit must be 1–128")
  with closing(sqlite3.connect(self.database)) as db, db:
   rows=db.execute("SELECT agent_id,status,updated_at,sequence FROM worker_heartbeats ORDER BY updated_at DESC LIMIT ?",(limit,)).fetchall()
  return [{"agent_id":r[0],"status":r[1],"updated_at":r[2],"sequence":r[3]} for r in rows]

class WorkerSupervisor:
 def __init__(self,runtime:Any,*,workers:dict[str,str],max_workers:int=8,
              idle_sleep_seconds:float=2.0,heartbeat:Callable[[str,str],None]|None=None,
              session_issuer:Callable[[str],str]|None=None,lifecycle:Any=None):
  if not isinstance(workers,dict) or not 1<=len(workers)<=32:raise ValueError("Provide 1–32 explicitly enabled worker sessions")
  if isinstance(max_workers,bool) or not 1<=max_workers<=8:raise ValueError("max_workers must be 1–8")
  if not 0.25<=idle_sleep_seconds<=60:raise ValueError("idle_sleep_seconds must be 0.25–60")
  if any(not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() for k,v in workers.items()):
   raise ValueError("Worker identities and session tokens must be non-empty")
  self.runtime=runtime;self.workers=dict(workers);self.max_workers=min(max_workers,len(workers))
  if session_issuer is not None and not callable(session_issuer):raise ValueError("session_issuer must be callable")
  self.idle_sleep=idle_sleep_seconds;self.heartbeat=heartbeat or (lambda agent,status:None)
  self.session_issuer=session_issuer;self.lifecycle=lifecycle
  self._stop=threading.Event();self._lock=threading.Lock();self._started=False;self._finished=False
  self._finished_event=threading.Event();self._started_event=threading.Event()
  self._thread=None;self._background_started=False;self._runner_error=None
  self._status={k:"REGISTERED_NOT_STARTED" for k in workers};self._counts={k:0 for k in workers};self._errors={k:0 for k in workers};self._cancellations={k:0 for k in workers}
  self._heartbeat_errors=0
 def _register_with_lifecycle(self)->None:
  if self.lifecycle is None:return
  status=self.lifecycle.status()
  if status.get("state")!="READY" or status.get("shutdown_requested"):
   raise RuntimeError("Worker start requires a READY host accepting work")
  self.lifecycle.attach_worker_supervisor(self)
 def start(self,*,max_tasks_per_agent:int|None=None)->dict:
  """Explicitly start this pool on a managed background thread; construction stays dormant."""
  if max_tasks_per_agent is not None and (isinstance(max_tasks_per_agent,bool) or not isinstance(max_tasks_per_agent,int) or max_tasks_per_agent<1):
   raise ValueError("max_tasks_per_agent must be a positive integer")
  self._register_with_lifecycle()
  with self._lock:
   if self._background_started or self._started or self._finished or self._stop.is_set():
    raise RuntimeError("WorkerSupervisor instances are single-use or already stopping")
   self._background_started=True
   self._thread=threading.Thread(target=self._background_entry,
    kwargs={"max_tasks_per_agent":max_tasks_per_agent},name="wi-worker-supervisor",daemon=True)
   self._thread.start()
  if not self._started_event.wait(5):
   if self._finished_event.is_set():return self.status()
   raise RuntimeError("Worker supervisor did not enter its running state")
  return self.status()
 def _background_entry(self,*,max_tasks_per_agent:int|None)->None:
  try:self.run_until_stopped(max_tasks_per_agent=max_tasks_per_agent)
  except Exception as exc:
   with self._lock:
    self._runner_error=type(exc).__name__[:64];self._finished=True
   self._finished_event.set();self._started_event.set()
 def stop(self)->None:
  # Serialize stop with task-claiming: claimed calls are in-flight; queued calls skip.
  with self._lock:
   # Before the runner starts, preserve STOP_REQUESTED as a pending terminal
   # command. The first synchronous run-loop entry acknowledges it without
   # claiming work; a background start remains prohibited by the stop event.
   self._stop.set()
 def wait_stopped(self,*,timeout_seconds:float=30.0)->bool:
  if isinstance(timeout_seconds,bool) or not isinstance(timeout_seconds,(int,float)) or not 0<=timeout_seconds<=300:
   raise ValueError("timeout_seconds must be between 0 and 300")
  deadline=time.monotonic()+timeout_seconds
  if not self._finished_event.wait(timeout_seconds):return False
  thread=self._thread
  if thread is None or thread is threading.current_thread():return True
  thread.join(max(0.0,deadline-time.monotonic()))
  return not thread.is_alive()
 def _notify(self,agent_id:str,status:str)->bool:
  try:
   self.heartbeat(agent_id,status)
   return True
  except Exception:
   with self._lock:self._heartbeat_errors+=1
   return False
 def status(self)->dict:
  with self._lock:return {"supervisor":"STOPPED" if self._finished else "STOPPING" if self._stop.is_set() and self._started else "RUNNING" if self._started else "STOP_REQUESTED" if self._stop.is_set() else "READY_NOT_STARTED",
   "background_thread_alive":self._thread is not None and self._thread.is_alive(),
   "runner_error_code":self._runner_error,
   "workers":[{"agent_id":k,"status":self._status[k],"completed_runs":self._counts[k],"errors":self._errors[k],"cancelled_runs":self._cancellations[k]} for k in self.workers],
   "active_workers":sum(1 for x in self._status.values() if x=="WORKING"),
   "heartbeat_errors":self._heartbeat_errors}
 def _run_once(self,agent_id:str,token:str)->tuple[str,bool,bool]:
  with self._lock:
   if self._stop.is_set():return agent_id,False,False
   self._status[agent_id]="WORKING"
  if not self._notify(agent_id,"WORKING") and getattr(self.heartbeat,"required",False) is True:
   with self._lock:
    self._errors[agent_id]+=1;self._status[agent_id]="ERROR_BACKOFF";self._stop.set()
   return agent_id,False,True
  try:
   # A claimed execution is cooperative/in-flight and cannot be forcibly interrupted.
   active_token=self.session_issuer(agent_id) if self.session_issuer else token
   if not isinstance(active_token,str) or not active_token.strip():
    raise RuntimeError("Trusted host returned an invalid runtime session")
   result=(self.runtime.execute_one(session_token=active_token,cancellation_event=self._stop)
            if getattr(self.runtime,"supports_cancellation_event",False) is True
            else self.runtime.execute_one(session_token=active_token))
   worked=result is not None
   with self._lock:
    if worked:self._counts[agent_id]+=1
    self._status[agent_id]="IDLE"
   heartbeat_ok=self._notify(agent_id,"WORKED" if worked else "IDLE")
   if not heartbeat_ok and getattr(self.heartbeat,"required",False) is True:
    with self._lock:
     self._errors[agent_id]+=1;self._status[agent_id]="ERROR_BACKOFF";self._stop.set()
    return agent_id,worked,True
   return agent_id,worked,False
  except RuntimeCancelled:
   # Cooperative shutdown is an expected lifecycle outcome, not a worker failure.
   with self._lock:self._status[agent_id]="STOPPED"
   with self._lock:self._cancellations[agent_id]+=1
   self._notify(agent_id,"STOPPED")
   return agent_id,False,False
  except Exception:
   with self._lock:self._errors[agent_id]+=1;self._status[agent_id]="ERROR_BACKOFF"
   self._notify(agent_id,"ERROR_BACKOFF")
   return agent_id,False,True
 def run_until_stopped(self,*,max_tasks_per_agent:int|None=None)->list[dict]:
  if max_tasks_per_agent is not None and (isinstance(max_tasks_per_agent,bool) or not isinstance(max_tasks_per_agent,int) or max_tasks_per_agent<1):
   raise ValueError("max_tasks_per_agent must be a positive integer")
  self._register_with_lifecycle()
  with self._lock:
   if self._started or self._finished:
    raise RuntimeError("WorkerSupervisor instances are single-use; construct a new instance to restart")
   self._started=True
   self._started_event.set()
   if self._stop.is_set():
    self._finished=True
    for agent in self.workers:self._status[agent]="STOPPED"
    self._finished_event.set()
    return [{"agent_id":agent,"completed_runs":0,"errors":0,"cancelled_runs":0} for agent in self.workers]
   for agent in self.workers:self._status[agent]="IDLE"
  completed={agent:0 for agent in self.workers};next_allowed={agent:0.0 for agent in self.workers}
  with ThreadPoolExecutor(max_workers=self.max_workers,thread_name_prefix="wi-agent") as pool:
   while not self._stop.is_set():
    now=time.monotonic()
    eligible=[(agent,token) for agent,token in self.workers.items()
      if (max_tasks_per_agent is None or completed[agent]<max_tasks_per_agent) and now>=next_allowed[agent]]
    if not eligible:
     if max_tasks_per_agent is not None and all(completed[a]>=max_tasks_per_agent for a in self.workers):break
     self._stop.wait(self.idle_sleep);continue
    futures=[pool.submit(self._run_once,agent,token) for agent,token in eligible]
    outcomes=[future.result() for future in futures]
    any_work=False
    for agent,worked,failed in outcomes:
     if worked:completed[agent]+=1;any_work=True
     if failed:next_allowed[agent]=time.monotonic()+min(30,self.idle_sleep*2)
    if not any_work and not self._stop.is_set():self._stop.wait(self.idle_sleep)
  with self._lock:
   for agent in self.workers:
    if self._status[agent]!="WORKING":self._status[agent]="STOPPED"
   self._finished=True
   self._finished_event.set()
  return [{"agent_id":agent,"completed_runs":completed[agent],"errors":self._errors[agent],
           "cancelled_runs":self._cancellations[agent]} for agent in self.workers]
