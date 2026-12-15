"""Tests for authenticated task execution and independent review."""
import hashlib,json,sqlite3,tempfile,time,unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from wi.ledger import EventLedger
from wi.missions import MissionStore
from wi.scheduler import TaskScheduler
from wi.policy import PolicyEngine
from wi.model_gateway import ModelGateway
from wi.runtime import AgentPrincipal,AgentRuntime,ArtifactStore,SessionAuthority,ToolDefinition,RuntimeDenied,RuntimeQualificationChanged,RuntimeContextChanged
from wi.training import KnowledgeRegistry
from wi.context_registry import ContextRegistry
from wi.agent_operating_system import verify_context_manifest

class FakeModel:
    daily_request_limit=5
    allowed_data_classes=("PUBLIC",)
    def generate(self,**kwargs): return {"text":"Evidence-backed draft","citations":["source:1"]}
class FakeTool:
    def __init__(self): self.calls=0
    def execute(self,*,input):
        self.calls+=1
        return {"ok":True,"input":input}

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.db=self.root/"wi.db"
        self.ledger=EventLedger(self.db); self.missions=MissionStore(self.db,self.ledger,owner_id="owner")
        self.knowledge_registry=KnowledgeRegistry(self.db,self.ledger)
        self.missions.create(mission_id="m1",title="Research",department="research",acceptance=["review"],created_by="owner",owner_approval_required=False)
        self.missions.transition("m1","PLANNED",actor_id="owner"); self.missions.transition("m1","QUEUED",actor_id="owner")
        self.scheduler=TaskScheduler(self.db,self.ledger,self.missions,owner_id="owner")
        self.scheduler.enqueue(task_id="t1",mission_id="m1",title="Compare sources",department="research",
            assigned_agent_id="researcher",required_skill="research",payload={"objective":"Compare public sources","task_category":"research","data_class":"PUBLIC","compartment":"RESEARCH","risk_level":"R1","required_capabilities":["reasoning"]},actor_id="owner",actor_version="owner")
        self.catalog=self.root/"models.json"
        observed_at = datetime.now(timezone.utc).isoformat()
        evidence_hash = "a" * 64
        self.catalog.write_text(json.dumps({"schema_version":"1.0.0","selection_policy":{"require_terms_verified":True,"no_paid_fallback":True},
            "models":[{"provider":"fake","model_id":"test-model","enabled":True,"available":True,"price_per_million_tokens_eur":0,
            "free_quota_remaining":10,"free_daily_limit":100,"free_requests_per_minute":20,
            "terms_verified":True,"terms_verified_at":observed_at,"terms_evidence_ref":"https://synthetic.example/terms","terms_evidence_sha256":evidence_hash,
            "quota_observed_at":observed_at,"quota_evidence_ref":"https://synthetic.example/quota","quota_evidence_sha256":evidence_hash,
            "observed_at":observed_at,"benchmark_observed_at":observed_at,
            "benchmark_evidence_ref":"https://synthetic.example/benchmark","benchmark_evidence_sha256":evidence_hash,
            "context_window":8192,"allowed_data_classes":["PUBLIC"],
            "capabilities":["reasoning"],"benchmark_version":"test:1","benchmarks":{"research":{"quality":.9,"reliability":.9,"latency_score":.9},"general":{"quality":.9,"reliability":.9,"latency_score":.9}}}]}))
        self.sessions=SessionAuthority(b"x"*32,[AgentPrincipal("researcher","test:1",("research",),("research",),True,"C2",("RESEARCH",)),
            AgentPrincipal("auditor","audit:1",("research",),("audit","independent-review"),True,"C2",("RESEARCH",))],database=self.db)
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS skill_assessments(
                assessment_id TEXT PRIMARY KEY, learner_id TEXT NOT NULL, skill_id TEXT NOT NULL,
                evaluator_id TEXT NOT NULL, rubric_version TEXT NOT NULL, score REAL NOT NULL,
                sample_size INTEGER NOT NULL, evidence_ref TEXT NOT NULL, runtime_version TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            for skill in ("audit","independent-review"):
                db.execute("INSERT INTO skill_assessments VALUES(?,?,?,?,?,?,?,?,?,datetime('now'))",
                    ("reviewer-"+skill,"auditor",skill,"owner","rubric:v1",0.95,5,
                     "evidence:"+skill,"audit:1"))
        self.knowledge_registry.record_assessment(assessment_id="researcher-research-runtime-test",
            learner_id="researcher",skill_id="research",evaluator_id="auditor",
            rubric_version="runtime-test-rubric:v1",score=0.93,sample_size=5,
            evidence_ref="artifact:researcher-research-evidence",runtime_version="test:1",
            actor_id="auditor")
        from wi.owner_auth import OwnerSessionAuthority
        self.owner_sessions=OwnerSessionAuthority(b"runtime-test-owner-secret-32bytes",self.db,
            owner_id="owner",ttl_seconds=300)
        self.owner_token=self.owner_sessions.issue()
        self.policy=PolicyEngine(self.db,owner_id="owner",owner_sessions=self.owner_sessions,ledger=self.ledger)
        import time
        from wi.resource_budgets import ResourceBudgetLedger
        self.budgets=ResourceBudgetLedger(self.db,self.ledger,owner_id="owner")
        period=time.strftime("%Y-%m-%d",time.gmtime())
        for dimension,scope_id in {"provider":"fake","task":"t1","agent":"researcher",
            "department":"research","tool":"echo","compute":"fake"}.items():
            self.budgets.set_limit(owner_id="owner",dimension=dimension,scope_id=scope_id,
                period=period,max_units=100000)
        self.runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,scheduler=self.scheduler,
            policy=self.policy,gateway=ModelGateway(self.catalog),sessions=self.sessions,model_adapters={"fake":FakeModel()},
            artifacts=ArtifactStore(self.root/"artifacts"),knowledge_registry=self.knowledge_registry,tools={"echo":ToolDefinition("local:echo","execute","R0","RESEARCH",FakeTool())},
            resource_budgets=self.budgets)
        self.worker=self.sessions.issue("researcher"); self.auditor=self.sessions.issue("auditor")
    def tearDown(self): self.tmp.cleanup()
    def _runtime_with_context(self,context_ref):
        class TestCipher:
            def encrypt(self,value): return bytes(item ^ 0x35 for item in value)
            def decrypt(self,value): return bytes(item ^ 0x35 for item in value)
        registry=ContextRegistry(self.db,self.ledger,owner_id="owner",encryption_provider=TestCipher())
        registry.publish_authenticated(owner_sessions=self.owner_sessions,
            owner_session=self.owner_token,context_ref=context_ref,department="research",
            compartment="RESEARCH",data_class="PUBLIC",allowed_agents=["researcher"],
            source_ref="source:runtime-context",
            source_hash=hashlib.sha256(b"runtime-context-source").hexdigest(),
            provenance={"origin":"synthetic-runtime-test","rights":"test-fixture"},
            content="Public context evidence for runtime manifest integration.")
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT payload_json FROM task_queue WHERE task_id='t1'").fetchone()
            payload=json.loads(row[0])
            payload["context_refs"]=[context_ref]
            payload["context_token_budget"]=256
            db.execute("UPDATE task_queue SET payload_json=? WHERE task_id='t1'",
                (json.dumps(payload,sort_keys=True,separators=(",",":")),))
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=ModelGateway(self.catalog),
            sessions=self.sessions,model_adapters={"fake":FakeModel()},
            artifacts=ArtifactStore(self.root/("context-artifacts-"+context_ref.replace(":","-"))),
            resource_budgets=self.budgets,context_registry=registry,
            knowledge_registry=self.knowledge_registry,department_compartments={"research":"RESEARCH"})
        return registry,runtime

    def _install_contract_bound_mission_plan(self, allowed_tools):
        from wi.ledger import canonical_json
        contract = {
            "schema_version": "1.0.0",
            "mission_id": "m1",
            "status": "READY_FOR_OWNER_REVIEW",
            "owner_approval_required": True,
            "dispatch_permitted": False,
            "authorization_effect": "NONE",
            "founder_request": {"source_verified": True},
            "allowed_tools": list(allowed_tools),
        }
        contract["contract_digest"] = hashlib.sha256(
            canonical_json(contract).encode("utf-8")).hexdigest()
        document = {"schema_version": "1.0.0", "mission_id": "m1",
                    "contract_snapshot": contract}
        plan_json = canonical_json(document)
        plan_digest = hashlib.sha256(plan_json.encode("utf-8")).hexdigest()
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE mission_plans(
                mission_id TEXT PRIMARY KEY,plan_json TEXT NOT NULL,plan_digest TEXT NOT NULL,
                status TEXT NOT NULL)""")
            db.execute("INSERT INTO mission_plans VALUES(?,?,?,'DISPATCHED')",
                ("m1", plan_json, plan_digest))

    def test_session_revoked_during_policy_authorization_never_reaches_tool_adapter(self):
        from types import SimpleNamespace
        adapter = self.runtime.tools["echo"].adapter
        def revoke_during_policy(_action):
            self.sessions.revoke_session(self.worker)
            return SimpleNamespace(allowed=True, reason="test policy allows")
        with patch.object(self.policy, "authorize", side_effect=revoke_during_policy):
            with self.assertRaises(RuntimeDenied):
                self.runtime.execute_tool(session_token=self.worker, mission_id="m1",
                    tool_name="echo", input={"x": 1}, idempotency_key="dispatch-revoke-before")
        self.assertEqual(adapter.calls, 0)
        with sqlite3.connect(self.db) as db:
            status = db.execute("SELECT status FROM runtime_action_requests WHERE idempotency_key=?",
                ("dispatch-revoke-before",)).fetchone()[0]
            authorized = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='runtime.tool.action.dispatch_authorized'
                  AND aggregate_id LIKE '%dispatch-revoke-before'""").fetchone()[0]
        self.assertEqual(status, "FAILED")
        self.assertEqual(authorized, 0)

    def test_mission_contract_is_revalidated_inside_dispatch_transaction(self):
        from types import SimpleNamespace
        self._install_contract_bound_mission_plan(["echo"])
        adapter = self.runtime.tools["echo"].adapter

        def tamper_plan_after_initial_check(_action):
            with sqlite3.connect(self.db) as db:
                row = db.execute(
                    "SELECT plan_json FROM mission_plans WHERE mission_id='m1'").fetchone()
                document = json.loads(row[0])
                document["contract_snapshot"]["allowed_tools"] = []
                db.execute("UPDATE mission_plans SET plan_json=? WHERE mission_id='m1'",
                    (json.dumps(document, sort_keys=True, separators=(",", ":")),))
            return SimpleNamespace(allowed=True, reason="test policy allows")

        with patch.object(self.policy, "authorize", side_effect=tamper_plan_after_initial_check):
            with self.assertRaises(RuntimeDenied):
                self.runtime.execute_tool(session_token=self.worker, mission_id="m1",
                    tool_name="echo", input={"x": 1}, idempotency_key="dispatch-plan-tamper")
        self.assertEqual(adapter.calls, 0)
        with sqlite3.connect(self.db) as db:
            status = db.execute("SELECT status FROM runtime_action_requests WHERE idempotency_key=?",
                ("dispatch-plan-tamper",)).fetchone()[0]
            authorized = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='runtime.tool.action.dispatch_authorized'
                  AND aggregate_id LIKE '%dispatch-plan-tamper'""").fetchone()[0]
        self.assertEqual(status, "FAILED")
        self.assertEqual(authorized, 0)

    def test_tool_dispatch_authorization_is_committed_before_adapter_invocation(self):
        sessions = self.sessions
        token = self.worker
        database = self.db
        class RevokingTool:
            def __init__(self):
                self.calls = 0
            def execute(inner_self, *, input):
                inner_self.calls += 1
                with sqlite3.connect(database) as db:
                    event = db.execute("""SELECT COUNT(*) FROM ledger_events
                        WHERE event_type='runtime.tool.action.dispatch_authorized'
                          AND aggregate_id LIKE '%dispatch-revoke-during-adapter'""").fetchone()[0]
                if event != 1:
                    raise AssertionError("Dispatch authorization must commit before adapter invocation")
                sessions.revoke_session(token)
                return {"ok": True, "input": input}
        self.policy.grant_authenticated(grant_id="g-dispatch-revoke-during-adapter",
            agent_id="researcher",mission_id="m1",compartment="RESEARCH",
            resource="local:echo",operation="execute",risk="R0",max_calls=3,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        adapter = RevokingTool()
        self.runtime.tools["echo"] = ToolDefinition("local:echo","execute","R0","RESEARCH",adapter)
        with self.assertRaises(RuntimeDenied):
            self.runtime.execute_tool(session_token=token, mission_id="m1",
                tool_name="echo", input={"x": 1}, idempotency_key="dispatch-revoke-during-adapter")
        self.assertEqual(adapter.calls, 1)
        with sqlite3.connect(self.db) as db:
            status = db.execute("SELECT status FROM runtime_action_requests WHERE idempotency_key=?",
                ("dispatch-revoke-during-adapter",)).fetchone()[0]
            authorized = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='runtime.tool.action.dispatch_authorized'
                  AND aggregate_id LIKE '%dispatch-revoke-during-adapter'""").fetchone()[0]
        self.assertEqual(status, "UNCERTAIN")
        self.assertEqual(authorized, 1)

    def test_contract_bound_mission_denies_tools_outside_allowlist_before_adapter(self):
        tool = self.runtime.tools["echo"].adapter
        self._install_contract_bound_mission_plan([])
        with self.assertRaisesRegex(RuntimeDenied, "does not permit this tool"):
            self.runtime.execute_tool(session_token=self.worker, mission_id="m1",
                tool_name="echo", input={"x": 1}, idempotency_key="contract-tool-deny-01")
        self.assertEqual(tool.calls, 0)
        with sqlite3.connect(self.db) as db:
            actions = db.execute("SELECT COUNT(*) FROM runtime_action_requests").fetchone()[0]
        self.assertEqual(actions, 0)

    def test_contract_bound_mission_allows_only_a_digest_validated_tool(self):
        self._install_contract_bound_mission_plan(["echo"])
        self.runtime._assert_mission_tool_allowed(mission_id="m1", tool_name="echo")
        with self.assertRaisesRegex(RuntimeDenied, "does not permit this tool"):
            self.runtime._assert_mission_tool_allowed(mission_id="m1", tool_name="another-tool")

    def test_contract_bound_mission_rejects_tampered_tool_allowlist(self):
        self._install_contract_bound_mission_plan(["echo"])
        with sqlite3.connect(self.db) as db:
            row = db.execute("SELECT plan_json FROM mission_plans WHERE mission_id='m1'").fetchone()
            document = json.loads(row[0])
            document["contract_snapshot"]["allowed_tools"] = []
            db.execute("UPDATE mission_plans SET plan_json=? WHERE mission_id='m1'",
                (json.dumps(document),))
        with self.assertRaisesRegex(RuntimeDenied, "integrity checks"):
            self.runtime._assert_mission_tool_allowed(mission_id="m1", tool_name="echo")

    def test_session_authority_rejects_incompatible_legacy_schema(self):
        database = self.root / "legacy-runtime-session.sqlite3"
        with sqlite3.connect(database) as db:
            db.execute("CREATE TABLE runtime_sessions(nonce TEXT PRIMARY KEY)")
        with self.assertRaisesRegex(RuntimeError, "missing required columns"):
            SessionAuthority(b"z" * 32, [], database=database)
        with sqlite3.connect(database) as db:
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertNotIn("runtime_agent_revocations", tables)
        self.assertNotIn("runtime_signing_key_state", tables)

    def test_provider_timeout_after_owner_cancels_task_preserves_outcome_audit(self):
        class CancelThenTimeoutModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self, scheduler, owner_sessions, owner_token):
                self.scheduler=scheduler
                self.owner_sessions=owner_sessions
                self.owner_token=owner_token
                self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                self.scheduler.cancel(task_id="t1",owner_id="owner",
                    owner_sessions=self.owner_sessions,owner_session=self.owner_token,
                    reason_code="owner_cancelled_during_provider_call")
                raise TimeoutError("provider timed out after concurrent owner cancellation")
        model=CancelThenTimeoutModel(self.scheduler,self.owner_sessions,self.owner_token)
        self.runtime.adapters["fake"]=model
        with self.assertRaises(TimeoutError):
            self.runtime.execute_one(session_token=self.worker)
        self.assertEqual(model.calls,1)
        self.assertEqual(self.scheduler.get("t1")["status"],"CANCELLED")
        failures=[event for event in self.ledger.list_events(aggregate_id="t1")
            if event.event_type=="runtime.execution.failed"]
        self.assertEqual(len(failures),1)
        payload=failures[0].payload
        self.assertEqual(payload["error_code"],"provider_outcome_unknown")
        self.assertIs(payload["provider_invoked"],True)
        self.assertIs(payload["provider_response_received"],False)
        self.assertEqual(payload["provider_outcome"],"UNKNOWN")
        self.assertEqual(payload["provider"],"fake")
        self.assertEqual(payload["model_id"],"test-model")
        self.assertEqual(payload["attempt_count"],1)
        compute_request_id="compute:"+hashlib.sha256(b"researcher:t1:1").hexdigest()
        with sqlite3.connect(self.db) as db:
            provider_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_budget_reservations WHERE request_id=?",
                ("runtime:t1:1:fake",)).fetchone()
            compute_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_dimension_reservations WHERE request_id=?",
                (compute_request_id,)).fetchone()
        self.assertEqual(provider_budget,("SETTLED",1))
        self.assertEqual(compute_budget,("SETTLED",1))
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_provider_timeout_after_invocation_requires_owner_reconciliation(self):
        class TimeoutModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                raise TimeoutError("provider timed out after adapter invocation")
        model=TimeoutModel()
        self.runtime.adapters["fake"]=model
        with self.assertRaises(TimeoutError):
            self.runtime.execute_one(session_token=self.worker)
        task=self.scheduler.get("t1")
        self.assertEqual(model.calls,1)
        self.assertEqual(task["status"],"BLOCKED_RECONCILIATION")
        self.assertEqual(task["last_error"],"provider_outcome_unknown")
        self.assertIsNone(task["next_attempt_at"])
        with sqlite3.connect(self.db) as db:
            provider_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_budget_reservations WHERE request_id=?",
                ("runtime:t1:1:fake",)).fetchone()
            compute_request_id="compute:"+hashlib.sha256(b"researcher:t1:1").hexdigest()
            compute_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_dimension_reservations WHERE request_id=?",
                (compute_request_id,)).fetchone()
        self.assertEqual(provider_budget,("SETTLED",1))
        self.assertEqual(compute_budget,("SETTLED",1))
        self.assertIsNone(self.scheduler.claim_next(agent_id="researcher",runtime_version="test:1",session_token=self.worker))
        events = [event.event_type for event in self.ledger.list_events(aggregate_id="t1")]
        self.assertEqual(events.count("task.failed"), 1)
        self.assertEqual(events.count("runtime.execution.failed"), 1)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_cooperative_cancellation_after_claim_fails_task_before_provider_quota(self):
        import threading
        from types import SimpleNamespace
        cancellation=threading.Event()
        def select(**kwargs):
            cancellation.set()
            return SimpleNamespace(provider="fake",model_id="test-model",benchmark_version="test:1")
        self.runtime.gateway.select=select
        class CountingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs): self.calls+=1; return {"text":"should not run"}
        adapter=CountingModel()
        self.runtime.adapters["fake"]=adapter
        with self.assertRaises(RuntimeError):
            self.runtime.execute_one(session_token=self.worker,cancellation_event=cancellation)
        self.assertEqual(adapter.calls,0)
        self.assertEqual(self.scheduler.get("t1")["status"],"FAILED")
        self.assertEqual(self.scheduler.get("t1")["attempt_count"],1)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM provider_daily_usage").fetchone()[0],0)
    def test_session_revoked_during_model_selection_is_blocked_before_provider(self):
        from types import SimpleNamespace
        class CountingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                return {"text":"must not run"}
        model=CountingModel()
        self.runtime.adapters["fake"]=model
        def select(**kwargs):
            self.sessions.revoke_session(self.worker)
            return SimpleNamespace(provider="fake",model_id="test-model",benchmark_version="test:1")
        self.runtime.gateway.select=select
        with self.assertRaises(RuntimeDenied):
            self.runtime.execute_one(session_token=self.worker)
        self.assertEqual(model.calls,0)
        # Revoked sessions cannot persist lease failure transitions. Let the
        # lease expire and use the system reconciliation reaper instead.
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        self.scheduler.reap_expired()
        self.assertEqual(self.scheduler.get("t1")["status"],"BLOCKED_RECONCILIATION")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM provider_daily_usage").fetchone()[0],0)
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_revocation_during_provider_call_prevents_artifact_publication(self):
        class RevokingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self,sessions,token):
                self.sessions=sessions
                self.token=token
                self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                self.sessions.revoke_session(self.token)
                return {"text":"must not be published","usage":{"prompt_tokens":10,"completion_tokens":5}}
        model=RevokingModel(self.sessions,self.worker)
        self.runtime.adapters["fake"]=model
        with self.assertRaises(RuntimeDenied):
            self.runtime.execute_one(session_token=self.worker)
        self.assertEqual(model.calls,1)
        # A revoked session cannot finalize the queue transition. The existing
        # expiry reaper performs the conservative non-retryable reconciliation.
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        self.scheduler.reap_expired()
        self.assertEqual(self.scheduler.get("t1")["status"],"BLOCKED_RECONCILIATION")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute(
                "SELECT requests FROM provider_daily_usage WHERE provider='fake'").fetchone()[0],1)
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM runtime_runs WHERE task_id='t1'").fetchone()[0],0)
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_skill_invalidated_after_dispatch_blocks_task_before_provider(self):
        class CountingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                return {"text":"must not run"}
        model=CountingModel()
        self.runtime.adapters["fake"]=model
        self.knowledge_registry.ledger.append(actor_id="owner",actor_version="owner",
            domain="ACADEMY",event_type="career.skill.staled",aggregate_id="researcher",
            correlation_id="researcher",payload={"skill_id":"research","reason_ref":"review:revoked-after-dispatch"})
        with self.assertRaises(RuntimeQualificationChanged):
            self.runtime.execute_one(session_token=self.worker)
        task=self.scheduler.get("t1")
        self.assertEqual(task["status"],"BLOCKED_RECONCILIATION")
        self.assertEqual(task["last_error"],"qualification_stale")
        self.assertEqual(model.calls,0)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM provider_daily_usage").fetchone()[0],0)
        event_types=[event.event_type for event in self.ledger.list_events(aggregate_id="t1")]
        self.assertIn("task.failed",event_types)
        self.assertIn("runtime.execution.failed",event_types)
        self.assertNotIn("runtime.skill_evidence.validated",event_types)
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_skill_revalidated_at_final_provider_boundary_after_model_selection(self):
        from types import SimpleNamespace
        class CountingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                return {"text":"must not run"}
        model=CountingModel()
        self.runtime.adapters["fake"]=model
        original_select=self.runtime.gateway.select
        def stale_after_selection(**kwargs):
            choice=original_select(**kwargs)
            self.knowledge_registry.ledger.append(actor_id="owner",actor_version="owner",
                domain="ACADEMY",event_type="career.skill.staled",aggregate_id="researcher",
                correlation_id="researcher",payload={"skill_id":"research",
                    "reason_ref":"review:revoked-at-provider-boundary"})
            return choice
        self.runtime.gateway.select=stale_after_selection
        with self.assertRaises(RuntimeQualificationChanged):
            self.runtime.execute_one(session_token=self.worker)
        self.assertEqual(self.scheduler.get("t1")["status"],"BLOCKED_RECONCILIATION")
        self.assertEqual(model.calls,0)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute(
                "SELECT COALESCE(MAX(requests),0) FROM provider_daily_usage WHERE provider='fake'").fetchone()[0],0)
            released=db.execute("""SELECT COUNT(*) FROM resource_budget_reservations
                WHERE status='RELEASED'""").fetchone()[0]
            self.assertGreaterEqual(released,1)
        event_types=[event.event_type for event in self.ledger.list_events(aggregate_id="t1")]
        self.assertNotIn("runtime.skill_evidence.validated",event_types)
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_runtime_persists_verified_context_manifest_and_run_correlation(self):
        registry,runtime=self._runtime_with_context("ctx:runtime-manifest")
        result=runtime.execute_one(session_token=self.worker)
        self.assertEqual(result["status"],"AWAITING_REVIEW")
        artifact=runtime.artifacts.get(result["artifact_ref"])
        manifest=artifact["context_manifest"]
        self.assertTrue(verify_context_manifest(manifest))
        self.assertEqual(manifest["manifest_hash"],result["context_manifest_hash"])
        self.assertEqual(artifact["context_manifest_hash"],manifest["manifest_hash"])
        reference=manifest["references"][0]
        self.assertEqual(reference["ref"],"ctx:runtime-manifest")
        self.assertEqual(reference["trust_status"],"UNTRUSTED_EVIDENCE")
        self.assertRegex(reference["sha256"],r"^[a-f0-9]{64}$")
        self.assertRegex(reference["source_sha256"],r"^[a-f0-9]{64}$")
        self.assertRegex(reference["acl_policy_hash"],r"^[a-f0-9]{64}$")
        self.assertEqual(manifest["authorization_effect"],"NONE")
        events=[event for event in self.ledger.list_events(aggregate_id="t1")
            if event.event_type=="runtime.result.persisted"]
        self.assertEqual(len(events),1)
        self.assertEqual(events[0].payload["context_manifest_hash"],manifest["manifest_hash"])
        self.assertEqual(events[0].payload["skill_assessment_id"],"researcher-research-runtime-test")
        retrieved=[event for event in self.ledger.list_events(aggregate_id="ctx:runtime-manifest")
            if event.event_type=="context.retrieved"]
        self.assertEqual(len(retrieved),2)
        self.assertEqual(retrieved[-1].payload["acl_policy_hash"],reference["acl_policy_hash"])

    def test_context_acl_revocation_after_prompt_composition_blocks_provider(self):
        registry,runtime=self._runtime_with_context("ctx:runtime-revoked")
        class CountingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                return {"text":"must not run"}
        model=CountingModel()
        runtime.adapters["fake"]=model
        original_reserve=runtime.resource_budgets.reserve
        def reserve_and_revoke_after_context_composition(**kwargs):
            result=original_reserve(**kwargs)
            registry.disable_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,
                context_ref="ctx:runtime-revoked",reason_code="test_revoke")
            return result
        runtime.resource_budgets.reserve=reserve_and_revoke_after_context_composition
        with self.assertRaises(RuntimeContextChanged):
            runtime.execute_one(session_token=self.worker)
        self.assertEqual(model.calls,0)
        self.assertEqual(self.scheduler.get("t1")["status"],"BLOCKED_RECONCILIATION")
        self.assertEqual(self.scheduler.get("t1")["last_error"],"context_changed")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute(
                "SELECT COALESCE(MAX(requests),0) FROM provider_daily_usage WHERE provider='fake'").fetchone()[0],0)
            released=db.execute("""SELECT COUNT(*) FROM resource_budget_reservations
                WHERE status='RELEASED'""").fetchone()[0]
            self.assertGreaterEqual(released,1)
        events=[event for event in self.ledger.list_events(aggregate_id="t1")
            if event.event_type=="runtime.result.persisted"]
        self.assertEqual(events,[])
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_session_revoked_during_context_manifest_is_blocked_before_provider(self):
        registry,runtime=self._runtime_with_context("ctx:runtime-session-revoked")
        class CountingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                return {"text":"must not run"}
        model=CountingModel()
        runtime.adapters["fake"]=model
        original_manifest=runtime._make_context_manifest
        def revoke_after_manifest(**kwargs):
            manifest=original_manifest(**kwargs)
            self.sessions.revoke_session(self.worker)
            return manifest
        runtime._make_context_manifest=revoke_after_manifest
        with self.assertRaises(RuntimeDenied):
            runtime.execute_one(session_token=self.worker)
        self.assertEqual(model.calls,0)
        with sqlite3.connect(self.db) as db:
            requests=db.execute(
                "SELECT COALESCE(MAX(requests),0) FROM provider_daily_usage WHERE provider='fake'"
            ).fetchone()[0]
            released=db.execute(
                "SELECT COUNT(*) FROM resource_budget_reservations WHERE status='RELEASED'"
            ).fetchone()[0]
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        self.assertEqual(requests,0)
        self.assertGreaterEqual(released,1)
        # Revoked sessions cannot finalize the lease; the existing reaper records
        # the conservative non-retryable reconciliation state.
        self.scheduler.reap_expired()
        self.assertEqual(self.scheduler.get("t1")["status"],"BLOCKED_RECONCILIATION")
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_execution_persists_result_until_independent_acceptance(self):
        result=self.runtime.execute_one(session_token=self.worker)
        self.assertEqual(result["status"],"AWAITING_REVIEW")
        self.assertEqual(self.scheduler.get("t1")["status"],"AWAITING_REVIEW")
        artifact=self.runtime.artifacts.get(result["artifact_ref"])
        self.assertEqual(artifact["result"],"Evidence-backed draft")
        self.assertEqual(artifact["skill_qualification"]["assessment_id"],"researcher-research-runtime-test")
        self.assertEqual(artifact["skill_qualification"]["runtime_version"],"test:1")
        evidence_events=[event for event in self.ledger.list_events(aggregate_id="t1")
            if event.event_type=="runtime.skill_evidence.validated"]
        self.assertEqual(len(evidence_events),1)
        self.assertEqual(evidence_events[0].payload["assessment_id"],"researcher-research-runtime-test")
        accepted=self.runtime.review(reviewer_token=self.auditor,task_id="t1",decision="ACCEPT",evidence_refs=["review:1"])
        self.assertEqual(accepted["status"],"COMPLETED")

    def test_review_ledger_failure_rolls_back_task_and_runtime_projection_together(self):
        from unittest.mock import patch
        self.runtime.execute_one(session_token=self.worker)
        with sqlite3.connect(self.db) as db:
            before = db.execute("SELECT status FROM runtime_runs WHERE task_id='t1'").fetchone()[0]
        self.assertEqual(before, "AWAITING_REVIEW")
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=OSError("ledger unavailable")):
            with self.assertRaises(OSError):
                self.runtime.review(reviewer_token=self.auditor,task_id="t1",
                    decision="ACCEPT",evidence_refs=["review:atomicity"])
        self.assertEqual(self.scheduler.get("t1")["status"], "AWAITING_REVIEW")
        with sqlite3.connect(self.db) as db:
            after = db.execute("SELECT status FROM runtime_runs WHERE task_id='t1'").fetchone()[0]
            review_status = db.execute(
                "SELECT review_status FROM task_submissions WHERE task_id='t1' AND attempt_count=1"
            ).fetchone()[0]
        self.assertEqual(after, "AWAITING_REVIEW")
        self.assertEqual(review_status, "PENDING")

    def test_revoked_reviewer_session_cannot_accept_submission(self):
        self.runtime.execute_one(session_token=self.worker)
        self.sessions.revoke_session(self.auditor)
        with self.assertRaises(RuntimeDenied):
            self.runtime.review(reviewer_token=self.auditor,task_id="t1",
                decision="ACCEPT",evidence_refs=["review:revoked"])
        self.assertEqual(self.scheduler.get("t1")["status"], "AWAITING_REVIEW")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(
                db.execute("SELECT status FROM runtime_runs WHERE task_id='t1'").fetchone()[0],
                "AWAITING_REVIEW",
            )

    def test_rejected_submission_can_be_retried_and_reviewed_again(self):
        first=self.runtime.execute_one(session_token=self.worker)
        rejected=self.runtime.review(reviewer_token=self.auditor,task_id="t1",decision="REJECT",evidence_refs=["review:reject"])
        self.assertEqual(rejected["status"],"QUEUED")
        second=self.runtime.execute_one(session_token=self.worker)
        self.assertEqual(second["status"],"AWAITING_REVIEW")
        accepted=self.runtime.review(reviewer_token=self.auditor,task_id="t1",decision="ACCEPT",evidence_refs=["review:accept"])
        self.assertEqual(accepted["status"],"COMPLETED")


    def test_task_clearance_denial_happens_before_model_provider(self):
        class CountingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                return {"text":"must not run","citations":[]}
        low_sessions=SessionAuthority(b"x"*32,[
            AgentPrincipal("researcher","test:1",("research",),("research",),
                True,"C2",("PUBLIC",))
        ],database=self.db)
        low_token=low_sessions.issue("researcher")
        model=CountingModel()
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=self.runtime.gateway,
            sessions=low_sessions,model_adapters={"fake":model},
            artifacts=self.runtime.artifacts,knowledge_registry=self.knowledge_registry,resource_budgets=self.budgets)
        with self.assertRaises(RuntimeDenied):
            runtime.execute_one(session_token=low_token)
        self.assertEqual(model.calls,0)
        self.assertEqual(self.scheduler.get("t1")["status"],"FAILED")
        events=self.ledger.list_events(aggregate_id="t1")
        event_types=[e.event_type for e in events]
        self.assertIn("security.clearance.denied",event_types)
        self.assertIn("task.failed",event_types)
        self.assertIn("runtime.execution.failed",event_types)
        self.assertLess(event_types.index("task.failed"),event_types.index("runtime.execution.failed"))
        self.assertLess(event_types.index("runtime.execution.failed"),event_types.index("security.clearance.denied"))
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_provider_daily_quota_is_persisted_and_fails_closed(self):
        self.runtime.adapters["fake"].daily_request_limit=1
        self.runtime.execute_one(session_token=self.worker)
        self.scheduler.enqueue(task_id="t2",mission_id="m1",title="Second task",department="research",
            assigned_agent_id="researcher",required_skill="research",payload={"objective":"Second public comparison",
            "task_category":"research","data_class":"PUBLIC","compartment":"RESEARCH","risk_level":"R1","required_capabilities":["reasoning"]},
            actor_id="owner",actor_version="owner")
        self.budgets.set_limit(owner_id="owner",dimension="task",scope_id="t2",
            period=time.strftime("%Y-%m-%d",time.gmtime()),max_units=100000)
        with self.assertRaises(Exception):
            self.runtime.execute_one(session_token=self.worker)
        with sqlite3.connect(self.db) as db:
            used=db.execute("SELECT requests FROM provider_daily_usage WHERE provider='fake'").fetchone()[0]
        self.assertEqual(used,1)
    def test_invalid_model_request_is_rejected_before_provider_quota_reservation(self):
        with sqlite3.connect(self.db) as db:
            payload=json.dumps({"prompt":"   ","task_category":"research","data_class":"PUBLIC","compartment":"RESEARCH","risk_level":"R1",
                "required_capabilities":["reasoning"]})
            db.execute("UPDATE task_queue SET payload_json=? WHERE task_id='t1'",(payload,))
        with self.assertRaises(ValueError):
            self.runtime.execute_one(session_token=self.worker)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM provider_daily_usage").fetchone()[0],0)
            db.execute("UPDATE task_queue SET status='FAILED' WHERE task_id='t1'")
        self.scheduler.enqueue(task_id="t2",mission_id="m1",title="Bad token limit",department="research",
            assigned_agent_id="researcher",required_skill="research",payload={"objective":"Valid prompt",
            "task_category":"research","data_class":"PUBLIC","compartment":"RESEARCH","risk_level":"R1","required_capabilities":["reasoning"],
            "max_output_tokens":0},actor_id="owner",actor_version="owner")
        with self.assertRaises(ValueError):
            self.runtime.execute_one(session_token=self.worker)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM provider_daily_usage").fetchone()[0],0)

    def test_parallel_execution_rejects_duplicate_agent_sessions(self):
        with self.assertRaises(ValueError):
            self.runtime.execute_parallel(session_tokens=[self.worker,self.worker])
    def test_author_cannot_review_own_result(self):
        self.runtime.execute_one(session_token=self.worker)
        with self.assertRaises(PermissionError):
            self.runtime.review(reviewer_token=self.worker,task_id="t1",decision="ACCEPT",evidence_refs=["review:1"])
    def test_revoked_session_is_rejected_and_revocation_persists(self):
        token=self.sessions.issue("researcher")
        self.sessions.revoke_session(token)
        restarted=SessionAuthority(b"x"*32,[AgentPrincipal("researcher","test:1",("research",),("research",))],database=self.db)
        with self.assertRaises(RuntimeDenied): restarted.verify(token)

    def test_agent_revocation_invalidates_all_issued_sessions(self):
        first=self.sessions.issue("researcher"); second=self.sessions.issue("researcher")
        self.assertEqual(self.sessions.revoke_agent("researcher",reason="security_test"),3)
        with self.assertRaises(RuntimeDenied): self.sessions.verify(first)
        with self.assertRaises(RuntimeDenied): self.sessions.verify(second)
        restarted=SessionAuthority(b"x"*32,[AgentPrincipal("researcher","test:1",("research",),("research",))],database=self.db)
        with self.assertRaises(RuntimeDenied): restarted.issue("researcher")

    def test_secret_rotation_revokes_existing_sessions_and_invalidates_signatures(self):
        token=self.sessions.issue("researcher")
        self.assertEqual(self.sessions.rotate_secret(b"y"*32),3)
        with self.assertRaises(RuntimeDenied): self.sessions.verify(token)
        # The old in-memory host must remain fail-closed after rotation.
        with self.assertRaises(RuntimeDenied):
            self.sessions.issue("researcher")
        # Only a newly constructed authority loaded with the rotated secret may issue.
        current=SessionAuthority(b"y"*32,[
            AgentPrincipal("researcher","test:1",("research",),("research",))],
            database=self.db)
        fresh=current.issue("researcher")
        self.assertEqual(current.verify(fresh)[1].agent_id,"researcher")

    def test_key_rotation_is_enforced_across_live_hosts_and_restarts(self):
        old_token=self.sessions.issue("researcher")
        self.assertEqual(self.sessions.rotate_secret(b"y"*32),3)
        # An already-running host with the old in-memory secret must fail closed.
        with self.assertRaises(RuntimeDenied):
            self.sessions.issue("researcher")
        with self.assertRaises(RuntimeDenied):
            self.sessions.verify(old_token)
        # A fresh host with the new secret can issue and verify sessions.
        current=SessionAuthority(b"y"*32,[
            AgentPrincipal("researcher","test:1",("research",),("research",)),
            AgentPrincipal("auditor","audit:1",("research",),("audit","independent-review"))],
            database=self.db)
        fresh=current.issue("researcher")
        self.assertEqual(current.verify(fresh)[1].agent_id,"researcher")
        # Restarting with the retired secret is rejected during host initialization.
        with self.assertRaises(RuntimeDenied):
            SessionAuthority(b"x"*32,[AgentPrincipal("researcher","test:1",("research",),("research",))],
                database=self.db)

    def test_unknown_or_tampered_session_is_rejected(self):
        token=self.sessions.issue("researcher")
        with self.assertRaises(RuntimeDenied): self.sessions.verify(token+"x")
        self.sessions.revoke_session(token)
        with self.assertRaises(RuntimeDenied): self.sessions.revoke_session(token)

    def test_invalid_session_rejected(self):
        with self.assertRaises(RuntimeDenied): self.runtime.execute_one(session_token="bad")
    def test_disabled_model_fails_closed_and_releases_lease(self):
        data=json.loads(self.catalog.read_text()); data["models"][0]["enabled"]=False; self.catalog.write_text(json.dumps(data))
        with self.assertRaises(Exception): self.runtime.execute_one(session_token=self.worker)
        self.assertIn(self.scheduler.get("t1")["status"],{"QUEUED","FAILED"})
    def test_session_revoked_during_tool_policy_check_blocks_adapter(self):
        tool = self.runtime.tools["echo"].adapter
        self.policy.grant_authenticated(grant_id="g-revoke-before-tool",
            agent_id="researcher",mission_id="m1",compartment="RESEARCH",
            resource="local:echo",operation="execute",risk="R0",max_calls=3,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        original_authorize = self.policy.authorize
        def authorize_then_revoke(action):
            decision = original_authorize(action)
            self.sessions.revoke_session(self.worker)
            return decision
        self.policy.authorize = authorize_then_revoke
        with self.assertRaises(RuntimeDenied):
            self.runtime.execute_tool(session_token=self.worker,mission_id="m1",
                tool_name="echo",input={"x":1},
                idempotency_key="revoked-before-tool-01")
        self.assertEqual(tool.calls,0)
        with sqlite3.connect(self.db) as db:
            status = db.execute(
                "SELECT status FROM runtime_action_requests WHERE agent_id='researcher' AND idempotency_key=?",
                ("revoked-before-tool-01",),
            ).fetchone()[0]
        self.assertEqual(status,"FAILED")
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_revocation_during_tool_adapter_marks_external_outcome_uncertain(self):
        class RevokingTool:
            def __init__(self, sessions, token):
                self.sessions=sessions
                self.token=token
                self.calls=0
            def execute(self,*,input):
                self.calls+=1
                self.sessions.revoke_session(self.token)
                return {"ok":True}
        tool=RevokingTool(self.sessions,self.worker)
        self.runtime.tools["echo"]=ToolDefinition("local:echo","execute","R0","RESEARCH",tool)
        self.policy.grant_authenticated(grant_id="g-revoke-during-tool",
            agent_id="researcher",mission_id="m1",compartment="RESEARCH",
            resource="local:echo",operation="execute",risk="R0",max_calls=3,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        with self.assertRaises(RuntimeDenied):
            self.runtime.execute_tool(session_token=self.worker,mission_id="m1",
                tool_name="echo",input={"x":1},
                idempotency_key="revoked-during-tool-01")
        self.assertEqual(tool.calls,1)
        with sqlite3.connect(self.db) as db:
            status = db.execute(
                "SELECT status FROM runtime_action_requests WHERE agent_id='researcher' AND idempotency_key=?",
                ("revoked-during-tool-01",),
            ).fetchone()[0]
        self.assertEqual(status,"UNCERTAIN")
        self.assertTrue(self.ledger.verify_chain()[0])


    def test_revocation_after_post_adapter_check_before_result_commit_is_uncertain(self):
        tool=self.runtime.tools["echo"].adapter
        self.policy.grant_authenticated(grant_id="g-revoke-before-tool-commit",
            agent_id="researcher",mission_id="m1",compartment="RESEARCH",
            resource="local:echo",operation="execute",risk="R0",max_calls=3,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        original=self.sessions.verify
        outside_checks=0
        def revoke_after_last_precommit_check(token,*,_connection=None):
            nonlocal outside_checks
            identity=original(token,_connection=_connection)
            if _connection is None:
                outside_checks+=1
                if outside_checks==2:
                    self.sessions.revoke_session(token)
            return identity
        self.sessions.verify=revoke_after_last_precommit_check
        with self.assertRaises(RuntimeDenied):
            self.runtime.execute_tool(session_token=self.worker,mission_id="m1",
                tool_name="echo",input={"x":1},idempotency_key="revoke-before-tool-commit-01")
        self.assertEqual(tool.calls,1)
        with sqlite3.connect(self.db) as db:
            status=db.execute("SELECT status FROM runtime_action_requests WHERE agent_id='researcher' AND idempotency_key=?",
                ("revoke-before-tool-commit-01",)).fetchone()[0]
        self.assertEqual(status,"UNCERTAIN")
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:revoke-before-tool-commit-01")]
        self.assertEqual(events.count("runtime.tool.action.completed"),0)
        self.assertEqual(events.count("runtime.tool.action.uncertain"),1)
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_tool_idempotency_returns_same_result_without_second_execution(self):
        self.policy.grant_authenticated(grant_id="g-idem",agent_id="researcher",mission_id="m1",compartment="RESEARCH",
            resource="local:echo",operation="execute",risk="R0",max_calls=3,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        first=self.runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
            input={"x":1},idempotency_key="idempotent-call-01")
        second=self.runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
            input={"x":1},idempotency_key="idempotent-call-01")
        self.assertEqual(first,second)
        self.assertEqual(self.runtime.tools["echo"].adapter.calls,1)
        with sqlite3.connect(self.db) as db:
            stored_mission=db.execute(
                "SELECT mission_id FROM runtime_action_requests WHERE agent_id=? AND idempotency_key=?",
                ("researcher","idempotent-call-01")).fetchone()[0]
        self.assertEqual(stored_mission,"m1")
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:idempotent-call-01")]
        self.assertEqual(events.count("runtime.tool.action.started"),1)
        self.assertEqual(events.count("runtime.tool.action.completed"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))
        with self.assertRaises(PermissionError):
            self.runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
                input={"x":2},idempotency_key="idempotent-call-01")
        with self.assertRaises(PermissionError):
            self.runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
                input={"x":1},idempotency_key="idempotent-call-01",target_id="different-target")

    def test_uncertain_tool_outcome_blocks_automatic_replay(self):
        class FailingTool:
            def __init__(self): self.calls=0
            def execute(self,*,input):
                self.calls+=1
                raise RuntimeError("simulated adapter interruption")
        failing=FailingTool()
        self.runtime.tools["echo"]=ToolDefinition("local:echo","execute","R0","RESEARCH",failing)
        self.policy.grant_authenticated(grant_id="g-fail",agent_id="researcher",mission_id="m1",compartment="RESEARCH",
            resource="local:echo",operation="execute",risk="R0",max_calls=3,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        with self.assertRaises(RuntimeError):
            self.runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
                input={"x":1},idempotency_key="uncertain-call-01")
        with self.assertRaises(PermissionError):
            self.runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
                input={"x":1},idempotency_key="uncertain-call-01")
        self.assertEqual(failing.calls,1)
        with sqlite3.connect(self.db) as db:
            status=db.execute("SELECT status FROM runtime_action_requests WHERE idempotency_key='uncertain-call-01'").fetchone()[0]
        self.assertEqual(status,"UNCERTAIN")
        events=[event.event_type for event in self.ledger.list_events(aggregate_id="researcher:uncertain-call-01")]
        self.assertEqual(events.count("runtime.tool.action.started"),1)
        self.assertEqual(events.count("runtime.tool.action.uncertain"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_runtime_action_schema_migrates_legacy_table(self):
        legacy_db=self.root/"legacy-runtime.db"
        with sqlite3.connect(legacy_db) as db:
            db.execute("""CREATE TABLE runtime_action_requests(
                agent_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,
                status TEXT NOT NULL,result_json TEXT,created_at TEXT NOT NULL,completed_at TEXT,
                PRIMARY KEY(agent_id,idempotency_key))""")
            db.execute("""INSERT INTO runtime_action_requests
                (agent_id,idempotency_key,request_hash,status,created_at)
                VALUES('researcher','legacy-key-01','legacy-hash','UNCERTAIN','now')""")
        legacy_ledger=EventLedger(legacy_db)
        legacy_missions=MissionStore(legacy_db,legacy_ledger,owner_id="owner")
        legacy_scheduler=TaskScheduler(legacy_db,legacy_ledger,legacy_missions,owner_id="owner")
        legacy_registry=KnowledgeRegistry(legacy_db,legacy_ledger)
        legacy_sessions=SessionAuthority(b"legacy-runtime-authority-secret-32b",[],database=legacy_db)
        AgentRuntime(database=legacy_db,ledger=legacy_ledger,missions=legacy_missions,scheduler=legacy_scheduler,
            policy=self.policy,gateway=self.runtime.gateway,sessions=legacy_sessions,model_adapters={},
            artifacts=ArtifactStore(self.root/"legacy-artifacts"),knowledge_registry=legacy_registry)
        with sqlite3.connect(legacy_db) as db:
            columns={row[1] for row in db.execute("PRAGMA table_info(runtime_action_requests)")}
            legacy=db.execute("SELECT mission_id,status FROM runtime_action_requests WHERE idempotency_key='legacy-key-01'").fetchone()
        self.assertIn("mission_id",columns)
        self.assertIsNone(legacy[0])
        self.assertEqual(legacy[1],"UNCERTAIN")

    def test_configured_multi_scope_budget_is_settled_by_provider_execution(self):
        import time
        from wi.resource_budgets import ResourceBudgetLedger
        model=FakeModel()
        budgets=ResourceBudgetLedger(self.db,self.ledger,owner_id="owner")
        period=time.strftime("%Y-%m-%d",time.gmtime())
        for dimension,scope_id in {
            "provider":"fake","task":"t1","agent":"researcher","department":"research"
        }.items():
            budgets.set_limit(owner_id="owner",dimension=dimension,scope_id=scope_id,
                period=period,max_units=10000)
        budgets.set_limit(owner_id="owner",dimension="compute",scope_id="fake",
            period=period,max_units=10000)
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=ModelGateway(self.catalog),
            sessions=self.sessions,model_adapters={"fake":model},
            artifacts=ArtifactStore(self.root/"budget-artifacts"),knowledge_registry=self.knowledge_registry,resource_budgets=budgets)
        result=runtime.execute_one(session_token=self.worker)
        self.assertEqual(result["status"],"AWAITING_REVIEW")
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT status,reserved_units,actual_units,actual_is_estimate FROM resource_budget_reservations").fetchone()
        self.assertEqual(row[0],"SETTLED")
        self.assertGreater(row[1],0)
        self.assertEqual(row[1],row[2])
        self.assertEqual(row[3],1)
        with sqlite3.connect(self.db) as db:
            compute=db.execute("SELECT status,reserved_units,actual_units,actual_is_estimate FROM resource_dimension_reservations WHERE dimension='compute'").fetchone()
        self.assertEqual(compute[0],"SETTLED")
        self.assertEqual(compute[1],compute[2])
        self.assertEqual(compute[3],1)

    def test_unencrypted_artifact_vault_blocks_before_task_claim(self):
        from wi.artifact_vault import EncryptedArtifactVault
        vault=EncryptedArtifactVault(self.db,self.root/"protected-artifacts",
            self.ledger,owner_id="owner",encryption_provider=None)
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=ModelGateway(self.catalog),
            sessions=self.sessions,model_adapters={"fake":FakeModel()},artifacts=vault,knowledge_registry=self.knowledge_registry,resource_budgets=self.budgets)
        with self.assertRaises(Exception):
            runtime.execute_one(session_token=self.worker)
        self.assertEqual(self.scheduler.get("t1")["status"],"QUEUED")

    def test_missing_budget_fails_closed_before_provider_invocation(self):
        class CountingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                return {"text":"should not run","citations":[]}
        from wi.resource_budgets import ResourceBudgetLedger
        model=CountingModel()
        budgets=ResourceBudgetLedger(self.db,self.ledger,owner_id="owner")
        with sqlite3.connect(self.db) as db:
            db.execute("DELETE FROM resource_budget_limits")
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=ModelGateway(self.catalog),
            sessions=self.sessions,model_adapters={"fake":model},
            artifacts=ArtifactStore(self.root/"budget-denied-artifacts"),knowledge_registry=self.knowledge_registry,resource_budgets=budgets)
        with self.assertRaises(Exception):
            runtime.execute_one(session_token=self.worker)
        self.assertEqual(model.calls,0)


    def test_tool_execution_requires_and_settles_tool_budget(self):
        import time
        from wi.resource_budgets import ResourceBudgetLedger
        budgets=ResourceBudgetLedger(self.db,self.ledger,owner_id="owner")
        period=time.strftime("%Y-%m-%d",time.gmtime())
        budgets.set_limit(owner_id="owner",dimension="tool",scope_id="echo",
            period=period,max_units=5)
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=self.runtime.gateway,
            sessions=self.sessions,model_adapters={},artifacts=self.runtime.artifacts,knowledge_registry=self.knowledge_registry,
            tools={"echo":ToolDefinition("local:echo","execute","R0","RESEARCH",FakeTool(),budget_units=3)},
            resource_budgets=budgets)
        self.policy.grant_authenticated(grant_id="tool-budget-grant",agent_id="researcher",mission_id="m1",
            compartment="RESEARCH",resource="local:echo",operation="execute",risk="R0",
            max_calls=1,expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        result=runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
            input={"x":1},idempotency_key="tool-budget-call-01")
        self.assertTrue(result["ok"])
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT status,reserved_units,actual_units FROM resource_dimension_reservations").fetchone()
        self.assertEqual(row,("SETTLED",3,3))

    def test_tool_budget_denial_prevents_adapter_invocation_and_clears_pending_action(self):
        from wi.resource_budgets import ResourceBudgetLedger
        class CountingTool:
            def __init__(self): self.calls=0
            def execute(self,*,input): self.calls+=1; return {"ok":True}
        tool=CountingTool()
        budgets=ResourceBudgetLedger(self.db,self.ledger,owner_id="owner")
        period=time.strftime("%Y-%m-%d",time.gmtime())
        budgets.set_limit(owner_id="owner",dimension="tool",scope_id="echo",period=period,max_units=1)
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=self.runtime.gateway,
            sessions=self.sessions,model_adapters={},artifacts=self.runtime.artifacts,knowledge_registry=self.knowledge_registry,
            tools={"echo":ToolDefinition("local:echo","execute","R0","RESEARCH",tool,budget_units=3)},
            resource_budgets=budgets)
        self.policy.grant_authenticated(grant_id="tool-budget-deny-grant",agent_id="researcher",mission_id="m1",
            compartment="RESEARCH",resource="local:echo",operation="execute",risk="R0",
            max_calls=1,expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        with self.assertRaises(Exception):
            runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
                input={"x":1},idempotency_key="tool-budget-denied-01")
        self.assertEqual(tool.calls,0)
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT COUNT(*) FROM runtime_action_requests WHERE idempotency_key='tool-budget-denied-01'").fetchone()[0]
        self.assertEqual(row,0)
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:tool-budget-denied-01")]
        self.assertEqual(events.count("runtime.tool.action.started"),1)
        self.assertEqual(events.count("runtime.tool.action.reservation_failed"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_tool_budget_is_reserved_before_policy_can_consume_one_time_approval(self):
        from wi.resource_budgets import ResourceBudgetLedger
        class PolicySpy:
            def __init__(self): self.calls=0
            def authorize(self, action):
                self.calls+=1
                from wi.policy import Decision
                return Decision(True,"allowed")
        class CountingTool:
            def __init__(self): self.calls=0
            def execute(self,*,input): self.calls+=1; return {"ok":True}
        budgets=ResourceBudgetLedger(self.db,self.ledger,owner_id="owner")
        import time
        period=time.strftime("%Y-%m-%d",time.gmtime())
        budgets.set_limit(owner_id="owner",dimension="tool",scope_id="echo",period=period,max_units=1)
        policy=PolicySpy()
        tool=CountingTool()
        high_clearance_sessions=SessionAuthority(b"x"*32,[
            AgentPrincipal("researcher","test:1",("research",),("research",),True,"C4",("PUBLIC",))
        ],database=self.db)
        high_clearance_token=high_clearance_sessions.issue("researcher")
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=policy,gateway=self.runtime.gateway,
            sessions=high_clearance_sessions,model_adapters={},artifacts=self.runtime.artifacts,knowledge_registry=self.knowledge_registry,
            tools={"echo":ToolDefinition("local:echo","execute","R3","PUBLIC",tool,budget_units=3)},
            resource_budgets=budgets)
        with self.assertRaises(Exception):
            runtime.execute_tool(session_token=high_clearance_token,mission_id="m1",tool_name="echo",
                input={"x":1},idempotency_key="budget-before-policy-01",
                approval_ref="approval:one",approval_nonce="nonce:one",
                target_id="target:one",scope="scope:one")
        self.assertEqual(policy.calls,0)
        self.assertEqual(tool.calls,0)
        with sqlite3.connect(self.db) as db:
            action_count=db.execute("SELECT COUNT(*) FROM runtime_action_requests WHERE idempotency_key='budget-before-policy-01'").fetchone()[0]
            reservation_count=db.execute("SELECT COUNT(*) FROM resource_dimension_reservations WHERE correlation_id='m1'").fetchone()[0]
        self.assertEqual(action_count,0)
        self.assertEqual(reservation_count,0)

    def test_policy_denial_releases_pre_reserved_tool_budget(self):
        import time
        from wi.resource_budgets import ResourceBudgetLedger
        from wi.policy import PolicyEngine
        budgets=ResourceBudgetLedger(self.db,self.ledger,owner_id="owner")
        period=time.strftime("%Y-%m-%d",time.gmtime())
        budgets.set_limit(owner_id="owner",dimension="tool",scope_id="echo",
            period=period,max_units=5)
        tool=FakeTool()
        policy=PolicyEngine(self.db,owner_id="owner",owner_sessions=self.owner_sessions,ledger=self.ledger)
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=policy,gateway=self.runtime.gateway,
            sessions=self.sessions,model_adapters={},artifacts=self.runtime.artifacts,knowledge_registry=self.knowledge_registry,
            tools={"echo":ToolDefinition("local:echo","execute","R0","RESEARCH",tool)},
            resource_budgets=budgets)
        with self.assertRaises(RuntimeDenied):
            runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
                input={"x":1},idempotency_key="policy-deny-budget-01")
        self.assertEqual(tool.calls,0)
        with sqlite3.connect(self.db) as db:
            reservation=db.execute("SELECT status FROM resource_dimension_reservations WHERE correlation_id='m1' ORDER BY created_at DESC LIMIT 1").fetchone()
            action=db.execute("SELECT COUNT(*) FROM runtime_action_requests WHERE idempotency_key='policy-deny-budget-01'").fetchone()[0]
        self.assertEqual(reservation,("RELEASED",))
        self.assertEqual(action,0)
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:policy-deny-budget-01")]
        self.assertEqual(events.count("runtime.tool.action.started"),1)
        self.assertEqual(events.count("runtime.tool.action.denied"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_tool_clearance_denial_happens_before_adapter_and_capability_consumption(self):
        tool=self.runtime.tools["echo"].adapter
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE runtime_sessions SET revoked_at='revoked' WHERE agent_id='researcher'")
        low_clearance_sessions=SessionAuthority(b"x"*32,[
            AgentPrincipal("researcher","test:1",("research",),("research",),True,"C0",())
        ],database=self.db)
        low_token=low_clearance_sessions.issue("researcher")
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=self.runtime.gateway,
            sessions=low_clearance_sessions,model_adapters={},artifacts=self.runtime.artifacts,knowledge_registry=self.knowledge_registry,
            tools=self.runtime.tools,resource_budgets=self.budgets)
        with self.assertRaises(RuntimeDenied):
            runtime.execute_tool(session_token=low_token,mission_id="m1",tool_name="echo",
                input={"x":1},idempotency_key="clearance-deny-01")
        self.assertEqual(tool.calls,0)
        events=self.ledger.list_events(aggregate_id="researcher:echo")
        self.assertTrue(any(e.event_type=="security.clearance.denied" for e in events))
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_tool_requires_owner_granted_exact_scope(self):
        with self.assertRaises(RuntimeDenied):
            self.runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",input={"x":1},idempotency_key="tool-call-0001")
        self.policy.grant_authenticated(grant_id="g1",agent_id="researcher",mission_id="m1",compartment="RESEARCH",
            resource="local:echo",operation="execute",risk="R0",max_calls=1,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        result=self.runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
            input={"x":1},idempotency_key="authorized-call-0001")
        self.assertTrue(result["ok"])

    def test_mailbox_model_reply_reserves_and_settles_provider_and_compute_budgets(self):
        import time
        period=time.strftime("%Y-%m-%d",time.gmtime())
        for dimension,scope_id in {"task":"mailbox","department":"coordination"}.items():
            self.budgets.set_limit(owner_id="owner",dimension=dimension,scope_id=scope_id,
                period=period,max_units=100000)
        reply=self.runtime.generate_mailbox_reply(session_token=self.worker,message={
            "message_id":"mail-budget-001","sender_id":"auditor","recipient_id":"researcher",
            "subject":"Review request","body":"Please review the source evidence."
        })
        self.assertIn("body",reply)
        with sqlite3.connect(self.db) as db:
            primary=db.execute("SELECT status,actual_units,actual_is_estimate FROM resource_budget_reservations WHERE task_id=?",
                ("mailbox",)).fetchone()
            compute=db.execute("SELECT status,actual_units,actual_is_estimate FROM resource_dimension_reservations WHERE correlation_id=?",
                ("mailbox:mail-budget-001",)).fetchone()
        self.assertEqual(primary[0],"SETTLED")
        self.assertGreater(primary[1],0)
        self.assertEqual(primary[2],1)
        self.assertEqual(compute[0],"SETTLED")
        self.assertEqual(compute[1],primary[1])
        self.assertEqual(compute[2],1)



    def test_runtime_rejects_split_session_authority_database(self):
        other_db=self.root/"other-runtime.sqlite3"
        other_sessions=SessionAuthority(b"other-runtime-authority-secret-32bytes",
            [AgentPrincipal("researcher","test:1",("research",),("research",),True,"C2",("RESEARCH",))],
            database=other_db)
        with self.assertRaisesRegex(ValueError,"must share one SQLite database"):
            AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
                scheduler=self.scheduler,policy=self.policy,gateway=ModelGateway(self.catalog),
                sessions=other_sessions,model_adapters={"fake":FakeModel()},
                artifacts=ArtifactStore(self.root/"other-artifacts"),knowledge_registry=self.knowledge_registry,resource_budgets=self.budgets)


    def test_runtime_run_and_task_submission_commit_with_result_audit(self):
        result = self.runtime.execute_one(session_token=self.worker)
        with sqlite3.connect(self.db) as db:
            run = db.execute("SELECT status,artifact_hash FROM runtime_runs WHERE run_id=?",
                (result["run_id"],)).fetchone()
            submission = db.execute("SELECT review_status,artifact_hash FROM task_submissions WHERE task_id='t1'").fetchone()
            event_count = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE aggregate_id='t1' AND event_type='runtime.result.persisted'""").fetchone()[0]
        self.assertEqual(run, ("AWAITING_REVIEW", result["artifact_hash"]))
        self.assertEqual(submission, ("PENDING", result["artifact_hash"]))
        self.assertEqual(event_count, 1)
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_runtime_result_audit_failure_rolls_back_run_and_submission(self):
        original = self.ledger.append_in_transaction
        def fail_runtime_result(db, **kwargs):
            if kwargs.get("event_type") == "runtime.result.persisted":
                raise RuntimeError("injected runtime result audit failure")
            return original(db, **kwargs)
        self.ledger.append_in_transaction = fail_runtime_result
        try:
            with self.assertRaises(RuntimeError):
                self.runtime.execute_one(session_token=self.worker)
        finally:
            self.ledger.append_in_transaction = original
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM runtime_runs").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM task_submissions").fetchone()[0], 0)
            self.assertEqual(db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE aggregate_id='t1' AND event_type='runtime.result.persisted'""").fetchone()[0], 0)
        self.assertEqual(self.scheduler.get("t1")["status"], "BLOCKED_RECONCILIATION")
        self.assertEqual(self.ledger.verify_chain(), (True, None))



    def test_runtime_failure_audit_failure_rolls_back_scheduler_transition(self):
        class TimeoutModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def generate(self,**kwargs):
                raise TimeoutError("provider timed out")
        self.runtime.adapters["fake"] = TimeoutModel()
        original = self.ledger.append_in_transaction
        def fail_runtime_failure(db, **kwargs):
            if kwargs.get("event_type") == "runtime.execution.failed":
                raise RuntimeError("injected runtime failure audit failure")
            return original(db, **kwargs)
        self.ledger.append_in_transaction = fail_runtime_failure
        try:
            with self.assertRaises(RuntimeError):
                self.runtime.execute_one(session_token=self.worker)
        finally:
            self.ledger.append_in_transaction = original
        self.assertEqual(self.scheduler.get("t1")["status"], "RUNNING")
        events = [event.event_type for event in self.ledger.list_events(aggregate_id="t1")]
        self.assertNotIn("task.failed", events)
        self.assertNotIn("runtime.execution.failed", events)
        self.assertEqual(self.ledger.verify_chain(), (True, None))



    def test_tool_completion_audit_failure_marks_external_outcome_uncertain(self):
        class CountingTool:
            def __init__(self): self.calls=0
            def execute(self,*,input):
                self.calls+=1
                return {"ok":True}
        tool=CountingTool()
        self.runtime.tools["echo"]=ToolDefinition("local:echo","execute","R0","RESEARCH",tool)
        self.policy.grant_authenticated(grant_id="g-audit-fail",agent_id="researcher",mission_id="m1",
            compartment="RESEARCH",resource="local:echo",operation="execute",risk="R0",max_calls=3,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        original=self.ledger.append_in_transaction
        def fail_completed(db,**kwargs):
            if kwargs.get("event_type")=="runtime.tool.action.completed":
                raise RuntimeError("injected tool completion audit failure")
            return original(db,**kwargs)
        self.ledger.append_in_transaction=fail_completed
        try:
            with self.assertRaises(RuntimeError):
                self.runtime.execute_tool(session_token=self.worker,mission_id="m1",tool_name="echo",
                    input={"x":1},idempotency_key="tool-audit-fail-01")
        finally:
            self.ledger.append_in_transaction=original
        self.assertEqual(tool.calls,1)
        with sqlite3.connect(self.db) as db:
            status=db.execute("SELECT status FROM runtime_action_requests WHERE idempotency_key='tool-audit-fail-01'").fetchone()[0]
        self.assertEqual(status,"UNCERTAIN")
        events=[event.event_type for event in self.ledger.list_events(aggregate_id="researcher:tool-audit-fail-01")]
        self.assertEqual(events.count("runtime.tool.action.started"),1)
        self.assertEqual(events.count("runtime.tool.action.completed"),0)
        self.assertEqual(events.count("runtime.tool.action.uncertain"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))



    def test_mailbox_reply_is_idempotent_and_rejects_message_id_reuse(self):
        import time
        period=time.strftime("%Y-%m-%d",time.gmtime())
        for dimension,scope_id in {"task":"mailbox","department":"coordination"}.items():
            self.budgets.set_limit(owner_id="owner",dimension=dimension,scope_id=scope_id,
                period=period,max_units=100000)
        class CountingMailboxModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                return {"text":"One durable answer"}
        adapter=CountingMailboxModel()
        self.runtime.adapters["fake"]=adapter
        message={"message_id":"mail-idempotent-01","sender_id":"auditor",
            "recipient_id":"researcher","subject":"Review","body":"Please inspect this."}
        first=self.runtime.generate_mailbox_reply(session_token=self.worker,message=message)
        second=self.runtime.generate_mailbox_reply(session_token=self.worker,message=message)
        self.assertEqual(first,second)
        self.assertEqual(adapter.calls,1)
        changed=dict(message,body="Different message body")
        with self.assertRaises(RuntimeDenied):
            self.runtime.generate_mailbox_reply(session_token=self.worker,message=changed)
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:mail-idempotent-01")]
        self.assertEqual(events.count("runtime.mailbox.reply_started"),1)
        self.assertEqual(events.count("runtime.mailbox.reply_generated"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_mailbox_revocation_during_provider_call_is_uncertain_and_never_published(self):
        import time
        period=time.strftime("%Y-%m-%d",time.gmtime())
        for dimension,scope_id in {"task":"mailbox","department":"coordination"}.items():
            self.budgets.set_limit(owner_id="owner",dimension=dimension,scope_id=scope_id,
                period=period,max_units=100000)
        class RevokingMailboxModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self,sessions,token):
                self.sessions=sessions
                self.token=token
                self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                self.sessions.revoke_session(self.token)
                return {"text":"This reply must not be persisted"}
        adapter=RevokingMailboxModel(self.sessions,self.worker)
        self.runtime.adapters["fake"]=adapter
        message={"message_id":"mail-revoked-inflight-01","sender_id":"auditor",
            "recipient_id":"researcher","subject":"Review","body":"Please inspect this."}
        with self.assertRaises(RuntimeDenied) as uncertain_error:
            self.runtime.generate_mailbox_reply(session_token=self.worker,message=message)
        self.assertTrue(getattr(uncertain_error.exception,"wi_mailbox_outcome_uncertain",False))
        with sqlite3.connect(self.db) as db:
            state=db.execute("""SELECT status,artifact_ref,artifact_hash,response_json,error_code
                FROM runtime_mailbox_replies WHERE agent_id='researcher' AND message_id=?""",
                (message["message_id"],)).fetchone()
        self.assertEqual(state[0],"UNCERTAIN")
        self.assertEqual(state[1:4],(None,None,None))
        self.assertEqual(state[4],"RuntimeDenied")
        with self.assertRaises(RuntimeDenied):
            self.runtime.generate_mailbox_reply(session_token=self.worker,message=message)
        self.assertEqual(adapter.calls,1)
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:mail-revoked-inflight-01")]
        self.assertEqual(events.count("runtime.mailbox.reply_started"),1)
        self.assertEqual(events.count("runtime.mailbox.reply_generated"),0)
        self.assertEqual(events.count("runtime.mailbox.reply_uncertain"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_mailbox_provider_timeout_is_uncertain_and_never_replayed(self):
        import time
        period=time.strftime("%Y-%m-%d",time.gmtime())
        for dimension,scope_id in {"task":"mailbox","department":"coordination"}.items():
            self.budgets.set_limit(owner_id="owner",dimension=dimension,scope_id=scope_id,
                period=period,max_units=100000)
        class TimeoutMailboxModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                raise TimeoutError("provider transport timed out")
        adapter=TimeoutMailboxModel()
        self.runtime.adapters["fake"]=adapter
        message={"message_id":"mail-uncertain-01","sender_id":"auditor",
            "recipient_id":"researcher","subject":"Review","body":"Please inspect this."}
        with self.assertRaises(TimeoutError) as uncertain_error:
            self.runtime.generate_mailbox_reply(session_token=self.worker,message=message)
        self.assertTrue(getattr(uncertain_error.exception,"wi_mailbox_outcome_uncertain",False))
        with sqlite3.connect(self.db) as db:
            state=db.execute("SELECT status,error_code FROM runtime_mailbox_replies WHERE agent_id='researcher' AND message_id=?",
                (message["message_id"],)).fetchone()
        self.assertEqual(state,("UNCERTAIN","TimeoutError"))
        with self.assertRaises(RuntimeDenied):
            self.runtime.generate_mailbox_reply(session_token=self.worker,message=message)
        self.assertEqual(adapter.calls,1)
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:mail-uncertain-01")]
        self.assertEqual(events.count("runtime.mailbox.reply_started"),1)
        self.assertEqual(events.count("runtime.mailbox.reply_uncertain"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_mailbox_pre_provider_budget_failure_is_terminal_and_audited(self):
        message={"message_id":"mail-budget-fail-01","sender_id":"auditor",
            "recipient_id":"researcher","subject":"Review","body":"Please inspect this."}
        with self.assertRaises(Exception):
            self.runtime.generate_mailbox_reply(session_token=self.worker,message=message)
        with sqlite3.connect(self.db) as db:
            state=db.execute("SELECT status,error_code FROM runtime_mailbox_replies WHERE agent_id='researcher' AND message_id=?",
                (message["message_id"],)).fetchone()
        self.assertEqual(state,("FAILED","ResourceBudgetDenied"))
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:mail-budget-fail-01")]
        self.assertEqual(events.count("runtime.mailbox.reply_started"),1)
        self.assertEqual(events.count("runtime.mailbox.reply_failed"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))



    def test_mailbox_reply_completion_audit_failure_becomes_uncertain(self):
        import time
        period=time.strftime("%Y-%m-%d",time.gmtime())
        for dimension,scope_id in {"task":"mailbox","department":"coordination"}.items():
            self.budgets.set_limit(owner_id="owner",dimension=dimension,scope_id=scope_id,
                period=period,max_units=100000)
        original=self.ledger.append_in_transaction
        def fail_reply_completion(db,**kwargs):
            if kwargs.get("event_type")=="runtime.mailbox.reply_generated":
                raise RuntimeError("injected mailbox completion audit failure")
            return original(db,**kwargs)
        self.ledger.append_in_transaction=fail_reply_completion
        message={"message_id":"mail-audit-fail-01","sender_id":"auditor",
            "recipient_id":"researcher","subject":"Review","body":"Please inspect this."}
        try:
            with self.assertRaises(RuntimeError):
                self.runtime.generate_mailbox_reply(session_token=self.worker,message=message)
        finally:
            self.ledger.append_in_transaction=original
        with sqlite3.connect(self.db) as db:
            state=db.execute("SELECT status,artifact_hash FROM runtime_mailbox_replies WHERE agent_id='researcher' AND message_id=?",
                (message["message_id"],)).fetchone()
        self.assertEqual(state[0],"UNCERTAIN")
        self.assertIsNone(state[1])
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:mail-audit-fail-01")]
        self.assertEqual(events.count("runtime.mailbox.reply_started"),1)
        self.assertEqual(events.count("runtime.mailbox.reply_generated"),0)
        self.assertEqual(events.count("runtime.mailbox.reply_uncertain"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_mailbox_owner_reconciliation_closes_interrupted_claim_without_replay(self):
        message_id="mail-interrupted-01"
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO runtime_mailbox_replies
                (agent_id,message_id,message_hash,status,provider,model_id,created_at,updated_at)
                VALUES('researcher',?,?,'IN_PROGRESS','fake','test-model',datetime('now'),datetime('now'))""",
                (message_id,"a"*64))
        result=self.runtime.reconcile_mailbox_reply(owner_token=self.owner_token,
            agent_id="researcher",message_id=message_id,resolution_ref="evidence:owner-reconciliation-01")
        self.assertEqual(result["status"],"RECONCILED_UNCERTAIN")
        with self.assertRaises(RuntimeDenied):
            self.runtime.generate_mailbox_reply(session_token=self.worker,message={
                "message_id":message_id,"sender_id":"auditor","recipient_id":"researcher",
                "subject":"Review","body":"Please inspect this."
            })
        events=[event.event_type for event in self.ledger.list_events(
            aggregate_id="researcher:mail-interrupted-01")]
        self.assertEqual(events.count("runtime.mailbox.reply_reconciled"),1)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_mailbox_owner_reconciliation_rejects_non_owner_token(self):
        message_id="mail-owner-deny-01"
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO runtime_mailbox_replies
                (agent_id,message_id,message_hash,status,provider,model_id,created_at,updated_at)
                VALUES('researcher',?,?,'UNCERTAIN','fake','test-model',datetime('now'),datetime('now'))""",
                (message_id,"b"*64))
        with self.assertRaises(Exception):
            self.runtime.reconcile_mailbox_reply(owner_token=self.worker,
                agent_id="researcher",message_id=message_id,resolution_ref="evidence:denied")
        with sqlite3.connect(self.db) as db:
            state=db.execute("SELECT status FROM runtime_mailbox_replies WHERE agent_id='researcher' AND message_id=?",
                (message_id,)).fetchone()[0]
        self.assertEqual(state,"UNCERTAIN")



    def test_task_clearance_audit_failure_rolls_back_failure_transition(self):
        from unittest.mock import patch
        class CountingModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs): self.calls+=1; return {"text":"must not run"}
        low_sessions=SessionAuthority(b"x"*32,[
            AgentPrincipal("researcher","test:1",("research",),("research",),
                True,"C2",("PUBLIC",))
        ],database=self.db)
        token=low_sessions.issue("researcher")
        model=CountingModel()
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=self.runtime.gateway,
            sessions=low_sessions,model_adapters={"fake":model},
            artifacts=self.runtime.artifacts,knowledge_registry=self.knowledge_registry,resource_budgets=self.budgets)
        with patch.object(self.ledger,"append_in_transaction",side_effect=OSError("ledger unavailable")):
            with self.assertRaises(OSError):
                runtime.execute_one(session_token=token)
        self.assertEqual(model.calls,0)
        self.assertEqual(self.scheduler.get("t1")["status"],"QUEUED")
        events=self.ledger.list_events(aggregate_id="t1")
        self.assertFalse(any(e.event_type in {"security.clearance.denied","task.failed",
            "runtime.execution.failed"} for e in events))
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_tool_clearance_audit_failure_fails_closed_before_adapter(self):
        from unittest.mock import patch
        tool=self.runtime.tools["echo"].adapter
        low_sessions=SessionAuthority(b"x"*32,[
            AgentPrincipal("researcher","test:1",("research",),("research",),True,"C0",())
        ],database=self.db)
        token=low_sessions.issue("researcher")
        runtime=AgentRuntime(database=self.db,ledger=self.ledger,missions=self.missions,
            scheduler=self.scheduler,policy=self.policy,gateway=self.runtime.gateway,
            sessions=low_sessions,model_adapters={},artifacts=self.runtime.artifacts,knowledge_registry=self.knowledge_registry,
            tools=self.runtime.tools,resource_budgets=self.budgets)
        with patch.object(self.ledger,"append_in_transaction",side_effect=OSError("ledger unavailable")):
            with self.assertRaises(OSError):
                runtime.execute_tool(session_token=token,mission_id="m1",tool_name="echo",
                    input={"x":1},idempotency_key="clearance-audit-failure-01")
        self.assertEqual(tool.calls,0)
        self.assertFalse(any(e.event_type=="security.clearance.denied"
            for e in self.ledger.list_events()))
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM runtime_action_requests WHERE idempotency_key=?",
                ("clearance-audit-failure-01",)).fetchone()[0],0)
        self.assertEqual(self.ledger.verify_chain(),(True,None))



    def test_provider_response_not_persisted_blocks_task_instead_of_repeating_call(self):
        from unittest.mock import patch
        class SuccessfulModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                return {"text":"provider completed the request","provider_request_id":"request-123"}
        model=SuccessfulModel()
        self.runtime.adapters["fake"]=model
        with patch.object(self.runtime.artifacts,"put",side_effect=OSError("artifact store unavailable")):
            with self.assertRaises(OSError):
                self.runtime.execute_one(session_token=self.worker)
        task=self.scheduler.get("t1")
        self.assertEqual(model.calls,1)
        self.assertEqual(task["status"],"BLOCKED_RECONCILIATION")
        self.assertEqual(task["last_error"],"provider_result_uncommitted")
        with sqlite3.connect(self.db) as db:
            provider_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_budget_reservations WHERE request_id=?",
                ("runtime:t1:1:fake",)).fetchone()
            compute_request_id="compute:"+hashlib.sha256(b"researcher:t1:1").hexdigest()
            compute_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_dimension_reservations WHERE request_id=?",
                (compute_request_id,)).fetchone()
        self.assertEqual(provider_budget,("SETTLED",1))
        self.assertEqual(compute_budget,("SETTLED",1))
        self.assertIsNone(self.scheduler.claim_next(agent_id="researcher",runtime_version="test:1",session_token=self.worker))
        events=self.ledger.list_events(aggregate_id="t1")
        failure=[event for event in events if event.event_type=="runtime.execution.failed"]
        self.assertEqual(len(failure),1)
        payload=failure[0].payload
        self.assertEqual(payload["provider_outcome"],"RESPONSE_RECEIVED_NOT_COMMITTED")
        self.assertEqual(payload["provider_request_id"],"request-123")

    def test_provider_transport_unavailable_after_invocation_requires_reconciliation(self):
        from wi.providers import ProviderUnavailable
        class UnavailableModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                raise ProviderUnavailable("transport outcome cannot be confirmed")
        model=UnavailableModel()
        self.runtime.adapters["fake"]=model
        with self.assertRaises(ProviderUnavailable):
            self.runtime.execute_one(session_token=self.worker)
        task=self.scheduler.get("t1")
        self.assertEqual(model.calls,1)
        self.assertEqual(task["status"],"BLOCKED_RECONCILIATION")
        self.assertEqual(task["last_error"],"provider_outcome_unknown")
        self.assertIsNone(self.scheduler.claim_next(agent_id="researcher",runtime_version="test:1",session_token=self.worker))
        with sqlite3.connect(self.db) as db:
            provider_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_budget_reservations WHERE request_id=?",
                ("runtime:t1:1:fake",)).fetchone()
            compute_request_id="compute:"+hashlib.sha256(b"researcher:t1:1").hexdigest()
            compute_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_dimension_reservations WHERE request_id=?",
                (compute_request_id,)).fetchone()
        self.assertEqual(provider_budget,("SETTLED",1))
        self.assertEqual(compute_budget,("SETTLED",1))

    def test_provider_cancellation_after_invocation_requires_reconciliation(self):
        import threading
        from wi.providers import ProviderCancelled
        cancellation=threading.Event()
        class CancelledModel:
            daily_request_limit=5
            allowed_data_classes=("PUBLIC",)
            supports_cancellation_event=True
            def __init__(self): self.calls=0
            def generate(self,**kwargs):
                self.calls+=1
                kwargs["cancellation_event"].set()
                raise ProviderCancelled("transport aborted after request dispatch")
        model=CancelledModel()
        self.runtime.adapters["fake"]=model
        with self.assertRaises(RuntimeError):
            self.runtime.execute_one(session_token=self.worker,cancellation_event=cancellation)
        task=self.scheduler.get("t1")
        self.assertEqual(model.calls,1)
        self.assertEqual(task["status"],"BLOCKED_RECONCILIATION")
        self.assertEqual(task["last_error"],"provider_outcome_unknown")
        with sqlite3.connect(self.db) as db:
            provider_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_budget_reservations WHERE request_id=?",
                ("runtime:t1:1:fake",)).fetchone()
            compute_request_id="compute:"+hashlib.sha256(b"researcher:t1:1").hexdigest()
            compute_budget=db.execute(
                "SELECT status,actual_is_estimate FROM resource_dimension_reservations WHERE request_id=?",
                (compute_request_id,)).fetchone()
        self.assertEqual(provider_budget,("SETTLED",1))
        self.assertEqual(compute_budget,("SETTLED",1))
        self.assertIsNone(self.scheduler.claim_next(agent_id="researcher",runtime_version="test:1",session_token=self.worker))

if __name__=="__main__": unittest.main()
