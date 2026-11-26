# WI host resource telemetry

Status: implemented with Python standard library only; regression tests authored, not executed.

Mission Control exposes `GET /api/runtime/resources` as read-only telemetry for the local WI host. It reports:
- Logical CPU core count.
- System load average when the operating system exposes it.
- System physical RAM total, available and used percentage where supported (Windows GlobalMemoryStatusEx, Linux /proc/meminfo, or partial POSIX sysconf fallback).
- Free, used and total capacity for the WI data directory's filesystem.

The endpoint does not expose absolute filesystem paths, usernames, process command lines, environment variables, model credentials or other secrets. It does not invent a CPU utilization percentage: utilization remains null because no sampling interval is taken. Core count and load average are not equivalent to CPU percentage.

The Headquarters runtime card displays CPU core count, available/total RAM and free WI data-disk capacity. Unsupported metrics are labeled unavailable rather than estimated. No dependency, telemetry SaaS, paid service or external transmission is introduced. This is local host capacity telemetry, not full process-level profiling, GPU telemetry or model latency monitoring.
