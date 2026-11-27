> **Historical tranche notice:** The NOT EXECUTED statements below describe the 2026-11-25 tranche snapshot. They remain valid as historical evidence, but do not describe the current exact-SHA verification request. The current suite is still not verified until a full run is captured on the exact PR head; see docs/LOCAL_VERIFICATION.md.

# W1 continuation packages 1–6 — implementation evidence

Status: implementation scope closed for sequencing on 2026-11-25. The G1 controls remain IN_PROGRESS; residual target-host, evidence, independent-review and operational gates are carried forward and are not waived. Authored tests are NOT EXECUTED; no host service, worker, provider, key store, pilot, deployment or financial integration is activated. See `docs/W1_IMPLEMENTATION_SCOPE_CLOSURE.md`.

## 1. Worker cancellation and crash recovery (G1-05)

- `AgentRuntime.execute_one` accepts a cooperative cancellation event, checks it at safe boundaries and forwards it only to adapters that explicitly advertise cancellation support.
- The fixed-host OpenAI-compatible adapter supports cancellation-aware HTTP(S) transport closure and raises `ProviderCancelled` rather than returning partial output. `AgentRuntime` maps a cancellation-triggered transport failure to `RuntimeCancelled` and settles reserved inference/compute-equivalent usage conservatively.
- `WorkerSupervisor` passes its shared stop event to cancellation-aware runtimes, stops claiming new work after shutdown, exposes bounded drain status, and now records cooperative cancellations separately from worker errors in per-agent status and run summaries. A cancellation during shutdown ends in STOPPED rather than ERROR_BACKOFF.
- Regression tests in `tests/test_providers.py` cover pre-cancelled requests and closure of an in-flight transport; `tests/test_worker_supervisor.py` covers normal cancellation accounting and STOPPED heartbeat semantics. These tests are authored, NOT EXECUTED.
- Still open: target-host socket/process-kill fault injection, interrupted-process recovery evidence and independent operational review. Socket close is cooperative/best-effort, not an OS hard-kill guarantee.

## 2. OS service and signing-key readiness (G1-01/G1-02)

- `RuntimeServiceRunner` is an explicit process entrypoint; host construction remains dormant. It starts the READY lifecycle, managed operations and only starts workers when explicitly constructed with `start_workers=True`. Shutdown is bounded and preserves a non-stopped state if drain is unconfirmed.
- Systemd and Windows service adapters expose bounded read-only status and fixed-argument restart requests. They do not install, start or stop services automatically.
- `WindowsDPAPISecretManager` supports one-time initial provisioning, encrypted key versions, activation, rollback and active-key retrieval under the current Windows user profile. Its new secret-free `status()` projection reports configured/provider readiness, active version and profile-bound portability limitations without returning key material. RuntimeHost only consumes an injected secret manager and fails closed on invalid key material.
- Still open: deployment-specific bootstrap/service registration, approved restart policy, actual target-host key provisioning, same-profile backup/recovery drills, partial-rotation/audit-failure drills and independent security review. No service or key store was provisioned or activated here.

## 3. Schedule recovery and operational telemetry (G1-06)

- `ScheduleRegistry.metrics()` now returns a bounded read-only per-schedule inventory: enabled state, total/materialized/dispatched occurrences, count of overdue materialized occurrences at the observation timestamp, oldest materialized due time/age and last materialization timestamp.
- `SchedulePoller.status()` includes that inventory and explicitly labels it read-only. Existing poll counters, failure/throttle counters and duration metrics remain persisted.
- No metric triggers dispatch or replay. `SKIP` and `CATCH_UP_ONCE` behavior remains unchanged; extended lookback still requires explicit Owner approval.
- New regression coverage asserts overdue occurrence count and is authored, NOT EXECUTED.

## 4. Resource-budget unit integrity (G1-07)

- Budget dimensions remain explicit: provider/task/agent/department inference tokens, tool Owner-defined operation units, storage plaintext bytes, and compute inference-token-equivalent units as currently measured from model token usage.
- The compute label is explicit about the current measurement basis; it must not be represented as CPU-seconds, GPU-seconds, energy or host compute telemetry.
- Provider calibration evidence and alert thresholds remain Owner-recorded/configured. No default limits or thresholds are invented and no budget policy is auto-adjusted.
- New unit-label regression coverage is authored, NOT EXECUTED. Actual provider export calibration and future non-inference compute metering remain open.

