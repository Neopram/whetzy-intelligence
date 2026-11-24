"""Regression tests for explicit, idempotent bounded supervisor ticks."""
from __future__ import annotations
import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.runtime_supervisor import RuntimeSupervisor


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
        self.runtime=FakeRuntime()
        self.supervisor=RuntimeSupervisor(database=self.database,ledger=self.ledger,
            runtime=self.runtime,session_issuer=lambda agent:"token-"+agent,
            agent_ids=["agent-a","agent-b","agent-c"],owner_id="owner")
        self.owner={"actor_id":"owner","role":"OWNER"}
    def tearDown(self):
        self.temp.cleanup()

    def test_one_tick_is_bounded_to_selected_agents_and_persists_summary(self):
        result=self.supervisor.run_once(owner_principal=self.owner,request_id="tick-001",max_agents=2)
        self.assertEqual(result["status"],"COMPLETED")
        self.assertEqual(result["agents_considered"],2)
        self.assertEqual(result["tasks_claimed"],1)
        self.assertEqual(result["awaiting_review"],1)
        self.assertEqual(result["idle_agents"],1)
        self.assertEqual(len(self.runtime.calls),2)
        self.assertFalse(result["continuous_supervision"])
        self.assertEqual(self.supervisor.recent_runs()[0]["status"],"COMPLETED")

    def test_same_request_id_returns_persisted_result_without_reexecution(self):
        first=self.supervisor.run_once(owner_principal=self.owner,request_id="tick-idempotent",max_agents=2)
        second=self.supervisor.run_once(owner_principal=self.owner,request_id="tick-idempotent",max_agents=2)
        self.assertEqual(first,second)
        self.assertEqual(len(self.runtime.calls),2)

    def test_interrupted_running_tick_is_not_replayed(self):
        import sqlite3
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO runtime_supervisor_runs VALUES (?,?,?,?,?)",
                ("tick-interrupted","RUNNING",None,"2026-11-24T00:00:00Z",None))
        result=self.supervisor.run_once(owner_principal=self.owner,request_id="tick-interrupted",max_agents=2)
        self.assertEqual(result["status"],"IN_PROGRESS_OR_INTERRUPTED")
        self.assertFalse(result["automatic_replay"])
        self.assertEqual(self.runtime.calls,[])

    def test_partial_progress_survives_process_interruption_without_replay(self):
        self.runtime.crash_on="token-agent-b"
        with self.assertRaises(KeyboardInterrupt):
            self.supervisor.run_once(owner_principal=self.owner,request_id="tick-partial",max_agents=3)
        self.runtime.crash_on=None
        result=self.supervisor.run_once(owner_principal=self.owner,request_id="tick-partial",max_agents=3)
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
        result=self.supervisor.resolve_interrupted(owner_principal=self.owner,
            request_id="tick-reconcile",decision="CLOSE_WITHOUT_REPLAY",
            evidence_refs=["artifact:sha256:"+("b"*64)])
        self.assertEqual(result["status"],"RECONCILED_NO_REPLAY")
        self.assertFalse(result["automatic_replay"])
        self.assertEqual(self.runtime.calls,[])
        with self.assertRaises(ValueError):
            self.supervisor.resolve_interrupted(owner_principal=self.owner,
                request_id="tick-reconcile",decision="REQUEUE",evidence_refs=["evidence"])

    def test_non_owner_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.supervisor.run_once(owner_principal={"actor_id":"agent-a","role":"AGENT"},
                request_id="tick-denied",max_agents=1)
        self.assertEqual(self.runtime.calls,[])

    def test_agent_batch_and_request_limits_are_enforced(self):
        with self.assertRaises(ValueError):
            self.supervisor.run_once(owner_principal=self.owner,request_id="tick-too-many",max_agents=9)
        with self.assertRaises(ValueError):
            self.supervisor.run_once(owner_principal=self.owner,request_id="bad id with spaces",max_agents=1)
        self.assertEqual(self.runtime.calls,[])

if __name__=="__main__":
    unittest.main()
