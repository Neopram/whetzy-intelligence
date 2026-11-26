"""Portable, dependency-free host resource telemetry for the local WI runtime."""
from __future__ import annotations
import os
import shutil
import sys
from pathlib import Path
from typing import Any


def _system_memory() -> dict[str, Any]:
    if os.name == "nt":
        try:
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                raise OSError("GlobalMemoryStatusEx failed")
            return {"status": "AVAILABLE", "total_bytes": int(status.ullTotalPhys),
                "available_bytes": int(status.ullAvailPhys), "used_percent": int(status.dwMemoryLoad)}
        except Exception:
            return {"status": "UNAVAILABLE", "total_bytes": None,
                "available_bytes": None, "used_percent": None}
    if sys.platform.startswith("linux"):
        try:
            values = {}
            for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
                key, raw = line.split(":", 1)
                parts = raw.strip().split()
                if parts and parts[0].isdigit():
                    values[key] = int(parts[0]) * (1024 if len(parts) > 1 and parts[1] == "kB" else 1)
            total = values.get("MemTotal")
            available = values.get("MemAvailable", values.get("MemFree"))
            return {"status": "AVAILABLE" if total else "PARTIAL",
                "total_bytes": total, "available_bytes": available,
                "used_percent": round(100 * (total - available) / total, 1)
                    if total and available is not None else None}
        except (OSError, ValueError):
            pass
    if hasattr(os, "sysconf"):
        try:
            total = int(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"))
            return {"status": "PARTIAL", "total_bytes": total,
                "available_bytes": None, "used_percent": None}
        except (ValueError, OSError, AttributeError):
            pass
    return {"status": "UNAVAILABLE", "total_bytes": None,
        "available_bytes": None, "used_percent": None}


def resource_snapshot(data_dir: str | Path) -> dict[str, Any]:
    """Return safe capacity telemetry; do not infer CPU percentage from core count."""
    path = Path(data_dir)
    try:
        disk = shutil.disk_usage(path)
        disk_result = {"status": "AVAILABLE", "total_bytes": disk.total,
            "used_bytes": disk.used, "free_bytes": disk.free,
            "used_percent": round(100 * disk.used / disk.total, 1) if disk.total else None}
    except OSError:
        disk_result = {"status": "UNAVAILABLE", "total_bytes": None,
            "used_bytes": None, "free_bytes": None, "used_percent": None}
    try:
        load = list(os.getloadavg()) if hasattr(os, "getloadavg") else None
    except OSError:
        load = None
    return {"cpu": {"status": "AVAILABLE" if os.cpu_count() else "UNAVAILABLE",
            "logical_cores": os.cpu_count(), "load_average_1_5_15": load,
            "utilization_percent": None, "utilization_note": "Not sampled; no synthetic CPU percentage is reported."},
        "memory": _system_memory(), "disk": disk_result,
        "sample_scope": "HOST_SYSTEM_CAPACITY", "sensitive_paths_exposed": False}
