"""Explicit process entrypoint orchestration for the WI runtime control plane.

The runner is not invoked by RuntimeHost construction. A deployment-specific
systemd/Windows service entrypoint must instantiate and call it.
"""
from __future__ import annotations

import threading


class RuntimeServiceRunnerError(RuntimeError):
    pass


class RuntimeServiceRunner:
    def __init__(self, *, runtime_host: dict, install_signal_handlers: bool = False,
                 start_workers: bool = False):
        required = {"lifecycle", "operations"}
        if not isinstance(runtime_host, dict) or not required.issubset(runtime_host):
            raise ValueError("A prepared runtime host with lifecycle and operations is required")
        self.host = runtime_host
        self.lifecycle = runtime_host["lifecycle"]
        self.operations = runtime_host["operations"]
        self.worker_supervisor = runtime_host.get("worker_supervisor")
        self.start_workers = bool(start_workers)
        if self.start_workers and self.worker_supervisor is None:
            raise RuntimeServiceRunnerError("Worker execution was requested but no eligible worker pool is provisioned")
        self.install_signal_handlers = bool(install_signal_handlers)
        self._signal_bridge = None
        self._started = False
        self._started_once = False
        self._lock = threading.RLock()

    def status(self) -> dict:
        worker_status = self.worker_supervisor.status() if self.worker_supervisor is not None else None
        return {"started": self._started, "lifecycle": self.lifecycle.status(),
                "operations": self.operations.status(), "worker_pool": worker_status,
                "workers_started": bool(worker_status and worker_status.get("supervisor") in {"RUNNING", "STOPPING"}),
                "providers_may_be_called": bool(worker_status and worker_status.get("supervisor") in {"RUNNING", "STOPPING"})}

    def start(self) -> dict:
        with self._lock:
            if self._started_once:
                raise RuntimeServiceRunnerError("Runtime service runner is single-use")
            self._started_once = True
            self.lifecycle.start()
            try:
                self.lifecycle.attach_managed_service(self.operations)
                self.operations.start()
                if self.start_workers:
                    self.worker_supervisor.start()
                    self.lifecycle.attach_worker_supervisor(self.worker_supervisor)
                if self.install_signal_handlers:
                    from .runtime_host import RuntimeHostSignalBridge
                    self._signal_bridge = RuntimeHostSignalBridge(self.lifecycle)
                    self._signal_bridge.install()
                self._started = True
                return self.status()
            except Exception:
                if self.start_workers and self.worker_supervisor is not None:
                    try:
                        self.worker_supervisor.stop()
                        self.worker_supervisor.wait_stopped(timeout_seconds=30)
                    except Exception:
                        pass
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
