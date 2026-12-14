"""Portable host resource telemetry contract tests."""
import tempfile
import unittest
from pathlib import Path
from wi.resource_telemetry import resource_snapshot


class ResourceTelemetryTests(unittest.TestCase):
    def test_snapshot_reports_capacity_without_exposing_paths_or_fabricating_cpu_usage(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot=resource_snapshot(Path(directory))
        self.assertIn(snapshot["cpu"]["status"],{"AVAILABLE","UNAVAILABLE"})
        self.assertIsNone(snapshot["cpu"]["utilization_percent"])
        self.assertIn("not sampled",snapshot["cpu"]["utilization_note"].casefold())
        self.assertIn(snapshot["memory"]["status"],{"AVAILABLE","PARTIAL","UNAVAILABLE"})
        self.assertIn(snapshot["disk"]["status"],{"AVAILABLE","UNAVAILABLE"})
        self.assertGreaterEqual(snapshot["disk"]["free_bytes"],0)
        self.assertFalse(snapshot["sensitive_paths_exposed"])
        self.assertNotIn(directory,str(snapshot))


if __name__=="__main__":
    unittest.main()
