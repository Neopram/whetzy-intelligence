"""Bounded, stoppable multi-agent worker supervisor.

The supervisor does not issue identities or enable agents. The host must supply explicit,
already-authenticated session tokens for individually enabled principals. It never persists
tokens or starts automatically at import time.
"""
from __future__ import annotations
import threading,time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable,Any

class WorkerSupervisor:
 def __init__(self,runtime:Any,*,workers:dict[str,str],max_workers:int=8,
              idle_sleep_seconds:float=2.0,heartbeat:Callable[[str,str],None]|None=None):
  if not isinstance(workers,dict) or not 1<=len(workers)<=32:raise ValueError("Provide 1–32 explicitly enabled worker sessions")
  if isinstance(max_workers,bool) or not 1<=max_workers<=8:raise ValueError("max_workers must be 1–8")
  if not 0.25<=idle_sleep_seconds<=60:raise ValueError("idle_sleep_seconds must be 0.25–60")
  if any(not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() for k,v in workers.items()):
   raise ValueError("Worker identities and session tokens must be non-empty")
  self.runtime=runtime;self.workers=dict(workers);self.max_workers=min(max_workers,len(workers))
  self.idle_sleep=idle_sleep_seconds;self.heartbeat=heartbeat or (lambda agent,status:None)
  self._stop=threading.Event();self._lock=threading.Lock();self._started=False;self._finished=False;self._status={k:"REGISTERED_NOT_STARTED" for k in workers}
  self._counts={k:0 for k in workers};self._errors={k:0 for k in workers}
 def stop(self)->None:self._stop.set()
 def status(self)->dict:
  with self._lock:return {"supervisor":"STOPPED" if self._finished else "STOPPING" if self._stop.is_set() and self._started else "RUNNING" if self._started else "READY_NOT_STARTED",
   "workers":[{"agent_id":k,"status":self._status[k],"completed_runs":self._counts[k],"errors":self._errors[k]} for k in self.workers],
   "active_workers":sum(1 for x in self._status.values() if x=="WORKING")}
 def _worker(self,agent_id:str,token:str,max_tasks:int|None):
  completed=0
  while not self._stop.is_set() and (max_tasks is None or completed<max_tasks):
   try:
    result=self.runtime.execute_one(session_token=token)
    if result is None:
     with self._lock:self._status[agent_id]="IDLE"
     self.heartbeat(agent_id,"IDLE")
     self._stop.wait(self.idle_sleep)
     continue
    completed+=1
    with self._lock:self._counts[agent_id]+=1;self._status[agent_id]="WORKING"
    self.heartbeat(agent_id,"WORKING")
   except Exception as exc:
    with self._lock:self._errors[agent_id]+=1;self._status[agent_id]="ERROR_BACKOFF"
    self.heartbeat(agent_id,"ERROR_BACKOFF")
    self._stop.wait(min(30,self.idle_sleep*2))
  with self._lock:self._status[agent_id]="STOPPED"
  self.heartbeat(agent_id,"STOPPED")
  return {"agent_id":agent_id,"completed_runs":completed,"errors":self._errors[agent_id]}
 def run_until_stopped(self,*,max_tasks_per_agent:int|None=None)->list[dict]:
  if max_tasks_per_agent is not None and (isinstance(max_tasks_per_agent,bool) or max_tasks_per_agent<1):
   raise ValueError("max_tasks_per_agent must be positive")
  self._stop.clear()
  with self._lock:
   self._started=True;self._finished=False
   for agent in self.workers:self._status[agent]="WORKING"
  with ThreadPoolExecutor(max_workers=self.max_workers,thread_name_prefix="wi-agent") as pool:
   futures=[pool.submit(self._worker,agent,token,max_tasks_per_agent) for agent,token in self.workers.items()]
   results=[future.result() for future in futures]
  with self._lock:self._finished=True
  return results
