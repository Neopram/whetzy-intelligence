"""Deferred static regressions for AXIOM-154 SQLite connection attribution batch 1."""
from __future__ import annotations
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_LINES = {
    "src/wi/review_authorities.py": [20, 192],
    "src/wi/schedule_registry.py": [24],
    "src/wi/subscription_operations.py": [27],
    "src/wi/succession.py": [19],
    "src/wi/token_contract_specs.py": [61, 119, 139],
    "src/wi/token_disclosures.py": [53],
    "src/wi/token_launch_agent.py": [76],
    "src/wi/token_paper_market.py": [41],
    "src/wi/token_participation.py": [36, 72, 97],
    "src/wi/token_readiness.py": [56],
    "src/wi/token_readiness_overview.py": [66],
    "src/wi/token_readiness_reviews.py": [45, 112, 132],
    "src/wi/tokenomics_scenarios.py": [47],
    "src/wi/venture.py": [33],
    "src/wi/venture_asset_intake.py": [46],
    "src/wi/whetzy_stewardship.py": [62, 78],
}
BATCH = ROOT / "config" / "wi_sqlite_connection_resolution_batch8_2026-12-14.json"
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

def test_sixteen_module_slice_matches_24_exact_sqlite_connection_candidates() -> None:
    observed = {path: _connection_lines(path) for path in MODULE_LINES}
    assert observed == MODULE_LINES
    assert sum(map(len, observed.values())) == 24

def test_runtime_host_binds_authorities_schedule_subscription_succession_and_token_services() -> None:
    host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    for fragment in (
        "SuccessionRegistry(database,ledger,owner_id=owner_id)",
        "OwnerGrantedReviewerAuthority(database,owner_sessions=owner_sessions",
        "RuntimeArtifactAuthorshipAuthority(database)",
        "TokenReadinessRegistry(database,owner_sessions=owner_sessions",
        "TokenomicsScenarioEngine(database,owner_sessions=owner_sessions",
        "TokenContractSpecRegistry(database,owner_sessions=owner_sessions",
        "TokenReadinessReviewRegistry(database,owner_sessions=owner_sessions",
        "TokenParticipationRegistry(database,owner_sessions=owner_sessions",
        "TokenPaperMarketEngine(database,owner_sessions=owner_sessions",
        "TokenDisclosureRegistry(database,owner_sessions=owner_sessions",
        "TokenReadinessOverview(database,owner_sessions=owner_sessions",
        "SubscriptionOperations(database,owner_sessions=owner_sessions",
        "ScheduleRegistry(database=database,ledger=ledger",
        "VentureFoundry(database,ledger,owner_id=owner_id",
        "VentureAssetIntake(foundry=venture_foundry,registry=asset_registry",
    ):
        assert fragment in host

def test_mission_control_stewardship_is_wi_ops_and_owner_mutations_fail_closed() -> None:
    mission = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    source = (ROOT / "src/wi/whetzy_stewardship.py").read_text(encoding="utf-8")
    assert "WhetzyStewardship(database,httpd.ledger,owner_id=None)" in mission
    assert "Path(self.database).resolve() != Path(self.ledger.database).resolve()" in source
    assert "if self.owner_id is None or actor_id != self.owner_id:" in source

def test_token_launch_agent_remains_unresolved_and_not_primary_root_composed() -> None:
    source = (ROOT / "src/wi/token_launch_agent.py").read_text(encoding="utf-8")
    host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    mission = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert "class TokenLaunchAgent" in source
    assert "def __init__(self, database: str | Path)" in source
    assert "TokenLaunchAgent(" not in host
    assert "TokenLaunchAgent(" not in mission

def test_schedule_poller_thread_is_lifecycle_gated_and_has_shutdown_path() -> None:
    schedule = (ROOT / "src/wi/schedule_registry.py").read_text(encoding="utf-8")
    operations = (ROOT / "src/wi/runtime_operations.py").read_text(encoding="utf-8")
    assert "threading.Thread(" in schedule
    assert "self._thread.start()" in schedule
    assert "self.lifecycle.status().get(\"state\") != \"READY\"" in operations
    assert "self not in getattr(self.lifecycle, \"managed_services\", [])" in operations
    assert "self.schedule_poller.stop()" in operations
    assert "self.schedule_poller.wait_stopped(timeout_seconds=30)" in operations

def test_venture_services_share_canonical_eventledger_and_owner_runtime_database() -> None:
    venture = (ROOT / "src/wi/venture.py").read_text(encoding="utf-8")
    intake = (ROOT / "src/wi/venture_asset_intake.py").read_text(encoding="utf-8")
    assert "VentureFoundry and EventLedger must share one database" in venture
    assert "VentureFoundry and OwnerSessionAuthority must share one database" in venture
    assert "VentureFoundry and RuntimeSessionAuthority must share one database" in venture
    assert "self.foundry.database" in intake
    assert "VentureFoundry and AssetRegistry must share one database" in intake

def test_review_authorities_and_token_services_use_canonical_authority_database() -> None:
    authorities = (ROOT / "src/wi/review_authorities.py").read_text(encoding="utf-8")
    for relative in (
        "src/wi/token_contract_specs.py",
        "src/wi/token_disclosures.py",
        "src/wi/token_paper_market.py",
        "src/wi/token_participation.py",
        "src/wi/token_readiness.py",
        "src/wi/token_readiness_overview.py",
        "src/wi/token_readiness_reviews.py",
        "src/wi/tokenomics_scenarios.py",
    ):
        source = (ROOT / relative).read_text(encoding="utf-8")
        assert "require_canonical_authority_database" in source
    assert "OwnerSessionAuthority" in authorities
    assert "RuntimeSessionAuthority" in authorities

def test_all_483_connection_candidates_are_triaged_but_registry_remains_fail_closed() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    assert batch["summary"]["cumulative_reviewed"] == 483
    assert batch["summary"]["remaining_unreviewed"] == 0
    assert batch["summary"]["cumulative_unresolved_candidates"] == 27
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
