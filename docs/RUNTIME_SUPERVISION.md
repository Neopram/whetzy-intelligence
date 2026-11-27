# WI bounded runtime supervision

Status: implemented in source and covered by authored regression tests; tests have not been executed. No continuous daemon, production activation, or hosted CI is enabled.

## Operating model

The runtime host now prepares a `RuntimeSupervisor` alongside the dormant agent mailbox workers. Its `RuntimeHostLifecycle.shutdown_event` is injected into the supervisor, so an explicit host shutdown request cancels the active bounded tick at AgentRuntime's cooperative boundaries and prevents dispatch of remaining agents; a tick invoked after shutdown has already been requested is rejected before any run row or tick-start ledger event is written. `RuntimeHostLifecycle.request_shutdown()` exposes a cooperative `threading.Event` for an embedding process to signal shutdown; it is non-blocking, does not install OS signal handlers, prevents that lifecycle instance from starting after the request, and is rechecked after database/ledger readiness so a shutdown requested during startup cannot transition the host to READY. The supervisor is available only when the trusted runtime host is explicitly prepared and attached to Mission Control.

An authenticated Owner can invoke `POST /api/owner/runtime/supervise` to run one bounded batch. Each selected enabled principal is considered at most once, sequentially, and may claim at most one queued task through the existing `AgentRuntime.execute_one()` path. Parent missions must already be QUEUED with their required approvals; the scheduler enforces assignment, skill, lease, retry and reconciliation gates. Runtime model/provider policy, daily request ceilings, PUBLIC-data eligibility and independent review remain in force.

Request body fields:
- `request_id`: required idempotency key, 1–128 characters from `A–Z a–z 0–9 . _ : -`.
- `max_agents`: optional integer 1–8, defaults to 4. The actual batch is capped by the number of enabled runtime principals.

The endpoint returns counts and per-agent outcomes with task/run identifiers and artifact hashes only. Model outputs and secrets are not copied into supervisor telemetry. Results remain AWAITING_REVIEW until a different authorized reviewer accepts them.

## Crash and retry safety

- A supervisor tick is inserted durably as RUNNING before any agent is invoked.
- Before invoking an agent, the supervisor persists `agent_in_flight` and appends `runtime.supervisor.agent_started` in the same SQLite transaction. After the agent returns or fails, it persists the result and appends `runtime.supervisor.agent_finished` atomically.
- If the process stops during an agent call, the last completed agents remain durable and the active agent remains explicitly marked uncertain. A repeated request ID returns partial progress and the uncertain agent; it never re-executes the tick.
- Reusing the same request ID returns the completed result, or the persisted partial result if the tick remains RUNNING. It never re-executes a tick automatically.
- A process crash during a model request may leave the tick RUNNING with `agent_in_flight` set. It is surfaced as `IN_PROGRESS_OR_INTERRUPTED`, not silently retried. The agent's external side effects are treated as uncertain until Owner review.
- `GET /api/owner/runtime/supervisor/runs` exposes the last 50 tick records to the authenticated Owner.
- `POST /api/owner/runtime/reconcile` permits only `CLOSE_WITHOUT_REPLAY`, with 1–32 unique bounded evidence references. If an `agent_in_flight` exists, the Owner must additionally submit `uncertain_side_effects_disposition=HOLD_FOR_MANUAL_REVIEW`; no disposition may assert that an external side effect did or did not occur. The unresolved effect remains held for manual review. Repeating the identical reconciliation is idempotent and creates no second ledger event; changing its evidence or decision after closure is rejected. The ledger event records the uncertain agent, completed-agent count, evidence references, hold disposition, `uncertain_side_effects_review_required` and `automatic_replay=false`. It does not reset tasks, retry a model call, or change external action state.
- Tick creation, each agent start/completion, tick completion/cancellation and Owner reconciliation each commit domain state with its hash-chained ledger event using one SQLite transaction. RuntimeSupervisor rejects a database/ledger path mismatch.

## Cancellation and worker telemetry

- `RuntimeSupervisor.run_once()` accepts an optional cancellation Event. It passes the signal into cancellation-aware `AgentRuntime`, stops dispatching remaining agents, and closes the tick as `CANCELLED` with an atomic audit event.
- `AgentRuntime` checks cancellation at safe boundaries around quota reservation, provider invocation, artifact persistence and submission. It cannot forcibly interrupt a synchronous provider request already in progress. Fixed-host urllib model adapters have a bounded socket timeout of 5–90 seconds (default 45); Tavily uses 5–30 seconds. A stop waits for the in-flight request to return or time out.
- `DurableWorkerHeartbeat` persists each agent's latest status, UTC timestamp and sequence with `runtime.worker.heartbeat` in one transaction. `WorkerSupervisor` emits `WORKING` before execution and `WORKED`, `IDLE` or `ERROR_BACKOFF` afterwards. RuntimeHost provisions a dormant bounded WorkerSupervisor only when principals, provider eligibility and both encryption stores are ready; RuntimeServiceRunner starts it only with explicit start_workers=True and attaches it for bounded lifecycle drain.
- When the durable heartbeat callback is explicitly marked required, failure to persist the initial `WORKING` event prevents the worker from invoking the runtime and stops the worker pool. Optional telemetry callbacks remain non-blocking.

