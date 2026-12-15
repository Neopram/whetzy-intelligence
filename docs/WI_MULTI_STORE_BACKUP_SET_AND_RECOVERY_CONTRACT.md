# WI multi-store backup-set and isolated recovery contract

Status: DESIGN / CONTRACT ONLY — NOT IMPLEMENTED AS AN EXECUTOR  
Owner authority: Founder (FGT)  
Related session: AXIOM-143 — 2026-12-13

## 1. Purpose and non-claims

This runbook defines the future acceptance contract for a complete WI data-estate recovery point. It does not create backups, stop writers, encrypt, sign, upload, schedule, restore or change any live system.

A valid estate set must bind all three SQLite stores and all declared artifact roots to one capture window, with explicit consistency semantics and independent evidence. A single wi.sqlite3 backup is only a WI-OPS database backup, not a complete WI recovery point.

## 2. Canonical inventory

### Databases

| Store ID | Relative path under WI data root | Current status |
|---|---|---|
| WI-OPS | wi.sqlite3 | Existing one-file backup primitive |
| FOUNDER-PERSONAL | founder_personal/founder_personal.sqlite3 | Not included in current wrapper |
| AQIL-MARKET-DATA | institutional_research/aqil_market_data.sqlite3 | Not included in current wrapper |

### Artifact roots

| Root ID | Relative path | Capture semantics |
|---|---|---|
| WI-OPS-PROTECTED-ARTIFACTS | protected-artifacts | Copy once |
| SKILL-CANDIDATE-ARTIFACTS | skill-candidate-artifacts | Copy once |
| FOUNDER-PERSONAL-ARTIFACTS | founder_personal/artifacts | Copy once |
| FINANCIAL-BACKUP-MANIFESTS | protected-artifacts/financial-backup-manifests | Inventory as nested content of WI-OPS-PROTECTED-ARTIFACTS; never copy twice |

The four declarations represent three disjoint copy roots because the financial sidecar directory is nested under the protected-artifact root. A deterministic inventory must still report the nested logical root and its parent relationship.

This inventory is source-derived. A future host preflight must reconcile it with configured and discovered paths, symlinks, mounted volumes, untracked data roots and user-defined artifact locations. Unknown persistent roots block a COMPLETE estate claim.

## 3. Consistency model

### 3.1 QUIESCED — only mode eligible for a globally consistent estate claim

A future global coordinator must obtain Owner approval and acknowledgements from all writer scopes:

- WI-OPS database writers;
- Founder-personal database writers;
- AQIL database writers;
- every filesystem artifact writer, including temporary-file and rename/replace paths.

The writer registry must be exhaustive and tied to the exact candidate code SHA. Every participant must enter a write-denied/quiesced state and return a durable acknowledgement before capture begins. The coordinator holds the barrier until all three databases and all three disjoint artifact roots are captured, verified and staged.

A timer expiry, missing participant, failed acknowledgement, unexpected writer, process restart, loss of coordinator lease or inability to prove the fence remains held aborts the set. The coordinator releases successfully quiesced participants in reverse order and marks the staged set INCOMPLETE. It must not publish a COMPLETE manifest.

The present repository has no such global barrier or complete writer registry. Therefore QUIESCED is currently unavailable.

### 3.2 BEST_EFFORT — explicitly non-atomic

Per-store online backups may be useful for limited recovery, but each store and artifact root can represent a different point in time. The manifest must include a visible warning and per-item capture timestamps. It must never be labelled globally consistent, atomic or a complete WI recovery point. Cross-store references can be stale or dangling.

The pure contract validator accepts BEST_EFFORT only with an explicit warning. That is a descriptive evidence label, not acceptance as a complete recovery point.

## 4. Future backup-set execution protocol

