# WI External Model Provider Radar — 24 November 2026

This is a candidate assessment, not an activation decision. All providers remain disabled until an Owner-controlled credential is configured, current account quotas and terms are checked, data classes are approved, and WI's own evaluations pass.

## Candidate 1 — GroqCloud

- API compatibility: OpenAI-compatible Chat Completions endpoint at https://api.groq.com/openai/v1/chat/completions.
- Published base free limits for openai/gpt-oss-120b and openai/gpt-oss-20b: 30 requests/minute, 1,000 requests/day, 8,000 tokens/minute and 200,000 tokens/day. Exact organization limits can vary and must be read from the account console.
- Data: inference inputs/outputs are not retained by default, but Groq documents temporary retention up to 30 days for reliability/abuse monitoring unless Zero Data Retention is enabled. Its Trust Center says customer data is retained in US GCP buckets when retained; contractual transfer terms need review.
- Recommendation: best first candidate for PUBLIC-only research and drafting if ZDR can be enabled and verified. Do not send Whetzy source code, customer data, credentials, confidential business information or private financial records until legal, transfer and data-processing review is complete.
- No paid fallback. Stop on quota exhaustion rather than upgrading automatically.

## Candidate 2 — OpenRouter free models

- OpenAI-compatible routing; model availability and upstream provider can change.
- Free model variants are capped at 20 requests/minute and 50 requests/day. The 1,000/day tier requires a lifetime purchase of at least USD 10 and is therefore excluded by WI's zero-budget policy.
- Upstream data policies vary by provider and model; provider selection must be pinned and reviewed rather than using automatic routing for private data.
- Recommendation: optional diversity / benchmark lane for PUBLIC-only tasks, low daily volume, and a pinned provider with reviewed terms. Not a production availability guarantee.

## Candidate 3 — Cloudflare Workers AI

- Free allocation: 10,000 Neurons/day. On Workers Paid, usage above that allowance is USD 0.011 per 1,000 Neurons; some models require a paid billing method.
- Recommendation: investigate as an alternative if WI later hosts its own connector layer on Cloudflare. Keep disabled until the exact model's data terms, hosting region, free quota and account billing behavior are confirmed.

## Candidate 4 — Gemini Developer API

- The current pricing page lists a free tier for selected models, but explicitly says free-tier content is used to improve Google's products; paid-tier content is not.
- Recommendation: public-only experiments at most, and not the default provider for proprietary Whetzy or confidential WI context. Current model, regional terms and limits must be rechecked in AI Studio.

## Provider activation gates

1. Owner creates the provider account and secret in the runtime secret manager; never paste keys into GitHub, prompts, config files or chat.
2. Compliance records terms, DPA, subprocessors, retention, training use, region/data transfers and permitted data classes.
3. ZDR/retention controls are configured where available and verified.
4. Provider is configured with explicit base URL, pinned model IDs, quota ceiling, per-mission cost ceiling of EUR 0 and no paid fallback.
5. ModelGateway runs WI-specific held-out evaluations for reasoning, code, research, citation faithfulness, prompt-injection resistance, latency and failure handling.
6. Independent review approves a bounded public-data pilot.
7. Runtime logs provider/model/version, quota, request digest, evidence refs and outcome without storing credentials or unnecessary prompt content.

## Primary sources

- Groq rate limits: https://console.groq.com/docs/rate-limits
- Groq data retention and ZDR: https://console.groq.com/docs/your-data
- Groq Trust Center retention and data location: https://trust.groq.com/faq
- Groq Chat Completions API: https://console.groq.com/docs/api-reference
- OpenRouter free models and limits: https://openrouter.ai/collections/free-models
- Cloudflare Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- Gemini API pricing and data-use terms: https://ai.google.dev/gemini-api/docs/pricing

Prices, quotas, models and terms are snapshots and can change without notice. Re-verify immediately before activation.
