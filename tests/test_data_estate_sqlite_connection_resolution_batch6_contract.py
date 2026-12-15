"""Deferred static regressions for AXIOM-152 SQLite connection attribution batch 1."""
from __future__ import annotations
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_LINES = {
    "scripts/audit_sqlite_foreign_key_integrity.py": [45],
    "scripts/backup_wi.py": [41, 44],
    "src/wi/accounting.py": [64],
    "src/wi/accounting_document_registry.py": [30],
    "src/wi/agent_contribution_projection.py": [75],
    "src/wi/agent_economy.py": [37],
    "src/wi/aqil_authorization.py": [45],
    "src/wi/aqil_experiment_registry.py": [36],
    "src/wi/aqil_paper_portfolio.py": [32],
    "src/wi/aqil_research_pipeline.py": [27],
    "src/wi/aqil_risk_governance.py": [49],
    "src/wi/asset_development.py": [99],
    "src/wi/asset_lifecycle.py": [109],
    "src/wi/asset_registry.py": [124],
    "src/wi/asset_review.py": [175],
    "src/wi/business_studio.py": [58],
    "src/wi/cash_flow_forecast.py": [69],
    "src/wi/channel_governance.py": [33],
    "src/wi/commercial_catalog.py": [34],
    "src/wi/commercial_event_ledger.py": [82, 169],
    "src/wi/commercial_evidence.py": [216],
    "src/wi/commercial_orders.py": [45],
}
BATCH = ROOT / "config" / "wi_sqlite_connection_resolution_batch6_2026-12-14.json"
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

def test_twenty_two_module_slice_matches_24_exact_sqlite_connection_candidates() -> None:
    observed = {path: _connection_lines(path) for path in MODULE_LINES}
    assert observed == MODULE_LINES
    assert sum(map(len, observed.values())) == 24

def test_runtime_host_binds_accounting_asset_and_commercial_services_to_wi_ops() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    for fragment in (
        "AgentContributionProjection(ledger=ledger,owner_sessions=owner_sessions",
        "AssetRegistry(database,owner_id=owner_id,owner_sessions=owner_sessions",
        "CommercialEvidenceLedger(database,owner_id=owner_id)",
        "AssetDevelopmentEngine(database,registry=asset_registry",
        "ProductLifecycle(database,registry=asset_registry",
        "AssetReviewService(database,product_lifecycle=product_lifecycle",
        "BusinessStudioWorkspace(database,owner_sessions=owner_sessions",
        "CommercialCatalogService(database,owner_sessions=owner_sessions",
        "CommercialOrderService(database,owner_sessions=owner_sessions,owner_id=owner_id,ledger=ledger)",
        "DoubleEntryBook(database)",
        "AccountingDocumentRegistry(database,owner_sessions=owner_sessions",
        "ChannelGovernanceService(database,owner_sessions=owner_sessions",
        "CashFlowForecastService(database,owner_sessions=owner_sessions",
    ):
        assert fragment in source

def test_aqil_domain_store_is_separate_and_attaches_canonical_wi_ops_authority() -> None:
    helper = (ROOT / "src/wi/aqil_authorization.py").read_text(encoding="utf-8")
    host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    assert 'ATTACH DATABASE ? AS wi_operating_auth' in helper
    assert "canonical_authority_database(" in helper
    assert "AQILExperimentRegistry(str(aqil_market_data_database)" in host
    assert "AQILResearchPipeline(str(aqil_market_data_database)" in host
    assert "AQILPaperPortfolio(str(aqil_market_data_database)" in host
    assert "AQILRiskGovernance(str(aqil_market_data_database)" in host
    for relative in (
        "src/wi/aqil_experiment_registry.py",
        "src/wi/aqil_paper_portfolio.py",
        "src/wi/aqil_research_pipeline.py",
        "src/wi/aqil_risk_governance.py",
    ):
        assert "connect_aqil_authorized(" in (ROOT / relative).read_text(encoding="utf-8")

def test_aqil_risk_schema_initialization_is_distinguished_from_authorized_operations() -> None:
    source = (ROOT / "src/wi/aqil_risk_governance.py").read_text(encoding="utf-8")
    assert "with closing(sqlite3.connect(self.database" in source
    assert "return connect_aqil_authorized(" in source

def test_manual_integrity_and_backup_scripts_are_not_resident_database_writers() -> None:
    audit = (ROOT / "scripts/audit_sqlite_foreign_key_integrity.py").read_text(encoding="utf-8")
    backup = (ROOT / "scripts/backup_wi.py").read_text(encoding="utf-8")
    assert '?mode=ro' in audit
    assert '?mode=ro' in backup
    assert "source_db.backup(destination_db" in backup
    assert 'with manifest_temp.open("xb")' in backup
    assert "os.replace(manifest_temp, manifest_path)" in backup

def test_legacy_contribution_ledger_remains_unresolved_and_not_primary_host_composed() -> None:
    legacy = (ROOT / "src/wi/agent_economy.py").read_text(encoding="utf-8")
    host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    mission = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert "class ContributionLedger" in legacy
    assert "ContributionLedger(" not in host
    assert "ContributionLedger(" not in mission

def test_commercial_projection_uses_the_canonical_eventledger_file_and_active_transaction() -> None:
    projection = (ROOT / "src/wi/commercial_event_ledger.py").read_text(encoding="utf-8")
    orders = (ROOT / "src/wi/commercial_orders.py").read_text(encoding="utf-8")
    assert "sqlite3.connect(path, timeout=10)" in projection
    assert "sqlite3.connect(ledger.database, timeout=10)" in projection
    assert "if not db.in_transaction:" in projection
    assert "ensure_commercial_projection_schema(self.database)" in orders
    assert "Path(ledger_database).resolve() != Path(self.database).resolve()" in orders

def test_batch_and_writer_registry_remain_partial_and_fail_closed() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    assert batch["summary"]["cumulative_reviewed"] == 436
    assert batch["summary"]["remaining_unreviewed"] == 47
    assert batch["summary"]["cumulative_unresolved_candidates"] == 26
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
