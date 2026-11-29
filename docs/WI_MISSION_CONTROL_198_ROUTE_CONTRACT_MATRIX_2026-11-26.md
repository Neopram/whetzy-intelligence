# WI Mission Control — 198-Route HTTP Contract Matrix
**Snapshot date:** 2026-11-26  
**Repository:** `Neopram/whetzy-intelligence`  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Pinned implementation head:** `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI consumer blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`  
**Source inventory blob:** `67c695f089bc11eaebaece196add33ace74137fa`

## 1. Purpose and evidence rule

This file is a route-complete **traceability baseline**, not a claim that the HTTP surface is verified. It enumerates every method/path-pattern pair from the route inventory and adds a conservative namespace-level authorization classification plus literal UI/test references. A path literal in a test or UI file is only a trace candidate: it does not prove that the route was called, that the assertion is meaningful, or that a request/response contract passed.

The source file's inspected blob is unchanged from the earlier authorization review. Current implementation head includes the W1 profile/bootstrap changes but did not change Mission Control source or its HTTP tests.

## 2. Inventory totals and static trace

| Measure | Count | Interpretation |
|---|---:|---|
| Unique method + path patterns | 198 | Exact rows below |
| GET | 113 | Read routes |
| POST | 85 | Mutation/command routes |
| Route rows with UI path-literal candidate | 106 | Literal overlap only |
| Route rows with HTTP-test path-literal candidate | 119 | Literal overlap only |
| GET routes covered by common Owner pre-guard | 24 | Exact set/prefix match in do_GET; execution unverified |
| Public local health projection | 1 | Deliberate allowlist; must remain minimal |

## 3. Shared guard contracts found in source

### GET

Before dispatch, the handler checks loopback Host. The common Owner-only pre-guard covers:
- Prefixes: `/api/whetzy/`, `/api/institution/`, `/api/operations/`, `/api/research/`, `/api/runtime/`.
- Exact paths: the set extracted from `owner_only_paths` in the pinned source (including institution/operations/research/provider/academy/wallet/learning/coordination/runtime summaries, office layout, presence, events, agents, tasks and missions).
- Event detail: `/api/agents/{id}/events` pattern (prefix + suffix condition).

For those common-guard paths the source sends 401 when Owner authentication is missing/invalid and 403 when a verified principal is not role OWNER. This is source evidence only. The test `test_sensitive_read_apis_require_owner_and_deny_agent_principals` lists 23 sensitive paths and asserts anonymous 401 / Agent 403 / Owner 200, but it has not been executed in this session.

`GET /api/health` is intentionally outside that Owner-only set. The current projection is limited to service, controlled-local status, owner mutation policy, history-chain validity/event count, runtime not started and external connectors disabled. It must not expose task payloads, private event payloads, raw errors, approval references, secret-bearing paths or research/business records.

Other `/api/owner/` and `/api/agent/` GET paths are classified per route namespace in the matrix. Their route blocks and downstream service calls still need individual principal, role, compartment and service-capability review. Do not treat namespace naming alone as authorization proof.

### POST

Every POST first checks loopback Host and requires an `Origin` header. The source requires `http`, exact Host/netloc match and empty path/query/fragment/userinfo/password; absent or cross-origin Origin returns 403. Origin is a CSRF/browser-origin signal, **not authentication** and not a control against arbitrary local processes.

After that common gate, each POST route has its own branch. `/api/owner/` rows are classified Owner-route-specific; `/api/agent/` rows Agent-route-specific; other rows require explicit branch-level mapping. Some source branches require constitutional Owner identity `role=OWNER` and `actor_id=FGT`; others require role AGENT plus service-level qualification. The matrix deliberately does not infer a uniform permission level from the path prefix.

## 4. Row-level route matrix

**Column meanings**
- **Guard family:** source-derived common gate or conservative namespace classification; not a certification.
- **UI literal:** matching path literal occurs in `ui/app.js`; candidate consumer only.
- **Test literal:** matching path literal occurs inside one or more `test_*` functions in `tests/test_mission_control.py`; test names are listed, but no execution is claimed.
- **Remaining contract:** every row still needs exact schema, actor/capability/compartment, data class, service attachment, transaction/idempotency, audit, response/error and direct/indirect test mapping.

