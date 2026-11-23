# Connector Registry
Status: design only; no external service connected.

Lifecycle: proposed → documented → security-reviewed → mock-tested → sandbox-credentialed → read-only-verified → approved limited write (future) → suspended/deprecated.

Manifest includes ID/version/source, official docs/date checked, auth/scopes, data class/retention, read/write capabilities, limits, cost/free-tier, redaction, fixtures/tests, health and owner approvals.

- **GitHub:** read repo metadata, branches, commits, PRs, issues, checks/files. WI feature branches and PRs. Never modify Whetzy by default. Never commit secrets, PII, local DBs or private reports.
- **Railway:** read project/service metadata, deployments/logs where authorized. No deploy/restart/env mutation initially.
- **Cloudflare:** read zones, DNS metadata, analytics/security state where permitted. No DNS writes, WAF edits, Worker deploy, purge or settings changes initially.
- **Ollama:** inspect installed models/infer locally; no automatic pull/delete.
- **OpenCode:** inspect installed version/config/current model catalog; verify docs.
- Later: PostHog, Sentry, Paddle, Search Console, Analytics, Telegram, email; defer until verified free path and clear value.

MCP is a protocol, not a security or zero-cost guarantee. Review provenance, package, transport/auth, tool/write capabilities, filesystem/network, secrets, license/maintenance, prompt injection, cost and retention. Use least privilege; do not install unknown servers globally.

Mocks cover normal/empty/malformed/timeout/rate-limit/unauthorized/server-error. No credentials in fixtures. Live tests need owner-provided credentials and minimum read scopes. Failure reports stale/unavailable. Config presence is not proof of connection.