# Historical Memory, Compact Event Ledger and Model Continuity

## Requirement
WI must retain institutional memory from day one so that replacing/upgrading a model does not erase the work, reasoning summaries, evidence, decisions, corrections, failures or skills accumulated by previous agents.

## Storage strategy
Use a compact append-only event ledger as the source of truth, plus rebuildable projections:
- SQLite relational event index with integer IDs, UTC timestamps and compact JSON payloads.
- Content-addressed artifact store: SHA-256 hash, MIME type, size, source, retention class and access label.
- Periodic snapshots of agent state, skills, missions, policies, decisions and knowledge indexes.
- Optional compressed JSONL exports for portability and disaster recovery.
- Full text and embeddings are derived indexes, never the only copy of a fact.
- No raw chain-of-thought storage. Store concise decision summaries, claims, evidence, tool events, alternatives considered, uncertainty, tests and outcomes.

## Event contract
Every consequential event includes event_id, schema_version, timestamp_utc, actor_id, actor_runtime_version, domain, event_type, aggregate_id, correlation_id, causation_id, payload, artifact_refs, sensitivity, previous_hash and event_hash. Secrets and unnecessary personal data are excluded or redacted before persistence.

## Integrity and correction
Events are append-only. A correction, retraction or changed interpretation creates a superseding event linked to the original. Hash chaining detects tampering; periodic signed/exported checkpoints protect against an attacker who can rewrite the entire local database. Hash chains alone do not prevent privileged rewriting. Backups must be encrypted and restore-tested.

## Model/runtime upgrade protocol
1. Freeze a versioned baseline snapshot and export manifest.
2. Record model provider, model ID, revision if known, system/agent profile versions, skill versions, tool contracts and evaluation suite.
3. Run a held-out continuity suite: retrieve historical decisions, reproduce calculations, locate source artifacts, explain why decisions were made using stored summaries, identify known errors, and distinguish fact from obsolete assumptions.
4. New runtime proposes migrations/reinterpretations as new events; it never rewrites original history.
5. Compare old/new runtime on retrieval accuracy, citation fidelity, calibration, task success, regression rate and resource cost.
6. Independent auditor reviews differences; owner approves any policy/skill migration with material impact.
7. Preserve rollback to previous runtime configuration and snapshot.

## Compactness
Store normalized metadata once, reference artifacts by hash, compress older immutable event segments, deduplicate identical artifacts, and keep projections rebuildable. Retention tiers: hot indexes, warm compressed events, cold encrypted archives. No arbitrary deletion of audit records; lawful retention/deletion requirements are handled through explicit redaction/tombstone workflows while preserving minimal integrity metadata.

## Memory quality
Distinguish observed fact, user decision, agent hypothesis, external source, model-generated summary and superseded assumption. Every memory item has provenance, confidence, valid-time range, recorded-time range, owner/domain scope and access policy. Memory retrieval must show source and freshness. Stale knowledge is not silently treated as current.

## Day-one bootstrap
Import repository history, PRs, issues, ADRs, docs and CI evidence as provenance-tagged artifacts. Do not claim to import local work or other services that are not accessible. Record initial baseline commit and inventory date.
