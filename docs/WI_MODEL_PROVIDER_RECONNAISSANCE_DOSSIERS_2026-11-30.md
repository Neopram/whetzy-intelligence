# WI Model Provider Reconnaissance Dossiers — 2026-11-30

**Evidence date:** 2026-11-30  
**Purpose:** initial public-source intelligence dossier for candidate model families.  
**Status:** vendor documentation inspected; no API account, model endpoint or benchmark run. Prices are published USD list prices per 1M tokens unless otherwise stated. Always recheck before use.

## Executive findings

1. **The highest-end candidates are not free API resources.** OpenAI GPT-6.2 Astra/Sol, Anthropic Opus/Fable, Gemini 4 Neon/Carbon and DeepSeek V4.1 Flash are priced API services. FGT's EUR 0 no-spend policy excludes paid invocation unless separately changed.
2. **Google's free tier is not suitable for private WI data.** Google says free-tier content may be used to improve its products. This includes Gemini 4 Hydrogen and selected other free-tier models. Use only PUBLIC/SYNTHETIC test data there.
3. **Gemini 4 Neon and Carbon are real official model IDs.** The previous draft correction that withdrew these names was wrong. Official AI Studio and pricing documentation confirms both. The correction has been superseded.
4. **DeepSeek's API alias changes over time.** Current `deepseek-flash` resolves to DeepSeek-V4.1-Flash-1017; do not treat the friendly name as an immutable snapshot.
5. **No model can be ranked for WI yet.** Vendor capability descriptions and vendor benchmark tables are hypotheses. WI-specific performance, security and cost-per-accepted-task remain unmeasured.

## Provider dossier matrix

| Provider / model | Exact API ID | Published context / output | Published input / output price | Free-tier position | Initial WI disposition |
|---|---|---:|---:|---|---|
| OpenAI GPT-6.2 Astra | `gpt-6.2-astra` | 1.05M / 128K | $8 / $40 standard | API pricing page; no free API quota established in this review | Paid-only research candidate; no-spend blocked |
| OpenAI GPT-6.2 Sol | `gpt-6.2-sol` | 1.05M / 128K | $2 / $10 standard | API pricing page; no free API quota established in this review | Paid-only research candidate; no-spend blocked |
| Anthropic Claude Opus 5.5 | `claude-opus-5-5` | 1M / 128K | $4 / $20 | Paid API list pricing | Paid-only research candidate; no-spend blocked |
| Anthropic Claude Fable 5.2 | `claude-fable-5-2` | 1M / 128K | $8 / $40 | Paid API list pricing | Paid-only research candidate; no-spend blocked |
| Google Gemini 4 Carbon | `gemini-4-carbon` | Up to 1M context; model-specific output cap to verify | $2 / $10 through Nov 30; $4 / $20 from Dec 1 | Not available on Free tier | Paid-only research candidate; no-spend blocked |
| Google Gemini 4 Neon | `gemini-4-neon` | 1M context; long decode described up to 1M | $3 / $15 | Not available on Free tier | Paid-only research candidate; no-spend blocked |
| Google Gemini 4 Hydrogen | `gemini-4-hydrogen` | 1M context; long decode described up to 1M | Free tier available; paid $1.50 / $7.50 | Free tier content may be used to improve Google products | Public/synthetic pilot candidate only after terms and quota check |
| Google Gemini 3.8 Flash | `gemini-3.8-flash` | Verify exact model-specific context/output before run | Free tier; paid $0.75 / $3.75 through Dec 31, 2026; $1.50 / $7.50 from Jan 1, 2027 | Free tier content may be used to improve Google products | Public/synthetic pilot candidate only after terms and quota check |
| DeepSeek V4.1 Flash | `deepseek-flash` | 1M / max 384K | Peak $0.30 / $1.20; off-peak $0.15 / $0.60 | API usage deducted from topped-up or granted balance; no zero-cost quota verified here | Paid API candidate; no-spend blocked |
| Local Ollama | Exact model tag + digest | Model-dependent | No per-token provider fee; local compute/electricity cost | Requires local host capacity | Not eligible until host benchmark, isolation and privacy review |

**Pricing caveat:** OpenAI list prices can vary by processing tier (Standard, Batch, Flex, Fast, Ultrafast), context length, caching and tool use. The table uses Standard rates for a comparable baseline. Google's prices can change on scheduled dates. DeepSeek rates vary by peak/off-peak period. The table is not a forecast or spending authorization.

## Provider-specific technical observations

### OpenAI

Official API catalog identifies GPT-6.2 Astra and GPT-6.2 Sol with exact API IDs. Both advertise 1.05M context and 128K maximum output. Published Standard prices are $8/$40 and $2/$10 per million input/output tokens respectively. The platform documents reasoning effort levels and tool capabilities; exact tool availability is model/API-version dependent.

**WI implication:** Astra is a high-cost candidate for difficult architecture/security work; Sol is a lower-cost candidate for ordinary coding and agent workflows. Neither should be assumed superior on WI. ChatGPT subscription model access is not equivalent to API quota or API billing.

Sources:
- https://developers.openai.com/api/docs/models
- https://developers.openai.com/api/docs/models/gpt-6.2-astra
- https://developers.openai.com/api/docs/pricing
- https://developers.openai.com/api/docs/guides/model-selection

### Anthropic

