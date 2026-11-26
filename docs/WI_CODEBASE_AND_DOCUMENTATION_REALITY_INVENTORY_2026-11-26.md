# WI Codebase and Documentation Reality Inventory

**Snapshot date:** 2026-11-26  
**Repository:** `Neopram/whetzy-intelligence` (private)  
**Audit mode:** read-only inspection; this document records repository evidence, not a test pass or acceptance decision.  
**Purpose:** establish what exists in source trees, tests, configuration, agent/skill definitions, documentation and open PRs before authoring the exhaustive closure backlog.

## 1. Immutable repository snapshots

| Snapshot | Ref / SHA | Tree entries | Source files under src/wi | Test files | Docs files | Config files |
|---|---|---:|---:|---:|---:|---:|
| Current default branch | `main` / `bb51d49097b9f0c00734f32b4b05570a9b5349ec` | 223 | 32 | 32 | 67 | 37 |
| WI 2.0 candidate | `program/wi-2.0-master-transformation` / `7977412a1ddf4e96fea48ff9f205f5a9598a6889` | 226 | 31 | 33 | 68 | 37 |
| Detailed continuation branch | `feature/master-continuation-execution-program` / `04554478208b1ef76ea1ebb338fae092082c4ae6` | 512 | 135 | 142 | 125 | 51 |

Tree counts are file-path counts for the named directories; they do not prove that every file contains production functionality. The 135 `src/wi` entries on PR #14 include package entry files as well as implementation modules.

### Important interpretation

- `main` is the current default branch. It is not the same code snapshot as PR #14.
- PR #20 is a documentation/acceptance candidate based on an older `main` base SHA (`3390553a993cfed5b0e81482a9c477b0021bdc23`). Compared with current `main`, its tree lacks four paths and adds seven paths. It must be reconciled before adoption.
- PR #14 is a stacked continuation branch based on the PR #13 lineage. It contains a substantially expanded codebase and test suite, but it is open, draft, unmerged and divergent from current `main`.
- PR #20 does not contain the expanded PR #14 implementation tree. A plan or acceptance registry on #20 must not be mistaken for the code on #14.
- No branch is silently designated as the integrated production baseline by this inventory.

## 2. Current main versus PR #20 candidate

Current `main` commit: `bb51d49097b9f0c00734f32b4b05570a9b5349ec` (2026-11-24T14:03:56Z).

Paths present on current `main` but absent from PR #20 head:
- `config/master_continuation_acceptance.json`
- `docs/MASTER_CONTINUATION_EXECUTION_PROGRAM.md`
- `docs/WI_INSTITUTIONAL_GOVERNANCE_INTEGRATION.md`
- `src/wi/institutional_governance.py`

Paths added on PR #20:
- `config/wi_2_0_transformation_acceptance.json`
- `docs/FOUNDER_OWNED_AUTONOMOUS_WEALTH_ENGINE.md`
- `docs/LOCAL_VERIFICATION.md`
- `docs/WI_2_0_MASTER_TRANSFORMATION.md`
- `scripts/verify_local.py`
- `tests/test_wi_2_0_transformation_acceptance.py`

The additional `scripts/` tree entry is a directory, not an additional source file. The missing four current-main paths are a concrete reconciliation task, not a reason to discard PR #20.

## 3. PR #14 codebase inventory

PR #14 head: `04554478208b1ef76ea1ebb338fae092082c4ae6`. Its recursive tree contains 135 files under `src/wi/`, 142 test files, 125 documentation files, 51 configuration files and seven UI files.

### 3.1 Exact source path inventory — 135 files

The following list is generated from the recursive tree at the pinned PR #14 SHA. Every source path appears exactly once; this list is the authoritative path inventory for this snapshot.

