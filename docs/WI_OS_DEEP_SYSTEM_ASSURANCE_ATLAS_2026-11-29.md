# WI OS — Deep System Assurance Atlas (120 Additional Acceptance Probes)

**Date:** 2026-11-29  
**Parent constitution:** WI OS Master Architecture & Engineering Constitution 1.0  
**Programme:** WI-OS-00–WI-OS-12  
**Purpose:** expose operating-system and institutional failure modes that are easy to miss when focusing only on agents, models and departments.  
**Status:** assurance catalogue / requirements discovery. Every probe begins **UNVERIFIED** until an exact-SHA test or operational artifact proves it.  
**Important:** this is not a second acceptance registry and does not create 120 independent projects. The canonical acceptance registry remains authoritative. Each probe must be linked to an existing control, or to a proposed control awaiting approval.

## 1. How to use this atlas

- A probe is a falsifiable question with an observable acceptance result, not a feature name.
- **P0** means required for WI Local Core or any profile that exposes that boundary.
- **P1** means required before multi-agent production, private remote access or multi-business use.
- **P2** means advanced platform capability that should be justified by real usage.
- The same probe may be satisfied by an existing service. Do not duplicate it.
- If the capability is outside a declared operating profile, record EXCLUDED / DEFERRED with the reason; never imply that it passed.
- Link passing probes to exact commits, commands, test logs, build artifacts, backup restore IDs or operational evidence.
- Keep estimates, reservations and measured values separate.

## 2. System bootstrap, boot and configuration integrity

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| BOOT-001 | P0 | A fresh install can detect the host, dependency versions, available ports, free disk and resource pressure without changing the machine. | WI-OS-00/02 |
| BOOT-002 | P0 | First boot creates only approved WI data/config/log/backup paths with restrictive ACLs. | WI-OS-01/04 |
| BOOT-003 | P0 | Database/schema migration is versioned, backed up, transactional where supported and safe to resume after interruption. | WI-OS-02/10 |
| BOOT-004 | P0 | Services start in dependency order and report readiness only after DB, policy, key-provider and schema checks succeed. | WI-OS-01/09 |
| BOOT-005 | P0 | A failed startup enters a safe/read-only recovery mode without starting workers or repeating external operations. | WI-OS-01/09 |
| BOOT-006 | P1 | Configuration has schemas, environment overlays, provenance, immutable version IDs and rollback. | WI-OS-01/10 |
| BOOT-007 | P1 | Runtime detects configuration drift from the last approved digest. | WI-OS-01/09 |
| BOOT-008 | P1 | Feature flags have owner, reason, expiry, scope, safe default and audit trail. | WI-OS-01/10 |
| BOOT-009 | P1 | A maintenance mode can stop new work, drain/hold active work and permit repair without corrupting task state. | WI-OS-01/09 |
| BOOT-010 | P2 | Upgrade channels (stable/beta/experimental) have distinct trust, cohort and rollback policies. | WI-OS-10 |

## 3. Identity, sessions and constitutional authority

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| ID-001 | P0 | Human, agent, service, app, provider and node identities use distinct typed IDs and cannot be confused. | WI-OS-01 |
| ID-002 | P0 | Founder authority has an emergency path that works when JARVIS, models, Scheduler or Runtime are unavailable. | WI-OS-01/04 |
| ID-003 | P0 | Privileged sessions expire, can be revoked and are checked at the action boundary. | WI-OS-01/04 |
| ID-004 | P0 | Owner recovery does not require the ordinary worker runtime or an external model. | WI-OS-01 |
| ID-005 | P0 | Agent profile, rank, merit, personality, certification and department membership do not grant runtime permissions. | WI-OS-01/06 |
| ID-006 | P1 | Session issuance, rotation, logout and revocation are resistant to replay and fixation. | WI-OS-01/04 |
| ID-007 | P1 | Multi-user sessions and local profiles do not share authority or private context. | WI-OS-01/04 |
| ID-008 | P1 | Delegation has an explicit scope, ceiling, expiry and revocation chain; no agent can delegate more than it holds. | WI-OS-01 |
| ID-009 | P1 | Emergency break-glass action is strongly authenticated, reason-coded, time-bounded and fully audited. | WI-OS-01/09 |
| ID-010 | P2 | Passkey/MFA and hardware-backed key options are evaluated for Founder and remote-administrator sessions. | WI-OS-01/04 |

