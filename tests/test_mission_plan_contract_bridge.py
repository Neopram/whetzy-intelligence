import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from wi.jarvis_mission_contracts import JarvisMissionContractService
from wi.ledger import EventLedger, canonical_json
from wi.mission_plan_contract_bridge import JarvisMissionPlanBridge
from wi.mission_plan_dispatcher import MissionPlanDispatcher
from wi.missions import MissionStore
from wi.owner_auth import OwnerSessionAuthority
from wi.scheduler import TaskScheduler
from wi.training import KnowledgeRegistry


class FakeCoordination:
    owner_id = "FGT"

    def __init__(self, database, ledger):
        self.database = str(database)
        self.ledger = ledger

    def _principal(self, token):
        if token != "owner-token":
            raise PermissionError("invalid Owner token")
        return {"actor_id": "FGT", "role": "OWNER"}


class FakeExecutiveAuthority:
    owner_id = "FGT"

    def __init__(self, database):
        self.database = str(database)

    def authorize(self, **kwargs):
        return {
            "principal_id": "JARVIS", "owner_id": "FGT",
            "action": kwargs["action"], "scope": kwargs["scope"],
            "target_id": kwargs["target_id"], "allowed": True,
            "execution_performed": False, "authority_granted": False,
        }


class JarvisMissionPlanBridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(str(self.database))
        self._create_coordination_table()
        self.coordination = FakeCoordination(self.database, self.ledger)
        self.executive = FakeExecutiveAuthority(self.database)
        self.contract_service = JarvisMissionContractService(
            coordination=self.coordination, executive_authority=self.executive, owner_id="FGT")
        self.missions = MissionStore(self.database, self.ledger, owner_id="FGT")
        self.scheduler = TaskScheduler(self.database, self.ledger, self.missions, owner_id="FGT")
        self.knowledge = KnowledgeRegistry(self.database, self.ledger)
        self.knowledge.record_assessment(assessment_id="agent-1-python",
            learner_id="agent-1", skill_id="python", evaluator_id="reviewer",
            rubric_version="rubric-1", score=0.93, sample_size=8,
            evidence_ref="artifact:agent-1-python", runtime_version="runtime-v1",
            actor_id="reviewer")
        self.knowledge.record_assessment(assessment_id="agent-1-testing",
            learner_id="agent-1", skill_id="testing", evaluator_id="reviewer",
            rubric_version="rubric-1", score=0.91, sample_size=7,
            evidence_ref="artifact:agent-1-testing", runtime_version="runtime-v1",
            actor_id="reviewer")
        self.owner_sessions = OwnerSessionAuthority(
            b"jarvis-bridge-owner-session-secret-32bytes",
            self.database, owner_id="FGT", ttl_seconds=300)
        self.owner_session = self.owner_sessions.issue()
        principal = SimpleNamespace(agent_id="agent-1", runtime_version="runtime-v1",
            departments=("whetzy",), skills=("python", "testing"),
            clearance_level="C2", compartments=("WHETZY",))
        self.dispatcher = MissionPlanDispatcher(
            database=str(self.database), ledger=self.ledger, owner_id="FGT",
            principals=[principal], department_compartments={"whetzy": "WHETZY"},
            knowledge_registry=self.knowledge)
        self.bridge = JarvisMissionPlanBridge(
            contract_service=self.contract_service, dispatcher=self.dispatcher)
        self._insert_founder_message()

    def tearDown(self):
        self.temp.cleanup()

    def _create_coordination_table(self):
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE coordination_messages(
                message_id TEXT PRIMARY KEY, correlation_id TEXT NOT NULL,
                sender_id TEXT NOT NULL, recipient_id TEXT NOT NULL,
                message_type TEXT NOT NULL, priority TEXT NOT NULL,
                subject TEXT NOT NULL, body TEXT NOT NULL, evidence_json TEXT NOT NULL,
                payload_digest TEXT)""")

    def _insert_founder_message(self):
        payload = {
            "correlation_id": "founder-request-1",
            "sender_id": "FGT", "recipient_id": "JARVIS",
            "message_type": "MESSAGE", "priority": "HIGH",
            "subject": "Create a contained implementation plan",
            "body": "Create a bounded implementation plan; do not activate workers.",
            "evidence_refs": ["evidence:founder-request"],
        }
        digest = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
        with sqlite3.connect(self.database) as db:
            db.execute("""INSERT INTO coordination_messages
                (message_id,correlation_id,sender_id,recipient_id,message_type,priority,
                 subject,body,evidence_json,payload_digest)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                ("founder-request-1", payload["correlation_id"], payload["sender_id"],
                 payload["recipient_id"], payload["message_type"], payload["priority"],
                 payload["subject"], payload["body"], json.dumps(payload["evidence_refs"]), digest))
        self.ledger.append(actor_id="FGT", actor_version="coordination-v1",
            domain="coordination", event_type="coordination.message_sent",
            aggregate_id="founder-request-1", correlation_id=payload["correlation_id"],
            payload={"recipient_id": payload["recipient_id"],
                "message_type": payload["message_type"], "priority": payload["priority"],
                "subject": payload["subject"], "evidence_count": len(payload["evidence_refs"]),
                "payload_digest": digest})

    def proposal(self, **overrides):
        data = {
            "title": "Build a bounded software module",
            "objective": "Implement a small module and verify it with tests.",
            "department": "whetzy",
            "compartment": "WHETZY",
            "scope_in": ["Implement the module", "Run its tests"],
            "scope_out": ["Production deployment", "External communication"],
            "deliverables": [{
                "deliverable_id": "module",
                "artifact_type": "code",
                "description": "A small tested module",
                "acceptance_criteria": ["Module exists", "Tests pass"],
            }],
            "acceptance_tests": ["Module exists", "Tests pass"],
            "data_classification": "INTERNAL",
            "risk_level": "R1",
            "autonomy_tier": "T1",
            "allowed_tools": [],
            "prohibited_actions": ["No production deployment"],
            "resource_limits": {"max_parallel_tasks": 1},
            "created_at": "2026-11-29T12:00:00Z",
        }
        data.update(overrides)
        return data

    def tasks(self):
        return [
            {"task_id": "task-implement", "objective": "Implement the module",
             "required_skill": "python", "data_class": "INTERNAL", "risk_level": "R1",
             "scope_ref": "Implement the module", "deliverable_refs": ["module"],
             "acceptance_criteria": ["Module exists"]},
            {"task_id": "task-test", "objective": "Run tests",
             "required_skill": "testing", "data_class": "INTERNAL", "risk_level": "R1",
             "depends_on": ["task-implement"], "scope_ref": "Run its tests",
             "deliverable_refs": ["module"], "acceptance_criteria": ["Tests pass"]},
        ]

    def propose(self, *, proposal=None, tasks=None):
        return self.bridge.propose_plan(
            owner_token="owner-token", founder_request_id="founder-request-1",
            proposal=proposal if proposal is not None else self.proposal(),
            tasks=tasks if tasks is not None else self.tasks())

    def test_valid_contract_creates_inert_digest_bound_plan(self):
        result = self.propose()
        self.assertEqual(result["status"], "PLAN_AWAITING_OWNER_APPROVAL")
        self.assertFalse(result["dispatch_permitted"])
        self.assertFalse(result["execution_started"])
        self.assertTrue(result["mission_persisted"])
        self.assertEqual(result["plan"]["contract_digest"], result["contract_digest"])
        self.assertEqual(result["plan_digest"], result["plan"]["plan_digest"])
        with sqlite3.connect(self.database) as db:
            mission = db.execute("SELECT status FROM missions WHERE mission_id=?",
                (result["contract"]["mission_id"],)).fetchone()
            queued = db.execute("SELECT COUNT(*) FROM task_queue WHERE mission_id=?",
                (result["contract"]["mission_id"],)).fetchone()[0]
            raw_plan = db.execute("SELECT plan_json FROM mission_plans WHERE mission_id=?",
                (result["contract"]["mission_id"],)).fetchone()[0]
        self.assertEqual(mission[0], "AWAITING_APPROVAL")
        self.assertEqual(queued, 0)
        plan_doc = json.loads(raw_plan)
        self.assertEqual(plan_doc["contract_snapshot"]["contract_digest"], result["contract_digest"])
        self.assertEqual(plan_doc["contract_snapshot"]["founder_request"]["request_id"],
            "founder-request-1")
        dispatch = self.dispatcher.approve_and_dispatch(
            mission_id=result["contract"]["mission_id"], plan_digest=result["plan_digest"],
            approval_ref="approval-bridge-1", owner_sessions=self.owner_sessions,
            owner_session=self.owner_session)
        self.assertTrue(dispatch["dispatched"])
        self.assertEqual(dispatch["status"], "QUEUED")
        self.assertEqual(dispatch["task_count"], 2)
        replay = self.dispatcher.approve_and_dispatch(
            mission_id=result["contract"]["mission_id"], plan_digest=result["plan_digest"],
            approval_ref="approval-bridge-1", owner_sessions=self.owner_sessions,
            owner_session=self.owner_session)
        self.assertTrue(replay["idempotent_replay"])

    def test_identical_proposal_retry_returns_the_same_inert_plan(self):
        first = self.propose()
        second = self.propose()
        self.assertEqual(second["status"], "PLAN_AWAITING_OWNER_APPROVAL")
        self.assertTrue(second["plan"]["idempotent_replay"])
        self.assertEqual(second["contract_digest"], first["contract_digest"])
        self.assertEqual(second["plan_digest"], first["plan_digest"])
        self.assertEqual(second["contract"]["mission_id"], first["contract"]["mission_id"])
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM missions").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM mission_plans").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM task_queue").fetchone()[0], 0)
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM ledger_events WHERE aggregate_id=? AND event_type='mission.plan.proposed'",
                (first["contract"]["mission_id"],)).fetchone()[0], 1)

    def test_existing_mission_id_cannot_be_reused_for_changed_plan_content(self):
        first = self.propose()
        with self.assertRaisesRegex(ValueError, "different or altered proposal content"):
            self.dispatcher.propose(
                mission_id=first["contract"]["mission_id"],
                objective="A different objective must not replace the original",
                department="whetzy",
                tasks=[{"task_id": "replacement", "objective": "Replace the plan",
                    "required_skill": "python", "data_class": "INTERNAL",
                    "risk_level": "R1", "acceptance_criteria": ["replacement"]}],
                actor_id="FGT")
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT plan_digest FROM mission_plans WHERE mission_id=?",
                (first["contract"]["mission_id"],)).fetchone()
            self.assertEqual(row[0], first["plan_digest"])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM task_queue").fetchone()[0], 0)

    def test_identical_proposal_retry_rejects_tampered_mission_projection(self):
        first = self.propose()
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE missions SET title=? WHERE mission_id=?",
                ("tampered projection", first["contract"]["mission_id"]))
        with self.assertRaisesRegex(ValueError, "altered metadata"):
            self.propose()
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM missions").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM mission_plans").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM task_queue").fetchone()[0], 0)

    def test_identical_proposal_retry_fails_closed_on_duplicate_proposal_evidence(self):
        first = self.propose()
        self.ledger.append(actor_id="FGT", actor_version="owner",
            domain="whetzy", event_type="mission.plan.proposed",
            aggregate_id=first["contract"]["mission_id"],
            correlation_id=first["contract"]["mission_id"],
            payload={"plan_digest": first["plan_digest"], "task_count": 2,
                "execution_order": ["task-implement", "task-test"],
                "execution_started": False,
                "contract_digest": first["contract_digest"],
                "founder_request_id": "founder-request-1",
                "founder_request_sha256": first["contract"]["founder_request"]["request_sha256"]})
        with self.assertRaisesRegex(PermissionError, "exactly one matching Owner ledger event"):
            self.propose()
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM missions").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM mission_plans").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM task_queue").fetchone()[0], 0)

    def test_hold_contract_does_not_persist_a_mission(self):
        proposal = self.proposal(open_questions=["Which environment is allowed?"])
        result = self.propose(proposal=proposal)
        self.assertEqual(result["status"], "HOLD_FOR_CLARIFICATION")
        self.assertFalse(result["mission_persisted"])
        with sqlite3.connect(self.database) as db:
            count = db.execute("SELECT COUNT(*) FROM missions").fetchone()[0]
            plans = db.execute("SELECT COUNT(*) FROM mission_plans").fetchone()[0]
            tasks = db.execute("SELECT COUNT(*) FROM task_queue").fetchone()[0]
        self.assertEqual((count, plans, tasks), (0, 0, 0))

    def test_task_cannot_exceed_contract_data_or_risk_ceiling(self):
        tasks = self.tasks()
        tasks[0]["data_class"] = "CONFIDENTIAL"
        with self.assertRaisesRegex(ValueError, "data classification exceeds"):
            self.propose(tasks=tasks)
        tasks = self.tasks()
        tasks[0]["risk_level"] = "R2"
        with self.assertRaisesRegex(ValueError, "risk exceeds"):
            self.propose(tasks=tasks)

    def test_all_contract_acceptance_criteria_must_be_mapped_to_tasks(self):
        tasks = self.tasks()
        tasks[1]["acceptance_criteria"] = ["Tests execute"]
        with self.assertRaisesRegex(ValueError, "omits mandatory"):
            self.propose(tasks=tasks)

    def test_maximum_parallel_frontier_must_fit_contract_limit(self):
        tasks = self.tasks()
        tasks[1]["depends_on"] = []
        with self.assertRaisesRegex(ValueError, "parallel tasks"):
            self.propose(tasks=tasks)

    def test_parallel_limit_uses_exact_antichain_width_not_topological_layer_size(self):
        tasks = [
            {"task_id": "root", "objective": "Prepare root", "required_skill": "python",
             "data_class": "INTERNAL", "risk_level": "R1",
             "scope_ref": "Implement the module", "deliverable_refs": ["module"],
             "acceptance_criteria": ["Module exists"]},
            {"task_id": "middle-a", "objective": "Continue branch A", "required_skill": "python",
             "data_class": "INTERNAL", "risk_level": "R1", "depends_on": ["root"],
             "scope_ref": "Implement the module", "deliverable_refs": ["module"],
             "acceptance_criteria": ["Branch A prepared"]},
            {"task_id": "leaf-a", "objective": "Finish branch A", "required_skill": "testing",
             "data_class": "INTERNAL", "risk_level": "R1", "depends_on": ["middle-a"],
             "scope_ref": "Run its tests", "deliverable_refs": ["module"],
             "acceptance_criteria": ["Tests pass"]},
            {"task_id": "branch-b", "objective": "Continue branch B", "required_skill": "python",
             "data_class": "INTERNAL", "risk_level": "R1", "depends_on": ["root"],
             "scope_ref": "Implement the module", "deliverable_refs": ["module"],
             "acceptance_criteria": ["Branch B prepared"]},
            {"task_id": "independent", "objective": "Independent check", "required_skill": "testing",
             "data_class": "INTERNAL", "risk_level": "R1",
             "scope_ref": "Run its tests", "deliverable_refs": ["module"],
             "acceptance_criteria": ["Independent check complete"]},
        ]
        # Kahn layers have sizes 2, 2, 1, but {leaf-a, branch-b, independent}
        # is an antichain of size 3 and can execute concurrently.
        from wi.orchestration import build_plan
        parsed = build_plan(mission_id="width-check", objective="Check width",
            tasks=[{k:v for k,v in task.items() if k not in {"scope_ref","deliverable_refs"}}
                   for task in tasks])
        self.assertEqual(JarvisMissionPlanBridge._max_antichain_width(
            [{k:v for k,v in task.items() if k not in {"scope_ref","deliverable_refs"}}
             for task in tasks], parsed.execution_order), 3)
        proposal = self.proposal(resource_limits={"max_parallel_tasks": 2})
        with self.assertRaisesRegex(ValueError, "maximum antichain width of 3"):
            self.propose(proposal=proposal, tasks=tasks)

    def test_tasks_must_reference_explicit_included_scope(self):
        tasks = self.tasks()
        tasks[0]["scope_ref"] = "Production deployment"
        with self.assertRaisesRegex(ValueError, "included scope item"):
            self.propose(tasks=tasks)

    def test_wrong_department_compartment_pair_is_rejected(self):
        proposal = self.proposal(compartment="FINANCE")
        with self.assertRaisesRegex(ValueError, "department/compartment"):
            self.propose(proposal=proposal)


    def test_tampered_contract_snapshot_fails_before_queueing(self):
        result = self.propose()
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT plan_json FROM mission_plans WHERE mission_id=?",
                (result["contract"]["mission_id"],)).fetchone()
            plan_doc = json.loads(row[0])
            plan_doc["contract_snapshot"]["objective"] = "Tampered contract"
            db.execute("DROP TRIGGER IF EXISTS wi_mission_plans_content_immutable")
            db.execute("UPDATE mission_plans SET plan_json=? WHERE mission_id=?",
                (json.dumps(plan_doc), result["contract"]["mission_id"]))
        with self.assertRaisesRegex(PermissionError, "content failed digest"):
            self.dispatcher.approve_and_dispatch(
                mission_id=result["contract"]["mission_id"], plan_digest=result["plan_digest"],
                approval_ref="approval-bridge-tampered", owner_sessions=self.owner_sessions,
                owner_session=self.owner_session)
        with sqlite3.connect(self.database) as db:
            approvals = db.execute("SELECT COUNT(*) FROM mission_approvals WHERE mission_id=?",
                (result["contract"]["mission_id"],)).fetchone()[0]
            queued = db.execute("SELECT COUNT(*) FROM task_queue WHERE mission_id=?",
                (result["contract"]["mission_id"],)).fetchone()[0]
        self.assertEqual((approvals, queued), (0, 0))

if __name__ == "__main__":
    unittest.main()
