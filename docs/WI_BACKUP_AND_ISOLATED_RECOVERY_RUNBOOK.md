# WI Backup Integrity and Isolated Recovery Runbook — AXIOM-141

Status: **DOCUMENTED / NOT OPERATIONALLY REHEARSED**  
Owner authority: FGT (final approval required)  
Scope: WI SQLite operational database and encrypted ArtifactVault backup artifacts  
This runbook does not authorize production restore, deployment, provider activation or financial actions.

## 1. Purpose and safety boundary

This document defines the evidence and decision sequence required before a WI database or protected-artifact backup may be accepted for recovery. It is not proof that backups exist, that an off-host copy is configured, or that recovery has been rehearsed.

A restore must never overwrite the live database. The first restore target must be a new, isolated path with no RuntimeHost, worker, polling loop, provider, webhook, scheduler or external integration attached.

Only the Owner may authorize progression from preview to a separately reviewed recovery operation. If evidence is incomplete, stop; do not infer consent from a successful checksum or a green CI run.

## 2. Current implementation facts

### 2.1 Local SQLite backup

`scripts/backup_wi.py::backup_database` uses SQLite Online Backup and now checks, before accepting the destination:
1. `PRAGMA integrity_check`;
2. `PRAGMA foreign_key_check`;
3. EventLedger hash-chain verification;
4. commercial EventLedger projection integrity when `commercial_event_projection` exists.

It writes an adjacent `<backup>.manifest.json` containing the database SHA-256, file size, schema version, event count, integrity/FK/chain results and commercial-projection status. The destination is removed if a verification step fails.

The manifest is stored beside the backup. It is **not** a signed or independent trust anchor: a person or process able to replace both files can replace both digest and data. Copy the backup and manifest to an independently controlled destination before relying on them for disaster recovery.

The script attempts POSIX mode `0600`; Windows wrapper `scripts/backup_local.ps1` applies a current-user ACL to the configured backup directory. These are local access controls, not encryption.

### 2.2 Encrypted artifact backup

`FinancialRecoveryControlPlane` requires a live Owner session, runtime authority and an injected encrypted ArtifactVault. Plaintext fallback is forbidden. The current payload ceiling is approximately 1.9 MB before compression/base64 overhead. An approved encryption provider and a configured external destination are not established by this session.

The encrypted backup receipt and recovery event are stored in the operational database. A sidecar manifest may be written under the vault root. Restore preview decrypts and validates the artifact and checks SQLite integrity, foreign keys and schema `user_version`; live restore remains disabled.

### 2.3 Retention

Retention preview is read-only and excludes legal holds. AXIOM-141 corrected the Owner-session forwarding contract in both FinancialRecoveryControlPlane call paths. Retention sweep is a separate destructive operation and is not authorized by this runbook.

## 3. Preconditions before any recovery attempt

The recovery operator must gather and attach evidence for all of the following:

- Owner identity and a current, independently verified approval reference naming the incident, source backup, target and permitted scope.
- Source database identity, candidate backup filename, creation time, source host and expected schema version.
- Backup file and manifest copied to a separate, access-controlled storage domain; record both SHA-256 digests in a separate evidence system.
- Encryption provider/key availability and authorized decryption path, where encrypted artifacts are involved. Never put key material in chat, logs, manifests or this repository.
- Backup ACL/permissions, storage capacity, retention status and legal holds.
- Evidence that the backup was produced by the intended WI version and includes all required database components.
- A clean isolated host or volume and a new target path. Verify the target is empty and is not the live WI data directory.
- A defined abort/rollback owner and a way to preserve the original source and failed recovery artifacts.

If any item is absent, expired, ambiguous or cannot be independently corroborated, **STOP**.

## 4. Pre-restore verification sequence (read-only)

1. Preserve the original backup and manifest as read-only evidence; do not edit them.
2. Recompute the backup SHA-256 and compare it with the manifest and the separately stored external digest.
3. Validate manifest format, filename, file size, creation time, schema version and recorded integrity fields.
4. Verify that the external evidence copy is not stored in the same failure domain as the operational database.
5. On a disposable isolated copy, check SQLite `integrity_check` and `foreign_key_check`.
6. Verify the full EventLedger chain.
7. If the commercial projection table exists, run `verify_commercial_projection` on the isolated copy and require PASS.
8. Inventory `PRAGMA user_version`, tables, indexes, triggers and migration history. Compare against the exact candidate code's expected schema; a matching integer version alone is not schema compatibility proof.
9. Compare required database components and known sidecars. Do not assume one SQLite file captures files stored separately in ArtifactVault or other roots.
10. Record every command, tool version, operator, timestamp, input digest, output digest and result in an append-only recovery evidence record.

