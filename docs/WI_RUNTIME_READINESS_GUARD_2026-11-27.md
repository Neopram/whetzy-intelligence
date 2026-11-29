> **Historical snapshot notice — 2026-11-27:** This document records the initial READY-gate fix only. Owner start/stop controls, bounded lifecycle drain, ActionReconciler routes, budget recovery routes and the Mission Control recovery panel were added later. For current integration status, use docs/WI_RUNTIME_AND_MISSION_CONTROL_INTEGRATION_ASSESSMENT_2026-11-27.md and docs/WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md. The test claims below remain authored, not executed.

# Runtime readiness guard implementation — 2026-11-27

## Change

The Owner endpoint `POST /api/owner/runtime/supervise` now reads the attached runtime host lifecycle status and refuses to call `RuntimeSupervisor.run_once()` unless the lifecycle reports `READY`.

When the host is missing, unprepared, still `PREPARED_NOT_STARTED`, degraded, stopping, or stopped, the endpoint returns HTTP 503 with:
`Runtime host lifecycle must be READY before task execution`.

This closes the previously identified HTTP boundary gap: an Owner tick can no longer bypass `RuntimeHostLifecycle.start()` and its database, event-ledger integrity, and process-session admission checks.

## Regression test authored

Added `test_runtime_supervision_is_blocked_until_host_lifecycle_is_ready` in `tests/test_mission_control.py`. It injects a prepared lifecycle and a spy supervisor, sends the Owner-authenticated HTTP request, asserts HTTP 503, and asserts that `run_once()` was never called.

## What this does not do

- It does not add a host activation endpoint.
- It does not start the lifecycle, worker pool, schedule poller, or operations loop.
- It does not establish a safe in-flight HTTP request drain during server shutdown.
- It does not prove a provider-backed model call works.
- It does not prove the test passes; CI has no assigned runner and the local suite has not been executed in this session.

The current behavior is deliberately fail-closed. Until a separately reviewed activation/deactivation lifecycle is implemented, Mission Control task supervision remains unavailable (503) unless a trusted host runner has explicitly started the lifecycle and set it to READY.

## Acceptance gate

Before enabling owner-triggered execution, implement and test:
1. Explicit, idempotent Owner activation/deactivation.
2. Runtime lifecycle registration for every background service before start.
3. In-flight synchronous tick tracking and cooperative cancellation.
4. Bounded server shutdown that waits for work to drain before closing the process lease.
5. HTTP contract tests for READY, PREPARED, DEGRADED, STOPPING, and STOPPED states.
6. Python 3.12 + Node 20 local verification with exact output and exit code.

No provider was called and no runtime was started by this change.
