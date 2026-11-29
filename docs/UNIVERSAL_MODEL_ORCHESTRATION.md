# Universal Model Orchestration & Resilience Engine

**Status:** provider-neutral routing, bounded fallback, daily quota reservations, metadata ledger and dual-priority ordering implemented as isolated primitives. Runtime integration, host secret vault, live health refresh and end-to-end execution remain unverified.

## Reuse before replacement
WI already has `ModelGateway`, fixed-host adapters in `providers.py`, provider readiness, `model_catalog.json`, authenticated runtime/session controls, durable task scheduler and Mission Control. This package does not replace those components. The trusted host must build candidate snapshots from the existing catalog and verified health/quota/benchmark evidence, then inject only adapters already authorized by the existing runtime policy.

## Safety model
- All quota scopes default to zero; provider/model eligibility requires enabled, available, terms verified, quota verified and positive remaining quota.
- Data class, context, capabilities, minimum quality and cost ceiling are hard gates.
- Paid routing, paid fallback, dynamic arbitrary endpoints, credentials in prompts and private keys are prohibited.
- Secrets remain host-managed; the module accepts adapter objects, not key values.
- Fallback is bounded to 1–8 attempts. Provider exhaustion produces DEFERRED, never fabricated completion.
- Quota is reserved atomically per UTC day for global, department, agent, project and provider. Emergency reserve is withheld from normal tasks and is available only for marked U0/U1 work.
- Usage records contain operational metadata only; no prompts, outputs, credentials or raw exception text.
- U0–U4 urgency and I0–I4 importance are independent; aging and deadline bonuses mitigate starvation. Dependency-blocked work is excluded.

## Data model
`ModelCandidate` is an evidence-bearing snapshot. `InferenceTask` captures authenticated task identity and data classification. `ModelRouter` ranks eligible candidates by quality (50%), reliability (35%) and latency (15%). `QuotaManager` atomically reserves request capacity. `InferenceUsageLedger` aggregates by agent, department, project, provider, model, urgency, importance, day and status. `UniversalModelOrchestrator` runs bounded fallback across injected adapters.

## Remaining integration gates
1. Trusted runtime constructs identity fields from authenticated principals, never client payload.
2. Existing ModelGateway remains the primary catalog and policy gate; no parallel activation path.
3. Host injects secret references and adapters from its secret manager.
4. Provider health/quota refresh uses official APIs only; unknown quota remains ineligible.
5. Scheduler checkpoints and leases persist DEFERRED work and resume after recovery.
6. Mission Control exposes Owner-authenticated read-only telemetry and usage summaries.
7. Add process-safe reservation/recovery, cancellation, streaming, tool-call and structured-output adapters.
8. Run CI, concurrency, restart, security and browser/API E2E tests before enabling any provider.

No provider is enabled, no credentials are configured, no worker is attached and no live or paid inference is activated by this package.