- `src/wi/__init__.py`
- `src/wi/__main__.py`
- `src/wi/academy.py`
- `src/wi/accounting.py`
- `src/wi/accounting_chart_templates.py`
- `src/wi/accounting_controls.py`
- `src/wi/accounting_document_registry.py`
- `src/wi/accounting_period_close.py`
- `src/wi/accounting_policy_registry.py`
- `src/wi/agent_contribution_projection.py`
- `src/wi/agent_economy_policies.py`
- `src/wi/agent_memory.py`
- `src/wi/agent_reward_simulator.py`
- `src/wi/aqil_experiment_registry.py`
- `src/wi/aqil_paper_portfolio.py`
- `src/wi/aqil_research_pipeline.py`
- `src/wi/aqil_risk_governance.py`
- `src/wi/artifact_vault.py`
- `src/wi/asset_development.py`
- `src/wi/asset_lifecycle.py`
- `src/wi/asset_registry.py`
- `src/wi/asset_review.py`
- `src/wi/bootstrap.py`
- `src/wi/business_studio.py`
- `src/wi/career.py`
- `src/wi/cash_flow_forecast.py`
- `src/wi/channel_governance.py`
- `src/wi/cli.py`
- `src/wi/commercial_catalog.py`
- `src/wi/commercial_evidence.py`
- `src/wi/commercial_orders.py`
- `src/wi/commercial_reconciliation.py`
- `src/wi/commercial_service.py`
- `src/wi/commercial_workspace.py`
- `src/wi/competency_audit.py`
- `src/wi/context_registry.py`
- `src/wi/continuity.py`
- `src/wi/contribution_integrity.py`
- `src/wi/coordination.py`
- `src/wi/crypto_cfd_signals.py`
- `src/wi/customer_success.py`
- `src/wi/digital_twin.py`
- `src/wi/evolution_evaluator.py`
- `src/wi/executive_alerts.py`
- `src/wi/executive_authority.py`
- `src/wi/executive_briefing.py`
- `src/wi/executive_telemetry.py`
- `src/wi/experiment_governance.py`
- `src/wi/external_notifications.py`
- `src/wi/external_provider_registry.py`
- `src/wi/financial_operations_workspace.py`
- `src/wi/financial_recovery.py`
- `src/wi/forecast_validation.py`
- `src/wi/founder_portfolio_reconciliation.py`
- `src/wi/founder_portfolio_risk.py`
- `src/wi/founder_portfolio_snapshots.py`
- `src/wi/founder_wealth_boundary.py`
- `src/wi/governance.py`
- `src/wi/institutional.py`
- `src/wi/institutional_governance.py`
- `src/wi/institutional_market_data.py`
- `src/wi/leadership.py`
- `src/wi/learning_memory.py`
- `src/wi/ledger.py`
- `src/wi/mailbox.py`
- `src/wi/mailbox_worker.py`
- `src/wi/marketplace_deliverable_assurance.py`
- `src/wi/marketplace_job_contracts.py`
- `src/wi/merit.py`
- `src/wi/mission_control.py`
- `src/wi/missions.py`
- `src/wi/model_gateway.py`
- `src/wi/model_probes.py`
- `src/wi/operations.py`
- `src/wi/opportunity_registry.py`
- `src/wi/orchestration.py`
- `src/wi/owner_auth.py`
- `src/wi/owner_channel.py`
- `src/wi/owner_coordination_bridge.py`
- `src/wi/pdf_ingestion.py`
- `src/wi/policy.py`
- `src/wi/portfolio_risk.py`
- `src/wi/presence.py`
- `src/wi/process_manager.py`
- `src/wi/profiles.py`
- `src/wi/prototype_dossier.py`
- `src/wi/provider_readiness.py`
- `src/wi/providers.py`
- `src/wi/public_web_research.py`
- `src/wi/pulse.py`
- `src/wi/quant_statistics.py`
- `src/wi/read_only_pilot.py`
- `src/wi/reconciliation.py`
- `src/wi/reflections.py`
- `src/wi/release_readiness.py`
- `src/wi/research_intelligence.py`
- `src/wi/resource_budgets.py`
- `src/wi/resource_telemetry.py`
- `src/wi/revenue_assurance.py`
- `src/wi/review_authorities.py`
- `src/wi/runtime.py`
- `src/wi/runtime_administration.py`
- `src/wi/runtime_host.py`
- `src/wi/runtime_key_rotation.py`
- `src/wi/runtime_operations.py`
- `src/wi/runtime_service_runner.py`
- `src/wi/runtime_supervisor.py`
- `src/wi/runtime_watchdog.py`
- `src/wi/schedule_registry.py`
- `src/wi/scheduler.py`
- `src/wi/signals.py`
- `src/wi/skill_candidates.py`
- `src/wi/subscription_operations.py`
- `src/wi/succession.py`
- `src/wi/tax_obligations.py`
- `src/wi/token_contract_specs.py`
- `src/wi/token_disclosures.py`
- `src/wi/token_paper_market.py`
- `src/wi/token_participation.py`
- `src/wi/token_readiness.py`
- `src/wi/token_readiness_overview.py`
- `src/wi/token_readiness_reviews.py`
- `src/wi/tokenomics_scenarios.py`
- `src/wi/training.py`
- `src/wi/treasury_compartments.py`
- `src/wi/venture.py`
- `src/wi/venture_asset_intake.py`
- `src/wi/venture_studio.py`
- `src/wi/web_research_fetcher.py`
- `src/wi/whetzy_gateway.py`
- `src/wi/whetzy_github_reader.py`
- `src/wi/whetzy_integration_status.py`
- `src/wi/whetzy_stewardship.py`
- `src/wi/windows_dpapi.py`
- `src/wi/worker_supervisor.py`

