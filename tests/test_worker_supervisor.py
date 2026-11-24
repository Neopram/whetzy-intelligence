import threading,unittest
from wi.worker_supervisor import WorkerSupervisor
class FakeRuntime:
 def execute_one(self,*,session_token):
  if session_token=="stop":return None
  return {"status":"AWAITING_REVIEW"}
class WorkerSupervisorTests(unittest.TestCase):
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
 def test_worker_count_and_limits_are_bounded(self):
  with self.assertRaises(ValueError):WorkerSupervisor(FakeRuntime(),workers={},max_workers=1)
  with self.assertRaises(ValueError):WorkerSupervisor(FakeRuntime(),workers={"a":"x"},max_workers=9)
