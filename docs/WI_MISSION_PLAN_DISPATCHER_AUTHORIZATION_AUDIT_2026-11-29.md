# WI MissionPlanDispatcher approval authorization audit — 2026-11-29

## Finding
`MissionPlanDispatcher.approve_and_dispatch` previously accepted an `owner_id` string and compared it with the configured Owner identity. Mission Control performed an HTTP Owner check, but direct in-process callers could invoke the service method with the canonical identifier alone. This was an authorization contract gap at the service boundary.

## Remediation
- `approve_and_dispatch` now requires a trusted `OwnerSessionAuthority` and an actual Owner session token.
- It rejects a session authority backed by a different resolved SQLite database.
- The live session is verified after `BEGIN IMMEDIATE` and on the same connection used for plan lookup, exact-digest verification, approval insertion, mission state transition, task creation and EventLedger appends.
- Mission Control passes the service-specific Owner authority and the original authenticated token rather than forwarding an actor ID snapshot.
- Plan proposal remains a separate non-approval action; this change does not convert an agent's proposal permission into dispatch authority.

## Regression coverage authored
- Existing dispatch, idempotency, exact digest, clearance, task payload, ledger rollback and duplicate approval tests now use a real OwnerSessionAuthority.
- Added transaction-bound verifier assertion.
- Added revoked-session/no-mutation test.
- Added split-database OwnerSessionAuthority rejection.

Tests are AUTHORED / NOT EXECUTED. No runtime, HTTP server, worker, provider or migration was executed.

## Security invariant
A caller-supplied identity string is not authentication. Approval and dispatch require a live Owner session whose authority is checked inside the exact SQLite transaction that commits the approval and task queue state.

 
## Skill evidence binding and execution-time enforcement — 2026-11-29

The AOS evolution branch extends the Owner-transactional dispatcher:
- The selected independent assessment is copied into the canonical task payload as assessment ID, score, sample size, evidence reference, rubric version and runtime version.
- The task.queued event records the same identity and evidence fields, allowing payload/ledger reconciliation.
- AgentRuntime requires the same canonical KnowledgeRegistry/database and revalidates the current evidence after claim and again immediately before provider invocation.
- A post-dispatch stale/revoked or generation-mismatched qualification fails closed to BLOCKED_RECONCILIATION. No blind retry or provider call is allowed.
- The artifact records which qualification supported the provider-boundary validation.
- The 1,000-row stale-event scan cap was removed; the reader streams invalidation events and rejects malformed records.

Added/extended regression coverage includes task payload/ledger equality, stale evidence beyond 1,000 unrelated events, stale evidence after dispatch, staleness injected after model selection but before provider invocation, no-provider-call guarantees, and artifact evidence provenance.

Tests are AUTHORED / NOT EXECUTED. Exact-SHA suite, CI and independent security review remain open. No runtime, HTTP server, worker, provider or migration was executed.

 
## Reviewer and context provenance additions — 2026-11-29

The TaskScheduler independent review transaction now uses the same canonical KnowledgeRegistry supplied to AgentRuntime. Reviewer eligibility is checked against current independent assessment and stale Career events. Review audit records contain assessment ID, rubric, evidence reference, assessor, score, sample size and exact runtime version. An invalidated reviewer cannot accept/reject a task.

For task execution, context references are fetched via ContextRegistry, then fetched again just before model invocation. Any ACL/freshness/source/content/policy drift blocks the task to BLOCKED_RECONCILIATION. The resulting ArtifactVault artifact stores a hash-only ContextManifest, and the runtime.result.persisted event links its hash and Academy assessment identity.

The independent reviewer is authenticated at review time; preselection/availability reservation and conflict-group checks are not yet integrated with the mission team proposal. Manifest builder is integrated into the provider task path, but the separate selector proposal helper is not yet a unified retrieval-to-composition service.