No live service may be connected during this sequence.

## 5. Isolated recovery and validation (future Owner-authorized operation only)

A separately approved recovery change must specify the exact source digest, destination path, candidate code SHA and schema migration plan before any bytes are written.

- Restore only to a newly created isolated target. Never overwrite or rename the live operational database.
- Keep the original backup, manifest and source database immutable.
- Do not run automatic migrations until schema compatibility has been reviewed and the Owner has approved the isolated migration plan.
- Re-run SQLite integrity, foreign-key, EventLedger and commercial projection verification after any migration.
- Compare critical row counts, sequence counters, required tables/triggers/indexes and selected domain invariants against the backup evidence.
- Validate authorization and Owner-session tables without creating active runtime sessions.
- Keep RuntimeHost, schedulers, workers, polling, providers, webhooks, outbound network and financial actions disabled.
- Record a recovery diff and an explicit list of unavailable capabilities.

A successful isolated restore is not authorization to promote the target to production.

## 6. Abort criteria

Abort and preserve all artifacts if:
- backup or manifest digest mismatch;
- manifest missing, malformed or from an untrusted source;
- SQLite integrity or foreign-key check fails;
- EventLedger chain or commercial projection verification fails;
- schema or migration compatibility is uncertain;
- required ArtifactVault ciphertext, metadata, encryption provider or key is unavailable;
- legal hold, retention or access rights are unclear;
- the destination resolves to the live data path or contains unexpected files;
- Owner authorization expires, is revoked or does not cover the exact operation;
- any worker/provider/network/financial side effect becomes active unexpectedly.

Do not attempt in-place repair. Escalate to the Owner and preserve the failed isolated copy for forensic review.

## 7. Rollback and promotion boundary

Rollback from an isolated rehearsal means discarding or quarantining only the isolated target under approved evidence handling. It never means replacing the live database with the rehearsal output.

Promotion to production requires a separate Owner-approved release and recovery decision, independent technical acceptance, verified off-host backup, demonstrated restore, documented RPO/RTO, security review, schema migration review and a complete rollback plan. None of these are certified by AXIOM-141.

## 8. Retention, rotation and off-host durability

Current code exposes retention preview and legal holds for protected artifacts. It does not establish a configured off-host destination or prove that the local daily Windows scheduled task has been registered or is running. The encrypted financial recovery snapshot explicitly reports external destination and schedule as NOT_CONFIGURED.

Before production acceptance, define and evidence:
- at least one independently controlled off-host copy;
- encryption at rest and key custody/rotation;
- immutable or versioned retention with legal-hold enforcement;
- backup frequency, retention tiers and deletion approval;
- periodic integrity verification and alerting;
- restore drills across a clean environment;
- measured recovery point objective (RPO) and recovery time objective (RTO);
- access review, audit retention and incident ownership.

Do not activate a schedule or external storage connector without explicit Owner approval.

## 9. AXIOM-141 change record

- Fixed Owner session forwarding to ArtifactVault retention preview in `src/wi/financial_recovery.py`.
- Hardened `scripts/backup_wi.py` with foreign-key and commercial projection verification plus an adjacent SHA-256 manifest.
- Added four deferred regressions across `tests/test_financial_recovery.py` and `tests/test_backup_wi.py`.
- W01-F053 and W01-F054 capture the findings and limits.
- All new tests remain NOT_RUN. No backup, restore, retention sweep, task registration, external copy or provider activation was performed.

## 10. Unknown-session handoff

Before continuing, read this runbook, AXIOM-141 session record, AXIOM-140, the final verification gate, the test portfolio and W01 traceability. Refresh PR #66, branch HEAD, base and gate from GitHub. Keep PR OPEN/DRAFT/unmerged, do not edit main, do not merge/rebase, do not activate runtime or external services, and do not execute behavioral tests. Next work should reconcile schema compatibility across all database components and define independently stored backup evidence and retention/rotation contracts. All recovery operations remain Owner-gated.
