# WI Roadmap

00 Inventory/governance: repo and branch protection, workstation constraints, security, architecture and zero-budget rules. Exit: reviewed design, no secrets/production changes.
01 Core: Python package, config, typed models, migrations, structured logs, safe diagnostics. Exit: deterministic tests; no network by default.
02 Persistence: SQLite/FTS5, artifacts/hashes, sources/evidence. Exit: migration, backup/restore tests.
03 Orchestration: mission/task state machine, bounded queue, checkpoints, cancellation, approvals. Exit: lifecycle/recovery tests.
04 Agent runtime: registry, profiles, grants, OpenCode assets after schema verification, tool sandbox. Exit: default-deny tests.
05 Audit: rubrics, evaluation records, independent review. Exit: author cannot approve own work.
06 Mission Control: local dashboard, roster, mission board, event stream, artifacts, approvals, resource health. Exit: persisted real state, no simulation.
07 GitHub connector: read repo/PR/issues/workflows; branch/PR writes behind approval. Exit: scopes, redaction, audit, revocation.
08 Whetzy intelligence: product, engineering, learning-science workflows; read-only default.
09 Railway/Cloudflare visibility; no deploy/DNS mutation.
10 Growth/creative: research, briefs, campaigns, draft-only publishing; privacy/consent checks.
11 Agent Society: identities, skills, assessments, councils, Foundry, leadership, succession; no self-certification.
12 Financial research: public data/licensing/experiment registry; no credentials or orders.
13 Quant/backtesting: cost-aware, out-of-sample, bias checks; reproducible.
14 Paper trading: simulated portfolio and deterministic risk; no live endpoints.
15 Broker/exchange demo research only; legal/account eligibility, secret isolation and audit.
16 Resource expansion: reassess hardware/revenue; paid options require ROI and owner approval.
17 Live financial governance: design review only; no live activation without separate authorization, legal review, risk validation and independent audit.

Continuous gates: security review, tests, free-tier/resource checks, owner approval for production mutation, preserve Whetzy and user data.
