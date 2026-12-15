"""Authenticated bridge from a Founder MissionContract to an inert dispatch plan.

The bridge never starts execution. It verifies source provenance through the existing
JARVIS service, compiles bounded tasks against the contract envelope, and delegates
persistence/digesting to the canonical MissionPlanDispatcher.
"""
from __future__ import annotations

from typing import Any

from .agent_operating_system import _DATA_CLASS, _RISK
from .orchestration import build_plan


class JarvisMissionPlanBridge:
    def __init__(self, *, contract_service: Any, dispatcher: Any):
        if contract_service is None or not callable(getattr(contract_service, "prepare", None)):
            raise ValueError("Authenticated JARVIS MissionContract service is required")
        if dispatcher is None or not callable(getattr(dispatcher, "propose", None)):
            raise ValueError("Canonical MissionPlanDispatcher is required")
        owner_id = getattr(contract_service, "owner_id", None)
        if owner_id != "FGT" or getattr(dispatcher, "owner_id", None) != owner_id:
            raise ValueError("JARVIS bridge and MissionPlanDispatcher must use constitutional Owner FGT")
        contract_db = getattr(contract_service, "database", None)
        dispatcher_db = getattr(dispatcher, "database", None)
        from pathlib import Path
        if (not contract_db or not dispatcher_db
                or Path(contract_db).resolve() != Path(dispatcher_db).resolve()):
            raise ValueError("JARVIS bridge and MissionPlanDispatcher must share one canonical database")
        self.contract_service = contract_service
        self.dispatcher = dispatcher
        self.owner_id = owner_id

    @staticmethod
    def _max_antichain_width(tasks: list[dict[str, Any]],
                             execution_order: list[str] | tuple[str, ...]) -> int:
        """Compute the exact maximum number of mutually incomparable DAG tasks.

        Kahn layer width is not a safe concurrency bound: incomparable tasks can
        become ready at different depths. Dilworth's theorem gives the maximum
        antichain as |V| minus the maximum matching in the transitive-closure
        bipartite graph. Plans are bounded to 100 tasks, so deterministic
        augmenting-path matching is comfortably bounded.
        """
        children = {task["task_id"]: set() for task in tasks}
        for task in tasks:
            task_id = task["task_id"]
            for dependency in task.get("depends_on", []):
                children[dependency].add(task_id)
        descendants: dict[str, set[str]] = {}
        for task_id in reversed(execution_order):
            closure = set(children[task_id])
            for child in children[task_id]:
                closure.update(descendants[child])
            descendants[task_id] = closure

        matched_right: dict[str, str] = {}

        def augment(left_id: str, visited: set[str]) -> bool:
            for right_id in sorted(descendants[left_id]):
                if right_id in visited:
                    continue
                visited.add(right_id)
                previous = matched_right.get(right_id)
                if previous is None or augment(previous, visited):
                    matched_right[right_id] = left_id
                    return True
            return False

        matching_size = sum(
            1 for task_id in execution_order if augment(task_id, set()))
        return len(tasks) - matching_size

    def propose_plan(
        self, *, owner_token: str, founder_request_id: str,
        proposal: dict[str, Any], tasks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        prepared = self.contract_service.prepare(
            owner_token=owner_token, founder_request_id=founder_request_id, proposal=proposal)
        contract = prepared.get("contract")
        if not isinstance(contract, dict):
            raise RuntimeError("JARVIS did not return a MissionContract")
        if contract.get("status") != "READY_FOR_OWNER_REVIEW":
            return {
                "status": "HOLD_FOR_CLARIFICATION",
                "contract": contract,
                "contract_digest": contract.get("contract_digest"),
                "mission_persisted": False,
                "dispatch_permitted": False,
                "reason": "MissionContract has unresolved questions, reserved actions or a non-zero spend envelope",
            }
        if prepared.get("dispatch_permitted") is not False or prepared.get("mission_persisted") is not False:
            raise PermissionError("JARVIS MissionContract preparation unexpectedly carries execution authority")
        if not isinstance(tasks, list) or not 1 <= len(tasks) <= 100:
            raise ValueError("A contract plan must contain between 1 and 100 structured tasks")
        department = contract["department"]
        objective = contract["objective"]
        compartment = contract["compartment"]
        if self.dispatcher.department_compartments.get(department) != compartment:
            raise ValueError("MissionContract department/compartment does not match canonical dispatch policy")
        if (contract.get("mission_id") is None
                or contract.get("founder_request", {}).get("source_verified") is not True):
            raise PermissionError("Only a source-verified JARVIS MissionContract can become a dispatch plan")

        plan_tasks = []
        task_bindings = {}
        for raw_task in tasks:
            if not isinstance(raw_task, dict):
                raise ValueError("Every contract task must be an object")
            if "scope_ref" not in raw_task or "deliverable_refs" not in raw_task:
                raise ValueError("Every contract task requires scope_ref and deliverable_refs")
            task_id = raw_task.get("task_id")
            scope_ref = raw_task.get("scope_ref")
            deliverable_refs = raw_task.get("deliverable_refs")
            if not isinstance(task_id, str) or not task_id.strip():
                raise ValueError("Every contract task requires a non-empty task_id")
            if scope_ref not in contract.get("scope_in", []) or scope_ref in contract.get("scope_out", []):
                raise ValueError(f"Task {task_id} must map to an explicit included scope item")
            deliverable_ids = {item["deliverable_id"] for item in contract.get("deliverables", [])}
            if (not isinstance(deliverable_refs, list) or not deliverable_refs
                    or any(not isinstance(ref, str) or ref not in deliverable_ids for ref in deliverable_refs)
                    or len(deliverable_refs) != len(set(deliverable_refs))):
                raise ValueError(f"Task {task_id} must map to existing unique deliverables")
            task_bindings[task_id] = {
                "scope_ref": scope_ref, "deliverable_refs": sorted(deliverable_refs)}
            plan_tasks.append({key: value for key, value in raw_task.items()
                               if key not in {"scope_ref", "deliverable_refs"}})

        plan = build_plan(mission_id=contract["mission_id"], objective=objective, tasks=plan_tasks)
        data_ceiling = _DATA_CLASS.get(contract.get("data_classification"))
        risk_ceiling = _RISK.get(contract.get("risk_level"))
        if data_ceiling is None or risk_ceiling is None:
            raise ValueError("MissionContract classification or risk ceiling is unsupported")
        for task in tasks:
            if _DATA_CLASS[task["data_class"]] > data_ceiling:
                raise ValueError("Task data classification exceeds the MissionContract ceiling")
            if _RISK[task["risk_level"]] > risk_ceiling:
                raise ValueError("Task risk exceeds the MissionContract ceiling")

        required_criteria = set(contract.get("acceptance_tests", []))
        planned_criteria = {
            criterion
            for task in plan_tasks
            for criterion in task.get("acceptance_criteria", [])
        }
        missing_global = sorted(required_criteria - planned_criteria)
        if missing_global:
            raise ValueError(
                "Task plan omits mandatory global MissionContract acceptance tests: "
                + ", ".join(missing_global[:10]))
        for deliverable in contract.get("deliverables", []):
            assigned_criteria = {
                criterion
                for task in plan_tasks
                if deliverable["deliverable_id"] in task_bindings[task["task_id"]]["deliverable_refs"]
                for criterion in task.get("acceptance_criteria", [])
            }
            missing_deliverable = sorted(set(deliverable["acceptance_criteria"]) - assigned_criteria)
            if missing_deliverable:
                raise ValueError(
                    f"Tasks mapped to deliverable {deliverable['deliverable_id']} omit acceptance criteria: "
                    + ", ".join(missing_deliverable[:10]))

        parallel_limit = contract.get("resource_limits", {}).get("max_parallel_tasks")
        if isinstance(parallel_limit, bool) or not isinstance(parallel_limit, int) or parallel_limit < 1:
            raise ValueError("MissionContract max_parallel_tasks is invalid")
        concurrency_width = self._max_antichain_width(plan_tasks, plan.execution_order)
        if concurrency_width > parallel_limit:
            raise ValueError(
                f"Task DAG has {concurrency_width} parallel tasks (maximum antichain width of {concurrency_width}), "
                f"exceeding the contract limit {parallel_limit}")

        plan_result = self.dispatcher.propose(
            mission_id=contract["mission_id"], objective=objective,
            department=department, tasks=plan_tasks, actor_id=self.owner_id,
            contract_snapshot=contract, task_contract_bindings=task_bindings)
        return {
            "status": "PLAN_AWAITING_OWNER_APPROVAL",
            "contract": contract,
            "contract_digest": contract["contract_digest"],
            "plan": plan_result,
            "plan_digest": plan_result["plan_digest"],
            "task_count": len(plan.tasks),
            "execution_order": list(plan.execution_order),
            "mission_persisted": True,
            "dispatch_permitted": False,
            "execution_started": False,
        }
