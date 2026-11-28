# WI Source-to-Test File Crosswalk — 2026-11-26

**Baseline:** PR #14 branch `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Method:** exact tree path matching of each `src/wi/*.py` module to `tests/test_<module>.py`, with one explicit combined suite mapping. Counts come from the static test catalogue; not executed.

## Summary

- Source modules: **135**
- Direct same-name test files: **131**
- Combined test mapping: **1** (`leadership.py` → `test_profiles_leadership.py`)
- No matching test file: **3** (`__init__.py`, `__main__.py`, `cli.py`)
- Test method count across the 142 test files: **1,015** (static declarations; NOT EXECUTED).

A same-name test file is only a traceability starting point. It does not prove that every public method, branch, persistence transition, authorization boundary or failure mode is covered.

## Exact module mapping

| Source module | Matching test file | Relation | Declared methods in mapped file |
|---|---|---|---:|
| `src/wi/__init__.py` | — | no matching test file | 0 |
| `src/wi/__main__.py` | — | no matching test file | 0 |
| `src/wi/academy.py` | `tests/test_academy.py` | direct | 9 |
| `src/wi/accounting.py` | `tests/test_accounting.py` | direct | 14 |
| `src/wi/accounting_chart_templates.py` | `tests/test_accounting_chart_templates.py` | direct | 2 |
| `src/wi/accounting_controls.py` | `tests/test_accounting_controls.py` | direct | 7 |
| `src/wi/accounting_document_registry.py` | `tests/test_accounting_document_registry.py` | direct | 5 |
| `src/wi/accounting_period_close.py` | `tests/test_accounting_period_close.py` | direct | 3 |
| `src/wi/accounting_policy_registry.py` | `tests/test_accounting_policy_registry.py` | direct | 4 |
| `src/wi/agent_contribution_projection.py` | `tests/test_agent_contribution_projection.py` | direct | 2 |
| `src/wi/agent_economy_policies.py` | `tests/test_agent_economy_policies.py` | direct | 2 |
| `src/wi/agent_memory.py` | `tests/test_agent_memory.py` | direct | 16 |
| `src/wi/agent_reward_simulator.py` | `tests/test_agent_reward_simulator.py` | direct | 2 |
| `src/wi/aqil_experiment_registry.py` | `tests/test_aqil_experiment_registry.py` | direct | 4 |
| `src/wi/aqil_paper_portfolio.py` | `tests/test_aqil_paper_portfolio.py` | direct | 5 |
| `src/wi/aqil_research_pipeline.py` | `tests/test_aqil_research_pipeline.py` | direct | 3 |
| `src/wi/aqil_risk_governance.py` | `tests/test_aqil_risk_governance.py` | direct | 5 |
| `src/wi/artifact_vault.py` | `tests/test_artifact_vault.py` | direct | 9 |
| `src/wi/asset_development.py` | `tests/test_asset_development.py` | direct | 5 |
| `src/wi/asset_lifecycle.py` | `tests/test_asset_lifecycle.py` | direct | 6 |
| `src/wi/asset_registry.py` | `tests/test_asset_registry.py` | direct | 9 |
| `src/wi/asset_review.py` | `tests/test_asset_review.py` | direct | 7 |
| `src/wi/bootstrap.py` | `tests/test_bootstrap.py` | direct | 1 |
| `src/wi/business_studio.py` | `tests/test_business_studio.py` | direct | 3 |
| `src/wi/career.py` | `tests/test_career.py` | direct | 5 |
| `src/wi/cash_flow_forecast.py` | `tests/test_cash_flow_forecast.py` | direct | 3 |
| `src/wi/channel_governance.py` | `tests/test_channel_governance.py` | direct | 7 |
| `src/wi/cli.py` | — | no matching test file | 0 |
| `src/wi/commercial_catalog.py` | `tests/test_commercial_catalog.py` | direct | 10 |
| `src/wi/commercial_evidence.py` | `tests/test_commercial_evidence.py` | direct | 9 |
| `src/wi/commercial_orders.py` | `tests/test_commercial_orders.py` | direct | 11 |
| `src/wi/commercial_reconciliation.py` | `tests/test_commercial_reconciliation.py` | direct | 9 |
| `src/wi/commercial_service.py` | `tests/test_commercial_service.py` | direct | 6 |
| `src/wi/commercial_workspace.py` | `tests/test_commercial_workspace.py` | direct | 3 |
| `src/wi/competency_audit.py` | `tests/test_competency_audit.py` | direct | 1 |
| `src/wi/context_registry.py` | `tests/test_context_registry.py` | direct | 18 |
| `src/wi/continuity.py` | `tests/test_continuity.py` | direct | 1 |
| `src/wi/contribution_integrity.py` | `tests/test_contribution_integrity.py` | direct | 2 |
| `src/wi/coordination.py` | `tests/test_coordination.py` | direct | 9 |
| `src/wi/crypto_cfd_signals.py` | `tests/test_crypto_cfd_signals.py` | direct | 14 |
| `src/wi/customer_success.py` | `tests/test_customer_success.py` | direct | 10 |
| `src/wi/digital_twin.py` | `tests/test_digital_twin.py` | direct | 5 |
| `src/wi/evolution_evaluator.py` | `tests/test_evolution_evaluator.py` | direct | 4 |
| `src/wi/executive_alerts.py` | `tests/test_executive_alerts.py` | direct | 6 |
| `src/wi/executive_authority.py` | `tests/test_executive_authority.py` | direct | 7 |
| `src/wi/executive_briefing.py` | `tests/test_executive_briefing.py` | direct | 4 |
| `src/wi/executive_telemetry.py` | `tests/test_executive_telemetry.py` | direct | 3 |
| `src/wi/experiment_governance.py` | `tests/test_experiment_governance.py` | direct | 9 |
| `src/wi/external_notifications.py` | `tests/test_external_notifications.py` | direct | 5 |
| `src/wi/external_provider_registry.py` | `tests/test_external_provider_registry.py` | direct | 4 |
| `src/wi/financial_operations_workspace.py` | `tests/test_financial_operations_workspace.py` | direct | 2 |
| `src/wi/financial_recovery.py` | `tests/test_financial_recovery.py` | direct | 4 |
| `src/wi/forecast_validation.py` | `tests/test_forecast_validation.py` | direct | 7 |
| `src/wi/founder_portfolio_reconciliation.py` | `tests/test_founder_portfolio_reconciliation.py` | direct | 6 |
| `src/wi/founder_portfolio_risk.py` | `tests/test_founder_portfolio_risk.py` | direct | 4 |
| `src/wi/founder_portfolio_snapshots.py` | `tests/test_founder_portfolio_snapshots.py` | direct | 5 |
| `src/wi/founder_wealth_boundary.py` | `tests/test_founder_wealth_boundary.py` | direct | 6 |
| `src/wi/governance.py` | `tests/test_governance.py` | direct | 3 |
| `src/wi/institutional.py` | `tests/test_institutional.py` | direct | 10 |
| `src/wi/institutional_governance.py` | `tests/test_institutional_governance.py` | direct | 18 |
| `src/wi/institutional_market_data.py` | `tests/test_institutional_market_data.py` | direct | 4 |
| `src/wi/leadership.py` | `tests/test_profiles_leadership.py` | combined | 9 |
| `src/wi/learning_memory.py` | `tests/test_learning_memory.py` | direct | 3 |
| `src/wi/ledger.py` | `tests/test_ledger.py` | direct | 6 |
| `src/wi/mailbox.py` | `tests/test_mailbox.py` | direct | 17 |
| `src/wi/mailbox_worker.py` | `tests/test_mailbox_worker.py` | direct | 3 |
| `src/wi/marketplace_deliverable_assurance.py` | `tests/test_marketplace_deliverable_assurance.py` | direct | 2 |
| `src/wi/marketplace_job_contracts.py` | `tests/test_marketplace_job_contracts.py` | direct | 3 |
| `src/wi/merit.py` | `tests/test_merit.py` | direct | 4 |
| `src/wi/mission_control.py` | `tests/test_mission_control.py` | direct | 72 |
| `src/wi/missions.py` | `tests/test_missions.py` | direct | 5 |
| `src/wi/model_gateway.py` | `tests/test_model_gateway.py` | direct | 11 |
| `src/wi/model_probes.py` | `tests/test_model_probes.py` | direct | 9 |
| `src/wi/operations.py` | `tests/test_operations.py` | direct | 3 |
| `src/wi/opportunity_registry.py` | `tests/test_opportunity_registry.py` | direct | 8 |
| `src/wi/orchestration.py` | `tests/test_orchestration.py` | direct | 5 |
| `src/wi/owner_auth.py` | `tests/test_owner_auth.py` | direct | 6 |
| `src/wi/owner_channel.py` | `tests/test_owner_channel.py` | direct | 4 |
| `src/wi/owner_coordination_bridge.py` | `tests/test_owner_coordination_bridge.py` | direct | 6 |
| `src/wi/pdf_ingestion.py` | `tests/test_pdf_ingestion.py` | direct | 5 |
| `src/wi/policy.py` | `tests/test_policy.py` | direct | 13 |
| `src/wi/portfolio_risk.py` | `tests/test_portfolio_risk.py` | direct | 3 |
| `src/wi/presence.py` | `tests/test_presence.py` | direct | 4 |
| `src/wi/process_manager.py` | `tests/test_process_manager.py` | direct | 6 |
| `src/wi/profiles.py` | `tests/test_profiles.py` | direct | 6 |
| `src/wi/prototype_dossier.py` | `tests/test_prototype_dossier.py` | direct | 5 |
| `src/wi/provider_readiness.py` | `tests/test_provider_readiness.py` | direct | 2 |
| `src/wi/providers.py` | `tests/test_providers.py` | direct | 11 |
| `src/wi/public_web_research.py` | `tests/test_public_web_research.py` | direct | 2 |
| `src/wi/pulse.py` | `tests/test_pulse.py` | direct | 3 |
| `src/wi/quant_statistics.py` | `tests/test_quant_statistics.py` | direct | 6 |
| `src/wi/read_only_pilot.py` | `tests/test_read_only_pilot.py` | direct | 6 |
| `src/wi/reconciliation.py` | `tests/test_reconciliation.py` | direct | 9 |
| `src/wi/reflections.py` | `tests/test_reflections.py` | direct | 4 |
| `src/wi/release_readiness.py` | `tests/test_release_readiness.py` | direct | 6 |
| `src/wi/research_intelligence.py` | `tests/test_research_intelligence.py` | direct | 3 |
| `src/wi/resource_budgets.py` | `tests/test_resource_budgets.py` | direct | 22 |
| `src/wi/resource_telemetry.py` | `tests/test_resource_telemetry.py` | direct | 1 |
| `src/wi/revenue_assurance.py` | `tests/test_revenue_assurance.py` | direct | 6 |
| `src/wi/review_authorities.py` | `tests/test_review_authorities.py` | direct | 8 |
| `src/wi/runtime.py` | `tests/test_runtime.py` | direct | 23 |
| `src/wi/runtime_administration.py` | `tests/test_runtime_administration.py` | direct | 6 |
| `src/wi/runtime_host.py` | `tests/test_runtime_host.py` | direct | 20 |
| `src/wi/runtime_key_rotation.py` | `tests/test_runtime_key_rotation.py` | direct | 4 |
| `src/wi/runtime_operations.py` | `tests/test_runtime_operations.py` | direct | 8 |
| `src/wi/runtime_service_runner.py` | `tests/test_runtime_service_runner.py` | direct | 5 |
| `src/wi/runtime_supervisor.py` | `tests/test_runtime_supervisor.py` | direct | 20 |
| `src/wi/runtime_watchdog.py` | `tests/test_runtime_watchdog.py` | direct | 4 |
| `src/wi/schedule_registry.py` | `tests/test_schedule_registry.py` | direct | 17 |
| `src/wi/scheduler.py` | `tests/test_scheduler.py` | direct | 26 |
| `src/wi/signals.py` | `tests/test_signals.py` | direct | 4 |
| `src/wi/skill_candidates.py` | `tests/test_skill_candidates.py` | direct | 6 |
| `src/wi/subscription_operations.py` | `tests/test_subscription_operations.py` | direct | 5 |
| `src/wi/succession.py` | `tests/test_succession.py` | direct | 3 |
| `src/wi/tax_obligations.py` | `tests/test_tax_obligations.py` | direct | 4 |
| `src/wi/token_contract_specs.py` | `tests/test_token_contract_specs.py` | direct | 5 |
| `src/wi/token_disclosures.py` | `tests/test_token_disclosures.py` | direct | 7 |
| `src/wi/token_paper_market.py` | `tests/test_token_paper_market.py` | direct | 8 |
| `src/wi/token_participation.py` | `tests/test_token_participation.py` | direct | 4 |
| `src/wi/token_readiness.py` | `tests/test_token_readiness.py` | direct | 11 |
| `src/wi/token_readiness_overview.py` | `tests/test_token_readiness_overview.py` | direct | 3 |
| `src/wi/token_readiness_reviews.py` | `tests/test_token_readiness_reviews.py` | direct | 6 |
| `src/wi/tokenomics_scenarios.py` | `tests/test_tokenomics_scenarios.py` | direct | 6 |
| `src/wi/training.py` | `tests/test_training.py` | direct | 5 |
| `src/wi/treasury_compartments.py` | `tests/test_treasury_compartments.py` | direct | 5 |
| `src/wi/venture.py` | `tests/test_venture.py` | direct | 3 |
| `src/wi/venture_asset_intake.py` | `tests/test_venture_asset_intake.py` | direct | 4 |
| `src/wi/venture_studio.py` | `tests/test_venture_studio.py` | direct | 3 |
| `src/wi/web_research_fetcher.py` | `tests/test_web_research_fetcher.py` | direct | 4 |
| `src/wi/whetzy_gateway.py` | `tests/test_whetzy_gateway.py` | direct | 17 |
| `src/wi/whetzy_github_reader.py` | `tests/test_whetzy_github_reader.py` | direct | 16 |
| `src/wi/whetzy_integration_status.py` | `tests/test_whetzy_integration_status.py` | direct | 6 |
| `src/wi/whetzy_stewardship.py` | `tests/test_whetzy_stewardship.py` | direct | 4 |
| `src/wi/windows_dpapi.py` | `tests/test_windows_dpapi.py` | direct | 7 |
| `src/wi/worker_supervisor.py` | `tests/test_worker_supervisor.py` | direct | 16 |

## Required additions

1. Add CLI tests for `wi init`, `verify-history`, invalid command, non-default data directory, corrupt ledger and exit codes.
2. Add `python -m wi` / installed console-script smoke tests so the package entry point is verified.
3. Treat `__init__.py` as package metadata unless behavior is added; no dedicated test may be needed.
4. For every direct mapping, build method-to-requirement and method-to-source-symbol coverage, including negative/abuse cases.
5. For cross-cutting modules, map every dependent acceptance ID, not only the nearest filename.
6. Execute on a pinned SHA and preserve raw output before promoting any test/control to PASS.

## Status

`FILE_LEVEL_MAPPING = PARTIAL`  
`METHOD_TO_REQUIREMENT_MAPPING = NOT_COMPLETED`  
`TEST_EXECUTION = NOT_PERFORMED`  
`VERIFIED_MODULES = 0`
