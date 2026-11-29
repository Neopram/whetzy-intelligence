import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from wi.runtime_host import build_runtime_host,RuntimeHostUnavailable,validate_runtime_catalog_grants,whetzy_owner_authority_ready,validate_runtime_owner_identity,RuntimeHostLifecycle,RuntimeHostSignalBridge,load_runtime_session_secret,resolve_whetzy_github_client,load_whetzy_github_app_token_provider
class RuntimeHostTests(unittest.TestCase):
 def test_host_lifecycle_requires_explicit_start_and_reports_readiness(self):
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   self.assertEqual(host.status()["state"],"PREPARED_NOT_STARTED")
   self.assertFalse(host.readiness()["ready"])
   self.assertFalse(host.liveness()["live"])
   ready=host.start()
   self.assertEqual(ready["state"],"READY")
   self.assertTrue(ready["ready"]);self.assertTrue(ready["live"])
   self.assertFalse(ready["workers_started"]);self.assertFalse(ready["providers_called"])
   stopped=host.shutdown()
   self.assertEqual(stopped["state"],"STOPPED")
   self.assertFalse(stopped["ready"]);self.assertFalse(stopped["live"])
   self.assertEqual(host.shutdown()["state"],"STOPPED")
   with self.assertRaises(RuntimeHostUnavailable):host.start()

 def test_host_lifecycle_fails_readiness_when_ledger_integrity_fails(self):
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   ledger.verify_chain=lambda:(False,7)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   with self.assertRaises(RuntimeHostUnavailable):host.start()
   self.assertEqual(host.status()["state"],"DEGRADED")
   self.assertFalse(host.readiness()["ready"])
   self.assertTrue(host.liveness()["live"])
   self.assertEqual(host.status()["checks"]["ledger"],"FAIL")

 def test_runtime_does_not_start_without_explicit_principals(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/"config").mkdir()
   (root/"config"/"runtime_principals.json").write_text(json.dumps({"principals":[]}))
   with patch.dict(os.environ,{"WI_RUNTIME_SESSION_SECRET":"a"*64},clear=True):
    with self.assertRaises(RuntimeHostUnavailable):build_runtime_host(root=root,database=root/"wi.sqlite3")
 def test_invalid_runtime_secret_is_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/"config").mkdir()
   with patch.dict(os.environ,{"WI_RUNTIME_SESSION_SECRET":"short"},clear=True):
    with self.assertRaises(RuntimeHostUnavailable):build_runtime_host(root=root,database=root/"wi.sqlite3")

 def test_whetzy_gateway_requires_canonical_fgt_owner_authority(self):
  self.assertFalse(whetzy_owner_authority_ready(None))
  self.assertFalse(whetzy_owner_authority_ready(SimpleNamespace(owner_id="owner")))
  self.assertFalse(whetzy_owner_authority_ready(SimpleNamespace(owner_id="other")))
  self.assertTrue(whetzy_owner_authority_ready(SimpleNamespace(owner_id="FGT")))

 def test_runtime_administration_requires_one_canonical_fgt_identity(self):
  self.assertEqual(validate_runtime_owner_identity(
   owner_sessions=SimpleNamespace(owner_id="FGT"),configured_owner_id="FGT"),"FGT")
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_owner_identity(owner_sessions=SimpleNamespace(owner_id="owner"),configured_owner_id="FGT")
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_owner_identity(owner_sessions=None,configured_owner_id="owner")

 def test_runtime_grants_must_exist_in_known_catalogs(self):
  departments,skills=validate_runtime_catalog_grants(
   departments=["core"],skills=["python"],
   known_departments={"core","whetzy"},known_skills={"python","testing"})
  self.assertEqual(departments,("core",))
  self.assertEqual(skills,("python",))
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_catalog_grants(departments=["unknown"],skills=["python"],
    known_departments={"core"},known_skills={"python"})
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_catalog_grants(departments=["core"],skills=["unknown"],
    known_departments={"core"},known_skills={"python"})
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_catalog_grants(departments=["core","core"],skills=["python"],
    known_departments={"core"},known_skills={"python"})
 def test_shutdown_request_is_cooperative_and_prevents_lifecycle_restart(self):
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3"
   ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   signal=host.request_shutdown()
   self.assertTrue(host.shutdown_event.is_set())
   self.assertTrue(signal["shutdown_requested"])
   self.assertFalse(signal["workers_started"])
   self.assertFalse(signal["providers_called"])
   with self.assertRaises(RuntimeHostUnavailable):host.start()
   self.assertEqual(host.shutdown()["state"],"STOPPED")
   self.assertTrue(host.status()["shutdown_requested"])
 def test_shutdown_requested_during_readiness_check_prevents_ready_state(self):
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3"
   ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   original=ledger.verify_chain
   def request_during_check():
    host.request_shutdown()
    return original()
   ledger.verify_chain=request_during_check
   with self.assertRaises(RuntimeHostUnavailable):host.start()
   self.assertEqual(host.status()["state"],"STOPPED")
   self.assertFalse(host.readiness()["ready"])
   self.assertTrue(host.status()["shutdown_requested"])
 def test_signal_bridge_is_explicit_restorable_and_only_requests_shutdown(self):
  import signal as signal_module
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3"
   ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   bridge=RuntimeHostSignalBridge(host)
   previous={signal_module.SIGINT:object(),signal_module.SIGTERM:object()}
   installed=[]
   def fake_signal(signum,handler):
    installed.append((signum,handler))
    return previous[signum]
   with patch("wi.runtime_host.signal.signal",side_effect=fake_signal):
    self.assertTrue(bridge.install())
    self.assertFalse(bridge.install())
    self.assertEqual(len(installed),2)
    for _,handler in installed:handler(0,None)
    self.assertTrue(host.shutdown_event.is_set())
    self.assertEqual(host.status()["state"],"PREPARED_NOT_STARTED")
    self.assertTrue(bridge.restore())
    self.assertFalse(bridge.restore())
   self.assertEqual(len(installed),4)
 def test_signal_bridge_rejects_install_outside_main_thread(self):
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3"
   ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   bridge=RuntimeHostSignalBridge(RuntimeHostLifecycle(database=database,ledger=ledger))
   with patch("wi.runtime_host.threading.current_thread",return_value=object()):
    with self.assertRaises(RuntimeHostUnavailable):bridge.install()

 def test_host_process_session_is_closed_durably_on_graceful_shutdown(self):
  import sqlite3
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   ready=host.start()
   session_id=ready["process_session_id"]
   with sqlite3.connect(database) as db:
    row=db.execute("SELECT status FROM runtime_host_sessions WHERE session_id=?",(session_id,)).fetchone()
   self.assertEqual(row[0],"RUNNING")
   host.shutdown()
   with sqlite3.connect(database) as db:
    row=db.execute("SELECT status,stopped_at FROM runtime_host_sessions WHERE session_id=?",(session_id,)).fetchone()
    events=[r[0] for r in db.execute("SELECT event_type FROM ledger_events WHERE aggregate_id=? ORDER BY event_id",(session_id,))]
   self.assertEqual(row[0],"STOPPED")
   self.assertTrue(row[1])
   self.assertEqual(events,["runtime.host.process_started","runtime.host.process_stopped"])

 def test_new_host_detects_abandoned_process_without_replaying_work(self):
  import sqlite3
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   crashed=RuntimeHostLifecycle(database=database,ledger=ledger)
   first=crashed.start()
   crashed_id=first["process_session_id"]
   # Deliberately omit shutdown to model abrupt process loss.
   restarted=RuntimeHostLifecycle(database=database,ledger=ledger)
   restarted._process_is_alive=lambda pid:False
   second=restarted.start()
   self.assertEqual(second["recovery_status"],"INTERRUPTED_SESSIONS_DETECTED")
   self.assertEqual(second["interrupted_sessions"],[crashed_id])
   self.assertFalse(second["automatic_replay"])
   with sqlite3.connect(database) as db:
    old=db.execute("SELECT status,interrupted_by FROM runtime_host_sessions WHERE session_id=?",(crashed_id,)).fetchone()
    new=db.execute("SELECT status FROM runtime_host_sessions WHERE session_id=?",(second["process_session_id"],)).fetchone()
    events=[r[0] for r in db.execute("SELECT event_type FROM ledger_events WHERE aggregate_id=? ORDER BY event_id",(second["process_session_id"],))]
   self.assertEqual(old[0],"INTERRUPTED")
   self.assertEqual(old[1],second["process_session_id"])
   self.assertEqual(new[0],"RUNNING")
   self.assertEqual(events,["runtime.host.previous_process_interrupted","runtime.host.process_started"])
   self.assertFalse(restarted.status()["workers_started"])
   self.assertFalse(restarted.status()["providers_called"])

 def test_process_session_registration_rolls_back_when_audit_append_fails(self):
  import sqlite3
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   original=ledger.append_in_transaction
   def fail(*args,**kwargs):raise OSError("audit unavailable")
   ledger.append_in_transaction=fail
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   with self.assertRaises(OSError):host.start()
   with sqlite3.connect(database) as db:
    count=db.execute("SELECT COUNT(*) FROM runtime_host_sessions").fetchone()[0]
   self.assertEqual(count,0)
   self.assertEqual(host.status()["state"],"DEGRADED")
   ledger.append_in_transaction=original

 def test_second_live_host_process_is_rejected_without_marking_first_interrupted(self):
  import sqlite3
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   first=RuntimeHostLifecycle(database=database,ledger=ledger)
   first.start()
   second=RuntimeHostLifecycle(database=database,ledger=ledger)
   with self.assertRaisesRegex(RuntimeHostUnavailable,"already active"):second.start()
   with sqlite3.connect(database) as db:
    rows=db.execute("SELECT status FROM runtime_host_sessions").fetchall()
   self.assertEqual(rows,[("RUNNING",)])
   self.assertEqual(second.status()["state"],"DEGRADED")

 def test_host_shutdown_waits_for_attached_worker_drain_before_closing_process_session(self):
  import sqlite3
  class FakeWorkerSupervisor:
   def __init__(self):self.waits=[False,True];self.stop_calls=0;self.timeouts=[]
   def status(self):return {"supervisor":"RUNNING"}
   def stop(self):self.stop_calls+=1
   def wait_stopped(self,*,timeout_seconds):
    self.timeouts.append(timeout_seconds)
    return self.waits.pop(0)
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   session=host.start()["process_session_id"]
   worker=FakeWorkerSupervisor()
   self.assertTrue(host.attach_worker_supervisor(worker)["attached"])
   first=host.shutdown(timeout_seconds=0)
   self.assertEqual(first["state"],"STOPPING")
   self.assertFalse(first["workers_drained"])
   with sqlite3.connect(database) as db:
    status=db.execute("SELECT status FROM runtime_host_sessions WHERE session_id=?",(session,)).fetchone()[0]
   self.assertEqual(status,"RUNNING")
   second=host.shutdown(timeout_seconds=1)
   self.assertEqual(second["state"],"STOPPED")
   self.assertTrue(second["workers_drained"])
   self.assertEqual(worker.stop_calls,2)
   with sqlite3.connect(database) as db:
    status=db.execute("SELECT status FROM runtime_host_sessions WHERE session_id=?",(session,)).fetchone()[0]
   self.assertEqual(status,"STOPPED")

 def test_host_can_register_dormant_worker_before_start_and_drain_it_on_shutdown(self):
  class UnstartedWorker:
   def __init__(self):self.stopped=0
   def status(self):return {"supervisor":"READY_NOT_STARTED"}
   def stop(self):self.stopped+=1
   def wait_stopped(self,*,timeout_seconds):return True
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger);host.start()
   worker=UnstartedWorker()
   self.assertTrue(host.attach_worker_supervisor(worker)["attached"])
   stopped=host.shutdown(timeout_seconds=1)
   self.assertEqual(stopped["state"],"STOPPED")
   self.assertEqual(worker.stopped,1)

 def test_host_shutdown_drains_attached_operations_service(self):
  class FakeManagedService:
   def __init__(self):self.stop_calls=0;self.wait_calls=0
   def status(self):return {"state":"PREPARED_NOT_STARTED"}
   def start(self):return self.status()
   def stop(self):self.stop_calls+=1
   def wait_stopped(self,*,timeout_seconds):
    self.wait_calls+=1
    return True
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger);host.start()
   service=FakeManagedService()
   self.assertTrue(host.attach_managed_service(service)["attached"])
   stopped=host.shutdown(timeout_seconds=5)
   self.assertEqual(stopped["state"],"STOPPED")
   self.assertEqual(service.stop_calls,1)
   self.assertEqual(service.wait_calls,1)
   self.assertEqual(stopped["managed_services"],1)

 def test_host_rejects_managed_service_registration_after_shutdown_request(self):
  class FakeManagedService:
   def status(self):return {"state":"PREPARED_NOT_STARTED"}
   def start(self):pass
   def stop(self):pass
   def wait_stopped(self,*,timeout_seconds):return True
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger);host.start()
   host.request_shutdown()
   with self.assertRaisesRegex(RuntimeHostUnavailable,"accepting work"):
    host.attach_managed_service(FakeManagedService())
   self.assertEqual(host.shutdown(timeout_seconds=1)["state"],"STOPPED")

 def test_host_rejects_managed_service_attachment_before_readiness(self):
  class FakeManagedService:
   def status(self):return {}
   def start(self):pass
   def stop(self):pass
   def wait_stopped(self,*,timeout_seconds):return True
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   with self.assertRaisesRegex(RuntimeHostUnavailable,"ready host"):
    host.attach_managed_service(FakeManagedService())


 def test_whetzy_token_provider_injection_is_explicit_and_does_not_fetch(self):
  class TokenProvider:
   def __init__(self):self.calls=0
   def get_read_only_credential(self,*,repository):
    self.calls+=1
    raise AssertionError("provider must not be called while constructing the client")
  provider=TokenProvider()
  client=resolve_whetzy_github_client(token_provider=provider)
  from wi.whetzy_github_reader import GitHubRESTContentsClient
  self.assertIsInstance(client,GitHubRESTContentsClient)
  self.assertIs(client.token_provider,provider)
  self.assertEqual(0,provider.calls)
  with self.assertRaises(RuntimeHostUnavailable):
   resolve_whetzy_github_client(existing_client=object(),token_provider=provider)


 def test_disabled_whetzy_github_app_profile_does_not_open_dpapi_vault(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)
   (root/"config").mkdir()
   config={"enabled":False,"status":"NOT_CONFIGURED"}
   path=root/"config"/"whetzy_github_app.json"
   path.write_text(json.dumps(config),encoding="utf-8")
   self.assertIsNone(load_whetzy_github_app_token_provider(root=root,config_path=path))

 def test_whetzy_github_app_profile_rejects_non_read_only_scopes_before_host_access(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)
   (root/"config").mkdir()
   config=json.loads((Path(__file__).resolve().parents[1]/"config"/"whetzy_github_app.json").read_text(encoding="utf-8"))
   config.update({
    "enabled":True,"status":"READY_TO_CONNECT",
    "app_client_id":"Iv1.synthetic-client-id","installation_id":12345
   })
   config["token_request"]["permissions"]={"contents":"write","metadata":"read"}
   path=root/"config"/"whetzy_github_app.json"
   path.write_text(json.dumps(config),encoding="utf-8")
   with self.assertRaises(RuntimeHostUnavailable):
    load_whetzy_github_app_token_provider(root=root,config_path=path)

 def test_whetzy_github_app_requires_windows_dpapi_after_profile_is_valid(self):
  import os
  if os.name=="nt":
   self.skipTest("DPAPI platform rejection is not applicable on Windows")
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)
   (root/"config").mkdir()
   config=json.loads((Path(__file__).resolve().parents[1]/"config"/"whetzy_github_app.json").read_text(encoding="utf-8"))
   config.update({
    "enabled":True,"status":"READY_TO_CONNECT",
    "app_client_id":"Iv1.synthetic-client-id","installation_id":12345
   })
   path=root/"config"/"whetzy_github_app.json"
   path.write_text(json.dumps(config),encoding="utf-8")
   with self.assertRaisesRegex(RuntimeHostUnavailable,"available only on Windows"):
    load_whetzy_github_app_token_provider(root=root,config_path=path)

 def test_runtime_session_secret_uses_injected_secret_manager_and_rejects_invalid_material(self):
  class SecretManager:
   def __init__(self,value):self.value=value
   def get_active_secret(self):return self.value
  self.assertEqual(load_runtime_session_secret(SecretManager(b"x"*32)),b"x"*32)
  with self.assertRaises(RuntimeHostUnavailable):
   load_runtime_session_secret(SecretManager("not-bytes"))
  with self.assertRaises(RuntimeHostUnavailable):
   load_runtime_session_secret(SecretManager(b"short"))

 def test_host_shutdown_waits_for_admitted_supervisor_tick_before_closing_lease(self):
  import sqlite3
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   session=host.start()["process_session_id"]
   host.begin_tick()
   first=host.shutdown(timeout_seconds=0)
   self.assertEqual(first["state"],"STOPPING")
   self.assertEqual(first["active_ticks"],1)
   with sqlite3.connect(database) as db:
    status=db.execute("SELECT status FROM runtime_host_sessions WHERE session_id=?",(session,)).fetchone()[0]
   self.assertEqual(status,"RUNNING")
   host.end_tick()
   second=host.shutdown(timeout_seconds=1)
   self.assertEqual(second["state"],"STOPPED")
   self.assertEqual(second["active_ticks"],0)
   with sqlite3.connect(database) as db:
    status=db.execute("SELECT status FROM runtime_host_sessions WHERE session_id=?",(session,)).fetchone()[0]
   self.assertEqual(status,"STOPPED")

 def test_host_rejects_new_tick_after_shutdown_admission_closes(self):
  with tempfile.TemporaryDirectory() as td:
   database=Path(td)/"wi.sqlite3";ledger=__import__("wi.ledger",fromlist=["EventLedger"]).EventLedger(database)
   host=RuntimeHostLifecycle(database=database,ledger=ledger)
   host.start()
   host.request_shutdown()
   with self.assertRaisesRegex(RuntimeHostUnavailable,"not accepting"):
    host.begin_tick()
   stopped=host.shutdown(timeout_seconds=1)
   self.assertEqual(stopped["state"],"STOPPED")