## Durable host process recovery

- Each explicit `RuntimeHostLifecycle.start()` registers a process session in `runtime_host_sessions` and appends `runtime.host.process_started` in the same SQLite transaction. A graceful `shutdown()` closes that session and appends `runtime.host.process_stopped` atomically.
- On a later start, prior `RUNNING` sessions whose recorded process IDs are no longer alive are marked `INTERRUPTED`. The new process records `runtime.host.previous_process_interrupted` with the interrupted session IDs, `automatic_recovery=false`, `automatic_replay=false` and `owner_reconciliation_required=true`.
- A prior session whose process ID is still alive (or cannot be proven dead) blocks duplicate host startup. The host fails closed instead of stealing a live session. This is a conservative local PID check, not a distributed lease or a substitute for an external process manager.
- An already-running `WorkerSupervisor` may be explicitly attached to a READY lifecycle. Host shutdown requests stop and waits for each attached pool within one shared 0–300 second deadline. If any pool misses the deadline, the host remains `STOPPING`, the process session remains `RUNNING`, and a later Owner shutdown call may continue waiting. No in-flight call is force-killed. Unstarted worker pools cannot be attached, and host construction still does not create or start workers.
- Process-session state and its hash-chained ledger events share one transaction. An audit append failure rolls back registration/closure. The lifecycle exposes `process_session_id`, `recovery_status` and interrupted session IDs in its status projection.
- This detects abandoned host sessions; it does not recover task execution, determine whether a provider side effect completed, replay a task, restart a process, or reconcile an interrupted supervisor tick. Those remain explicit Owner-reviewed workflows.

## Explicit non-capabilities

- No background loop, scheduler thread, polling, auto-start or continuous autonomy. The lifecycle shutdown Event is wired to Owner-invoked RuntimeSupervisor ticks, but remains cooperative. The opt-in signal bridge and durable process-session detector do not install an OS service manager, watchdog or restart policy; forced provider abort and worker-pool construction is dormant and explicit start is gated by start_workers=True; bounded drain is available only for an explicitly attached, already-running WorkerSupervisor.
- No more than 8 agents per Owner-invoked batch; sequential execution avoids unbounded concurrency.
- No automatic approval of results; no mission approval, policy change, provider enablement, payment, trading, wallet signing, deployment, external publication or Whetzy mutation.
- A model call may be made only through the configured runtime gateway and consumes the adapter's Owner-configured daily request allowance. The €0 policy remains authoritative.
- A RUNNING tick is not proof that every agent completed; inspect its persisted partial results and reconcile with evidence.

## Verification status

Regression coverage includes Owner authorization, batch bounds, one-task-per-agent behavior, idempotent request IDs, persisted completed results, atomic audit rollback, per-agent progress ordering, process interruption with an in-flight agent, uncertainty-aware Owner reconciliation and cancellation. Worker coverage includes durable heartbeat persistence, audit-outage rollback, WORKING→WORKED event order and fail-closed startup. Tests are authored only; no local or hosted test execution has occurred. Current focused files contain 18 RuntimeSupervisor tests, 17 RuntimeHost tests, 15 WorkerSupervisor tests, 18 AgentRuntime tests and 9 provider-adapter tests; all are NOT EXECUTED.


### Explicit OS signal bridge (opt-in)

`RuntimeHostSignalBridge` can be installed explicitly by an embedding process from the Python main thread. It registers SIGINT and SIGTERM handlers that only set the lifecycle's cooperative shutdown Event directly; the handler does not acquire locks, exit the process, perform I/O, start workers, or force-interrupt a provider call. Normal Owner-requested shutdown is serialized with tick admission by a shared lifecycle lock. The supervisor holds that lock across the pre-start Event check and durable tick creation: if Owner shutdown wins, no tick is persisted; if tick admission wins, the shutdown is treated as cancellation of that already-admitted tick. An OS signal may arrive after admission, in which case the next safe boundary prevents agent dispatch, although the empty cancelled tick may already be durable. `restore()` returns the previous handlers. Construction of the runtime host never installs handlers automatically. A process supervisor/service manager, watchdog, restart policy, host-integrated bounded worker drain and transport abort remain external/unimplemented. A pre-existing shutdown Event is checked in `RuntimeSupervisor.run_once()` after idempotent lookup of an existing request and before insertion of a new durable tick; progress persistence itself does not inspect an out-of-scope cancellation variable. The host passes the same lifecycle lock to RuntimeSupervisor, and `RuntimeHostLifecycle.request_shutdown()` uses it to serialize Owner shutdown against new tick admission. `WorkerSupervisor.wait_stopped(timeout_seconds=...)` provides a bounded wait for its run loop to finish (0–300 seconds); it reports whether completion occurred before the deadline and never force-terminates an in-flight call.

