# AXIOM-144 — source-derived writer inventory and global quiescence requirements

Date: 2026-12-13  
Reviewed source snapshot: da85d4e209caf6b6eee9ed4c494b50d55e6c6d0b  
PR: #66, draft and unmerged  
Status: PARTIAL STATIC DISCOVERY — NOT A COMPLETE WRITER REGISTRY

## 1. Decision

Stopping the currently known worker supervisors is not sufficient to guarantee a consistent WI estate capture.

The code exposes synchronous service methods that open their own SQLite connections, constructors that create/alter tables, background supervisors, and file operations that are separate from metadata transactions. AQIL also attaches WI-OPS for authority checks, and Founder snapshot creation spans a vault write followed by a separate Founder DB transaction.

Therefore a future global barrier needs all of:
1. a host-level exclusive maintenance lease and process fence;
2. a global mutation-ingress fence for HTTP/API, CLI and direct service callers;
3. per-store/per-root in-flight operation accounting and drain;
4. stop/drain of every background supervisor;
5. blocking RuntimeHost construction and schema initialization;
6. drain of SQLite transactions including attached database connections;
7. drain of file create/write/rename/delete operations;
8. verification that no unregistered process or writer remains;
9. hold the fence through every database and artifact capture plus verification;
10. durable release acknowledgements or an Owner-visible incident.

An in-process mutex alone is not sufficient. A single-process worker stop is not a cross-process fence.

## 2. Scope and evidence boundary

This review statically inspected the tracked source at the reviewed SHA and the RuntimeHost composition. It did not inspect a live host, processes, open connections, untracked directories, deployment topology, API traffic, or actual files. It does not prove which optional components are enabled on a deployed host.

The machine-readable discovery register is:
config/wi_data_estate_writer_registry_2026-12-13.json

It deliberately declares:
- coverage_status = PARTIAL_STATIC_DISCOVERY;
- complete = false;
- quiescence_implementation_present = false;
- activation_allowed = false;
- execution_performed = false.

Do not upgrade these flags based on the existence of this document or its tests.

## 3. Writer inventory by store

### 3.1 WI-OPS

RuntimeHost builds a large set of database-bound services over the same database argument. Confirmed composition includes EventLedger, ProfileStore, KnowledgeRegistry, MissionStore, TaskScheduler, MissionPlanDispatcher, PolicyEngine, SessionAuthority, OwnerChannel, CouncilGovernance, resource budgets, ContextRegistry, EncryptedArtifactVault metadata, AgentMailbox, ModelEvidenceArchive, asset/commercial/accounting/treasury/token registries, financial recovery, scheduler/poller state, watchdog and runtime operations state.

This list is the known composition, not every possible direct constructor or route caller. A service can open sqlite3.connect(self.database) inside a synchronous method. Such a write does not need to pass through WorkerSupervisor, SchedulePoller or another background loop.

RuntimeHost itself also contains process-session writes and its constructors initialize schemas. Host startup/construction must be blocked while a maintenance fence is held; otherwise a new process or schema initializer can mutate the estate during capture.

### 3.2 Founder-personal

RuntimeHost composes a separate Founder EventLedger, EncryptedArtifactVault metadata, FounderPortfolioSnapshotRegistry and FounderPortfolioReconciliationRegistry against founder_personal/founder_personal.sqlite3.

Founder snapshot creation has an explicit multi-phase boundary:
1. validate Owner authority in the Founder DB;
2. write an encrypted artifact through the Founder vault (its file and metadata operations);
3. open a later Founder DB write transaction and insert snapshot/event rows.

A capture between steps 2 and 3 can contain an artifact without its corresponding Founder snapshot record. The future barrier must cover the entire business operation across both the Founder database and Founder artifact root, not merely wait for SQLite transactions individually.

### 3.3 AQIL market data

RuntimeHost composes InstitutionalMarketDataCatalog, AQILExperimentRegistry, AQILResearchPipeline, AQILPaperPortfolio and AQILRiskGovernance over institutional_research/aqil_market_data.sqlite3.

AQIL's connect_aqil_authorized() opens the AQIL database as main, attaches the canonical WI-OPS database as wi_operating_auth when the paths differ, then begins a transaction. The Owner/Runtime authority is checked through the attached operational database while AQIL domain records are written to the main database.

This is a cross-file connection lifetime. A future quiescence coordinator must account for the attached WI-OPS database as well as AQIL, and drain the connection/transaction before either store is captured. Merely fencing AQIL writers or WI-OPS writers independently is inadequate.

AQIL constructors also initialize their own DDL. They must be excluded during maintenance.

## 4. File writers and cross-resource phases

### WI-OPS protected-artifacts

EncryptedArtifactVault writes ciphertext to a temporary file and uses os.replace before inserting protected-artifact metadata and an EventLedger event in a database transaction. A capture between these phases can produce an unreferenced file. Retention/disablement/recovery paths can also mutate files and metadata; their exact operation boundaries need a complete method-by-method inventory.

### Skill-candidate-artifacts

ArtifactStore creates directories and writes content-addressed artifacts through a temporary file followed by os.replace. SkillCandidateRegistry stores references in WI-OPS. The file write and registry DB operation must be covered by one in-flight operation lease.

### Founder-personal artifacts

The Founder EncryptedArtifactVault uses the separate Founder artifact root and Founder DB metadata. It has the same file/metadata split as the WI-OPS vault, plus the Founder snapshot two-phase flow above.

### Nested financial-backup-manifests

