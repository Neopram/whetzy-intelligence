#!/usr/bin/env python3
"""Static contract inventory for privileged service session enforcement.

This AST report does not execute application code and is not a substitute for tests,
runtime integration or a security review.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_METHODS = {
    "OwnerChannel": {
        "send_to_owner", "send_from_owner", "list_for_agent",
        "acknowledge_for_agent", "list_for_owner", "acknowledge",
    },
    "CouncilGovernance": {
        "provision_permanent_seats", "add_member", "remove_member",
        "propose_director_challenge", "vote", "council_result", "ratify_director",
    },
    "ChannelGovernanceService": {
        "list_channels", "register_channel", "approve_configuration", "prepare_listing",
    },
    "AssetReviewService": {
        "open_case", "get_case", "submit_decision",
    },
    "ReleaseReadinessService": {
        "approve",
    },
    "AQILRiskGovernance": {
        "review", "review_summary", "owner_decide", "snapshot",
    },
    "ProductLifecycle": {
        "record_version", "get_version", "list_versions",
    },
    "AssetDevelopmentEngine": {
        "create_plan", "get_plan",
    },
    "AssetRegistry": {
        "register", "transition", "record_health_check",
    },
    "VentureFoundry": {
        "propose", "attach_validation", "attach_prototype", "transition",
    },
    "PrototypeDossierService": {
        "record_dossier", "get_dossier",
    },
    "SubscriptionOperations": {
        "register_from_settled_order", "request_cancellation",
    },
    "CustomerSuccessService": {
        "open_case", "list_cases", "update_case", "set_legal_hold",
        "redact_case", "retention_preview", "redact_expired",
    },
    "CommercialOpportunityWorkspace": {
        "snapshot",
    },
    "BusinessStudioWorkspace": {
        "snapshot",
    },
    "FinancialOperationsWorkspace": {
        "snapshot",
    },
    "TreasuryCompartmentRegistry": {
        "create_draft", "review", "approve", "suspend", "list_compartments",
    },
    "CashFlowForecastService": {
        "forecast",
    },
    "AccountingControlService": {
        "apply_chart", "create_opening_balance", "review_opening_balance",
        "approve_and_post_opening_balance", "set_period_lock", "list_openings", "list_periods",
    },
    "AccountingPolicyRegistry": {
        "create_policy", "review_policy", "approve_internal_bookkeeping", "list_policies", "get_policy",
    },
    "AccountingChartTemplateRegistry": {
        "create_draft", "review", "approve_template", "list_templates",
    },
    "AccountingPeriodCloseService": {
        "prepare_close", "review", "approve_close", "list_packages", "get_package",
    },
    "AccountingDocumentRegistry": {
        "record_document", "review_document", "approve_for_bookkeeping",
        "record_payment_evidence", "list_documents",
    },
    "CommercialOrderService": {
        "list_orders", "list_quotes", "create_quote", "approve_quote_not_sent",
        "get_quote", "create_order", "reconcile_settlement", "prepare_fulfillment_intent",
    },
    "TaxObligationRegistry": {
        "create_draft", "review", "approve_tracking", "list_obligations",
    },
    "ExternalProviderRegistry": {
        "register_provider", "list_providers", "record_capability", "list_capabilities",
        "review_capability", "approve_capability", "revoke_provider",
    },
    "MarketplaceJobContracts": {
        "create_draft", "approve_draft", "list_jobs", "cancel_draft",
    },
    "MarketplaceDeliverableAssurance": {
        "list_assurance", "record_submission", "review_submission", "open_dispute", "resolve_dispute",
    },
    "FinancialRecoveryControlPlane": {
        "snapshot", "create_encrypted_backup", "preview_restore", "retention_preview",
    },
    "FounderPortfolioSnapshotRegistry": {
        "create_snapshot", "list_snapshots", "read_snapshot",
    },
    "FounderPortfolioReconciliationRegistry": {
        "create_reconciliation", "list_reconciliations", "read_reconciliation",
    },
    "AQILPaperPortfolio": {
        "create_portfolio", "record_market_snapshot", "simulate_order", "snapshot",
    },
    "InstitutionalMarketDataCatalog": {
        "register_provider", "register_instrument", "register_dataset", "snapshot",
    },
    "AQILExperimentRegistry": {
        "preregister", "snapshot",
    },
    "AQILResearchPipeline": {
        "prepare_run", "execute_run", "snapshot",
    },
    "TokenPaperMarketEngine": {
        "create_market", "list_markets", "portfolio",
    },
    "TokenParticipationRegistry": {
        "list_declarations",
    },
    "TokenDisclosureRegistry": {
        "create_draft", "review", "list_drafts",
    },
    "TokenReadinessReviewRegistry": {
        "list_reviews",
    },
    "TokenReadinessRegistry": {
        "create_proposal", "record_legal_dossier", "list_legal_dossiers",
        "record_issuer_dossier", "list_issuer_dossiers", "record_decision", "list_proposals",
    },
    "TokenomicsScenarioEngine": {
        "create_scenario", "list_scenarios",
    },
    "TokenContractSpecRegistry": {
        "record_spec", "list_specs",
    },
    "TokenReadinessOverview": {
        "snapshot",
    },
    "CommercialEvidenceService": {
        "create_experiment", "approve_experiment", "activate_experiment", "stop_experiment",
        "register_buyer", "transition_buyer", "record_evidence", "review_evidence",
    },
    "CommercialSettlementReconciliation": {
        "record_statement_line", "review_statement_line", "approve_match",
        "prepare_accounting_draft", "post_accounting_draft",
    },
    "ExperimentGovernanceService": {
        "define_plan", "record_measurement", "evaluate", "record_outcome",
    },
    "AgentEconomyPolicyRegistry": {
        "create_policy", "approve_for_simulation", "suspend_policy",
    },
    "CommercialCatalogService": {
        "create_offer", "approve_for_channel_configuration",
    },
    "OpportunityRegistry": {
        "create", "assess_eligibility",
    },
    "SkillCandidateRegistry": {
        "propose", "report_evaluation",
    },
    "PolicyEngine": {
        "grant_authenticated", "approve_action_authenticated", "revoke_authenticated",
    },
    "ProfileStore": {
        "set_metadata_authenticated", "assign_runtime_version_authenticated",
        "add_observation_authenticated",
    },
}


def _calls(node: ast.AST) -> list[ast.Call]:
    return [item for item in ast.walk(node) if isinstance(item, ast.Call)]


def _attribute_chain(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _attribute_chain(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return ""


def inventory(root: Path) -> dict[str, Any]:
    targets = {
        "src/wi/owner_channel.py": "OwnerChannel",
        "src/wi/governance.py": "CouncilGovernance",
        "src/wi/service_authorization.py": "build_service_authorizer",
        "src/wi/runtime_host.py": "build_runtime_host",
        "src/wi/channel_governance.py": "ChannelGovernanceService",
        "src/wi/asset_review.py": "AssetReviewService",
        "src/wi/release_readiness.py": "ReleaseReadinessService",
        "src/wi/aqil_risk_governance.py": "AQILRiskGovernance",
        "src/wi/asset_lifecycle.py": "ProductLifecycle",
        "src/wi/asset_development.py": "AssetDevelopmentEngine",
        "src/wi/asset_registry.py": "AssetRegistry",
        "src/wi/venture.py": "VentureFoundry",
        "src/wi/prototype_dossier.py": "PrototypeDossierService",
        "src/wi/subscription_operations.py": "SubscriptionOperations",
        "src/wi/customer_success.py": "CustomerSuccessService",
        "src/wi/commercial_workspace.py": "CommercialOpportunityWorkspace",
        "src/wi/business_studio.py": "BusinessStudioWorkspace",
        "src/wi/financial_operations_workspace.py": "FinancialOperationsWorkspace",
        "src/wi/treasury_compartments.py": "TreasuryCompartmentRegistry",
        "src/wi/cash_flow_forecast.py": "CashFlowForecastService",
        "src/wi/accounting_controls.py": "AccountingControlService",
        "src/wi/accounting_policy_registry.py": "AccountingPolicyRegistry",
        "src/wi/accounting_chart_templates.py": "AccountingChartTemplateRegistry",
        "src/wi/accounting_period_close.py": "AccountingPeriodCloseService",
        "src/wi/accounting_document_registry.py": "AccountingDocumentRegistry",
        "src/wi/commercial_orders.py": "CommercialOrderService",
        "src/wi/tax_obligations.py": "TaxObligationRegistry",
        "src/wi/external_provider_registry.py": "ExternalProviderRegistry",
        "src/wi/marketplace_job_contracts.py": "MarketplaceJobContracts",
        "src/wi/marketplace_deliverable_assurance.py": "MarketplaceDeliverableAssurance",
        "src/wi/financial_recovery.py": "FinancialRecoveryControlPlane",
        "src/wi/founder_portfolio_snapshots.py": "FounderPortfolioSnapshotRegistry",
        "src/wi/founder_portfolio_reconciliation.py": "FounderPortfolioReconciliationRegistry",
        "src/wi/aqil_paper_portfolio.py": "AQILPaperPortfolio",
        "src/wi/institutional_market_data.py": "InstitutionalMarketDataCatalog",
        "src/wi/aqil_experiment_registry.py": "AQILExperimentRegistry",
        "src/wi/aqil_research_pipeline.py": "AQILResearchPipeline",
        "src/wi/token_paper_market.py": "TokenPaperMarketEngine",
        "src/wi/token_participation.py": "TokenParticipationRegistry",
        "src/wi/token_disclosures.py": "TokenDisclosureRegistry",
        "src/wi/token_readiness_reviews.py": "TokenReadinessReviewRegistry",
        "src/wi/token_readiness.py": "TokenReadinessRegistry",
        "src/wi/tokenomics_scenarios.py": "TokenomicsScenarioEngine",
        "src/wi/token_contract_specs.py": "TokenContractSpecRegistry",
        "src/wi/token_readiness_overview.py": "TokenReadinessOverview",
        "src/wi/commercial_service.py": "CommercialEvidenceService",
        "src/wi/commercial_reconciliation.py": "CommercialSettlementReconciliation",
        "src/wi/experiment_governance.py": "ExperimentGovernanceService",
        "src/wi/agent_economy_policies.py": "AgentEconomyPolicyRegistry",
        "src/wi/commercial_catalog.py": "CommercialCatalogService",
        "src/wi/opportunity_registry.py": "OpportunityRegistry",
        "src/wi/skill_candidates.py": "SkillCandidateRegistry",
        "src/wi/policy.py": "PolicyEngine",
        "src/wi/profiles.py": "ProfileStore",
    }
    trees: dict[str, ast.Module] = {}
    errors: list[dict[str, str]] = []
    for rel in targets:
        path = root / rel
        try:
            trees[rel] = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            errors.append({"path": rel, "error": type(exc).__name__})

    findings: list[dict[str, Any]] = []
    classes: dict[str, ast.ClassDef] = {}
    functions: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for rel, tree in trees.items():
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                classes[node.name] = node
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions[node.name] = node

    for class_name, required in REQUIRED_METHODS.items():
        cls = classes.get(class_name)
        for method_name in sorted(required):
            method = next((node for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                           and node.name == method_name), None) if cls else None
            if method is None:
                findings.append({"control": f"{class_name}.{method_name}", "status": "MISSING_METHOD"})
                continue
            args = {arg.arg for arg in method.args.args + method.args.kwonlyargs}
            calls = _calls(method)
            owner_services = {"ChannelGovernanceService", "AssetReviewService",
                              "ReleaseReadinessService", "AQILRiskGovernance", "ProductLifecycle",
                              "AssetDevelopmentEngine", "AssetRegistry", "VentureFoundry",
                              "PrototypeDossierService", "SubscriptionOperations",
                              "CustomerSuccessService", "CommercialOpportunityWorkspace",
                              "BusinessStudioWorkspace", "FinancialOperationsWorkspace",
                              "TreasuryCompartmentRegistry", "CashFlowForecastService",
                              "AccountingControlService", "AccountingPolicyRegistry",
                              "AccountingChartTemplateRegistry", "AccountingPeriodCloseService",
                              "AccountingDocumentRegistry", "CommercialOrderService", "TaxObligationRegistry", "ExternalProviderRegistry", "MarketplaceJobContracts", "MarketplaceDeliverableAssurance", "FinancialRecoveryControlPlane",
                              "FounderPortfolioSnapshotRegistry", "FounderPortfolioReconciliationRegistry", "AQILPaperPortfolio",
                              "InstitutionalMarketDataCatalog", "AQILExperimentRegistry", "AQILResearchPipeline",
                              "TokenPaperMarketEngine", "TokenParticipationRegistry", "TokenDisclosureRegistry", "TokenReadinessReviewRegistry", "TokenReadinessRegistry", "TokenomicsScenarioEngine", "TokenContractSpecRegistry", "TokenReadinessOverview",
                              "CommercialEvidenceService", "CommercialSettlementReconciliation", "ExperimentGovernanceService",
                              "AgentEconomyPolicyRegistry", "CommercialCatalogService", "OpportunityRegistry",
                              "SkillCandidateRegistry", "PolicyEngine", "ProfileStore"}
            reviewer_method = (
                (class_name == "AssetReviewService" and method_name == "submit_decision")
                or (class_name == "AQILRiskGovernance" and method_name == "review")
                or (class_name == "AccountingControlService" and method_name == "review_opening_balance")
                or (class_name == "AccountingPolicyRegistry" and method_name == "review_policy")
                or (class_name == "AccountingChartTemplateRegistry" and method_name == "review")
                or (class_name == "AccountingPeriodCloseService" and method_name == "review")
                or (class_name == "AccountingDocumentRegistry" and method_name == "review_document")
                or (class_name == "TaxObligationRegistry" and method_name == "review")
                or (class_name == "ExternalProviderRegistry" and method_name == "review_capability")
                or (class_name == "MarketplaceDeliverableAssurance" and method_name == "review_submission")
                or (class_name == "CommercialEvidenceService" and method_name == "review_evidence")
                or (class_name == "CommercialSettlementReconciliation" and method_name == "review_statement_line")
                or (class_name == "SkillCandidateRegistry" and method_name == "report_evaluation")
            )
            if class_name == "CommercialSettlementReconciliation" and method_name == "review_statement_line":
                auth_method = "_reviewer"
            elif class_name == "CommercialEvidenceService" and method_name == "review_evidence":
                auth_method = "_agent"
            elif class_name == "SkillCandidateRegistry":
                auth_method = "_agent"
            elif ((class_name == "CommercialEvidenceService" and method_name in {"register_buyer", "transition_buyer", "record_evidence"})
                  or (class_name == "ExperimentGovernanceService" and method_name == "record_measurement")
                  or (class_name == "OpportunityRegistry" and method_name == "create")):
                auth_method = "_actor"
            elif class_name == "PolicyEngine":
                auth_method = "_owner_identity"
            elif class_name == "ProfileStore" and method_name == "add_observation_authenticated":
                auth_method = "verify"
            elif class_name == "OpportunityRegistry" and method_name == "assess_eligibility":
                auth_method = "_owner"
            elif ((class_name == "TreasuryCompartmentRegistry" and method_name == "review")
                  or (class_name == "AccountingControlService" and method_name == "review_opening_balance")
                  or (class_name == "AccountingPolicyRegistry" and method_name == "review_policy")
                  or (class_name == "AccountingChartTemplateRegistry" and method_name == "review")
                  or (class_name == "AccountingPeriodCloseService" and method_name == "review")
                  or (class_name == "AccountingDocumentRegistry" and method_name == "review_document")
                  or (class_name == "TaxObligationRegistry" and method_name == "review")
                  or (class_name == "ExternalProviderRegistry" and method_name == "review_capability")
                  or (class_name == "MarketplaceDeliverableAssurance" and method_name == "review_submission")):
                auth_method = "_reviewer"
            elif class_name == "CustomerSuccessService" and method_name == "open_case":
                auth_method = "_agent"
            elif class_name == "PrototypeDossierService":
                auth_method = "_actor"
            elif class_name == "VentureFoundry":
                auth_method = "_agent"
            elif class_name == "AssetReviewService" and reviewer_method:
                auth_method = "verify_reviewer_in_transaction"
            elif reviewer_method or class_name == "ReleaseReadinessService":
                auth_method = "verify"
            elif class_name in owner_services:
                auth_method = "_owner"
            else:
                auth_method = "_authorize"
            if class_name in {"CommercialOpportunityWorkspace", "BusinessStudioWorkspace",
                              "CommercialOrderService"}:
                token_parameter = "owner_token"
            elif class_name == "CommercialEvidenceService" and method_name == "review_evidence":
                token_parameter = "agent_token"
            elif class_name == "CommercialSettlementReconciliation" and method_name == "review_statement_line":
                token_parameter = "agent_token"
            elif class_name == "CommercialEvidenceService":
                token_parameter = "owner_token"
            elif class_name == "CommercialSettlementReconciliation":
                token_parameter = "owner_token"
            elif class_name == "ExperimentGovernanceService":
                token_parameter = "owner_token"
            elif class_name == "OpportunityRegistry":
                token_parameter = "owner_token"
            elif class_name in {"AgentEconomyPolicyRegistry", "CommercialCatalogService"}:
                token_parameter = "owner_session"
            elif class_name == "SkillCandidateRegistry" and method_name == "report_evaluation":
                token_parameter = "reviewer_token"
            elif class_name == "SkillCandidateRegistry":
                token_parameter = "agent_token"
            elif class_name == "ProfileStore" and method_name == "add_observation_authenticated":
                token_parameter = "evaluator_token"
            elif class_name == "ProfileStore":
                token_parameter = "owner_token"
            elif class_name == "PolicyEngine":
                token_parameter = "owner_token"
            elif ((class_name == "TreasuryCompartmentRegistry" and method_name == "review")
                  or (class_name == "AccountingControlService" and method_name == "review_opening_balance")
                  or (class_name == "AccountingPolicyRegistry" and method_name == "review_policy")
                  or (class_name == "AccountingChartTemplateRegistry" and method_name == "review")
                  or (class_name == "AccountingPeriodCloseService" and method_name == "review")
                  or (class_name == "AccountingDocumentRegistry" and method_name == "review_document")
                  or (class_name == "TaxObligationRegistry" and method_name == "review")
                  or (class_name == "ExternalProviderRegistry" and method_name == "review_capability")
                  or (class_name == "MarketplaceDeliverableAssurance" and method_name == "review_submission")):
                token_parameter = "agent_token"
            elif class_name in {"VentureFoundry", "PrototypeDossierService"} or (
                    class_name == "CustomerSuccessService" and method_name == "open_case"):
                token_parameter = "agent_token"
            elif class_name == "AssetReviewService" and reviewer_method:
                token_parameter = "reviewer_session"
            elif class_name == "AQILRiskGovernance" and reviewer_method:
                token_parameter = "agent_token"
            elif class_name in owner_services:
                token_parameter = "owner_session"
            else:
                token_parameter = "session_token"
            authorized = any(isinstance(call.func, ast.Attribute) and call.func.attr == auth_method
                             for call in calls)
            connection_bound = class_name not in owner_services or any(
                isinstance(call.func, ast.Attribute) and call.func.attr == auth_method
                and any(keyword.arg == "_connection" for keyword in call.keywords)
                for call in calls
            )
            findings.append({
                "control": f"{class_name}.{method_name}",
                "status": "PASS" if token_parameter in args and authorized and connection_bound else "FAIL",
                "session_parameter": token_parameter in args,
                "authorization_call": authorized,
                "transaction_connection_bound": connection_bound,
                "line": method.lineno,
            })

    aqil_auth_path = root / "src/wi/aqil_authorization.py"
    try:
        aqil_auth_tree = ast.parse(aqil_auth_path.read_text(encoding="utf-8"),
                                   filename="src/wi/aqil_authorization.py")
    except (OSError, UnicodeDecodeError, SyntaxError):
        aqil_auth_tree = None
    aqil_auth_functions = {
        node.name: node for node in (aqil_auth_tree.body if aqil_auth_tree else [])
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    aqil_connector = aqil_auth_functions.get("connect_aqil_authorized")
    aqil_connector_text = {
        node.value for node in ast.walk(aqil_connector)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    } if aqil_connector else set()
    aqil_authority_resolver = aqil_auth_functions.get("canonical_authority_database")
    resolver_has_conflict_guard = bool(aqil_authority_resolver and any(
        isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)
        and _attribute_chain(node.exc.func).endswith("ValueError")
        for node in ast.walk(aqil_authority_resolver)
    ) and any(isinstance(node, ast.Compare) for node in ast.walk(aqil_authority_resolver)))
    aqil_connector_controls = {
        "attached_operational_database": "ATTACH DATABASE ? AS wi_operating_auth" in aqil_connector_text,
        "authority_shadow_guard": any("type IN ('table','view')" in value for value in aqil_connector_text),
        "attached_authority_schema_validation": any("wi_operating_auth.sqlite_master" in value for value in aqil_connector_text),
        "write_and_read_transaction_modes": "BEGIN IMMEDIATE" in aqil_connector_text and "BEGIN" in aqil_connector_text,
    }
    findings.append({
        "control": "AQIL.authorization.canonical_operational_database_binding",
        "status": "PASS" if resolver_has_conflict_guard else "FAIL",
    })
    for control, passed in aqil_connector_controls.items():
        findings.append({
            "control": f"AQIL.authorization.{control}",
            "status": "PASS" if passed else "FAIL",
        })
    for aqil_class_name in (
        "InstitutionalMarketDataCatalog", "AQILExperimentRegistry",
        "AQILResearchPipeline", "AQILPaperPortfolio", "AQILRiskGovernance",
    ):
        aqil_class = classes.get(aqil_class_name)
        connection_factory = next((node for node in aqil_class.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "_authorized_connection"), None) if aqil_class else None
        delegates_to_shared_connector = bool(connection_factory and any(
            isinstance(call.func, ast.Name) and call.func.id == "connect_aqil_authorized"
            for call in _calls(connection_factory)
        ))
        findings.append({
            "control": f"AQIL.{aqil_class_name}.shared_attached_authority_connector",
            "status": "PASS" if delegates_to_shared_connector else "FAIL",
        })

    paper_market = classes.get("TokenPaperMarketEngine")
    paper_agent_helper = next((node for node in paper_market.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "_agent"), None) if paper_market else None
    paper_submit = next((node for node in paper_market.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "submit_order"), None) if paper_market else None
    agent_helper_is_bound = bool(paper_agent_helper and any(
        isinstance(call.func, ast.Attribute) and call.func.attr == "verify"
        and any(keyword.arg == "_connection" for keyword in call.keywords)
        for call in _calls(paper_agent_helper)
    ))
    agent_submit_is_bound = bool(paper_submit
        and any(arg.arg == "agent_token" for arg in paper_submit.args.args + paper_submit.args.kwonlyargs)
        and any(isinstance(call.func, ast.Attribute) and call.func.attr == "_agent"
            and any(keyword.arg == "_connection" for keyword in call.keywords)
            for call in _calls(paper_submit)))
    findings.append({
        "control": "TokenPaperMarketEngine.submit_order.agent_transaction_authorization",
        "status": "PASS" if agent_helper_is_bound and agent_submit_is_bound else "FAIL",
        "agent_helper_transaction_bound": agent_helper_is_bound,
        "submit_transaction_bound": agent_submit_is_bound,
    })

    for agent_class_name, agent_method_name in (
        ("TokenPaperMarketEngine", "submit_order"),
        ("TokenParticipationRegistry", "declare"),
    ):
        agent_class = classes.get(agent_class_name)
        agent_helper = next((node for node in agent_class.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "_agent"), None) if agent_class else None
        agent_method = next((node for node in agent_class.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == agent_method_name), None) if agent_class else None
        helper_bound = bool(agent_helper and any(
            isinstance(call.func, ast.Attribute) and call.func.attr == "verify"
            and any(keyword.arg == "_connection" for keyword in call.keywords)
            for call in _calls(agent_helper)))
        method_bound = bool(agent_method
            and any(arg.arg == "agent_token" for arg in agent_method.args.args + agent_method.args.kwonlyargs)
            and any(isinstance(call.func, ast.Attribute) and call.func.attr == "_agent"
                and any(keyword.arg == "_connection" for keyword in call.keywords)
                for call in _calls(agent_method)))
        findings.append({
            "control": f"{agent_class_name}.{agent_method_name}.agent_transaction_authorization",
            "status": "PASS" if helper_bound and method_bound else "FAIL",
            "agent_helper_transaction_bound": helper_bound,
            "method_transaction_bound": method_bound,
        })

    token_review = classes.get("TokenReadinessReviewRegistry")
    token_review_agent_helper = next((node for node in token_review.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "_agent"), None) if token_review else None
    token_review_method = next((node for node in token_review.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "review"), None) if token_review else None
    token_review_helper_bound = bool(token_review_agent_helper and any(
        isinstance(call.func, ast.Attribute) and call.func.attr == "verify"
        and any(keyword.arg == "_connection" for keyword in call.keywords)
        for call in _calls(token_review_agent_helper)))
    token_review_call_bound = bool(token_review_method
        and any(arg.arg == "agent_token" for arg in token_review_method.args.args + token_review_method.args.kwonlyargs)
        and any(isinstance(call.func, ast.Attribute) and call.func.attr == "_agent"
            and any(keyword.arg == "_connection" for keyword in call.keywords)
            for call in _calls(token_review_method)))
    findings.append({
        "control": "TokenReadinessReviewRegistry.review.agent_transaction_authorization",
        "status": "PASS" if token_review_helper_bound and token_review_call_bound else "FAIL",
        "agent_helper_transaction_bound": token_review_helper_bound,
        "review_transaction_bound": token_review_call_bound,
    })

    registry_class = classes.get("AssetRegistry")
    monitor_method = next((node for node in registry_class.body
                           if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                           and node.name == "_health_monitor"), None) if registry_class else None
    if monitor_method is None:
        findings.append({"control": "AssetRegistry._health_monitor", "status": "MISSING_METHOD"})
    else:
        monitor_calls = _calls(monitor_method)
        monitor_verify_bound = any(
            isinstance(call.func, ast.Attribute) and call.func.attr == "verify"
            and any(keyword.arg == "_connection" for keyword in call.keywords)
            for call in monitor_calls
        )
        monitor_requires_transaction = any(
            isinstance(node, ast.Attribute) and node.attr == "in_transaction"
            for node in ast.walk(monitor_method)
        )
        monitor_literals = {node.value for node in ast.walk(monitor_method)
                            if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        exact_scope = {
            "system:health-monitor", "enterprise-operations", "service-management",
            "C2", "OPERATIONS",
        }.issubset(monitor_literals)
        findings.append({
            "control": "AssetRegistry.health_monitor.transaction_bound_runtime_session",
            "status": "PASS" if monitor_verify_bound and monitor_requires_transaction else "FAIL",
        })
        findings.append({
            "control": "AssetRegistry.health_monitor.exact_least_privilege_scope",
            "status": "PASS" if exact_scope else "FAIL",
        })
    health_method = next((node for node in registry_class.body
                          if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                          and node.name == "record_health_check"), None) if registry_class else None
    if health_method is not None:
        health_calls = _calls(health_method)
        monitor_helper_bound = any(
            isinstance(call.func, ast.Attribute) and call.func.attr == "_health_monitor"
            and any(keyword.arg == "_connection" for keyword in call.keywords)
            for call in health_calls
        )
        monitor_token_present = any(arg.arg == "monitor_session"
                                     for arg in health_method.args.args + health_method.args.kwonlyargs)
        findings.append({
            "control": "AssetRegistry.record_health_check.monitor_token_transaction_binding",
            "status": "PASS" if monitor_helper_bound and monitor_token_present else "FAIL",
        })

    auth = functions.get("build_service_authorizer")
    if auth is None:
        findings.append({"control": "build_service_authorizer", "status": "MISSING_FUNCTION"})
    else:
        calls = _calls(auth)
        verified_on_connection = any(
            isinstance(call.func, ast.Attribute) and call.func.attr == "verify"
            and any(keyword.arg == "_connection" and isinstance(keyword.value, ast.Name)
                    and keyword.value.id == "db" for keyword in call.keywords)
            for call in calls
        )
        compares_identity = any(
            isinstance(node, ast.Compare) and any(
                isinstance(part, ast.Attribute) and part.attr in {"owner_id", "agent_id"}
                for part in ast.walk(node)
            )
            for node in ast.walk(auth)
        )
        denies_unknown = any(
            isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)
            and _attribute_chain(node.exc.func).endswith("PermissionError")
            for node in ast.walk(auth)
        )
        requires_active_transaction = any(
            isinstance(node, ast.Attribute) and node.attr == "in_transaction"
            and isinstance(node.value, ast.Name) and node.value.id == "db"
            for node in ast.walk(auth)
        )
        checks_canonical_connection = any(
            isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "resolve"
            and any(isinstance(child, ast.Name) and child.id == "main_path"
                    for child in ast.walk(node))
            for node in ast.walk(auth)
        )
        findings.append({"control": "authorizer.session_verification_on_transaction",
                         "status": "PASS" if verified_on_connection else "FAIL"})
        findings.append({"control": "authorizer.verified_identity_binding",
                         "status": "PASS" if compares_identity else "FAIL"})
        findings.append({"control": "authorizer.unknown_action_deny",
                         "status": "PASS" if denies_unknown else "FAIL"})
        findings.append({"control": "authorizer.active_transaction_required",
                         "status": "PASS" if requires_active_transaction else "FAIL"})
        findings.append({"control": "authorizer.canonical_database_connection",
                         "status": "PASS" if checks_canonical_connection else "FAIL"})

    host = functions.get("build_runtime_host")
    host_calls = _calls(host) if host else []
    wired = {
        "service_authorizer": any(_attribute_chain(call.func).endswith("build_service_authorizer")
                                  for call in host_calls),
        "OwnerChannel": any(_attribute_chain(call.func).endswith("OwnerChannel") for call in host_calls),
        "CouncilGovernance": any(_attribute_chain(call.func).endswith("CouncilGovernance") for call in host_calls),
    }
    for name, present in wired.items():
        findings.append({"control": f"runtime_host.wiring.{name}", "status": "PASS" if present else "FAIL"})
    host_registry_keys = {
        key.value for node in ast.walk(host) if isinstance(node, ast.Dict)
        for key in node.keys if isinstance(key, ast.Constant) and isinstance(key.value, str)
    } if host else set()
    for service_name in ("owner_channel", "council_governance"):
        present = service_name in host_registry_keys
        findings.append({"control": f"runtime_host.registry.{service_name}",
                         "status": "PASS" if present else "FAIL"})
    adapter_exposed = "service_authorizer" in host_registry_keys
    findings.append({"control": "runtime_host.authorizer_not_exposed",
                     "status": "FAIL" if adapter_exposed else "PASS"})

    # TokenLaunchAgent is a legacy offline sandbox that accepts caller-supplied
    # actor labels. It must not be wired into RuntimeHost or Mission Control.
    legacy_refs: list[str] = []
    legacy_parse_errors: list[str] = []
    for rel in ("src/wi/runtime_host.py", "src/wi/mission_control.py"):
        try:
            surface = ast.parse((root / rel).read_text(encoding="utf-8"), filename=rel)
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            legacy_parse_errors.append(f"{rel}:{type(exc).__name__}")
            continue
        for node in ast.walk(surface):
            if isinstance(node, ast.Name) and node.id == "TokenLaunchAgent":
                legacy_refs.append(f"{rel}:TokenLaunchAgent")
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names = ([alias.name for alias in node.names] if isinstance(node, ast.Import)
                         else [node.module or ""])
                if any("token_launch_agent" in name.lower() or "TokenLaunchAgent" in name
                       for name in names):
                    legacy_refs.append(f"{rel}:import")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                if "token_launch_agent" in node.value.lower() or "TokenLaunchAgent" in node.value:
                    legacy_refs.append(f"{rel}:dynamic-reference")
    findings.append({
        "control": "TokenLaunchAgent.legacy_offline_not_runtime_or_http_wired",
        "status": "PASS" if not legacy_refs and not legacy_parse_errors else "FAIL",
        "references": sorted(set(legacy_refs)),
        "parse_errors": legacy_parse_errors,
    })

    # Token readiness services must reject missing or mismatched authority database identity.
    token_service_classes = (
        "TokenReadinessRegistry", "TokenomicsScenarioEngine", "TokenDisclosureRegistry",
        "TokenContractSpecRegistry", "TokenReadinessOverview", "TokenPaperMarketEngine",
        "TokenParticipationRegistry", "TokenReadinessReviewRegistry",
    )
    for class_name in token_service_classes:
        cls = classes.get(class_name)
        constructor = next((node for node in cls.body if isinstance(node, ast.FunctionDef)
                            and node.name == "__init__"), None) if cls else None
        uses_canonical_binding = bool(constructor and any(
            isinstance(call.func, ast.Name) and call.func.id == "require_canonical_authority_database"
            for call in _calls(constructor)
        ))
        findings.append({
            "control": f"{class_name}.canonical_authority_database_binding",
            "status": "PASS" if uses_canonical_binding else "FAIL",
        })

    status = "PASS" if not errors and all(item["status"] == "PASS" for item in findings) else "FAIL"
    return {
        "status": status,
        "scope": sorted(targets),
        "findings": findings,
        "parse_errors": errors,
        "limitations": [
            "Static AST checks cannot prove runtime reachability, caller token provenance or policy correctness.",
            "Passing this inventory is not security certification and does not replace tests or independent review.",
        ],
        "summary": {
            "control_count": len(findings),
            "pass_count": sum(item["status"] == "PASS" for item in findings),
            "fail_count": sum(item["status"] != "PASS" for item in findings),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    result = inventory(args.root)
    print(json.dumps(result, indent=2 if args.pretty else None, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
