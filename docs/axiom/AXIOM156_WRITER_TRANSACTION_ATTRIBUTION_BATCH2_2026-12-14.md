# AXIOM-156 — Writer and transaction attribution, batch 2

Date: 2026-12-14  
Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed source snapshot: `0e2bd132e566c451a0288741f3deb156ca9c3354`  
Scanner evidence: workflow `49333256187`, artifact `16778336903`.

## 1. Scope and candidate reconciliation

Eight high-impact modules were reviewed: ResourceBudgetLedger, EventLedger, EncryptedArtifactVault, FinancialRecoveryControlPlane, RuntimeOperationsSupervisor, RuntimeSupervisor, RuntimeHostLifecycle and Mission Control.

| Candidate family | Candidates | Manual disposition |
|---|---:|---|
| SQLite connections | 69 | Source callers and canonical DB identities inspected |
| SQL domain-write tokens | 40 | 35 actual mutation sites; five trigger-DDL false positives |
| Schema/DDL | 42 | Linked to table, index, trigger or additive schema initialization |
| Transaction boundaries | 54 | Classified by owning service/operation phase; not all are writes |
| Filesystem mutation tokens | 43 | 28 real operations; 15 string/date normalization false positives |
| Thread/process construction | 2 | RuntimeOperations thread and Mission Control ThreadingHTTPServer |
| Thread/process/loop starts | 5 | SchedulePoller, operations thread, worker start, mailbox start and HTTP serve loop |

These are exact scanner candidates, not unique business operations, defects, active runtime instances or proof of deployment activity. The artifact parsed 174 Python files and scanned nine PowerShell files, with zero parse errors and 2,254 total candidate records. Exact source blob SHAs are in the machine-readable batch.

## 2. ResourceBudgetLedger — WI-OPS atomicity

RuntimeHost constructs ResourceBudgetLedger with the canonical WI-OPS database and EventLedger. Its constructor rejects a different database path.

All eleven SQL mutation sites are paired with EventLedger.append_in_transaction on the same active connection: limit configuration; primary/auxiliary reservations; settlement/release; alert policy configuration; provider usage calibration; and reservation reconciliation.

This provides local atomicity for the budget row and its corresponding EventLedger event. It is not a distributed transaction with a provider/tool adapter or filesystem publication. Artifact storage reserves and settles storage units through separate budget calls around its own file/metadata phases. Constructor schema initialization and parent-directory creation are startup writers, not user-facing budget events.

## 3. EventLedger — transaction and trust boundary

EventLedger resolves a file-backed canonical database and enables WAL/foreign keys. append_in_transaction requires the caller connection's main database to resolve to the ledger's canonical file and an already active caller-owned transaction. It then inserts a SHA-256 chained event. Communication idempotency is recorded in a side table in the same transaction as the canonical event.

Important trust boundary: EventLedger does **not** authenticate actor_id or actor_version. Its source assigns authentication/authorization to the calling service, on the same connection before domain mutation. A successful ledger append is evidence of an attributed record, not proof by itself that the actor was authenticated.

## 4. EncryptedArtifactVault — cross-store lifecycle

RuntimeHost binds the operational vault to `database.parent/protected-artifacts`, the canonical WI-OPS database, EventLedger, ResourceBudgetLedger and the exact Owner/runtime session authorities. It also constructs separate roots for skill-candidate artifacts and Founder-Personal artifacts; they are distinct physical stores.

### Put path

1. Reserve storage budget.
2. Encrypt content and publish ciphertext through a temporary file plus os.replace.
3. Settle storage budget.
4. Insert protected_artifacts metadata and append EventLedger in a later WI-OPS transaction.

If metadata/audit commit fails after a newly created file is published, the method attempts to unlink that ciphertext. A storage reservation already settled is not automatically reversed by that compensation path. File, budget and SQLite metadata therefore have distinct commit boundaries.

### Reads, outbox and orphan recovery

- A caller-owned read transaction appends its EventLedger record on that transaction.
- A standalone read that cannot append the audit event stores an artifact_audit_outbox row; Owner reconciliation appends EventLedger and marks it reconciled atomically.
- Orphan discovery is journaled separately from deletion. The reconciler excludes symlinks, temporary files, active/legal-hold references and recent files, then rechecks metadata and file identity before unlink.
- Retention disables expired non-held metadata and appends EventLedger first. Ciphertext deletion is a second Owner-authenticated transaction. A failure/revocation between phases leaves inaccessible ciphertext for later orphan cleanup.
- Review grant/revoke and legal-hold changes have append-only local grant events or EventLedger records.

### Backup and restore

Vault backup accepts a caller-supplied destination, requires it to be empty, copies ciphertext to temporary files, verifies hashes, atomically publishes files and manifest, and appends a manifest event. Failure cleanup removes files created by the attempt.

Restore verifies a caller-supplied source, copies ciphertext to the configured vault root, then inserts metadata and appends events. If the DB commit fails after final ciphertext publication, those encrypted files remain unreferenced and are intentionally left for Owner-only orphan reconciliation. No fixed external backup destination or live backup run was verified.

