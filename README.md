# Whetzy Intelligence (WI)

Local-first, zero-budget-first, controlled-autonomy corporate operating system for Whetzy and independently governed divisions.

## Status
**Executable core and governed runtime — in development, not production-verified.** The repository contains an authenticated task runtime, dependency-aware scheduler, transactional mission dispatch, bounded worker/operations services, Owner lifecycle controls, protected artifacts/context, policy-gated tools, mailbox processing, and Owner-attested recovery for uncertain actions and budget reservations. The host remains PREPARED_NOT_STARTED by default; workers, operations polling and providers remain dormant until explicit Owner activation. This is not a production autonomous company: exact-SHA tests, browser E2E, independent verification of external evidence references, provider cost/invoice metering, full operational round trips and deployment verification remain open. Recovery evidence references are Owner-supplied pointers/attestations; Mission Control does not independently validate the referenced external receipt.

- Budget: EUR 0 initially; no paid fallback without owner approval.
- Owner: final authority for reserved actions.
- WI: permanent council member/adviser, proposed non-custodial treasurer and global director candidate; its director office is contestable.
- External interaction: public observation first; posting, DMs, registration, uploads and invitations are approval-gated.
- Financial: research/backtesting first; real trading disabled.
- Wallets: owner-only custody; agents never receive private keys or signing authority.
- Whetzy and Financial Intelligence are isolated security compartments.

## Current repository evidence

The live-main audit is maintained in [WI W0 live-main reconciliation](docs/WI_W0_LIVE_MAIN_RECONCILIATION_2026-11-30.md), with its [machine-readable snapshot](config/wi_current_main_snapshot_2026-11-30.json). Historical continuation documents and scorecards must not be treated as current acceptance evidence unless their SHA and test execution are refreshed.

## Deployment and operations

For the guided local Windows first run, use `scripts/setup_wi_windows.ps1` (preflight only) and add `-Start` to launch Mission Control. The lower-level `scripts/deploy_local.ps1` remains available for direct launches. Optional private daily backups are prepared by the bootstrap and can be managed through `scripts/backup_local.ps1` and `scripts/register_backup_task.ps1`.

For zero-cost remote Owner access, the selected [Cloudflare Tunnel + Access deployment](docs/WI_DEPLOYMENT_AND_OPERATIONS_RUNBOOK_2026-11-29.md) keeps Mission Control on the Owner's Windows PC, bound only to `127.0.0.1:8765`. The PC must remain online; this is not 24/7 cloud hosting. Render, Railway and Oracle are not current deployment targets. Whetzy GitHub source observation is a separate, disabled-by-default integration; see the [GitHub App read-only credential setup](docs/WI_WHETZY_GITHUB_APP_CREDENTIAL_SETUP.md). The optional FGT-only one-file observation route is `POST /api/whetzy/source-read` and returns 503 until the private reader is explicitly configured.

Windows Cloudflare setup: `scripts/install_cloudflared.ps1` installs the SHA-256-pinned client and verifies Authenticode when present; `scripts/prepare_cloudflare_tunnel.ps1` generates a protected config with origin-side Access JWT validation for the exact application AUD; `scripts/run_cloudflare_tunnel.ps1` validates the config and starts the tunnel only after the Owner attests that the Access policy is active.

- [Private deployment and operations runbook](docs/WI_DEPLOYMENT_AND_OPERATIONS_RUNBOOK_2026-11-29.md) — canonical Windows-local zero-cost deployment, Cloudflare Access/Tunnel, persistence, backups and release gates. Historical Railway/Render sections are superseded by its opening decision record.

## Documentation


### WI OS — Local-First Institutional Operating System

- [WI OS 120-probe system assurance atlas](docs/WI_OS_DEEP_SYSTEM_ASSURANCE_ATLAS_2026-11-29.md)

- [WI OS architecture constitution](docs/WI_OS_MASTER_ARCHITECTURE_AND_ENGINEERING_CONSTITUTION_1_0_2026-11-29.md)
- [WI OS programmes and wave crosswalk](docs/WI_OS_EVOLUTIONARY_PROGRAM_AND_WAVE_CROSSWALK_2026-11-29.md)
- [Local-first, hybrid and offline runbook](docs/WI_OS_LOCAL_FIRST_HYBRID_AND_OFFLINE_OPERATIONS_2026-11-29.md)
- [WI OS master execution prompt](docs/WI_OS_EXECUTION_PROMPT_MASTER_2026-11-29.md)
- WI OS is an evolutionary user-space platform target. It is not a custom Windows kernel, and its programmes do not replace existing acceptance denominators.

