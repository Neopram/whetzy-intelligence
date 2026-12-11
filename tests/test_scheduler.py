"""Tests for durable leases, retries, checkpoints and task acceptance."""
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.missions import MissionStore
from wi.scheduler import TaskScheduler


class TaskSchedulerTests(unittest.TestCase):
    def test_scheduler_sqlite_contexts_close_connections_deterministically(self):
        import ast
        import inspect
        import wi.scheduler as scheduler_module

        tree = ast.parse(inspect.getsource(scheduler_module.TaskScheduler))
        direct_contexts = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.With, ast.AsyncWith)):
                for item in node.items:
                    expression = item.context_expr
                    if (isinstance(expression, ast.Call)
                            and isinstance(expression.func, ast.Attribute)
                            and isinstance(expression.func.value, ast.Name)
                            and expression.func.value.id == "sqlite3"
                            and expression.func.attr == "connect"):
                        direct_contexts.append(node.lineno)
        self.assertEqual(direct_contexts, [],
            "TaskScheduler must close every SQLite connection explicitly")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.missions = MissionStore(self.db, self.ledger, owner_id="owner")
        self.missions.create(mission_id="m1", title="Build feature", department="whetzy",
                             acceptance=["tests pass"], created_by="owner",
                             owner_approval_required=False)
        self.missions.transition("m1", "PLANNED", actor_id="owner")
        self.missions.transition("m1", "QUEUED", actor_id="owner")
        self.scheduler = TaskScheduler(self.db, self.ledger, self.missions, owner_id="owner")
        from wi.owner_auth import OwnerSessionAuthority
        self.owner_sessions = OwnerSessionAuthority(
            b"authenticated-owner-session-secret-32bytes!!",
            self.db, owner_id="owner", ttl_seconds=300)
        self.owner_session = self.owner_sessions.issue()
        self.scheduler.enqueue(task_id="t1", mission_id="m1", title="Implement module",
                               department="whetzy", assigned_agent_id="agent-a",
                               required_skill="engineering", payload={"compartment":"PUBLIC","risk_level":"R0","data_class":"PUBLIC","objective": "write module"},
                               max_attempts=2, actor_id="owner", actor_version="owner")
        from types import SimpleNamespace
        class Sessions:
            def verify(inner_self, token, *, _connection=None):
                principals = {
                    "reviewer-session": SimpleNamespace(agent_id="reviewer",runtime_version="reviewer:v1",
                        departments=("whetzy",),skills=("audit","independent-review"),
                        clearance_level="C0",compartments=("PUBLIC",)),
                    "auditor-session": SimpleNamespace(agent_id="auditor",runtime_version="reviewer:v1",
                        departments=("whetzy",),skills=("audit","independent-review"),
                        clearance_level="C0",compartments=("PUBLIC",)),
                    "independent-reviewer-session": SimpleNamespace(agent_id="independent-reviewer",runtime_version="reviewer:v1",
                        departments=("whetzy",),skills=("audit","independent-review"),
                        clearance_level="C0",compartments=("PUBLIC",)),
                    "no-compartment-reviewer-session": SimpleNamespace(agent_id="no-compartment-reviewer",runtime_version="reviewer:v1",
                        departments=("whetzy",),skills=("audit","independent-review"),
                        clearance_level="C0",compartments=()),
                    "agent-session": SimpleNamespace(agent_id="agent-a",runtime_version="model:v1",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)),
                    "agent-session-v2": SimpleNamespace(agent_id="agent-a",runtime_version="model:v2",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)),
                    "agent-session-concurrent": SimpleNamespace(agent_id="agent-a",runtime_version="model:concurrent",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)),
                    "agent-session-agent-v1": SimpleNamespace(agent_id="agent-a",runtime_version="agent:v1",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)),
                    "agent-b-session": SimpleNamespace(agent_id="agent-b",runtime_version="model:v1",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)),
                    "author-session": SimpleNamespace(agent_id="agent-a",runtime_version="model:v1",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)),
                }
                if token not in principals or token in inner_self.revoked:
                    raise PermissionError("invalid or revoked test session")
                return ({},principals[token])
            revoked = set()
        self.scheduler.runtime_sessions = Sessions()
        self.scheduler.runtime_sessions.database = str(self.db)
        self.scheduler.runtime_sessions.database = str(self.db)
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS skill_assessments(
                assessment_id TEXT PRIMARY KEY, learner_id TEXT NOT NULL, skill_id TEXT NOT NULL,
                evaluator_id TEXT NOT NULL, rubric_version TEXT NOT NULL, score REAL NOT NULL,
                sample_size INTEGER NOT NULL, evidence_ref TEXT NOT NULL, runtime_version TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            for learner in ("reviewer","auditor","independent-reviewer"):
                db.execute("INSERT INTO skill_assessments VALUES(?,?,?,?,?,?,?,?,?,datetime('now'))",
                    ("assessment-"+learner,learner,"audit","owner","rubric:v1",0.95,5,
                     "evidence:qualification","reviewer:v1"))
        from wi.training import KnowledgeRegistry
        self.scheduler.knowledge_registry=KnowledgeRegistry(self.db,self.ledger)

    def tearDown(self):
        self.temp.cleanup()

    def test_scheduler_rejects_split_database_contracts(self):
        other_db = Path(self.temp.name) / "other.sqlite3"
        other_ledger = EventLedger(other_db)
        with self.assertRaisesRegex(ValueError, "same SQLite database"):
            TaskScheduler(other_db, self.ledger, self.missions, owner_id="owner")
        with self.assertRaisesRegex(ValueError, "same SQLite database"):
            TaskScheduler(self.db, other_ledger, self.missions, owner_id="owner")

    def test_claim_requires_live_agent_session_inside_write_transaction(self):
        with self.assertRaises(PermissionError):
            self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1")
        self.assertEqual(self.scheduler.get("t1")["status"], "QUEUED")
        original = self.scheduler.runtime_sessions.verify
        observations = []
        def observed_verify(token, *, _connection=None):
            observations.append(_connection is not None and _connection.in_transaction)
            return original(token, _connection=_connection)
        self.scheduler.runtime_sessions.verify = observed_verify
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1",
            session_token="agent-session")
        self.assertEqual(claim["status"], "RUNNING")
        self.assertEqual(observations, [True])

    def test_revoked_agent_session_cannot_claim_task(self):
        self.scheduler.runtime_sessions.revoked.add("agent-session")
        with self.assertRaises(PermissionError):
            self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1",
                session_token="agent-session")
        self.assertEqual(self.scheduler.get("t1")["status"], "QUEUED")
        self.assertIsNone(self.scheduler.get("t1")["lease_owner"])

    def test_revoked_agent_session_cannot_renew_checkpoint_or_fail_lease(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1",
            session_token="agent-session")
        self.scheduler.runtime_sessions.revoked.add("agent-session")
        common = dict(task_id="t1", agent_id="agent-a", runtime_version="model:v1",
            lease_token=claim["lease_token"], session_token="agent-session")
        with self.assertRaises(PermissionError):
            self.scheduler.heartbeat(**common)
        with self.assertRaises(PermissionError):
            self.scheduler.checkpoint(**common, artifact_ref="artifact:revoked")
        with self.assertRaises(PermissionError):
            self.scheduler.fail(**common, error_code="provider_timeout")
        task = self.scheduler._get("t1", include_lease_token=True)
        self.assertEqual(task["status"], "RUNNING")
        self.assertEqual(task["lease_token"], claim["lease_token"])
        self.assertIsNone(task["checkpoint_ref"])
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_authenticated_owner_session_can_release_reconciliation_blocked_task(self):
        from wi.owner_auth import OwnerSessionAuthority
        auth = OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            self.db, owner_id="owner", ttl_seconds=300)
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET status='BLOCKED_RECONCILIATION',lease_owner=NULL,lease_expires_at=NULL WHERE task_id='t1'")
        result = self.scheduler.owner_release_after_reconciliation_authenticated(
            owner_sessions=auth, owner_session=auth.issue(), task_id="t1",
            decision="CANCEL", evidence_refs=["case:owner-reviewed"], uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        self.assertEqual(result["status"], "CANCELLED")

    def test_enqueue_rolls_back_when_audit_append_fails(self):
        original = self.ledger.append_in_transaction
        def fail_append(db, **kwargs):
            if kwargs.get("event_type") == "task.queued":
                raise OSError("audit unavailable")
            return original(db, **kwargs)
        self.ledger.append_in_transaction = fail_append
        with self.assertRaises(OSError):
            self.scheduler.enqueue(task_id="t-audit", mission_id="m1", title="Audit failure",
                department="whetzy", assigned_agent_id="agent-a", required_skill="engineering",
                payload={"compartment":"PUBLIC","risk_level":"R0","data_class":"PUBLIC","objective":"must not queue"}, actor_id="owner", actor_version="owner")
        self.assertFalse(self._task_exists("t-audit"))
        self.assertEqual(self.scheduler.get("t1")["status"], "QUEUED")

    def _task_exists(self, task_id):
        with sqlite3.connect(self.db) as db:
            return db.execute("SELECT 1 FROM task_queue WHERE task_id=?", (task_id,)).fetchone() is not None

    def test_two_concurrent_claimers_cannot_acquire_the_same_task_lease(self):
        barrier = threading.Barrier(2)
        outcomes = []
        errors = []
        lock = threading.Lock()

        def claim():
            try:
                barrier.wait(timeout=10)
                result = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
                with lock:
                    outcomes.append(result)
            except Exception as exc:
                with lock:
                    errors.append(exc)

        threads = [threading.Thread(target=claim) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=15)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(errors, [])
        acquired = [item for item in outcomes if item is not None]
        self.assertEqual(len(acquired), 1)
        self.assertEqual(sum(item is None for item in outcomes), 1)
        task = self.scheduler.get("t1")
        with sqlite3.connect(self.db) as db:
            persisted_lease = db.execute("SELECT lease_token FROM task_queue WHERE task_id='t1'").fetchone()[0]
        self.assertEqual(task["status"], "RUNNING")
        self.assertEqual(task["attempt_count"], 1)
        self.assertEqual(task["lease_owner"], "agent-a")
        self.assertEqual(persisted_lease, acquired[0]["lease_token"])
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_claim_rolls_back_lease_when_audit_append_fails(self):
        original = self.ledger.append_in_transaction
        def fail_append(db, **kwargs):
            if kwargs.get("event_type") == "task.lease.claimed":
                raise OSError("audit unavailable")
            return original(db, **kwargs)
        self.ledger.append_in_transaction = fail_append
        with self.assertRaises(OSError):
            self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        task = self.scheduler.get("t1")
        self.assertEqual(task["status"], "QUEUED")
        self.assertIsNone(task["lease_owner"])
        self.assertIsNone(task["lease_expires_at"])
        self.assertIsNone(task["last_error"])
        self.assertEqual(task["attempt_count"],0)
        self.ledger.append_in_transaction = original
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        self.assertEqual(claim["status"], "RUNNING")

    def test_heartbeat_rolls_back_extension_when_audit_append_fails(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        before = self.scheduler.get("t1")["lease_expires_at"]
        original = self.ledger.append_in_transaction
        def fail_append(db, **kwargs):
            if kwargs.get("event_type") == "task.lease.renewed":
                raise OSError("audit unavailable")
            return original(db, **kwargs)
        self.ledger.append_in_transaction = fail_append
        with self.assertRaises(OSError):
            self.scheduler.heartbeat(task_id="t1", agent_id="agent-a", runtime_version="model:v1", session_token="agent-session",
                lease_token=claim["lease_token"], lease_seconds=120)
        after = self.scheduler.get("t1")
        self.assertEqual(after["lease_expires_at"], before)
        self.assertEqual(after["status"], "RUNNING")

    def test_checkpoint_rolls_back_reference_when_audit_append_fails(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        original = self.ledger.append_in_transaction
        def fail_append(db, **kwargs):
            if kwargs.get("event_type") == "task.checkpoint.saved":
                raise OSError("audit unavailable")
            return original(db, **kwargs)
        self.ledger.append_in_transaction = fail_append
        with self.assertRaises(OSError):
            self.scheduler.checkpoint(task_id="t1", agent_id="agent-a", runtime_version="model:v1", session_token="agent-session",
                lease_token=claim["lease_token"], artifact_ref="artifact:must-not-persist")
        after = self.scheduler.get("t1")
        self.assertIsNone(after["checkpoint_ref"])
        self.assertIsNone(after["checkpoint_hash"])
        self.assertEqual(after["status"], "RUNNING")
    def _fail_ledger_event(self, event_type):
        original = self.ledger.append
        def fail_append(**kwargs):
            if kwargs.get("event_type") == event_type:
                raise OSError("audit unavailable")
            return original(**kwargs)
        self.ledger.append = fail_append
        return original

    def _fail_atomic_ledger_event(self, event_type):
        original = self.ledger.append_in_transaction
        def fail_append(db, **kwargs):
            if kwargs.get("event_type") == event_type:
                raise OSError("audit unavailable")
            return original(db, **kwargs)
        self.ledger.append_in_transaction = fail_append
        return original
    def test_submit_for_review_rolls_back_submission_and_task_when_audit_fails(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        original = self._fail_atomic_ledger_event("task.submitted_for_review")
        with self.assertRaises(OSError):
            self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="model:v1",
                lease_token=claim["lease_token"],artifact_ref="artifact:one",artifact_hash="a"*64,
                evidence_refs=["evidence:one"])
        task = self.scheduler._get("t1",include_lease_token=True)
        self.assertEqual(task["status"],"RUNNING")
        self.assertEqual(task["lease_token"],claim["lease_token"])
        self.assertEqual(task["checkpoint_ref"],None)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM task_submissions WHERE task_id='t1'").fetchone()[0],0)
        self.ledger.append_in_transaction = original


    def test_submit_for_review_requires_live_agent_session_inside_write_transaction(self):
        claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        original=self.scheduler.runtime_sessions.verify
        transaction_states=[]
        def revoked_verify(token,*,_connection=None):
            transaction_states.append(bool(_connection and _connection.in_transaction))
            if token=="agent-session":
                raise PermissionError("Agent session revoked before submission")
            return original(token,_connection=_connection)
        self.scheduler.runtime_sessions.verify=revoked_verify
        with self.assertRaisesRegex(PermissionError,"revoked before submission"):
            self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",
                agent_id="agent-a",runtime_version="model:v1",lease_token=claim["lease_token"],
                artifact_ref="artifact:revoked",artifact_hash="f"*64,evidence_refs=["evidence:revoked"])
        self.assertEqual(transaction_states,[True])
        self.assertEqual(self.scheduler.get("t1")["status"],"RUNNING")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM task_submissions WHERE task_id='t1'").fetchone()[0],0)

    def test_review_submission_rolls_back_both_records_when_audit_fails(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="model:v1",
            lease_token=claim["lease_token"],artifact_ref="artifact:one",artifact_hash="a"*64,
            evidence_refs=["evidence:one"])
        original = self._fail_atomic_ledger_event("task.independent_review.accept")
        with self.assertRaises(OSError):
            self.scheduler.review_submission(task_id="t1",reviewer_id="reviewer",reviewer_version="reviewer:v1",reviewer_session="reviewer-session",
                decision="ACCEPT",evidence_refs=["review:evidence"])
        self.assertEqual(self.scheduler.get("t1")["status"],"AWAITING_REVIEW")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT review_status FROM task_submissions WHERE task_id='t1'").fetchone()[0],"PENDING")
        self.ledger.append_in_transaction = original

    def test_task_author_cannot_certify_the_reviewer_for_the_same_task(self):
        claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="model:v1",
            lease_token=claim["lease_token"],artifact_ref="artifact:reviewer-conflict",
            artifact_hash="c"*64,evidence_refs=["evidence:submission"])
        with sqlite3.connect(self.db) as db:
            # The queue's current assignment may differ after submission; the artifact
            # author's identity remains the immutable task_submissions.agent_id.
            db.execute("UPDATE task_queue SET assigned_agent_id='agent-b' WHERE task_id='t1'")
            db.execute("UPDATE skill_assessments SET evaluator_id='agent-a' WHERE learner_id='reviewer'")
        with self.assertRaisesRegex(PermissionError,"Task author cannot independently review"):
            self.scheduler.review_submission(task_id="t1",
                reviewer_session="author-session",decision="ACCEPT",
                evidence_refs=["review:self-author"])
        with self.assertRaisesRegex(PermissionError,"qualification is missing|not independently assessed"):
            self.scheduler.review_submission(task_id="t1",
                reviewer_session="reviewer-session",decision="ACCEPT",
                evidence_refs=["review:evidence"])
        self.assertEqual(self.scheduler.get("t1")["status"],"AWAITING_REVIEW")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute(
                "SELECT review_status FROM task_submissions WHERE task_id='t1'").fetchone()[0],"PENDING")
        events=[event.event_type for event in self.ledger.list_events(aggregate_id="t1")]
        self.assertNotIn("task.independent_review.accept",events)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_reviewer_without_task_compartment_is_denied_before_acceptance(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="model:v1",
            lease_token=claim["lease_token"],artifact_ref="artifact:restricted-review",
            artifact_hash="b"*64,evidence_refs=["evidence:submission"])
        with self.assertRaisesRegex(PermissionError,"clearance or compartment"):
            self.scheduler.review_submission(task_id="t1",
                reviewer_session="no-compartment-reviewer-session",
                decision="ACCEPT",evidence_refs=["review:evidence"])
        self.assertEqual(self.scheduler.get("t1")["status"],"AWAITING_REVIEW")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute(
                "SELECT review_status FROM task_submissions WHERE task_id='t1'").fetchone()[0],"PENDING")
        events=[event.event_type for event in self.ledger.list_events(aggregate_id="t1")]
        self.assertNotIn("task.independent_review.accept",events)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_task_author_cannot_certify_final_acceptance_evaluator(self):
        claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE skill_assessments SET evaluator_id='agent-a' WHERE learner_id='reviewer'")
        with self.assertRaisesRegex(PermissionError,"qualification is missing|not independently assessed"):
            self.scheduler.complete(task_id="t1",agent_id="agent-a",runtime_version="model:v1",
                lease_token=claim["lease_token"],evaluator_session="reviewer-session",
                evidence_refs=["acceptance:evidence"],acceptance_passed=True)
        task=self.scheduler._get("t1",include_lease_token=True)
        self.assertEqual(task["status"],"RUNNING")
        self.assertEqual(task["lease_token"],claim["lease_token"])
        self.assertEqual(task["lease_owner"],"agent-a")
        events=[event.event_type for event in self.ledger.list_events(aggregate_id="t1")]
        self.assertNotIn("task.accepted",events)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_final_acceptance_rejects_evaluator_without_task_compartment(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with self.assertRaisesRegex(PermissionError,"clearance or compartment"):
            self.scheduler.complete(task_id="t1",agent_id="agent-a",runtime_version="model:v1",
                lease_token=claim["lease_token"],
                evaluator_session="no-compartment-reviewer-session",
                evidence_refs=["acceptance:evidence"],acceptance_passed=True)
        task=self.scheduler._get("t1",include_lease_token=True)
        self.assertEqual(task["status"],"RUNNING")
        self.assertEqual(task["lease_token"],claim["lease_token"])
        self.assertEqual(task["lease_owner"],"agent-a")
        events=[event.event_type for event in self.ledger.list_events(aggregate_id="t1")]
        self.assertNotIn("task.accepted",events)
        self.assertEqual(self.ledger.verify_chain(),(True,None))

    def test_complete_rolls_back_terminal_state_when_audit_fails(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_runs(
                run_id TEXT PRIMARY KEY,task_id TEXT NOT NULL,agent_id TEXT NOT NULL,
                provider TEXT NOT NULL,model_id TEXT NOT NULL,status TEXT NOT NULL,
                artifact_ref TEXT NOT NULL,artifact_hash TEXT NOT NULL,created_at TEXT NOT NULL)""")
            db.execute("INSERT INTO runtime_runs VALUES(?,?,?,?,?,?,?,?,?)",
                ("run-test","t1","agent-a","local","test","RUNNING","artifact:test","a"*64,"2026-11-29T00:00:00Z"))
        original = self._fail_atomic_ledger_event("task.accepted")
        with self.assertRaises(OSError):
            self.scheduler.complete(task_id="t1",agent_id="agent-a",runtime_version="model:v1",
                lease_token=claim["lease_token"],evaluator_id="reviewer",evaluator_version="reviewer:v1",evaluator_session="reviewer-session",
                evidence_refs=["acceptance:evidence"],acceptance_passed=True)
        task = self.scheduler._get("t1",include_lease_token=True)
        self.assertEqual(task["status"],"RUNNING")
        self.assertEqual(task["lease_token"],claim["lease_token"])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute(
                "SELECT status FROM runtime_runs WHERE run_id='run-test'").fetchone()[0], "RUNNING")
        self.ledger.append_in_transaction = original

    def test_fail_rolls_back_retry_transition_when_audit_fails(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        original = self._fail_atomic_ledger_event("task.failed")
        with self.assertRaises(OSError):
            self.scheduler.fail(task_id="t1",agent_id="agent-a",runtime_version="model:v1", session_token="agent-session",
                lease_token=claim["lease_token"],error_code="transient")
        task = self.scheduler._get("t1",include_lease_token=True)
        self.assertEqual(task["status"],"RUNNING")
        self.assertEqual(task["lease_token"],claim["lease_token"])
        self.ledger.append_in_transaction = original

    def test_cancel_rolls_back_and_preserves_active_lease_when_audit_fails(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        original = self._fail_atomic_ledger_event("task.cancelled")
        with self.assertRaises(OSError):
            self.scheduler.cancel(task_id="t1",owner_id="owner",owner_sessions=self.owner_sessions,owner_session=self.owner_session,reason_code="owner_cancelled")
        task = self.scheduler._get("t1",include_lease_token=True)
        self.assertEqual(task["status"],"RUNNING")
        self.assertEqual(task["lease_token"],claim["lease_token"])
        self.ledger.append_in_transaction = original
    def test_reap_expired_restores_lease_when_audit_append_fails(self):
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        original = self._fail_atomic_ledger_event("task.lease.expired")
        with self.assertRaises(OSError):
            self.scheduler.reap_expired()
        task = self.scheduler._get("t1",include_lease_token=True)
        self.assertEqual(task["status"],"RUNNING")
        self.assertEqual(task["lease_token"],claim["lease_token"])
        self.ledger.append_in_transaction = original

    def test_owner_reconciliation_rejects_missing_live_session(self):
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET status='BLOCKED_RECONCILIATION',lease_owner=NULL,lease_expires_at=NULL WHERE task_id='t1'")
        with self.assertRaises(PermissionError):
            self.scheduler.owner_release_after_reconciliation(
                task_id="t1", owner_id="owner", owner_sessions=None, owner_session=None,
                decision="CANCEL", evidence_refs=["case:unauthenticated"],
                uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        self.assertEqual(self.scheduler.get("t1")["status"], "BLOCKED_RECONCILIATION")

    def test_owner_reconciliation_restores_blocked_state_when_audit_fails(self):
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET status='BLOCKED_RECONCILIATION',last_error='needs_review' WHERE task_id='t1'")
        original = self._fail_atomic_ledger_event("task.reconciliation.owner_cancelled")
        with self.assertRaises(OSError):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1",owner_id="owner",
                decision="CANCEL",evidence_refs=["reconciliation:reviewed"],
                uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        task = self.scheduler.get("t1")
        self.assertEqual(task["status"],"BLOCKED_RECONCILIATION")
        self.assertEqual(task["last_error"],"needs_review")
        self.assertEqual(task["evidence_refs"],[])
        self.ledger.append_in_transaction = original
    def test_concurrent_claimers_cannot_obtain_duplicate_leases(self):
        barrier = threading.Barrier(2)
        results = []
        errors = []
        def claim():
            try:
                barrier.wait(timeout=5)
                results.append(self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:concurrent", session_token="agent-session-concurrent"))
            except Exception as exc:
                errors.append(exc)
        workers = [threading.Thread(target=claim) for _ in range(2)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=10)
        self.assertFalse(any(worker.is_alive() for worker in workers))
        self.assertEqual(errors,[])
        leases = [item for item in results if item is not None]
        self.assertEqual(len(leases),1)
        self.assertEqual(self.scheduler.get("t1")["attempt_count"],1)
        self.assertEqual(self.scheduler.get("t1")["status"],"RUNNING")
    def test_claim_checkpoint_heartbeat_and_independent_completion(self):
        self.assertIsNone(self.scheduler.claim_next(agent_id="agent-b", runtime_version="model:v1", session_token="agent-b-session"))
        task = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        self.assertEqual(task["status"], "RUNNING")
        checkpoint = self.scheduler.checkpoint(task_id="t1", agent_id="agent-a",
                                               runtime_version="model:v1", session_token="agent-session", lease_token=task["lease_token"],
                                               artifact_ref="artifact:checkpoint-1")
        self.assertTrue(checkpoint["checkpoint_hash"])
        renewed = self.scheduler.heartbeat(task_id="t1", agent_id="agent-a",
                                           runtime_version="model:v1", session_token="agent-session", lease_token=task["lease_token"],
                                           lease_seconds=90)
        self.assertEqual(renewed["lease_owner"], "agent-a")
        with self.assertRaises(PermissionError):
            self.scheduler.complete(task_id="t1", agent_id="agent-a",
                                    runtime_version="model:v1", lease_token=task["lease_token"], evaluator_id="agent-a",
                                    evaluator_version="model:v1", evaluator_session="author-session",
                                    evidence_refs=["test:1"], acceptance_passed=True)
        completed = self.scheduler.complete(task_id="t1", agent_id="agent-a",
                                            runtime_version="model:v1", lease_token=task["lease_token"], evaluator_id="auditor",
                                            evaluator_version="reviewer:v1", evaluator_session="auditor-session", evidence_refs=["test:1"],
                                            acceptance_passed=True)
        self.assertEqual(completed["status"], "COMPLETED")
        self.assertIsNone(completed["lease_owner"])

    def test_retry_budget_is_bounded(self):
        first_claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        first = self.scheduler.fail(task_id="t1", agent_id="agent-a",
                                     runtime_version="model:v1", session_token="agent-session", lease_token=first_claim["lease_token"],
                                     error_code="transient_error")
        self.assertEqual(first["status"], "QUEUED")
        self.assertIsNotNone(first["next_attempt_at"])
        self.assertIsNone(self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v2", session_token="agent-session-v2"))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET next_attempt_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        second_claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v2", session_token="agent-session-v2")
        second = self.scheduler.fail(task_id="t1", agent_id="agent-a",
                                      runtime_version="model:v2", session_token="agent-session-v2", lease_token=second_claim["lease_token"],
                                      error_code="transient_error")
        self.assertEqual(second["status"], "FAILED")
        self.assertIsNone(self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v2", session_token="agent-session-v2"))

    def test_non_retryable_errors_fail_and_unknown_errors_require_owner_reconciliation(self):
        claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        failed=self.scheduler.fail(task_id="t1",agent_id="agent-a",runtime_version="model:v1", session_token="agent-session",
            lease_token=claim["lease_token"],error_code="runtime_denied")
        self.assertEqual(failed["status"],"FAILED")
        self.scheduler.enqueue(task_id="t2",mission_id="m1",title="Unknown failure",
            department="whetzy",assigned_agent_id="agent-a",required_skill="engineering",
            payload={"compartment":"PUBLIC","risk_level":"R0","data_class":"PUBLIC","objective":"test unknown failure"},actor_id="owner",actor_version="owner")
        claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        blocked=self.scheduler.fail(task_id="t2",agent_id="agent-a",runtime_version="model:v1", session_token="agent-session",
            lease_token=claim["lease_token"],error_code="unclassified_error")
        self.assertEqual(blocked["status"],"BLOCKED_RECONCILIATION")
        self.assertEqual(blocked["next_attempt_at"],None)

    def test_provider_uncertain_outcomes_are_never_scheduled_for_retry(self):
        for task_id,error_code in (
            ("t1","provider_outcome_unknown"),
            ("t2","provider_result_uncommitted"),
        ):
            if task_id=="t2":
                self.scheduler.enqueue(task_id="t2",mission_id="m1",title="Uncommitted provider result",
                    department="whetzy",assigned_agent_id="agent-a",required_skill="engineering",
                    payload={"compartment":"PUBLIC","risk_level":"R0","data_class":"PUBLIC","objective":"test uncertain result"},
                    actor_id="owner",actor_version="owner")
            claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
            self.assertEqual(claim["task_id"],task_id)
            blocked=self.scheduler.fail(task_id=task_id,agent_id="agent-a",runtime_version="model:v1", session_token="agent-session",
                lease_token=claim["lease_token"],error_code=error_code)
            self.assertEqual(blocked["status"],"BLOCKED_RECONCILIATION")
            self.assertEqual(blocked["last_error"],error_code)
            self.assertIsNone(blocked["next_attempt_at"])
            self.assertIsNone(self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v2", session_token="agent-session-v2"))

    def test_retry_backoff_blocks_claims_until_due_time(self):
        claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        retried=self.scheduler.fail(task_id="t1",agent_id="agent-a",runtime_version="model:v1", session_token="agent-session",
            lease_token=claim["lease_token"],error_code="provider_timeout")
        self.assertEqual(retried["status"],"QUEUED")
        self.assertIsNone(self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v2", session_token="agent-session-v2"))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET next_attempt_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        self.assertIsNotNone(self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v2", session_token="agent-session-v2"))

    def test_expired_lease_is_recovered_and_attempt_limit_applies(self):
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        recovered = self.scheduler.reap_expired()
        self.assertEqual(recovered[0]["status"], "BLOCKED_RECONCILIATION")
        self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="owner",
            decision="REQUEUE_AFTER_RECONCILIATION", evidence_refs=["review:attempt-1"],
            uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v2", session_token="agent-session-v2")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        recovered = self.scheduler.reap_expired()
        self.assertEqual(recovered[0]["status"], "BLOCKED_RECONCILIATION")
        with self.assertRaises(ValueError):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="owner",
                decision="REQUEUE_AFTER_RECONCILIATION", evidence_refs=["review:attempt-2"],
                uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")

    def test_expired_lease_with_uncertain_tool_action_is_blocked_for_reconciliation(self):
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE runtime_action_requests(
                agent_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,
                mission_id TEXT,status TEXT NOT NULL,result_json TEXT,created_at TEXT NOT NULL,completed_at TEXT,
                PRIMARY KEY(agent_id,idempotency_key))""")
            db.execute("""INSERT INTO runtime_action_requests
                (agent_id,idempotency_key,request_hash,mission_id,status,created_at)
                VALUES('agent-a','uncertain-01','hash','m1','UNCERTAIN','now')""")
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        recovered = self.scheduler.reap_expired()
        self.assertEqual(recovered[0]["status"], "BLOCKED_RECONCILIATION")
        self.assertEqual(recovered[0]["last_error"], "action_reconciliation_required")
        self.assertIsNone(self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v2", session_token="agent-session-v2"))

    def test_only_owner_can_release_reconciliation_blocked_task(self):
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET status='BLOCKED_RECONCILIATION',lease_owner=NULL,lease_expires_at=NULL WHERE task_id='t1'")
        with self.assertRaises(PermissionError):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="agent-a",
                decision="CANCEL", evidence_refs=["case:reviewed"], uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        self.assertEqual(self.scheduler.get("t1")["status"], "BLOCKED_RECONCILIATION")

    def test_owner_may_cancel_blocked_task_with_evidence(self):
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET status='BLOCKED_RECONCILIATION',lease_owner=NULL,lease_expires_at=NULL WHERE task_id='t1'")
        result = self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="owner",
            decision="CANCEL", evidence_refs=["case:closed"], uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        self.assertEqual(result["status"], "CANCELLED")
        self.assertIn("case:closed", result["evidence_refs"])

    def test_requeue_requires_all_mission_actions_terminal_and_is_explicit(self):
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE runtime_action_requests(
                agent_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,
                mission_id TEXT,status TEXT NOT NULL,result_json TEXT,created_at TEXT NOT NULL,
                completed_at TEXT,PRIMARY KEY(agent_id,idempotency_key))""")
            db.execute("""INSERT INTO runtime_action_requests
                (agent_id,idempotency_key,request_hash,mission_id,status,created_at)
                VALUES('agent-a','uncertain-01','hash','m1','UNCERTAIN','now')""")
            db.execute("UPDATE task_queue SET status='BLOCKED_RECONCILIATION',lease_owner=NULL,lease_expires_at=NULL WHERE task_id='t1'")
        with self.assertRaises(ValueError):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="owner",
                decision="REQUEUE_AFTER_RECONCILIATION", evidence_refs=["provider:checked"], uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE runtime_action_requests SET status='RECONCILED_NOT_EXECUTED' WHERE idempotency_key='uncertain-01'")
        result = self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="owner",
            decision="REQUEUE_AFTER_RECONCILIATION", evidence_refs=["provider:confirmed-not-executed"], uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        self.assertEqual(result["status"], "QUEUED")
        self.assertIn("provider:confirmed-not-executed", result["evidence_refs"])
        # Releasing the queue does not execute a model or tool.
        self.assertEqual(result["attempt_count"], 1)

    def test_requeue_rejects_missing_evidence_and_exhausted_attempts(self):
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET status='BLOCKED_RECONCILIATION',attempt_count=max_attempts,lease_owner=NULL,lease_expires_at=NULL WHERE task_id='t1'")
        with self.assertRaises(ValueError):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="owner",
                decision="REQUEUE_AFTER_RECONCILIATION", evidence_refs=[], uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        with self.assertRaises(ValueError):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="owner",
                decision="REQUEUE_AFTER_RECONCILIATION", evidence_refs=["review:complete"], uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        self.assertEqual(self.scheduler.get("t1")["status"], "BLOCKED_RECONCILIATION")

    def test_cancel_rejects_missing_live_owner_session(self):
        with self.assertRaises(PermissionError):
            self.scheduler.cancel(task_id="t1", owner_id="owner",
                owner_sessions=None, owner_session=None, reason_code="owner_stop")
        self.assertEqual(self.scheduler.get("t1")["status"], "QUEUED")

    def test_owner_cancellation_and_lease_ownership_are_enforced(self):
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with self.assertRaises(PermissionError):
            self.scheduler.cancel(task_id="t1", owner_id="agent-a", owner_sessions=self.owner_sessions,owner_session=self.owner_session,reason_code="stop")
        cancelled = self.scheduler.cancel(task_id="t1", owner_id="owner", owner_sessions=self.owner_sessions,owner_session=self.owner_session,reason_code="owner_stop")
        self.assertEqual(cancelled["status"], "CANCELLED")

    def test_secret_payloads_and_unapproved_missions_are_rejected(self):
        with self.assertRaises(ValueError):
            self.scheduler.enqueue(task_id="secret", mission_id="m1", title="Secret",
                                    department="whetzy", assigned_agent_id="agent-a",
                                    required_skill="engineering", payload={"nested": {"api_key": "x"}},
                                    actor_id="owner", actor_version="owner")
        self.missions.create(mission_id="m2", title="Approval required", department="whetzy",
                             acceptance=["review"], created_by="owner")
        self.missions.transition("m2", "PLANNED", actor_id="owner")
        with self.assertRaises(PermissionError):
            self.missions.transition("m2", "QUEUED", actor_id="owner")
        with self.assertRaises(PermissionError):
            self.scheduler.enqueue(task_id="t2", mission_id="m2", title="Should not queue",
                                   department="whetzy", assigned_agent_id="agent-a",
                                   required_skill="engineering", payload={"compartment":"PUBLIC","risk_level":"R0","data_class":"PUBLIC"},
                                   actor_id="owner", actor_version="owner")

    def test_stale_worker_lease_token_is_fenced_after_reclaim(self):
        first = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        self.assertNotIn("lease_token", self.scheduler.get("t1"))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        self.scheduler.reap_expired()
        self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="owner",
            decision="REQUEUE_AFTER_RECONCILIATION", evidence_refs=["review:stale-lease"],
            uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        second = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v2", session_token="agent-session-v2")
        self.assertNotEqual(first["lease_token"], second["lease_token"])
        with self.assertRaises(PermissionError):
            self.scheduler.heartbeat(task_id="t1", agent_id="agent-a",
                runtime_version="model:v1", session_token="agent-session", lease_token=first["lease_token"])
        with self.assertRaises(PermissionError):
            self.scheduler.checkpoint(task_id="t1", agent_id="agent-a",
                runtime_version="model:v1", session_token="agent-session", lease_token=first["lease_token"],
                artifact_ref="artifact:stale")
        with self.assertRaises(PermissionError):
            self.scheduler.fail(task_id="t1", agent_id="agent-a",
                runtime_version="model:v1", session_token="agent-session", lease_token=first["lease_token"],
                error_code="stale_attempt")
        renewed = self.scheduler.heartbeat(task_id="t1", agent_id="agent-a",
            runtime_version="model:v2", session_token="agent-session-v2", lease_token=second["lease_token"])
        self.assertEqual(renewed["status"], "RUNNING")

    def test_expired_lease_reconciliation_is_idempotent_and_evidence_immutable(self):
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        expired = self.scheduler.reap_expired()
        self.assertEqual(expired[0]["status"], "BLOCKED_RECONCILIATION")
        decision = dict(task_id="t1", owner_id="owner", decision="CANCEL",
            evidence_refs=["incident:reviewed"],
            uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        first = self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, **decision)
        second = self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, **decision)
        self.assertEqual(first["status"], "CANCELLED")
        self.assertEqual(second["status"], "CANCELLED")
        with self.assertRaises(ValueError):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, **(decision | {
                "evidence_refs":["incident:changed"]}))
        with sqlite3.connect(self.db) as db:
            count = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='task.reconciliation.owner_cancelled' AND aggregate_id='t1'""").fetchone()[0]
        self.assertEqual(count, 1)

    def test_expired_lease_cannot_be_replayed_without_explicit_hold(self):
        self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE task_queue SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id='t1'")
        self.scheduler.reap_expired()
        with self.assertRaises(ValueError):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, task_id="t1", owner_id="owner",
                decision="REQUEUE_AFTER_RECONCILIATION", evidence_refs=["review:1"])
        self.assertEqual(self.scheduler.get("t1")["status"], "BLOCKED_RECONCILIATION")

    def test_dependent_task_is_not_claimed_until_every_prerequisite_is_accepted(self):
        self.scheduler.enqueue(task_id="t2",mission_id="m1",title="Write integration",
            department="whetzy",assigned_agent_id="agent-a",required_skill="engineering",
            payload={"compartment":"PUBLIC","risk_level":"R0","data_class":"PUBLIC","objective":"write integration"},depends_on=["t1"],
            actor_id="owner",actor_version="owner")
        first=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        self.assertEqual(first["task_id"],"t1")
        self.assertEqual(self.scheduler.get("t2")["depends_on"],["t1"])
        self.assertIsNone(self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session"))
        self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="model:v1",
            lease_token=first["lease_token"],artifact_ref="artifact:t1",artifact_hash="a"*64,
            evidence_refs=["evidence:t1"])
        self.scheduler.review_submission(task_id="t1",reviewer_id="independent-reviewer",
            reviewer_version="reviewer:v1",reviewer_session="independent-reviewer-session",decision="ACCEPT",evidence_refs=["review:t1"])
        second=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        self.assertEqual(second["task_id"],"t2")

    def test_enqueue_rejects_missing_or_cross_mission_dependencies(self):
        with self.assertRaisesRegex(ValueError,"same mission"):
            self.scheduler.enqueue(task_id="t-missing-dep",mission_id="m1",title="Invalid dependency",
                department="whetzy",assigned_agent_id="agent-a",required_skill="engineering",
                payload={"compartment":"PUBLIC","risk_level":"R0","data_class":"PUBLIC","objective":"invalid"},depends_on=["not-present"],
                actor_id="owner",actor_version="owner")
        with self.assertRaisesRegex(ValueError,"unique task IDs"):
            self.scheduler.enqueue(task_id="t-duplicate-dep",mission_id="m1",title="Duplicate dependency",
                department="whetzy",assigned_agent_id="agent-a",required_skill="engineering",
                payload={"compartment":"PUBLIC","risk_level":"R0","data_class":"PUBLIC","objective":"invalid"},depends_on=["t1","t1"],
                actor_id="owner",actor_version="owner")

    def test_production_review_rejects_spoofed_identity_and_requires_live_qualified_session(self):
        from types import SimpleNamespace
        class Sessions:
            def verify(self, token, *, _connection=None):
                if token == "agent-session":
                    return ({}, SimpleNamespace(agent_id="agent-a",runtime_version="model:v1",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)))
                if token != "signed-reviewer-session":
                    raise PermissionError("invalid session")
                return ({"nonce":"live"}, SimpleNamespace(agent_id="reviewer-b",
                    runtime_version="reviewer:v1", departments=("whetzy",),
                    skills=("audit","independent-review"),clearance_level="C0",
                    compartments=("PUBLIC",)))
        self.scheduler.runtime_sessions = Sessions()
        self.scheduler.runtime_sessions.database = str(self.db)
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS skill_assessments(
                assessment_id TEXT PRIMARY KEY, learner_id TEXT NOT NULL, skill_id TEXT NOT NULL,
                evaluator_id TEXT NOT NULL, rubric_version TEXT NOT NULL, score REAL NOT NULL,
                sample_size INTEGER NOT NULL, evidence_ref TEXT NOT NULL, runtime_version TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            db.execute("INSERT INTO skill_assessments VALUES(?,?,?,?,?,?,?,?,?,datetime('now'))",
                ("assess-1","reviewer-b","audit","owner","rubric:v1",0.95,5,
                 "evidence:independent-reviewer","reviewer:v1"))
        claim = self.scheduler.claim_next(agent_id="agent-a", runtime_version="model:v1", session_token="agent-session")
        self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="model:v1",
            lease_token=claim["lease_token"],artifact_ref="artifact:review",artifact_hash="b"*64,
            evidence_refs=["evidence:submission"])
        with self.assertRaisesRegex(PermissionError,"live authenticated"):
            self.scheduler.review_submission(task_id="t1",reviewer_id="reviewer-b",
                reviewer_version="reviewer:v1",decision="ACCEPT",evidence_refs=["review:evidence"])
        with self.assertRaisesRegex(PermissionError,"does not match"):
            self.scheduler.review_submission(task_id="t1",reviewer_id="spoofed",
                reviewer_version="reviewer:v1",reviewer_session="signed-reviewer-session",
                decision="ACCEPT",evidence_refs=["review:evidence"])
        result = self.scheduler.review_submission(task_id="t1",reviewer_session="signed-reviewer-session",
            decision="ACCEPT",evidence_refs=["review:evidence"])
        self.assertEqual(result["status"],"COMPLETED")
        with sqlite3.connect(self.db) as db:
            event = db.execute("""SELECT actor_id,actor_version FROM ledger_events
                WHERE event_type='task.independent_review.accept' AND aggregate_id='t1'""").fetchone()
        self.assertEqual(event,("reviewer-b","reviewer:v1"))
        review_events=[item for item in self.ledger.list_events(aggregate_id="t1")
            if item.event_type=="task.independent_review.accept"]
        self.assertEqual(len(review_events),1)
        clearance=review_events[0].payload["reviewer_qualification"]["clearance"]
        self.assertEqual(clearance,{
            "required_clearance":"C0","effective_clearance":"C0",
            "compartment":"PUBLIC","risk":"R0","data_class":"PUBLIC"})

    def test_production_completion_requires_qualified_session_and_rejects_author(self):
        from types import SimpleNamespace
        class Sessions:
            def verify(self, token, *, _connection=None):
                if token in {"author-session","agent-session"}:
                    return ({}, SimpleNamespace(agent_id="agent-a",runtime_version="agent:v1",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)))
                if token == "reviewer-session":
                    return ({}, SimpleNamespace(agent_id="reviewer-b",runtime_version="reviewer:v1",
                        departments=("whetzy",),skills=("audit","independent-review"),
                        clearance_level="C0",compartments=("PUBLIC",)))
                raise PermissionError("invalid session")
        self.scheduler.runtime_sessions = Sessions()
        self.scheduler.runtime_sessions.database = str(self.db)
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS skill_assessments(
                assessment_id TEXT PRIMARY KEY, learner_id TEXT NOT NULL, skill_id TEXT NOT NULL,
                evaluator_id TEXT NOT NULL, rubric_version TEXT NOT NULL, score REAL NOT NULL,
                sample_size INTEGER NOT NULL, evidence_ref TEXT NOT NULL, runtime_version TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            db.execute("INSERT INTO skill_assessments VALUES(?,?,?,?,?,?,?,?,?,datetime('now'))",
                ("assess-2","reviewer-b","audit","owner","rubric:v1",0.95,5,
                 "evidence:independent-reviewer","reviewer:v1"))
        claim = self.scheduler.claim_next(agent_id="agent-a",runtime_version="agent:v1", session_token="agent-session")
        with self.assertRaisesRegex(PermissionError,"author cannot"):
            self.scheduler.complete(task_id="t1",agent_id="agent-a",runtime_version="agent:v1",
                lease_token=claim["lease_token"],evaluator_session="author-session",
                evidence_refs=["acceptance:evidence"],acceptance_passed=True)
        result = self.scheduler.complete(task_id="t1",agent_id="agent-a",runtime_version="agent:v1",
            lease_token=claim["lease_token"],evaluator_session="reviewer-session",
            evidence_refs=["acceptance:evidence"],acceptance_passed=True)
        self.assertEqual(result["status"],"COMPLETED")

    def test_production_review_rejects_unqualified_reviewer(self):
        from types import SimpleNamespace
        class Sessions:
            def verify(self, token, *, _connection=None):
                if token == "agent-session":
                    return ({}, SimpleNamespace(agent_id="agent-a",runtime_version="agent:v1",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)))
                return ({}, SimpleNamespace(agent_id="reviewer-b",runtime_version="reviewer:v1",
                    departments=("whetzy",),skills=("audit","independent-review"),
                    clearance_level="C0",compartments=("PUBLIC",)))
        self.scheduler.runtime_sessions = Sessions()
        self.scheduler.runtime_sessions.database = str(self.db)
        claim = self.scheduler.claim_next(agent_id="agent-a",runtime_version="agent:v1", session_token="agent-session")
        self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="agent:v1",
            lease_token=claim["lease_token"],artifact_ref="artifact:unqualified",artifact_hash="c"*64,
            evidence_refs=["evidence:submission"])
        with self.assertRaisesRegex(PermissionError,"qualification is missing"):
            self.scheduler.review_submission(task_id="t1",reviewer_session="any-session",
                decision="ACCEPT",evidence_refs=["review:evidence"])

    def test_staled_reviewer_skill_blocks_independent_acceptance(self):
        claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="model:v1",
            lease_token=claim["lease_token"],artifact_ref="artifact:reviewer-stale",
            artifact_hash="e"*64,evidence_refs=["evidence:submission"])
        self.ledger.append(actor_id="owner",actor_version="owner",domain="ACADEMY",
            event_type="career.skill.staled",aggregate_id="reviewer",correlation_id="reviewer",
            payload={"skill_id":"audit","reason_ref":"review:reviewer-skill-stale"})
        with self.assertRaisesRegex(PermissionError,"qualification is missing, stale"):
            self.scheduler.review_submission(task_id="t1",reviewer_session="reviewer-session",
                decision="ACCEPT",evidence_refs=["review:evidence"])
        self.assertEqual(self.scheduler.get("t1")["status"],"AWAITING_REVIEW")
        with sqlite3.connect(self.db) as db:
            status=db.execute("SELECT review_status FROM task_submissions WHERE task_id='t1'").fetchone()[0]
        self.assertEqual(status,"PENDING")
        events=self.ledger.list_events(aggregate_id="t1")
        self.assertFalse(any(event.event_type=="task.independent_review.accept" for event in events))

    def test_reviewer_uses_an_alternate_currently_qualified_review_skill(self):
        self.scheduler.knowledge_registry.record_assessment(
            assessment_id="reviewer-independent-review-current",learner_id="reviewer",
            skill_id="independent-review",evaluator_id="owner",rubric_version="review-rubric:v2",
            score=0.93,sample_size=6,evidence_ref="artifact:reviewer-independent-review",
            runtime_version="reviewer:v1",actor_id="owner")
        claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="model:v1", session_token="agent-session")
        self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="model:v1",
            lease_token=claim["lease_token"],artifact_ref="artifact:reviewer-alt-skill",
            artifact_hash="f"*64,evidence_refs=["evidence:submission"])
        self.ledger.append(actor_id="owner",actor_version="owner",domain="ACADEMY",
            event_type="career.skill.staled",aggregate_id="reviewer",correlation_id="reviewer",
            payload={"skill_id":"audit","reason_ref":"review:audit-expired"})
        result=self.scheduler.review_submission(task_id="t1",reviewer_session="reviewer-session",
            decision="ACCEPT",evidence_refs=["review:accepted"])
        self.assertEqual(result["status"],"COMPLETED")
        events=[event for event in self.ledger.list_events(aggregate_id="t1")
            if event.event_type=="task.independent_review.accept"]
        self.assertEqual(len(events),1)
        self.assertEqual(events[0].payload["reviewer_qualification"]["skill_id"],"independent-review")
        self.assertEqual(events[0].payload["reviewer_qualification"]["assessment_id"],
            "reviewer-independent-review-current")

    def test_reviewer_qualification_must_match_current_runtime_version(self):
        from types import SimpleNamespace
        class Sessions:
            def verify(self, token, *, _connection=None):
                if token == "agent-session":
                    return ({}, SimpleNamespace(agent_id="agent-a",runtime_version="agent:v1",
                        departments=("whetzy",),skills=("engineering",),
                        clearance_level="C0",compartments=("PUBLIC",)))
                return ({}, SimpleNamespace(agent_id="reviewer",runtime_version="reviewer:v2",
                    departments=("whetzy",),skills=("audit","independent-review"),
                    clearance_level="C0",compartments=("PUBLIC",)))
        self.scheduler.runtime_sessions=Sessions()
        self.scheduler.runtime_sessions.database=str(self.db)
        claim=self.scheduler.claim_next(agent_id="agent-a",runtime_version="agent:v1", session_token="agent-session")
        self.scheduler.submit_for_review(session_token="agent-session",task_id="t1",agent_id="agent-a",runtime_version="agent:v1",
            lease_token=claim["lease_token"],artifact_ref="artifact:stale-review",
            artifact_hash="d"*64,evidence_refs=["evidence:submission"])
        with self.assertRaisesRegex(PermissionError,"version-mismatched"):
            self.scheduler.review_submission(task_id="t1",reviewer_session="reviewer-v2-session",
                decision="ACCEPT",evidence_refs=["review:evidence"])

    def test_enqueue_rechecks_persisted_parent_mission_inside_write_transaction(self):
        from types import SimpleNamespace
        original_get = self.missions.get
        self.missions.get = lambda mission_id: SimpleNamespace(status="QUEUED")
        try:
            with sqlite3.connect(self.db) as db:
                db.execute("UPDATE missions SET status='CANCELLED' WHERE mission_id='m1'")
            with self.assertRaisesRegex(PermissionError, "must still be QUEUED"):
                self.scheduler.enqueue(task_id="t-stale-parent", mission_id="m1",
                    title="Must not queue", department="whetzy", assigned_agent_id="agent-a",
                    required_skill="engineering",
                    payload={"compartment":"PUBLIC","risk_level":"R0","data_class":"PUBLIC",
                             "objective":"reject stale parent state"},
                    actor_id="owner", actor_version="owner")
            self.assertFalse(self._task_exists("t-stale-parent"))
        finally:
            self.missions.get = original_get

    def test_owner_requeue_requires_primary_and_auxiliary_budget_reconciliation(self):
        with sqlite3.connect(self.db) as db:
            db.execute("""UPDATE task_queue SET status='BLOCKED_RECONCILIATION',
                lease_owner=NULL,lease_expires_at=NULL,lease_token=NULL WHERE task_id='t1'""")
            db.execute("""CREATE TABLE resource_budget_reservations(
                request_id TEXT PRIMARY KEY, task_id TEXT NOT NULL, status TEXT NOT NULL)""")
            db.execute("""CREATE TABLE resource_dimension_reservations(
                request_id TEXT PRIMARY KEY, correlation_id TEXT NOT NULL, status TEXT NOT NULL)""")
            db.execute("INSERT INTO resource_budget_reservations VALUES('primary-1','t1','RESERVED')")
            db.execute("INSERT INTO resource_dimension_reservations VALUES('aux-1','m1','SETTLED')")
        kwargs = dict(task_id="t1", owner_id="owner", decision="REQUEUE_AFTER_RECONCILIATION",
            evidence_refs=["owner-review:primary"], uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        with self.assertRaisesRegex(ValueError, "outstanding primary"):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, **kwargs)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_budget_reservations SET status='SETTLED' WHERE request_id='primary-1'")
            db.execute("UPDATE resource_dimension_reservations SET status='RESERVED' WHERE request_id='aux-1'")
        with self.assertRaisesRegex(ValueError, "outstanding auxiliary"):
            self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, **kwargs)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_dimension_reservations SET status='SETTLED' WHERE request_id='aux-1'")
        result = self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, **kwargs)
        self.assertEqual(result["status"], "QUEUED")
        self.assertFalse(result.get("automatic_replay", True))

    def test_authenticated_requeue_checks_owner_revocation_inside_transition_transaction(self):
        from wi.owner_auth import OwnerAuthenticationError, OwnerSessionAuthority
        with sqlite3.connect(self.db) as db:
            db.execute("""UPDATE task_queue SET status='BLOCKED_RECONCILIATION',
                lease_owner=NULL,lease_expires_at=NULL,lease_token=NULL WHERE task_id='t1'""")
        auth = OwnerSessionAuthority(b"authenticated-owner-session-secret-32bytes!!",
            self.db, owner_id="owner", ttl_seconds=300)
        token = auth.issue()
        auth.revoke(token)
        with self.assertRaises(OwnerAuthenticationError):
            self.scheduler.owner_release_after_reconciliation_authenticated(
                owner_sessions=auth, owner_session=token, task_id="t1",
                decision="CANCEL", evidence_refs=["owner-review:revoked"],
                uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        self.assertEqual(self.scheduler.get("t1")["status"], "BLOCKED_RECONCILIATION")

    def test_owner_reconciliation_release_response_is_explicitly_non_automatic_and_idempotent(self):
        with sqlite3.connect(self.db) as db:
            db.execute("""UPDATE task_queue SET status='BLOCKED_RECONCILIATION',
                lease_owner=NULL,lease_expires_at=NULL,lease_token=NULL WHERE task_id='t1'""")
        kwargs = dict(task_id="t1", owner_id="owner", decision="CANCEL",
            evidence_refs=["owner-review:idempotent"],
            uncertain_side_effects_disposition="HOLD_FOR_MANUAL_REVIEW")
        first = self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, **kwargs)
        second = self.scheduler.owner_release_after_reconciliation(owner_sessions=self.owner_sessions, owner_session=self.owner_session, **kwargs)
        for result in (first, second):
            self.assertEqual(result["status"], "CANCELLED")
            self.assertFalse(result["automatic_replay"])
            self.assertFalse(result["automatic_execution"])

if __name__ == "__main__":
    unittest.main()
