"""Read-only, evidence-bound lifecycle projection for a dispatched mission plan."""
from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from typing import Any


class MissionLifecycleIntegrityError(ValueError):
    """Raised when mutable task state cannot be reconciled with its approved plan."""


_TASK_STATUSES = {
    "QUEUED",
    "RUNNING",
    "AWAITING_REVIEW",
    "COMPLETED",
    "FAILED",
    "CANCELLED",
    "BLOCKED_RECONCILIATION",
}


def _valid_evidence_refs(value: Any) -> bool:
    # Mirror the scheduler's acceptance contract; do not reject historical
    # references merely because they exceed a projection-only size limit.
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(ref, str) and bool(ref.strip()) for ref in value)
    )


def _valid_qualification(value: Any) -> bool:
    required = ("assessment_id", "skill_id", "evidence_ref", "runtime_version", "evaluator_id")
    return isinstance(value, dict) and all(
        isinstance(value.get(key), str) and value[key].strip()
        for key in required
    )


def _completed_task_acceptance(
    db: sqlite3.Connection,
    *,
    mission_id: str,
    task_id: str,
    assigned_agent_id: str,
) -> dict[str, Any]:
    """Require an independently-attributed acceptance event for every completed task."""
    events = db.execute(
        """SELECT actor_id,actor_version,event_type,payload_json FROM ledger_events
           WHERE aggregate_id=? AND correlation_id=?
             AND event_type IN ('task.accepted','task.independent_review.accept')
           ORDER BY event_id DESC""",
        (task_id, mission_id),
    ).fetchall()

    for event in events:
        try:
            payload = json.loads(event["payload_json"])
        except (TypeError, ValueError, KeyError):
            continue
        if not isinstance(payload, dict) or not _valid_evidence_refs(payload.get("evidence_refs")):
            continue
        if event["actor_id"] == assigned_agent_id:
            continue

        qualification_key = (
            "evaluator_qualification"
            if event["event_type"] == "task.accepted"
            else "reviewer_qualification"
        )
        qualification = payload.get(qualification_key)
        # evaluator_id identifies who assessed the reviewer, not the reviewer
        # who authored this event. It must be independent of both reviewer and task author.
        if (
            not _valid_qualification(qualification)
            or qualification.get("evaluator_id") in {event["actor_id"], assigned_agent_id}
            or qualification.get("runtime_version") != event["actor_version"]
        ):
            continue

        if event["event_type"] == "task.accepted":
            if (
                payload.get("agent_id") == assigned_agent_id
                and payload.get("acceptance_passed") is True
                and _valid_qualification(payload.get("evaluator_qualification"))
            ):
                return {
                    "verified": True,
                    "kind": "TASK_ACCEPTED_EVENT",
                }

        if event["event_type"] == "task.independent_review.accept":
            artifact_hash = payload.get("artifact_hash")
            author = payload.get("author_agent_id")
            if (
                author != assigned_agent_id
                or payload.get("resulting_status") != "COMPLETED"
                or not isinstance(artifact_hash, str)
                or not re.fullmatch(r"[a-f0-9]{64}", artifact_hash)
                or not _valid_qualification(payload.get("reviewer_qualification"))
            ):
                continue
            table_exists = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='task_submissions'"
            ).fetchone()
            if table_exists is None:
                continue
            submission = db.execute(
                """SELECT 1 FROM task_submissions
                   WHERE task_id=? AND agent_id=? AND artifact_hash=?
                     AND review_status='ACCEPTED' LIMIT 1""",
                (task_id, assigned_agent_id, artifact_hash),
            ).fetchone()
            if submission is not None:
                return {
                    "verified": True,
                    "kind": "INDEPENDENT_REVIEW_ACCEPT_EVENT",
                    "artifact_hash": artifact_hash,
                }

    raise MissionLifecycleIntegrityError(
        f"Completed task {task_id} has no matching independent acceptance evidence"
    )


def _require_pending_submission(
    db: sqlite3.Connection,
    *,
    task_id: str,
    attempt_count: int,
    assigned_agent_id: str,
) -> None:
    table_exists = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='task_submissions'"
    ).fetchone()
    if table_exists is None:
        raise MissionLifecycleIntegrityError(
            f"Task {task_id} is awaiting review but the submission registry is unavailable"
        )
    submission = db.execute(
        """SELECT agent_id,review_status FROM task_submissions
           WHERE task_id=? AND attempt_count=?""",
        (task_id, attempt_count),
    ).fetchone()
    if (
        submission is None
        or submission["agent_id"] != assigned_agent_id
        or submission["review_status"] != "PENDING"
    ):
        raise MissionLifecycleIntegrityError(
            f"Task {task_id} is awaiting review without its matching pending submission"
        )


