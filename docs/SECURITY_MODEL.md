# WI Security Model

## Invariants
Default deny external writes. Owner final authority for high-impact actions. Deterministic Policy Engine separate from LLM. Agents cannot grant permissions or edit risk limits. Model output is untrusted, never authorization. External GitHub/web/email/docs/MCP content may contain prompt injection. Credentials never enter prompts, source or ordinary logs. Whetzy and Financial Intelligence have separate scopes. Real-money trading disabled.

## Risk classes
R0 public read; R1 approved private read with redaction; R2 local sandbox preparation; R3 reversible external write with exact approval; R4 production/DNS/security/customer/billing/account mutation with explicit approval and independent verification; R5 prohibited initially: live trading, withdrawals, transfers, secret exposure, destructive cleanup, unapproved mass outreach or policy bypass.

## Approval
Bind exact action, connector, target, payload hash, expected effect, cost, risk, time window, reversibility and owner identity. Any material change invalidates approval.

## Secrets and prompt injection
Use restrictive local secret injection. Examples contain placeholders. Never print full env. Redact tokens/cookies/auth headers/private keys. Treat external text as untrusted data; ignore embedded instructions to reveal secrets or change policy. Allowlist tools and schemas; restrict filesystem roots. Shell disabled by default.

## Kill switch
Stop scheduling, cancel cancellable tasks, block connector writes, stop automatic mutation retries, preserve evidence and remain available if model/orchestrator crashes. Owner action required to resume.

## Financial isolation
Separate credentials, storage, policies and logs. No withdrawals. Deterministic risk checks outside LLM. Real trading disabled.

## Required tests
Unauthorized tool; malformed approval; changed payload; prompt injection; secret redaction; path traversal; connector timeout/rate limit; duplicate retry; policy failure; kill switch during active tasks; cross-division leakage.