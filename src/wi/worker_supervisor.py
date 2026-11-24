"""Bounded, stoppable round-robin multi-agent worker supervisor.

The host supplies explicit authenticated sessions. Each cycle gives every eligible
agent one execution opportunity while at most max_workers calls run concurrently.
The supervisor never issues identities or starts automatically at import time.
"""
from __future__ import annotations
import threading,time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable,Any

class WorkerSupervisor:
 def __init__(self,runtime:Any,*,workers:dict[str,str],max_workers:int=8,
              idle_sleep_seconds:float=2.0,heartbeat:Callable[[str,str],None]|None=None,
              session_issuer:Callable[[str],str]|None=None):
  if not isinstance(workers,dict) or not 1<=len(workers)<=32:raise ValueError("Provide 1–32 explicitly enabled worker sessions")
  if isinstance(max_workers,bool) or not 1<=max_workers<=8:raise ValueError("max_workers must be 1–8")
  if not 0.25<=idle_sleep_seconds<=60:raise ValueError("idle_sleep_seconds must be 0.25–60")
  if any(not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() for k,v in workers.items()):
   raise ValueError("Worker identities and session tokens must be non-empty")
  self.runtime=runtime;self.workers=dict(workers);self.max_workers=min(max_workers,len(workers))
  if session_issuer is not None and not callable(session_issuer):raise ValueError("session_issuer must be callable")
  self.idle_sleep=idle_sleep_seconds;self.heartbeat=heartbeat or (lambda agent,status:None)
  self.session_issuer=session_issuer
  self._stop=threading.Event();self._lock=threading.Lock();self._started=False;self._finished=False
  self._status={k:"REGISTERED_NOT_STARTED" for k in workers};self._counts={k:0 for k in workers};self._errors={k:0 for k in workers}
  self._heartbeat_errors=0
 def stop(self)->None:
  # Serialize stop with task-claiming: claimed calls are in-flight; queued calls skip.
  with self._lock:self._stop.set()
 def _notify(self,agent_id:str,status:str)->None:
  try:self.heartbeat(agent_id,status)
  except Exception:
   with self._lock:self._heartbeat_errors+=1
 def status(self)->dict:
  with self._lock:return {"supervisor":"STOPPED" if self._finished else "STOPPING" if self._stop.is_set() and self._started else "RUNNING" if self._started else "STOP_REQUESTED" if self._stop.is_set() else "READY_NOT_STARTED",
   "workers":[{"agent_id":k,"status":self._status[k],"completed_runs":self._counts[k],"errors":self._errors[k]} for k in self.workers],
   "active_workers":sum(1 for x in self._status.values() if x=="WORKING"),
   "heartbeat_errors":self._heartbeat_errors}
 def _run_once(self,agent_id:str,token:str)->tuple[str,bool,bool]:
  with self._lock:
   if self._stop.is_set():return agent_id,False,False
   self._status[agent_id]="WORKING"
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
   self._notify(agent_id,"WORKED" if worked else "IDLE")
   return agent_id,worked,False
  except Exception:
   with self._lock:self._errors[agent_id]+=1;self._status[agent_id]="ERROR_BACKOFF"
   self._notify(agent_id,"ERROR_BACKOFF")
   return agent_id,False,True
 def run_until_stopped(self,*,max_tasks_per_agent:int|None=None)->list[dict]:
  if max_tasks_per_agent is not None and (isinstance(max_tasks_per_agent,bool) or max_tasks_per_agent<1):
   raise ValueError("max_tasks_per_agent must be positive")
  with self._lock:
   if self._started or self._finished:
    raise RuntimeError("WorkerSupervisor instances are single-use; construct a new instance to restart")
   self._started=True
   if self._stop.is_set():
    self._finished=True
    for agent in self.workers:self._status[agent]="STOPPED"
    return [{"agent_id":agent,"completed_runs":0,"errors":0} for agent in self.workers]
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
  return [{"agent_id":agent,"completed_runs":completed[agent],"errors":self._errors[agent]} for agent in self.workers]
