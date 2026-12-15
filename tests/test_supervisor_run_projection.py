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
                    "status": "AWAITING_REVIEW",
                    "task_id": "task-1",
                    "run_id": "a" * 32,
                    "artifact_hash": "a" * 64,
                    "error": "ValueError",
                    "access_token": "must-not-leak",
                    "environment": {"SECRET": "must-not-leak"},
                }],
                "access_token": "must-not-leak",
                "environment": {"SECRET": "must-not-leak"},
            },
        }], allowed_agent_ids=["agent-1"])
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
                    "status": "AWAITING_REVIEW",
                    "task_id": "task-1",
                    "run_id": "a" * 32,
                    "artifact_hash": "a" * 64,
                    "error": "ValueError",
                }],
            },
        }])

    def test_drops_secret_shaped_values_inside_allowlisted_fields(self):
        secret = "access_token_secret_123456789"
        projected = project_supervisor_runs([{
            "request_id": "tick-2",
            "result": {"status": "Bearer " + secret, "results": [{
                "agent_id": "unexpected-agent",
                "status": secret,
                "task_id": secret,
                "run_id": secret,
                "artifact_hash": secret,
                "error": secret,
            }]},
        }], allowed_agent_ids=["agent-1"])
        self.assertEqual(projected, [{"result": {"results": [{}]}}])

    def test_rejects_unknown_status_and_malformed_digests(self):
        projected = project_supervisor_runs([{
            "result": {"status": "token-leak", "results": [{
                "agent_id": "agent-1", "status": "token-leak",
                "run_id": "not-a-run-id", "artifact_hash": "not-a-hash",
                "error": "Bearer token",
            }]},
        }], allowed_agent_ids=["agent-1"])
        self.assertEqual(projected, [{"result": {"results": [{"agent_id": "agent-1"}]}}])


    def test_drops_inconsistent_request_ids_and_secret_shaped_status_metadata(self):
        secret="access_token_secret_123456789"
        projected=project_supervisor_runs([{
            "request_id":"tick-3","status":secret,"started_at":secret,"completed_at":secret,
            "result":{"request_id":"different-tick","status":"COMPLETED",
                "reconciliation_evidence_refs":[secret,"event:42"],
                "results":[]}
        }])
        self.assertEqual(projected,[{"result":{"status":"COMPLETED",
            "reconciliation_evidence_refs":["event:42"],"results":[]}}])

    def test_keeps_only_canonical_supervisor_states_and_iso_timestamps(self):
        projected=project_supervisor_runs([{
            "request_id":"tick-4","status":"COMPLETED",
            "started_at":"2026-12-06T00:00:00.123456Z",
            "completed_at":"not-a-timestamp",
            "result":{"request_id":"tick-4","status":"COMPLETED","results":[]}
        }])
        self.assertEqual(projected,[{"request_id":"tick-4","status":"COMPLETED",
            "started_at":"2026-12-06T00:00:00.123456Z",
            "result":{"request_id":"tick-4","status":"COMPLETED","results":[]}}])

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
        self.assertEqual(projected, [{"result": {"results": [{}]}}])


if __name__ == "__main__":
    unittest.main()
