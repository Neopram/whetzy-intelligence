# WI External Model Adapter Contract

The runtime supports optional OpenAI-compatible HTTPS adapters for GroqCloud and OpenRouter. Endpoints are fixed in code; arbitrary host URLs are not accepted. API keys are read from host environment variables and never committed or placed in task payloads.

- GroqCloud: `WI_GROQ_API_KEY`
- OpenRouter: `WI_OPENROUTER_API_KEY`

Both adapters accept PUBLIC data only by default. The host must explicitly set a daily request limit (1–1,000); the runtime enforces a durable SQLite daily request budget per provider. Failed provider attempts consume quota. There is no paid fallback, automatic provider switching, or retry storm. A provider request is made only after ModelGateway confirms enabled status, terms verification, free quota, zero price, task data class, context and benchmark evidence.

The adapter uses HTTPS to fixed provider endpoints, sends no cookies, caps prompt/output/response size, uses a bounded timeout, and suppresses response body/error details that could contain sensitive information. Provider credentials must be configured in the host's secret manager/environment. No credential is stored in Git.

**Not activated by default.** No key is present, no model is enabled in the catalog, and no worker is started by Mission Control.
