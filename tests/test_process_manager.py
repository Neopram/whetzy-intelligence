import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from wi.process_manager import (
    ServiceManagerUnavailable, SystemdProcessManager, WindowsServiceProcessManager
)


class ProcessManagerTests(unittest.TestCase):
    def test_systemd_adapter_uses_fixed_argument_vector_and_bounded_timeout(self):
        adapter = SystemdProcessManager("wi-runtime-prod.service")
        with patch("wi.process_manager.sys.platform", "linux"), patch(
                "wi.process_manager.subprocess.run",
                return_value=SimpleNamespace(returncode=0)) as run:
            result = adapter.request_restart(reason_code="key_rotation", timeout_seconds=30)
        self.assertTrue(result["accepted"])
        self.assertEqual(run.call_args.args[0],
            ["systemctl", "restart", "wi-runtime-prod.service"])
        self.assertEqual(run.call_args.kwargs["timeout"], 30)
        self.assertNotIn("shell", run.call_args.kwargs)

    def test_systemd_adapter_rejects_untrusted_service_name(self):
        with self.assertRaises(ValueError):
            SystemdProcessManager("attacker.service")

    def test_windows_adapter_uses_fixed_service_commands(self):
        adapter = WindowsServiceProcessManager("WIRuntimeProd")
        with patch("wi.process_manager.sys.platform", "win32"), patch(
                "wi.process_manager.subprocess.run",
                side_effect=[SimpleNamespace(returncode=0), SimpleNamespace(returncode=0,stdout="STATE : 1 STOPPED"), SimpleNamespace(returncode=0)]) as run:
            result = adapter.request_restart(reason_code="operator_restart", timeout_seconds=45)
        self.assertTrue(result["accepted"])
        self.assertEqual(run.call_count, 3)
        self.assertEqual(run.call_args_list[0].args[0],
            ["sc.exe", "stop", "WIRuntimeProd"])
        self.assertEqual(run.call_args_list[1].args[0],
            ["sc.exe", "query", "WIRuntimeProd"])
        self.assertEqual(run.call_args_list[2].args[0],
            ["sc.exe", "start", "WIRuntimeProd"])

    def test_wrong_platform_fails_closed(self):
        adapter = SystemdProcessManager("wi-runtime-prod.service")
        with patch("wi.process_manager.sys.platform", "win32"):
            with self.assertRaises(ServiceManagerUnavailable):
                adapter.request_restart(reason_code="restart", timeout_seconds=30)


    def test_systemd_status_is_read_only_and_reports_service_liveness(self):
        adapter=SystemdProcessManager("wi-runtime-prod.service")
        with patch("wi.process_manager.sys.platform","linux"),patch(
                "wi.process_manager.subprocess.run",
                return_value=SimpleNamespace(returncode=0,stdout="ActiveState=active\\nSubState=running\\nMainPID=4321")) as run:
            status=adapter.status()
        self.assertEqual(status["state"],"RUNNING")
        self.assertEqual(status["main_pid"],4321)
        self.assertEqual(run.call_args.args[0],
            ["systemctl","show","wi-runtime-prod.service",
             "--property=ActiveState","--property=SubState","--property=MainPID"])
        self.assertNotIn("restart",run.call_args.args[0])

    def test_windows_status_parses_running_state_without_mutation(self):
        adapter=WindowsServiceProcessManager("WIRuntimeProd")
        with patch("wi.process_manager.sys.platform","win32"),patch(
                "wi.process_manager.subprocess.run",
                return_value=SimpleNamespace(returncode=0,stdout="SERVICE_NAME: WIRuntimeProd\\n        STATE              : 4  RUNNING")) as run:
            status=adapter.status()
        self.assertEqual(status["state"],"RUNNING")
        self.assertEqual(status["service_state_code"],4)
        self.assertEqual(run.call_args.args[0],["sc.exe","query","WIRuntimeProd"])


if __name__ == "__main__":
    unittest.main()