1. **Preflight:** verify exact full code SHA, configured data root, all expected and discovered persistent roots, available space, destination separation, no symlink escape, retention/legal-hold policy, encryption/key readiness, off-host destination and signing service. Fail closed on unknown roots or missing authority.
2. **Authorize:** require explicit FGT Owner session and a distinct approval reference for this backup window. Record operator, reason, intended retention class and emergency/normal classification. No approval is implied by a schedule.
3. **Acquire write barrier:** acquire all registered store and artifact writer participants. Require positive acknowledgements and a bounded lease. No partial-quiescence capture may be promoted as complete.
4. **Stage:** create a unique, private, no-overwrite staging set on the destination filesystem. Never stage inside the live data root. No plaintext fallback is allowed where encryption is required.
5. **Capture databases:** use SQLite Online Backup API separately for each database while the global writer barrier is held. Do not copy live .db, -wal or -shm files as a substitute. Record each source role, destination reference, capture timestamp, size, SHA-256, integrity_check, foreign_key_check, schema contract ID and domain-specific verification evidence.
6. **Capture files:** copy the three disjoint artifact roots without following links outside the declared root. Preserve relative paths and required metadata. Hash every file and a deterministic canonical inventory. Include the nested financial sidecars through the protected-artifact parent exactly once. Preserve encryption state; record key identifiers only, never key material.
7. **Verify:** compare source/captured inventories where the writer barrier makes that comparison meaningful. Run SQLite integrity, FK, EventLedger chain where applicable, commercial projection verification where present, and per-domain checks. AQIL requires its own integrity/domain verifier; absence of a central EventLedger there must not be reported as a passing chain check.
8. **Manifest:** generate a canonical WI_DATA_ESTATE_BACKUP_SET_V1 manifest with exact code SHA, capture window, three DB entries, four logical root entries, consistency evidence, schema contracts, retention/legal-hold/access review and encryption key version references.
9. **Attest and externalize:** sign the canonical manifest digest using an approved signing key. Store the signed manifest and receipt outside both the source and backup failure domains. Record off-host object/version/immutability evidence. A local adjacent SHA-256 sidecar is insufficient.
10. **Finalize:** flush staged files and containing directories, write the COMPLETE marker/manifest last, then promote the staged set without overwriting an existing set. Promotion semantics must be valid on the selected filesystem. If any stage fails, keep it INCOMPLETE/quarantined and never advertise it as recoverable.
11. **Release:** release all writer participants only after the staged set is finalized or explicitly aborted. Record release acknowledgements and exact times. Failure to release triggers a separate Owner-visible operational incident; do not silently assume writers resumed.
12. **Receipt:** emit a signed, append-only receipt into the appropriate audit channel only after finalization. A local audit row alone is not the independent off-host receipt.

No step above is implemented by AXIOM-143. No backup or write barrier was invoked.

## 5. Manifest contract

Schema: config/schemas/wi_data_estate_backup_set.schema.json  
Pure code contract: src/wi/data_estate_backup.py

Required evidence includes:
- backup_set_id, exact 40-character lowercase code_sha, source host identity and UTC capture interval;
- exactly the three declared store IDs, each with a unique backup reference, SHA-256, byte count, timestamp, integrity/FK result, schema contract ID and domain checks;
- exactly the four logical artifact root IDs, with explicit parent semantics for nested sidecars, root inventory digest and file/byte totals for copied roots;
- consistency mode, all writer scopes, Owner approval and quiescence evidence for QUIESCED mode, or explicit warning for BEST_EFFORT;
- signing algorithm/key ID/signature reference and off-host receipt reference, with explicit proof that attestation is outside both failure domains;
- retention policy, legal-hold check, access review and encryption key-version reference.

The manifest must never contain passwords, tokens, private keys, encryption keys, raw secrets or unredacted sensitive payloads. References identify controlled evidence; they do not contain the secret itself.

schema_contract_id is not inferred from SQLite PRAGMA user_version. The existing accounting writer of database-wide user_version=2 is not a global WI schema registry.

## 6. Per-store schema compatibility contract

Before the first estate executor is implemented, each store needs an owned schema contract:

