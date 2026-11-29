# WI OS — Local-First, Hybrid & Offline Operations Runbook

Date: 2026-11-29  
Target host profile: Owner's Windows 11 Home PC; Ryzen 5 7530U (6 cores / 12 threads), 16 GB RAM; no dedicated NVIDIA GPU identified in the prior host inventory.  
Status: target architecture and runbook, not an installation result. Exact current disk headroom must be re-measured before setup.  
Default: EUR 0, localhost-only.

## 1. Operating promise

WI OS should be usable locally even when no cloud account is connected, external AI providers are disabled, no GPU is available, the Internet is disconnected or a remote service is down.

This promise applies to the deterministic local core: identity, permissions, policy, local data, missions, task state, local search over indexed content, audit history, diagnostics and local UI. A task needing web search, a remote model, GitHub, Railway or another external system cannot be completed offline; it must be visibly held or deferred.

Local-first does not mean every AI capability can run offline. The system must identify capability dependencies and report the degraded mode accurately.

## 2. Windows host architecture

The first supported installation is a user-space application stack on Windows 11:
- Python / WI services.
- Existing Node-based renderer or Mission Control assets where required by the repository.
- File-backed SQLite databases using existing store contracts.
- Encrypted artifacts/context/mailbox only when a production-suitable host-injected encryption provider is available.
- Localhost web interface bound to loopback.
- Optional Ollama local inference, bound to loopback.
- Optional WSL2 for Linux-only development/test dependencies.
- Optional OCI container or VM sandbox only for workloads whose threat model requires it and when the host can support it.

