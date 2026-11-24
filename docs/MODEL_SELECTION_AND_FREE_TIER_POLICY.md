# WI Model Selection & Zero-Budget Free-Tier Policy
Review date: 2026-11-24 · Revalidate before every activation

## Director priority
The Global Director receives the highest-quality eligible model for its task, not a blanket permission increase. Selection must consider held-out benchmark quality, tool-call reliability, long-context retrieval, reasoning, privacy/data class, availability, latency, quota and terms. No single public leaderboard or parameter count proves universal superiority.

## Current candidate: NVIDIA Nemotron 3 Ultra (free) through OpenRouter
Upstream model page reviewed: https://openrouter.ai/nvidia/nemotron-3-ultra-550b-a55b:free
- OpenRouter currently lists the free variant at $0 input/output pricing.
- Published free-variant context is 1,000,000 tokens; tool calling is supported, while JSON-schema response_format is not supported on the free variant.
- OpenRouter's free model page states a 20 requests/minute and 50 requests/day limit for :free variants. Failed requests count toward the daily limit. Buying credits raises the limit but is prohibited under WI's initial zero-budget policy.
- The free plan does not offer EU in-region routing or data-policy-based routing. It is therefore **not approved for private or confidential WI/Whetzy/Financial data**.
- The model is listed as a 550B total / 55B active MoE. Parameter count and usage rank are not a WI benchmark.

## Current catalog state
The candidate is present in config/model_catalog.json but intentionally disabled:
- enabled=false, available=false, free_quota_remaining=0;
- terms_verified=false and provider_data_review=pending;
- allowed_data_classes=["PUBLIC"] only;
- benchmark_version=not_evaluated and no invented scores.

This means the gateway will not select it yet. FGT must first review provider terms, retention, data processing, account setup, API key storage and the current free quota. WI must then run its own benchmark suite for strategy, research, tool use, instruction following, factuality, citation fidelity, calibration and reliability. Only verified quota and held-out results may activate the candidate.

## Routing policy
- Public internet research: strongest currently verified free cloud candidate, within its quotas and data policy.
- Internal/confidential work: local model or an approved provider with acceptable privacy/retention terms; do not route confidential payloads to OpenRouter free.
- Tool calls: deterministic policy engine authorizes every tool separately. Model tool-call support is not permission.
- Structured output: validate locally against schemas; do not assume the free variant enforces JSON schema.
- Quota: reserve Director capacity for high-impact reasoning; batch low-priority agent work and use local deterministic tools for routine tasks.
- Exhausted quota or provider outage: queue or use an independently eligible local fallback. Never silently switch to a paid model.

## Benchmark protocol
Use identical, versioned held-out tasks for each candidate. Measure task success, correctness, evidence citation, tool-call validity, security-policy adherence, calibration, latency, failure rate and tokens per accepted result. Evaluate across Whetzy product reasoning, education science, code review, legal issue spotting (not legal advice), financial research and adversarial prompt injection. Use independent evaluators and retain raw test fixtures. Do not let the model grade itself.

## Change management
Refresh model metadata at least weekly and before any model change. Record provider/model ID, model release, endpoint, terms version, data class, quota snapshot, benchmark version and runtime adapter version. A model upgrade starts in shadow mode; it must pass continuity and regression tests before receiving production task traffic.
