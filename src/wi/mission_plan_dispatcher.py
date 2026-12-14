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
            db.execute("""CREATE TRIGGER IF NOT EXISTS wi_mission_plans_content_immutable
                BEFORE UPDATE OF mission_id,plan_json,plan_digest,department,created_by ON mission_plans
                BEGIN SELECT RAISE(ABORT,'mission plan content is immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS wi_mission_plans_no_delete
                BEFORE DELETE ON mission_plans
                BEGIN SELECT RAISE(ABORT,'mission plans are append-only'); END""")

    @staticmethod
    def _validate_contract_snapshot(snapshot: dict[str, Any], *, mission_id: str,
                                    objective: str, department: str,
                                    compartment: str) -> dict[str, Any]:
        """Verify an authenticated, non-authorizing Founder MissionContract snapshot."""
        if not isinstance(snapshot, dict):
            raise ValueError("contract_snapshot must be a JSON object")
        try:
            normalized = json.loads(canonical_json(snapshot))
        except (TypeError, ValueError) as exc:
            raise ValueError("contract_snapshot must be canonical JSON-safe data") from exc
        digest = normalized.get("contract_digest")
        if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError("contract_snapshot requires a SHA-256 contract_digest")
        digest_input = dict(normalized)
        digest_input.pop("contract_digest", None)
        calculated = hashlib.sha256(canonical_json(digest_input).encode("utf-8")).hexdigest()
        if calculated != digest:
            raise ValueError("MissionContract snapshot digest failed verification")
        scope_in = normalized.get("scope_in")
        scope_out = normalized.get("scope_out")
        if (not isinstance(scope_in, list) or not isinstance(scope_out, list)
                or set(scope_in) & set(scope_out)):
            raise ValueError("MissionContract input and excluded scopes must be valid and disjoint")
        source = normalized.get("founder_request")
        if (not isinstance(source, dict)
                or source.get("requester") != "FGT"
                or source.get("channel") != "FOUNDER_DIRECT_LINE"
                or source.get("source_verified") is not True
                or source.get("source_verification") !=
                    "OWNER_SESSION_COORDINATION_ROW_AND_EVENTLEDGER_HASH_CHAIN"
                or not isinstance(source.get("request_id"), str)
                or not source.get("request_id").strip()
                or not isinstance(source.get("request_sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", source.get("request_sha256", ""))):
            raise ValueError("MissionContract Founder Direct Line provenance is not verified")
        if (normalized.get("schema_version") != "1.0.0"
                or normalized.get("status") != "READY_FOR_OWNER_REVIEW"
                or normalized.get("owner_approval_required") is not True
                or normalized.get("dispatch_permitted") is not False
                or normalized.get("authorization_effect") != "NONE"
                or normalized.get("hold_reasons") != []
                or normalized.get("mission_id") != mission_id
                or normalized.get("objective") != objective
                or normalized.get("department") != department
                or normalized.get("compartment") != compartment):
            raise ValueError("MissionContract identity, readiness or authority invariants do not match the plan")
        return normalized

    @staticmethod
    def _validate_task_contract_bindings(bindings: dict[str, Any], tasks: list[dict[str, Any]],
                                         contract_snapshot: dict[str, Any]) -> dict[str, Any]:
        """Bind every task to an included scope item and one or more deliverables."""
        if not isinstance(bindings, dict):
            raise ValueError("Contract-bound plans require task_contract_bindings")
        task_ids = {task["task_id"] for task in tasks}
        if set(bindings) != task_ids:
            raise ValueError("Every task must have exactly one contract binding")
        scope_in = set(contract_snapshot.get("scope_in", []))
        scope_out = set(contract_snapshot.get("scope_out", []))
        if scope_in & scope_out:
            raise ValueError("MissionContract input and excluded scopes overlap")
        deliverables = {
            item["deliverable_id"]: set(item["acceptance_criteria"])
            for item in contract_snapshot.get("deliverables", [])
        }
        referenced = set()
        covered_by_deliverable = {key: set() for key in deliverables}
        normalized = {}
        for task in tasks:
            task_id = task["task_id"]
            binding = bindings.get(task_id)
            if not isinstance(binding, dict) or set(binding) != {"scope_ref", "deliverable_refs"}:
                raise ValueError("Each task contract binding requires exactly scope_ref and deliverable_refs")
            scope_ref = binding.get("scope_ref")
            if not isinstance(scope_ref, str) or scope_ref not in scope_in or scope_ref in scope_out:
                raise ValueError(f"Task {task_id} must reference one explicit included scope item")
            refs = binding.get("deliverable_refs")
            if (not isinstance(refs, list) or not refs
                    or any(not isinstance(ref, str) or ref not in deliverables for ref in refs)
                    or len(refs) != len(set(refs))):
                raise ValueError(f"Task {task_id} must reference existing unique deliverables")
            for ref in refs:
                referenced.add(ref)
                covered_by_deliverable[ref].update(task.get("acceptance_criteria", []))
            normalized[task_id] = {"scope_ref": scope_ref, "deliverable_refs": sorted(refs)}
        if referenced != set(deliverables):
            missing = sorted(set(deliverables) - referenced)
            raise ValueError("Every MissionContract deliverable must be assigned to a task: "
                             + ", ".join(missing[:10]))
        for deliverable_id, criteria in deliverables.items():
            missing = sorted(criteria - covered_by_deliverable[deliverable_id])
            if missing:
                raise ValueError(
                    f"Tasks assigned to deliverable {deliverable_id} omit acceptance criteria: "
                    + ", ".join(missing[:10]))
        return normalized

    @staticmethod
    def _plan_document(plan, *, department: str, compartment: str,
                       contract_snapshot: dict[str, Any] | None = None,
                       task_contract_bindings: dict[str, Any] | None = None) -> dict[str, Any]:
        document = {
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
        if contract_snapshot is not None:
            document["contract_snapshot"] = contract_snapshot
        if task_contract_bindings is not None:
            document["task_contract_bindings"] = task_contract_bindings
        return document

    def propose(self, *, mission_id: str, objective: str, department: str,
                tasks: list[dict[str, Any]], actor_id: str,
                contract_snapshot: dict[str, Any] | None = None,
                task_contract_bindings: dict[str, Any] | None = None) -> dict[str, Any]:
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
        normalized_contract = None
        if contract_snapshot is not None:
            normalized_contract = self._validate_contract_snapshot(
                contract_snapshot, mission_id=mission_id, objective=objective,
                department=department, compartment=compartment)
        plan = build_plan(mission_id=mission_id, objective=objective, tasks=tasks)
        normalized_bindings = None
        if normalized_contract is not None:
            parsed_tasks = [{
                "task_id": task.task_id,
                "acceptance_criteria": list(task.acceptance_criteria),
            } for task in plan.tasks]
            normalized_bindings = self._validate_task_contract_bindings(
                task_contract_bindings, parsed_tasks, normalized_contract)
        elif task_contract_bindings is not None:
            raise ValueError("Task contract bindings require an authenticated MissionContract snapshot")
        doc = self._plan_document(plan, department=department, compartment=compartment,
                                  contract_snapshot=normalized_contract,
                                  task_contract_bindings=normalized_bindings)
        raw = canonical_json(doc)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        now = utc_now()
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            existing_mission = db.execute(
                """SELECT status,department,created_by,approval_ref,title,acceptance_json,
                          owner_approval_required
                   FROM missions WHERE mission_id=?""", (mission_id,)).fetchone()
            existing_plan = db.execute(
                """SELECT plan_json,plan_digest,department,status,created_by,approval_ref
                   FROM mission_plans WHERE mission_id=?""", (mission_id,)).fetchone()
            if existing_mission is not None or existing_plan is not None:
                # A retry after a lost proposal response must return the exact inert
                # proposal, never create a second mission or silently replace content.
                if existing_mission is None or existing_plan is None:
                    raise ValueError("Mission ID collision: mission and plan records are incomplete")
                if (existing_mission[0] != "AWAITING_APPROVAL"
                        or existing_plan[3] != "AWAITING_APPROVAL"
                        or existing_mission[1] != department
                        or existing_plan[2] != department
                        or existing_mission[2] != actor_id
                        or existing_plan[4] != actor_id
                        or existing_mission[3] is not None
                        or existing_plan[5] is not None
                        or existing_mission[4] != objective
                        or existing_mission[5] != canonical_json([objective])
                        or existing_mission[6] != 1):
                    raise ValueError("Mission ID already exists with altered metadata or has advanced beyond inert proposal state")
                stored_json, stored_digest = existing_plan[0], existing_plan[1]
                if (not isinstance(stored_json, str) or not isinstance(stored_digest, str)
                        or stored_json != raw or stored_digest != digest
                        or hashlib.sha256(stored_json.encode("utf-8")).hexdigest() != stored_digest):
                    raise ValueError("Mission ID already exists with different or altered proposal content")
                present_tables = {item[0] for item in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                required_tables = {"task_queue", "mission_approvals", "ledger_events"}
                if not required_tables.issubset(present_tables):
                    raise PermissionError("Inert proposal replay evidence schema is incomplete")
                queued_count = db.execute(
                    "SELECT COUNT(*) FROM task_queue WHERE mission_id=?", (mission_id,)).fetchone()[0]
                approval_count = db.execute(
                    "SELECT COUNT(*) FROM mission_approvals WHERE mission_id=?", (mission_id,)).fetchone()[0]
                dispatch_event_count = db.execute(
                    """SELECT COUNT(*) FROM ledger_events
                       WHERE aggregate_id=? AND event_type='mission.plan.dispatched'""",
                    (mission_id,)).fetchone()[0]
                task_event_count = db.execute(
                    """SELECT COUNT(*) FROM ledger_events
                       WHERE correlation_id=? AND event_type LIKE 'task.%'""",
                    (mission_id,)).fetchone()[0]
                approval_event_count = db.execute(
                    """SELECT COUNT(*) FROM ledger_events
                       WHERE aggregate_id=? AND event_type IN ('mission.owner_approved','mission.status_changed')""",
                    (mission_id,)).fetchone()[0]
                if queued_count or approval_count or dispatch_event_count or task_event_count or approval_event_count:
                    raise PermissionError("Inert proposal replay found approval, dispatch or task lifecycle evidence")
                chain_valid, first_bad_event_id = self.ledger.verify_chain_in_transaction(db)
                if not chain_valid:
                    raise PermissionError(
                        "EventLedger integrity verification failed at event "
                        + str(first_bad_event_id))
                proposal_events = db.execute(
                    """SELECT actor_id,domain,correlation_id,payload_json
                       FROM ledger_events
                       WHERE aggregate_id=? AND event_type='mission.plan.proposed'
                       ORDER BY event_id""", (mission_id,)).fetchall()
                if (len(proposal_events) != 1
                        or proposal_events[0][0] != actor_id
                        or proposal_events[0][1] != department
                        or proposal_events[0][2] != mission_id):
                    raise PermissionError("Existing proposal does not have exactly one matching Owner ledger event")
                try:
                    existing_event = json.loads(proposal_events[0][3])
                except (TypeError, ValueError) as exc:
                    raise PermissionError("Existing proposal ledger payload is malformed") from exc
                if (not isinstance(existing_event, dict)
                        or existing_event.get("plan_digest") != digest
                        or existing_event.get("task_count") != len(plan.tasks)
                        or existing_event.get("execution_order") != list(plan.execution_order)
                        or existing_event.get("execution_started") is not False):
                    raise PermissionError("Existing proposal ledger evidence does not match the exact plan")
                if normalized_contract is not None:
                    source = normalized_contract["founder_request"]
                    if (existing_event.get("contract_digest") != normalized_contract["contract_digest"]
                            or existing_event.get("founder_request_id") != source["request_id"]
                            or existing_event.get("founder_request_sha256") != source["request_sha256"]):
                        raise PermissionError("Existing proposal ledger does not match MissionContract provenance")
                elif any(key in existing_event for key in
                         ("contract_digest", "founder_request_id", "founder_request_sha256")):
                    raise PermissionError("Existing proposal ledger claims an absent MissionContract")
                result = {"mission_id": mission_id, "status": "AWAITING_APPROVAL",
                    "plan_digest": digest, "task_count": len(plan.tasks),
                    "execution_order": list(plan.execution_order), "dispatched": False,
                    "contract_bound": normalized_contract is not None,
                    "idempotent_replay": True}
                if normalized_contract is not None:
                    result["contract_digest"] = normalized_contract["contract_digest"]
                return result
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
            proposal_event = {"plan_digest": digest, "task_count": len(plan.tasks),
                "execution_order": list(plan.execution_order), "execution_started": False}
            if normalized_contract is not None:
                proposal_event.update({
                    "contract_digest": normalized_contract["contract_digest"],
                    "founder_request_id": normalized_contract["founder_request"]["request_id"],
                    "founder_request_sha256": normalized_contract["founder_request"]["request_sha256"],
                })
            self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="owner",
                domain=department, event_type="mission.plan.proposed", aggregate_id=mission_id,
                correlation_id=mission_id, payload=proposal_event)
        result = {"mission_id": mission_id, "status": "AWAITING_APPROVAL",
                  "plan_digest": digest, "task_count": len(plan.tasks),
                  "execution_order": list(plan.execution_order), "dispatched": False,
                  "contract_bound": normalized_contract is not None}
        if normalized_contract is not None:
            result["contract_digest"] = normalized_contract["contract_digest"]
        return result

    def _verify_founder_source_in_transaction(self, db: sqlite3.Connection, *,
                                               contract_snapshot: dict[str, Any],
                                               owner_id: str) -> None:
        """Revalidate the original Founder Direct Line row at the approval boundary."""
        source = contract_snapshot["founder_request"]
        request_id = source["request_id"]
        row = db.execute(
            """SELECT message_id,correlation_id,sender_id,recipient_id,message_type,
                      priority,subject,body,evidence_json,payload_digest
               FROM coordination_messages WHERE message_id=?""", (request_id,)
        ).fetchone()
        if (row is None or row["message_id"] != request_id
                or row["sender_id"] != owner_id or source.get("requester") != owner_id
                or row["recipient_id"] != "JARVIS" or row["message_type"] != "MESSAGE"
                or row["correlation_id"] != request_id
                or not isinstance(row["subject"], str) or not row["subject"].strip()
                or not isinstance(row["body"], str) or not row["body"].strip()):
            raise PermissionError("Founder Direct Line source row is missing or no longer matches the FGT request")
        try:
            evidence_refs = json.loads(row["evidence_json"])
        except (TypeError, ValueError) as exc:
            raise PermissionError("Founder Direct Line evidence metadata is malformed") from exc
        if (not isinstance(evidence_refs, list) or len(evidence_refs) > 30
                or any(not isinstance(item, str) or not item.strip() or len(item) > 500
                       for item in evidence_refs)):
            raise PermissionError("Founder Direct Line evidence references are malformed")
        source_payload = {
            "correlation_id": row["correlation_id"], "sender_id": row["sender_id"],
            "recipient_id": row["recipient_id"], "message_type": row["message_type"],
            "priority": row["priority"], "subject": row["subject"], "body": row["body"],
            "evidence_refs": evidence_refs,
        }
        computed_digest = hashlib.sha256(
            canonical_json(source_payload).encode("utf-8")).hexdigest()
        if (row["payload_digest"] != computed_digest
                or source.get("request_sha256") != computed_digest):
            raise PermissionError("Founder Direct Line source message digest failed integrity verification")
        events = db.execute(
            """SELECT actor_id,actor_version,domain,correlation_id,payload_json
               FROM ledger_events WHERE aggregate_id=? AND event_type='coordination.message_sent'
               ORDER BY event_id""", (request_id,)
        ).fetchall()
        try:
            event_payload = json.loads(events[0]["payload_json"]) if len(events) == 1 else None
        except (TypeError, ValueError):
            event_payload = None
        if (not isinstance(event_payload, dict)
                or events[0]["actor_id"] != owner_id
                or events[0]["actor_version"] != "coordination-v1"
                or events[0]["domain"] != "coordination"
                or events[0]["correlation_id"] != row["correlation_id"]
                or event_payload.get("payload_digest") != computed_digest
                or event_payload.get("recipient_id") != row["recipient_id"]
                or event_payload.get("message_type") != row["message_type"]
                or event_payload.get("priority") != row["priority"]
                or event_payload.get("subject") != row["subject"]
                or event_payload.get("evidence_count") != len(evidence_refs)):
            raise PermissionError("Founder Direct Line source does not match its EventLedger evidence")

    def _verify_dispatched_replay(self, db: sqlite3.Connection, *, mission_id: str,
                                  plan_row: sqlite3.Row, plan_doc: dict[str, Any],
                                  owner_id: str, approval_ref: str) -> dict[str, Any]:
        """Prove that a replay refers to the exact durable dispatch already committed."""
        required_tables = {"missions", "mission_approvals", "task_queue", "ledger_events"}
        present = {item[0] for item in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if not required_tables.issubset(present):
            raise PermissionError("Dispatched mission replay evidence schema is incomplete")

        mission = db.execute(
            "SELECT status,approval_ref FROM missions WHERE mission_id=?", (mission_id,)
        ).fetchone()
        approvals = db.execute(
            """SELECT approval_ref,mission_id,approved_by,action_digest
               FROM mission_approvals WHERE mission_id=?""", (mission_id,)
        ).fetchall()
        if (mission is None or mission["status"] not in {
                "QUEUED", "RUNNING", "AWAITING_REVIEW", "COMPLETED", "PENDING",
                "FAILED", "BLOCKED", "BLOCKED_RECONCILIATION", "CANCELLED", "RESERVED"}
                or mission["approval_ref"] != approval_ref
                or plan_row["approval_ref"] != approval_ref
                or len(approvals) != 1
                or approvals[0]["approval_ref"] != approval_ref
                or approvals[0]["mission_id"] != mission_id
                or approvals[0]["approved_by"] != owner_id
                or approvals[0]["action_digest"] != plan_row["plan_digest"]):
            raise PermissionError("Dispatched mission approval projection is inconsistent")

        dispatch_events = db.execute(
            """SELECT actor_id,domain,correlation_id,payload_json FROM ledger_events
               WHERE aggregate_id=? AND event_type='mission.plan.dispatched'
               ORDER BY event_id""", (mission_id,)
        ).fetchall()
        try:
            dispatch_payload = json.loads(dispatch_events[0]["payload_json"]) if len(dispatch_events) == 1 else None
        except (TypeError, ValueError):
            dispatch_payload = None
        expected_tasks = {task["task_id"]: task for task in plan_doc.get("tasks", [])}
        if (not isinstance(dispatch_payload, dict) or len(dispatch_events) != 1
                or dispatch_events[0]["actor_id"] != owner_id
                or dispatch_events[0]["domain"] != plan_row["department"]
                or dispatch_events[0]["correlation_id"] != mission_id
                or dispatch_payload.get("plan_digest") != plan_row["plan_digest"]
                or dispatch_payload.get("approval_ref") != approval_ref
                or dispatch_payload.get("task_count") != len(expected_tasks)
                or dispatch_payload.get("execution_started") is not False):
            raise PermissionError("Dispatched mission ledger evidence is inconsistent")

        queue_rows = db.execute(
            """SELECT task_id,mission_id,title,department,assigned_agent_id,required_skill,
                      status,payload_json,depends_on_json
               FROM task_queue WHERE mission_id=?""", (mission_id,)
        ).fetchall()
        if (len(queue_rows) != len(expected_tasks)
                or {item["task_id"] for item in queue_rows} != set(expected_tasks)):
            raise PermissionError("Dispatched mission task queue does not match the canonical plan")

        queued_events = db.execute(
            """SELECT actor_id,domain,aggregate_id,correlation_id,payload_json
               FROM ledger_events WHERE event_type='task.queued' AND correlation_id=?
               ORDER BY event_id""", (mission_id,)
        ).fetchall()
        if (len(queued_events) != len(expected_tasks)
                or {item["aggregate_id"] for item in queued_events} != set(expected_tasks)):
            raise PermissionError("Dispatched mission task ledger evidence is incomplete or duplicated")
        event_by_task = {item["aggregate_id"]: item for item in queued_events}

        status_counts: dict[str, int] = {}
        for queued in queue_rows:
            task = expected_tasks[queued["task_id"]]
            try:
                payload = json.loads(queued["payload_json"])
                event_payload = json.loads(event_by_task[queued["task_id"]]["payload_json"])
                dependencies = json.loads(queued["depends_on_json"])
            except (TypeError, ValueError, KeyError) as exc:
                raise PermissionError("Dispatched task evidence contains malformed JSON") from exc
            event = event_by_task[queued["task_id"]]
            expected_dependencies = task.get("depends_on", [])
            if (queued["mission_id"] != mission_id
                    or queued["title"] != task["objective"]
                    or queued["department"] != plan_row["department"]
                    or queued["required_skill"] != task["required_skill"]
                    or dependencies != expected_dependencies
                    or not isinstance(payload, dict)
                    or payload.get("objective") != task["objective"]
                    or payload.get("acceptance_criteria") != task["acceptance_criteria"]
                    or payload.get("compartment") != plan_doc.get("compartment")
                    or payload.get("data_class") != task["data_class"]
                    or payload.get("risk_level") != task["risk_level"]
                    or payload.get("plan_digest") != plan_row["plan_digest"]
                    or payload.get("depends_on") not in (None, expected_dependencies)
                    or event["actor_id"] != owner_id
                    or event["domain"] != plan_row["department"]
                    or event["correlation_id"] != mission_id
                    or not isinstance(event_payload, dict)
                    or event_payload.get("mission_id") != mission_id
                    or event_payload.get("plan_digest") != plan_row["plan_digest"]
                    or event_payload.get("assigned_agent_id") != queued["assigned_agent_id"]
                    or event_payload.get("required_skill") != task["required_skill"]
                    or event_payload.get("depends_on") != expected_dependencies):
                raise PermissionError("Dispatched task row or task.queued evidence does not match the plan")
            for key in ("skill_assessment_id", "skill_score", "skill_sample_size",
                        "skill_evidence_ref", "skill_rubric_version", "skill_runtime_version"):
                if (key not in payload or key not in event_payload
                        or payload.get(key) != event_payload.get(key)):
                    raise PermissionError("Dispatched task skill evidence does not match its ledger event")
            status_counts[queued["status"]] = status_counts.get(queued["status"], 0) + 1

        return {
            "task_count": len(expected_tasks),
            "task_status_counts": status_counts,
            "mission_status": mission["status"],
            "execution_started": any(status not in {"QUEUED", "CANCELLED"}
                                     for status in status_counts),
        }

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
            doc = json.loads(row["plan_json"])
            recalculated_plan_digest = hashlib.sha256(
                canonical_json(doc).encode("utf-8")).hexdigest()
            if recalculated_plan_digest != row["plan_digest"]:
                raise PermissionError("Stored mission plan content failed digest verification")
            chain_valid, first_bad_event_id = self.ledger.verify_chain_in_transaction(db)
            if not chain_valid:
                raise PermissionError(
                    "EventLedger integrity verification failed at event "
                    + str(first_bad_event_id))
            proposal_events = db.execute("""SELECT actor_id,domain,correlation_id,payload_json
                FROM ledger_events WHERE aggregate_id=? AND event_type='mission.plan.proposed'
                ORDER BY event_id""", (mission_id,)).fetchall()
            if (len(proposal_events) != 1
                    or proposal_events[0][0] != owner_id
                    or proposal_events[0][1] != row["department"]
                    or proposal_events[0][2] != mission_id):
                raise PermissionError("Mission plan does not have one matching Owner proposal event")
            try:
                proposal_event = json.loads(proposal_events[0][3])
            except (TypeError, ValueError) as exc:
                raise PermissionError("Mission plan proposal ledger payload is malformed") from exc
            if (not isinstance(proposal_event, dict)
                    or proposal_event.get("plan_digest") != row["plan_digest"]
                    or proposal_event.get("task_count") != len(doc.get("tasks", []))):
                raise PermissionError("Mission plan proposal ledger digest/count mismatch")
            current_compartment = self.department_compartments.get(row["department"])
            if (doc.get("mission_id") != mission_id
                    or doc.get("department") != row["department"]
                    or doc.get("compartment") != current_compartment
                    or current_compartment not in COMPARTMENT_MINIMUM_CLEARANCE):
                raise PermissionError("Mission identity/department/compartment policy changed after proposal; create a new plan")
            contract_snapshot = doc.get("contract_snapshot")
            if contract_snapshot is not None:
                contract_snapshot = self._validate_contract_snapshot(
                    contract_snapshot, mission_id=mission_id, objective=doc.get("objective"),
                    department=row["department"], compartment=current_compartment)
                source = contract_snapshot["founder_request"]
                self._verify_founder_source_in_transaction(
                    db, contract_snapshot=contract_snapshot, owner_id=owner_id)
                if (proposal_event.get("contract_digest") != contract_snapshot["contract_digest"]
                        or proposal_event.get("founder_request_id") != source["request_id"]
                        or proposal_event.get("founder_request_sha256") != source["request_sha256"]):
                    raise PermissionError("MissionContract and proposal ledger evidence do not match")
            elif any(key in proposal_event for key in
                     ("contract_digest", "founder_request_id", "founder_request_sha256")):
                raise PermissionError("Proposal ledger claims a MissionContract that is absent from the plan")
            task_by_id = {task["task_id"]: task for task in doc["tasks"]}
            if row["status"] == "DISPATCHED":
                if row["approval_ref"] == approval_ref:
                    replay = self._verify_dispatched_replay(
                        db, mission_id=mission_id, plan_row=row, plan_doc=doc,
                        owner_id=owner_id, approval_ref=approval_ref)
                    return {"mission_id": mission_id, "status": "QUEUED",
                            "task_count": replay["task_count"], "dispatched": True,
                            "idempotent_replay": True,
                            "mission_status": replay["mission_status"],
                            "task_status_counts": replay["task_status_counts"],
                            "execution_started": replay["execution_started"],
                            "approval_ref": approval_ref}
                raise ValueError("Plan has already been dispatched under another approval")
            if row["status"] != "AWAITING_APPROVAL":
                raise ValueError("Plan is not awaiting approval")
            if contract_snapshot is not None:
                try:
                    self._validate_task_contract_bindings(
                        doc.get("task_contract_bindings"), doc["tasks"], contract_snapshot)
                except (KeyError, TypeError, ValueError) as exc:
                    raise PermissionError("Persisted task-to-contract scope/deliverable bindings are invalid") from exc
            elif "task_contract_bindings" in doc:
                raise PermissionError("Unbound plan contains contract-only task bindings")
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
