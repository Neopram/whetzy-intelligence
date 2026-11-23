# Whetzy Intelligence (WI)

Local-first, zero-budget-first, controlled-autonomy corporate operating system for Whetzy and independently governed divisions.

## Status
**Architecture and core prototype — in development.** The repository contains a first executable Python core, read-only Mission Control prototype, versioned agent roster and governance specifications. This is not yet a production autonomous company; agent runtimes, policy enforcement, integrations and notifications are still being built.

- Budget: EUR 0 initially; no paid fallback without owner approval.
- Owner: final authority for reserved actions.
- WI: permanent council member/adviser, proposed non-custodial treasurer and global director candidate; its director office is contestable.
- External interaction: public observation first; posting, DMs, registration, uploads and invitations are approval-gated.
- Financial: research/backtesting first; real trading disabled.
- Wallets: owner-only custody; agents never receive private keys or signing authority.
- Whetzy and Financial Intelligence are isolated security compartments.

## Direct GitHub working agreement
WI development is performed directly in this repository by ChatGPT, without owner local development or another AI coding agent. See [WORKING_AGREEMENT.md](WORKING_AGREEMENT.md).

## Corporate constitution and specifications
- [Complete implementation contract](docs/IMPLEMENTATION_CONTRACT.md)
- [Master blueprint](docs/MASTER_BLUEPRINT.md)
- [Roadmap](docs/ROADMAP.md)
- [Security model](docs/SECURITY_MODEL.md)
- [Clearance and compartmental security](docs/CLEARANCE_AND_COMPARTMENTAL_SECURITY.md)
- [Complete initial agent directory](docs/AGENT_DIRECTORY.md)
- [External AI communities and social operations](docs/EXTERNAL_AI_COMMUNITIES_AND_SOCIAL_OPERATIONS.md)
- [Wallet custody and crypto rewards](docs/WALLET_CUSTODY_AND_CRYPTO_REWARDS.md)
- [WI Treasury and 24/7 owner communication](docs/WI_TREASURY_AND_OWNER_COMMUNICATION.md)
- [Expandable organization and Agent Foundry](docs/EXPANDABLE_ORG_AND_AGENT_FOUNDRY.md)
- [Whetzy autonomy and agent learning](docs/WHETZY_AUTONOMY_AND_AGENT_LEARNING.md)
- [External AI communities and social operations](docs/EXTERNAL_AI_COMMUNITIES_AND_SOCIAL_OPERATIONS.md)
- [Wallet custody and crypto rewards](docs/WALLET_CUSTODY_AND_CRYPTO_REWARDS.md)
- [WI Treasury and 24/7 owner communication](docs/WI_TREASURY_AND_OWNER_COMMUNICATION.md)
- [Expandable organization and Agent Foundry](docs/EXPANDABLE_ORG_AND_AGENT_FOUNDRY.md)
- [Whetzy autonomy and agent learning](docs/WHETZY_AUTONOMY_AND_AGENT_LEARNING.md)
- [Complete initial agent directory](docs/AGENT_DIRECTORY.md)
- [Agent Society governance](docs/AGENT_SOCIETY_GOVERNANCE.md)
- [Leadership competition, including WI Director](docs/LEADERSHIP_COMPETITION.md)
- [Agent psychology and team fit](docs/AGENT_PSYCHOLOGY_AND_TEAM_FIT.md)
- [Historical memory and model continuity](docs/HISTORICAL_MEMORY_AND_MODEL_CONTINUITY.md)
- [Mission Control surfaces](docs/MISSION_CONTROL_AND_PRODUCT_SURFACES.md)
- [Owner Desk and Provider Vault](docs/OWNER_DESK_AND_PROVIDER_VAULT.md)
- [Recreation and free-revenue lab](docs/ENTERTAINMENT_AND_FREE_REVENUE_LAB.md)
- [Repository onboarding and startup](docs/REPOSITORY_ONBOARDING_AND_AUTOSTART.md)
- [Resource and budget governance](docs/RESOURCE_AND_BUDGET_GOVERNANCE.md)
- [Open-source reference review](docs/OPEN_SOURCE_REFERENCE_REVIEW.md)

## Initial executable core
- Deterministic default-deny capability policy engine with exact-scope grants, expiry, quotas and action-bound owner approvals (`src/wi/policy.py`).
- SQLite append-only, hash-chained event ledger.
- Versioned agent operational profiles and idempotent initial roster bootstrap.
- Evidence-aware leadership scorecard.
- Mission lifecycle with exact-action owner approval gate.
- Historical continuity verification.
- Loopback-only, read-only Mission Control prototype.

Profiles and clearance labels do not mean agents are running. The first deterministic policy primitive exists, but production identity authentication, capability-token integration, network connector enforcement and UI administration remain unfinished. Clearance labels alone never grant permissions.

## CI
Standard-library unit tests are authored and GitHub Actions is configured. Actual execution has not been verified because current runs terminate before a runner is assigned. No passing result is claimed.

## Non-negotiable rules
Evidence before claims. Least privilege. No paid services without approval. No secret in prompts/logs/repository. No external publication, account creation, wallet signing, money movement, production deploy or live financial order without exact approval. Preserve the separate Whetzy repository and user data. Never fabricate agent activity, progress or test results.