**Cross-branch name caution:** the earlier grouped notes mentioned `knowledge.py`, `feed_ingestion.py`, `web_ingestion.py`, `model_orchestration.py`, `agent_economy.py` and `token_launch_agent.py`. None of those six paths exists in this PR #14 tree snapshot. They must not be counted as PR #14 source modules; verify their exact origin branch/PR before considering integration.

## 4. Test inventory

PR #14 contains 142 test files. The filenames broadly map to the modules above (for example runtime, scheduler, owner authentication, policy, Mission Control, academy, accounting, commercial orders, AQIL, token readiness and Whetzy integration). The complete path list is available in the same immutable tree snapshot. A matching `test_*.py` file proves only that a test file exists; it does not prove that the tests are adequate, executed, passing, isolated or representative of production behavior.

Required follow-up per test file:
1. Identify test classes and test methods.
2. Map each method to a stable requirement/control ID.
3. Identify mocks, fakes, fixtures, skipped tests and untested branches.
4. Execute the test on the exact candidate commit in the authorized verification phase.
5. Record command, environment, commit SHA, exit code and relevant output.
6. Add integration/E2E/security tests where unit tests do not establish end-to-end behavior.

## 5. Documentation and configuration inventory

PR #14 contains 125 documentation files, 51 configuration/schema files, 12 agent/roster files, 11 skill-system paths and seven UI files. Major documentation families include:
- constitutional/architecture: `WI_*`, `ARCHITECTURE.md`, `MASTER_BLUEPRINT.md`, `IMPLEMENTATION_CONTRACT.md`;
- governance and safety: `CLEARANCE_AND_COMPARTMENTAL_SECURITY.md`, `SECURITY_MODEL.md`, `AGENT_SOCIETY_GOVERNANCE.md`, `TRUSTED_REVIEWER_AND_AUTHORSHIP_AUTHORITIES.md`;
- runtime: `AGENT_RUNTIME_EXECUTION_KERNEL.md`, `RUNTIME_SUPERVISION.md`, `WI_RUNTIME_SCHEDULER.md`, `JARVIS_EXECUTIVE_RUNTIME.md`;
- memory/academy: `HISTORICAL_MEMORY_AND_MODEL_CONTINUITY.md`, `KNOWLEDGE_ACADEMY_AND_LIVE_RESEARCH.md`, `MENTORSHIP_CROSS_DOMAIN_AND_AVATAR_POLICY.md`;
- business: `ASSET_DEVELOPMENT_ENGINE.md`, `VENTURE_ASSET_INTAKE.md`, `COMMERCIAL_*`, `WI_VENTURE_FOUNDRY_AND_REVENUE_DISCOVERY.md`;
- finance/capital: `FINANCIAL_OPERATIONS_ACCOUNTING_CORE.md`, `FINANCIAL_INTELLIGENCE_SUPERDESK.md`, `W8_*`, `W9_*`, `W10_*`, `AQIL_DIGITAL_ASSET_EXECUTION_AND_RISK_CHARTER.md`;
- Whetzy boundary: `WI_WHETZY_*`, `WHETZY_*`;
- execution plans and acceptance: `MASTER_CONTINUATION_EXECUTION_PROGRAM.md`, `WI_TEN_LEAP_COMPLETION_ROADMAP.md`, `WI_V2_IMPLEMENTATION_STATUS.md`, W1–W10 plans, baseline audits and scope-closure documents.

