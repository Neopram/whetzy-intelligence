# WI Test Suite Reality Catalogue — 2026-11-26

**Implementation baseline:** `feature/master-continuation-execution-program` at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Method:** fetched each test module from GitHub and counted top-level `def test_...` / `async def test_...` declarations. This is a static inventory, not test execution.

## 1. Inventory totals

- Test files: **142**
- Declared test methods: **1020**
- Conditional platform skip calls observed: **2** in `tests/test_windows_dpapi.py` (Windows-specific DPAPI paths).
- Decorator skip/xfail markers found in the inspected suite: **0**.
- Valid CI executions confirmed by this audit: **0**.
- A declared test method is not a PASS. Mocks, fakes, fixtures and test doubles must be reviewed before treating a test as integration evidence.

## 2. File-by-file test-method count

| Test module | Declared methods |
|---|---:|
| `tests/test_academy.py` | 9 |
| `tests/test_accounting.py` | 14 |
| `tests/test_accounting_chart_templates.py` | 2 |
| `tests/test_accounting_controls.py` | 7 |
| `tests/test_accounting_document_registry.py` | 5 |
| `tests/test_accounting_period_close.py` | 3 |
| `tests/test_accounting_policy_registry.py` | 4 |
| `tests/test_agent_contribution_projection.py` | 2 |
| `tests/test_agent_economy_policies.py` | 2 |
| `tests/test_agent_memory.py` | 16 |
| `tests/test_agent_reward_simulator.py` | 2 |
| `tests/test_aqil_experiment_registry.py` | 4 |
| `tests/test_aqil_paper_portfolio.py` | 5 |
| `tests/test_aqil_research_pipeline.py` | 3 |
| `tests/test_aqil_risk_governance.py` | 5 |
| `tests/test_artifact_vault.py` | 9 |
| `tests/test_asset_development.py` | 5 |
| `tests/test_asset_lifecycle.py` | 6 |
| `tests/test_asset_registry.py` | 9 |
| `tests/test_asset_review.py` | 7 |
| `tests/test_bootstrap.py` | 1 |
| `tests/test_business_intelligence_contracts.py` | 7 |
| `tests/test_business_studio.py` | 3 |
| `tests/test_career.py` | 5 |
| `tests/test_cash_flow_forecast.py` | 3 |
| `tests/test_channel_governance.py` | 7 |
| `tests/test_commercial_catalog.py` | 10 |
| `tests/test_commercial_evidence.py` | 9 |
| `tests/test_commercial_orders.py` | 11 |
| `tests/test_commercial_reconciliation.py` | 9 |
| `tests/test_commercial_service.py` | 6 |
| `tests/test_commercial_workspace.py` | 3 |
| `tests/test_competency_audit.py` | 1 |
| `tests/test_context_registry.py` | 18 |
| `tests/test_continuity.py` | 1 |
| `tests/test_contribution_integrity.py` | 2 |
| `tests/test_coordination.py` | 9 |
| `tests/test_crypto_cfd_signals.py` | 14 |
| `tests/test_customer_success.py` | 10 |
| `tests/test_department_controls.py` | 1 |
| `tests/test_digital_twin.py` | 5 |
| `tests/test_evolution_evaluator.py` | 4 |
| `tests/test_executive_alerts.py` | 6 |
| `tests/test_executive_authority.py` | 7 |
| `tests/test_executive_briefing.py` | 4 |
| `tests/test_executive_telemetry.py` | 3 |
| `tests/test_executive_workspace_ui.py` | 3 |
| `tests/test_experiment_governance.py` | 9 |
| `tests/test_external_notifications.py` | 5 |
| `tests/test_external_provider_registry.py` | 4 |
| `tests/test_financial_operations_workspace.py` | 2 |
| `tests/test_financial_recovery.py` | 4 |
| `tests/test_forecast_validation.py` | 7 |
| `tests/test_founder_portfolio_reconciliation.py` | 6 |
| `tests/test_founder_portfolio_risk.py` | 5 |
| `tests/test_founder_portfolio_snapshots.py` | 5 |
| `tests/test_founder_wealth_boundary.py` | 6 |
| `tests/test_governance.py` | 3 |
| `tests/test_institutional.py` | 10 |
| `tests/test_institutional_governance.py` | 18 |
| `tests/test_learning_memory.py` | 3 |
| `tests/test_ledger.py` | 6 |
| `tests/test_mailbox.py` | 17 |
| `tests/test_mailbox_worker.py` | 3 |
| `tests/test_marketplace_deliverable_assurance.py` | 2 |
| `tests/test_marketplace_job_contracts.py` | 3 |
| `tests/test_master_continuation_acceptance.py` | 14 |
| `tests/test_merit.py` | 4 |
| `tests/test_mission_control.py` | 72 |
| `tests/test_missions.py` | 5 |
| `tests/test_model_gateway.py` | 11 |
| `tests/test_model_probes.py` | 9 |
| `tests/test_office_layout.py` | 5 |
| `tests/test_operations.py` | 3 |
| `tests/test_opportunity_registry.py` | 8 |
| `tests/test_orchestration.py` | 5 |
| `tests/test_org_config.py` | 5 |
| `tests/test_owner_auth.py` | 6 |
| `tests/test_owner_channel.py` | 4 |
| `tests/test_owner_coordination_bridge.py` | 6 |
| `tests/test_pdf_ingestion.py` | 5 |
| `tests/test_policy.py` | 13 |
| `tests/test_portfolio_risk.py` | 3 |
| `tests/test_presence.py` | 4 |
| `tests/test_process_manager.py` | 6 |
| `tests/test_profiles.py` | 6 |
| `tests/test_profiles_leadership.py` | 9 |
| `tests/test_prototype_dossier.py` | 5 |
| `tests/test_provider_readiness.py` | 2 |
| `tests/test_providers.py` | 11 |
| `tests/test_public_web_research.py` | 2 |
| `tests/test_pulse.py` | 3 |
| `tests/test_quant_lab_policy.py` | 7 |
| `tests/test_quant_statistics.py` | 6 |
| `tests/test_read_only_pilot.py` | 6 |
| `tests/test_reconciliation.py` | 4 |
| `tests/test_reflections.py` | 6 |
| `tests/test_release_readiness.py` | 6 |
| `tests/test_research_intelligence.py` | 3 |
| `tests/test_resource_budgets.py` | 22 |
| `tests/test_resource_telemetry.py` | 1 |
| `tests/test_revenue_assurance.py` | 6 |
| `tests/test_review_authorities.py` | 8 |
| `tests/test_runtime.py` | 23 |
| `tests/test_runtime_administration.py` | 6 |
| `tests/test_runtime_host.py` | 20 |
| `tests/test_runtime_key_rotation.py` | 4 |
| `tests/test_runtime_operations.py` | 8 |
| `tests/test_runtime_service_runner.py` | 5 |
| `tests/test_runtime_supervisor.py` | 20 |
| `tests/test_runtime_watchdog.py` | 4 |
| `tests/test_schedule_registry.py` | 17 |
| `tests/test_scheduler.py` | 26 |
| `tests/test_signals.py` | 4 |
| `tests/test_skill_candidates.py` | 6 |
| `tests/test_subscription_operations.py` | 5 |
| `tests/test_succession.py` | 3 |
| `tests/test_tax_obligations.py` | 4 |
| `tests/test_token_contract_specs.py` | 5 |
| `tests/test_token_disclosures.py` | 7 |
| `tests/test_token_paper_market.py` | 8 |
| `tests/test_token_participation.py` | 4 |
| `tests/test_token_readiness.py` | 11 |
| `tests/test_token_readiness_overview.py` | 3 |
| `tests/test_token_readiness_reviews.py` | 6 |
| `tests/test_tokenomics_scenarios.py` | 6 |
| `tests/test_training.py` | 5 |
| `tests/test_treasury_compartments.py` | 5 |
| `tests/test_venture.py` | 3 |
| `tests/test_venture_asset_intake.py` | 4 |
| `tests/test_venture_studio.py` | 3 |
| `tests/test_w10_founder_wealth_http.py` | 4 |
| `tests/test_w10_mission_control_contracts.py` | 4 |
| `tests/test_web_research_fetcher.py` | 4 |
| `tests/test_whetzy_gateway.py` | 17 |
| `tests/test_whetzy_github_reader.py` | 16 |
| `tests/test_whetzy_integration_config.py` | 6 |
| `tests/test_whetzy_integration_status.py` | 6 |
| `tests/test_whetzy_stewardship.py` | 4 |
| `tests/test_windows_dpapi.py` | 7 |
| `tests/test_worker_supervisor.py` | 7 |
| `tests/test_institutional_market_data.py` | 16 |

