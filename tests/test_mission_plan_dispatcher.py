import hashlib
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace

from wi.ledger import EventLedger, canonical_json
from wi.coordination import CoordinationFabric
from wi.owner_auth import OwnerSessionAuthority
from wi.missions import MissionStore
from wi.scheduler import TaskScheduler
from wi.mission_plan_dispatcher import MissionPlanDispatcher
from wi.training import KnowledgeRegistry


class MissionPlanDispatcherTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.owner_sessions = OwnerSessionAuthority(b"mission-plan-owner-session-secret-32bytes",
            self.db, owner_id="owner", ttl_seconds=300)
        self.owner_token = self.owner_sessions.issue()
        self.missions = MissionStore(self.db, self.ledger, owner_id="owner")
        self.scheduler = TaskScheduler(self.db, self.ledger, self.missions, owner_id="owner")
        self.knowledge_registry = KnowledgeRegistry(self.db, self.ledger)
        self.knowledge_registry.record_assessment(assessment_id="agent-a-python",
            learner_id="agent-a", skill_id="python", evaluator_id="reviewer",
            rubric_version="rubric-1", score=0.91, sample_size=8,
            evidence_ref="artifact:agent-a-python", runtime_version="runtime-v1",
            actor_id="reviewer")
        self.knowledge_registry.record_assessment(assessment_id="agent-a-testing",
            learner_id="agent-a", skill_id="testing", evaluator_id="reviewer",
            rubric_version="rubric-1", score=0.88, sample_size=6,
            evidence_ref="artifact:agent-a-testing", runtime_version="runtime-v1",
            actor_id="reviewer")
        principal = SimpleNamespace(agent_id="agent-a", runtime_version="runtime-v1",
                                    departments=("whetzy",), skills=("python", "testing"),
                                    clearance_level="C2", compartments=("WHETZY",))
        self.dispatcher = MissionPlanDispatcher(database=str(self.db), ledger=self.ledger,
            owner_id="owner", principals=[principal],
            department_compartments={"whetzy":"WHETZY"},
            knowledge_registry=self.knowledge_registry)
        self.tasks = [
            {"task_id":"task-a","objective":"Implement module","required_skill":"python",
             "data_class":"INTERNAL","risk_level":"R1","acceptance_criteria":["module exists"]},
            {"task_id":"task-b","objective":"Test module","required_skill":"testing",
             "data_class":"INTERNAL","risk_level":"R1","depends_on":["task-a"],
             "acceptance_criteria":["tests pass"]},
        ]

    def tearDown(self):
        self.temp.cleanup()

    def test_dispatcher_rejects_ledger_on_a_different_database(self):
        other_db = Path(self.temp.name) / "other.sqlite3"
        other_ledger = EventLedger(other_db)
        other_registry = KnowledgeRegistry(other_db, other_ledger)
        principal = SimpleNamespace(agent_id="agent-a", runtime_version="runtime-v1",
                                    departments=("whetzy",), skills=("python", "testing"),
                                    clearance_level="C2", compartments=("WHETZY",))
        with self.assertRaisesRegex(ValueError, "same SQLite database"):
            MissionPlanDispatcher(database=str(self.db), ledger=other_ledger,
                owner_id="owner", principals=[principal],
                department_compartments={"whetzy":"WHETZY"},
                knowledge_registry=other_registry)

    def test_proposal_rejects_non_owner_identity(self):
        with self.assertRaises(PermissionError):
            self.dispatcher.propose(mission_id="mission-non-owner", objective="Build feature",
                department="whetzy", tasks=self.tasks, actor_id="director")

    def test_plan_rejects_duplicate_dependencies_and_unbounded_fields(self):
        duplicate = [dict(task) for task in self.tasks]
        duplicate[1]["depends_on"] = ["task-a", "task-a"]
        with self.assertRaises(ValueError):
            self.dispatcher.propose(mission_id="mission-duplicate-deps", objective="Build feature",
                department="whetzy", tasks=duplicate, actor_id="owner")

        malformed = [dict(task) for task in self.tasks]
        malformed[0]["objective"] = 7
        with self.assertRaises(ValueError):
            self.dispatcher.propose(mission_id="mission-invalid-objective", objective="Build feature",
                department="whetzy", tasks=malformed, actor_id="owner")

        extra = [dict(task) for task in self.tasks]
        extra[0]["unexpected"] = "not part of the plan schema"
        with self.assertRaises(ValueError):
            self.dispatcher.propose(mission_id="mission-extra-field", objective="Build feature",
                department="whetzy", tasks=extra, actor_id="owner")

        with self.assertRaises(ValueError):
            self.dispatcher.propose(mission_id=7, objective="Build feature",
                department="whetzy", tasks=self.tasks, actor_id="owner")

    def test_proposal_is_inert_and_digest_bound_dispatch_is_atomic(self):
        proposal = self.dispatcher.propose(mission_id="mission-1", objective="Build feature",
            department="whetzy", tasks=self.tasks, actor_id="owner")
        self.assertEqual(proposal["status"], "AWAITING_APPROVAL")
        self.assertFalse(proposal["dispatched"])
        self.assertEqual(self.missions.get("mission-1").status, "AWAITING_APPROVAL")
        with self.assertRaises(PermissionError):
            self.dispatcher.approve_and_dispatch(mission_id="mission-1",
                plan_digest=proposal["plan_digest"], approval_ref="approval-1", owner_sessions=self.owner_sessions, owner_session="invalid-owner-session")
        with self.assertRaises(PermissionError):
            self.dispatcher.approve_and_dispatch(mission_id="mission-1",
                plan_digest="0"*64, approval_ref="approval-1", owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        result = self.dispatcher.approve_and_dispatch(mission_id="mission-1",
            plan_digest=proposal["plan_digest"], approval_ref="approval-1", owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertTrue(result["dispatched"])
        self.assertFalse(result["execution_started"])
        self.assertEqual(self.missions.get("mission-1").status, "QUEUED")
        self.assertEqual(self.scheduler.get("task-a")["status"], "QUEUED")
        self.assertEqual(self.scheduler.get("task-b")["depends_on"], ["task-a"])
        replay = self.dispatcher.approve_and_dispatch(mission_id="mission-1",
            plan_digest=proposal["plan_digest"], approval_ref="approval-1", owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertTrue(replay["idempotent_replay"])

    def test_dispatched_replay_rejects_missing_queue_task_without_side_effects(self):
        proposal = self.dispatcher.propose(mission_id="mission-replay-missing-task",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        self.dispatcher.approve_and_dispatch(mission_id="mission-replay-missing-task",
            plan_digest=proposal["plan_digest"], approval_ref="approval-replay-missing-task",
            owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        with sqlite3.connect(self.db) as db:
            db.execute("DELETE FROM task_queue WHERE mission_id=? AND task_id=?",
                ("mission-replay-missing-task", "task-a"))
        with self.assertRaisesRegex(PermissionError, "task queue"):
            self.dispatcher.approve_and_dispatch(mission_id="mission-replay-missing-task",
                plan_digest=proposal["plan_digest"], approval_ref="approval-replay-missing-task",
                owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        with sqlite3.connect(self.db) as db:
            approvals = db.execute("SELECT COUNT(*) FROM mission_approvals WHERE mission_id=?",
                ("mission-replay-missing-task",)).fetchone()[0]
            dispatches = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE aggregate_id=? AND event_type='mission.plan.dispatched'""",
                ("mission-replay-missing-task",)).fetchone()[0]
            queued_events = db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE correlation_id=? AND event_type='task.queued'""",
                ("mission-replay-missing-task",)).fetchone()[0]
        self.assertEqual((approvals, dispatches, queued_events), (1, 1, 2))

    def test_dispatched_replay_returns_current_mission_and_task_state(self):
        proposal = self.dispatcher.propose(mission_id="mission-replay-current-state",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        self.dispatcher.approve_and_dispatch(mission_id="mission-replay-current-state",
            plan_digest=proposal["plan_digest"], approval_ref="approval-replay-current-state",
            owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        claimed = self.scheduler.claim_next(agent_id="agent-a", runtime_version="runtime-v1")
        self.assertEqual(claimed["task_id"], "task-a")
        replay = self.dispatcher.approve_and_dispatch(mission_id="mission-replay-current-state",
            plan_digest=proposal["plan_digest"], approval_ref="approval-replay-current-state",
            owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertTrue(replay["idempotent_replay"])
        self.assertEqual(replay["mission_status"], "QUEUED")
        self.assertEqual(replay["task_status_counts"], {"RUNNING": 1, "QUEUED": 1})
        self.assertTrue(replay["execution_started"])

    def test_proposal_replay_fails_closed_when_task_queue_table_is_missing(self):
        self.dispatcher.propose(mission_id="mission-replay-no-task-table",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        with sqlite3.connect(self.db) as db:
            db.execute("DROP TABLE task_queue")
        with self.assertRaisesRegex(PermissionError, "schema is incomplete"):
            self.dispatcher.propose(mission_id="mission-replay-no-task-table",
                objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")

    def test_proposal_replay_fails_closed_when_approval_table_is_missing(self):
        self.dispatcher.propose(mission_id="mission-replay-no-approval-table",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        with sqlite3.connect(self.db) as db:
            db.execute("DROP TABLE mission_approvals")
        with self.assertRaisesRegex(PermissionError, "schema is incomplete"):
            self.dispatcher.propose(mission_id="mission-replay-no-approval-table",
                objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")

    def test_proposal_replay_fails_closed_on_stale_approval_row(self):
        proposal = self.dispatcher.propose(mission_id="mission-replay-stale-approval",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO mission_approvals
                (approval_ref,mission_id,approved_by,action_digest,approved_at)
                VALUES(?,?,?,?,?)""",
                ("stale-approval", "mission-replay-stale-approval", "owner",
                 proposal["plan_digest"], "synthetic-time"))
        with self.assertRaisesRegex(PermissionError, "approval, dispatch or task lifecycle"):
            self.dispatcher.propose(mission_id="mission-replay-stale-approval",
                objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")

    def test_proposal_replay_fails_closed_on_orphan_task_queued_event(self):
        self.dispatcher.propose(mission_id="mission-replay-orphan-event",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        self.ledger.append(actor_id="owner", actor_version="synthetic",
            domain="whetzy", event_type="task.queued", aggregate_id="orphan-task",
            correlation_id="mission-replay-orphan-event",
            payload={"mission_id": "mission-replay-orphan-event", "plan_digest": "0"*64})
        with self.assertRaisesRegex(PermissionError, "approval, dispatch or task lifecycle"):
            self.dispatcher.propose(mission_id="mission-replay-orphan-event",
                objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")

    def test_contract_dispatch_revalidates_founder_source_after_plan_proposal(self):
        coordination = CoordinationFabric(
            self.db, self.ledger,
            verify_token=lambda token: {"actor_id": "FGT", "role": "OWNER"},
            agent_directory=lambda: {}, owner_id="FGT")
        request_id = "founder-source-recheck"
        subject = "Prepare a bounded module"
        body = "Implement a small module and verify it."
        coordination.send(token="synthetic-fgt-token", message_id=request_id,
            recipient_id="JARVIS", message_type="MESSAGE", priority="NORMAL",
            subject=subject, body=body)
        source_payload = {
            "correlation_id": request_id, "sender_id": "FGT", "recipient_id": "JARVIS",
            "message_type": "MESSAGE", "priority": "NORMAL", "subject": subject,
            "body": body, "evidence_refs": [],
        }
        source_digest = hashlib.sha256(
            canonical_json(source_payload).encode("utf-8")).hexdigest()
        mission_id = "mission-founder-source-recheck"
        contract = {
            "schema_version": "1.0.0", "mission_id": mission_id,
            "founder_request": {
                "request_id": request_id, "request_sha256": source_digest,
                "channel": "FOUNDER_DIRECT_LINE", "requester": "FGT",
                "source_verified": True,
                "source_verification": "OWNER_SESSION_COORDINATION_ROW_AND_EVENTLEDGER_HASH_CHAIN",
            },
            "title": "Build a bounded module", "objective": "Build a bounded module",
            "department": "whetzy", "compartment": "WHETZY",
            "scope_in": ["Implement module"], "scope_out": ["Production deployment"],
            "deliverables": [{"deliverable_id": "module",
                "acceptance_criteria": ["module exists"]}],
            "status": "READY_FOR_OWNER_REVIEW", "owner_approval_required": True,
            "dispatch_permitted": False, "authorization_effect": "NONE", "hold_reasons": [],
        }
        contract["contract_digest"] = hashlib.sha256(
            canonical_json(contract).encode("utf-8")).hexdigest()
        fgt_sessions = OwnerSessionAuthority(
            b"mission-plan-owner-session-secret-32bytes",
            self.db, owner_id="FGT", ttl_seconds=300)
        fgt_token = fgt_sessions.issue()
        fgt_dispatcher = MissionPlanDispatcher(database=str(self.db), ledger=self.ledger,
            owner_id="FGT", principals=list(self.dispatcher.principals.values()),
            department_compartments={"whetzy": "WHETZY"},
            knowledge_registry=self.knowledge_registry)
        tasks = [{"task_id": "task-source-recheck", "objective": "Implement module",
            "required_skill": "python", "data_class": "INTERNAL", "risk_level": "R1",
            "acceptance_criteria": ["module exists"]}]
        proposal = fgt_dispatcher.propose(mission_id=mission_id,
            objective="Build a bounded module", department="whetzy", tasks=tasks,
            actor_id="FGT", contract_snapshot=contract,
            task_contract_bindings={"task-source-recheck": {
                "scope_ref": "Implement module", "deliverable_refs": ["module"]}})
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE coordination_messages SET body=? WHERE message_id=?",
                ("Altered after the plan was proposed", request_id))
        with self.assertRaisesRegex(PermissionError, "source message digest"):
            fgt_dispatcher.approve_and_dispatch(mission_id=mission_id,
                plan_digest=proposal["plan_digest"], approval_ref="approval-source-recheck",
                owner_sessions=fgt_sessions, owner_session=fgt_token)
        with sqlite3.connect(self.db) as db:
            approvals = db.execute("SELECT COUNT(*) FROM mission_approvals WHERE mission_id=?",
                (mission_id,)).fetchone()[0]
            queued = db.execute("SELECT COUNT(*) FROM task_queue WHERE mission_id=?",
                (mission_id,)).fetchone()[0]
        self.assertEqual((approvals, queued), (0, 0))

    def test_dispatch_requires_clearance_for_task_risk(self):
        high_risk = [dict(task) for task in self.tasks]
        high_risk[0]["risk_level"] = "R3"
        proposal = self.dispatcher.propose(mission_id="mission-clearance-risk",
            objective="Build feature", department="whetzy", tasks=high_risk, actor_id="owner")
        with self.assertRaises(LookupError):
            self.dispatcher.approve_and_dispatch(mission_id="mission-clearance-risk",
                plan_digest=proposal["plan_digest"], approval_ref="approval-clearance-risk",
                owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        with sqlite3.connect(self.db) as db:
            status = db.execute("SELECT status FROM missions WHERE mission_id=?",
                ("mission-clearance-risk",)).fetchone()[0]
            count = db.execute("SELECT COUNT(*) FROM task_queue WHERE mission_id=?",
                ("mission-clearance-risk",)).fetchone()[0]
        self.assertEqual(status, "AWAITING_APPROVAL")
        self.assertEqual(count, 0)

    def test_r5_task_plan_is_rejected_before_proposal(self):
        prohibited = [dict(task) for task in self.tasks]
        prohibited[0]["risk_level"] = "R5"
        with self.assertRaises(ValueError):
            self.dispatcher.propose(mission_id="mission-risk-five",
                objective="Build feature", department="whetzy", tasks=prohibited, actor_id="owner")

    def test_dependency_blocks_downstream_task_until_prerequisite_completed(self):
        proposal = self.dispatcher.propose(mission_id="mission-2", objective="Build feature",
            department="whetzy", tasks=self.tasks, actor_id="owner")
        self.dispatcher.approve_and_dispatch(mission_id="mission-2",
            plan_digest=proposal["plan_digest"], approval_ref="approval-2", owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        first = self.scheduler.claim_next(agent_id="agent-a", runtime_version="runtime-v1")
        self.assertEqual(first["task_id"], "task-a")
        self.assertIsNone(self.scheduler.claim_next(agent_id="agent-a", runtime_version="runtime-v1"))

    def test_dispatch_rolls_back_mission_approval_and_all_tasks_on_audit_failure(self):
        proposal = self.dispatcher.propose(mission_id="mission-3", objective="Build feature",
            department="whetzy", tasks=self.tasks, actor_id="owner")
        original = self.ledger.append_in_transaction
        def fail_task_event(db, **kwargs):
            if kwargs.get("event_type") == "task.queued" and kwargs.get("aggregate_id") == "task-b":
                raise OSError("audit unavailable")
            return original(db, **kwargs)
        self.ledger.append_in_transaction = fail_task_event
        with self.assertRaises(OSError):
            self.dispatcher.approve_and_dispatch(mission_id="mission-3",
                plan_digest=proposal["plan_digest"], approval_ref="approval-3", owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertEqual(self.missions.get("mission-3").status, "AWAITING_APPROVAL")
        with self.assertRaises(KeyError):
            self.scheduler.get("task-a")
        with self.assertRaises(KeyError):
            self.scheduler.get("task-b")

    def test_missing_verified_principal_skill_prevents_dispatch_without_partial_queue(self):
        proposal = self.dispatcher.propose(mission_id="mission-4", objective="Build feature",
            department="whetzy", tasks=self.tasks, actor_id="owner")
        self.dispatcher.principals = {"agent-b": SimpleNamespace(agent_id="agent-b",
            runtime_version="runtime-v1", departments=("whetzy",), skills=("python",),
            clearance_level="C2", compartments=("WHETZY",))}
        with self.assertRaises(LookupError):
            self.dispatcher.approve_and_dispatch(mission_id="mission-4",
                plan_digest=proposal["plan_digest"], approval_ref="approval-4", owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertEqual(self.missions.get("mission-4").status, "AWAITING_APPROVAL")


    def test_direct_dispatch_payloads_match_scheduler_payload_and_size_contract(self):
        from wi.scheduler import _validate_task_payload
        import json
        proposal=self.dispatcher.propose(mission_id="mission-payload-contract",
            objective="Build feature",department="whetzy",tasks=self.tasks,actor_id="owner")
        self.dispatcher.approve_and_dispatch(mission_id="mission-payload-contract",
            plan_digest=proposal["plan_digest"],approval_ref="approval-payload-contract",owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        with sqlite3.connect(self.db) as db:
            rows=db.execute("SELECT task_id,payload_json,max_attempts FROM task_queue WHERE mission_id=?",
                ("mission-payload-contract",)).fetchall()
        self.assertEqual(len(rows),2)
        for task_id,payload_json,max_attempts in rows:
            payload=json.loads(payload_json)
            _validate_task_payload(payload)
            self.assertLessEqual(len(payload_json.encode("utf-8")),32768)
            self.assertEqual(max_attempts,3)
            self.assertEqual(self.scheduler.get(task_id)["status"],"QUEUED")


    def test_direct_queue_writer_runs_scheduler_payload_validator_atomically(self):
        proposal = self.dispatcher.propose(mission_id="mission-payload-validator",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        with patch("wi.mission_plan_dispatcher._validate_task_payload",
                   side_effect=ValueError("injected payload contract failure")):
            with self.assertRaisesRegex(ValueError, "payload contract failure"):
                self.dispatcher.approve_and_dispatch(mission_id="mission-payload-validator",
                    plan_digest=proposal["plan_digest"], approval_ref="approval-payload-validator",
                    owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertEqual(self.missions.get("mission-payload-validator").status, "AWAITING_APPROVAL")
        with sqlite3.connect(self.db) as db:
            approvals = db.execute("SELECT COUNT(*) FROM mission_approvals WHERE mission_id=?",
                ("mission-payload-validator",)).fetchone()[0]
            tasks = db.execute("SELECT COUNT(*) FROM task_queue WHERE mission_id=?",
                ("mission-payload-validator",)).fetchone()[0]
        self.assertEqual(approvals, 0)
        self.assertEqual(tasks, 0)

    def test_duplicate_task_id_across_missions_rolls_back_second_dispatch(self):
        first=self.dispatcher.propose(mission_id="mission-duplicate-a",objective="First",
            department="whetzy",tasks=self.tasks,actor_id="owner")
        self.dispatcher.approve_and_dispatch(mission_id="mission-duplicate-a",
            plan_digest=first["plan_digest"],approval_ref="approval-duplicate-a",owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        second=self.dispatcher.propose(mission_id="mission-duplicate-b",objective="Second",
            department="whetzy",tasks=self.tasks,actor_id="owner")
        with self.assertRaises(sqlite3.IntegrityError):
            self.dispatcher.approve_and_dispatch(mission_id="mission-duplicate-b",
                plan_digest=second["plan_digest"],approval_ref="approval-duplicate-b",owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertEqual(self.missions.get("mission-duplicate-b").status,"AWAITING_APPROVAL")
        with sqlite3.connect(self.db) as db:
            approvals=db.execute("SELECT COUNT(*) FROM mission_approvals WHERE mission_id=?",
                ("mission-duplicate-b",)).fetchone()[0]
            tasks=db.execute("SELECT COUNT(*) FROM task_queue WHERE mission_id=?",
                ("mission-duplicate-b",)).fetchone()[0]
        self.assertEqual(approvals,0)
        self.assertEqual(tasks,0)



    def test_legacy_plan_schema_migrates_additively_and_preserves_rows(self):
        legacy_db = Path(self.temp.name) / "legacy-plans.sqlite3"
        legacy_ledger = EventLedger(legacy_db)
        with sqlite3.connect(legacy_db) as db:
            db.execute("""CREATE TABLE mission_plans(
                mission_id TEXT PRIMARY KEY,plan_json TEXT NOT NULL,plan_digest TEXT NOT NULL,
                department TEXT NOT NULL,status TEXT NOT NULL,created_by TEXT NOT NULL)""")
            db.execute("INSERT INTO mission_plans VALUES(?,?,?,?,?,?)",
                ("legacy-plan","{}","a"*64,"whetzy","AWAITING_APPROVAL","owner"))
        legacy_registry = KnowledgeRegistry(legacy_db, legacy_ledger)
        migrated = MissionPlanDispatcher(database=str(legacy_db),ledger=legacy_ledger,
            owner_id="owner",principals=[],department_compartments={"whetzy":"WHETZY"},
            knowledge_registry=legacy_registry)
        with sqlite3.connect(legacy_db) as db:
            row = db.execute("""SELECT mission_id,plan_json,plan_digest,department,status,
                created_by,approval_ref,created_at,updated_at FROM mission_plans
                WHERE mission_id='legacy-plan'""").fetchone()
            columns = {item[1] for item in db.execute("PRAGMA table_info(mission_plans)")}
        self.assertEqual(row,("legacy-plan","{}","a"*64,"whetzy","AWAITING_APPROVAL",
            "owner",None,"",""))
        self.assertTrue({"approval_ref","created_at","updated_at"} <= columns)
        self.assertIsInstance(migrated,MissionPlanDispatcher)



    def test_dispatch_rechecks_current_skill_evidence_and_rolls_back_if_staled(self):
        proposal = self.dispatcher.propose(mission_id="mission-stale-skill",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        self.ledger.append(actor_id="owner", actor_version="owner",
            domain="ACADEMY", event_type="career.skill.staled", aggregate_id="agent-a",
            correlation_id="agent-a",
            payload={"skill_id": "python", "reason_ref": "independent-review:stale"})
        with self.assertRaises(LookupError):
            self.dispatcher.approve_and_dispatch(mission_id="mission-stale-skill",
                plan_digest=proposal["plan_digest"], approval_ref="approval-stale-skill",
                owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertEqual(self.missions.get("mission-stale-skill").status, "AWAITING_APPROVAL")
        with sqlite3.connect(self.db) as db:
            approvals = db.execute("SELECT COUNT(*) FROM mission_approvals WHERE mission_id=?",
                ("mission-stale-skill",)).fetchone()[0]
            tasks = db.execute("SELECT COUNT(*) FROM task_queue WHERE mission_id=?",
                ("mission-stale-skill",)).fetchone()[0]
        self.assertEqual(approvals, 0)
        self.assertEqual(tasks, 0)

    def test_dispatch_rechecks_skill_evidence_inside_owner_transaction(self):
        proposal = self.dispatcher.propose(mission_id="mission-skill-transaction",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        original = self.knowledge_registry.latest_assessment_in_transaction
        observed = []
        def check_transaction(db, **kwargs):
            observed.append(db.in_transaction)
            return original(db, **kwargs)
        self.knowledge_registry.latest_assessment_in_transaction = check_transaction
        try:
            result = self.dispatcher.approve_and_dispatch(mission_id="mission-skill-transaction",
                plan_digest=proposal["plan_digest"], approval_ref="approval-skill-transaction",
                owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        finally:
            self.knowledge_registry.latest_assessment_in_transaction = original
        self.assertTrue(result["dispatched"])
        self.assertEqual(observed, [True, True])

    def test_dispatch_balances_tasks_and_persists_evidence_for_selected_agents(self):
        self.knowledge_registry.record_assessment(assessment_id="agent-b-python",
            learner_id="agent-b", skill_id="python", evaluator_id="reviewer-b",
            rubric_version="rubric-1", score=0.91, sample_size=8,
            evidence_ref="artifact:agent-b-python", runtime_version="runtime-v1",
            actor_id="reviewer-b")
        self.knowledge_registry.record_assessment(assessment_id="agent-b-testing",
            learner_id="agent-b", skill_id="testing", evaluator_id="reviewer-b",
            rubric_version="rubric-1", score=0.88, sample_size=6,
            evidence_ref="artifact:agent-b-testing", runtime_version="runtime-v1",
            actor_id="reviewer-b")
        self.dispatcher.principals = {
            "agent-a": SimpleNamespace(agent_id="agent-a", runtime_version="runtime-v1",
                departments=("whetzy",), skills=("python", "testing"),
                clearance_level="C2", compartments=("WHETZY",)),
            "agent-b": SimpleNamespace(agent_id="agent-b", runtime_version="runtime-v1",
                departments=("whetzy",), skills=("python", "testing"),
                clearance_level="C2", compartments=("WHETZY",)),
        }
        proposal = self.dispatcher.propose(mission_id="mission-balanced-team",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        result = self.dispatcher.approve_and_dispatch(mission_id="mission-balanced-team",
            plan_digest=proposal["plan_digest"], approval_ref="approval-balanced-team",
            owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertEqual(set(result["assignments"].values()), {"agent-a", "agent-b"})
        self.assertEqual(set(result["skill_evidence"]), {"task-a", "task-b"})
        with sqlite3.connect(self.db) as db:
            events = db.execute("""SELECT aggregate_id,payload_json FROM ledger_events
                WHERE event_type='task.queued' AND correlation_id=?""",
                ("mission-balanced-team",)).fetchall()
            queued = db.execute("""SELECT task_id,payload_json FROM task_queue
                WHERE mission_id=?""",("mission-balanced-team",)).fetchall()
        self.assertEqual(len(events), 2)
        queued_payloads={task_id:__import__("json").loads(payload_json)
            for task_id,payload_json in queued}
        for task_id, payload_json in events:
            event_payload = __import__("json").loads(payload_json)
            task_payload = queued_payloads[task_id]
            self.assertTrue(event_payload["skill_assessment_id"])
            self.assertTrue(event_payload["skill_evidence_ref"])
            self.assertEqual(event_payload["skill_runtime_version"], "runtime-v1")
            self.assertEqual(task_payload["skill_assessment_id"],event_payload["skill_assessment_id"])
            self.assertEqual(task_payload["skill_evidence_ref"],event_payload["skill_evidence_ref"])
            self.assertEqual(task_payload["skill_rubric_version"],event_payload["skill_rubric_version"])
            self.assertEqual(task_payload["skill_score"],event_payload["skill_score"])
            self.assertEqual(task_payload["skill_sample_size"],event_payload["skill_sample_size"])
            self.assertEqual(task_payload["skill_runtime_version"],"runtime-v1")

    def test_owner_session_is_verified_inside_dispatch_write_transaction(self):
        proposal=self.dispatcher.propose(mission_id="mission-owner-transaction",
            objective="Build feature",department="whetzy",tasks=self.tasks,actor_id="owner")
        original=self.owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.owner_sessions.verify=verify_in_transaction
        try:
            result=self.dispatcher.approve_and_dispatch(mission_id="mission-owner-transaction",
                plan_digest=proposal["plan_digest"],approval_ref="approval-owner-transaction",
                owner_sessions=self.owner_sessions,owner_session=self.owner_token)
        finally:
            self.owner_sessions.verify=original
        self.assertEqual(result["status"],"QUEUED")
        self.assertEqual(observed,[True])

    def test_revoked_owner_session_cannot_dispatch_or_mutate_plan(self):
        proposal=self.dispatcher.propose(mission_id="mission-owner-revoked",
            objective="Build feature",department="whetzy",tasks=self.tasks,actor_id="owner")
        token=self.owner_sessions.issue()
        self.owner_sessions.revoke(token)
        with self.assertRaises(PermissionError):
            self.dispatcher.approve_and_dispatch(mission_id="mission-owner-revoked",
                plan_digest=proposal["plan_digest"],approval_ref="approval-owner-revoked",
                owner_sessions=self.owner_sessions,owner_session=token)
        self.assertEqual(self.missions.get("mission-owner-revoked").status,"AWAITING_APPROVAL")
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute("SELECT 1 FROM mission_approvals WHERE approval_ref=?",
                ("approval-owner-revoked",)).fetchone())

    def test_dispatch_rejects_split_owner_session_database(self):
        other=Path(self.temp.name)/"other-owner.sqlite3"
        sessions=OwnerSessionAuthority(b"mission-plan-other-owner-session-secret-32bytes",
            other,owner_id="owner",ttl_seconds=300)
        proposal=self.dispatcher.propose(mission_id="mission-owner-split",
            objective="Build feature",department="whetzy",tasks=self.tasks,actor_id="owner")
        with self.assertRaisesRegex(ValueError,"same one database"):
            self.dispatcher.approve_and_dispatch(mission_id="mission-owner-split",
                plan_digest=proposal["plan_digest"],approval_ref="approval-owner-split",
                owner_sessions=sessions,owner_session=sessions.issue())
        self.assertEqual(self.missions.get("mission-owner-split").status,"AWAITING_APPROVAL")

    def test_persisted_plan_content_is_immutable_after_proposal(self):
        self.dispatcher.propose(mission_id="mission-immutable-plan",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        with sqlite3.connect(self.db) as db:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "content is immutable"):
                db.execute("UPDATE mission_plans SET plan_json=? WHERE mission_id=?",
                    ("{}", "mission-immutable-plan"))
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                db.execute("DELETE FROM mission_plans WHERE mission_id=?",
                    ("mission-immutable-plan",))

    def test_dispatch_rejects_tampered_persisted_plan_before_approval_or_queue(self):
        proposal = self.dispatcher.propose(mission_id="mission-tampered-plan",
            objective="Build feature", department="whetzy", tasks=self.tasks, actor_id="owner")
        with sqlite3.connect(self.db) as db:
            row = db.execute("SELECT plan_json FROM mission_plans WHERE mission_id=?",
                ("mission-tampered-plan",)).fetchone()
            altered = __import__("json").loads(row[0])
            altered["objective"] = "Tampered objective"
            db.execute("DROP TRIGGER IF EXISTS wi_mission_plans_content_immutable")
            db.execute("UPDATE mission_plans SET plan_json=? WHERE mission_id=?",
                (__import__("json").dumps(altered), "mission-tampered-plan"))
        with self.assertRaisesRegex(PermissionError, "content failed digest"):
            self.dispatcher.approve_and_dispatch(mission_id="mission-tampered-plan",
                plan_digest=proposal["plan_digest"], approval_ref="approval-tampered-plan",
                owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertEqual(self.missions.get("mission-tampered-plan").status, "AWAITING_APPROVAL")
        with sqlite3.connect(self.db) as db:
            approvals = db.execute("SELECT COUNT(*) FROM mission_approvals WHERE mission_id=?",
                ("mission-tampered-plan",)).fetchone()[0]
            queued = db.execute("SELECT COUNT(*) FROM task_queue WHERE mission_id=?",
                ("mission-tampered-plan",)).fetchone()[0]
        self.assertEqual((approvals, queued), (0, 0))


if __name__ == "__main__":
    unittest.main()
