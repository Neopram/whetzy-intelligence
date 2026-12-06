"""Regression tests for explicit, idempotent bounded supervisor ticks."""
from __future__ import annotations
import tempfile
import sqlite3
import unittest
import threading
import json
from pathlib import Path
from wi.ledger import EventLedger
from wi.runtime_supervisor import RuntimeSupervisor
from wi.owner_auth import OwnerSessionAuthority


class FakeRuntime:
    def __init__(self):
        self.calls=[]
        self.crash_on=None
    def execute_one(self,*,session_token):
        self.calls.append(session_token)
        if session_token==self.crash_on:
            raise KeyboardInterrupt("simulated process interruption")
        if session_token=="token-agent-a":
            return {"run_id":"run-a","task_id":"task-a","status":"AWAITING_REVIEW","artifact_hash":"a"*64}
        return None


class RuntimeSupervisorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.database=Path(self.temp.name)/"wi.sqlite3"
        self.ledger=EventLedger(self.database)
        self.owner_sessions=OwnerSessionAuthority(
            b"runtime-supervisor-owner-session-secret-32bytes",
            self.database,owner_id="owner",ttl_seconds=300)
        self.owner_token=self.owner_sessions.issue()
        self.runtime=FakeRuntime()
        self.supervisor=RuntimeSupervisor(database=self.database,ledger=self.ledger,
            runtime=self.runtime,session_issuer=lambda agent:"token-"+agent,
            agent_ids=["agent-a","agent-b","agent-c"],owner_id="owner",
            owner_sessions=self.owner_sessions)
    def tearDown(self):
        self.temp.cleanup()

    def test_tick_requires_live_owner_session_before_persisting_or_executing(self):
        with self.assertRaises(PermissionError):
            self.supervisor.run_once(owner_session="forged-owner-token",
                request_id="tick-no-owner-session",max_agents=1)
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT 1 FROM runtime_supervisor_runs WHERE request_id='tick-no-owner-session'").fetchone()
        self.assertIsNone(row)
        self.assertEqual(self.runtime.calls,[])
        with self.assertRaises(TypeError):
            self.supervisor.run_once(owner_principal={"actor_id":"owner","role":"OWNER"},
                request_id="tick-identity-only",max_agents=1)

    def test_one_tick_is_bounded_to_selected_agents_and_persists_summary(self):
        result=self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-001",max_agents=2)
        self.assertEqual(result["status"],"COMPLETED")
        self.assertEqual(result["agents_considered"],2)
        self.assertEqual(result["tasks_claimed"],1)
        self.assertEqual(result["awaiting_review"],1)
        self.assertEqual(result["idle_agents"],1)
        self.assertEqual(len(self.runtime.calls),2)
        self.assertFalse(result["continuous_supervision"])
        self.assertEqual(self.supervisor.recent_runs(owner_session=self.owner_token)[0]["status"],"COMPLETED")

    def test_owner_revocation_during_agent_call_leaves_tick_interrupted(self):
        import sqlite3
        calls=[]
        def execute_then_revoke(*, session_token):
            calls.append(session_token)
            self.owner_sessions.revoke(self.owner_token)
            return {"run_id":"run-revoked","task_id":"task-revoked",
                    "status":"AWAITING_REVIEW","artifact_hash":"c"*64}
        self.runtime.execute_one=execute_then_revoke
        with self.assertRaises(PermissionError):
            self.supervisor.run_once(owner_session=self.owner_token,
                request_id="tick-owner-revoked-midflight",max_agents=3)
        self.assertEqual(calls,["token-agent-a"])
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT status,result_json FROM runtime_supervisor_runs WHERE request_id=?",
                ("tick-owner-revoked-midflight",)).fetchone()
            events=[x[0] for x in db.execute(
                "SELECT event_type FROM ledger_events WHERE aggregate_id=? ORDER BY event_id",
                ("tick-owner-revoked-midflight",))]
        self.assertEqual(row[0],"RUNNING")
        payload=json.loads(row[1])
        self.assertEqual(payload["agent_in_flight"],"agent-a")
        self.assertEqual(payload["results"],[])
        self.assertNotIn("runtime.supervisor.agent_finished",events)
        self.assertNotIn("runtime.supervisor.tick_completed",events)

    def test_owner_session_is_revalidated_inside_supervisor_write_transactions(self):
        observed=[]
        original=self.owner_sessions.verify
        def verify(token,*,_connection=None):
            observed.append(bool(_connection is not None and _connection.in_transaction))
            return original(token,_connection=_connection)
        self.owner_sessions.verify=verify
        self.supervisor.run_once(owner_session=self.owner_token,
            request_id="tick-owner-transaction-fence",max_agents=1)
        self.assertGreaterEqual(len(observed),5)
        self.assertTrue(all(observed))

    def test_recent_run_history_binds_owner_session_to_read_transaction(self):
        self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-history-auth",max_agents=1)
        authority = self.owner_sessions
        token = authority.issue()
        rows = self.supervisor.recent_runs(owner_session=token)
        self.assertEqual(rows[0]["request_id"], "tick-history-auth")
        authority.revoke(token)
        with self.assertRaises(PermissionError):
            self.supervisor.recent_runs(owner_session=token)


    def test_recent_runs_closes_its_sqlite_connection(self):
        import sqlite3
        from unittest.mock import patch
        real_connect=sqlite3.connect
        connections=[]
        def tracked_connect(*args,**kwargs):
            connection=real_connect(*args,**kwargs)
            connections.append(connection)
            return connection
        with patch("wi.runtime_supervisor.sqlite3.connect",side_effect=tracked_connect):
            self.supervisor.recent_runs(owner_session=self.owner_token)
        self.assertEqual(len(connections),1)
        with self.assertRaises(sqlite3.ProgrammingError):
            connections[0].execute("SELECT 1")

    def test_same_request_id_returns_persisted_result_without_reexecution(self):
        first=self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-idempotent",max_agents=2)
        second=self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-idempotent",max_agents=2)
        self.assertEqual(first,second)
        self.assertEqual(len(self.runtime.calls),2)

    def test_interrupted_running_tick_is_not_replayed(self):
        import sqlite3
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO runtime_supervisor_runs VALUES (?,?,?,?,?)",
                ("tick-interrupted","RUNNING",None,"2026-11-24T00:00:00Z",None))
        result=self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-interrupted",max_agents=2)
        self.assertEqual(result["status"],"IN_PROGRESS_OR_INTERRUPTED")
        self.assertFalse(result["automatic_replay"])
        self.assertEqual(self.runtime.calls,[])

    def test_partial_progress_survives_process_interruption_without_replay(self):
        self.runtime.crash_on="token-agent-b"
        with self.assertRaises(KeyboardInterrupt):
            self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-partial",max_agents=3)
        self.runtime.crash_on=None
        result=self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-partial",max_agents=3)
        self.assertEqual(result["status"],"IN_PROGRESS_OR_INTERRUPTED")
        self.assertEqual(result["agents_completed"],1)
        self.assertEqual(result["partial_results"][0]["task_id"],"task-a")
        self.assertFalse(result["automatic_replay"])
        self.assertEqual(self.runtime.calls,["token-agent-a","token-agent-b"])

    def test_owner_can_close_interrupted_tick_only_with_evidence_without_replay(self):
        import sqlite3
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO runtime_supervisor_runs VALUES (?,?,?,?,?)",
                ("tick-reconcile","RUNNING",None,"2026-11-24T00:00:00Z",None))
        result=self.supervisor.resolve_interrupted(owner_session=self.owner_token,
            request_id="tick-reconcile",decision="CLOSE_WITHOUT_REPLAY",
            evidence_refs=["artifact:sha256:"+("b"*64)])
        self.assertEqual(result["status"],"RECONCILED_NO_REPLAY")
        self.assertFalse(result["automatic_replay"])
        self.assertEqual(self.runtime.calls,[])
        with self.assertRaises(ValueError):
            self.supervisor.resolve_interrupted(owner_session=self.owner_token,
                request_id="tick-reconcile",decision="REQUEUE",evidence_refs=["evidence"])

    def _fail_atomic_event(self,event_type):
        original=self.ledger.append_in_transaction
        def fail(db,**kwargs):
            if kwargs.get("event_type")==event_type:
                raise OSError("audit unavailable")
            return original(db,**kwargs)
        self.ledger.append_in_transaction=fail
        return original

    def test_tick_creation_rolls_back_if_start_audit_append_fails(self):
        original=self._fail_atomic_event("runtime.supervisor.tick_started")
        with self.assertRaises(OSError):
            self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-start-audit",max_agents=1)
        import sqlite3
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT 1 FROM runtime_supervisor_runs WHERE request_id='tick-start-audit'").fetchone()
        self.assertIsNone(row)
        self.assertEqual(self.runtime.calls,[])
        self.ledger.append_in_transaction=original
    def test_completed_tick_rolls_back_to_interrupted_if_audit_append_fails(self):
        original=self._fail_atomic_event("runtime.supervisor.tick_completed")
        with self.assertRaises(OSError):
            self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-audit-failure",max_agents=2)
        import sqlite3
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT status,result_json FROM runtime_supervisor_runs WHERE request_id='tick-audit-failure'").fetchone()
        self.assertEqual(row[0],"RUNNING")
        self.assertEqual(len(__import__('json').loads(row[1])["results"]),2)
        self.ledger.append_in_transaction=original
        retry=self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-audit-failure",max_agents=2)
        self.assertEqual(retry["status"],"IN_PROGRESS_OR_INTERRUPTED")
        self.assertEqual(len(self.runtime.calls),2)

    def test_interrupted_reconciliation_rolls_back_if_audit_append_fails(self):
        import sqlite3
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO runtime_supervisor_runs VALUES (?,?,?,?,?)",
                ("tick-reconcile-audit","RUNNING",None,"2026-11-24T00:00:00Z",None))
        original=self._fail_atomic_event("runtime.supervisor.tick_reconciled")
        with self.assertRaises(OSError):
            self.supervisor.resolve_interrupted(owner_session=self.owner_token,request_id="tick-reconcile-audit",
                decision="CLOSE_WITHOUT_REPLAY",evidence_refs=["artifact:reviewed"])
        with sqlite3.connect(self.database) as db:
            status=db.execute("SELECT status FROM runtime_supervisor_runs WHERE request_id='tick-reconcile-audit'").fetchone()[0]
        self.assertEqual(status,"RUNNING")
        self.ledger.append_in_transaction=original
    def test_per_agent_start_and_completion_are_audited_with_durable_progress(self):
        import sqlite3
        result=self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-agent-events",max_agents=2)
        self.assertEqual(result["status"],"COMPLETED")
        with sqlite3.connect(self.database) as db:
            events=[row[0] for row in db.execute(
                "SELECT event_type FROM ledger_events WHERE aggregate_id='tick-agent-events' ORDER BY event_id")]
            payload=json.loads(db.execute(
                "SELECT result_json FROM runtime_supervisor_runs WHERE request_id='tick-agent-events'").fetchone()[0])
        self.assertEqual(events,["runtime.supervisor.tick_started",
            "runtime.supervisor.agent_started","runtime.supervisor.agent_finished",
            "runtime.supervisor.agent_started","runtime.supervisor.agent_finished",
            "runtime.supervisor.tick_completed"])
        self.assertIsNone(payload["agent_in_flight"])
        self.assertEqual(payload["agents_considered"],2)

    def test_process_interruption_records_agent_in_flight_for_owner_review(self):
        import sqlite3,json
        self.runtime.crash_on="token-agent-b"
        with self.assertRaises(KeyboardInterrupt):
            self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-crash-inflight",max_agents=3)
        with sqlite3.connect(self.database) as db:
            payload=json.loads(db.execute(
                "SELECT result_json FROM runtime_supervisor_runs WHERE request_id='tick-crash-inflight'").fetchone()[0])
        self.assertEqual(payload["agent_in_flight"],"agent-b")
        self.assertEqual(len(payload["results"]),1)
        self.assertEqual(self.runtime.calls,["token-agent-a","token-agent-b"])

    def test_cancellation_stops_remaining_agents_and_closes_tick_audited(self):
        import threading,sqlite3
        cancellation=threading.Event()
        class CancellingRuntime:
            supports_cancellation_event=True
            def __init__(self): self.calls=[]
            def execute_one(self,*,session_token,cancellation_event):
                self.calls.append(session_token)
                cancellation_event.set()
                return None
        runtime=CancellingRuntime()
        self.supervisor.runtime=runtime
        result=self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-cancel",max_agents=3,
            cancellation_event=cancellation)
        self.assertEqual(result["status"],"CANCELLED")
        self.assertEqual(runtime.calls,["token-agent-a"])
        with sqlite3.connect(self.database) as db:
            event=db.execute("SELECT event_type FROM ledger_events WHERE aggregate_id='tick-cancel' ORDER BY event_id DESC LIMIT 1").fetchone()[0]
        self.assertEqual(event,"runtime.supervisor.tick_cancelled")

    def test_agent_progress_audit_failure_rolls_back_progress(self):
        import sqlite3,json
        original=self._fail_atomic_event("runtime.supervisor.agent_finished")
        with self.assertRaises(OSError):
            self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-agent-audit",max_agents=1)
        with sqlite3.connect(self.database) as db:
            payload=json.loads(db.execute(
                "SELECT result_json FROM runtime_supervisor_runs WHERE request_id='tick-agent-audit'").fetchone()[0])
            events=[row[0] for row in db.execute(
                "SELECT event_type FROM ledger_events WHERE aggregate_id='tick-agent-audit' ORDER BY event_id")]
        self.assertEqual(payload["agent_in_flight"],"agent-a")
        self.assertEqual(payload["results"],[])
        self.assertEqual(events,["runtime.supervisor.tick_started","runtime.supervisor.agent_started"])
        self.ledger.append_in_transaction=original

    def test_owner_reconciliation_records_uncertain_inflight_agent(self):
        import sqlite3,json
        self.runtime.crash_on="token-agent-b"
        with self.assertRaises(KeyboardInterrupt):
            self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-reconcile-uncertain",max_agents=3)
        with self.assertRaisesRegex(ValueError,"HOLD_FOR_MANUAL_REVIEW"):
            self.supervisor.resolve_interrupted(owner_session=self.owner_token,
                request_id="tick-reconcile-uncertain",decision="CLOSE_WITHOUT_REPLAY",
                evidence_refs=["review:crash-window-reviewed"])
        result=self.supervisor.resolve_interrupted(owner_session=self.owner_token,
            request_id="tick-reconcile-uncertain",decision="CLOSE_WITHOUT_REPLAY",
            evidence_refs=["review:crash-window-reviewed"],
            uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        self.assertEqual(result["agent_in_flight"],"agent-b")
        self.assertEqual(result["completed_agents"],1)
        with sqlite3.connect(self.database) as db:
            event=json.loads(db.execute(
                "SELECT payload_json FROM ledger_events WHERE event_type='runtime.supervisor.tick_reconciled' "
                "AND aggregate_id='tick-reconcile-uncertain'").fetchone()[0])
        self.assertTrue(event["uncertain_side_effects_review_required"])
        self.assertFalse(event["automatic_replay"])


    def test_uncertain_reconciliation_is_idempotent_and_immutable(self):
        import sqlite3
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO runtime_supervisor_runs VALUES (?,?,?,?,?)",
                ("tick-reconcile-idempotent","RUNNING",
                 json.dumps({"request_id":"tick-reconcile-idempotent","results":[],
                             "agent_in_flight":"agent-b"}),"2026-11-24T00:00:00Z",None))
        kwargs=dict(owner_session=self.owner_token,request_id="tick-reconcile-idempotent",
            decision="CLOSE_WITHOUT_REPLAY",evidence_refs=["review:manual-1"],
            uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        first=self.supervisor.resolve_interrupted(**kwargs)
        second=self.supervisor.resolve_interrupted(**kwargs)
        self.assertFalse(first["idempotent_replay"])
        self.assertTrue(second["idempotent_replay"])
        self.assertTrue(second["uncertain_side_effects_review_required"])
        self.assertEqual(second["uncertain_side_effects_disposition"],"HOLD_FOR_MANUAL_REVIEW")
        with self.assertRaisesRegex(ValueError,"immutable"):
            self.supervisor.resolve_interrupted(**{**kwargs,"evidence_refs":["review:changed"]})
        with sqlite3.connect(self.database) as db:
            count=db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='runtime.supervisor.tick_reconciled' AND aggregate_id='tick-reconcile-idempotent'").fetchone()[0]
        self.assertEqual(count,1)

    def test_uncertain_reconciliation_rejects_false_disposition_and_duplicate_evidence(self):
        import sqlite3
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO runtime_supervisor_runs VALUES (?,?,?,?,?)",
                ("tick-reconcile-invalid","RUNNING",
                 json.dumps({"request_id":"tick-reconcile-invalid","results":[],
                             "agent_in_flight":"agent-c"}),"2026-11-24T00:00:00Z",None))
        with self.assertRaisesRegex(ValueError,"only remain held"):
            self.supervisor.resolve_interrupted(owner_session=self.owner_token,
                request_id="tick-reconcile-invalid",decision="CLOSE_WITHOUT_REPLAY",
                evidence_refs=["review:1"],uncertain_side_effects_disposition="CONFIRMED_NOT_EXECUTED")
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            self.supervisor.resolve_interrupted(owner_session=self.owner_token,
                request_id="tick-reconcile-invalid",decision="CLOSE_WITHOUT_REPLAY",
                evidence_refs=["review:1","review:1"],
                uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        with sqlite3.connect(self.database) as db:
            status=db.execute("SELECT status FROM runtime_supervisor_runs WHERE request_id='tick-reconcile-invalid'").fetchone()[0]
        self.assertEqual(status,"RUNNING")

    def test_invalid_non_owner_session_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.supervisor.run_once(owner_session="agent-session-not-owner",
                request_id="tick-denied",max_agents=1)
        self.assertEqual(self.runtime.calls,[])

    def test_agent_batch_and_request_limits_are_enforced(self):
        with self.assertRaises(ValueError):
            self.supervisor.run_once(owner_session=self.owner_token,request_id="tick-too-many",max_agents=9)
        with self.assertRaises(ValueError):
            self.supervisor.run_once(owner_session=self.owner_token,request_id="bad id with spaces",max_agents=1)
        self.assertEqual(self.runtime.calls,[])


    def test_host_shutdown_event_cancels_remaining_agents_in_supervisor_tick(self):
        shutdown=threading.Event()
        calls=[]
        class ShutdownRuntime:
            def execute_one(self,*,session_token):
                calls.append(session_token)
                shutdown.set()
                return None
        supervisor=RuntimeSupervisor(database=self.database,ledger=self.ledger,
            runtime=ShutdownRuntime(),session_issuer=lambda agent:"token-"+agent,
            agent_ids=["agent-a","agent-b"],owner_id="owner",owner_sessions=self.owner_sessions,shutdown_event=shutdown)
        result=supervisor.run_once(owner_session=self.owner_token,request_id="host-shutdown",max_agents=2)
        self.assertEqual(result["status"],"CANCELLED")
        self.assertEqual(result["agents_considered"],1)
        self.assertEqual(calls,["token-agent-a"])
        self.assertEqual(result["tasks_claimed"],0)

    def test_preexisting_host_shutdown_rejects_tick_before_any_persistence(self):
        shutdown=threading.Event()
        shutdown.set()
        supervisor=RuntimeSupervisor(database=self.database,ledger=self.ledger,
            runtime=self.runtime,session_issuer=lambda agent:"token-"+agent,
            agent_ids=["agent-a","agent-b"],owner_id="owner",owner_sessions=self.owner_sessions,shutdown_event=shutdown)
        with self.assertRaisesRegex(RuntimeError,"shutdown_requested_before_tick_start"):
            supervisor.run_once(owner_session=self.owner_token,request_id="shutdown-before-start",max_agents=2)
        with __import__("sqlite3").connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM runtime_supervisor_runs").fetchone()[0],0)
        self.assertEqual(self.runtime.calls,[])

    def test_shutdown_signal_waiting_on_admission_lock_prevents_tick_persistence(self):
        import sqlite3
        shutdown=threading.Event()
        admission_lock=threading.RLock()
        supervisor=RuntimeSupervisor(database=self.database,ledger=self.ledger,
            runtime=self.runtime,session_issuer=lambda agent:"token-"+agent,
            agent_ids=["agent-a","agent-b"],owner_id="owner",owner_sessions=self.owner_sessions,
            shutdown_event=shutdown,shutdown_lock=admission_lock)
        entered=threading.Event()
        errors=[]
        def invoke():
            entered.set()
            try:
                supervisor.run_once(owner_session=self.owner_token,
                    request_id="shutdown-admission-race",max_agents=2)
            except Exception as exc:
                errors.append(exc)
        admission_lock.acquire()
        worker=threading.Thread(target=invoke)
        worker.start()
        self.assertTrue(entered.wait(1))
        # Simulate SIGINT/SIGTERM: the handler sets the Event without waiting on this lock.
        shutdown.set()
        admission_lock.release()
        worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(len(errors),1)
        self.assertIsInstance(errors[0],RuntimeError)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM runtime_supervisor_runs WHERE request_id='shutdown-admission-race'"
            ).fetchone()[0],0)
        self.assertEqual(self.runtime.calls,[])

    def test_lifecycle_guard_blocks_direct_supervisor_execution(self):
        class Lifecycle:
            state="PREPARED_NOT_STARTED"
            def begin_tick(self):
                raise RuntimeError("Runtime lifecycle is not accepting task ticks")
            def end_tick(self):
                raise AssertionError("end_tick must not run when admission fails")
        supervisor=RuntimeSupervisor(database=self.database,ledger=self.ledger,
            runtime=self.runtime,session_issuer=lambda agent:"token-"+agent,
            agent_ids=["agent-a"],owner_id="owner",owner_sessions=self.owner_sessions,lifecycle=Lifecycle())
        with self.assertRaisesRegex(RuntimeError,"not accepting"):
            supervisor.run_once(owner_session=self.owner_token,request_id="tick-before-ready",max_agents=1)
        self.assertEqual(self.runtime.calls,[])

    def test_shutdown_waits_for_inflight_supervisor_tick_and_keeps_lease_until_drain(self):
        import threading
        entered=threading.Event()
        release=threading.Event()
        class BlockingRuntime:
            def execute_one(self,*,session_token):
                entered.set()
                release.wait(2)
                return None
        lifecycle=__import__("wi.runtime_host",fromlist=["RuntimeHostLifecycle"]).RuntimeHostLifecycle(
            database=self.database,ledger=self.ledger)
        lifecycle.start()
        supervisor=RuntimeSupervisor(database=self.database,ledger=self.ledger,
            runtime=BlockingRuntime(),session_issuer=lambda agent:"token-"+agent,
            agent_ids=["agent-a"],owner_id="owner",owner_sessions=self.owner_sessions,shutdown_event=lifecycle.shutdown_event,
            shutdown_lock=lifecycle.shutdown_lock,lifecycle=lifecycle)
        errors=[]
        worker=threading.Thread(target=lambda: supervisor.run_once(
            owner_session=self.owner_token,request_id="tick-drain-test",max_agents=1))
        worker.start()
        self.assertTrue(entered.wait(1))
        first=lifecycle.shutdown(timeout_seconds=0)
        self.assertEqual(first["state"],"STOPPING")
        self.assertEqual(first["active_ticks"],1)
        release.set()
        worker.join(2)
        self.assertFalse(worker.is_alive())
        second=lifecycle.shutdown(timeout_seconds=1)
        self.assertEqual(second["state"],"STOPPED")
        self.assertEqual(second["active_ticks"],0)

    def test_non_owner_is_rejected_before_lifecycle_tick_admission(self):
        class Lifecycle:
            def __init__(self): self.admissions=0
            def begin_tick(self): self.admissions+=1
            def end_tick(self): pass
        lifecycle=Lifecycle()
        supervisor=RuntimeSupervisor(database=self.database,ledger=self.ledger,
            runtime=self.runtime,session_issuer=lambda agent:"token-"+agent,
            agent_ids=["agent-a"],owner_id="owner",owner_sessions=self.owner_sessions,lifecycle=lifecycle)
        with self.assertRaises(PermissionError):
            supervisor.run_once(owner_principal={"actor_id":"agent-a","role":"AGENT"},
                request_id="tick-denied-before-admission",max_agents=1)
        self.assertEqual(lifecycle.admissions,0)
        self.assertEqual(self.runtime.calls,[])


    def test_authenticated_interrupted_tick_reconciliation_binds_owner_to_write_transaction(self):
        import sqlite3
        from wi.owner_auth import OwnerAuthenticationError,OwnerSessionAuthority
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO runtime_supervisor_runs VALUES (?,?,?,?,?)",
                ("tick-authenticated","RUNNING",None,"2026-11-24T00:00:00Z",None))
        auth=self.owner_sessions
        token=self.owner_token
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        result=self.supervisor.resolve_interrupted(owner_session=token,
            owner_session=token,request_id="tick-authenticated",
            decision="CLOSE_WITHOUT_REPLAY",evidence_refs=["owner:evidence:tick"],
            uncertain_side_effects_disposition=None)
        self.assertEqual(result["status"],"RECONCILED_NO_REPLAY")
        self.assertEqual(observed,[True])
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO runtime_supervisor_runs VALUES (?,?,?,?,?)",
                ("tick-revoked","RUNNING",None,"2026-11-24T00:00:00Z",None))
        revoked=auth.issue()
        auth.revoke(revoked)
        with self.assertRaises(OwnerAuthenticationError):
            self.supervisor.resolve_interrupted(owner_session=token,
                owner_session=revoked,request_id="tick-revoked",
                decision="CLOSE_WITHOUT_REPLAY",evidence_refs=["owner:evidence:revoked"])
        with sqlite3.connect(self.database) as db:
            status=db.execute("SELECT status FROM runtime_supervisor_runs WHERE request_id='tick-revoked'").fetchone()[0]
        self.assertEqual(status,"RUNNING")


if __name__=="__main__":
    unittest.main()