## Durable timezone-aware scheduling (W1 / G1-06)

src/wi/schedule_registry.py provides an explicitly provisioned, dormant daily schedule registry. It validates IANA timezone identifiers and local HH:MM values, resolves occurrences using timezone-aware conversions, deterministically selects the first fold for repeated DST wall times, and rejects nonexistent local wall times during DST gaps. SKIP drops older missed occurrences; CATCH_UP_ONCE coalesces a backlog into one most-recent occurrence so recovery cannot create a burst. Occurrence identity is unique per schedule and local wall-clock occurrence. Occurrence insertion and its hash-chained ledger event share one SQLite transaction. The runtime host constructs and returns the registry but does not start a scheduler loop, create missions, enqueue tasks, start workers, or invoke providers.

**Historical implementation note — superseded below:** the first schedule-registry tranche only materialized due occurrences and still required a separate dispatch adapter. The current implementation now includes the explicit Owner-gated `ScheduleRegistry.dispatch_occurrence()` path described later in this document. It requires an already-QUEUED MissionStore mission, derives a deterministic task ID, delegates task creation to TaskScheduler.enqueue, and safely reuses only an exact matching task after an interruption. Schedule-registry tests remain authored and NOT EXECUTED pending the exact-SHA verification gate.


## Durable resource budgets (W1 / G1-07)

src/wi/resource_budgets.py implements Owner-configured integer-unit budgets across provider, task, agent and department scopes. All four limits are required before a provider call can reserve resources; missing limits fail closed. Reservations are idempotent by request ID, capacity is accounted per exact scope and period, and reservation/settlement/release state transitions share a SQLite transaction with the hash-chained event ledger. Settlement is immutable; usage above reservation is recorded as an overrun so subsequent reservations are constrained by actual usage. AgentRuntime optionally reserves estimated prompt-plus-output units before provider invocation and settles using provider usage metadata when available, otherwise the conservative estimate. The host provisions this budget service and injects it into AgentRuntime. No provider price or actual token count is inferred when the adapter does not return usage metadata; integer units are an explicit internal accounting unit.

Tests in tests/test_resource_budgets.py cover fail-closed missing limits, all-scope reservation, idempotency, over-budget denial, immutable settlement, overrun recording, release and Owner-only limit changes; authored and NOT EXECUTED. Runtime execution through the host requires explicit limits for the current UTC date before a provider call can proceed.


## ACL and provenance-aware institutional context (W1 / G1-08)

src/wi/context_registry.py implements Owner-published context records with exact department and compartment scope, explicit per-agent allowlists, PUBLIC-only runtime clearance, mandatory source reference/hash and provenance metadata. Retrieval rejects missing references, duplicate refs, unauthorized agents, compartment/department mismatches and data classes above the caller ceiling. Content is encrypted/decrypted through the injected artifact_encryption_provider, integrity-checked and audit-logged before return; missing provider fails closed. AgentRuntime consumes context_refs as explicitly untrusted evidence. This supersedes the initial plaintext-storage implementation note. Tests cover ACL, scope, data class, provenance, Owner controls, duplicate refs and fail-closed encryption; authored and NOT EXECUTED.

## Protected artifact vault (W1 / G1-09)

src/wi/artifact_vault.py adds an encrypted-artifact vault contract with mandatory injected encryption/decryption provider, ACL, data-class ceiling, bounded retention, ciphertext integrity checks, backup manifests, backup verification and Owner-gated restore/retention. RuntimeHost injects it as AgentRuntime's artifact store; runtime checks protection_ready before claiming a task or invoking a provider and has no plaintext fallback. With no provider, host runtime execution fails closed. This supersedes the initial note that the legacy ArtifactStore remained selected. A production-grade key-management adapter, database backup/restore drills and independent security review remain required.


## Task-level expired-lease reconciliation (W1 / G1-05)