- stable store ID and schema contract ID;
- explicit contract version, only after an authoritative version mechanism is selected;
- minimum compatible reader/writer code SHA or release;
- migration ID, ordered dependencies, source/target contract versions and migration checksum;
- preconditions, postconditions, data-preservation invariants and rollback/forward-recovery strategy;
- expected tables, columns, indexes, triggers, constraints and foreign keys;
- sanitized historical fixtures with provenance for every supported release;
- exact migration code SHA and independent review evidence.

WI-OPS, Founder-personal and AQIL require separate contracts because their DDL owners and lifecycles differ. A global estate release manifest may then bind the three contracts. Do not silently repurpose PRAGMA user_version or infer compatibility from a successful open.

## 7. Isolated restore protocol — no live overwrite

1. Require a separate FGT Owner restore approval referencing the exact backup-set ID and target recovery objective.
2. Verify off-host receipt, signature, signing-key trust, retention/legal-hold status, encryption key availability and exact manifest digest before downloading or decrypting.
3. Restore only into a new isolated target directory/environment. Reject any target that overlaps the live WI data root; refuse overwrite.
4. Verify each database SHA-256 before opening. Verify schema contract compatibility against the intended WI code SHA.
5. Run SQLite integrity/FK checks, EventLedger chain checks where applicable, commercial projection verification, and domain-specific Founder/AQIL checks.
6. Verify every artifact file digest, expected inventory, path containment, encryption/decryption and metadata-to-file references. Report missing, extra, orphaned and unreadable artifacts separately.
7. Verify cross-store references and temporal consistency. A BEST_EFFORT set cannot pass this as a globally consistent point-in-time restore without explicit reconciliation.
8. Produce a read-only restore report with all failures, warnings, elapsed time, bytes and measured recovery point/time objectives. No service is started.
9. Independent reviewer examines evidence; Owner decides whether a separate, explicit cutover plan may be prepared. This runbook never authorizes cutover.
10. If any verification fails, quarantine the isolated target, preserve evidence and abort. Do not repair source data, auto-migrate, backfill, replay events or copy anything into live WI.

## 8. Abort and rollback criteria

Abort before publication for any missing writer acknowledgement, barrier lease expiry, source mutation during quiescence, unexpected root, symlink escape, insufficient space, digest mismatch, failed SQLite/domain check, unavailable key, schema mismatch, failed signing/off-host receipt, retention/legal-hold ambiguity, or inability to durably finalize the set.

A failed set is never repaired in place. Retain the incomplete staging evidence under a bounded quarantine policy, release writers safely, create a new set ID for any retry, and require Owner approval again if the capture window or authority scope changes.

For restore, any missing/corrupt database or artifact, invalid signature, untrusted key, incompatible schema, unresolved cross-store reference or domain check failure means isolated restore FAIL. No automatic live rollback exists because no live cutover is part of this procedure.

## 9. Operational objectives and controls

RPO/RTO are currently NOT_MEASURED. They must be Owner-approved by business criticality and then measured during witnessed restore drills. Retention/rotation, legal holds, encryption key custody/rotation, off-host immutability, access reviews, alerting and periodic restore cadence must be separately governed.

A backup that exists but cannot be decrypted, verified or restored is not a successful recovery capability.

## 10. Current AXIOM-143 implementation boundary

Implemented:
- pure build_backup_set_plan() that lists the three DB paths and four logical artifact roots;
- explicit nested-root semantics to avoid copying financial sidecars twice;
- pure validate_backup_set_manifest() for core structural, digest, store/root, quiescence and attestation claims;
- JSON Schema for WI_DATA_ESTATE_BACKUP_SET_V1;
- six deferred contract regressions, all NOT_RUN.

Not implemented:
- writer registry, quiescence barrier, all-store executor, filesystem inventory/copy, SQLite capture, per-domain verifiers, encryption, signing, off-host storage, retention/rotation, schema registry, restore executor or RPO/RTO measurement.

The planner is not an executable backup command. It does not access the filesystem or open databases. The validator does not authenticate a signature or independently prove a receipt; those are future adapters and reviewer duties.