## 5. FinancialRecoveryControlPlane — multi-phase backup

The service is FGT-only and verifies that OwnerSessionAuthority, Runtime SessionAuthority and the artifact vault share canonical WI-OPS.

Encrypted backup is not one transaction:
1. Authenticate Owner and serialize the canonical SQLite database under BEGIN IMMEDIATE.
2. Call EncryptedArtifactVault.put, which has its own budget, ciphertext, metadata and EventLedger phases.
3. Revalidate Owner, then insert immutable financial_backup_records and financial_recovery_events rows in a separate transaction.
4. Write an optional financial-backup-manifests sidecar under the vault root after the receipt transaction.

The local financial_recovery_events table is a distinct immutable event stream; create_encrypted_backup does not append EventLedger for its receipt/event inserts. This is recorded as a separate audit channel, not silently labeled a defect. The authoritative crosswalk and whether dual recording is required remain an Owner governance decision.

If sidecar publication fails, the encrypted artifact and DB receipt can still exist with manifest_available=false. Restore preview deserializes into :memory: for integrity checks; live restore remains disabled.

## 6. RuntimeOperationsSupervisor and RuntimeSupervisor

RuntimeOperationsSupervisor construction initializes runtime_maintenance_state and a NEVER_RUN row without EventLedger append. A retention run performs mailbox, artifact and optional context sweeps in separate service/transaction phases. Only after these complete does it update the maintenance summary and append runtime.retention.sweep.completed in one WI-OPS transaction. Partial cross-store completion is therefore possible if a later phase fails.

Start requires a READY lifecycle and registration as a managed service. It starts SchedulePoller and a daemon operations thread. Stop and wait paths stop/join both.

RuntimeSupervisor is an explicit Owner-invoked tick, not a resident daemon. It uses lifecycle begin_tick/end_tick, records tick start/progress/reconciliation with EventLedger in the same WI-OPS transactions, and runs AgentRuntime work between those durable progress transactions outside SQLite. Interrupted RUNNING ticks are not automatically replayed; they require Owner reconciliation.

## 7. RuntimeHost, HTTP ingress and source mismatch

RuntimeHost process-session start/interruption/stop rows are paired with EventLedger events in the same WI-OPS transaction. Shutdown closes new task-tick admission, waits active ticks, stops managed services and worker supervisors, waits for them, and only then closes the process session.

This does **not** drain HTTP handlers. Mission Control still uses ThreadingHTTPServer with daemon_threads=True; no Handler-wide mutation admission lease or in-flight request counter was found. The earlier AXIOM-145 HTTP finding remains open: active_ticks is not an HTTP request drain acknowledgement.

### W01-F064 — HIGH — RuntimeSupervisor route/call signature mismatch

The Owner route `/api/owner/runtime/supervise` in `src/wi/mission_control.py` calls:

```python
supervisor.run_once(owner_principal=principal, request_id=request_id, max_agents=max_agents)
```

RuntimeHost constructs `wi.runtime_supervisor.RuntimeSupervisor`, whose `run_once` signature requires keyword-only `owner_session: str`, not `owner_principal`.

This is a direct source-level caller/signature mismatch. If the route reaches this call with that constructed object, Python will reject the unexpected keyword with TypeError. No request was issued and no runtime exception was observed. The mismatch requires an Owner-authorized code correction and a later deferred integration regression; this audit tranche does not change application code.

## 8. Deferred regressions and safety

Nine static source-contract tests were added in `tests/test_writer_transaction_attribution_batch2_contract.py`. All nine are **AUTHORED / NOT_RUN**. No test discovery, collection or execution occurred.

No application source changed. No database, live artifact root, host process list, installed scheduled task, worker, provider, poller, backup, restore, migration or deployment was accessed or operated.

## 9. Mandatory continuation

1. Obtain Owner authorization to correct W01-F064 while preserving the intended authentication boundary.
2. Trace the 28 real filesystem operations to exact deployed data_dir, vault roots, caller-supplied backup/restore destinations, ACLs, retention, hashes and rollback ownership.
3. Decide whether financial_recovery_events remains a separate authoritative immutable stream or must be mirrored/cross-referenced in EventLedger.
4. Continue writer-heavy modules: ContextRegistry, ScheduleRegistry, Scheduler, InstitutionalMarketData, Windows DPAPI credential files and scripts/backup_wi.py.
5. Design one operation lease spanning budget reservation, provider/tool calls, artifact publication, metadata and terminal audit.
6. Add a shared HTTP mutation admission lease and in-flight Handler counter; RuntimeHost active ticks are insufficient.
7. Obtain Owner-attested host paths, process IDs and installed scheduled-task evidence before live quiescence or backup rehearsal.

Registry remains PARTIAL_STATIC_DISCOVERY, complete=false, quiescence_implementation_present=false, activation_allowed=false, execution_performed=false.