TaskScheduler.reap_expired now moves every expired RUNNING lease to BLOCKED_RECONCILIATION, even when no runtime_action_requests row is visible. An expired lease cannot prove that a model/provider/tool side effect did not occur, so no expired task is automatically requeued or marked FAILED. Owner release requires an explicit HOLD_FOR_MANUAL_REVIEW disposition, bounded unique evidence references and an explicit CANCEL or REQUEUE_AFTER_RECONCILIATION decision. The per-task/attempt reconciliation record is immutable: an identical retry is idempotent and changed evidence/decision is rejected. The state change, reconciliation record and ledger event are committed in one transaction. Requeue still requires all mission-scoped external action requests to be terminal and the attempt budget to remain available. Mission Control exposes this through the Owner-authenticated POST /api/owner/tasks/reconcile-expired route. The route is a state transition only; it never invokes a model or tool.


## Explicitly polled runtime watchdog (W1 / G1-01)

src/wi/runtime_watchdog.py adds a host watchdog that is explicitly polled by its caller. It checks lifecycle readiness, database availability, event-ledger integrity and (when workers are expected) heartbeat freshness. Consecutive failures produce INVESTIGATE or RESTART_RECOMMENDED; a corrupt ledger produces OWNER_INTERVENTION_REQUIRED without appending to the corrupt chain. The watchdog records observations atomically when the ledger is healthy. It never starts a background loop, restarts or kills a process, or activates workers. RuntimeHost provisions the watchdog but does not poll it automatically. OS service-manager integration and automatic restart orchestration remain open.

## W1 bounded read-only pilot harness (G1-10)

src/wi/read_only_pilot.py prepares a pilot for 2–4 unique principals with explicit Owner approval and only runtime.status.read, context.read and artifact.read capabilities. External effects and financial actions must be explicitly false. Independent pass recording requires a reviewer who is neither the Owner nor a pilot participant and unique bounded evidence references. The harness does not start agents or claim that a pilot has run. No participants, approvals or independent pass evidence have been supplied yet.

The schedule registry now also provides an explicit Owner-gated dispatch operation. It requires an already-QUEUED MissionStore mission in the schedule's department, derives a deterministic task ID from the occurrence, and uses TaskScheduler's existing approval and lease-fencing controls. A crash after task enqueue but before occurrence status commit can be retried safely: the adapter reuses the deterministic task only when its mission, agent, skill and payload bindings match exactly. Mission Control exposes POST /api/owner/schedules/dispatch. Dispatch is an explicit authenticated action; materialization alone never enqueues or executes work.

RuntimeHost now injects EncryptedArtifactVault as AgentRuntime's artifact store. AgentRuntime checks protection_ready before claiming a task or invoking a provider, and writes generated artifacts through the vault with per-agent ACL metadata. Release-readiness compatibility reads use an explicit Owner-only path. When no approved encryption provider is supplied, host runtime execution fails closed before task claim; no plaintext fallback is used by the host runtime. The legacy ArtifactStore remains available to isolated tests and non-host compositions, but is no longer the artifact store selected by build_runtime_host.

ContextRegistry now also uses the same injected encryption/decryption provider as the artifact vault. Context content is stored as authenticated-provider ciphertext (base64 transport encoding only), decrypted only after ACL checks, and SHA-256 verified before the audit-before-return step. With no provider, publication and retrieval fail closed; no plaintext fallback remains. The host passes the optional artifact_encryption_provider into both context and artifact stores.


## Owner-gated signing-key rollover coordinator (W1 / G1-02)

src/wi/runtime_key_rotation.py adds a two-phase rollover coordinator with injected SecretManagerAdapter and ProcessManagerAdapter contracts. It stages an opaque key version, records a durable intent without key material, activates the staged version, rotates SessionAuthority (revoking all prior runtime sessions), records the rotation, and requests a bounded host restart. Restart results are sanitized; failed/unaccepted restart requests remain RESTART_PENDING rather than being reported as complete. Mission Control exposes an Owner-authenticated POST /api/owner/runtime/rotate-key. No secret manager or process manager adapter is configured by default, so the coordinator remains disabled and refuses rotation. The external adapters, failure recovery drills and independent review remain outstanding.


## Explicit OS service-manager adapters (W1 / G1-01, G1-02)

src/wi/process_manager.py provides fixed-argument, bounded-timeout SystemdProcessManager and WindowsServiceProcessManager adapters. Service names are constrained by platform-specific allowlists; subprocess calls do not use a shell and return sanitized status only. RuntimeHost does not instantiate these adapters or activate any service. An Owner-controlled deployment may inject an adapter into the key-rotation coordinator; no service name, service unit, process manager or restart action is configured by this change. Adapter tests are authored but NOT EXECUTED.