Official platform documentation lists Opus 5.5 and Fable 5.2. Both list 1M context and 128K maximum output. Opus is positioned for long-running agentic coding and knowledge work at $4/$20; Fable is positioned for demanding reasoning and long-horizon agent work at $8/$40 per million input/output tokens.

**WI implication:** Opus should be the first Anthropic comparison candidate for long-running coding; Fable is a premium challenger for harder reasoning. The model descriptions are provider claims, not WI test outcomes.

Sources:
- https://platform.claude.com/docs/en/models/overview
- https://platform.claude.com/docs/en/models/opus-5-5/overview
- https://platform.claude.com/docs/en/models/fable-5-2/overview
- https://platform.claude.com/docs/en/about-claude/pricing

### Google Gemini

Official AI Studio model and pricing documentation confirms Gemini 4 Carbon, Gemini 4 Neon and Gemini 4 Hydrogen. Carbon is described as the most capable reasoning model in this family; Neon is positioned for frontier-level intelligence with faster end-to-end task completion; Hydrogen is positioned for everyday coding and agentic workflows. These are vendor descriptions.

- Carbon is not available on the Free tier. Standard price is $2/$10 per million input/output tokens through 2026-11-30 and $4/$20 from 2026-12-01.
- Neon is not available on the Free tier. Standard price is $3/$15 per million input/output tokens.
- Hydrogen has a free tier. Google's pricing page says free-tier content is used to improve its products; paid-tier content is not. Paid standard price is $1.50/$7.50.
- Gemini 3.8 Flash also has a free tier, but free-tier content may be used to improve Google's products. Published paid price is $0.75/$3.75 through 2026-12-31 and $1.50/$7.50 from 2027-01-01.

**WI implication:** Neon/Carbon are premium paid-only candidates and cannot be invoked under the present zero-spend policy. Hydrogen/3.8 Flash are the only plausible Google no-spend candidates in this set, and only for public/synthetic data after exact quota and terms review. Never infer that "free" means private or confidential data is acceptable.

Sources:
- https://aistudio.google.com/models/neon
- https://aistudio.google.com/docs/pricing
- https://ai.google.dev/gemini-api/docs/models
- https://ai.google.dev/gemini-api/docs/terms

### DeepSeek

The official pricing page identifies `deepseek-flash` as DeepSeek-V4.1-Flash-1017, with 1M context, maximum output 384K, tool calls, JSON output, Responses API and Anthropic API compatibility. Pricing is $0.30 input / $1.20 output at peak and $0.15 / $0.60 off-peak per million tokens. API charges are deducted from topped-up or granted balance. This is not a zero-cost API assumption.

**WI implication:** strong cost-efficiency challenger for coding and tool use, but API invocation remains blocked under EUR 0 unless a genuinely free grant/quota is independently verified. Do not equate API compatibility with a dedicated WI provider adapter.

Sources:
- https://api-docs.deepseek.com/quick_start/pricing/
- https://api-docs.deepseek.com/updates/
- https://api-docs.deepseek.com/news/news260910/

### Local Ollama

Local execution could reduce external data exposure, but "local" is not synonymous with secure or capable. Model weights, quantization, template, tokenizer, runtime version, context allocation, prompt logging, network binding and file permissions all matter. The current WI host is CPU-first with 16 GB RAM and no verified NVIDIA GPU. The actual model and quantization must be measured on the user's machine; do not download or install a large model as part of this research.

**WI implication:** test a small quantized model only after FGT approves the exact model and storage footprint. Benchmark memory, tokens/sec, cold start, context degradation, tool reliability and interference with Mission Control. Private-data eligibility requires a separate host isolation and telemetry review.

## What remains unknown

No public documentation review can settle these questions for WI:
- Does the user's account have access to the exact model ID and sufficient quota?
- What are the effective rate limits and regional routing for that account?
- What data retention, training use, subprocessors, DPA and residency terms apply to the exact plan/API route?
- How does each model perform on the same WI tasks and exact prompts?
- What is the true cost per accepted task after retries, tool calls, long reasoning, review and rework?
- Does the provider's API support all required semantics through the existing adapter without silent feature loss?
- Does the model maintain behaviour across dated snapshots?

These remain `UNKNOWN` until evidence is captured.

## No-spend recommendation

1. Do not invoke Astra, Sol, Opus, Fable, Neon, Carbon or DeepSeek API under the current EUR 0 policy unless an existing entitlement or grant is explicitly verified with zero incremental spend.
2. First investigate the existing disabled OpenRouter/NVIDIA free candidate and Google Gemini 4 Hydrogen / Gemini 3.8 Flash free tiers. Verify current account quota and terms; public/synthetic prompts only.
3. In parallel, benchmark a small, already-installed Ollama model only if FGT confirms the exact local model and available disk/RAM.
4. If no eligible model remains after the static gate, do not run the benchmark. A zero-run result is preferable to an unauthorized charge or data disclosure.
5. Keep premium candidates in the research queue so WI can compare them later without making them operational dependencies.

## Final assessment

The providers are not interchangeable. Their advertised capabilities, API surfaces, pricing and data-use terms differ materially. The correct WI strategy is not "pick the strongest model"; it is to preserve a provider-neutral mission contract, test role-specific performance, route only to eligible candidates, and retain a local deterministic control plane that survives provider failure.
