import threading,unittest,tempfile,sqlite3
from pathlib import Path
from wi.ledger import EventLedger
from wi.worker_supervisor import WorkerSupervisor,DurableWorkerHeartbeat,HeadquartersWorkerHeartbeat
from wi.presence import PresenceService
class FakeRuntime:
 def execute_one(self,*,session_token):
  if session_token=="stop":return None
  return {"status":"AWAITING_REVIEW"}
class WorkerSupervisorTests(unittest.TestCase):

 def test_headquarters_worker_heartbeat_atomically_projects_room_presence(self):
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";ledger=EventLedger(db)
   layout=Path(__file__).resolve().parents[1]/"config"/"office_layout.json"
   presence=PresenceService(ledger,layout)
   heartbeat=HeadquartersWorkerHeartbeat(database=db,ledger=ledger,presence_service=presence,
    assignments={"agent-a":{"floor_id":"whetzy","location_id":"engineering"}},
    runtime_versions={"agent-a":"runtime-v1"})
   heartbeat("agent-a","WORKING");heartbeat("agent-a","ERROR_BACKOFF")
   events=ledger.list_events(limit=10,latest=True)
   locations=[e for e in events if e.event_type=="agent.location.changed"]
   self.assertEqual(len(locations),2)
   self.assertEqual(locations[0].payload["status"],"BLOCKED")
   self.assertEqual(locations[1].payload["status"],"WORKING")
   self.assertEqual(locations[0].actor_version,"runtime-v1")
   self.assertEqual(locations[0].payload["source"],"trusted-worker-supervisor")
   self.assertTrue(locations[0].payload["session_ref"].startswith("worker-supervisor-sha256:"))
   self.assertEqual(heartbeat.recent()[0]["status"],"ERROR_BACKOFF")

 def test_worker_supervisor_projects_execution_start_and_completion_to_headquarters(self):
  class OneTaskRuntime:
   def execute_one(self,*,session_token):return {"status":"AWAITING_REVIEW"}
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";ledger=EventLedger(db)
   presence=PresenceService(ledger,Path(__file__).resolve().parents[1]/"config"/"office_layout.json")
   heartbeat=HeadquartersWorkerHeartbeat(database=db,ledger=ledger,presence_service=presence,
    assignments={"agent-a":{"floor_id":"whetzy","location_id":"engineering"}},
    runtime_versions={"agent-a":"runtime-v1"})
   supervisor=WorkerSupervisor(OneTaskRuntime(),workers={"agent-a":"token"},
    max_workers=1,idle_sleep_seconds=.25,heartbeat=heartbeat)
   result=supervisor.run_until_stopped(max_tasks_per_agent=1)
   self.assertEqual(result[0]["completed_runs"],1)
   locations=[e for e in ledger.list_events(limit=20)
    if e.event_type=="agent.location.changed"]
   self.assertEqual([e.payload["status"] for e in locations],["WORKING","IDLE"])
   self.assertTrue(all(e.payload["location_id"]=="engineering" for e in locations))

 def test_headquarters_worker_heartbeat_requires_explicit_valid_room_and_version(self):
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";ledger=EventLedger(db)
   presence=PresenceService(ledger,Path(__file__).resolve().parents[1]/"config"/"office_layout.json")
   with self.assertRaises(ValueError):
    HeadquartersWorkerHeartbeat(database=db,ledger=ledger,presence_service=presence,
     assignments={"agent-a":{"floor_id":"whetzy","location_id":"not-a-room"}},
     runtime_versions={"agent-a":"runtime-v1"})
   with self.assertRaises(ValueError):
    HeadquartersWorkerHeartbeat(database=db,ledger=ledger,presence_service=presence,
     assignments={"agent-a":{"floor_id":"whetzy","location_id":"engineering"}},
     runtime_versions={"agent-a":"unassigned"})

 def test_headquarters_worker_heartbeat_rolls_back_both_events_and_state_on_ledger_failure(self):
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";ledger=EventLedger(db)
   presence=PresenceService(ledger,Path(__file__).resolve().parents[1]/"config"/"office_layout.json")
   heartbeat=HeadquartersWorkerHeartbeat(database=db,ledger=ledger,presence_service=presence,
    assignments={"agent-a":{"floor_id":"whetzy","location_id":"engineering"}},
    runtime_versions={"agent-a":"runtime-v1"})
   original=ledger.append_in_transaction
   def fail(conn,**kwargs):
    if kwargs.get("event_type")=="agent.location.changed":raise OSError("ledger unavailable")
    return original(conn,**kwargs)
   ledger.append_in_transaction=fail
   with self.assertRaises(OSError):heartbeat("agent-a","WORKING")
   ledger.append_in_transaction=original
   self.assertEqual(heartbeat.recent(),[])
   self.assertEqual(ledger.list_events(limit=10,latest=True),[])



 def test_durable_heartbeat_persists_state_and_hash_chained_event(self):
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";ledger=EventLedger(db)
   heartbeat=DurableWorkerHeartbeat(database=db,ledger=ledger)
   heartbeat("agent-a","WORKING");heartbeat("agent-a","WORKED")
   rows=heartbeat.recent()
   self.assertEqual(rows[0]["status"],"WORKED")
   self.assertEqual(rows[0]["sequence"],2)
   with sqlite3.connect(db) as conn:
    events=conn.execute("SELECT event_type FROM ledger_events WHERE aggregate_id='agent-a' ORDER BY event_id").fetchall()
   self.assertEqual(events,[("runtime.worker.heartbeat",),("runtime.worker.heartbeat",)])

 def test_durable_heartbeat_rolls_back_state_when_audit_append_fails(self):
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";ledger=EventLedger(db)
   heartbeat=DurableWorkerHeartbeat(database=db,ledger=ledger)
   original=ledger.append_in_transaction
   def fail(conn,**kwargs): raise OSError("ledger unavailable")
   ledger.append_in_transaction=fail
   with self.assertRaises(OSError):heartbeat("agent-a","WORKING")
   ledger.append_in_transaction=original
   self.assertEqual(heartbeat.recent(),[])
   with sqlite3.connect(db) as conn:
    self.assertEqual(conn.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0],0)

 def test_durable_heartbeat_rejects_unrecognized_status_and_database_mismatch(self):
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";other=Path(tmp)/"other.db";ledger=EventLedger(db)
   heartbeat=DurableWorkerHeartbeat(database=db,ledger=ledger)
   with self.assertRaises(ValueError):heartbeat("agent-a","UNKNOWN")
   with self.assertRaises(ValueError):DurableWorkerHeartbeat(database=other,ledger=ledger)


 def test_worker_supervisor_can_use_durable_heartbeat_adapter(self):
  class OneTaskRuntime:
   def execute_one(self,*,session_token):return {"status":"AWAITING_REVIEW"}
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";ledger=EventLedger(db)
   heartbeat=DurableWorkerHeartbeat(database=db,ledger=ledger)
   supervisor=WorkerSupervisor(OneTaskRuntime(),workers={"agent-a":"token"},
    max_workers=1,idle_sleep_seconds=.25,heartbeat=heartbeat)
   result=supervisor.run_until_stopped(max_tasks_per_agent=1)
   self.assertEqual(result[0]["completed_runs"],1)
   self.assertEqual(heartbeat.recent()[0]["status"],"WORKED")
   with sqlite3.connect(db) as conn:
    payloads=[row[0] for row in conn.execute(
     "SELECT payload_json FROM ledger_events WHERE event_type='runtime.worker.heartbeat' ORDER BY event_id")]
   self.assertEqual([__import__("json").loads(item)["status"] for item in payloads],
    ["WORKING","WORKED"])


 def test_required_heartbeat_audit_failure_prevents_worker_execution(self):
  calls=[]
  class OneTaskRuntime:
   def execute_one(self,*,session_token):calls.append(session_token);return {"status":"AWAITING_REVIEW"}
  class RequiredBrokenHeartbeat:
   required=True
   def __call__(self,agent,status):raise OSError("ledger unavailable")
  supervisor=WorkerSupervisor(OneTaskRuntime(),workers={"agent-a":"token"},
   max_workers=1,idle_sleep_seconds=.25,heartbeat=RequiredBrokenHeartbeat())
  result=supervisor.run_until_stopped(max_tasks_per_agent=1)
  self.assertEqual(calls,[])
  self.assertEqual(result[0]["completed_runs"],0)
  self.assertEqual(result[0]["errors"],1)
  self.assertEqual(supervisor.status()["heartbeat_errors"],1)


 def test_required_completion_heartbeat_audit_failure_stops_future_work(self):
  calls=[]
  class Runtime:
   def execute_one(self,*,session_token):calls.append(session_token);return {"status":"AWAITING_REVIEW"}
  class CompletionAuditFailure:
   required=True
   def __init__(self):self.statuses=[]
   def __call__(self,agent,status):
    self.statuses.append(status)
    if status=="WORKED":raise OSError("ledger unavailable")
  heartbeat=CompletionAuditFailure()
  supervisor=WorkerSupervisor(Runtime(),workers={"agent-a":"a","agent-b":"b"},
   max_workers=1,idle_sleep_seconds=.25,heartbeat=heartbeat)
  result=supervisor.run_until_stopped()
  self.assertEqual(calls,["a"])
  self.assertEqual(heartbeat.statuses,["WORKING","WORKED"])
  self.assertEqual(result[0]["completed_runs"],1)
  self.assertEqual(supervisor.status()["supervisor"],"STOPPED")

 def test_round_robin_visits_all_agents_with_bounded_concurrency(self):
  class OneTaskRuntime:
   def execute_one(self,*,session_token): return {"status":"AWAITING_REVIEW"}
  supervisor=WorkerSupervisor(OneTaskRuntime(),workers={"a":"a-token","b":"b-token","c":"c-token"},max_workers=1,idle_sleep_seconds=.25)
  result=supervisor.run_until_stopped(max_tasks_per_agent=1)
  self.assertEqual({x["agent_id"] for x in result},{"a","b","c"})
  self.assertTrue(all(x["completed_runs"]==1 for x in result))
  self.assertEqual(supervisor.status()["supervisor"],"STOPPED")
 def test_worker_pool_is_bounded_and_stoppable(self):
  stop=threading.Event();heartbeats=[]
  def beat(agent,status):
   heartbeats.append((agent,status))
   if status=="IDLE":stop.set()
  supervisor=WorkerSupervisor(FakeRuntime(),workers={"a":"stop"},max_workers=1,idle_sleep_seconds=.25,heartbeat=beat)
  thread=threading.Thread(target=supervisor.run_until_stopped)
  thread.start();stop.wait(2);supervisor.stop();thread.join(2)
  self.assertFalse(thread.is_alive())
  self.assertEqual(supervisor.status()["workers"][0]["status"],"STOPPED")
 def test_heartbeat_failure_does_not_abort_task_execution_or_shutdown(self):
  class OneTaskRuntime:
   def execute_one(self,*,session_token): return {"status":"AWAITING_REVIEW"}
  def broken_heartbeat(agent,status): raise RuntimeError("telemetry offline")
  supervisor=WorkerSupervisor(OneTaskRuntime(),workers={"a":"token"},max_workers=1,
   idle_sleep_seconds=.25,heartbeat=broken_heartbeat)
  result=supervisor.run_until_stopped(max_tasks_per_agent=1)
  self.assertEqual(result[0]["completed_runs"],1)
  self.assertEqual(supervisor.status()["supervisor"],"STOPPED")
  self.assertGreater(supervisor.status()["heartbeat_errors"],0)
 def test_worker_count_and_limits_are_bounded(self):
  with self.assertRaises(ValueError):WorkerSupervisor(FakeRuntime(),workers={},max_workers=1)
  with self.assertRaises(ValueError):WorkerSupervisor(FakeRuntime(),workers={"a":"x"},max_workers=9)
 def test_continuous_worker_renews_short_lived_session_each_cycle(self):
  issued=[];observed=[]
  class CaptureRuntime:
   def execute_one(self,*,session_token):
    observed.append(session_token)
    return {"status":"AWAITING_REVIEW"}
  supervisor=WorkerSupervisor(CaptureRuntime(),workers={"a":"expired-token","b":"expired-token"},
   max_workers=1,idle_sleep_seconds=.25,
   session_issuer=lambda agent:(issued.append(agent) or f"fresh-{agent}-{len(issued)}"))
  result=supervisor.run_until_stopped(max_tasks_per_agent=1)
  self.assertEqual(set(issued),{"a","b"})
  self.assertEqual(set(observed),{"fresh-a-1","fresh-b-2"})
  self.assertTrue(all(x["completed_runs"]==1 for x in result))
 def test_stop_before_start_is_not_cleared_or_ignored(self):
  supervisor=WorkerSupervisor(FakeRuntime(),workers={"a":"token"},max_workers=1)
  supervisor.stop()
  self.assertEqual(supervisor.status()["supervisor"],"STOP_REQUESTED")
  result=supervisor.run_until_stopped()
  self.assertEqual(result,[{"agent_id":"a","completed_runs":0,"errors":0,"cancelled_runs":0}])
  self.assertEqual(supervisor.status()["supervisor"],"STOPPED")
  with self.assertRaises(RuntimeError):supervisor.run_until_stopped()
 def test_stop_signal_reaches_cancellation_aware_inflight_runtime(self):
  entered=threading.Event();observed=[]
  class CancellationAwareRuntime:
   supports_cancellation_event=True
   def execute_one(self,*,session_token,cancellation_event):
    entered.set()
    cancellation_event.wait(2)
    observed.append(cancellation_event.is_set())
    return None
  supervisor=WorkerSupervisor(CancellationAwareRuntime(),workers={"a":"token"},
   max_workers=1,idle_sleep_seconds=.25)
  thread=threading.Thread(target=supervisor.run_until_stopped)
  thread.start()
  self.assertTrue(entered.wait(2))
  supervisor.stop()
  thread.join(2)
  self.assertFalse(thread.is_alive())
  self.assertEqual(observed,[True])
  self.assertEqual(supervisor.status()["supervisor"],"STOPPED")
 def test_stop_skips_queued_workers_and_waits_for_claimed_work(self):
  entered=threading.Event();release=threading.Event();calls=[]
  class BlockingRuntime:
   def execute_one(self,*,session_token):
    calls.append(session_token)
    if session_token=="first":
     entered.set()
     if not release.wait(2):raise TimeoutError("test release timed out")
    return {"status":"AWAITING_REVIEW"}
  supervisor=WorkerSupervisor(BlockingRuntime(),workers={"a":"first","b":"queued"},
   max_workers=1,idle_sleep_seconds=.25)
  thread=threading.Thread(target=supervisor.run_until_stopped)
  thread.start()
  self.assertTrue(entered.wait(2))
  supervisor.stop()
  release.set()
  thread.join(2)
  self.assertFalse(thread.is_alive())
  self.assertEqual(calls,["first"])
  self.assertEqual(supervisor.status()["supervisor"],"STOPPED")
 def test_bounded_wait_reports_stopped_state_and_validates_timeout(self):
  supervisor=WorkerSupervisor(FakeRuntime(),workers={"agent-a":"token-a"},max_workers=1)
  self.assertFalse(supervisor.wait_stopped(timeout_seconds=0))
  with self.assertRaises(ValueError):supervisor.wait_stopped(timeout_seconds=301)
  with self.assertRaises(ValueError):supervisor.wait_stopped(timeout_seconds=True)
  supervisor.stop()
  # A pre-start stop is a pending request, not a completed lifecycle transition.
  self.assertFalse(supervisor.wait_stopped(timeout_seconds=0))
  self.assertEqual(supervisor.status()["supervisor"],"STOP_REQUESTED")
  result=supervisor.run_until_stopped()
  self.assertEqual(result[0]["cancelled_runs"],0)
  self.assertTrue(supervisor.wait_stopped(timeout_seconds=0))
  with self.assertRaisesRegex(RuntimeError,"single-use"):
   supervisor.run_until_stopped()

 def test_runtime_cancellation_is_normal_shutdown_not_worker_error(self):
  from wi.runtime import RuntimeCancelled
  entered=threading.Event()
  class Runtime:
   supports_cancellation_event=True
   def execute_one(self,*,session_token,cancellation_event):
    entered.set()
    cancellation_event.wait(2)
    raise RuntimeCancelled("shutdown requested")
  heartbeats=[]
  supervisor=WorkerSupervisor(Runtime(),workers={"agent-a":"token"},max_workers=1,
   idle_sleep_seconds=.25,heartbeat=lambda agent,status:heartbeats.append(status))
  thread=threading.Thread(target=supervisor.run_until_stopped)
  thread.start()
  self.assertTrue(entered.wait(2))
  supervisor.stop()
  thread.join(2)
  self.assertFalse(thread.is_alive())
  self.assertEqual(supervisor.status()["supervisor"],"STOPPED")
  self.assertEqual(supervisor.status()["workers"][0]["errors"],0)
  self.assertEqual(supervisor.status()["workers"][0]["status"],"STOPPED")
  self.assertEqual(supervisor.status()["workers"][0]["cancelled_runs"],1)
  self.assertIn("STOPPED",heartbeats)
  self.assertNotIn("ERROR_BACKOFF",heartbeats)

 def test_worker_start_registers_with_ready_host_before_execution(self):
  from wi.runtime_host import RuntimeHostLifecycle
  class OneTaskRuntime:
   def execute_one(self,*,session_token):return {"status":"AWAITING_REVIEW"}
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";ledger=EventLedger(db)
   lifecycle=RuntimeHostLifecycle(database=db,ledger=ledger)
   lifecycle.start()
   supervisor=WorkerSupervisor(OneTaskRuntime(),workers={"agent-a":"token"},
    max_workers=1,idle_sleep_seconds=.25,lifecycle=lifecycle)
   started=supervisor.start(max_tasks_per_agent=1)
   self.assertIn(started["supervisor"],{"RUNNING","STOPPED"})
   self.assertEqual(lifecycle.status()["worker_supervisors"],1)
   stopped=lifecycle.shutdown(timeout_seconds=5)
   self.assertEqual(stopped["state"],"STOPPED")
   self.assertTrue(stopped["workers_drained"])

 def test_worker_start_is_blocked_when_host_is_not_ready(self):
  from wi.runtime_host import RuntimeHostLifecycle
  class OneTaskRuntime:
   def execute_one(self,*,session_token):return None
  with tempfile.TemporaryDirectory() as tmp:
   db=Path(tmp)/"wi.db";ledger=EventLedger(db)
   lifecycle=RuntimeHostLifecycle(database=db,ledger=ledger)
   supervisor=WorkerSupervisor(OneTaskRuntime(),workers={"agent-a":"token"},
    max_workers=1,idle_sleep_seconds=.25,lifecycle=lifecycle)
   with self.assertRaisesRegex(RuntimeError,"READY host"):
    supervisor.start(max_tasks_per_agent=1)
   self.assertFalse(supervisor.status()["background_thread_alive"])

