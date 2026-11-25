"""Explicit process entrypoint orchestration for the WI runtime control plane.

The runner is not invoked by RuntimeHost construction. A deployment-specific
systemd/Windows service entrypoint must instantiate and call it.
"""
from __future__ import annotations

import threading


class RuntimeServiceRunnerError(RuntimeError):
    pass


class RuntimeServiceRunner:
    def __init__(self, *, runtime_host: dict, install_signal_handlers: bool = False):
        required = {"lifecycle", "operations"}
        if not isinstance(runtime_host, dict) or not required.issubset(runtime_host):
            raise ValueError("A prepared runtime host with lifecycle and operations is required")
        self.host = runtime_host
        self.lifecycle = runtime_host["lifecycle"]
        self.operations = runtime_host["operations"]
        self.install_signal_handlers = bool(install_signal_handlers)
        self._signal_bridge = None
        self._started = False
        self._started_once = False
        self._lock = threading.RLock()

    def status(self) -> dict:
        return {"started": self._started, "lifecycle": self.lifecycle.status(),
                "operations": self.operations.status(),
                "workers_started": False, "providers_called": False}

    def start(self) -> dict:
        with self._lock:
            if self._started_once:
                raise RuntimeServiceRunnerError("Runtime service runner is single-use")
            self._started_once = True
            self.lifecycle.start()
            try:
                self.lifecycle.attach_managed_service(self.operations)
                self.operations.start()
                if self.install_signal_handlers:
                    from .runtime_host import RuntimeHostSignalBridge
                    self._signal_bridge = RuntimeHostSignalBridge(self.lifecycle)
                    self._signal_bridge.install()
                self._started = True
                return self.status()
            except Exception:
                try:
                    self.lifecycle.shutdown(timeout_seconds=30)
                finally:
                    if self._signal_bridge is not None:
                        self._signal_bridge.restore()
                raise

    def wait_for_shutdown(self, *, timeout_seconds: float | None = None) -> dict:
        if not self._started:
            raise RuntimeServiceRunnerError("Runtime service runner has not started")
        if timeout_seconds is not None:
            if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or timeout_seconds < 0:
                raise ValueError("timeout_seconds must be a non-negative number or None")
            self.lifecycle.shutdown_event.wait(timeout_seconds)
            if not self.lifecycle.shutdown_event.is_set():
                return self.status()
        else:
            self.lifecycle.shutdown_event.wait()
        return self.shutdown()

    def shutdown(self, *, timeout_seconds: float = 30.0) -> dict:
        if not self._started:
            return self.status()
        result = self.lifecycle.shutdown(timeout_seconds=timeout_seconds)
        if result.get("state") == "STOPPED":
            if self._signal_bridge is not None:
                self._signal_bridge.restore()
            self._started = False
        return result