Owner-authenticated Mission Control routes now expose the explicit controls without starting background work: POST /api/owner/schedules/register, /api/owner/schedules/materialize and /api/owner/schedules/dispatch; POST /api/owner/resource-budgets/set; POST /api/owner/context/publish and /api/owner/context/disable; POST /api/owner/pilot/prepare and /api/owner/pilot/accept; and POST /api/owner/runtime/rotate-key. All routes require an Owner principal and call the corresponding fail-closed service. These routes do not activate workers or providers. Context publish and artifact writes remain unavailable until the approved encryption provider is injected.


## Mailbox encryption, outbox, rate limits and retention (W1 / G1-04)

AgentMailbox now accepts the same injected encryption-provider contract used by the protected context and artifact stores. New subjects and bodies are encrypted together before persistence; only an opaque marker and base64 ciphertext are stored in the message row. Reads decrypt through the injected provider and fail closed when it is absent or returns invalid ciphertext. Existing legacy plaintext rows are migrated in-place only when a provider is supplied; without one they remain quarantined and cannot be read or mutated through mailbox APIs. The host injects the optional artifact_encryption_provider into the mailbox, so the mailbox remains unavailable until an approved provider is configured.

Persistent per-sender minute/day rate counters are committed with each send/reply. The default limits are 30/minute and 500/day and are configurable within hard bounds. list_outbox supports sender-scoped queries; Mission Control exposes the Owner-only GET /api/owner/mailbox/outbox oversight projection. Expired messages remain inaccessible; the explicit Owner-only POST /api/owner/mailbox/retention-sweep erases encrypted payload bytes in bounded batches, records MESSAGE_PAYLOAD_ERASED, and retains non-content audit metadata. The database trigger permits only one-way payload erasure after EXPIRED and after the message expiry timestamp; message payloads and events otherwise remain immutable.

The encryption provider is still deployment-injected and no production key-management adapter is configured. Tests use a test-only reversible cipher and are NOT EXECUTED; that cipher is not suitable for production.


## Explicit zero-cost model discovery (W1 / G1-03)

src/wi/model_probes.py provides two read-only probes: OpenRouter's public model catalog and the fixed loopback Ollama endpoint at 127.0.0.1:11434. Both use GET only, fixed destinations, redirect refusal, bounded response size and bounded timeouts. The OpenRouter probe reports public catalog entries whose advertised prompt/completion prices are zero, but explicitly does not claim account quota, terms acceptance, residency or benchmark verification. The Ollama probe reports local installed model tags/version without generating a prompt. RuntimeHost constructs dormant probe objects; no network request is made at host construction. Mission Control exposes POST /api/owner/models/probe for an explicit Owner-triggered probe. Probe results never enable candidates or alter the model catalog.

ModelGateway now requires HTTPS or content-addressed evidence references plus SHA-256 snapshot digests for terms, quota, benchmark and EU/local-host evidence, in addition to fresh timestamps and the existing zero-price, quota, rate-limit and privacy gates. The catalog carries explicit null digest slots and all candidates remain disabled. Public catalog discovery is not proof of account-specific quota, legal terms, data residency or model quality; those require separate evidence and Owner review.


The model probes now include an append-only ModelEvidenceArchive in the runtime database. Owner-triggered probe results are archived as raw source bytes with SHA-256 verification, source, timestamp and metadata; archive creation and the hash-chained ledger event commit in one SQLite transaction. Duplicate snapshots are idempotent. Owner-only list and retrieval endpoints expose the archived snapshot; retrieval rechecks the digest and appends an audit event before returning bytes. The archive stores discovery evidence only: it does not promote catalog candidates or turn a public zero-price listing into account-quota/terms/privacy/benchmark approval.

The encrypted mailbox now has an agent-authenticated HTTP surface: GET inbox/outbox and POST send/claim/acknowledge/respond. Each route passes the bearer token to AgentMailbox/SessionAuthority, applies the shared-department and message-state checks, and is unavailable when the encryption provider is absent. Owner-only mailbox oversight and bounded retention routes remain separate.


The runtime host can now be provisioned as an Owner-authenticated control plane even when the runtime principal catalog is empty or no model adapter is enabled. It exposes `agent_execution_ready` and `provider_execution_ready` as explicit booleans; both remain false unless principals and an eligible provider adapter are configured. Empty catalogs do not trigger workers, providers or agent sessions, and AgentRuntime continues to deny model execution when ModelGateway has no eligible candidate. This allows Owner-only governance, evidence archiving and read-only probe endpoints to exist without pretending the institution has active agents or model capacity.