FinancialRecoveryControlPlane records the encrypted backup artifact and financial recovery DB receipt before attempting to write the adjacent JSON sidecar under protected-artifacts/financial-backup-manifests. The sidecar write uses a temporary file, chmod where supported and os.replace; an OSError is tolerated and reported as manifest_available=false.

This directory is nested under the protected-artifacts root and must be inventoried once through its parent. It is not a separate copy root. Its sidecar is not atomic with the preceding database/vault operations.

## 5. Background processes and synchronous writers

Known in-process participants from the RuntimeHost composition include:
- WorkerSupervisor / RuntimeSupervisor execution paths;
- AgentMailboxProcessingSupervisor;
- SchedulePoller;
- RuntimeOperationsSupervisor;
- RuntimeWatchdog and worker heartbeat writers;
- RuntimeHostLifecycle process-session registration and managed-service shutdown.

The operations supervisor coordinates watchdog/schedule status and can perform retention sweeps that erase mailbox payloads, expire artifacts and contexts, and record a completion event. A quiescence protocol must prevent a sweep from starting and drain one already in progress.

The more important uncovered class is synchronous request/service activity. Routes and direct callers can invoke database/file-writing methods without going through a worker supervisor. A global ingress fence must reject new mutations and wait for every accepted mutation to leave its critical section. Route coverage and middleware are not yet exhaustively inventoried.

Other local processes, CLI invocations, scheduled tasks, scripts and operator tools can open the same paths outside the RuntimeHost process. A repository-only source list cannot prove those processes absent.

## 6. Required barrier state machine

A future implementation should use a fail-closed state machine, at minimum:

- OPEN: normal writes accepted.
- FENCING: new mutating ingress rejected; existing operations counted and draining.
- DRAINING_SERVICES: all registered supervisors receive stop requests; new host construction/schema initialization blocked.
- QUIESCED: all process, store, root, transaction and file-writer participants have durable acknowledgements; in-flight count is zero.
- CAPTURING: lease remains held; only the designated capture coordinator may read/copy.
- RELEASING: all participants are resumed/re-enabled in a controlled order.
- RELEASED: all release acknowledgements recorded.
- ABORTED/INCIDENT: any timeout, missing participant, process crash, lease loss, unexpected writer, active transaction, failed acknowledgement or uncertain state. Never publish COMPLETE.

A timeout must not be interpreted as a successful drain. If the coordinator crashes, a durable host-level lease/fencing token must prevent a second coordinator from assuming QUIESCED without reconciliation. Recovery must be Owner-visible and must not silently reopen writes while the set is marked complete.

The barrier must be code-SHA-bound and topology-bound. A participant acknowledgement from a different code SHA, process incarnation, store path or lease epoch is invalid.

## 7. Deferred test plan

New file tests/test_data_estate_writer_registry_contract.py authors six static source-contract regressions:
1. discovery registry remains partial and cannot authorize quiescence;
2. exact three-store/four-logical-root inventory and nested-root semantics;
3. synchronous ingress, startup/schema initialization and external-process fences are mandatory;
4. AQIL attached WI-OPS authority is represented;
5. Founder vault-before-Founder-DB phases are represented;
6. artifact file writes, metadata and financial sidecar phases are represented.

All six are authored and NOT_RUN. They must not be discovered, collected or executed under the current Owner order.

## 8. W01 findings

- W01-F059 HIGH — worker-supervisor stop is not a global mutation fence. Synchronous route/direct service calls, RuntimeHost construction/schema initialization, other processes and CLI/scripts are not covered by a complete ingress/drain protocol.
- W01-F060 HIGH — cross-store and cross-resource operations can straddle capture boundaries: AQIL attaches WI-OPS for authority, Founder snapshots write vault then Founder DB in separate phases, encrypted artifact file writes precede metadata transactions, and financial sidecars follow DB/vault receipts.

## 9. Remaining work before a coordinator can be implemented

1. Enumerate all API routes, middleware, direct service invocation paths and process topology.
2. Complete repository-wide AST inventories for every SQLite connection/transaction, filesystem mutation, subprocess/service entrypoint and configured path.
3. Inspect RuntimeSupervisor, watchdog, every service runner and every stop/wait contract at method level.
4. Identify every database/artifact root on the actual host, including untracked and user-configured roots.
5. Specify an operation-lease API and mutation ingress fence across all in-process and cross-process entrypoints.
6. Define participant registration, process incarnation, lease epoch, heartbeat, timeout, crash recovery and Owner incident handling.
7. Only after completeness evidence and Owner approval, implement a disabled-by-default coordinator and author failure-injection tests. Do not activate it during design.

## 10. Unknown-session handoff

Continue PR #66 on execution/wi-code-config-closure-2026-12-04, base audit/axiom-wi-2026-12-01. AXIOM-144 added a partial source-derived register at config/wi_data_estate_writer_registry_2026-12-13.json and six deferred static contract tests in tests/test_data_estate_writer_registry_contract.py. Key findings: synchronous service writers bypass worker supervisors; RuntimeHost constructors can initialize schemas; SchedulePoller and RuntimeOperationsSupervisor can write and perform retention; AQIL attaches WI-OPS authority while writing AQIL; Founder snapshot creation writes an encrypted artifact before a separate Founder DB transaction; vault files are replaced before metadata/event writes; financial sidecar writes occur after DB/vault receipt. W01-F059/F060 record these gaps. Registry explicitly remains PARTIAL_STATIC_DISCOVERY, complete=false, quiescence_implementation_present=false, activation_allowed=false. Tests NOT_RUN. No runtime, DB, filesystem, process, backup, restore, migration, worker, polling or external operation was performed. Preserve all final gate values false and PR open/draft/unmerged.
