# AXIOM-156 — Writer and transaction attribution, batch 3

Date: 2026-12-14  
Repository: Neopram/whetzy-intelligence  
Branch: execution/wi-code-config-closure-2026-12-04  
Reviewed source HEAD: 871cc37ca95c7b1af6d2dddf22ad1aad308e8f23  
Scanner evidence: workflow 49333256187, artifact 16778336903; source modules are unchanged from the scanner snapshot.

## 1. Scope and candidate totals

Eight source modules were reviewed. TaskScheduler was cross-referenced to batch 1.

| Candidate family | Candidates | Manual disposition |
|---|---:|---|
| SQLite connection callsites | 30 | Includes helper/factory callsites, not runtime connection count |
| SQL domain-write tokens | 38 | Reviewed against service transactions and local event streams |
| Schema/DDL | 22 | Tables, indexes and immutable triggers |
| Transaction boundaries | 32 | Domain writes, poller state and read contexts |
| Filesystem mutation tokens | 41 | 16 real operations; 25 string/time normalization false positives |
| Temporary artifact candidates | 3 | DPAPI temp files (2), PDF temp file (1) |
| SQLite ATTACH/DETACH | 1 | AQIL attaches canonical WI-OPS authority DB |
| Thread construction/start | 1 / 1 | SchedulePoller daemon thread |
| PowerShell process/task candidates | 3 | Backup invocation and scheduled-task action/registration |

The scanner parsed 174 Python files and scanned nine PowerShell files with zero parse errors. Counts are static candidates, not unique logical operations or evidence that a task/process is installed or running.

## 2. ContextRegistry — WI-OPS and EventLedger

ContextRegistry requires its database to resolve to EventLedger's canonical database. Its eight SQL mutation sites pair with EventLedger on the same active transaction: explicit legacy-expiry migration, compartment policy, encrypted context publication, legal-hold placement/release, retention disablement and Owner disablement.

Context retrieval and Owner export also append access evidence in their read/audit transactions. Content is encrypted and stored as a base64 ciphertext field in SQLite; this module does not publish separate content files. The only real filesystem mutation in this module is creation of the database parent directory.

Retention disables eligible expired records but does not delete content. Active legal holds are excluded.

## 3. ScheduleRegistry, SchedulePoller and TaskScheduler

ScheduleRegistry binds to the same canonical WI-OPS database as EventLedger. Schedule policy changes, daily registration, occurrence materialization and occurrence dispatch status are evented on their caller transaction.

SchedulePoller creates its initial NEVER_POLLED state during construction without EventLedger. Its normal completed/failed poll-state updates pair with EventLedger. A throttled_count metric update is a standalone operational counter write without an EventLedger event; it is not a schedule business transition.

SchedulePoller is a single-use daemon thread. RuntimeOperationsSupervisor starts it only after lifecycle READY and managed-service registration; stop/wait paths exist. Static source does not prove it is currently active.

### Multi-phase dispatch

1. Owner session verification in a ScheduleRegistry transaction.
2. A separate Owner-session revalidation transaction.
3. TaskScheduler.enqueue commits task_queue plus task.queued in one transaction.
4. A separate ScheduleRegistry transaction marks the occurrence DISPATCHED and appends its event.

The task ID is deterministic from occurrence ID. If the process crashes after enqueue but before occurrence status commit, a retry looks up the deterministic task and verifies its immutable mission/agent/skill/payload binding before reuse. This is a useful idempotency/recovery control, but it is not one ACID transaction spanning both tables/services.

### W01-F065 — MEDIUM — Potential Owner-session revocation TOCTOU window

The authenticated dispatch wrapper verifies the Owner session, then dispatch_occurrence revalidates it in a separate auth_db transaction. That transaction closes before TaskScheduler.enqueue starts. enqueue accepts actor_id/actor_version but no Owner session and does not revalidate Owner authority inside the task_queue mutation transaction.

A concurrent Owner-session revocation after the second verification but before enqueue commits could therefore leave a task queued based on a no-longer-live session. This is a potential race derived from source ordering, not a runtime-confirmed exploit. It requires Owner-authorized design review. The preferred invariant is to validate the live Owner session in the same transaction that commits the task queue mutation, or define a narrowly scoped authorization lease.

## 4. AQIL market-data catalog — separate database and attached authority

RuntimeHost places the AQIL catalog at institutional_research/aqil_market_data.sqlite3.