Mailbox worker delivery now has an Owner-configured bounded retry policy: default five claims, exponential backoff from 15 seconds capped at 900 seconds, and terminal dead-lettering after the attempt budget or message TTL. Retry state is represented by the durable claim lease and append-only MESSAGE_RETRY_SCHEDULED / MESSAGE_RETRY_LIMIT_EXCEEDED events. AgentMailboxWorker catches handler/validation/delivery failures, requests a bounded defer, and returns the resulting state; it never starts itself. Retry policy bounds are configured on the trusted host-side mailbox object, not caller-controlled per message.


Resource budgets now support three additional durable dimensions alongside provider/task/agent/department: `tool`, `compute` and `storage`. Owner-configured limits are enforced by explicit auxiliary reserve/settle/release APIs. Reservations are idempotent, require an explicit dimension/scope/period limit, count outstanding reservations and settled actual usage, record overruns, and append their ledger event in the same SQLite transaction. Only the reserving actor may settle or release; settled usage is immutable. AgentRuntime now enforces tool reservations before adapter invocation and token-equivalent compute reservations alongside provider/task/agent/department budgets. EncryptedArtifactVault meters canonical plaintext bytes on encrypted writes. These counters represent resource units, not CPU-seconds or inferred monetary cost.


Daily schedules now have a durable bounded polling coordinator. The Owner materialization endpoint passes through a persisted minimum-interval guard (15 seconds by default), records poll completion in the event ledger, and returns a throttled response when invoked too frequently. The poller can also be explicitly started as a cooperative background loop, has bounded error backoff, is single-use, and supports stop/wait_stopped so RuntimeHostLifecycle can attach it for bounded shutdown. RuntimeHost only provisions the poller; it does not start it. A deployment/service runner must explicitly start it after readiness and attach it to lifecycle supervision. No task is executed by occurrence materialization; dispatch still requires the Owner-approved queued mission.


Resource-budget reconciliation now has an Owner-only aggregate projection at `GET /api/owner/resource-budgets/summary`. It reports primary provider/task/agent/department scopes and auxiliary tool/compute/storage scopes, split into outstanding reservations, settled actual units and overrun counts, optionally scoped to a period in the service layer. The projection reports resource units only; it does not infer monetary cost or normalize incomparable units. Owner authorization is required.

The aggregate resource-budget projection is also exposed through the Owner-authenticated Mission Control endpoint. The HTTP contract rejects unauthenticated callers and returns the same grouped scope projection; this is read-only and does not configure limits or trigger resource consumption.


Auxiliary budget enforcement is now wired into AgentRuntime tool execution: a tool-specific reservation is required before invoking the adapter, and the configured tool units are settled after the call (including conservative charge when the adapter raises, because external side effects may be uncertain). A missing tool limit blocks the adapter call and removes the unexecuted action request so the caller can retry after Owner configuration. Model inference also reserves a `compute` dimension using token-equivalent inference units, settles from provider usage metadata when valid, and otherwise uses the conservative estimate. These compute units are not CPU-seconds or a monetary cost. Artifact storage byte metering remains a separate integration gap.


Artifact storage is now byte-metered when the runtime host injects ResourceBudgetLedger. EncryptedArtifactVault reserves the canonical plaintext byte length against the Owner-configured `storage:artifact-vault` scope before encryption/write, settles the same byte count after the encrypted file is durable, and returns an existing content-addressed artifact idempotently without double charging when its ACL/state match. Missing storage budget fails closed before writing. If metadata/audit commit fails after the byte reservation is settled, the usage remains conservatively charged; orphan cleanup is attempted for a newly created encrypted file.


An opt-in `WindowsDPAPIEncryptionProvider` is available for local Windows deployments. It delegates encryption/key storage to Windows DPAPI in current-user scope and binds payloads to an application-specific optional entropy value. It is deliberately not auto-selected or activated by RuntimeHost. DPAPI current-user ciphertext is tied to the Windows user profile and is not a portable cross-machine backup key; recovery requires the same Windows identity/profile. The adapter has a platform-gated round-trip test authored but not executed. Production use still requires explicit host injection, a recovery/backup procedure, Windows security review and an operational test on the target host.


## Runtime operations supervisor and scheduled retention

`RuntimeOperationsSupervisor` is provisioned by `build_runtime_host` but remains dormant. After the host is explicitly READY, a trusted service runner must attach it through `RuntimeHostLifecycle.attach_managed_service()` and explicitly call `start()`. It starts the durable SchedulePoller, periodically evaluates the RuntimeWatchdog, and performs a daily UTC retention sweep for expired mailbox payloads and encrypted artifacts. The maintenance interval and last successful counts are persisted; a successful sweep and its hash-chained ledger event share one SQLite transaction. A sweep is skipped fail-closed unless both mailbox and artifact encryption are ready. It does not execute missions, enable providers, start agent workers, or automatically restart/terminate the host.

