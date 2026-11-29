# WI Non-Destructive Technology Integration Blueprint
**Status:** binding proposal for future integrations; no candidate is approved by this document.  
**Authority:** FGT. **Default:** disabled, local-first, EUR 0.

## 1. Decision pipeline
`CAPABILITY_GAP → DISCOVERY → SOURCE_VERIFICATION → LICENSE/SBOM → THREAT_MODEL → BASELINE_BENCHMARK → ISOLATED_SPIKE → COMPATIBILITY_REVIEW → FGT_DECISION → ADAPTER_IMPLEMENTATION → SHADOW_COMPARISON → CONTROLLED_ENABLEMENT → CONTINUOUS_REVIEW`

A candidate may be rejected or returned to research at any gate. Popularity, star count or vendor benchmark never overrides a failed security, license, privacy or compatibility gate.

## 2. Mandatory candidate dossier
Record canonical repository URL, owner, default branch, exact commit SHA, release/tag, retrieval date, SPDX license per path/component, transitive dependency inventory, security advisories, build/test commands, supported runtimes, data collection/telemetry, network endpoints, model/data rights, cost and operational requirements. Unknown fields remain UNKNOWN.

## 3. Integration contract
- Existing WI service remains the authority and owns its schema.
- External implementation sits behind a narrow typed adapter.
- No external package receives Owner tokens, wallet secrets, unrestricted filesystem, arbitrary network or Whetzy credentials.
- Adapter inputs/outputs are schema-validated and size-bounded.
- Feature flags default OFF.
- Kill switch and deterministic fallback are defined before activation.
- Idempotency, deadlines, rate limits, quotas and uncertainty states are explicit.
- Trace correlation and provenance are persisted in existing WI evidence/EventLedger contracts.
- Export and replacement paths are tested before adoption.

## 4. Database and migration policy
Use expand-contract: additive schema → dual-compatible readers/writers → backfill → invariant validation → shadow comparison → explicit cutover → observation → later contract migration. Never delete or rewrite historical data in the same step as adoption. Migration is tested on copies of every supported legacy fixture. Rollback includes schema/data strategy and identifies irreversible external side effects.

## 5. External side-effect policy
Remote calls are never wrapped in a long-lived SQLite transaction. Persist intent first; call external system; record response/receipt; on timeout or lost response mark UNCERTAIN and reconcile with evidence. Never retry a non-idempotent ambiguous operation automatically. Use outbox/inbox only where the existing architecture and idempotency semantics justify it.

## 6. Isolation levels
- Static source review: default.
- Offline synthetic test: disposable environment, no secrets/network.
- Network sandbox: explicit endpoint allowlist, synthetic data, egress log, no WI production credentials.
- Shadow mode: read-only, no customer-facing or financial effect, FGT-approved.
- Live bounded mode: separate explicit approval for exact action, target, payload digest, expiry, quota and rollback.

## 7. Acceptance gates
1. Correctness against representative synthetic fixtures.
2. Baseline comparison and regression tests.
3. Negative tests: wrong compartment, expired/revoked session, replay, malformed payload, oversize input, injection, timeout, partial failure and duplicate delivery.
4. Concurrency and process-kill recovery where stateful.
5. License/SBOM/security review.
6. Privacy/data retention and provider terms review.
7. Cost/resource envelope.
8. Operator runbook, observability and rollback.
9. Independent review.
10. FGT approval where required.

## 8. Prohibited shortcuts
No blind cherry-pick, no dependency install on operational WI host during discovery, no force push, no migration on production, no automatic provider fallback with paid spend, no live financial action, no key signing, no wallet custody, no Whetzy writes, no merge/deploy without explicit approval.

## 9. First integration queue
- P0: complete current WI authorization, transaction, SQLite migration, external-action reconciliation and exact-SHA verification.
- P1: unify correlation IDs and evidence envelopes; build offline agent council/evaluation fixtures using current runtime contracts.
- P1: compare Graphiti vs Cognee on synthetic temporal facts, provenance, correction and recall workloads.
- P1: compare OpenTelemetry-native traces with Langfuse self-hosting; resolve license/data boundaries.
- P2: DuckDB analytical snapshots and OpenBB provider-neutral research adapter.
- P3: Temporal/Restate durable execution comparison only if measured reliability/scale gaps cannot be solved inside current runtime.

No candidate is installed or activated by this queue.


## 10. Wave B adapter queue refinement
- **P1 — OpenTelemetry trace context:** add correlation propagation to existing WI events/spans before selecting a backend. Redact secrets and confidential prompt content.
- **P1 — Inspect AI / Promptfoo offline evaluation:** create synthetic suites for tool selection, refusal, evidence citation, permission boundaries, correlated model failure and prompt injection.
- **P1 — MCP/A2A protocol boundary:** define one WI gateway that authenticates peer identity, validates compartment and schema, enforces tool capabilities, and logs every request/response digest. Never expose raw internal service methods as protocol tools.
- **P1 — OPA evaluation spike:** compare policy evaluation against existing WI C0-C5/approval logic on synthetic cases. OPA must be a pure evaluator; no independent grants or identity authority.
- **P2 — Polars/Qlib/LEAN research spike:** benchmark on fixed reproducible datasets within current local hardware and RAM; verify point-in-time data and leakage tests.
- **P2 — OpenBao adapter design:** compare against current key-rotation protocol; no credentials or provider activation.
- **P2 — Foundry contract testing:** disposable local test chain only, no mainnet RPC credentials/signing.
- **LEGAL_REVIEW_REQUIRED:** Blockscout custom license, n8n Sustainable Use, Freqtrade/ERPNext GPL-3.0, Restate BUSL-1.1.
