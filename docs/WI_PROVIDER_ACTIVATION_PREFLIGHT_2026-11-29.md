# WI provider activation preflight — 2026-11-29

**Purpose:** strengthen existing Mission Control provider-readiness projections without connecting, probing or activating providers.  
**Surface:** src/wi/provider_readiness.py and existing Owner-only Mission Control status routes.

## What the status endpoint means

The existing routes are configuration-only:
- GET /api/providers/status
- GET /api/research/providers/status

They now distinguish catalog flags and credential presence from a provider that is actually eligible for Owner activation review. The report exposes no secret values and performs no network calls. Every provider row explicitly reports connectivity_verified=false.

A model or research provider becomes eligible_for_owner_activation_review only when its required current evidence is present. For model candidates, that means:
- catalog enabled / available state is surfaced separately; disabled entries remain blocked even when their other evidence is complete;
- host credential presence for cloud providers, or current local-host verification evidence for Ollama;
- verified terms with reference, SHA-256 and fresh timestamp;
- positive free quota with account reference, SHA-256 and fresh observation;
- a versioned benchmark with reference, SHA-256 and fresh observation;
- PUBLIC data-class allowance.

Research providers additionally require an enabled catalog status, a credential in the host environment, positive quota, current terms and quota evidence, and PUBLIC data allowance.

## Deliberate non-claims

- Credential presence is not provider connectivity.
- Catalog enablement is not proof of an account session or service readiness.
- A readiness result is not approval to disclose data or to spend money.
- The preflight does not start runtime, workers, scheduled jobs or external requests.
- It does not evaluate financial transaction authority, wallet state, or live trading.

network_probed=false, connectivity_verified=false and secret_values_exposed=false are returned explicitly. The legacy free_quota_verified field now requires positive quota plus a fresh, hashed quota observation. Provider connection, model benchmark execution, account quota, billing and terms must still be verified through the owner's actual account/host before activation.

## Verification

Seven new regression methods are authored for hidden secret values, disabled/unverified configuration, a fully evidenced enabled model, stale evidence, a locally evidenced Ollama model, Tavily setup blockers and a complete research-provider record. **AUTHORED / NOT EXECUTED.**

This is a preflight hardening step only. No provider, worker, runtime or financial service is activated by it.