Host shutdown signals the operations supervisor, stops the schedule poller, waits within the shared shutdown deadline, then drains attached worker pools. If a service does not confirm stop, the host remains STOPPING and its durable process session remains RUNNING. The operations supervisor is not auto-attached or started by host construction. Deployment-specific service registration, service-manager policy, restart approval and real process-kill drills remain separate operational prerequisites.

ContextRegistry now supports a bounded retention period (default 365 days, maximum 3,650), stores an explicit UTC expiry for new records, denies retrieval after expiry, and exposes an Owner-only bounded sweep that disables expired records with an atomic ledger event. Legacy context rows without expiry remain active until an Owner defines a migration/retention decision; they are not silently expired. RuntimeOperationsSupervisor includes context expiry in its daily retention cycle and persists the count.

Resource budgets now accept only canonical UTC daily (`YYYY-MM-DD`) or monthly (`YYYY-MM`) periods, preventing arbitrary labels from creating ambiguous rollover buckets. Owner reconciliation labels primary model usage and inference compute as `inference_tokens`, storage as `plaintext_bytes`, and tool consumption as `owner_defined_operation_units`; tool units are intentionally not compared across different tools. Period rollover occurs by selecting the next explicit period; old reservations remain immutable in their original period. No monetary value is inferred.


The optional WindowsDPAPISecretManager now implements the injected runtime key-manager contract: it stages random 256-bit signing keys as DPAPI-encrypted ciphertext in a local versioned store, activates a version, rolls back to the prior active version, and returns only decrypted active bytes to the trusted host loader. RuntimeHost loads the active key from an injected manager when present and fails closed if that manager cannot return valid key material; environment-variable fallback is used only when no manager is injected. The store is tied to the current Windows user profile, has no cross-profile recovery, and is not instantiated by default.


Model eligibility now has an injectable evidence-membership verifier. RuntimeHost binds ModelGateway to ModelEvidenceArchive, so a candidate's terms, quota, benchmark and EU/local-routing evidence references must resolve to an exact archived SHA-256 snapshot; an HTTPS URL and claimed digest alone are no longer sufficient in the runtime host. Owner-supplied policy evidence can be archived through the local Owner-authenticated Mission Control endpoint, with strict source/type/timestamp/size validation, DPAPI/provider encryption at rest, append-only metadata, digest verification and Owner-only retrieval. Probe snapshots remain read-only, separately archived and never enable a model by themselves. Actual account quotas, current legal terms, EU routing evidence and independent benchmarks still need real Owner-supplied/verified material; no provider is enabled.

EncryptedArtifactVault now supports canonical-Owner legal holds. A held artifact is excluded from expiry processing; only FGT can place or release the hold, each transition is audited, and backup manifests preserve hold state across restore. The retention scheduler therefore respects legal holds rather than deleting all expired artifacts indiscriminately.

`RuntimeServiceRunner` now provides the explicit process entrypoint contract: it starts the prepared host, attaches and starts the dormant RuntimeOperationsSupervisor, optionally installs the main-thread SIGINT/SIGTERM bridge, waits for shutdown, and performs bounded lifecycle drain. It is not invoked by build_runtime_host; deployment-specific systemd/Windows service registration must launch the runner. If drain is not confirmed, the runner remains active and permits a subsequent shutdown attempt rather than reporting a false stop.


### Durable schedule-poller operations metrics

The SchedulePoller maintains persistent operational counters alongside its cadence state:
- total successful polls and total materialized occurrences;
- throttled poll attempts (without moving the last successful poll timestamp);
- failed materialization attempts and the last bounded error class;
- last and maximum observed poll duration in milliseconds.

Successful poll metrics and the completion ledger event commit in the same SQLite transaction. Materialization failures persist a failure count and append a `schedule.poll.failed` hash-chained event before the exception is propagated to the supervisor. The metrics are exposed through the poller status projection and survive process restarts. They are operational telemetry, not proof that scheduled tasks were executed.

The 366-day lookback remains a hard bound. An explicit Owner-approved recovery policy for outages exceeding that bound is still an acceptance blocker; the poller must not silently claim complete catch-up beyond its configured horizon.


### Explicit managed worker-pool lifecycle

RuntimeHost may provision a dormant bounded `WorkerSupervisor` only when enabled principals, eligible model adapters, artifact encryption and context encryption are all ready. Provisioning does not start a thread or call a provider. The pool renews short-lived agent sessions for each cycle, enforces bounded concurrency, emits required durable heartbeats, and cooperatively observes the shared shutdown event.

The process entrypoint keeps worker execution disabled by default. Starting workers requires an explicit `RuntimeServiceRunner(..., start_workers=True)` opt-in; the runner attaches the started pool to the host lifecycle so shutdown stops and waits for it under the shared deadline. Runner status distinguishes workers that are running from providers that may be called. This opt-in is not enabled by host construction or Mission Control.