def project_mission_lifecycle(
    db: sqlite3.Connection,
    *,
    mission_id: str,
    plan_doc: dict[str, Any],
    parent_status: str,
) -> dict[str, Any]:
    """Return a read-only mission progress projection; never mutates mission or task state.

    The immutable plan is the task manifest. Queue rows must match that manifest exactly.
    A COMPLETED task is counted as accepted only when a corresponding independent
    acceptance event (and, for submission review, its accepted submission row) exists.
    """
    if (
        not isinstance(plan_doc, dict)
        or not isinstance(mission_id, str)
        or not mission_id.strip()
        or plan_doc.get("mission_id") != mission_id
    ):
        raise MissionLifecycleIntegrityError("Mission identity or stored plan is invalid")
    plan_tasks = plan_doc.get("tasks")
    if not isinstance(plan_tasks, list) or not 1 <= len(plan_tasks) <= 100:
        raise MissionLifecycleIntegrityError("Approved mission plan has an invalid task manifest")

    expected: dict[str, dict[str, Any]] = {}
    for task in plan_tasks:
        if not isinstance(task, dict):
            raise MissionLifecycleIntegrityError("Approved mission task manifest is malformed")
        task_id = task.get("task_id")
        if (
            not isinstance(task_id, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", task_id)
            or task_id in expected
        ):
            raise MissionLifecycleIntegrityError("Approved mission task IDs are invalid or duplicated")
        expected[task_id] = task

    rows = db.execute(
        """SELECT task_id,status,attempt_count,assigned_agent_id
           FROM task_queue WHERE mission_id=? ORDER BY task_id""",
        (mission_id,),
    ).fetchall()
    observed_ids = {row["task_id"] for row in rows}
    if len(rows) != len(expected) or observed_ids != set(expected):
        raise MissionLifecycleIntegrityError(
            "Mission task queue does not match the approved plan's exact task-ID manifest"
        )

    task_results = []
    statuses = []
    for row in rows:
        status = row["status"]
        if status not in _TASK_STATUSES:
            raise MissionLifecycleIntegrityError(
                f"Task {row['task_id']} has an unsupported lifecycle status"
            )
        agent_id = row["assigned_agent_id"]
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise MissionLifecycleIntegrityError(
                f"Task {row['task_id']} has no assigned runtime principal"
            )
        if isinstance(row["attempt_count"], bool) or not isinstance(row["attempt_count"], int) or row["attempt_count"] < 0:
            raise MissionLifecycleIntegrityError(
                f"Task {row['task_id']} has an invalid attempt counter"
            )

        acceptance = None
        if status == "COMPLETED":
            acceptance = _completed_task_acceptance(
                db,
                mission_id=mission_id,
                task_id=row["task_id"],
                assigned_agent_id=agent_id,
            )
        elif status == "AWAITING_REVIEW":
            _require_pending_submission(
                db,
                task_id=row["task_id"],
                attempt_count=row["attempt_count"],
                assigned_agent_id=agent_id,
            )

        statuses.append(status)
        task_results.append({
            "task_id": row["task_id"],
            "status": status,
            "attempt_count": row["attempt_count"],
            "assigned_agent_id": agent_id,
            "acceptance_evidence": acceptance,
        })

    counts = dict(sorted(Counter(statuses).items()))
    active = {"QUEUED", "RUNNING", "AWAITING_REVIEW"}
    if "BLOCKED_RECONCILIATION" in statuses:
        state = "BLOCKED_RECONCILIATION"
    elif "FAILED" in statuses and any(item in active for item in statuses):
        state = "PARTIAL_FAILURE"
    elif "FAILED" in statuses:
        state = "FAILED"
    elif "CANCELLED" in statuses and any(item in active for item in statuses):
        state = "PARTIAL_CANCELLATION"
    elif "CANCELLED" in statuses:
        state = "CANCELLED"
    elif all(item == "COMPLETED" for item in statuses):
        state = "READY_FOR_FOUNDER_REVIEW"
    elif "AWAITING_REVIEW" in statuses:
        state = "AWAITING_REVIEW"
    elif "RUNNING" in statuses:
        state = "RUNNING"
    else:
        state = "QUEUED"

    expected_parent_status = {
        "QUEUED": "QUEUED",
        "RUNNING": "RUNNING",
        "AWAITING_REVIEW": "AWAITING_REVIEW",
        "READY_FOR_FOUNDER_REVIEW": "AWAITING_REVIEW",
        "BLOCKED_RECONCILIATION": "BLOCKED",
        "FAILED": "FAILED",
        "CANCELLED": "CANCELLED",
    }.get(state)
    if expected_parent_status is None:
        parent_sync = "REVIEW_REQUIRED"
    else:
        parent_sync = "IN_SYNC" if parent_status == expected_parent_status else "STALE"

    accepted_count = sum(item["status"] == "COMPLETED" for item in task_results)
    return {
        "projection": "READ_ONLY",
        "state": state,
        "parent_record_status": parent_status,
        "expected_parent_status": expected_parent_status,
        "parent_status_sync": parent_sync,
        "expected_task_count": len(expected),
        "observed_task_count": len(rows),
        "accepted_task_count": accepted_count,
        "task_status_counts": counts,
        "tasks": task_results,
        "execution_started": any(status != "QUEUED" for status in statuses),
        "ready_for_founder_review": state == "READY_FOR_FOUNDER_REVIEW",
        "finalization_performed": False,
    }
