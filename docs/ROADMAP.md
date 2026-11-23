# WI Roadmap — Gated Delivery

All work is performed directly in this repository. No local development by the owner and no external AI coding agent is part of the implementation workflow. Main remains protected until acceptance and review.

| Phase | Scope | Exit evidence |
|---|---|---|
| 00 | Constitution, scope, repository safeguards, zero-budget rules | Approved design and safety baseline |
| 01 | SQLite event ledger, versioned agent roster, mission registry, continuity checks | Unit tests, migration and restore tests |
| 02 | Identity, capability grants, owner approvals, global/domain kill switches | Security tests proving default deny and exact-action approval |
| 03 | Mission Control read-only dashboard, events, agent roster, mission board | Browser smoke tests against real persisted state |
| 04 | Agent runtime adapters, startup orientation, bounded scheduler, checkpoints | Runtime contract tests, cancellation and recovery |
| 05 | Agent Society: Academy, skills, profile evidence, competitions, cross-training | Held-out assessments, independent evaluator and audit trail |
| 06 | Council sessions, division chiefs, WI Director election/challenge and succession | Vote/quorum tests, owner ratification and succession simulation |
| 07 | Whetzy Intelligence: product, engineering, learning science, QA, UX | Read-only repository/analytics connectors and reproducible reports |
| 08 | Growth, marketing, content and Creative Studio | Draft-only workflows, rights/privacy checks, approval gates |
| 09 | Financial public-data research and experiment registry | Data licensing/freshness, reproducible research |
| 10 | Quant lab, backtesting and out-of-sample validation | Cost/slippage/funding models and bias tests |
| 11 | Paper trading and deterministic risk engine | No live endpoint; risk and kill-switch tests |
| 12 | Owner Desk and Provider Vault | Encrypted secret handling, adapter contracts, SSRF/egress tests |
| 13 | Capital allocation and reinvestment proposals | Reconciled cash, reserves, fees, taxes and owner approvals |
| 14 | Optional provider integrations and resource expansion | Verified terms, quotas, ROI and owner budget approval |
| 15 | Any production or live financial capability | Separate legal review, security audit and explicit owner authorization |

## Continuous gates
- No paid service or automatic paid fallback at EUR 0 budget.
- No external side effects without exact scoped approval.
- No production deployment, public posting, payments, transfers or live trading by default.
- Whetzy and Financial data/credentials remain isolated.
- Real events only; no simulated progress.
- Agent rankings are context-adjusted and uncertainty-aware.
- Model upgrades must pass historical continuity and regression evaluations.
- No merge until actual CI/test evidence is available. If runners are unavailable, the limitation remains explicit.
