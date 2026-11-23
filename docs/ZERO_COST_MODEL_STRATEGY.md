# Zero-Cost Model and Resource Strategy

No paid model/API/subscription/hosting or automatic top-up until owner explicitly approves a future budget funded by real available cash.

Allowed: OpenCode models marked free at time of use after checking catalog/quotas/terms/privacy; existing Ollama models; deterministic local tools; queue work when no eligible model exists. Free does not mean unlimited, permanent or confidential-safe.

Owner mentioned Nemotron/free OpenCode models as candidates. Verify exact current provider/model IDs from live catalog; do not hardcode availability.

Routing: eligible free remote model with acceptable data terms → existing Ollama → deterministic/reduced workflow → queue/report unavailable. Never paid fallback. Billing/top-ups disabled.

Privacy: public may use approved remote free inference; internal only after retention/training terms verified; confidential local-only by default; secret never enters model context.

Before install/model pull: measure disk/RAM, inspect existing models, estimate download/runtime memory, obtain owner approval and rollback plan. Start one active local inference. Parallelize deterministic work. Cap context/output and pause under pressure.

Record provider/model, free/paid status, requests/tokens if available, latency/errors/quota, CPU/RAM/duration and disk impact. Unexpected billing indicator disables provider and alerts owner.