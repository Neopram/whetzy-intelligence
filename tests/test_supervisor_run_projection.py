import unittest

from wi.mission_control import project_supervisor_runs


class SupervisorRunProjectionTests(unittest.TestCase):
    def test_projects_only_bounded_run_and_agent_fields(self):
        projected = project_supervisor_runs([{
            "request_id": "tick-1",
            "status": "COMPLETED",
            "started_at": "2026-12-06T00:00:00Z",
            "completed_at": "2026-12-06T00:01:00Z",
            "owner_token": "must-not-leak",
            "result": {
                "request_id": "tick-1",
                "status": "COMPLETED",
                "agents_considered": 1,
                "continuous_supervision": False,
                "results": [{
                    "agent_id": "agent-1",
                    "status": "IDLE",
                    "task_id": None,
                    "run_id": "run-1",
                    "artifact_hash": "a" * 64,
                    "error": None,
                    "access_token": "must-not-leak",
                    "environment": {"SECRET": "must-not-leak"},
                }],
                "access_token": "must-not-leak",
                "environment": {"SECRET": "must-not-leak"},
            },
        }])
        self.assertEqual(projected, [{
            "request_id": "tick-1",
            "status": "COMPLETED",
            "started_at": "2026-12-06T00:00:00Z",
            "completed_at": "2026-12-06T00:01:00Z",
            "result": {
                "request_id": "tick-1",
                "status": "COMPLETED",
                "agents_considered": 1,
                "continuous_supervision": False,
                "results": [{
                    "agent_id": "agent-1",
                    "status": "IDLE",
                    "task_id": None,
                    "run_id": "run-1",
                    "artifact_hash": "a" * 64,
                    "error": None,
                }],
            },
        }])

    def test_limits_rows_and_nested_results(self):
        result = project_supervisor_runs([{
            "request_id": "tick",
            "result": {"results": [{"agent_id": str(index)} for index in range(80)]},
        } for _ in range(80)])
        self.assertEqual(len(result), 50)
        self.assertEqual(len(result[0]["result"]["results"]), 50)

    def test_invalid_container_shapes_fail_closed(self):
        with self.assertRaises(TypeError):
            project_supervisor_runs({"request_id": "not-a-list"})
        with self.assertRaises(TypeError):
            project_supervisor_runs(["not-an-object"])

    def test_wrong_types_and_oversized_values_are_omitted(self):
        projected = project_supervisor_runs([{
            "request_id": "x" * 129,
            "status": {"secret": "value"},
            "result": {
                "agents_considered": True,
                "continuous_supervision": "false",
                "results": [{"agent_id": "x" * 129, "status": 7}],
            },
        }])
        self.assertEqual(projected, [{
            "result": {"results": [{}]},
        }])


if __name__ == "__main__":
    unittest.main()
