# Free/local provider setup (Owner action required)

WI never stores provider keys in Git. Put credentials in the runtime host's secret manager or environment.

## Google Gemini API (optional free tier)
1. Create a key in Google AI Studio.
2. Review the current Gemini API terms and free-tier data handling. Google's published free tier states that submitted content may be used to improve its products; do not send private Whetzy, financial-account, customer or confidential WI information.
3. Set `WI_GEMINI_API_KEY` in the host secret manager.
4. Verify the selected model and quota in the account. Free-tier availability is not a guaranteed quota or SLA.
5. Keep the catalog entry disabled until terms, account access and WI benchmark tests are reviewed.

Official pricing and free-tier details: https://ai.google.dev/gemini-api/docs/pricing

## Ollama (local, no API credential)
1. Install Ollama on the machine running WI.
2. Pull a model suitable for your hardware.
3. Start Ollama on its default loopback listener `127.0.0.1:11434`.
4. Verify the local OpenAI-compatible endpoint and set the exact local model ID in the catalog.
5. Run model-quality, privacy and latency benchmarks before enabling it.

WI's adapter uses a fixed loopback endpoint and does not permit a configurable remote host. It is disabled by default.

## GroqCloud / OpenRouter
Set `WI_GROQ_API_KEY` or `WI_OPENROUTER_API_KEY` only after checking current account quota, terms, privacy and pricing. Free tiers and rate limits may change. Paid fallback is prohibited by policy.

No provider is enabled by this setup. The catalog remains the source of truth; quota/terms and benchmark evidence must be verified before activation.


## Tavily public web search (optional free research tier)
Tavily official pricing currently advertises 1,000 API credits per month on its free Researcher tier and states that no credit card is required. Credits reset monthly; requests stop when the free allocation is exhausted.
1. Create a free account and obtain an API key.
2. Review current terms, retention and permitted use.
3. Set `WI_TAVILY_API_KEY` in the local runtime host secret manager.
4. Keep the research provider disabled until the Owner verifies the account quota and enables it in the research provider catalog.
5. Only public, non-confidential queries are permitted by the current adapter.
Official pricing: https://www.tavily.com/pricing
