import threading,unittest
from wi.worker_supervisor import WorkerSupervisor
class FakeRuntime:
 def execute_one(self,*,session_token):
  if session_token=="stop":return None
  return {"status":"AWAITING_REVIEW"}
class WorkerSupervisorTests(unittest.TestCase):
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
  self.assertEqual(result,[{"agent_id":"a","completed_runs":0,"errors":0}])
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