| # | Method | Route pattern | Source line candidate | Guard family | UI literal | Test literal / candidate |
|---:|---|---|---:|---|---|---|
| 1 | GET | `/api/health` | 141 | PUBLIC_LOCAL_ALLOWLIST | yes | test_health_reports_controlled_local_runtime_state, test_non_loopback_host_header_is_rejected |
| 2 | GET | `/api/whetzy/` | 128,146,147 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_whetzy_stewardship_endpoints_are_read_only_and_empty_by_default, test_whetzy_integration_status_http_endpoint_is_read_only_and_truthful, test_whetzy_integration_status_http_route_does_not_require_stewardship_store |
| 3 | GET | `/api/whetzy/integration-status` | 147 | OWNER_PRE_GUARD | no | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_whetzy_integration_status_http_endpoint_is_read_only_and_truthful, test_whetzy_integration_status_http_route_does_not_require_stewardship_store |
| 4 | GET | `/api/whetzy/summary` | 151 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_whetzy_stewardship_endpoints_are_read_only_and_empty_by_default |
| 5 | GET | `/api/whetzy/proposals` | 153 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_whetzy_stewardship_endpoints_are_read_only_and_empty_by_default |
| 6 | GET | `/api/institution/roadmap` | 157 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals |
| 7 | GET | `/api/institution/departments` | 161 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_operations_and_research_read_only_endpoints |
| 8 | GET | `/api/operations/plans` | 163 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_operations_and_research_read_only_endpoints |
| 9 | GET | `/api/ventures` | 165 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_operations_and_research_read_only_endpoints |
| 10 | GET | `/api/research/summary` | 167 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_operations_and_research_read_only_endpoints |
| 11 | GET | `/api/research/providers/status` | 169 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals |
| 12 | GET | `/api/providers/status` | 171 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals |
| 13 | GET | `/api/academy/competency-audit` | 173 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals |
| 14 | GET | `/api/wallet/readiness` | 175 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals |
| 15 | GET | `/api/learning/summary` | 179 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_learning_memory_summary_endpoint |
| 16 | GET | `/api/agent/academy/curricula` | 181,192 | AGENT_ROUTE_SPECIFIC | no | test_academy_curriculum_enrollment_and_progress_are_session_bound |
| 17 | GET | `/api/agent/academy/certifications` | 181,193 | AGENT_ROUTE_SPECIFIC | no | none |
| 18 | GET | `/api/agent/memory` | 200 | AGENT_ROUTE_SPECIFIC | no | test_owner_memory_index_review_and_agent_retrieval_http |
| 19 | GET | `/api/owner/memory/summary` | 230,250 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_and_evolution_projections_are_owner_authenticated |
| 20 | GET | `/api/owner/memory/records` | 230,254,262 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_index_review_and_agent_retrieval_http, test_owner_memory_and_evolution_projections_are_owner_authenticated |
| 21 | GET | `/api/owner/memory/review-queue` | 230,258 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_index_review_and_agent_retrieval_http |
| 22 | GET | `/api/owner/memory/records/` | 230,254,262 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_index_review_and_agent_retrieval_http, test_owner_memory_and_evolution_projections_are_owner_authenticated |
| 23 | GET | `/api/owner/profiles` | 274 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_and_evolution_projections_are_owner_authenticated |
| 24 | GET | `/api/owner/skill-candidates` | 279,283,286 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_and_evolution_projections_are_owner_authenticated, test_agent_skill_candidate_submission_is_session_bound |
| 25 | GET | `/api/owner/skill-candidates/` | 279,283,286 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_and_evolution_projections_are_owner_authenticated, test_agent_skill_candidate_submission_is_session_bound |
| 26 | GET | `/api/owner/academy/` | 237,289,292 | OWNER_ROUTE_SPECIFIC | yes | test_academy_curriculum_enrollment_and_progress_are_session_bound, test_bootstrap_bearer_cannot_authenticate_protected_owner_read |
| 27 | GET | `/api/owner/academy/summary` | 292 | OWNER_ROUTE_SPECIFIC | yes | test_academy_curriculum_enrollment_and_progress_are_session_bound, test_bootstrap_bearer_cannot_authenticate_protected_owner_read |
| 28 | GET | `/api/owner/academy/curricula` | 293,2509,3270 | OWNER_ROUTE_SPECIFIC | yes | none |
| 29 | GET | `/api/owner/academy/enrollments` | 294 | OWNER_ROUTE_SPECIFIC | yes | test_academy_curriculum_enrollment_and_progress_are_session_bound |
| 30 | GET | `/api/owner/academy/assessments` | 295 | OWNER_ROUTE_SPECIFIC | yes | none |
| 31 | GET | `/api/owner/academy/certifications` | 296 | OWNER_ROUTE_SPECIFIC | yes | none |
| 32 | GET | `/api/owner/academy/mentorships` | 297 | OWNER_ROUTE_SPECIFIC | yes | none |
| 33 | GET | `/api/owner/academy/promotions` | 298 | OWNER_ROUTE_SPECIFIC | yes | none |
| 34 | GET | `/api/owner/academy/succession-roles` | 237,299 | OWNER_ROUTE_SPECIFIC | yes | none |
| 35 | GET | `/api/owner/evolution/evaluator` | 302 | OWNER_ROUTE_SPECIFIC | yes | test_evolution_evaluator_status_is_owner_only_and_execution_fails_closed |
| 36 | GET | `/api/owner/evolution/evaluations` | 306 | OWNER_ROUTE_SPECIFIC | yes | none |
| 37 | GET | `/api/owner/reflections` | 310,314,317 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_and_evolution_projections_are_owner_authenticated |
| 38 | GET | `/api/owner/reflections/` | 310,314,317 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_and_evolution_projections_are_owner_authenticated |
| 39 | GET | `/api/coordination/summary` | 326 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_coordination_summary_reports_transport_not_attached |
| 40 | GET | `/api/owner/research/searches` | 328,333,337 | OWNER_ROUTE_SPECIFIC | no | none |
| 41 | GET | `/api/owner/research/searches/` | 328,333,337 | OWNER_ROUTE_SPECIFIC | no | none |
| 42 | GET | `/api/owner/models/evidence/` | 339,350,1410 | OWNER_ROUTE_SPECIFIC | no | test_owner_model_probe_archives_snapshot_and_exposes_integrity_checked_evidence |
| 43 | GET | `/api/owner/runtime/retention-preview` | 352 | OWNER_ROUTE_SPECIFIC | no | test_owner_retention_preview_endpoint_is_read_only_and_authenticated |
| 44 | GET | `/api/owner/runtime/service-status` | 374 | OWNER_ROUTE_SPECIFIC | no | test_owner_service_status_endpoint_is_read_only_and_authenticated |
| 45 | GET | `/api/owner/business-studio/channels` | 416,3034 | OWNER_ROUTE_SPECIFIC | yes | none |
| 46 | GET | `/api/owner/business-studio/offers` | 438,3062 | OWNER_ROUTE_SPECIFIC | yes | none |
| 47 | GET | `/api/owner/business-studio/assurance` | 460,2896 | OWNER_ROUTE_SPECIFIC | no | test_deliverable_assurance_inventory_is_owner_only_and_submission_fails_closed |
| 48 | GET | `/api/owner/business-studio/jobs` | 481,2919 | OWNER_ROUTE_SPECIFIC | yes | test_marketplace_job_contract_is_zero_budget_and_not_activated |
| 49 | GET | `/api/owner/finance/recovery` | 551,568,2657 | OWNER_ROUTE_SPECIFIC | yes | test_financial_recovery_status_exposes_encryption_and_restore_boundaries |
| 50 | GET | `/api/owner/finance/recovery/retention-preview` | 568 | OWNER_ROUTE_SPECIFIC | no | none |
| 51 | GET | `/api/owner/finance/period-close` | 585,604,615 | OWNER_ROUTE_SPECIFIC | yes | test_period_close_requires_agent_review_and_fgt_final_lock, test_period_close_packages_are_fgt_only_and_not_auto_approved |
| 52 | GET | `/api/owner/finance/period-close/` | 585,604,615 | OWNER_ROUTE_SPECIFIC | yes | test_period_close_requires_agent_review_and_fgt_final_lock, test_period_close_packages_are_fgt_only_and_not_auto_approved |
| 53 | GET | `/api/owner/finance/tax-obligations` | 620,2692 | OWNER_ROUTE_SPECIFIC | yes | test_tax_obligations_inventory_is_fgt_only_and_unassessed |
| 54 | GET | `/api/owner/finance/treasury-compartments` | 642,2725 | OWNER_ROUTE_SPECIFIC | yes | test_treasury_compartment_inventory_is_fgt_only_and_non_executable |
| 55 | GET | `/api/owner/finance/operations` | 664 | OWNER_ROUTE_SPECIFIC | no | test_financial_operations_overview_is_fgt_only_read_only_and_truthful |
| 56 | GET | `/api/owner/finance/documents` | 685,2778 | OWNER_ROUTE_SPECIFIC | yes | test_accounting_document_evidence_requires_agent_review_and_fgt_approval |
| 57 | GET | `/api/owner/finance/accounting-controls` | 703,2749 | OWNER_ROUTE_SPECIFIC | yes | test_opening_balance_lifecycle_is_reviewed_idempotent_and_fgt_posted |
| 58 | GET | `/api/owner/finance/chart-templates` | 724,2803 | OWNER_ROUTE_SPECIFIC | yes | test_chart_template_requires_policy_and_review_and_does_not_seed_accounts, test_opening_balance_lifecycle_is_reviewed_idempotent_and_fgt_posted |
| 59 | GET | `/api/owner/finance/accounting-policies` | 742,2821 | OWNER_ROUTE_SPECIFIC | yes | test_chart_template_requires_policy_and_review_and_does_not_seed_accounts, test_opening_balance_lifecycle_is_reviewed_idempotent_and_fgt_posted, test_accounting_policy_requires_independent_review_and_fgt_approval |
| 60 | GET | `/api/owner/economy/policies` | 760 | OWNER_ROUTE_SPECIFIC | yes | test_economy_policy_requires_fgt_approval_and_simulates_without_award |
| 61 | GET | `/api/owner/economy/governance` | 782 | OWNER_ROUTE_SPECIFIC | yes | test_agent_dao_governance_inventory_is_owner_only_and_preserves_fgt_authority |
| 62 | GET | `/api/owner/economy/integrity` | 802 | OWNER_ROUTE_SPECIFIC | no | test_contribution_integrity_signals_are_owner_only_and_non_automatic |
| 63 | GET | `/api/owner/economy/contributions` | 823 | OWNER_ROUTE_SPECIFIC | no | test_agent_contribution_projection_is_owner_only_and_non_financial |
| 64 | GET | `/api/owner/token-readiness/paper-markets` | 846,2564 | OWNER_ROUTE_SPECIFIC | no | none |
| 65 | GET | `/api/owner/token-readiness/participation` | 872 | OWNER_ROUTE_SPECIFIC | no | test_token_participation_http_is_voluntary_revocable_and_no_entitlement |
| 66 | GET | `/api/owner/token-readiness/reviews` | 896 | OWNER_ROUTE_SPECIFIC | no | test_token_readiness_review_http_requires_qualified_agent_and_is_not_clearance |
| 67 | GET | `/api/owner/aqil/risk-governance` | 921 | OWNER_ROUTE_SPECIFIC | no | none |
| 68 | GET | `/api/owner/aqil/paper-portfolios` | 942,1782 | OWNER_ROUTE_SPECIFIC | no | none |
| 69 | GET | `/api/owner/aqil/research-runs` | 963,1817 | OWNER_ROUTE_SPECIFIC | no | none |
| 70 | GET | `/api/owner/aqil/experiments` | 984,1842 | OWNER_ROUTE_SPECIFIC | no | none |
| 71 | GET | `/api/owner/aqil/market-data/catalog` | 1005 | OWNER_ROUTE_SPECIFIC | no | none |
| 72 | GET | `/api/owner/wealth/boundary` | 1026 | OWNER_ROUTE_SPECIFIC | no | none |
| 73 | GET | `/api/owner/wealth/snapshots` | 1043,1960 | OWNER_ROUTE_SPECIFIC | no | none |
| 74 | GET | `/api/owner/wealth/reconciliations` | 1064,1933 | OWNER_ROUTE_SPECIFIC | no | none |
| 75 | GET | `/api/owner/token-readiness/overview` | 1085 | OWNER_ROUTE_SPECIFIC | yes | none |
| 76 | GET | `/api/owner/token-readiness/disclosures` | 1102,2537,2551 | OWNER_ROUTE_SPECIFIC | yes | none |
| 77 | GET | `/api/owner/token-readiness/contract-specs` | 1124,2578 | OWNER_ROUTE_SPECIFIC | yes | test_token_contract_spec_http_is_fgt_only_and_not_deployed |
| 78 | GET | `/api/owner/token-readiness/tokenomics-scenarios` | 1148,2593 | OWNER_ROUTE_SPECIFIC | yes | test_tokenomics_scenario_http_is_fgt_only_and_decimal |
| 79 | GET | `/api/owner/token-readiness/issuer-dossiers` | 1173,2607 | OWNER_ROUTE_SPECIFIC | yes | test_token_issuer_dossier_http_keeps_whetzy_and_agents_excluded |
| 80 | GET | `/api/owner/token-readiness/legal-dossiers` | 1199,2622 | OWNER_ROUTE_SPECIFIC | yes | test_token_legal_dossier_http_is_owner_gated_and_unassessed |
| 81 | GET | `/api/owner/token-readiness/proposals` | 1223,2637 | OWNER_ROUTE_SPECIFIC | yes | test_token_readiness_charter_http_is_fgt_only_and_no_launch |
| 82 | GET | `/api/owner/business-studio/workspace` | 1245 | OWNER_ROUTE_SPECIFIC | no | test_business_studio_workspace_endpoint_is_owner_only_and_read_only |
| 83 | GET | `/api/owner/commercial/workspace` | 1266 | OWNER_ROUTE_SPECIFIC | no | test_commercial_workspace_endpoint_is_owner_only_and_read_only |
| 84 | GET | `/api/owner/pilots` | 1287,1306,1317 | OWNER_ROUTE_SPECIFIC | no | test_read_only_pilot_inventory_and_detail_are_owner_only |
| 85 | GET | `/api/owner/pilots/` | 1287,1306,1317 | OWNER_ROUTE_SPECIFIC | no | test_read_only_pilot_inventory_and_detail_are_owner_only |
| 86 | GET | `/api/owner/models/policy-evidence` | 1326,1347,1358 | OWNER_ROUTE_SPECIFIC | no | test_model_policy_evidence_inventory_is_owner_only_and_read_only |
| 87 | GET | `/api/owner/models/policy-evidence/` | 1326,1347,1358 | OWNER_ROUTE_SPECIFIC | no | test_model_policy_evidence_inventory_is_owner_only_and_read_only |
| 88 | GET | `/api/agent/mailbox/inbox` | 1360,1370 | AGENT_ROUTE_SPECIFIC | no | test_agent_mailbox_http_send_inbox_outbox_and_owner_oversight |
| 89 | GET | `/api/owner/resource-budgets/alerts` | 1378 | OWNER_ROUTE_SPECIFIC | no | test_owner_resource_budget_alert_policy_and_evaluation_http |
| 90 | GET | `/api/owner/resource-budgets/summary` | 1397 | OWNER_ROUTE_SPECIFIC | no | test_owner_resource_budget_summary_http_is_authenticated_and_aggregated |
| 91 | GET | `/api/owner/models/evidence` | 339,350,1410 | OWNER_ROUTE_SPECIFIC | no | test_owner_model_probe_archives_snapshot_and_exposes_integrity_checked_evidence |
| 92 | GET | `/api/owner/mailbox/outbox` | 1422 | OWNER_ROUTE_SPECIFIC | no | test_agent_mailbox_http_send_inbox_outbox_and_owner_oversight |
| 93 | GET | `/api/owner/coordination/inbox` | 1434 | OWNER_ROUTE_SPECIFIC | yes | none |
| 94 | GET | `/api/owner/coordination/thread/` | 1439,1443 | OWNER_ROUTE_SPECIFIC | yes | test_owner_can_queue_authenticated_message_to_registered_agent |
| 95 | GET | `/api/owner/runtime/supervisor/runs` | 1445 | OWNER_ROUTE_SPECIFIC | no | none |
| 96 | GET | `/api/owner/governance/decisions/` | 1454,1462,3155 | OWNER_ROUTE_SPECIFIC | yes | none |
| 97 | GET | `/api/owner/executive/notifications/policy` | 1471 | OWNER_ROUTE_SPECIFIC | yes | none |
| 98 | GET | `/api/owner/executive/briefing` | 1483,3175 | OWNER_ROUTE_SPECIFIC | yes | none |
| 99 | GET | `/api/owner/executive/alerts` | 1500,3182,3187 | OWNER_ROUTE_SPECIFIC | yes | none |
| 100 | GET | `/api/owner/executive/telemetry` | 1520 | OWNER_ROUTE_SPECIFIC | yes | none |
| 101 | GET | `/api/owner/jarvis/authority` | 1532 | OWNER_ROUTE_SPECIFIC | yes | none |
| 102 | GET | `/api/executive/summary` | 1544 | ROUTE_SPECIFIC_NOT_NORMALIZED | yes | test_static_headquarters_is_served, test_executive_summary_requires_and_accepts_durable_owner_session, test_revoked_session_is_denied_by_mission_control |
| 103 | GET | `/api/runtime/resources` | 1567 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_static_headquarters_is_served, test_runtime_resource_endpoint_is_read_only_and_path_safe |
| 104 | GET | `/api/runtime/status` | 1570 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_runtime_status_is_explicitly_inactive_without_host_adapter |
| 105 | GET | `/api/runtime/runs` | 1597 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_runtime_status_is_explicitly_inactive_without_host_adapter |
| 106 | GET | `/api/office-layout` | 1605 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_office_layout_is_versioned_json |
| 107 | GET | `/api/agents/` | 131,1612,1613 | ROUTE_SPECIFIC_NOT_NORMALIZED | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_agents_endpoint_returns_registered_profile, test_agent_history_endpoint_returns_matching_events_without_payload |
| 108 | GET | `/api/presence` | 1622 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_presence_endpoint_uses_latest_explicit_location_event |
| 109 | GET | `/api/events` | 1661 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals |
| 110 | GET | `/api/agents` | 131,1612,1613 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_agents_endpoint_returns_registered_profile, test_agent_history_endpoint_returns_matching_events_without_payload |
| 111 | GET | `/api/tasks` | 1689 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_task_queue_endpoint_is_sanitized_and_handles_empty_queue |
| 112 | GET | `/api/missions` | 1704 | OWNER_PRE_GUARD | yes | test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_mutations_remain_disabled |
| 113 | GET | `/` | 11,117,118 | ROUTE_SPECIFIC_NOT_NORMALIZED | no | test_agent_mailbox_http_send_inbox_outbox_and_owner_oversight, test_token_readiness_charter_http_is_fgt_only_and_no_launch, test_token_legal_dossier_http_is_owner_gated_and_unassessed, test_token_participation_http_is_voluntary_revocable_and_no_entitlement, test_token_readiness_review_http_requires_qualified_agent_and_is_not_clearance, test_token_contract_spec_http_is_fgt_only_and_not_deployed, test_tokenomics_scenario_http_is_fgt_only_and_decimal, test_token_issuer_dossier_http_keeps_whetzy_and_agents_excluded, test_token_readiness_rejects_launch_decision_http, test_owner_model_probe_archives_snapshot_and_exposes_integrity_checked_evidence, test_owner_resource_budget_summary_http_is_authenticated_and_aggregated, test_sensitive_read_apis_require_owner_and_deny_agent_principals, test_health_reports_controlled_local_runtime_state, test_agents_endpoint_returns_registered_profile, test_agent_history_endpoint_returns_matching_events_without_payload, test_owner_memory_index_review_and_agent_retrieval_http, test_owner_memory_and_evolution_projections_are_owner_authenticated, test_academy_curriculum_enrollment_and_progress_are_session_bound, test_evolution_evaluator_status_is_owner_only_and_execution_fails_closed, test_agent_skill_candidate_submission_is_session_bound, test_office_layout_is_versioned_json, test_presence_endpoint_uses_latest_explicit_location_event, test_quant_workbench_and_assets_are_served, test_static_headquarters_is_served, test_runtime_resource_endpoint_is_read_only_and_path_safe, test_task_queue_endpoint_is_sanitized_and_handles_empty_queue, test_whetzy_stewardship_endpoints_are_read_only_and_empty_by_default, test_coordination_summary_reports_transport_not_attached, test_owner_can_queue_authenticated_message_to_registered_agent, test_owner_message_api_rejects_missing_authentication, test_learning_memory_summary_endpoint, test_public_research_search_requires_owner_authentication, test_runtime_status_is_explicitly_inactive_without_host_adapter, test_operations_and_research_read_only_endpoints, test_executive_summary_requires_and_accepts_durable_owner_session, test_owner_coordination_acknowledgement_requires_verified_session, test_revoked_session_is_denied_by_mission_control, test_owner_bootstrap_exchanges_static_credential_for_revocable_session, test_agent_academy_permission_failure_returns_403_not_400, test_owner_post_requires_same_origin_even_with_valid_session, test_bootstrap_bearer_cannot_authenticate_protected_owner_read, test_unknown_path_is_not_served, test_mutations_remain_disabled, test_non_loopback_host_header_is_rejected, test_whetzy_integration_status_http_endpoint_is_read_only_and_truthful, test_whetzy_integration_status_http_route_does_not_require_stewardship_store, test_model_policy_evidence_inventory_is_owner_only_and_read_only, test_read_only_pilot_inventory_and_detail_are_owner_only, test_commercial_workspace_endpoint_is_owner_only_and_read_only, test_business_studio_workspace_endpoint_is_owner_only_and_read_only, test_external_provider_dossier_and_capability_are_separately_gated, test_accounting_document_evidence_requires_agent_review_and_fgt_approval, test_chart_template_requires_policy_and_review_and_does_not_seed_accounts, test_opening_balance_lifecycle_is_reviewed_idempotent_and_fgt_posted, test_period_close_requires_agent_review_and_fgt_final_lock, test_financial_recovery_status_exposes_encryption_and_restore_boundaries, test_period_close_packages_are_fgt_only_and_not_auto_approved, test_tax_obligations_inventory_is_fgt_only_and_unassessed, test_cash_flow_forecast_is_fgt_invoked_and_not_actual_cash, test_treasury_compartment_inventory_is_fgt_only_and_non_executable, test_financial_operations_overview_is_fgt_only_read_only_and_truthful, test_accounting_policy_requires_independent_review_and_fgt_approval, test_economy_policy_requires_fgt_approval_and_simulates_without_award, test_agent_dao_governance_inventory_is_owner_only_and_preserves_fgt_authority, test_contribution_integrity_signals_are_owner_only_and_non_automatic, test_agent_contribution_projection_is_owner_only_and_non_financial, test_deliverable_assurance_inventory_is_owner_only_and_submission_fails_closed, test_marketplace_job_contract_is_zero_budget_and_not_activated, test_support_case_intake_requires_agent_session_and_owner_review, test_support_intake_rejects_direct_contact_data_and_owner_controls_retention, test_venture_studio_endpoint_derives_fgt_identity_and_enforces_zero_budget, test_product_studio_endpoints_create_non_executing_plan_and_immutable_version, test_business_studio_qa_and_release_routes_require_separate_owner_and_agent_sessions, test_owner_service_status_endpoint_is_read_only_and_authenticated, test_owner_retention_preview_endpoint_is_read_only_and_authenticated, test_owner_resource_budget_alert_policy_and_evaluation_http |
| 114 | POST | `/api/agent/aqil/risk-reviews` | 1733 | AGENT_ROUTE_SPECIFIC | no | none |
| 115 | POST | `/api/owner/aqil/risk-decisions` | 1758 | OWNER_ROUTE_SPECIFIC | no | none |
| 116 | POST | `/api/owner/aqil/research-runs` | 963,1817 | OWNER_ROUTE_SPECIFIC | no | none |
| 117 | POST | `/api/owner/aqil/experiments` | 984,1842 | OWNER_ROUTE_SPECIFIC | no | none |
| 118 | POST | `/api/owner/wealth/risk` | 1908 | OWNER_ROUTE_SPECIFIC | no | none |
| 119 | POST | `/api/owner/wealth/reconciliations` | 1064,1933 | OWNER_ROUTE_SPECIFIC | no | none |
| 120 | POST | `/api/owner/wealth/snapshots` | 1043,1960 | OWNER_ROUTE_SPECIFIC | no | none |
| 121 | POST | `/api/agent/token-readiness/paper-orders` | 1987 | AGENT_ROUTE_SPECIFIC | no | none |
| 122 | POST | `/api/agent/token-readiness/participation` | 2012 | AGENT_ROUTE_SPECIFIC | no | test_token_participation_http_is_voluntary_revocable_and_no_entitlement |
| 123 | POST | `/api/agent/token-readiness/reviews` | 2037 | AGENT_ROUTE_SPECIFIC | no | test_token_readiness_review_http_requires_qualified_agent_and_is_not_clearance |
| 124 | POST | `/api/owner/session` | 2063 | OWNER_ROUTE_SPECIFIC | yes | test_static_headquarters_is_served, test_owner_bootstrap_exchanges_static_credential_for_revocable_session |
| 125 | POST | `/api/agent/finance/documents/review` | 2075 | AGENT_ROUTE_SPECIFIC | no | test_accounting_document_evidence_requires_agent_review_and_fgt_approval |
| 126 | POST | `/api/agent/finance/period-close/review` | 2100 | AGENT_ROUTE_SPECIFIC | no | test_period_close_requires_agent_review_and_fgt_final_lock |
| 127 | POST | `/api/agent/finance/tax-obligations/review` | 2124 | AGENT_ROUTE_SPECIFIC | no | none |
| 128 | POST | `/api/agent/finance/treasury-compartments/review` | 2148 | AGENT_ROUTE_SPECIFIC | no | none |
| 129 | POST | `/api/agent/finance/opening-balances/review` | 2172 | AGENT_ROUTE_SPECIFIC | no | test_opening_balance_lifecycle_is_reviewed_idempotent_and_fgt_posted |
| 130 | POST | `/api/agent/finance/chart-templates/review` | 2196 | AGENT_ROUTE_SPECIFIC | no | test_chart_template_requires_policy_and_review_and_does_not_seed_accounts, test_opening_balance_lifecycle_is_reviewed_idempotent_and_fgt_posted |
| 131 | POST | `/api/agent/finance/accounting-policies/review` | 2221 | AGENT_ROUTE_SPECIFIC | no | test_chart_template_requires_policy_and_review_and_does_not_seed_accounts, test_opening_balance_lifecycle_is_reviewed_idempotent_and_fgt_posted, test_accounting_policy_requires_independent_review_and_fgt_approval |
| 132 | POST | `/api/agent/business-studio/assurance/review` | 2246 | AGENT_ROUTE_SPECIFIC | no | none |
| 133 | POST | `/api/agent/business-studio/providers/capabilities/review` | 2271 | AGENT_ROUTE_SPECIFIC | no | test_external_provider_dossier_and_capability_are_separately_gated, test_marketplace_job_contract_is_zero_budget_and_not_activated |
| 134 | POST | `/api/agent/business-studio/support/cases` | 2296 | AGENT_ROUTE_SPECIFIC | no | test_support_case_intake_requires_agent_session_and_owner_review, test_support_intake_rejects_direct_contact_data_and_owner_controls_retention |
| 135 | POST | `/api/agent/pilot/review` | 2323 | AGENT_ROUTE_SPECIFIC | no | test_read_only_pilot_inventory_and_detail_are_owner_only |
| 136 | POST | `/api/agent/business-studio/reviews/decision` | 2345 | AGENT_ROUTE_SPECIFIC | no | test_business_studio_qa_and_release_routes_require_separate_owner_and_agent_sessions |
| 137 | POST | `/api/agent/mailbox/send` | 2373,2387 | AGENT_ROUTE_SPECIFIC | no | test_agent_mailbox_http_send_inbox_outbox_and_owner_oversight |
| 138 | POST | `/api/agent/mailbox/claim` | 2373,2392 | AGENT_ROUTE_SPECIFIC | no | none |
| 139 | POST | `/api/agent/mailbox/acknowledge` | 2373,2394 | AGENT_ROUTE_SPECIFIC | no | none |
| 140 | POST | `/api/agent/skill-candidates/propose` | 2407,2426 | AGENT_ROUTE_SPECIFIC | no | test_agent_skill_candidate_submission_is_session_bound |
| 141 | POST | `/api/agent/skill-candidates/evaluation` | 2436 | AGENT_ROUTE_SPECIFIC | no | none |
| 142 | POST | `/api/agent/reflections/create` | 2443 | AGENT_ROUTE_SPECIFIC | no | none |
| 143 | POST | `/api/agent/academy/enroll` | 2465,2482 | AGENT_ROUTE_SPECIFIC | no | test_academy_curriculum_enrollment_and_progress_are_session_bound |
| 144 | POST | `/api/agent/academy/assess` | 2465,2485 | AGENT_ROUTE_SPECIFIC | no | none |
| 145 | POST | `/api/agent/academy/promotion/propose` | 2489 | AGENT_ROUTE_SPECIFIC | no | none |
| 146 | POST | `/api/agent/academy/merit/assess` | 2493 | AGENT_ROUTE_SPECIFIC | no | test_agent_academy_permission_failure_returns_403_not_400 |
| 147 | POST | `/api/owner/token-readiness/disclosures` | 1102,2537,2551 | OWNER_ROUTE_SPECIFIC | yes | none |
| 148 | POST | `/api/owner/token-readiness/disclosures/reviews` | 2551 | OWNER_ROUTE_SPECIFIC | yes | none |
| 149 | POST | `/api/owner/token-readiness/paper-markets` | 846,2564 | OWNER_ROUTE_SPECIFIC | no | none |
| 150 | POST | `/api/owner/token-readiness/contract-specs` | 1124,2578 | OWNER_ROUTE_SPECIFIC | yes | test_token_contract_spec_http_is_fgt_only_and_not_deployed |
| 151 | POST | `/api/owner/token-readiness/tokenomics-scenarios` | 1148,2593 | OWNER_ROUTE_SPECIFIC | yes | test_tokenomics_scenario_http_is_fgt_only_and_decimal |
| 152 | POST | `/api/owner/token-readiness/issuer-dossiers` | 1173,2607 | OWNER_ROUTE_SPECIFIC | yes | test_token_issuer_dossier_http_keeps_whetzy_and_agents_excluded |
| 153 | POST | `/api/owner/token-readiness/legal-dossiers` | 1199,2622 | OWNER_ROUTE_SPECIFIC | yes | test_token_legal_dossier_http_is_owner_gated_and_unassessed |
| 154 | POST | `/api/owner/finance/cash-flow/forecast` | 2712 | OWNER_ROUTE_SPECIFIC | yes | test_cash_flow_forecast_is_fgt_invoked_and_not_actual_cash |
| 155 | POST | `/api/owner/economy/reward-simulation` | 2883 | OWNER_ROUTE_SPECIFIC | yes | test_economy_policy_requires_fgt_approval_and_simulates_without_award, test_agent_contribution_projection_is_owner_only_and_non_financial |
| 156 | POST | `/api/owner/business-studio/ventures` | 3084 | OWNER_ROUTE_SPECIFIC | yes | test_venture_studio_endpoint_derives_fgt_identity_and_enforces_zero_budget |
| 157 | POST | `/api/owner/business-studio/reviews/open` | 3128 | OWNER_ROUTE_SPECIFIC | yes | test_business_studio_qa_and_release_routes_require_separate_owner_and_agent_sessions |
| 158 | POST | `/api/owner/business-studio/releases/approve` | 3141 | OWNER_ROUTE_SPECIFIC | yes | none |
| 159 | POST | `/api/owner/governance/decisions/context` | 3155 | OWNER_ROUTE_SPECIFIC | no | none |
| 160 | POST | `/api/owner/governance/decisions/outcome` | 3166 | OWNER_ROUTE_SPECIFIC | no | none |
| 161 | POST | `/api/owner/executive/briefing/generate` | 3175 | OWNER_ROUTE_SPECIFIC | yes | none |
| 162 | POST | `/api/owner/executive/alerts/` | 1500,3182,3187 | OWNER_ROUTE_SPECIFIC | yes | none |
| 163 | POST | `/api/owner/executive/alerts/acknowledge` | 3187 | OWNER_ROUTE_SPECIFIC | yes | none |
| 164 | POST | `/api/owner/executive/alerts/assign` | 3189 | OWNER_ROUTE_SPECIFIC | yes | none |
| 165 | POST | `/api/owner/executive/alerts/resolve` | 3191 | OWNER_ROUTE_SPECIFIC | no | none |
| 166 | POST | `/api/owner/executive/alerts/lifecycle` | 3193 | OWNER_ROUTE_SPECIFIC | no | none |
| 167 | POST | `/api/owner/coordination/acknowledge` | 3198 | OWNER_ROUTE_SPECIFIC | yes | test_static_headquarters_is_served, test_owner_coordination_acknowledgement_requires_verified_session |
| 168 | POST | `/api/owner/coordination/process` | 3204 | OWNER_ROUTE_SPECIFIC | yes | test_static_headquarters_is_served |
| 169 | POST | `/api/owner/runtime/supervise` | 3213 | OWNER_ROUTE_SPECIFIC | yes | test_static_headquarters_is_served |
| 170 | POST | `/api/owner/runtime/retry-key-restart` | 3225 | OWNER_ROUTE_SPECIFIC | no | none |
| 171 | POST | `/api/owner/runtime/rotate-key` | 3238 | OWNER_ROUTE_SPECIFIC | no | none |
| 172 | POST | `/api/owner/runtime/reconcile` | 3251 | OWNER_ROUTE_SPECIFIC | no | none |
| 173 | POST | `/api/owner/academy/` | 237,289,292 | OWNER_ROUTE_SPECIFIC | yes | test_academy_curriculum_enrollment_and_progress_are_session_bound, test_bootstrap_bearer_cannot_authenticate_protected_owner_read |
| 174 | POST | `/api/owner/academy/curricula/publish` | 2509,3270 | OWNER_ROUTE_SPECIFIC | no | none |
| 175 | POST | `/api/owner/academy/certificates/issue` | 3272 | OWNER_ROUTE_SPECIFIC | yes | none |
| 176 | POST | `/api/owner/academy/certificates/revoke` | 3276 | OWNER_ROUTE_SPECIFIC | yes | none |
| 177 | POST | `/api/owner/academy/mentorship/assign` | 3279 | OWNER_ROUTE_SPECIFIC | yes | none |
| 178 | POST | `/api/owner/academy/promotion/review` | 3284 | OWNER_ROUTE_SPECIFIC | yes | none |
| 179 | POST | `/api/owner/academy/succession/roles/create` | 3287 | OWNER_ROUTE_SPECIFIC | yes | none |
| 180 | POST | `/api/owner/academy/succession/candidates/add` | 3291 | OWNER_ROUTE_SPECIFIC | yes | none |
| 181 | POST | `/api/owner/evolution/evaluate` | 2509,3298 | OWNER_ROUTE_SPECIFIC | no | test_evolution_evaluator_status_is_owner_only_and_execution_fails_closed |
| 182 | POST | `/api/owner/memory/index` | 2509,3308 | OWNER_ROUTE_SPECIFIC | no | test_owner_memory_index_review_and_agent_retrieval_http |
| 183 | POST | `/api/owner/memory/revoke` | 2509,3323 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_index_review_and_agent_retrieval_http |
| 184 | POST | `/api/owner/memory/review` | 230,258,2509 | OWNER_ROUTE_SPECIFIC | yes | test_owner_memory_index_review_and_agent_retrieval_http |
| 185 | POST | `/api/owner/context/publish` | 3345 | OWNER_ROUTE_SPECIFIC | no | none |
| 186 | POST | `/api/owner/context/disable` | 3361 | OWNER_ROUTE_SPECIFIC | no | none |
| 187 | POST | `/api/owner/pilot/prepare` | 3373 | OWNER_ROUTE_SPECIFIC | yes | none |
| 188 | POST | `/api/owner/pilot/accept` | 3386 | OWNER_ROUTE_SPECIFIC | yes | test_read_only_pilot_inventory_and_detail_are_owner_only |
| 189 | POST | `/api/owner/models/probe` | 3398 | OWNER_ROUTE_SPECIFIC | no | test_owner_model_probe_archives_snapshot_and_exposes_integrity_checked_evidence |
| 190 | POST | `/api/owner/models/policy-evidence` | 1326,1347,1358 | OWNER_ROUTE_SPECIFIC | no | test_model_policy_evidence_inventory_is_owner_only_and_read_only |
| 191 | POST | `/api/owner/mailbox/retention-sweep` | 3435 | OWNER_ROUTE_SPECIFIC | no | none |
| 192 | POST | `/api/owner/resource-budgets/alert-policy` | 3446 | OWNER_ROUTE_SPECIFIC | no | test_owner_resource_budget_alert_policy_and_evaluation_http |
| 193 | POST | `/api/owner/resource-budgets/set` | 3460 | OWNER_ROUTE_SPECIFIC | no | test_owner_resource_budget_alert_policy_and_evaluation_http |
| 194 | POST | `/api/owner/schedules/register` | 3473 | OWNER_ROUTE_SPECIFIC | no | none |
| 195 | POST | `/api/owner/schedules/materialize` | 3487 | OWNER_ROUTE_SPECIFIC | no | none |
| 196 | POST | `/api/owner/schedules/dispatch` | 3497 | OWNER_ROUTE_SPECIFIC | no | none |
| 197 | POST | `/api/owner/tasks/reconcile-expired` | 3512 | OWNER_ROUTE_SPECIFIC | no | none |
| 198 | POST | `/api/owner/research/search` | 328,333,337 | OWNER_ROUTE_SPECIFIC | yes | test_public_research_search_requires_owner_authentication |

