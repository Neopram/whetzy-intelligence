# WI Communication & Synchronization Contract
Version 1.0 · Event-driven institutional coordination

## Canonical state
The append-only event ledger is the historical source of truth. Department registries, mission boards, Headquarters presence, agent profiles, dashboards and chat views are projections, never independent truth stores.

## Message envelope
Every event/message carries: event_id, schema_version, event_type, occurred_at, recorded_at, actor_id, actor_runtime_version, mission_id, correlation_id, causation_id, department, compartment, classification, payload_ref, content_hash, idempotency_key, expiry, and provenance refs. Secrets and raw personal data are prohibited in general event payloads.

## Delivery semantics
At-least-once delivery with idempotent consumers; explicit deduplication; durable outbox/inbox; retries with bounded exponential backoff and jitter; dead-letter queue; lease expiry; checkpoint and replay; ordering only within aggregate/partition; conflict resolution by version and authority rules. Never promise exactly-once distributed execution.

## Coordination
Missions use validated DAGs. Tasks declare inputs, outputs, required skills, resource budgets, deadlines, retry policy, dependencies, acceptance tests and reviewer. Parallel tasks cannot cross compartments unless a sanitized artifact is explicitly approved. Conflicting decisions route to the relevant council with preserved dissent.

## Synchronization
Projections carry source event offset, projection version and last-updated timestamp. Stale projections are visibly marked. Rebuild and reconciliation jobs compare projections to ledger. External feeds have independent source timestamps and ingestion timestamps. Clock skew is monitored; source time never replaces retrieval time.

## Agent communication
Agents communicate via structured task artifacts, typed events, review requests and decision records. Free-form chat is useful for exploration but not authoritative. No agent can impersonate another, alter attribution or delete history.

## Failure handling
Network partitions, provider outages, schema incompatibility, rate limits, invalid credentials, quota exhaustion and model failures create explicit degraded states. Work pauses safely or uses approved fallbacks; no hidden retries that create external side effects. Critical owner notices queue for connected channels, with delivery status recorded.

## Security
Policy check before every tool call and external egress. Capability is bound to agent, runtime, mission, compartment, resource, operation, payload digest, quota and expiry. Revocation is immediate at the policy boundary. Rank, RPG XP, council title or source confidence never grant permissions.
