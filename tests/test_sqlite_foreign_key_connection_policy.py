"""Regression coverage for connection-local SQLite foreign-key enforcement."""
from __future__ import annotations

import ast
import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.accounting import DoubleEntryBook
from wi.accounting_document_registry import AccountingDocumentRegistry
from wi.channel_governance import ChannelGovernanceService
from wi.customer_success import CustomerSuccessService
from wi.aqil_experiment_registry import AQILExperimentRegistry
from wi.aqil_paper_portfolio import AQILPaperPortfolio
from wi.aqil_research_pipeline import AQILResearchPipeline
from wi.agent_economy import ContributionLedger
from wi.commercial_orders import CommercialOrderService
from wi.commercial_catalog import CommercialCatalogService
from wi.commercial_evidence import CommercialEvidenceLedger
from wi.commercial_reconciliation import CommercialSettlementReconciliation
from wi.founder_portfolio_reconciliation import FounderPortfolioReconciliationRegistry
from wi.founder_portfolio_snapshots import FounderPortfolioSnapshotRegistry
from wi.external_provider_registry import ExternalProviderRegistry
from wi.institutional import DecisionJournal, InstitutionalGraph
from wi.institutional_governance import InstitutionalGovernanceEngine
from wi.knowledge import KnowledgeStore
from wi.ledger import EventLedger
from wi.mailbox import AgentMailbox
from wi.marketplace_job_contracts import MarketplaceJobContracts
from wi.opportunity_registry import OpportunityRegistry
from wi.prototype_dossier import PrototypeDossierService
from wi.review_authorities import OwnerGrantedReviewerAuthority
from wi.schedule_registry import ScheduleRegistry
from wi.succession import SuccessionRegistry
from wi.venture import VentureFoundry
from wi.token_readiness import TokenReadinessRegistry
from wi.token_disclosures import TokenDisclosureRegistry
from wi.token_paper_market import TokenPaperMarketEngine
from wi.tokenomics_scenarios import TokenomicsScenarioEngine
from wi.token_launch_agent import TokenLaunchAgent
from wi.subscription_operations import SubscriptionOperations
from wi.asset_registry import AssetRegistry
from wi.asset_development import AssetDevelopmentEngine
from wi.asset_review import AssetReviewService
from wi.asset_lifecycle import ProductLifecycle