- [Documentation index and authority guide](docs/INDEX.md)
- [Current continuation handoff (2026-11-28)](docs/WI_CONTINUATION_STATUS_2026-11-28.md)
- [E2E coverage and looping audit (2026-11-28)](docs/WI_E2E_COVERAGE_AND_LOOP_AUDIT_2026-11-28.md)
- [Local exact-SHA verification runbook](docs/LOCAL_VERIFICATION.md)
- [Scheduler, budget recovery and documentation audit](docs/WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md)

## Autonomous Operations & Research
- [Autonomous Operations Layer](docs/AUTONOMOUS_OPERATIONS_LAYER.md)
- Governed department inventory, cross-functional DAG plans, Venture Foundry stage gates, evidence-first source provenance and independent claim review.
- [Operations Catalog](config/operations_catalog.json) contains Whetzy lesson, interface evolution and revenue-discovery mission templates plus product and institutional asset taxonomy.

## Ten-leap institutional platform extension
- [Ten-leap completion status](docs/TEN_LEAP_STATUS.md) and [machine-readable status](config/ten_leap_status.json): distinguishes implemented foundations from activated capabilities and launch blockers.
- Explicitly provisioned runtime host, empty-by-default runtime principal manifest, independent skill evidence gate and bounded stoppable worker supervisor.
- Versioned learning proposals require two independent reviews and Owner promotion before active memory.
- Public web research desk supports owner-invoked Tavily searches; results are hashed and quarantined until review.
- [Owner activation runbook](docs/OWNER_ACTIVATION_RUNBOOK.md) and [.env.example](.env.example) (empty placeholders only).
- Founder Direct Line: environment-backed bearer authentication, loopback-only owner-to-agent message queue, per-agent conversation threads and profile-to-chat navigation. Messages queue for registered agents; they are not claimed as delivered to active workers.
- Model provider adapters: fixed-host Google Gemini, fixed-loopback Ollama and public-only Tavily search. Provider candidates remain disabled until Owner verifies terms, quota and benchmarks.
- [Free/local provider setup](docs/FREE_AND_LOCAL_PROVIDER_SETUP.md).
- Universal competency gap audit and [AQIL risk competency matrix](config/aqil_risk_competency_matrix.json).
- Offline portfolio concentration/stress analytics and [read-only wallet connection manifest](config/wallet_connection_manifest.json). No wallet is connected; live trading remains disabled.

## Continuous Intelligence & Coordination
- [Coordination layer](docs/CONTINUOUS_INTELLIGENCE_COORDINATION.md)
- Authenticated, compartment-aware agent messaging, priority inboxes, handoffs, decision threads and metadata-only event ledger. The mailbox is attached to the prepared runtime host and has an explicitly Owner-started, bounded processing supervisor; it remains dormant by default.
- [Bounded autonomy policy](config/autonomy_policy.json) and [delegated authority grant schema](config/delegated_authority.schema.json).
- [Ten-leap completion roadmap](docs/WI_TEN_LEAP_COMPLETION_ROADMAP.md).

## Commercial Experiment and Revenue Evidence
- [Commercial evidence ledger contract](docs/COMMERCIAL_EVIDENCE_LEDGER.md)
- Zero-budget experiments, pseudonymous buyer records, consent references, evidence-gated pipeline stages and distinct collected/refunded metrics. No outreach, contracts, invoicing or payments are automated.

## Institutional Asset Registry
- [Registry contract and lifecycle](docs/INSTITUTIONAL_ASSET_REGISTRY.md)
- SQLite-backed inventory for products, services, tools, providers, datasets, technology resources and divisions. Owner-gated lifecycle, metadata hashes, evidence references and append-only lifecycle events. It does not provision or connect assets.

## Persistent runtime mailbox
- [Authenticated agent mailbox contract](docs/AGENT_MAILBOX.md)
- Runtime-host-provisioned durable agent inbox with short-lived session authentication, shared-department routing, idempotent send/reply, claim leases and expiry. Its bounded processing supervisor is attached but dormant until Owner activation; no agents are activated by default.

