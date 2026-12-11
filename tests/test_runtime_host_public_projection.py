import json
import unittest

from wi.runtime_host import RuntimeHostUnavailable, project_runtime_host_public_status


class RuntimeHostPublicProjectionTests(unittest.TestCase):
    def test_projection_is_allowlisted_and_excludes_authorities_and_tokens(self):
        secret = object()
        host = {
            "status": "PREPARED_NOT_STARTED",
            "agent_execution_ready": True,
            "worker_execution_ready": False,
            "provider_execution_ready": True,
            "headquarters_presence_ready": False,
            "owner_sessions": secret,
            "sessions": secret,
            "session_issuer": lambda agent_id: "bearer-secret",
            "session_tokens": {"agent-1": "bearer-secret"},
            "principals": [secret],
            "runtime": secret,
        }
        dto = project_runtime_host_public_status(host)
        self.assertEqual(dto, {
            "schema_version": "1.0.0",
            "status": "PREPARED_NOT_STARTED",
            "agent_execution_ready": True,
            "worker_execution_ready": False,
            "provider_execution_ready": True,
            "headquarters_presence_ready": False,
        })
        encoded = json.dumps(dto)
        for marker in ("bearer-secret", "owner_sessions", "session_issuer", "principals"):
            self.assertNotIn(marker, encoded)

    def test_unknown_status_fails_closed(self):
        host = {
            "status": "MAGIC",
            "agent_execution_ready": True,
            "worker_execution_ready": True,
            "provider_execution_ready": True,
            "headquarters_presence_ready": True,
        }
        with self.assertRaises(RuntimeHostUnavailable):
            project_runtime_host_public_status(host)

    def test_readiness_values_must_be_actual_booleans(self):
        host = {
            "status": "READY",
            "agent_execution_ready": "true",
            "worker_execution_ready": True,
            "provider_execution_ready": True,
            "headquarters_presence_ready": True,
        }
        with self.assertRaises(RuntimeHostUnavailable):
            project_runtime_host_public_status(host)

    def test_missing_readiness_field_fails_closed(self):
        host = {
            "status": "DEGRADED",
            "agent_execution_ready": True,
            "worker_execution_ready": True,
            "provider_execution_ready": True,
        }
        with self.assertRaises(RuntimeHostUnavailable):
            project_runtime_host_public_status(host)


if __name__ == "__main__":
    unittest.main()