## 3. Coverage shape and interpretation

### Strongly represented areas
- Runtime state machine, sessions, revocation, scheduling, leases, replay and interruption recovery.
- Default-deny authorization, owner approval, quota/resource budgets, encryption and compartment separation.
- Governance docket/voting and independent review constraints.
- Commercial order evidence, accounting invariants, settlement separation and disabled external payment.
- Whetzy read-only boundary, exact repository/ref restrictions and sensitive-content quarantine.
- Founder Wealth and AQIL explicitly blocked/non-executing states.
- Token readiness, paper market and launch kill switches.

### Underrepresented or absent evidence types
- The large HTTP test module (`test_mission_control.py`) contains 72 methods, but that does not replace browser-level end-to-end testing or route-by-route contract traceability.
- There is no evidence here of tests executed on a trusted CI runner.
- There is no Windows-host run proving DPAPI and service manager behavior on the target platform.
- There is no real external payment/bank/provider, market-data or Whetzy staging integration; those are intentionally disabled and must remain so until authorized.
- A number of tests verify that actions remain disabled, blocked, draft-only or simulation-only. This is correct safety behavior, but it does not mean the underlying external capability is implemented.
- Statistical/quant tests validate helper functions and preregistration rules; they do not prove an end-to-end licensed point-in-time data pipeline or real backtest execution.
- UI tests are mostly source/HTTP contracts; browser accessibility, mobile, concurrency, CSRF/SSRF and complete user journey testing remain separate gates.

## 4. Required next action for every test method

Each method must be mapped to:
1. one or more stable acceptance IDs (CAP/W/G control);
2. source file and symbol under test;
3. expected invariant and negative case;
4. fixture/mocks/stubs and what real dependency they replace;
5. data class and external side-effect profile;
6. exact execution command and environment;
7. result, log, commit SHA and evidence artifact;
8. gaps requiring new tests (property, fuzz, mutation, concurrency, HTTP, browser, migration or platform-specific).

No control becomes PASS solely because one or more test methods exist.