The worker pool cannot forcibly terminate an in-flight provider socket. Provider transport cancellation and process-kill recovery drills remain open acceptance requirements.


### Cooperative cancellation of provider transport

The fixed-host OpenAI-compatible adapter advertises cancellation support. When AgentRuntime supplies its shared cancellation Event, the adapter runs the bounded HTTP(S) request with a watcher that closes the active connection when shutdown is requested. Redirects remain prohibited, TLS uses the platform default verification context, responses remain size-bounded, and the existing fixed provider endpoint registry is unchanged. Adapters that do not advertise cancellation support retain the legacy call signature.

If the connection closes because cancellation was requested, AgentRuntime maps the transport failure to its cooperative cancellation path and settles the already-reserved budget conservatively. This is best-effort socket interruption, not a hard process kill: DNS/TLS setup and operating-system behavior still require target-host fault-injection and recovery drills.


### Owner-governed budget calibration and alerting

Provider usage calibration is an append-only evidence archive. The canonical Owner records the source reference and SHA-256 digest, provider/model identity, observation timestamp, runtime-estimated input/output tokens and provider-reported input/output tokens. The Owner-only projection reports per-sample absolute token error and error ratio. Duplicate evidence identifiers/source tuples are rejected; every accepted record is committed with a hash-chained ledger event.

Calibration is observational only: it does not rewrite estimates, limits, reservations or provider selection. Evidence must be independently obtained and verified; an evidence reference/digest recorded by the Owner is not itself an independent provider attestation.

Budget alert thresholds are configured explicitly by the Owner per dimension, scope and period, and require an existing explicit budget. Warning and critical percentages must be ordered and within 1–100. The read-only evaluator compares reserved plus settled usage against the configured limit and labels results NORMAL/WARNING/CRITICAL with the dimension's unit. No default limits or alert thresholds are invented; scopes without a configured alert policy are silent. This facility does not yet meter future non-inference compute workloads.
 
### Explicit legacy context-retention migration

Legacy context rows without an expiry are not silently assigned a policy. The Owner can inspect a bounded inventory, then explicitly select unique context references and a retention duration (1–3650 days). Migration derives expiry from the original timezone-aware publication timestamp, writes a per-record hash-chained audit event in the same transaction, and reports records already due for the next retention sweep. Invalid/naive legacy timestamps require manual remediation; already-expiring records cannot be overwritten. Inventory is read-only and migration does not itself erase content.


### Compartment governance, retrieval ranking and freshness

The Owner can configure a department/compartment policy with an explicit agent allowlist and allowed data classes, and can disable that compartment. The policy is enforced on both publication and retrieval in addition to each record's own agent allowlist, department/compartment match and caller clearance. Existing compartments without a policy retain their prior per-record ACL behavior until the Owner explicitly configures a policy; no default allowlist is inferred.

Retrieval accepts either caller-specified order or deterministic newest-publication-first ranking using normalized UTC timestamps. It reports publication time and age in days, rejects future/naive timestamps, and can enforce an explicit maximum age (1–3650 days) by withholding stale records. The default remains caller order with no additional age window, preserving existing callers. Ranking/freshness parameters and computed age are included in retrieval audit events.


### Owner-approved extended schedule recovery horizon

The default scheduler lookback remains 366 days. It can be extended only through `ScheduleRegistry.set_recovery_policy`, which requires canonical Owner FGT, an explicit bounded reason code and an approval reference. The approved horizon is bounded to 1–3650 days and is persisted with a hash-chained `schedule.recovery_policy_set` event. SchedulePoller reads the policy on each poll, so a policy change is applied without rebuilding the poller. Without an Owner-approved record, the configured conservative constructor horizon remains in effect.

An extended horizon does not create a replay burst: SKIP schedules still consider only the current local day; CATCH_UP_ONCE coalesces backlog to one most-recent due occurrence; occurrence IDs remain deterministic and unique. The policy records an approval reference but does not independently validate an external approval system. No extended horizon has been activated in this repository's runtime.


### Read-only operating-system service liveness

The fixed-identity systemd and Windows Service Control Manager adapters now expose bounded read-only status queries in addition to their explicit restart request methods. systemd status reads ActiveState/SubState/MainPID; Windows status parses the SCM service state. Unknown platform, command timeout, missing service or unrecognized output returns UNKNOWN/unavailable rather than implying health. Status probes do not install, start, stop or restart a service.

This provides a service-manager liveness primitive only. No deployment unit, Windows service registration, restart policy, runner invocation or target-host recovery drill is installed or activated by this repository change.
