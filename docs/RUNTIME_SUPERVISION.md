# WI bounded runtime supervision

Status: implemented in source and covered by authored regression tests; tests have not been executed. No continuous daemon, production activation, or hosted CI is enabled.

## Operating model

The runtime host now prepares a `RuntimeSupervisor` alongside the dormant agent mailbox workers. The supervisor is available only when the trusted runtime host is explicitly prepared and attached to Mission Control.

An authenticated Owner can invoke `POST /api/owner/runtime/supervise` to run one bounded batch. Each selected enabled principal is considered at most once, sequentially, and may claim at most one queued task through the existing `AgentRuntime.execute_one()` path. Parent missions must already be QUEUED with their required approvals; the scheduler enforces assignment, skill, lease, retry and reconciliation gates. Runtime model/provider policy, daily request ceilings, PUBLIC-data eligibility and independent review remain in force.

Request body fields:
- `request_id`: required idempotency key, 1–128 characters from `A–Z a–z 0–9 . _ : -`.
- `max_agents`: optional integer 1–8, defaults to 4. The actual batch is capped by the number of enabled runtime principals.

The endpoint returns counts and per-agent outcomes with task/run identifiers and artifact hashes only. Model outputs and secrets are not copied into supervisor telemetry. Results remain AWAITING_REVIEW until a different authorized reviewer accepts them.

## Crash and retry safety

- A supervisor tick is inserted durably as RUNNING before any agent is invoked.
- Progress is persisted after each agent completes or fails.
- Reusing the same request ID returns the completed result, or the persisted partial result if the tick remains RUNNING. It never re-executes a tick automatically.
- A process crash during a model request may leave the tick RUNNING. It is surfaced as `IN_PROGRESS_OR_INTERRUPTED`, not silently retried.
- `GET /api/owner/runtime/supervisor/runs` exposes the last 50 tick records to the authenticated Owner.
- `POST /api/owner/runtime/reconcile` permits only `CLOSE_WITHOUT_REPLAY`, with 1–32 bounded evidence references. It closes the tick as `RECONCILED_NO_REPLAY`; it does not reset tasks, retry a model call, or change external action state.

## Explicit non-capabilities

- No background loop, scheduler thread, polling, auto-start or continuous autonomy.
- No more than 8 agents per Owner-invoked batch; sequential execution avoids unbounded concurrency.
- No automatic approval of results; no mission approval, policy change, provider enablement, payment, trading, wallet signing, deployment, external publication or Whetzy mutation.
- A model call may be made only through the configured runtime gateway and consumes the adapter's Owner-configured daily request allowance. The €0 policy remains authoritative.
- A RUNNING tick is not proof that every agent completed; inspect its persisted partial results and reconcile with evidence.

## Verification status

Regression coverage includes Owner authorization, batch bounds, one-task-per-agent behavior, idempotent request IDs, persisted completed results, interrupted-tick no-replay and evidence-gated Owner reconciliation. Tests are authored only; no local or hosted test execution has occurred.
