# Whetzy Intelligence (WI)

Local-first, zero-budget-first, controlled-autonomy operating system for Whetzy and a separately governed Financial Intelligence division.

## Status
**Architecture and Core Prototype — in development.** This branch adds the first executable Python core modules and repository CI definition. Runtime is not yet a complete operating system or production service.

- Budget: EUR 0 initially; no paid fallback without owner approval.
- Autonomy: controlled; external side effects denied by default.
- Current work branch: `architecture/evolution-memory-control-room`.
- Whetzy and Financial Intelligence are separate security domains.
- Financial work begins with research/backtesting/paper simulation; live trading is disabled.

## Direct GitHub working agreement
The owner directed that WI development be performed by ChatGPT directly in this repository, without relying on the owner's local workstation or other AI coding agents. See [WORKING_AGREEMENT.md](WORKING_AGREEMENT.md).

## Core specifications
- [Complete implementation contract](docs/IMPLEMENTATION_CONTRACT.md)
- [Master blueprint](docs/MASTER_BLUEPRINT.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Security model](docs/SECURITY_MODEL.md)
- [Leadership competition, including WI Director](docs/LEADERSHIP_COMPETITION.md)
- [Agent psychology and team fit](docs/AGENT_PSYCHOLOGY_AND_TEAM_FIT.md)
- [Historical memory and model continuity](docs/HISTORICAL_MEMORY_AND_MODEL_CONTINUITY.md)
- [Mission Control surfaces](docs/MISSION_CONTROL_AND_PRODUCT_SURFACES.md)
- [Owner Desk and Provider Vault](docs/OWNER_DESK_AND_PROVIDER_VAULT.md)
- [Recreation and free-revenue lab](docs/ENTERTAINMENT_AND_FREE_REVENUE_LAB.md)
- [Repository onboarding and startup](docs/REPOSITORY_ONBOARDING_AND_AUTOSTART.md)
- [Resource and budget governance](docs/RESOURCE_AND_BUDGET_GOVERNANCE.md)
- [Agent metrics and evaluation](docs/AGENT_METRICS_AND_EVALUATION.md)
- [Open-source reference review](docs/OPEN_SOURCE_REFERENCE_REVIEW.md)
- [Roadmap](docs/ROADMAP.md)
- [ADRs](docs/adr/)

## Initial executable core
- `src/wi/ledger.py`: SQLite append-only, hash-chained event ledger.
- `src/wi/profiles.py`: versioned agent operational profiles; unobserved traits remain UNKNOWN.
- `src/wi/leadership.py`: evidence-aware leadership scorecard with minimum sample/confidence gates and hard disqualifiers.
- `src/wi/missions.py`: mission lifecycle with explicit owner-approval gate.
- `src/wi/continuity.py`: historical chain verification.
- `python -m wi init` and `python -m wi verify-history`.
- `python -m wi.mission_control --data-dir .wi-data` starts a loopback-only, read-only local dashboard on port 8765.

## CI
Standard-library unit tests run through GitHub Actions. A commit is not proof of execution; see Actions for actual workflow results.

## Non-negotiable rules
Evidence before claims. Human authority is final. Least privilege. No paid services without approval. No production deploy, DNS mutation, payment, external publication or live financial order without exact approval. Preserve the separate Whetzy repository and all user data. Never fabricate activity, progress or test results.