## 4. Process, worker and service lifecycle

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| PROC-001 | P0 | Agent identity, runtime principal, host process, worker, session, mission, task and attempt are represented as separate entities. | WI-OS-01/02 |
| PROC-002 | P0 | Every worker process has a parent supervisor, bounded lifetime and observable exit state. | WI-OS-01/09 |
| PROC-003 | P0 | No worker inherits Founder/admin secrets or unrestricted desktop credentials. | WI-OS-04 |
| PROC-004 | P0 | Process/resource ceilings are enforced before launch, not merely reported afterward. | WI-OS-02/04 |
| PROC-005 | P0 | Shutdown stops admission, drains within a deadline and records uncertain in-flight effects. | WI-OS-01/09 |
| PROC-006 | P1 | Process tree cleanup catches child processes and orphaned descendants. | WI-OS-01/04 |
| PROC-007 | P1 | Restart policy is bounded by backoff, max attempts and circuit-breaker state. | WI-OS-01/09 |
| PROC-008 | P1 | A stopped/restarted worker cannot reuse an old lease or stale authority. | WI-OS-01/02 |
| PROC-009 | P1 | Host-specific process adapters expose capability/health without claiming unavailable controls. | WI-OS-03 |
| PROC-010 | P2 | CPU, memory, process and time accounting can be attributed to an exact worker/task attempt. | WI-OS-02/09 |

### Windows host-specific design note

