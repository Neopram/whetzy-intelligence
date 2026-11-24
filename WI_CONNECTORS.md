# Connectors — Zero-Budget First

Read-only first. Use official APIs, least scopes, secret redaction, quota tracking, timeouts, retries, audit events and independent disable. Verify current free-tier terms; never assume a free tier is permanent. No paid subscription or API spend without owner approval.

Priority 1: GitHub repository/branch/commit/PR/issue/workflow visibility; Railway deployment/service/log visibility; Cloudflare zone/DNS/analytics visibility. No production deploy, variable mutation, DNS or firewall mutation.

Priority 2: Sentry/error monitoring; PostHog/product analytics with privacy controls; uptime checks; scoped DB health; local encrypted backups.

Priority 3: Paddle read-only reporting; email delivery health/drafts; Search Console/Analytics; social analytics/drafts; Telegram owner notifications after secure setup.

Priority 4: Ollama and OpenCode providers. External AI/video/voice only with verified free access or approved budget.

Priority 5: public market data with licensing/delay recorded; exchange public data; broker demo/sandbox after jurisdiction/account review; paper trading only.

Every connector documents ID/version, capabilities, auth/scopes, data classification, timeout/retry, quota, redaction, health, audit schema, failure behavior, disconnect/revoke and mocked tests.

Maintain a free-tier register with provider, feature, plan, limits, verification date, terms URL, privacy notes and uncertainty. Commit placeholders only; ignore local env, tokens, keys, databases and private artifacts. Never ask owner to paste credentials into chat.

Acceptance: minimal scopes; redaction/quota tests; read/write separation; audit events; disconnect test; no side effects in read-only tests; current plan evidence.