## Executable Agent Runtime
- [Agent Runtime Execution Kernel](docs/AGENT_RUNTIME_EXECUTION_KERNEL.md)
- [External Model Adapters](docs/EXTERNAL_MODEL_ADAPTERS.md)
- Authenticated short-lived specialist sessions, durable task claims, evidence-gated model selection, content-addressed artifacts and independent acceptance/rejection. Supervisor telemetry failures are isolated from worker outcomes.
- Tool execution remains default-deny and requires an Owner-created exact-scope capability grant.
- Model adapters and agent identities are injected by a trusted host; no providers or agents are activated by default.

## Financial Intelligence & AQIL
- [Digital asset execution and risk charter](docs/AQIL_DIGITAL_ASSET_EXECUTION_AND_RISK_CHARTER.md)
- [AQIL institutional research charter](docs/QUANTITATIVE_INTELLIGENCE_LAB.md)
- [Crypto CFD signal science and validation](docs/CRYPTO_CFD_SIGNAL_SCIENCE.md)
- [Technology intelligence and adaptation doctrine](docs/TECHNOLOGY_INTELLIGENCE_AND_ADAPTATION.md)
- [Local Quantitative Research Workbench](ui/quant-lab.html) — browser-only CSV analysis, chronological baselines and uncalibrated bootstrap scenarios.

## Direct GitHub working agreement
WI development is performed directly in this repository by ChatGPT, without owner local development or another AI coding agent. See [WORKING_AGREEMENT.md](WORKING_AGREEMENT.md).

## Corporate constitution and specifications
- [Complete implementation contract](docs/IMPLEMENTATION_CONTRACT.md)
- [Master blueprint](docs/MASTER_BLUEPRINT.md)
- [Roadmap](docs/ROADMAP.md)
- [Enterprise operating model](docs/ENTERPRISE_OPERATING_MODEL.md)
- [Expansion portfolio and future divisions](docs/EXPANSION_PORTFOLIO_AND_FUTURE_DIVISIONS.md)
- [Agent lifetime career and institutional CV](docs/AGENT_LIFETIME_CAREER_AND_CV.md)
- [Agent capability ecosystem](docs/AGENT_CAPABILITY_ECOSYSTEM.md)
- [Agent directory](docs/AGENT_DIRECTORY.md)

## Global Technology Intelligence & Collective Intelligence
- [Global open-source landscape](docs/WI_GLOBAL_OPEN_SOURCE_LANDSCAPE_2026-11-29.md) — initial source-checked repository shortlist; candidates are not approved dependencies.
- [WI Collective Intelligence Fabric](docs/WI_COLLECTIVE_INTELLIGENCE_FABRIC_2026-11-29.md) — proposed multi-agent institutional cognition architecture, built around existing WI authority and evidence systems.
- [Non-destructive integration blueprint](docs/WI_NON_DESTRUCTIVE_INTEGRATION_BLUEPRINT_2026-11-29.md) — mandatory license, threat-model, sandbox, adapter, migration and rollback workflow.

- [Technology scorecard](docs/WI_TECHNOLOGY_SCORECARD_2026-11-29.json) — unknown scores remain unscored rather than guessed.
- [Global capability matrix](docs/WI_GLOBAL_CAPABILITY_MATRIX_2026-11-29.json) — current WI integration state and capability gaps.
- [Reverse-engineering, license and security reviews](docs/WI_REVERSE_ENGINEERING_REPORT_2026-11-29.md) — scoped findings and limitations.

- [Global open-source discovery wave B](docs/WI_GLOBAL_OPEN_SOURCE_DISCOVERY_WAVE_B_2026-11-29.md) — A2A, MCP, OTel, evaluation, policy, secrets, data, quant, blockchain and ERP candidates.

## Global Data Intelligence

- [GDI master plan](docs/WI_GLOBAL_DATA_INTELLIGENCE_MASTER_PLAN_2026-11-29.md) — global source discovery, rights, ingestion, temporal data, quality and department access.
- [GDI repository audit](docs/WI_GLOBAL_DATA_INTELLIGENCE_AUDIT_2026-11-29.md) — existing code reality, integration gaps and Signal Lab review.
- [GDI source catalog](docs/WI_GLOBAL_DATA_SOURCE_CATALOG_2026-11-29.json) — initial 20-domain discovery inventory; candidates are not authorized or active.
- [Current continuation handoff](docs/WI_CURRENT_CONTINUATION_HANDOFF_2026-11-29.md) — latest work order and release boundary.
