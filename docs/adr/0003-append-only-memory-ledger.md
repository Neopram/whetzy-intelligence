# ADR 0003: Append-only historical memory ledger

Status: Accepted for Phase 01 prototype.

Use SQLite with an append-only event table, canonical JSON payloads, SHA-256 hash chaining and rebuildable projections. Store artifact bytes separately by content hash. Do not store raw chain-of-thought or secrets. Model/runtime upgrades append new interpretations and never rewrite original evidence.

Consequences: low operational overhead and no third-party dependency. Hash chaining is tamper-evident but not sufficient against full privileged database rewrite; add encrypted offsite/exported checkpoints only when approved infrastructure exists. Schema migrations and restore tests are mandatory before production use.