## 5. Read-only pilot evidence workflow (G1-10)

- `ReadOnlyPilot` now exposes Owner-only `get_pilot` and bounded `list_pilots` inspection. The projections include exact principal/capability/scope/approval, timestamps, reviewer and evidence references; inspection does not execute the pilot.
- The pilot remains limited to 2–4 unique principals, explicitly read-only capabilities, no external effects and no financial actions. Independent acceptance still requires a reviewer distinct from Owner and participants, plus evidence references.
- The actual pilot remains NOT RUN. Principal selection, Owner approval, independent reviewer and observed operational evidence are outstanding; the new inventory methods do not promote acceptance status.

## 6. Model terms, quota, benchmark and residency evidence (G1-03)

- RuntimeHost binds ModelGateway to the immutable ModelEvidenceArchive. Evidence must match exact archive membership and SHA-256; terms, quota, benchmark and EU/local routing evidence are separately typed and encrypted at rest for Owner-submitted policy evidence. A new bounded Owner-only `list_policy_evidence()` inventory exposes type/source/time/digest metadata without exposing ciphertext or plaintext snapshot content.
- Owner-authenticated Mission Control routes support evidence submission, exact-record retrieval and a bounded metadata inventory at `GET /api/owner/models/policy-evidence` with optional type/limit filters. Read-only OpenRouter/Ollama probes are explicit Owner actions and do not run at startup.
- Still open: current account-specific terms/quota, EU/local routing attestations, independent held-out benchmarks and explicit Owner eligibility approval. No provider or model is enabled by these changes.

## Verification and release boundary

- Tests added/expanded for schedule telemetry, budget unit labels and pilot inspection; provider cancellation tests already cover in-flight closure. All tests remain NOT EXECUTED by instruction.
- No local test, CI, deployment, service registration, provider call, pilot execution, credential provisioning, key activation, live trading, custody or money movement occurred.
- W1 remains IN_PROGRESS until operational evidence and independent reviews close each remaining criterion. Final test execution and PR merges remain deferred until all waves are implemented.


## Retention dry-run controls — G1-04 / G1-08 / G1-09

- Mailbox, encrypted artifact vault and institutional context registry now each expose bounded Owner-only retention previews. They report eligible records and next-batch counts without erasing payloads, disabling context, deleting artifact files or changing metadata.
- Artifact preview separately counts expired artifacts protected by legal hold and excludes them from eligible deletion.
- RuntimeOperationsSupervisor aggregates all three previews, refuses the preview if any required encryption/protection provider is not ready, and reports `mutations_performed: false`.
- Mission Control exposes Owner-authenticated `GET /api/owner/runtime/retention-preview?limit=N`. This is a dry-run endpoint only; it does not invoke the retention sweep or alter the daily cadence.
- Regression coverage is authored in mailbox, artifact vault, context registry, runtime operations and Mission Control tests. All remain NOT EXECUTED.


### Retention dry-run verification contract

The Owner preview is a distinct read-only operation, not a retention run:
- Mailbox preview counts expired payloads awaiting erasure and old rate-limit events awaiting cleanup; it does not erase payloads or delete rate events.
- Artifact preview counts expired enabled artifacts eligible for expiry and separately reports expired legal-hold artifacts excluded from the batch; it does not disable metadata or unlink files.
- Context preview counts expired enabled records; it does not disable them.
- The aggregate supervisor preview checks protection readiness before querying stores, bounds each queue, and reports that no mutations were performed.
- The HTTP endpoint requires an authenticated Owner principal. No automatic invocation was added to host startup or scheduled maintenance.


### Resource-budget alert control plane — G1-07

- Mission Control exposes Owner-authenticated `POST /api/owner/resource-budgets/alert-policy` to persist warning/critical thresholds against an existing explicitly configured budget limit. No default thresholds or limits are created.
- Mission Control exposes Owner-authenticated `GET /api/owner/resource-budgets/alerts?period=YYYY-MM-DD` (or canonical monthly period) to evaluate reserved plus settled usage. The projection explicitly identifies itself as read-only and reports that budget limits were not mutated.
- Regression coverage exercises Owner configuration and read-only alert evaluation; NOT EXECUTED.
