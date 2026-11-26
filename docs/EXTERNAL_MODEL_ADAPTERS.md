# WI External Model Adapter Contract

The runtime supports optional OpenAI-compatible HTTPS adapters for GroqCloud and OpenRouter. Endpoints are fixed in code; arbitrary host URLs are not accepted. API keys are read from host environment variables and never committed or placed in task payloads.

- GroqCloud: `WI_GROQ_API_KEY`
- OpenRouter: `WI_OPENROUTER_API_KEY`

Both adapters accept PUBLIC data only by default. The host must explicitly set a daily request limit (1–1,000); the runtime enforces a durable SQLite daily request budget per provider. Failed provider attempts consume quota. There is no paid fallback, automatic provider switching, or retry storm. A provider request is made only after ModelGateway confirms enabled status, terms verification, free quota, zero price, task data class, context and benchmark evidence.

The adapter uses HTTPS to fixed provider endpoints, sends no cookies, caps prompt/output/response size, uses a bounded timeout, and suppresses response body/error details that could contain sensitive information. Provider credentials must be configured in the host's secret manager/environment. No credential is stored in Git.

**Not activated by default.** No key is present, no model is enabled in the catalog, and no worker is started by Mission Control.


## Evidence-gated model selection — 24 November 2026

The model gateway now fails closed unless the catalog contains fresh, explicit evidence for:
- zero EUR token price and no paid fallback;
- provider terms verification with a reference and timestamp;
- remaining free quota, daily and per-minute limits, quota evidence and observation time;
- context window and task capabilities;
- data-class compatibility, requested region and provider data-policy review for non-public data;
- versioned benchmark scores with an evidence reference and timestamp.

Evidence age is bounded by the catalog policy (24 hours by default). Non-public data requires approved provider review and EU or explicitly local execution with data-policy routing. A provider name or an assumed free tier is not evidence. All currently catalogued candidates remain disabled/unavailable and have no verified terms/quota/benchmark evidence; therefore the gateway should return no eligible model until the Owner records fresh proof and explicitly enables a candidate.

The gateway does not probe providers or make network requests. Eight model-gateway regression tests are authored; NOT EXECUTED.


Region claims are now evidence-bearing too: EU routing requires a fresh region-evidence reference and timestamp; local execution requires a fresh local-host evidence reference and timestamp. Boolean flags alone do not establish residency or local execution. A candidate without that evidence is ineligible for non-public data and for explicit EU/LOCAL routing requests.
