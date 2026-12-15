import unittest

from wi.mission_control import project_process_manager_status


class ProcessManagerStatusProjectionTests(unittest.TestCase):
    def test_only_allowlisted_primitive_fields_are_exposed(self):
        projected = project_process_manager_status({
            "live": True,
            "ready": False,
            "degraded": False,
            "service_count": 3,
            "state": "READY",
            "checks": {"database": True},
            "access_token": "must-not-leak",
            "environment": {"SECRET": "must-not-leak"},
            "service_control_commands_issued": True,
        })
        self.assertEqual(projected, {
            "available": True,
            "state": "READY",
            "live": True,
            "ready": False,
            "degraded": False,
            "service_count": 3,
        })
        self.assertNotIn("access_token", projected)
        self.assertNotIn("checks", projected)
        self.assertNotIn("environment", projected)

    def test_unknown_lifecycle_state_is_omitted(self):
        self.assertEqual(project_process_manager_status({"state": "LEAKED_SECRET"}), {"available": True})

    def test_wrongly_typed_flags_and_counts_are_omitted(self):
        self.assertEqual(project_process_manager_status({
            "live": 1,
            "ready": "true",
            "degraded": None,
            "service_count": True,
        }), {"available": True})

    def test_negative_service_count_is_omitted(self):
        self.assertEqual(project_process_manager_status({
            "service_count": -1,
        }), {"available": True})

    def test_unhashable_lifecycle_state_is_omitted(self):
        self.assertEqual(project_process_manager_status({"state": ["READY"]}), {"available": True})

    def test_non_mapping_adapter_result_fails_closed(self):
        with self.assertRaises(TypeError):
            project_process_manager_status(["READY", "token"])


if __name__ == "__main__":
    unittest.main()
