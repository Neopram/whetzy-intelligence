import unittest

from wi.mission_control import project_executive_telemetry


class ExecutiveTelemetryProjectionTests(unittest.TestCase):
    def test_projects_known_source_fields_and_drops_credentials(self):
        projected = project_executive_telemetry({
            "principal_id": "JARVIS",
            "owner_id": "FGT",
            "observed_at": "2026-12-06T00:00:00Z",
            "freshness_seconds": 60,
            "access_token": "must-not-leak",
            "sources": {
                "runtime": {
                    "source": "RuntimeHostLifecycle.status",
                    "status": "VERIFIED",
                    "observed_at": "2026-12-06T00:00:00Z",
                    "value": {
                        "state": "READY",
                        "ready": True,
                        "shutdown_requested": False,
                        "process_session_id": "must-not-leak",
                        "interrupted_sessions": ["must-not-leak"],
                        "checks": {"database": True, "secret": "must-not-leak"},
                        "environment": {"SECRET": "must-not-leak"},
                    },
                    "owner_token": "must-not-leak",
                },
                "workers": {
                    "source": "WorkerSupervisor.status",
                    "status": "VERIFIED",
                    "value": {
                        "supervisor": "RUNNING",
                        "active_workers": 1,
                        "workers": [{
                            "agent_id": "agent-1",
                            "status": "IDLE",
                            "completed_runs": 3,
                            "session_token": "must-not-leak",
                        }],
                        "session_token": "must-not-leak",
                    },
                },
                "provider_adapters": {
                    "source": "runtime_host.provider_execution_ready+model_adapters",
                    "status": "VERIFIED",
                    "value": {
                        "configured_ready": True,
                        "adapter_ids": ["safe-name"],
                        "api_key": "must-not-leak",
                    },
                },
            },
        })
        self.assertNotIn("access_token", projected)
        self.assertEqual(projected["sources"]["runtime"]["value"], {
            "ready": True,
            "shutdown_requested": False,
            "state": "READY",
            "checks": {"database": True},
        })
        self.assertEqual(projected["sources"]["workers"]["value"], {
            "supervisor": "RUNNING",
            "active_workers": 1,
            "workers": [{
                "agent_id": "agent-1",
                "status": "IDLE",
                "completed_runs": 3,
            }],
        })
        self.assertEqual(projected["sources"]["provider_adapters"]["value"], {
            "configured_ready": True,
        })

    def test_bounds_collections_and_rejects_invalid_envelope(self):
        projected = project_executive_telemetry({
            "principal_id": "JARVIS",
            "owner_id": "FGT",
            "observed_at": "now",
            "freshness_seconds": 60,
            "sources": {
                "workers": {
                    "source": "WorkerSupervisor.status",
                    "status": "VERIFIED",
                    "value": {"workers": [{"agent_id": str(i)} for i in range(150)]},
                },
                "untrusted": {"source": "untrusted", "status": "VERIFIED", "value": {"secret": "x"}},
            },
        })
        self.assertEqual(len(projected["sources"]["workers"]["value"]["workers"]), 100)
        self.assertNotIn("untrusted", projected["sources"])
        with self.assertRaises(TypeError):
            project_executive_telemetry([])
        with self.assertRaises(ValueError):
            project_executive_telemetry({
                "principal_id": "ATTACKER", "owner_id": "FGT", "sources": {},
            })

    def test_source_provenance_and_envelope_freshness_fail_closed(self):
        projected = project_executive_telemetry({
            "principal_id": "JARVIS",
            "owner_id": "FGT",
            "observed_at": "now",
            "freshness_seconds": 60,
            "sources": {
                "untrusted": {"source": "EventLedger.verify_chain+ledger_events",
                              "status": "VERIFIED", "value": {"chain_valid": True}},
                "ledger": {"source": "forged-source", "status": "VERIFIED",
                           "value": {"chain_valid": True}},
            },
        })
        self.assertNotIn("ledger", projected["sources"])
        self.assertEqual(projected["sources"], {})
        with self.assertRaises(ValueError):
            project_executive_telemetry({
                "principal_id": "JARVIS", "owner_id": "FGT",
                "observed_at": "now", "freshness_seconds": True, "sources": {},
            })

    def test_unhashable_source_status_is_omitted(self):
        projected = project_executive_telemetry({
            "principal_id": "JARVIS", "owner_id": "FGT",
            "observed_at": "now", "freshness_seconds": 60,
            "sources": {"ledger": {
                "source": "EventLedger.verify_chain+ledger_events",
                "status": ["VERIFIED"], "value": {"chain_valid": True},
            }},
        })
        self.assertNotIn("status", projected["sources"]["ledger"])
        self.assertTrue(projected["sources"]["ledger"]["value"]["chain_valid"])

    def test_wrong_types_and_unknown_statuses_are_not_exposed(self):
        projected = project_executive_telemetry({
            "principal_id": "JARVIS",
            "owner_id": "FGT",
            "observed_at": "now",
            "freshness_seconds": 60,
            "sources": {
                "ledger": {
                    "source": "EventLedger.verify_chain+ledger_events",
                    "status": "COMPROMISED",
                    "value": {"chain_valid": "true", "event_count": True,
                              "latest_event_at": {"secret": "x"}},
                },
            },
        })
        self.assertNotIn("status", projected["sources"]["ledger"])
        self.assertEqual(projected["sources"]["ledger"]["value"], {})


if __name__ == "__main__":
    unittest.main()
