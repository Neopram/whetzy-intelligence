"""Deferred static regressions for AXIOM-153 SQLite connection attribution batch 1."""
from __future__ import annotations
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_LINES = {
    "src/wi/commercial_reconciliation.py": [166],
    "src/wi/commercial_workspace.py": [61],
    "src/wi/contribution_integrity.py": [69],
    "src/wi/customer_success.py": [43],
    "src/wi/executive_telemetry.py": [62],
    "src/wi/external_provider_registry.py": [26],
    "src/wi/financial_operations_workspace.py": [49],
    "src/wi/founder_portfolio_reconciliation.py": [52],
    "src/wi/founder_portfolio_snapshots.py": [49],
    "src/wi/institutional_governance.py": [86],
    "src/wi/institutional_market_data.py": [21],
    "src/wi/jarvis_mission_contracts.py": [82],
    "src/wi/knowledge.py": [94],
    "src/wi/ledger.py": [66],
    "src/wi/mailbox.py": [195],
    "src/wi/marketplace_job_contracts.py": [18],
    "src/wi/missions.py": [91],
    "src/wi/opportunity_registry.py": [54],
    "src/wi/prototype_dossier.py": [93],
    "src/wi/release_readiness.py": [53, 133],
    "src/wi/revenue_assurance.py": [63, 146],
}
BATCH = ROOT / "config" / "wi_sqlite_connection_resolution_batch7_2026-12-14.json"
REGISTRY = ROOT / "config" / "wi_data_estate_writer_registry_2026-12-13.json"

def _connection_lines(relative: str) -> list[int]:
    tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
    calls = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "sqlite3"
        and node.func.attr == "connect"
    ]
    return sorted(node.lineno for node in calls)

def test_twenty_one_module_slice_matches_23_exact_sqlite_connection_candidates() -> None:
    observed = {path: _connection_lines(path) for path in MODULE_LINES}
    assert observed == MODULE_LINES
    assert sum(map(len, observed.values())) == 23

def test_runtime_host_binds_wi_ops_services_and_mission_control_knowledge_store() -> None:
    host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    mission = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    for fragment in (
        "CommercialSettlementReconciliation(database,accounting=accounting_book",
        "CommercialOpportunityWorkspace(database,owner_sessions=owner_sessions",
        "ContributionIntegrityAnalyzer(ledger=ledger,owner_sessions=owner_sessions",
        "CustomerSuccessService(database,owner_sessions=owner_sessions",
        "ExecutiveTelemetry(str(database),ledger=ledger",
        "ExternalProviderRegistry(database,owner_sessions=owner_sessions",
        "FinancialOperationsWorkspace(database,owner_sessions=owner_sessions",
        "InstitutionalGovernanceEngine(database,ledger",
        "AgentMailbox(database,sessions",
        "MarketplaceJobContracts(database,owner_sessions=owner_sessions",
        "MissionStore(database,ledger,owner_id=owner_id)",
        "OpportunityRegistry(database,ledger=ledger",
        "PrototypeDossierService(database,foundry=venture_foundry,ledger=ledger",
        "ReleaseReadinessService(database,product_lifecycle=product_lifecycle",
        "RevenueAssurance(database)",
    ):
        assert fragment in host
    assert "KnowledgeStore(database,httpd.ledger,owner_id=owner_id)" in mission

def test_founder_personal_connections_attach_canonical_wi_ops_authority() -> None:
    host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    snapshots = (ROOT / "src/wi/founder_portfolio_snapshots.py").read_text(encoding="utf-8")
    reconciliation = (ROOT / "src/wi/founder_portfolio_reconciliation.py").read_text(encoding="utf-8")
    assert "FounderPortfolioSnapshotRegistry(founder_personal_database" in host
    assert "operational_database=database" in host
    assert "FounderPortfolioReconciliationRegistry(str(founder_personal_database)" in host
    assert 'ATTACH DATABASE ? AS wi_owner_auth' in snapshots
    assert "self.snapshots._authorized_connection(write=False)" in reconciliation
    assert "self.snapshots._authorized_connection(write=True)" in reconciliation

def test_eventledger_class_has_two_runtime_store_instances() -> None:
    host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    ledger = (ROOT / "src/wi/ledger.py").read_text(encoding="utf-8")
    assert "ledger=EventLedger(database)" in host
    assert "founder_personal_ledger=(EventLedger(founder_personal_database)" in host
    assert "connection = sqlite3.connect(self.database" in ledger

def test_aqil_market_data_catalog_uses_dedicated_store_and_attached_authority() -> None:
    host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    market = (ROOT / "src/wi/institutional_market_data.py").read_text(encoding="utf-8")
    helper = (ROOT / "src/wi/aqil_authorization.py").read_text(encoding="utf-8")
    assert "InstitutionalMarketDataCatalog(aqil_market_data_database" in host
    assert "return connect_aqil_authorized(" in market
    assert 'ATTACH DATABASE ? AS wi_operating_auth' in helper

def test_jarvis_mission_contract_is_constructed_by_mission_control_on_canonical_authority() -> None:
    source = (ROOT / "src/wi/jarvis_mission_contracts.py").read_text(encoding="utf-8")
    mission = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert "coordination.database" in source
    assert "executive_authority.database" in source
    assert "JarvisMissionContractService(coordination=self.server.coordination" in mission
    assert mission.count("JarvisMissionContractService(") == 2
    assert "executive_authority=authority,owner_id=expected_owner" in mission

def test_release_and_revenue_services_keep_both_exact_connection_sites() -> None:
    assert _connection_lines("src/wi/release_readiness.py") == [53, 133]
    assert _connection_lines("src/wi/revenue_assurance.py") == [63, 146]

def test_batch_and_writer_registry_remain_partial_and_fail_closed() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    assert batch["summary"]["cumulative_reviewed"] == 459
    assert batch["summary"]["remaining_unreviewed"] == 24
    assert batch["summary"]["cumulative_unresolved_candidates"] == 26
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