For the currently reported Windows 11 Home host, Windows Sandbox is not an available baseline feature (Microsoft's support matrix lists Pro/Enterprise/Education editions). Native Windows Job Objects are a useful candidate for grouping worker process trees and enforcing CPU, memory, time and kill-on-close limits. Job Objects are **not** a complete security sandbox; filesystem, network and token isolation need separate controls. AppContainer is a later option requiring a tested launcher/packaging path.

References: [Windows Sandbox edition support](https://learn.microsoft.com/en-us/windows/security/threat-protection/windows-sandbox/windows-sandbox-overview), [Windows Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects), [Job Object limits](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information), [AppContainer isolation](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation).

## 5. Scheduling, workflow and durable execution

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| TASK-001 | P0 | A task has stable ID, immutable mission/plan reference, acceptance criteria, data class, risk, budget and correlation ID. | WI-OS-02 |
| TASK-002 | P0 | Lease expiry and fencing prevent two workers from committing the same attempt concurrently. | WI-OS-02/03 |
| TASK-003 | P0 | Retries are bounded and error codes distinguish safe retry from uncertain side effects. | WI-OS-02/09 |
| TASK-004 | P0 | Queue recovery after process restart preserves task state and does not duplicate dispatch. | WI-OS-02/09 |
| TASK-005 | P0 | A DAG is validated for cycles, depth, fan-out and maximum runnable tasks before dispatch. | WI-OS-02 |
| TASK-006 | P1 | Priority scheduling includes fairness, starvation prevention and department quotas. | WI-OS-02/06 |
| TASK-007 | P1 | Cancellation propagates to child steps while preserving external outcome uncertainty. | WI-OS-02/09 |
| TASK-008 | P1 | Dead-letter and blocked-reconciliation states have an Owner-visible reason and recovery action. | WI-OS-02/09 |
| TASK-009 | P1 | A task cannot increase its own priority, budget, scope or tool grants through generated content. | WI-OS-01/02 |
| TASK-010 | P2 | Scheduler can simulate large synthetic workloads and report queue age, throughput and p95 latency. | WI-OS-02/12 |

## 6. Resource and model governance

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| RES-001 | P0 | Every run receives a hard wall-time, token, model-call, retry, CPU/RAM and storage budget. | WI-OS-02 |
| RES-002 | P0 | EUR budget defaults to zero; paid fallback and overage are denied without explicit approval. | WI-OS-01/02 |
| RES-003 | P0 | Reserved, estimated, measured and invoiced usage are distinct fields and never silently substituted. | WI-OS-02 |
| RES-004 | P0 | A model's privacy/data-class capability is checked before context is sent. | WI-OS-04/05 |
| RES-005 | P1 | Model selection uses task capability, measured quality, calibration, latency, reliability, terms and cost-per-accepted-result. | WI-OS-05 |
| RES-006 | P1 | Provider quotas, concurrency and rate limits are enforced across departments, not only per agent. | WI-OS-02/05 |
| RES-007 | P1 | Model cache keys include model/version, prompt/template, data class, task scope and relevant policy digest. | WI-OS-05 |
| RES-008 | P1 | Local inference is paused/unloaded under memory pressure and never starves the deterministic core. | WI-OS-02/05 |
| RES-009 | P1 | Tokenizer estimates are labeled estimates and reconciled with provider usage when returned. | WI-OS-02/05 |
| RES-010 | P2 | Benchmark suite measures quality, speed, context failure, safety and cost across candidate model/provider versions. | WI-OS-05/12 |

## 7. Storage, filesystem, memory and context

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| DATA-001 | P0 | Each SQLite database has one declared owner, schema version, writer set and backup/restore procedure. | WI-OS-02 |
| DATA-002 | P0 | Multi-process access and WAL/locking behavior are tested under concurrent readers/writers. | WI-OS-02/12 |
| DATA-003 | P0 | Sensitive artifacts are encrypted with an approved production crypto provider; missing keys fail closed. | WI-OS-04 |
| DATA-004 | P0 | Context and memory retrieval enforce ACL, compartment, classification, retention and freshness at read time. | WI-OS-05 |
| DATA-005 | P0 | Artifact manifests bind content hash, creator, source references, task attempt, model/runtime and acceptance state. | WI-OS-02/05 |
| DATA-006 | P1 | Memory tiers have explicit retention, deletion, correction, export and legal-hold policy. | WI-OS-05 |
| DATA-007 | P1 | Embeddings, chunkers and index versions are recorded; re-indexing can be reproduced and rolled back. | WI-OS-05 |
| DATA-008 | P1 | Semantic/episodic memory poisoning and stale summaries are detected or marked as unverified. | WI-OS-05 |
| DATA-009 | P1 | Backup restore reproduces both database contents and event/artifact referential integrity. | WI-OS-09 |
| DATA-010 | P2 | Portable export/import preserves IDs, provenance, ACLs, schema versions and retention metadata. | WI-OS-02/10 |

## 8. Network, provider, connector and MCP boundaries

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| NET-001 | P0 | Local Mission Control binds only to loopback by default. | WI-OS-03/04 |
| NET-002 | P0 | Outbound requests use allowlisted destinations, TLS, timeouts, response-size limits and redirect/SSRF controls. | WI-OS-03/04 |
| NET-003 | P0 | Connector tokens use minimum scopes, secure storage, expiry and revocation. | WI-OS-01/04 |
| NET-004 | P0 | Model/provider invocation records request identity, provider/model version and usage without logging secrets or prompts. | WI-OS-03/05 |
| NET-005 | P0 | Ambiguous external outcomes are reconciled before retry; no exactly-once claim without provider receipts/idempotency. | WI-OS-02/09 |
| NET-006 | P1 | Webhooks validate signatures, timestamps, replay windows and idempotency keys. | WI-OS-03/04 |
| NET-007 | P1 | MCP tool manifests declare schemas, destination, scopes, data classes, resource cost and side-effect risk. | WI-OS-03/04 |
| NET-008 | P1 | A tool result is untrusted data and cannot modify system policy or permission grants. | WI-OS-04/05 |
| NET-009 | P1 | A provider disconnect revokes credentials and holds affected queued tasks without corrupting local state. | WI-OS-03/09 |
| NET-010 | P2 | Remote nodes use authenticated enrollment, certificate rotation, workload identity and fencing. | WI-OS-03 |

## 9. Security, privacy and software supply chain

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| SEC-001 | P0 | All API/command routes have an explicit authentication and authorization matrix. | WI-OS-01/04 |
| SEC-002 | P0 | Every sensitive action has default-deny policy, purpose, scope, resource and audit event. | WI-OS-01/04 |
| SEC-003 | P0 | Logs, prompts, metrics and crash reports redact credentials, secrets and prohibited personal data. | WI-OS-04/09 |
| SEC-004 | P0 | Cross-business and Whetzy data reads/writes are tested for isolation and denied by default. | WI-OS-04 |
| SEC-005 | P0 | Prompt injection cannot alter tool allowlist, priority, authority, budget or business compartment. | WI-OS-04/05 |
| SEC-006 | P1 | Threat models cover local attacker, malicious document, compromised plugin, provider breach and malicious agent. | WI-OS-04 |
| SEC-007 | P1 | Dependency lockfiles, license metadata, SBOM, source provenance and vulnerability scans are preserved per release. | WI-OS-08/11 |
| SEC-008 | P1 | Production artifacts/builds have reproducible provenance and signing/verification policy. | WI-OS-10 |
| SEC-009 | P1 | Key generation, storage, backup, rotation, revocation and recovery have separate procedures. | WI-OS-04/09 |
| SEC-010 | P1 | Incident response covers containment, evidence preservation, credential rotation and owner notification. | WI-OS-09 |
| SEC-011 | P2 | Independent red-team tests cover privilege escalation, tenant crossover, SSRF, sandbox escape and memory poisoning. | WI-OS-04/12 |
| SEC-012 | P2 | Security posture has recurring review cadence, vulnerability triage SLA and exception expiry. | WI-OS-04/09 |

## 10. Application runtime, package ecosystem, SDK and compatibility

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| APP-001 | P1 | Every WI application has a versioned manifest, owner, API compatibility, dependencies and requested scopes. | WI-OS-08 |
| APP-002 | P1 | Install does not grant application permissions; each capability requires separate approval. | WI-OS-08/04 |
| APP-003 | P1 | Package source, license, digest and publisher signature are verified before installation. | WI-OS-08/10 |
| APP-004 | P1 | Upgrade supports preflight, staged activation, migration validation and rollback. | WI-OS-10 |
| APP-005 | P1 | Uninstall removes executable artifacts but preserves user/business data unless a separate deletion is approved. | WI-OS-08/10 |
| APP-006 | P1 | API contracts have semantic versions, deprecation windows and compatibility tests. | WI-OS-08 |
| APP-007 | P2 | SDK includes typed clients, authentication helpers, test fixtures and conformance tests. | WI-OS-08 |
| APP-008 | P2 | Extension/plugin execution is isolated, resource-bounded and revocable. | WI-OS-04/08 |

## 11. Desktop, Mission Control, search and accessibility

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| UX-001 | P0 | All critical controls work without the 3D Headquarters view. | WI-OS-07 |
| UX-002 | P0 | UI statuses are derived from persisted state/telemetry and distinguish unknown, stale, queued and running. | WI-OS-07/09 |
| UX-003 | P0 | Founder approval clearly states exact action, target, impact, budget, digest and reversibility. | WI-OS-01/07 |
| UX-004 | P1 | Universal Search enforces ACL and compartment in both index retrieval and result rendering. | WI-OS-07 |
| UX-005 | P1 | Notifications are severity-aware, deduplicated and do not silently approve actions. | WI-OS-07 |
| UX-006 | P1 | Keyboard navigation, focus order, semantic labels, contrast and screen-reader paths are tested. | WI-OS-07 |
| UX-007 | P1 | Localization handles language, timezone, dates, number formats and currency without changing numeric meaning. | WI-OS-07 |
| UX-008 | P2 | Workspace/window layout is recoverable, responsive and customizable without hiding security state. | WI-OS-07 |

## 12. Observability, incident response and operational intelligence

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| OBS-001 | P0 | Every mission/task/attempt/provider/tool/artifact event carries stable correlation IDs. | WI-OS-09 |
| OBS-002 | P0 | Operational logs are separate from audit events and have bounded retention/redaction policies. | WI-OS-09 |
| OBS-003 | P0 | Health checks distinguish READY, DEGRADED, OFFLINE, PREPARED_NOT_STARTED, BLOCKED and UNKNOWN. | WI-OS-09 |
| OBS-004 | P1 | Metrics expose queue age, task success, retries, cost-per-accepted-result and provider error rates. | WI-OS-09 |
| OBS-005 | P1 | Traces correlate local execution and optional remote provider/tool requests without leaking context. | WI-OS-09 |
| OBS-006 | P1 | Incident records have severity, owner, timeline, containment, recovery and postmortem actions. | WI-OS-09 |
| OBS-007 | P2 | Reliability/diagnostic view detects resource leaks, crash loops, deadlocks and performance regressions. | WI-OS-09 |
| OBS-008 | P2 | SLOs are calculated from defined populations/windows with sample count and error budget. | WI-OS-09/12 |

## 13. Resilience, time, backup and updates

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| REL-001 | P0 | Deadlines and leases use monotonic clocks; wall-clock timestamps record UTC and source. | WI-OS-02/09 |
| REL-002 | P0 | Clock skew/drift is detected before accepting signed approvals or comparing expiry windows. | WI-OS-01/09 |
| REL-003 | P0 | A consistent backup can be restored into an isolated copy and verified before promotion. | WI-OS-09 |
| REL-004 | P0 | Recovery objectives (RPO/RTO) are declared per data class and operational profile. | WI-OS-09 |
| REL-005 | P1 | Offline outbox/reconnect replay revalidates session, approval, ACL, policy, quota and expiry. | WI-OS-02/09 |
| REL-006 | P1 | Conflicting authority/financial events never resolve via last-write-wins. | WI-OS-01/09 |
| REL-007 | P1 | Update metadata prevents rollback to revoked/insecure builds and records the exact source digest. | WI-OS-10 |
| REL-008 | P1 | A schema migration failure can be recovered forward or rolled back without destroying accepted data. | WI-OS-10 |
| REL-009 | P2 | Private-node failover is tested for split-brain, stale leases and duplicate side effects. | WI-OS-03/09 |
| REL-010 | P2 | Restore and failover exercises run on a defined cadence and produce retained evidence. | WI-OS-09/12 |

## 14. Agent institution, knowledge and business outcomes

| ID | Priority | Acceptance probe | Programme |
|---|---|---|---|
| INST-001 | P0 | Agent competence is tied to current evidence, runtime generation, assessor independence and sample size. | WI-OS-05/06 |
| INST-002 | P0 | Assignment, execution, context, review and accepted result share one traceable mission/task lineage. | WI-OS-05/06 |
| INST-003 | P1 | Reviewer reservation, workload, expiry and reassignment are auditable; conflict status is NOT_ASSESSED until authoritative data exists. | WI-OS-05/06 |
| INST-004 | P1 | JARVIS cannot dispatch until the exact materialized MissionPlan digest is ratified by FGT. | WI-OS-06 |
| INST-005 | P1 | Knowledge ingestion records source rights, provenance, date, transformations and retention. | WI-OS-05 |
| INST-006 | P1 | Opportunity cases include demand evidence, competition, pricing, unit economics and downside assumptions. | WI-OS-06 |
| INST-007 | P1 | Revenue, customer, buyer and conversion claims cannot be model-invented; they require evidence. | WI-OS-06 |
| INST-008 | P1 | Financial/custody/trading/outreach and contractual actions require action-specific Owner authorization. | WI-OS-01/06 |

## 15. The often-missed time and state integrity layer

Time is a security and distributed-systems dependency, not just a timestamp display:
- use monotonic time for elapsed durations, timeout and lease expiration;
- store UTC wall-clock time for audit, including clock source and confidence when possible;
- compare signed approval expiry only after clock-health checks;
- never use a wall clock alone for event ordering;
- use stable sequence numbers/ledger position plus event IDs for ordering;
- detect backward jumps, large drift and time-source changes;
- record when a node's clock is unsynchronized and disable high-risk actions that depend on freshness.

Likewise, distinguish desired state, observed state, persisted state and reported UI state. A service being configured as enabled does not prove a process is active. A worker heartbeat is not accepted work. A completed LLM response is not a committed artifact. A task in a queue is not an execution.

## 16. Priority closure order

### P0 — Local Core must prove
- system bootstrap/readiness and recovery mode;
- Founder/session authority and default deny;
- local process limits and safe shutdown;
- durable scheduling, idempotency and uncertain provider outcomes;
- local persistence, encryption-key fail-closed behavior and verified backup;
- resource ceilings and EUR 0 no-paid-fallback rule;
- loopback-only UI and network egress controls;
- provenance-bound context/artifacts;
- no fake runtime status;
- time/lease integrity.

### P1 — Required before a real institutional pilot
- named reviewer lifecycle and conflict source;
- JARVIS end-to-end approval-bound dispatch;
- multi-business compartments and data export/retention;
- app manifests and controlled package updates;
- search, accessibility and operator workflows;
- incident response and operational metrics;
- data rights and source quality.

### P2 — Advanced maturity after measured need
- remote private nodes and HA;
- VM/container/AppContainer integration;
- signed auto-update channel;
- advanced developer SDK and application marketplace;
- predictive resource planning;
- multi-region replication and chaos programme.

## 17. Evidence model

Each probe must reference:
- WI OS plane and programme;
- canonical acceptance-registry ID;
- exact source SHA;
- command/test case;
- environment and resource profile;
- result (PASS / FAIL / BLOCKED / UNKNOWN / EXCLUDED);
- log/artifact checksum;
- reviewer;
- date and expiration/retest trigger.

This atlas adds requirements, not completion credit. All 120 probes start as UNVERIFIED until existing evidence is mapped or new tests prove them.
