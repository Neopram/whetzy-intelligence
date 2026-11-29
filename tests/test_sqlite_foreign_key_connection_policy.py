"""Regression coverage for connection-local SQLite foreign-key enforcement."""
from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.accounting import DoubleEntryBook
from wi.agent_economy import ContributionLedger
from wi.artifact_vault import ArtifactVault
from wi.commercial_orders import CommercialOrderService
from wi.commercial_reconciliation import CommercialSettlementReconciliation
from wi.founder_portfolio_reconciliation import FounderPortfolioReconciliationRegistry
from wi.founder_portfolio_snapshots import FounderPortfolioSnapshotRegistry
from wi.institutional import DecisionJournal, InstitutionalGraph
from wi.institutional_governance import InstitutionalGovernanceEngine
from wi.knowledge import KnowledgeStore
from wi.ledger import EventLedger
from wi.opportunity_registry import OpportunityRegistry
from wi.resource_budgets import ResourceBudgetLedger
from wi.runtime import AgentRuntime, OwnerSessionAuthority
from wi.venture import VentureFoundry
from wi.asset_registry import AssetRegistry


class SQLiteForeignKeyConnectionPolicyTests(unittest.TestCase):
    def test_every_foreign_key_store_enables_enforcement_on_each_connection(self):
        stores = (
            EventLedger,
            InstitutionalGraph,
            DecisionJournal,
            InstitutionalGovernanceEngine,
            OpportunityRegistry,
            VentureFoundry,
            CommercialOrderService,
            FounderPortfolioSnapshotRegistry,
            FounderPortfolioReconciliationRegistry,
            DoubleEntryBook,
            KnowledgeStore,
            ContributionLedger,
            CommercialSettlementReconciliation,
            AssetRegistry,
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