connect_aqil_authorized keeps AQIL as the main database and attaches the canonical WI-OPS authority database as wi_operating_auth. It verifies required Owner/Runtime authority tables and starts a transaction on the AQIL main database. The attached authority database is used for transaction-bound identity verification; catalog writes remain in AQIL.

The local aqil_market_catalog_events table is a separate append-only event stream, inserted with provider, instrument and dataset rows in the same AQIL transaction. It is not EventLedger.

The catalog remains metadata-only and fail-closed:
- provider rights status is OWNER_RECORDED_UNVERIFIED and providers are disabled;
- datasets are QUARANTINED_NOT_RESEARCH_READY;
- no data payload is stored;
- network and paid-provider access are disabled.

The attached authority and AQIL domain files must both be registered in a future capture/backup plan. No live database was opened.

## 5. Windows DPAPI credential and secret files

WindowsDPAPISecretManager and WindowsDPAPICredentialVault accept caller-supplied paths. Both create the parent directory and publish encrypted JSON using a temporary file, flush/fsync, atomic os.replace, and cleanup. CryptProtectData uses the current-user profile scope. These stores are not portable across Windows users or machines.

The Whetzy GitHub App configuration is currently enabled=false, status=NOT_CONFIGURED. Its default vault path is %LOCALAPPDATA%/WI/credentials/whetzy-github-app-vault.json.

The loader requires explicit enablement, READY_TO_CONNECT, Windows, an absolute repository-external path and a narrow read-only one-repository token request. No secret material is in the repository, and no credential vault file was read or written.

The Python vault classes do not set an explicit Windows ACL. Current-user DPAPI encryption does not replace filesystem ACL verification; the directory's effective ACL and recovery procedure must be verified on an authorized Windows host before enabling this integration.

## 6. PDF ingestion temporary artifact

DoclingPdfParser creates one wi-knowledge-*.pdf temporary file in the OS temp directory, writes the already-fetched PDF bytes, performs conversion only when HF_HUB_OFFLINE is enabled, and unlinks the temporary file in a finally block.

The parser returns Markdown and source provenance in memory; it does not define a persistent file writer in this module. Its caller and downstream persistence route remain a separate trace. No PDF was processed.

## 7. Manual backup and scheduled-task scripts

scripts/backup_wi.py opens the source database using SQLite read-only URI mode and creates a new caller-selected destination using SQLite's online backup API. It verifies integrity, foreign keys, EventLedger hash chain and the commercial projection when present. It writes a local JSON manifest using a temporary file and atomic replace. The manifest explicitly identifies itself as a local sidecar, not an independent external trust anchor.

Direct CLI defaults to .wi-data and .wi-data/backups. The Windows wrapper backup_local.ps1 defaults to %LOCALAPPDATA%/WI/data and %USERPROFILE%/Documents/WI-Backups, rejects a backup directory inside the live data root, and applies a current-user-only ACL using icacls.

register_backup_task.ps1 defines a daily 03:00 local scheduled task, running only while the current user is interactively logged on with limited privileges. This repository definition does not prove that the task is installed, enabled or running. No Windows task inventory was queried, and no backup was executed.

## 8. Deferred regressions and safety

Ten static source-contract tests were added in tests/test_writer_transaction_attribution_batch3_contract.py. All ten are AUTHORED / NOT_RUN. No application source changed. No database, backup, live artifact path, Windows credential file, PDF, host process, task, provider, worker, poller, migration or deployment was accessed or operated.

## 9. Mandatory continuation

1. Owner review W01-F065; preserve revocation semantics and make Owner-session verification atomic with TaskScheduler.enqueue or explicitly define the authorization lease.
2. Continue exact-root attribution for knowledge ingestion, artifact store, logs, configuration and operator scripts.
3. Map AQIL experiment/research/paper-portfolio projections to one export/backup/recovery boundary, retaining the separate AQIL main DB and attached WI-OPS authority.
4. Inspect Windows DPAPI vault ACLs and current-user profile recovery/backup procedure on an authorized Windows host; configuration remains disabled.
5. Reconcile installed scheduled tasks and running backup processes from Owner-attested host evidence; source scripts do not prove installation.
6. Continue writer audit for remaining HTTP services, configuration writers, external provider adapters, scripts and direct service callers.

Registry remains PARTIAL_STATIC_DISCOVERY, complete=false, quiescence_implementation_present=false, activation_allowed=false, execution_performed=false.