Do not make WI a Windows driver, kernel extension or replacement shell. Windows user-mode processes have isolated process contexts; kernel-mode components run with broader shared privileges and failures can affect the OS. WI belongs in user space and should use established host isolation mechanisms. [Microsoft: user mode and kernel mode](https://learn.microsoft.com/en-us/windows-hardware/drivers/gettingstarted/user-mode-and-kernel-mode) and [Microsoft: Windows kernel-mode HAL](https://learn.microsoft.com/en-us/windows-hardware/drivers/kernel/windows-kernel-mode-hal-library)

### 2.1 Native-first stack selection

Preferred initial order:
1. Run existing WI Python and Node toolchain natively on Windows if pinned dependencies support it.
2. Keep existing SQLite file-backed architecture and database ownership. Do not introduce a new DB or cache merely for fashion.
3. Use current process/service adapters only after contracts and configuration are reviewed.
4. Add WSL2 only where the build or test contract requires Linux.
5. Add containers or VMs only when the isolation benefit exceeds disk/RAM/CPU/maintenance cost.

Docker, WSL2, Postgres, Redis and Kubernetes are not prerequisites for a local WI Core unless repository evidence proves otherwise.

### 2.2 Windows 11 Home constraints and native process containment

The currently reported host edition is Windows 11 Home. Microsoft lists Windows Sandbox as supported on Pro, Enterprise, Pro Education/SE and Education editions; Windows Home is not in the supported edition matrix. Therefore WI Local Core must not require Windows Sandbox. [Microsoft: Windows Sandbox editions](https://learn.microsoft.com/en-us/windows/security/threat-protection/windows-sandbox/windows-sandbox-overview).

A safer low-cost first step is a native user-mode worker adapter:
- create workers under a dedicated, least-privilege Windows account or restricted token where supported;
- group worker process trees with Windows Job Objects;
- set process/job memory and CPU limits, wall-time, process-count and kill-on-close behavior;
- collect exit status and resource accounting through the Job Object completion/notification model;
- keep worker filesystem access inside a dedicated WI workspace and block arbitrary network egress at the application/provider layer;
- never run agent code as Administrator or with the Founder desktop token.

Windows Job Objects support CPU, memory, process and time limits and can terminate processes when the last job handle closes. They are valuable for lifecycle/resource enforcement, but do **not** by themselves provide a complete filesystem/network/security sandbox. [Microsoft: Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects), [Microsoft: Job Object limits](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information).

Windows AppContainer provides stronger resource and network isolation boundaries, but a Python worker cannot be assumed to run inside one without a dedicated, tested launcher/packaging adapter. Treat AppContainer as a later engineering option, not as enabled by this runbook. [Microsoft: AppContainer isolation](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation).

Windows Sandbox should remain an optional test environment for supported editions only. Its default configuration can include networking and clipboard sharing; untrusted workloads should use a tailored configuration with networking disabled and folders mapped read-only where possible. [Microsoft: Windows Sandbox usage](https://learn.microsoft.com/en-us/windows/security/threat-protection/windows-sandbox/windows-sandbox-overview).

### 2.2 WSL2 resource discipline

WSL2 consumes host RAM and CPU. Microsoft documents configurable memory, processor and swap limits; settings must be based on measured headroom, not nominal totals. Networking mode also changes localhost/LAN behavior and must not accidentally expose a local service. [Microsoft: WSL configuration](https://learn.microsoft.com/en-us/windows/wsl/wsl-config) and [Microsoft: WSL networking](https://learn.microsoft.com/en-us/windows/wsl/networking)

For the current 16 GB profile:
- Do not give WSL2 most of system memory.
- Keep WSL2 off unless needed.
- Start with a small explicit memory/CPU/swap budget informed by actual available RAM.
- Do not run WSL2 + containers + Ollama model loading + browser + many Python workers concurrently without measuring pressure.
- Validate localhost forwarding and firewall scope after every networking-mode change.
- Never expose Mission Control to LAN/public interfaces as a shortcut.

Exact .wslconfig values should be decided during installation after checking current free RAM, active workload, disk and swap. This document deliberately does not prescribe a guessed value.

## 3. Hardware-aware execution profiles

Agent profiles are not OS processes. 39 agent identities do not mean 39 models or 39 concurrent workers. The scheduler should admit only a small bounded number of actual processes and model calls.

| Profile | Intended workload | Local execution |
|---|---|---|
| L0 — Control Plane | Identity, policy, DB, ledger, scheduler, Mission Control, docs | Local deterministic code; no LLM |
| L1 — Light Intelligence | Extraction, tagging, classification, summaries | One small quantized model at a time if benchmark passes; CPU allowed |
| L2 — Engineering / Research | Code reasoning, deeper synthesis, research analysis | Prefer deferred/cloud-optional provider only with explicit free/privacy/quota approval; otherwise local deterministic prep and queue |
| L3 — Heavy Compute | Large context, high-capability models, embeddings at scale, video/large training | Not a baseline workload for the current host; manual external research experiment only |
| L4 — Distributed | Multiple independent durable worker hosts | Requires separately designed private node system, not assumed available |

### 3.1 Admission policy

Before inference or worker start, the host should measure or obtain:
- available physical RAM and committed memory;
- CPU load/available capacity over a defined sampling interval;
- current disk free space and expected write growth;
- accelerator type, free VRAM and active device allocation if supported;
- current worker count and active provider requests;
- estimated model memory requirement and actual model metadata;
- token/request quota, wall-time and EUR budget;
- power/thermal status where platform APIs permit.

If a metric is unsupported or stale, it is UNKNOWN, not guessed. Do not translate CPU core count into utilization. Do not translate installed model size into inference throughput.

### 3.2 Conservative initial profile

For this device class, initial target:
- deterministic core remains available under all conditions;
- one local model request at a time, initially;
- one active model process unless measured otherwise;
- bounded background job concurrency separate from model concurrency;
- small quantized models benchmarked on actual tasks;
- model unload/idle policy to release RAM;
- pause low-priority inference under RAM/disk pressure;
- cap local model context and output size;
- maintain disk headroom and rotate non-audit diagnostic logs under retention policy.

Do not promise a 7B/8B model will be usable merely because it can be downloaded. Actual speed and usable context depend on quantization, runtime, memory, CPU bandwidth and concurrency. Ollama can show whether a model is on CPU, GPU or split across devices; use observed placement and benchmark data instead of assuming acceleration. [Ollama FAQ](https://ollama.readthedocs.io/en/faq/)

## 4. Three operating modes plus Offline Safe

### WI Local
- local DB, policy, runtime host, Mission Control and files;
- model providers disabled unless a local Ollama adapter is explicitly qualified;
- no cloud credentials needed for local-only workflows;
- local backups and export.

### WI Hybrid
- deterministic kernel, authority and primary data remain under Owner-controlled local/private storage;
- remote model or research providers are optional adapters;
- every request checks privacy class, provider terms, quota, benchmark, data retention, cost and destination;
- no silent paid fallback;
- confidential/financial/customer/Whetzy data stays local unless a separate data-processing authorization exists.

### WI Private Infrastructure
- a private durable host or server runs services/worker pools;
- laptop acts as client/admin console or local fallback;
- private network, TLS, identity, encrypted storage, backup, monitoring and recovery are required;
- cloud provider and node identity are explicit; no public Mission Control exposure.

### WI Offline Safe
When Internet disappears:
1. Mark remote provider and connector states OFFLINE/STALE.
2. Keep local UI, policy, DB, local files and local-only workloads available.
3. Stop dispatching tasks whose next step requires an external dependency.
4. Persist outbound intent with correlation and idempotency key.
5. Never infer that an external operation failed merely because its response timed out.
6. Move uncertain side effects to OUTCOME_UNKNOWN / BLOCKED_RECONCILIATION.
7. On reconnect, refresh auth, policy, scope, expiry, data class, destination, quota and budget.
8. Reconcile unknown external outcomes before retry.
9. Replay only still-authorized, safe, idempotent operations.
10. Preserve conflict records; don't resolve authority/finance conflicts by last-write-wins.

External research, GitHub operations, Railway management, remote models and public web data require Internet and are not available in a fully offline session.

## 5. Network and access policy

Mission Control remains loopback-only by default. A host running on Windows is not protected merely because it is local: other local processes, browser origins and LAN paths remain security considerations.

- Bind to 127.0.0.1 / localhost unless a separately approved topology exists.
- Require authenticated Owner sessions for sensitive reads and writes.
- Apply same-origin/CSRF checks in addition to authentication; Origin is not authentication.
- Restrict CORS, host headers, trusted origins and webhooks.
- Deny arbitrary outbound destinations from agents.
- Use fixed-host provider adapters, TLS, redirect refusal, timeouts and response size bounds.
- Never mount a shared writable Whetzy or personal-finance directory into untrusted workers.
- Remote use must employ a reviewed private VPN or hardened private reverse proxy with TLS, strong authentication, rate limiting, secure headers, audit and a threat model.
- Do not loosen loopback protection to make a demo accessible.

Zero Trust means a device's location or local ownership does not confer implicit trust; authenticate and authorize each user, service and resource request. [NIST SP 800-207: Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)

## 6. Secrets and encryption

- Credentials are injected by an Owner-controlled host secret store or supported OS credential facility.
- Never commit secrets, paste them into prompts or log them.
- Store only secret references and non-secret status in configuration.
- Runtime signing secret, session secret, artifact encryption key and provider API keys are separate purposes and rotate independently.
- Production ArtifactVault, ContextRegistry and mailbox encryption require a suitable real cryptographic provider; test cipher fixtures are not production ciphers.
- Backup encryption keys must be recoverable under a documented Owner-controlled procedure.
- A missing encryption provider fails closed; no plaintext fallback.

## 7. Local installation lifecycle — target behavior

The local installer is a future deliverable. It must not be described as already implemented until tested.

Target first-run process:
1. Inspect Windows version, architecture, Python/Node versions, available RAM, disk, ports, network profile and available service capabilities.
2. Produce a read-only preflight report before changes.
3. Verify repository SHA and dependency lockfiles.
4. Create only explicitly named WI data/config/log/backup directories with restrictive ACLs.
5. Validate environment variables without printing their values.
6. Initialize/migrate DBs under backup and transaction safeguards.
7. Verify encryption provider and backup key path.
8. Bind Mission Control to loopback.
9. Run health and schema checks.
10. Launch only the local core; workers and model services remain disabled by default.
11. Provide a reversible uninstall that does not erase durable data unless a separate explicit data-erasure operation is approved.

No installation should download models or spin up Docker/WSL2 automatically without a resource report and Owner approval.

## 8. Backup, migration and portability

- Use SQLite online backup API or an explicitly supported consistent backup mechanism; do not copy an active WAL database as an ordinary file without understanding WAL state.
- Every backup has database identity, schema version, timestamp, file hashes, encryption metadata, event-ledger verification and restore-test result.
- Keep at least one backup physically separate from the machine where the primary database resides when possible; this can be an Owner-managed external disk, not a paid cloud requirement.
- Test restore into an isolated copy before overwriting or promoting.
- Export identity, profile, configuration, approved memory and artifacts with their provenance and ACLs.
- Never export raw secrets, signing keys or wallet credentials.
- Migration must be additive, versioned, idempotent where possible, transactionally safe, and have a documented rollback/forward-recovery route.
- Data portability must include manifests, schemas, hashes, retention metadata and source references, not just database files.

## 9. Free compute and remote GPU

Shared GPU notebook/Space services are experimental. Current official documentation checked on 2026-11-29 supports this classification:

| Candidate | What it offers | Why it is not a WI production worker |
|---|---|---|
| Hugging Face ZeroGPU | Shared, on-demand GPU inside eligible Spaces. The published quota table lists 5 GPU minutes/day for Free accounts; existing ZeroGPU Spaces are publicly usable without payment. A WI-owned MCP wrapper would need to call a compatible Space/application; it would not expose arbitrary SSH/root compute. | Tiny daily quota, shared queue, Space/application constraints, and no persistent host guarantee. Use for brief synthetic/public inference or benchmarks only. |
| Kaggle Notebooks | Free notebook sessions with optional GPU/TPU accelerators; official docs list a P100 option and warn that free GPU availability is limited and can queue. Sessions are notebook jobs, not a durable WI node. | Interactive/batch notebook lifecycle, limited availability, session/runtime limits and no production SLA. Use for manually launched evaluation batches with synthetic/public data. |
| Google Colab Free | Free GPU/TPU may be available, but resource limits, hardware type, VM lifetime and availability fluctuate; Colab says resources are not guaranteed and free sessions may run up to 12 hours depending on availability/usage. | Session is ephemeral and availability variable; not an always-on API endpoint or durable worker. Use as an occasional manual experiment only. |
| GPU.ai MCP | MCP tools can inspect and manage a GPU.ai account and provision compute. The surfaced documentation describes paid GPU provisioning / price confirmation, not a free allocation. | MCP protocol is not a GPU grant; provisioning can incur charges. Do not enable money/provisioning tools under a EUR 0 mandate. |
| gpyou MCP | Read-only GPU inventory and live hourly pricing, no account/key required according to its page. | Discovery/pricing only; it does not provision free compute. It may help compare options but is not a WI compute backend. |
| Higgsfield MCP / Supercomputer | MCP supports creative image/video/audio tools. Higgsfield's official help centre states that every MCP/CLI generation deducts account credits; free/unlimited generations apply only on the website. API usage is separately pay-per-generation. | Not GPU compute and not free through MCP. Do not connect under the current EUR 0 mandate. |

Sources: [Hugging Face ZeroGPU quotas and hosting](https://huggingface.co/docs/hub/main/spaces-zerogpu), [Kaggle Notebooks](https://www.kaggle.com/docs/notebooks), [Google Colab resource limits](https://research.google.com/colaboratory/faq.html), [GPU.ai MCP](https://install.gpu.ai/docs/mcp), [gpyou MCP](https://gpyou.ai/mcp), [Higgsfield MCP credit rules](https://higgsfield.ai/creator-hub/help-center/integrations/what-is-higgsfield-mcp), [Higgsfield API billing](https://higgsfield.ai/creator-hub/help-center/integrations/what-is-the-higgsfield-api).

**Decision:** keep all remote GPU services disconnected by default. If a later FGT-approved experiment is justified, use a small opt-in adapter on the existing Provider/HAL registry with:
- explicit human launch and per-run quota preflight;
- public/synthetic data only, no Whetzy, customer, financial, wallet or confidential WI data;
- ephemeral payloads, strict wall-time/output limits and no filesystem/network tunnel into the private host;
- exact model/Space/notebook revision and benchmark manifest;
- no remote credentials beyond a scoped token, never copied into logs or model context;
- no automatic retries after an ambiguous remote execution result;
- no automatic provider fallback, paid conversion, billing or resource provisioning;
- a durable local record of quota, run ID, source hash, output hash and estimated/measured units.

A generic "GPU MCP" is not a compute provider by itself. MCP is an interoperability protocol; hardware, quota, price and legal/data terms belong to the separately verified provider. Free shared environments remain experimental even if exposed through MCP.
Rules:
- No GPU service is considered connected until an actual owner-controlled account, endpoint, terms, quota and test request are verified.
- No credit card, billing switch or paid fallback.
- Use only public or synthetic test data; never send Whetzy, customer, wallet, personal financial or confidential WI data.
- Keep data minimal, ephemeral and within allowed license/retention.
- MCP is a protocol for exposing tools/resources; it does not itself provide GPU hardware, free quotas or a secure runtime. The GPU provider must separately supply compute.
- Never build production availability assumptions on Kaggle/Colab/ZeroGPU free pools.
- No VM, GPU, container or private host provisioning without the required account/Owner-controlled setup.

## 10. Monitoring and offline diagnostics

The local status surface must distinguish:
- READY / DEGRADED / OFFLINE / PREPARED_NOT_STARTED / BLOCKED / UNKNOWN;
- current host capability snapshot and age;
- local database/ledger availability;
- worker processes actually running;
- last durable heartbeat and freshness;
- local model installed/loaded/active, with actual device placement if observed;
- remote model/provider status and last verified time;
- pending external intents and outcome-unknown records;
- disk headroom, RAM pressure and resource reservations;
- backup age and last restore test;
- update version and integrity status.

Logs are structured, redacted and bounded. Audit evidence is retained under governed retention policy and must not be rotated away as ordinary debug logs.

OpenTelemetry is a useful instrumentation format for traces, metrics and logs, but it does not itself provide storage, dashboards or alert delivery; any collector/backend adds resource and data-export considerations. [OpenTelemetry documentation](https://opentelemetry.io/docs/what-is-opentelemetry/) and [OpenTelemetry signals](https://opentelemetry.io/docs/concepts/signals/)

## 11. Known host limits and deferred capabilities

At the target 16 GB laptop profile:
- no assumption of dedicated GPU or VRAM;
- no reliable always-on distributed cluster;
- no large-model training;
- no high-concurrency multi-agent inference;
- no 24/7 service guarantee while the laptop sleeps, reboots or loses network;
- no public service endpoint by default;
- no automatic model download or cloud provisioning.

The local machine can be the institution's first node. It should not be mistaken for a production server or a 24/7 cluster.

## 12. Acceptance for Local Core and Offline Safe

Local Core passes only when, on an exact recorded SHA and supported Windows environment:
- fresh install and upgrade are reproducible;
- local UI is loopback-only and authenticated;
- no external provider is needed for system administration;
- DB migration, ledger integrity, backup and restore are verified;
- missing secrets/encryption fail closed;
- workers stay dormant until explicitly enabled;
- resource pressure causes bounded degradation, not host exhaustion;
- logs do not reveal secrets or sensitive file paths;
- uninstall preserves durable data unless explicitly authorized.

Offline Safe passes only when:
- disconnecting the network does not corrupt local mission state;
- external-dependent tasks are held with explicit state;
- uncertain side effects are not blindly retried;
- reconnect does not duplicate external operations;
- expired sessions and approvals are rechecked before replay;
- conflict records remain auditable.

This runbook describes target acceptance, not a completed installation.