## 5. Required acceptance fields for every route

No route row is accepted until the following are documented and checked against the exact code path:
1. HTTP method and normalized path matching (including dynamic identifier grammar and URL decoding).
2. Authentication principal type, invalid/missing session response, role, capability and compartment checks.
3. Data classification and field-level projection (especially personal founder, Financial Research, Financial Audit, Whetzy and cross-division records).
4. Query/body schema, required/optional/unknown fields, maximum body size, parsing errors, content type and boundary values.
5. Exact success response schema/status and failure status map: 400/422 validation, 401 authentication, 403 authorization, 404 missing resource, 409 conflict/replay, 413 body size, 429 quota, 503 unavailable, opaque 500 with correlation ID.
6. Service attachment behavior and fail-closed response when dependency is absent.
7. Persistence transaction boundary, event/audit append, correlation ID and idempotency/replay semantics for mutating routes.
8. Side-effect class: pure read, local state mutation, external network call, publication, payment, custody, transfer, trading or token action. External/financial side effects remain disabled absent explicit Founder approval.
9. UI caller and expected behavior for loading, empty, stale, unauthorized, malformed and service-unavailable responses.
10. A direct HTTP contract test or a justified service-level indirect test, plus negative tests for anonymous, wrong role, wrong compartment, malformed schema, duplicate/replay and unavailable service.