class SQLiteForeignKeyConnectionPolicyTests(unittest.TestCase):
    def test_foreign_key_store_methods_do_not_bypass_connection_factory(self):
        source_root = Path(__file__).resolve().parents[1] / "src" / "wi"
        contracts = {
            "ledger.py": {"EventLedger"},
            "commercial_evidence.py": {"CommercialEvidenceLedger"},
            "mailbox.py": {"AgentMailbox"},
            "prototype_dossier.py": {"PrototypeDossierService"},
            "accounting_document_registry.py": {"AccountingDocumentRegistry"},
            "channel_governance.py": {"ChannelGovernanceService"},
            "customer_success.py": {"CustomerSuccessService"},
            "review_authorities.py": {"OwnerGrantedReviewerAuthority"},
            "schedule_registry.py": {"ScheduleRegistry"},
            "succession.py": {"SuccessionRegistry"},
            "institutional.py": {"InstitutionalGraph", "DecisionJournal"},
            "institutional_governance.py": {"InstitutionalGovernanceEngine"},
            "opportunity_registry.py": {"OpportunityRegistry"},
            "venture.py": {"VentureFoundry"},
            "commercial_orders.py": {"CommercialOrderService"},
            "commercial_catalog.py": {"CommercialCatalogService"},
            "marketplace_job_contracts.py": {"MarketplaceJobContracts"},
            "subscription_operations.py": {"SubscriptionOperations"},
            "founder_portfolio_snapshots.py": {"FounderPortfolioSnapshotRegistry"},
            "founder_portfolio_reconciliation.py": {"FounderPortfolioReconciliationRegistry"},
            "accounting.py": {"DoubleEntryBook"},
            "knowledge.py": {"KnowledgeStore"},
            "agent_economy.py": {"ContributionLedger"},
            "commercial_reconciliation.py": {"CommercialSettlementReconciliation"},
            "asset_registry.py": {"AssetRegistry"},
            "asset_development.py": {"AssetDevelopmentEngine"},
            "asset_review.py": {"AssetReviewService"},
            "asset_lifecycle.py": {"ProductLifecycle"},
            "aqil_experiment_registry.py": {"AQILExperimentRegistry"},
            "aqil_paper_portfolio.py": {"AQILPaperPortfolio"},
            "aqil_research_pipeline.py": {"AQILResearchPipeline"},
            "external_provider_registry.py": {"ExternalProviderRegistry"},
            "token_readiness.py": {"TokenReadinessRegistry"},
            "token_disclosures.py": {"TokenDisclosureRegistry"},
            "token_paper_market.py": {"TokenPaperMarketEngine"},
            "tokenomics_scenarios.py": {"TokenomicsScenarioEngine"},
            "token_launch_agent.py": {"TokenLaunchAgent"},
        }
        for filename, class_names in contracts.items():
            tree = ast.parse((source_root / filename).read_text(encoding="utf-8"))
            classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
            for class_name in class_names:
                with self.subTest(file=filename, store=class_name):
                    class_node = classes[class_name]
                    factory = next(
                        node for node in class_node.body
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and node.name == "_connect"
                    )
                    direct_connect_lines = [
                        node.lineno for node in ast.walk(class_node)
                        if isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "connect"
                        and isinstance(node.func.value, ast.Name)
                        and node.func.value.id == "sqlite3"
                    ]
                    self.assertTrue(direct_connect_lines)
                    self.assertTrue(all(
                        factory.lineno <= line <= factory.end_lineno
                        for line in direct_connect_lines
                    ), f"{class_name} bypasses its _connect policy")

    def test_schedule_poller_uses_registry_connection_policy(self):
        source_root = Path(__file__).resolve().parents[1] / "src" / "wi"
        tree = ast.parse((source_root / "schedule_registry.py").read_text(encoding="utf-8"))
        poller = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                      and node.name == "SchedulePoller")
        direct_connections = [
            node.lineno for node in ast.walk(poller)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "connect"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "sqlite3"
        ]
        self.assertEqual(direct_connections, [])
        registry_connections = [
            node for node in ast.walk(poller)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "_connect"
            and isinstance(node.func.value, ast.Attribute)
            and node.func.value.attr == "registry"
        ]
        self.assertTrue(registry_connections)

    def test_every_foreign_key_store_enables_enforcement_on_each_connection(self):
        stores = (
            EventLedger,
            CommercialEvidenceLedger,
            AgentMailbox,
            PrototypeDossierService,
            AccountingDocumentRegistry,
            ChannelGovernanceService,
            CustomerSuccessService,
            OwnerGrantedReviewerAuthority,
            ScheduleRegistry,
            SuccessionRegistry,
            InstitutionalGraph,
            DecisionJournal,
            InstitutionalGovernanceEngine,
            OpportunityRegistry,
            VentureFoundry,
            CommercialOrderService,
            CommercialCatalogService,
            MarketplaceJobContracts,
            SubscriptionOperations,
            FounderPortfolioSnapshotRegistry,
            FounderPortfolioReconciliationRegistry,
            DoubleEntryBook,
            KnowledgeStore,
            ContributionLedger,
            CommercialSettlementReconciliation,
            AssetRegistry,
            AssetDevelopmentEngine,
            AssetReviewService,
            ProductLifecycle,
            AQILExperimentRegistry,
            AQILPaperPortfolio,
            AQILResearchPipeline,
            ExternalProviderRegistry,
            TokenReadinessRegistry,
            TokenDisclosureRegistry,
            TokenPaperMarketEngine,
            TokenomicsScenarioEngine,
            TokenLaunchAgent,
        )
        with tempfile.TemporaryDirectory() as tmp:
            for index, store_type in enumerate(stores):
                with self.subTest(store=store_type.__name__):
                    store = object.__new__(store_type)
                    store.database = str(Path(tmp) / f"store-{index}.sqlite3")
                    with store._connect() as db:
                        self.assertEqual(db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
                        db.execute("CREATE TABLE fk_parent (id TEXT PRIMARY KEY)")
                        db.execute(
                            "CREATE TABLE fk_child (parent_id TEXT REFERENCES fk_parent(id))"
                        )
                        with self.assertRaises(sqlite3.IntegrityError):
                            db.execute("INSERT INTO fk_child(parent_id) VALUES ('missing')")


if __name__ == "__main__":
    unittest.main()
