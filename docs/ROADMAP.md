# WI Roadmap — Corporate Civilization, Controlled Delivery

All implementation is performed directly in this repository. Main remains unchanged until acceptance. No local development by the owner and no external AI coding agent is part of the workflow.

| Phase | Scope | Exit evidence |
|---|---|---|
| 00 | Constitution, repository safeguards, zero-budget rules, division isolation | Approved architecture and threat model |
| 01 | Event ledger, agent registry, profile versioning, mission lifecycle | Unit, migration, restore and integrity tests |
| 02 | Clearance engine, compartments, capability tokens, approvals, kill switches | Default-deny security tests and revocation tests |
| 03 | Mission Control, owner inbox, audit timeline, agent activity | UI/browser tests against persisted events |
| 04 | Runtime adapters, startup orientation, bounded scheduler, checkpoints | Runtime contract, pause/resume and crash recovery |
| 05 | Agent Society, operational profiles, Academy, cross-training, competitions | Held-out tests, independent evaluation, appeal process |
| 06 | Councils, leadership contests, WI Director succession, Agent Foundry | Quorum/vote/owner-ratification tests and sandbox pilots |
| 07 | Whetzy agent learner tenant, read-only product connectors and privacy-safe telemetry | No leaderboard contamination, data isolation, reproducible insights |
| 08 | Whetzy bounded operations and controlled product improvements | Change approval, tests, rollback and production safeguards |
| 09 | External AI communities and apps: observation, then staged participation | Terms review, allowlists, prompt-injection and action-approval tests |
| 10 | Creative & Media: cinematic content, video, voice, editing and distribution | Rights, privacy, cost and publishing approvals |
| 11 | Growth, marketing, partnerships, CRM and commercial operations | Draft/review workflows, no spam, outreach approvals |
| 12 | Financial public-data research, market data and research registry | Licensing, freshness and reproducible research |
| 13 | Quant lab, backtesting, out-of-sample and paper trading | Cost/slippage/funding models and deterministic risk tests |
| 14 | Owner Desk, Provider Vault and universal connector catalog | Secret isolation, SSRF/egress, quota and revocation tests |
| 15 | Treasury ledger, reconciliation, reserves and capital allocation | Independent reconciliation; owner-only money movement |
| 16 | Owner-only wallet watch, bounty/reward research and verified receipts | No agent key custody/signing; legal/tax/terms review |
| 17 | Optional provider integration and resource expansion | Verified terms, quota, ROI and explicit owner budget |
| 18 | Any production or live financial capability | Separate legal/security review and explicit owner authorization |

## Continuous gates
- Zero-budget mode means no paid API, subscription, compute, gas, deposit or automatic paid fallback.
- External reading is untrusted input. External writes require scoped permission; sensitive writes require exact owner approval.
- No agent can grant itself clearance, alter policy, hold keys or approve its own high-risk work.
- No production deployment, customer/account mutation, public posting, email/DM/invitation, payments, transfers or live trading by default.
- Agent learner accounts are isolated from real users, public leaderboards, certificates and business analytics.
- Whetzy and Financial data/credentials remain isolated.
- Owner communication is best-effort 24/7 only when runtime and a connected channel are available; critical events are queued and logged.
- Actual events only; no simulated progress.
- Rankings are context-adjusted, uncertainty-aware and based on independent evidence.
- Model upgrades must pass historical continuity and regression evaluation.
- No merge until actual CI/test evidence is available.