## 6. Open issues and next verification sequence

- The inventory gives 198 patterns; the test module has focused contract coverage for selected routes, not evidence that all 198 are tested.
- Literal path matches in UI/tests are useful navigation pointers only. Dynamic URL construction, method mismatch and stale UI paths require call-site review.
- Error mapping remains route-specific. The current source contains generic 503 responses in several guarded Owner branches, but ValueError and TypeError responses are not uniformly redacted or standardized. Correlation IDs and structured sanitized diagnostics are not established across all branches.
- GET health projection needs a strict field allowlist regression that asserts sensitive fields remain absent.
- Common Owner GET guard test has 23 paths; add direct route enumeration against the entire common guard set and test unknown/unrecognized paths deny by default.
- POST Origin test exists; add independent principal/role/capability tests for every mutation branch. Origin must not be used as substitute authentication.
- Continue in bounded batches by route family, but do not change unrelated business logic while building the matrix.

## 7. Cycle result

**Cycle 3 result:** all 198 method/path patterns have been placed into one route-level traceability matrix with current-source namespace guard classification and literal UI/test trace candidates. This closes the inventory/mapping part of this cycle only. It does **not** close Mission Control authorization, validation, audit, response, persistence, browser integration or test coverage.

Tests were not executed. No runtime source, route behavior, external connector, Whetzy repository, production setting, payment, wallet or trading operation was modified or activated.