Configuration families include agents/profiles, departments, autonomy and delegated authority, model catalog, skill taxonomy, mentorship, governance, office layout/avatar registry, knowledge sources, provider/market coverage, accounting chart, notifications, wallet connection manifests, Whetzy integration manifests, and acceptance registries. Every config must be schema-validated and its runtime consumer located; a policy file not enforced by code is not an effective control.

## 6. PR workstreams that are not in the PR #14 tree

The following open Draft PRs contain separate work and must be inspected before any integration decision:

- **PR #8** — knowledge/evidence engine: `knowledge.py`, `feed_ingestion.py`, `web_ingestion.py`, policy/schema, safe-feed/web adapters, Mission Control/UI changes and tests. 19 changed paths; GitHub reported non-mergeable at the snapshot.
- **PR #15** — universal model orchestration: `model_orchestration.py`, orchestration policy, docs and unit/policy/E2E tests. 7 paths; sibling workstream based on PR #14.
- **PR #16** — founder wealth / agent economy: `agent_economy.py`, policy template, docs and tests. 5 paths; sibling workstream based on PR #14.
- **PR #17** — token launch market agent: `token_launch_agent.py`, template, docs and tests. 4 paths; stacked on PR #16.
- **PR #18** — Decimal hardening for token launch agent. 2 paths; stacked on PR #17.

These branches are not equivalent to code already integrated into `main` or present in PR #14. Their base/head SHAs, overlap, tests and unique requirements must be reconciled individually.

## 7. Static source spot-checks completed

The following source files were fetched and inspected for structure and explicit behavior markers on PR #14:
- runtime host, runtime, scheduler, Mission Control, owner authentication and policy engine;
- founder wealth boundary and snapshot intake;
- AQIL research pipeline and paper portfolio;
- commercial evidence service and commercial orders;
- accounting, append-only event ledger, token readiness and Whetzy gateway.

Examples of behavior visible in source:
- `runtime.py` contains signed session authority, session/agent revocation, key rotation, artifact storage and task execution/review entry points.
- `scheduler.py` records and leases work and explicitly states it does not itself execute tools or call models.
- `policy.py` disables legacy unauthenticated actor-ID grants/approvals and exposes authenticated grant/approval paths.
- `founder_wealth_boundary.py` explicitly denies unsupported wealth-intelligence actions and keeps live connectors/custody/orders disabled.
- `founder_portfolio_snapshots.py` implements owner-only snapshot metadata/intake and fails closed if no approved encryption provider exists.
- `aqil_research_pipeline.py` records run plans while execution/holdout access remain disabled pending independent gates.
- `aqil_paper_portfolio.py` is explicitly paper-only; market inputs are marked unverified and live execution is disabled.
- `commercial_orders.py` defines quote/order/payment-event/settlement/fulfillment-intent operations; each provider/payment path still requires its own verification.
- `accounting.py` defines a double-entry book, journal posting/reversal, trial balance and verification operations.
- `token_readiness.py` records proposals/dossiers/decisions while issuance, wallets and publication remain disabled.
- `whetzy_gateway.py` exposes owner-controlled read grants, revocation and runtime read authorization.

This spot-check is evidence of real implementation foundations, not proof of end-to-end integration, production readiness or test passage. The next code-audit pass must inspect all 135 source files and their tests, not extrapolate from these samples.

## 8. Complete path catalogue

The exact file-level catalogue for the 125 documentation files, 142 test files, 51 configuration/schema files, agent/roster definitions, system skills and UI files is maintained in [WI Repository Documentation, Test and Configuration Catalogue](WI_REPOSITORY_DOCUMENTATION_TEST_CONFIG_CATALOG_2026-11-26.md). The catalogue is path-exact; semantic review of each entry remains a required audit task.

## 9. Snapshot limitations

- GitHub tree enumeration is a structural inventory, not a full semantic code audit.
- No repository tests were executed in this inventory pass.
- No production service, external provider, wallet, exchange, bank, paid model or customer channel was activated.
- No PR was merged, rebased, force-pushed or closed.
- The separate Whetzy product repository was not accessed.
- All findings must be revalidated against exact current SHAs before implementation or release.
