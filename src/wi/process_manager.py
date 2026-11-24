"""Explicit service-manager adapters for bounded WI runtime restart requests.

These adapters are never constructed or invoked automatically by RuntimeHost. A caller
must inject a configured service identity and invoke request_restart explicitly.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from typing import Any


class ServiceManagerUnavailable(RuntimeError):
    pass


class SystemdProcessManager:
    def __init__(self, service_name: str, *, executable: str = "systemctl"):
        if not isinstance(service_name, str) or not re.fullmatch(
                r"wi-runtime-[a-z0-9_.@-]{1,48}\.service", service_name):
            raise ValueError("Service name must match the WI runtime systemd allowlist")
        if not isinstance(executable, str) or not executable.strip():
            raise ValueError("systemctl executable is required")
        self.service_name = service_name
        self.executable = executable

    def request_restart(self, *, reason_code: str, timeout_seconds: int) -> dict[str, Any]:
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", reason_code):
            raise ValueError("A sanitized restart reason code is required")
        if isinstance(timeout_seconds, bool) or not 10 <= timeout_seconds <= 600:
            raise ValueError("timeout_seconds must be between 10 and 600")
        if not sys.platform.startswith("linux"):
            raise ServiceManagerUnavailable("systemd adapter is available only on Linux")
        try:
            result = subprocess.run([self.executable, "restart", self.service_name],
                check=False, capture_output=True, text=True, timeout=timeout_seconds)
        except (OSError, subprocess.TimeoutExpired):
            return {"accepted": False, "manager": "systemd", "reason_code": "restart_command_failed"}
        return {"accepted": result.returncode == 0, "manager": "systemd",
                "reason_code": reason_code if result.returncode == 0 else "restart_command_failed"}


class WindowsServiceProcessManager:
    def __init__(self, service_name: str, *, executable: str = "sc.exe"):
        if not isinstance(service_name, str) or not re.fullmatch(
                r"WI(?:Runtime)?[A-Za-z0-9_.-]{1,48}", service_name):
            raise ValueError("Service name must match the WI runtime Windows service allowlist")
        if not isinstance(executable, str) or not executable.strip():
            raise ValueError("sc.exe executable is required")
        self.service_name = service_name
        self.executable = executable

    def request_restart(self, *, reason_code: str, timeout_seconds: int) -> dict[str, Any]:
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", reason_code):
            raise ValueError("A sanitized restart reason code is required")
        if isinstance(timeout_seconds, bool) or not 10 <= timeout_seconds <= 600:
            raise ValueError("timeout_seconds must be between 10 and 600")
        if sys.platform != "win32":
            raise ServiceManagerUnavailable("Windows Service Control Manager adapter is available only on Windows")
        deadline = time.monotonic() + timeout_seconds
        try:
            stopped = subprocess.run([self.executable, "stop", self.service_name],
                check=False, capture_output=True, text=True, timeout=min(15, timeout_seconds))
            if stopped.returncode not in {0, 1062}:
                return {"accepted": False, "manager": "windows-scm", "reason_code": "service_stop_failed"}
            is_stopped = False
            while time.monotonic() < deadline:
                remaining = max(1, min(5, int(deadline - time.monotonic())))
                query = subprocess.run([self.executable, "query", self.service_name],
                    check=False, capture_output=True, text=True, timeout=remaining)
                if query.returncode == 0 and re.search(r"STATE\\s*:\\s*1\\s+STOPPED",
                                                       query.stdout, re.IGNORECASE):
                    is_stopped = True
                    break
                time.sleep(0.25)
            if not is_stopped:
                return {"accepted": False, "manager": "windows-scm", "reason_code": "service_stop_timeout"}
            remaining = max(1, int(deadline - time.monotonic()))
            started = subprocess.run([self.executable, "start", self.service_name],
                check=False, capture_output=True, text=True, timeout=remaining)
        except (OSError, subprocess.TimeoutExpired):
            return {"accepted": False, "manager": "windows-scm", "reason_code": "service_command_failed"}
        accepted = started.returncode == 0
        return {"accepted": accepted, "manager": "windows-scm",
                "reason_code": reason_code if accepted else "service_start_failed"}
