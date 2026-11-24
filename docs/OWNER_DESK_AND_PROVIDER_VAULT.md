# Owner Desk, Provider Vault and Universal Integration Panel

## Owner Desk
Single owner interface with global overview, decisions inbox, missions, department dashboards, agent roster, governance, reports, audit explorer, resources, emergency stop and system settings. Provide simple default views and advanced mode for expert controls. Every panel supports drill-down, saved layouts, filters, keyboard navigation, responsive layout and role-aware visibility.

## Universal Provider Vault
Owner can add any provider through a guided connector wizard:
- provider name/category, API base URL, auth scheme, key/token, model or service identifiers, scopes, quota, pricing/free-tier, data residency/classification, timeout and retry policy.
- typed adapter contract, test connection, health status, capability discovery and per-domain allowlist.
- secret entered only in secure UI, sent directly to backend secret vault, encrypted at rest using OS/platform key management; never displayed again or placed in prompts/logs/artifacts.
- support environment/secret references, rotation, revocation, expiry and last-used audit.
- per-agent/per-department grants; deny by default; read/write capabilities separate.
- model gateway and non-model service connectors share a provider registry but have distinct adapters and risk classes.
- OpenAI-compatible APIs are supported as one adapter type, not assumed universal. Custom adapters require schema validation and sandbox tests.

## Cost and consent
Display estimated cost and free quota before activation; block paid use at EUR 0 unless owner explicitly changes budget policy. Distinguish provider advertised limits from verified current account quota. No automatic fallback to paid provider. A provider can be connected but disabled until a permission grant is approved.

## Layout system
Dashboard widgets are declarative and schema-validated. Owners can create, resize, rearrange, duplicate, hide, pin and save layouts per department. Widgets declare data source, freshness, permissions, query budget, empty/error states and drill-down route. No widget may fabricate missing data. Avoid overwhelming default: progressive disclosure, curated role-based defaults, global search and command palette.

## Security
Never ask for API keys in chat or commit them. Never place secret values in URL query strings. Restrict provider egress, redact request/response logs, support connection test without invoking paid endpoints, and provide a kill switch per provider and global. Arbitrary URL entry is a potential SSRF vector: enforce HTTPS, block private/link-local/loopback and cloud metadata IP ranges, revalidate DNS after redirects, restrict ports and require explicit exceptions. Apply outbound allowlists and rate limits. For custom provider plugins, sandbox execution and require code review.


## Direct FGT channel
`src/wi/owner_channel.py` stores a persistent two-way internal inbox: WI/agents can message FGT, and FGT can send instructions or replies to a specific agent, with priority, evidence references and recipient acknowledgements. This is a local storage service, not a live transport: authenticated API, notifications, mobile/desktop delivery, encryption-at-rest and rate limits must be completed before describing it as always-on communication. Message bodies are stored separately from the append-only event ledger; the ledger records metadata only.
