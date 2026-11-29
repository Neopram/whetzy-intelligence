"""JARVIS-inspired planning primitives for WI's Director Orchestration Engine.

This module validates plans and routes only among pre-verified candidates. It does not call
LLMs, authorize tools or execute tasks; those belong to separate adapters and policy gates.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .clearance import DATA_CLASS_MINIMUM_CLEARANCE, RISK_ORDER


@dataclass(frozen=True)
class PlannedTask:
    """A validated unit of work with explicit dependencies and acceptance criteria."""
    task_id: str
    objective: str
    required_skill: str
    depends_on: tuple[str, ...]
    data_class: str
    acceptance_criteria: tuple[str, ...]
    risk_level: str


@dataclass(frozen=True)
class MissionPlan:
    """A dependency-ordered plan produced from a Director's structured proposal."""
    mission_id: str
    objective: str
    tasks: tuple[PlannedTask, ...]
    execution_order: tuple[str, ...]
    schema_version: str = "1.0.0"


def build_plan(*, mission_id: str, objective: str,
               tasks: list[dict[str, Any]]) -> MissionPlan:
    """Validate bounded task data, dependency uniqueness and an acyclic plan graph."""
    if (not isinstance(mission_id, str) or not mission_id.strip() or len(mission_id) > 128
            or not isinstance(objective, str) or not objective.strip() or len(objective) > 2048):
        raise ValueError("mission_id and objective must be non-empty bounded strings")
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= 100:
        raise ValueError("A mission plan must contain between 1 and 100 tasks")
    parsed: dict[str, PlannedTask] = {}
    allowed = {"task_id", "objective", "required_skill", "data_class", "risk_level",
               "depends_on", "acceptance_criteria"}
    limits = {"task_id": 128, "objective": 2048, "required_skill": 128,
              "data_class": 32, "risk_level": 16}
    for raw in tasks:
        if not isinstance(raw, dict):
            raise ValueError("Each task must be an object")
        if set(raw) - allowed:
            raise ValueError("Task contains unsupported fields")
        required = ("task_id", "objective", "required_skill", "data_class", "risk_level")
        if any(not isinstance(raw.get(key), str) or not raw[key].strip()
               or len(raw[key]) > limits[key] for key in required):
            raise ValueError("Every task needs bounded non-empty task_id, objective, required_skill, data_class and risk_level")
        if raw["risk_level"] not in RISK_ORDER or raw["risk_level"] == "R5":
            raise ValueError("Agent task risk_level must be R0-R4; R5 is prohibited")
        if raw["data_class"] not in DATA_CLASS_MINIMUM_CLEARANCE:
            raise ValueError("Agent task data_class must be PUBLIC, INTERNAL, CONFIDENTIAL or RESTRICTED")
        task_id = raw["task_id"]
        if task_id in parsed:
            raise ValueError(f"Duplicate task_id: {task_id}")
        dependencies = raw.get("depends_on", [])
        acceptance = raw.get("acceptance_criteria", [])
        if (not isinstance(dependencies, list) or len(dependencies) > 100
                or any(not isinstance(x, str) or not x.strip() or len(x) > 128 for x in dependencies)
                or len(dependencies) != len(set(dependencies))):
            raise ValueError("depends_on must contain unique bounded non-empty task IDs")
        if task_id in dependencies:
            raise ValueError(f"Task cannot depend on itself: {task_id}")
        if (not isinstance(acceptance, list) or not 1 <= len(acceptance) <= 32
                or any(not isinstance(x, str) or not x.strip() or len(x) > 512 for x in acceptance)):
            raise ValueError("Each task requires 1–32 bounded non-empty acceptance criteria")
        parsed[task_id] = PlannedTask(task_id, raw["objective"], raw["required_skill"],
            tuple(dependencies), raw["data_class"], tuple(acceptance), raw["risk_level"])
    for task in parsed.values():
        unknown = set(task.depends_on) - set(parsed)
        if unknown:
            raise ValueError(f"Unknown dependencies for {task.task_id}: {sorted(unknown)}")

    # Kahn's algorithm gives a deterministic topological order and detects cycles.
    incoming = {task_id: set(task.depends_on) for task_id, task in parsed.items()}
    order: list[str] = []
    ready = sorted(task_id for task_id, deps in incoming.items() if not deps)
    while ready:
        current = ready.pop(0)
        order.append(current)
        for task_id in sorted(incoming):
            if current in incoming[task_id]:
                incoming[task_id].remove(current)
                if not incoming[task_id] and task_id not in order and task_id not in ready:
                    ready.append(task_id)
                    ready.sort()
    if len(order) != len(parsed):
        raise ValueError("Mission task dependencies contain a cycle")
    return MissionPlan(mission_id, objective, tuple(parsed.values()), tuple(order))


def select_specialist(*, required_skill: str,
                      candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Choose the strongest evidenced candidate after availability and policy prechecks.

    The policy_eligible field must be supplied by the deterministic WI policy engine;
    this function never infers or grants permissions from skill, rank or performance.
    """
    if not required_skill.strip():
        raise ValueError("required_skill is required")
    eligible = []
    for candidate in candidates:
        if candidate.get("policy_eligible") is not True:
            continue
        if candidate.get("runtime_available") is not True:
            continue
        if candidate.get("skill_id") != required_skill or candidate.get("skill_status") != "VERIFIED":
            continue
        if not isinstance(candidate.get("evidence_ref"), str) or not candidate["evidence_ref"].strip():
            continue
        proficiency = candidate.get("proficiency")
        confidence = candidate.get("confidence")
        reliability = candidate.get("reliability")
        sample_size = candidate.get("sample_size")
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1
               for v in (proficiency, confidence, reliability)):
            continue
        if isinstance(sample_size, bool) or not isinstance(sample_size, int) or sample_size < 1:
            continue
        score = float(proficiency) * 0.5 + float(confidence) * 0.2 + float(reliability) * 0.3
        eligible.append((score, candidate))
    if not eligible:
        raise LookupError("No policy-eligible, available agent has verified evidence for this skill")
    score, winner = max(eligible, key=lambda item: (item[0], item[1].get("agent_id", "")))
    return {"agent_id": winner["agent_id"], "skill_id": required_skill,
            "evidence_ref": winner["evidence_ref"], "routing_score": round(score, 6),
            "sample_size": winner["sample_size"], "permissions_granted": False}
