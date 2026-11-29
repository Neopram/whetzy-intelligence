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
    def _max_ready_frontier(tasks: list[dict[str, Any]]) -> int:
        remaining = {task["task_id"]: set(task.get("depends_on", [])) for task in tasks}
        maximum = 0
        while remaining:
            ready = sorted(task_id for task_id, dependencies in remaining.items()
                           if not dependencies)
            if not ready:
                raise ValueError("Mission task graph is cyclic or has unresolved dependencies")
            maximum = max(maximum, len(ready))
            for task_id in ready:
                del remaining[task_id]
            for dependencies in remaining.values():
                dependencies.difference_update(ready)
        return maximum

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

        plan = build_plan(mission_id=contract["mission_id"], objective=objective, tasks=tasks)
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
        for deliverable in contract.get("deliverables", []):
            required_criteria.update(deliverable.get("acceptance_criteria", []))
        planned_criteria = {
            criterion
            for task in tasks
            for criterion in task.get("acceptance_criteria", [])
        }
        missing_criteria = sorted(required_criteria - planned_criteria)
        if missing_criteria:
            raise ValueError(
                "Task plan omits mandatory MissionContract acceptance criteria: "
                + ", ".join(missing_criteria[:10]))

        parallel_limit = contract.get("resource_limits", {}).get("max_parallel_tasks")
        if isinstance(parallel_limit, bool) or not isinstance(parallel_limit, int) or parallel_limit < 1:
            raise ValueError("MissionContract max_parallel_tasks is invalid")
        frontier = self._max_ready_frontier(tasks)
        if frontier > parallel_limit:
            raise ValueError(
                f"Task DAG may expose {frontier} parallel tasks, exceeding the contract limit {parallel_limit}")

        plan_result = self.dispatcher.propose(
            mission_id=contract["mission_id"], objective=objective,
            department=department, tasks=tasks, actor_id=self.owner_id,
            contract_snapshot=contract)
        return {
            "status": "PLAN_AWAITING_OWNER_APPROVAL",
            "contract": contract,
            "contract_digest": contract["contract_digest"],
            "plan": plan_result,
            "plan_digest": plan_result["plan_digest"],
            "task_count": len(plan["tasks"]),
            "execution_order": list(plan.execution_order),
            "mission_persisted": True,
            "dispatch_permitted": False,
            "execution_started": False,
        }
