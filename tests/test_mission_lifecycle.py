from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.mission_lifecycle import (
    MissionLifecycleIntegrityError,
    project_mission_lifecycle,
)


class MissionLifecycleProjectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.database)
        with sqlite3.connect(self.database) as db:
            db.execute(
                """CREATE TABLE task_queue(
                    task_id TEXT PRIMARY KEY,
                    mission_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempt_count INTEGER NOT NULL,
                    assigned_agent_id TEXT NOT NULL
                )"""
            )
            db.execute(
                """CREATE TABLE task_submissions(
                    task_id TEXT NOT NULL,
                    attempt_count INTEGER NOT NULL,
                    agent_id TEXT NOT NULL,
                    artifact_hash TEXT NOT NULL,
                    review_status TEXT NOT NULL,
                    PRIMARY KEY(task_id,attempt_count)
                )"""
            )
            db.execute(
                "INSERT INTO task_queue VALUES(?,?,?,?,?)",
                ("task-1", "mission-1", "QUEUED", 0, "agent-1"),
            )
        self.plan = {
            "mission_id": "mission-1",
            "tasks": [{"task_id": "task-1", "objective": "Build the module"}],
        }

    def tearDown(self):
        self.temp.cleanup()

    def project(self, parent_status="QUEUED"):
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            return project_mission_lifecycle(
                db,
                mission_id="mission-1",
                plan_doc=self.plan,
                parent_status=parent_status,
            )

    def qualification(self):
        return {
            "mode": "RUNTIME_SKILL_ASSESSMENT",
            "assessment_id": "assessment-reviewer",
            "skill_id": "independent-review",
            "evidence_ref": "assessment:evidence",
            "runtime_version": "reviewer-v1",
            "evaluator_id": "independent-assessor",
        }

    def test_queued_projection_is_read_only_and_parent_is_in_sync(self):
        result = self.project()
        self.assertEqual(result["projection"], "READ_ONLY")
        self.assertEqual(result["state"], "QUEUED")
        self.assertEqual(result["parent_status_sync"], "IN_SYNC")
        self.assertEqual(result["expected_task_count"], 1)
        self.assertEqual(result["observed_task_count"], 1)
        self.assertEqual(result["task_status_counts"], {"QUEUED": 1})
        self.assertFalse(result["execution_started"])
        self.assertFalse(result["finalization_performed"])

    def test_running_task_exposes_stale_parent_without_mutating_it(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET status='RUNNING' WHERE task_id='task-1'")
        result = self.project(parent_status="QUEUED")
        self.assertEqual(result["state"], "RUNNING")
        self.assertEqual(result["parent_record_status"], "QUEUED")
        self.assertEqual(result["expected_parent_status"], "RUNNING")
        self.assertEqual(result["parent_status_sync"], "STALE")
        self.assertTrue(result["execution_started"])
        self.assertFalse(result["finalization_performed"])

    def test_awaiting_review_requires_current_pending_submission(self):
        with sqlite3.connect(self.database) as db:
            db.execute(
                "UPDATE task_queue SET status='AWAITING_REVIEW',attempt_count=1 WHERE task_id='task-1'"
            )
            db.execute(
                "INSERT INTO task_submissions VALUES(?,?,?,?,?)",
                ("task-1", 1, "agent-1", "a" * 64, "PENDING"),
            )
        result = self.project(parent_status="RUNNING")
        self.assertEqual(result["state"], "AWAITING_REVIEW")
        self.assertEqual(result["task_status_counts"], {"AWAITING_REVIEW": 1})

    def test_awaiting_review_without_matching_submission_fails_closed(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET status='AWAITING_REVIEW',attempt_count=1 WHERE task_id='task-1'")
        with self.assertRaisesRegex(MissionLifecycleIntegrityError, "pending submission"):
            self.project(parent_status="RUNNING")

    def test_completed_task_requires_independent_acceptance_event(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET status='COMPLETED',attempt_count=1 WHERE task_id='task-1'")
        with self.assertRaisesRegex(MissionLifecycleIntegrityError, "no matching independent acceptance"):
            self.project(parent_status="RUNNING")

    def test_task_accepted_event_produces_founder_review_ready_projection(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET status='COMPLETED',attempt_count=1 WHERE task_id='task-1'")
        self.ledger.append(
            actor_id="independent-reviewer",
            actor_version="reviewer-v1",
            domain="whetzy",
            event_type="task.accepted",
            aggregate_id="task-1",
            correlation_id="mission-1",
            payload={
                "agent_id": "agent-1",
                "evidence_refs": ["artifact:acceptance", "test:report"],
                "acceptance_passed": True,
                "agent_runtime_version": "runtime-v1",
                "evaluator_qualification": self.qualification(),
            },
        )
        result = self.project(parent_status="QUEUED")
        self.assertEqual(result["state"], "READY_FOR_FOUNDER_REVIEW")
        self.assertEqual(result["accepted_task_count"], 1)
        self.assertTrue(result["ready_for_founder_review"])
        self.assertEqual(result["parent_status_sync"], "STALE")
        self.assertEqual(
            result["tasks"][0]["acceptance_evidence"]["kind"],
            "TASK_ACCEPTED_EVENT",
        )
        self.assertFalse(result["finalization_performed"])

    def test_completed_projection_rejects_reviewer_self_assessment(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET status='COMPLETED',attempt_count=1 WHERE task_id='task-1'")
        self.ledger.append(
            actor_id="independent-assessor",
            actor_version="reviewer-v1",
            domain="whetzy",
            event_type="task.accepted",
            aggregate_id="task-1",
            correlation_id="mission-1",
            payload={
                "agent_id": "agent-1",
                "evidence_refs": ["artifact:acceptance"],
                "acceptance_passed": True,
                "agent_runtime_version": "runtime-v1",
                "evaluator_qualification": self.qualification(),
            },
        )
        with self.assertRaisesRegex(MissionLifecycleIntegrityError, "no matching independent acceptance"):
            self.project(parent_status="AWAITING_REVIEW")

    def test_completed_projection_rejects_task_author_as_qualification_evaluator(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET status='COMPLETED',attempt_count=1 WHERE task_id='task-1'")
        qualification = self.qualification()
        qualification["evaluator_id"] = "agent-1"
        self.ledger.append(
            actor_id="independent-reviewer",
            actor_version="reviewer-v1",
            domain="whetzy",
            event_type="task.accepted",
            aggregate_id="task-1",
            correlation_id="mission-1",
            payload={
                "agent_id": "agent-1",
                "evidence_refs": ["artifact:acceptance"],
                "acceptance_passed": True,
                "agent_runtime_version": "runtime-v1",
                "evaluator_qualification": qualification,
            },
        )
        with self.assertRaisesRegex(MissionLifecycleIntegrityError, "no matching independent acceptance"):
            self.project(parent_status="AWAITING_REVIEW")

    def test_completed_projection_rejects_qualification_for_different_runtime_version(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET status='COMPLETED',attempt_count=1 WHERE task_id='task-1'")
        qualification = self.qualification()
        qualification["runtime_version"] = "old-reviewer-version"
        self.ledger.append(
            actor_id="independent-reviewer",
            actor_version="reviewer-v1",
            domain="whetzy",
            event_type="task.accepted",
            aggregate_id="task-1",
            correlation_id="mission-1",
            payload={
                "agent_id": "agent-1",
                "evidence_refs": ["artifact:acceptance"],
                "acceptance_passed": True,
                "agent_runtime_version": "runtime-v1",
                "evaluator_qualification": qualification,
            },
        )
        with self.assertRaisesRegex(MissionLifecycleIntegrityError, "no matching independent acceptance"):
            self.project(parent_status="AWAITING_REVIEW")

    def test_review_acceptance_requires_matching_accepted_submission(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET status='COMPLETED',attempt_count=1 WHERE task_id='task-1'")
            db.execute(
                "INSERT INTO task_submissions VALUES(?,?,?,?,?)",
                ("task-1", 1, "agent-1", "b" * 64, "ACCEPTED"),
            )
        self.ledger.append(
            actor_id="independent-reviewer",
            actor_version="reviewer-v1",
            domain="whetzy",
            event_type="task.independent_review.accept",
            aggregate_id="task-1",
            correlation_id="mission-1",
            payload={
                "author_agent_id": "agent-1",
                "artifact_hash": "b" * 64,
                "evidence_refs": ["review:evidence"],
                "reviewer_qualification": self.qualification(),
                "resulting_status": "COMPLETED",
            },
        )
        result = self.project(parent_status="AWAITING_REVIEW")
        self.assertEqual(result["state"], "READY_FOR_FOUNDER_REVIEW")
        self.assertEqual(
            result["tasks"][0]["acceptance_evidence"]["kind"],
            "INDEPENDENT_REVIEW_ACCEPT_EVENT",
        )

    def test_task_queue_must_match_exact_approved_manifest(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET task_id='different-task' WHERE task_id='task-1'")
        with self.assertRaisesRegex(MissionLifecycleIntegrityError, "exact task-ID manifest"):
            self.project()


if __name__ == "__main__":
    unittest.main()
