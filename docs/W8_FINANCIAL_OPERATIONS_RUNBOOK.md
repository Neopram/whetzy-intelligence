# WI Financial Operations — Backup, Recovery and Access Runbook

**Scope:** WI_OPERATING only. Whetzy and Founder-personal records are excluded.  
**Owner:** FGT.  
**Status:** Operational design documented; encryption-provider readiness, backup/restore rehearsal and production acceptance remain outstanding.

## Safety invariants

- The only supported backup path is the existing EncryptedArtifactVault with an injected, reviewed encryption provider.
- There is no plaintext fallback. If `artifact_vault.protection_ready` is false, backup creation and restore preview fail closed.
- Backups are RESTRICTED artifacts, Owner-only, content-addressed, integrity-checked and retained for a bounded period.
- The current control plane creates backups and validates restore previews only. It does not overwrite the live database or automatically restore. Each encrypted backup also receives a small sidecar manifest in the vault root so the artifact reference and encrypted blob can be located if the database's artifact metadata is damaged.
- A database hash proves byte identity, not authenticity, completeness, accounting correctness or bank truth.
- No external backup destination or backup schedule is configured by this implementation.
- Retention is dry-run only. No finance records or artifacts are automatically deleted.
- Access reviews expose session counts, revocations, configured agent IDs/departments and enabled status. Session tokens and signing secrets are never returned.

## Backup procedure

1. Confirm the Owner is authenticated as FGT and the WI runtime is in a known healthy state.
2. Inspect `GET /api/owner/finance/recovery`: database integrity must be `ok`, foreign-key errors must be zero, and the encrypted backup provider must be READY.
3. If the provider is not READY, stop. Do not create a plaintext database copy or bypass the vault.
4. Supply an evidence reference for the approved backup event and invoke the encrypted backup endpoint from Mission Control.
5. Record the returned backup artifact reference, database SHA-256, artifact SHA-256, timestamp and evidence reference in an independent change record. Preserve the sidecar manifest and encrypted blob outside the live database failure domain when a separately approved backup destination exists.
6. Invoke restore preview against that artifact. Require SQLite integrity `ok`, zero foreign-key errors and the expected schema version.
7. A valid preview is not a production restore rehearsal and does not authorize replacement of the live database. If the protected-artifact metadata table is unavailable, the preview path may use the sidecar manifest and content-addressed encrypted blob directly; the encryption provider and artifact/database hashes must still validate.

## Restore and disaster recovery

Live restore remains DISABLED. A production restore must be a separately approved, offline, supervised procedure:

1. Declare an incident and stop the WI runtime and all database writers.
2. Preserve the current database, WAL/SHM files, logs and relevant artifacts as incident evidence.
3. Verify the backup artifact reference, encryption provider/key version, SHA-256, schema version, SQLite integrity and foreign-key checks in an isolated location.
4. Restore into a new isolated database path; never overwrite the live database during initial validation.
5. Run the full final-verification suite and application-level reconciliation against the isolated restore.
6. Obtain FGT approval and independent technical/accounting sign-off before any controlled cutover.
7. Retain the pre-restore database and rollback evidence until the new runtime is verified.
8. If any check fails, discard the isolated candidate and keep the original database unchanged.

No automated live-restore endpoint exists. No restore rehearsal has been performed.

## Schema migration and rollback

- DoubleEntryBook schema v2 adds journal effective dates and backfills historical rows from `created_at`.
- The migration is forward-only in the current code; a tested reverse migration is not supplied.
- Before production migration, require a verified encrypted backup, isolated copy rehearsal, row-count and hash comparison, integrity/foreign-key checks, period-close consistency checks and a documented rollback decision.
- Do not downgrade a production database by editing `PRAGMA user_version` or dropping columns manually.
- If migration verification fails, keep the original database and restore only through the separately approved offline procedure.

## Access review

Review at least:
- FGT Owner sessions: total, active and revoked.
- Agent runtime sessions: totals, active and revoked by agent ID.
- Configured principals: enabled state, departments and runtime version.
- Any agent with unexpected finance/accounting scope.
- Revoked agents with residual active sessions.
- Owner signing-key and runtime signing-key rotation evidence (never export keys).

The current snapshot is read-only and does not approve access. Revocation and key rotation remain separate governed workflows.

## Retention and legal hold

- The current endpoint is a preview only and reports eligible artifacts and legal-hold exclusions.
- No retention sweep is invoked by Financial Operations Mission Control.
- Finance-document retention periods, legal holds, privacy rights and deletion obligations require jurisdiction-specific qualified advice before any destructive retention policy is activated.

## Incident response

1. Stop financial and external integrations; keep cash movement, payment execution, custody, trading and withdrawals disabled.
2. Preserve the database, encrypted artifacts, event ledger and relevant runtime logs.
3. Revoke compromised Owner/Agent sessions using the existing governed session authorities.
4. Rotate affected signing/encryption keys only through the established key-rotation process and verify new key fingerprints.
5. Capture a fresh encrypted backup only if the approved provider is healthy and evidence preservation permits it.
6. Use restore preview first; never automatically overwrite the live database.
7. Require FGT authorization before resuming any operation.

## Acceptance checklist

- [ ] Approved encryption provider and key-management design independently reviewed.
- [ ] Encrypted backup created in a controlled environment.
- [ ] Restore preview verifies digest, SQLite integrity, foreign keys and schema.
- [ ] Isolated restore rehearsal completed with measured recovery time.
- [ ] Migration rollback rehearsal completed.
- [ ] External backup destination and retention policy approved, if required.
- [ ] Access review and revocation scenarios tested.
- [ ] Incident and recovery runbooks exercised.
- [ ] Qualified accounting/security reviewers sign off.
- [ ] Final tests and CI executed only in the final verification phase under FGT direction.
