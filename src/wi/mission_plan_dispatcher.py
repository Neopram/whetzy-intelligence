"""Owner-approved, atomic bridge from validated orchestration plans to durable tasks.

Planning is inert. Proposal persists a digest-bound draft; dispatch occurs only after
an authenticated Owner approves that exact digest. Mission, approval, tasks and ledger
events share one SQLite transaction so a partial task batch cannot be exposed.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now
from .orchestration import build_plan
from .clearance import COMPARTMENT_MINIMUM_CLEARANCE, authorize_clearance
from .scheduler import _validate_task_payload


class MissionPlanDispatcher:
    def __init__(self, *, database: str, ledger: EventLedger, owner_id: str,
                 principals: list[Any], department_compartments: dict[str, str] | None = None,
                 knowledge_registry: Any = None):
        if not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(Path(database).resolve())
        ledger_database = str(Path(ledger.database).resolve())
        if self.database != ledger_database:
            raise ValueError("MissionPlanDispatcher and EventLedger must use the same SQLite database")
        self.ledger = ledger
        self.owner_id = owner_id
        self.principals = {p.agent_id: p for p in principals}
        self.knowledge_registry = knowledge_registry
        if knowledge_registry is not None and Path(knowledge_registry.database).resolve() != Path(self.database).resolve():
            raise ValueError("MissionPlanDispatcher and KnowledgeRegistry must use the same SQLite database")
        if knowledge_registry is not None and not callable(
                getattr(knowledge_registry, "latest_assessment_in_transaction", None)):
            raise ValueError("KnowledgeRegistry must expose transaction-bound skill evidence reads")
        self.department_compartments = dict(department_compartments or {})
        if any(not isinstance(k, str) or not k.strip() or not isinstance(v, str)
               or v not in COMPARTMENT_MINIMUM_CLEARANCE
               for k, v in self.department_compartments.items()):
            raise ValueError("Department-to-compartment mapping contains an invalid entry")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS mission_plans (
                mission_id TEXT PRIMARY KEY, plan_json TEXT NOT NULL,
                plan_digest TEXT NOT NULL, department TEXT NOT NULL,
                status TEXT NOT NULL, created_by TEXT NOT NULL,
                approval_ref TEXT, created_at TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT '')""")
            plan_columns = {row[1] for row in db.execute("PRAGMA table_info(mission_plans)")}
            required_plan_columns = {"mission_id", "plan_json", "plan_digest",
                "department", "status", "created_by"}
            missing_plan_columns = required_plan_columns - plan_columns
            if missing_plan_columns:
                raise RuntimeError("Legacy mission_plans table is missing non-additive identity columns: "
                    + ", ".join(sorted(missing_plan_columns)))
            plan_additions = {
                "approval_ref": "TEXT",
                "created_at": "TEXT NOT NULL DEFAULT ''",
                "updated_at": "TEXT NOT NULL DEFAULT ''",
            }
            for column, definition in plan_additions.items():
                if column not in plan_columns:
                    db.execute(f"ALTER TABLE mission_plans ADD COLUMN {column} {definition}")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_mission_plans_digest ON mission_plans(mission_id,plan_digest)")

    @staticmethod
    def _plan_document(plan, *, department: str, compartment: str) -> dict[str, Any]:
        return {
            "schema_version": plan.schema_version,
            "mission_id": plan.mission_id,
            "department": department,
            "compartment": compartment,
            "objective": plan.objective,
            "execution_order": list(plan.execution_order),
            "tasks": [{
                "task_id": t.task_id, "objective": t.objective,
                "required_skill": t.required_skill, "depends_on": list(t.depends_on),
                "data_class": t.data_class, "acceptance_criteria": list(t.acceptance_criteria),
                "risk_level": t.risk_level,
            } for t in plan.tasks],
        }

    def propose(self, *, mission_id: str, objective: str, department: str,
                tasks: list[dict[str, Any]], actor_id: str) -> dict[str, Any]:
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ValueError("Authenticated actor is required")
        if actor_id != self.owner_id:
            raise PermissionError("Only the configured Owner may create dispatchable mission plans")
        if not isinstance(department, str) or not department.strip() or len(department) > 128:
            raise ValueError("department must be a non-empty identifier of at most 128 characters")
        if (not isinstance(mission_id, str) or not mission_id.strip() or len(mission_id) > 128
                or not isinstance(objective, str) or not objective.strip() or len(objective) > 2048):
            raise ValueError("Mission identity and objective must be non-empty bounded strings")
        compartment = self.department_compartments.get(department)
        if compartment not in COMPARTMENT_MINIMUM_CLEARANCE:
            raise ValueError("Mission department has no approved clearance compartment mapping")
        if not isinstance(tasks, list) or not 1 <= len(tasks) <= 100:
            raise ValueError("A mission plan must contain between 1 and 100 tasks")
        plan = build_plan(mission_id=mission_id, objective=objective, tasks=tasks)
        doc = self._plan_document(plan, department=department, compartment=compartment)
        raw = canonical_json(doc)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        now = utc_now()
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM missions WHERE mission_id=?", (mission_id,)).fetchone():
                raise ValueError("Mission ID already exists")
            db.execute("""INSERT INTO missions
                (mission_id,title,department,status,acceptance_json,owner_approval_required,
                 approval_ref,created_by,updated_at)
                VALUES (?,?,?,'AWAITING_APPROVAL',?,1,NULL,?,?)""",
                (mission_id, objective, department,
                 canonical_json([objective]), actor_id, now))
            db.execute("""INSERT INTO mission_plans
                (mission_id,plan_json,plan_digest,department,status,created_by,approval_ref,created_at,updated_at)
                VALUES (?,?,?,?,'AWAITING_APPROVAL',?,NULL,?,?)""",
                (mission_id, raw, digest, department, actor_id, now, now))
            self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="owner",
                domain=department, event_type="mission.plan.proposed", aggregate_id=mission_id,
                correlation_id=mission_id,
                payload={"plan_digest": digest, "task_count": len(plan.tasks),
                         "execution_order": list(plan.execution_order),
                         "execution_started": False})
        return {"mission_id": mission_id, "status": "AWAITING_APPROVAL",
                "plan_digest": digest, "task_count": len(plan.tasks),
                "execution_order": list(plan.execution_order), "dispatched": False}

    def approve_and_dispatch(self, *, mission_id: str, plan_digest: str,
                             approval_ref: str, owner_sessions: Any,
                             owner_session: str) -> dict[str, Any]:
        """Approve a plan only with a live Owner session verified in the dispatch transaction."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("MissionPlanDispatcher and OwnerSessionAuthority must share one database")
        if any(not isinstance(v, str) or not v.strip()
               for v in (mission_id, plan_digest, approval_ref)):
            raise ValueError("mission_id, exact plan_digest and approval_ref are required")
        if (len(mission_id) > 128 or len(approval_ref) > 128
                or not re.fullmatch(r"[a-f0-9]{64}", plan_digest)):
            raise ValueError("mission_id/approval_ref length or SHA-256 digest format is invalid")
        now = utc_now()
        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Authenticated session is not the configured Owner")
            owner_id = identity.owner_id
            row = db.execute("SELECT * FROM mission_plans WHERE mission_id=?",
                             (mission_id,)).fetchone()
            if row is None:
                raise KeyError(mission_id)
            if row["plan_digest"] != plan_digest:
                raise PermissionError("Approval digest does not match the stored plan")
            if row["status"] == "DISPATCHED":
                if row["approval_ref"] == approval_ref:
                    count = db.execute("SELECT COUNT(*) FROM task_queue WHERE mission_id=?",
                                       (mission_id,)).fetchone()[0]
                    return {"mission_id": mission_id, "status": "QUEUED",
                            "task_count": count, "dispatched": True, "idempotent_replay": True}
                raise ValueError("Plan has already been dispatched under another approval")
            if row["status"] != "AWAITING_APPROVAL":
                raise ValueError("Plan is not awaiting approval")
            doc = json.loads(row["plan_json"])
            task_by_id = {t["task_id"]: t for t in doc["tasks"]}
            current_compartment = self.department_compartments.get(row["department"])
            if (doc.get("department") != row["department"]
                    or doc.get("compartment") != current_compartment
                    or current_compartment not in COMPARTMENT_MINIMUM_CLEARANCE):
                raise PermissionError("Mission department/compartment policy changed after proposal; create a new plan")
            # The existing host-startup gate is not enough: qualifications can change
            # while the host remains alive. Re-read the canonical assessment projection
            # inside the same Owner-authenticated dispatch transaction.
            if self.knowledge_registry is None:
                raise LookupError("Canonical KnowledgeRegistry is required for evidence-bound dispatch")
            required_tables = {"task_queue", "missions", "mission_approvals"}
            present = {x[0] for x in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if not required_tables.issubset(present):
                raise RuntimeError("Runtime scheduler schema is not provisioned")
            active_rows = db.execute("""SELECT assigned_agent_id,COUNT(*) FROM task_queue
                WHERE assigned_agent_id IS NOT NULL AND status NOT IN ('COMPLETED','CANCELLED')
                GROUP BY assigned_agent_id""").fetchall()
            active_load = {entry[0]: int(entry[1]) for entry in active_rows}
            planned_load: dict[str, int] = {}
            assignments = {}
            assignment_evidence = {}
            assignment_load_at_selection = {}
            for task_id in doc["execution_order"]:
                task = task_by_id[task_id]
                candidates = []
                for principal in self.principals.values():
                    if (row["department"] not in principal.departments
                            or task["required_skill"] not in principal.skills):
                        continue
                    decision = authorize_clearance(level=principal.clearance_level,
                        compartments=principal.compartments,
                        required_compartment=doc["compartment"], risk=task["risk_level"],
                        data_class=task["data_class"])
                    if not decision.allowed:
                        continue
                    evidence = self.knowledge_registry.latest_assessment_in_transaction(
                        db, learner_id=principal.agent_id, skill_id=task["required_skill"],
                        runtime_version=principal.runtime_version)
                    if evidence is None:
                        continue
                    current_load = active_load.get(principal.agent_id, 0) + planned_load.get(principal.agent_id, 0)
                    candidates.append((current_load, -evidence["score"], -evidence["sample_size"],
                                       principal.agent_id, evidence))
                if not candidates:
                    raise LookupError("No runtime principal has current independent skill evidence and compatible department/compartment/risk clearance")
                selected_load, _, _, selected_id, evidence = sorted(
                    candidates, key=lambda item: (item[0], item[1], item[2], item[3])
                )[0]
                assignments[task_id] = selected_id
                assignment_evidence[task_id] = evidence
                assignment_load_at_selection[task_id] = selected_load
                planned_load[selected_id] = planned_load.get(selected_id, 0) + 1
            db.execute("""INSERT INTO mission_approvals
                (approval_ref,mission_id,approved_by,action_digest,approved_at)
                VALUES (?,?,?,?,?)""",
                (approval_ref, mission_id, owner_id, plan_digest, now))
            changed = db.execute("""UPDATE missions SET status='QUEUED',
                approval_ref=?,updated_at=? WHERE mission_id=? AND status='AWAITING_APPROVAL'""",
                (approval_ref, now, mission_id)).rowcount
            if changed != 1:
                raise ValueError("Mission state changed concurrently")
            for task_id in doc["execution_order"]:
                task = task_by_id[task_id]
                evidence = assignment_evidence[task_id]
                payload = {"objective": task["objective"],
                           "acceptance_criteria": task["acceptance_criteria"],
                           "compartment": doc["compartment"],
                           "data_class": task["data_class"], "risk_level": task["risk_level"],
                           "plan_digest": plan_digest,
                           "skill_assessment_id": evidence["assessment_id"],
                           "skill_score": evidence["score"],
                           "skill_sample_size": evidence["sample_size"],
                           "skill_evidence_ref": evidence["evidence_ref"],
                           "skill_rubric_version": evidence["rubric_version"],
                           "skill_runtime_version": evidence["runtime_version"]}
                assigned_agent_id = assignments[task_id]
                if (not isinstance(assigned_agent_id, str) or not assigned_agent_id.strip()
                        or len(assigned_agent_id) > 128):
                    raise ValueError("Assigned runtime principal ID must be a bounded non-empty identifier")
                # This direct atomic writer must preserve TaskScheduler.enqueue's
                # payload safety contract even though it deliberately bypasses enqueue.
                _validate_task_payload(payload)
                payload_json = canonical_json(payload)
                if len(payload_json.encode("utf-8")) > 32768:
                    raise ValueError("Task payload exceeds the scheduler's 32 KiB metadata limit")
                db.execute("""INSERT INTO task_queue
                    (task_id,mission_id,title,department,assigned_agent_id,required_skill,status,
                     payload_json,checkpoint_ref,checkpoint_hash,attempt_count,max_attempts,
                     lease_owner,lease_expires_at,lease_token,evidence_refs_json,depends_on_json,
                     last_error,created_at,updated_at)
                    VALUES (?,?,?,?,?,?,'QUEUED',?,NULL,NULL,0,3,NULL,NULL,NULL,'[]',?,NULL,?,?)""",
                    (task_id, mission_id, task["objective"], row["department"],
                     assigned_agent_id, task["required_skill"], payload_json,
                     canonical_json(task["depends_on"]), now, now))
                self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                    domain=row["department"], event_type="task.queued", aggregate_id=task_id,
                    correlation_id=mission_id,
                    payload={"mission_id": mission_id, "assigned_agent_id": assignments[task_id],
                             "required_skill": task["required_skill"],
                             "skill_assessment_id": assignment_evidence[task_id]["assessment_id"],
                             "skill_score": assignment_evidence[task_id]["score"],
                             "skill_sample_size": assignment_evidence[task_id]["sample_size"],
                             "skill_evidence_ref": assignment_evidence[task_id]["evidence_ref"],
                             "skill_rubric_version": assignment_evidence[task_id]["rubric_version"],
                             "skill_runtime_version": assignment_evidence[task_id]["runtime_version"],
                             "active_load_at_selection": assignment_load_at_selection[task_id],
                             "depends_on": task["depends_on"], "plan_digest": plan_digest})
            db.execute("""UPDATE mission_plans SET status='DISPATCHED',approval_ref=?,updated_at=?
                WHERE mission_id=? AND status='AWAITING_APPROVAL'""",
                (approval_ref, now, mission_id))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain=row["department"], event_type="mission.plan.dispatched",
                aggregate_id=mission_id, correlation_id=mission_id,
                payload={"plan_digest": plan_digest, "approval_ref": approval_ref,
                         "task_count": len(doc["tasks"]), "execution_started": False})
        return {"mission_id": mission_id, "status": "QUEUED",
                "task_count": len(doc["tasks"]), "dispatched": True,
                "execution_started": False, "approval_ref": approval_ref,
                "assignments": assignments,
                "skill_evidence": {task_id: {
                    "assessment_id": item["assessment_id"],
                    "evidence_ref": item["evidence_ref"],
                    "score": item["score"],
                    "sample_size": item["sample_size"],
                    "runtime_version": item["runtime_version"],
                } for task_id, item in assignment_evidence.items()}}
