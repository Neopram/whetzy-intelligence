"""Deferred static regressions for AXIOM-150 SQLite connection attribution batch 1.

Owner order: authored now, never collect or execute until final authorization.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_LINES = {
    "src/wi/profiles.py": [48, 96, 119, 135, 160, 189, 234],
    "src/wi/public_web_research.py": [18, 29, 58, 76, 84, 91, 98],
    "src/wi/runtime_supervisor.py": [43, 59, 100, 117, 188, 225, 280],
    "src/wi/skill_candidates.py": [60, 151, 162, 203, 238, 262, 276],
    "src/wi/training.py": [57, 176, 204, 233, 283, 331],
    "src/wi/treasury_compartments.py": [40, 102, 127, 142, 169, 190],
    "src/wi/worker_supervisor.py": [25, 35, 50, 84, 97, 118],
    "src/wi/accounting_chart_templates.py": [30, 82, 102, 117, 131],
    "src/wi/executive_briefing.py": [28, 50, 86, 152, 172],
    "src/wi/policy.py": [81, 132, 188, 219, 235],
}
BATCH = ROOT / "config" / "wi_sqlite_connection_resolution_batch4_2026-12-14.json"
REGISTRY = ROOT / "config" / "wi_data_estate_writer_registry_2026-12-13.json"


def _connection_calls(relative: str) -> list[ast.Call]:
    tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "sqlite3"
        and node.func.attr == "connect"
    ]


def test_ten_module_slice_matches_61_exact_sqlite_connection_candidates() -> None:
    observed = {
        path: [call.lineno for call in _connection_calls(path)]
        for path in MODULE_LINES
    }
    assert observed == MODULE_LINES
    assert sum(map(len, observed.values())) == 61


def test_all_61_connection_candidates_use_the_instance_database_argument() -> None:
    for relative in MODULE_LINES:
        calls = _connection_calls(relative)
        assert calls
        assert all(call.args and ast.unparse(call.args[0]) == "self.database" for call in calls)


def test_runtime_host_binds_the_runtime_services_to_its_canonical_database() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    assert "database=Path(database).resolve()" in source
    for fragment in (
        "ProfileStore(database,ledger,owner_sessions=owner_sessions)",
        "KnowledgeRegistry(database,ledger)",
        "PolicyEngine(database,owner_id=owner_id,owner_sessions=owner_sessions,ledger=ledger)",
        "RuntimeSupervisor(database=database,ledger=ledger,runtime=runtime,",
        "SkillCandidateRegistry(database,artifact_store=skill_candidate_artifacts,",
        "TreasuryCompartmentRegistry(database,owner_sessions=owner_sessions,runtime_sessions=sessions,",
        "AccountingChartTemplateRegistry(database,owner_sessions=owner_sessions,",
        "ExecutiveBriefing(database,owner_sessions=owner_sessions,",
    ):
        assert fragment in source


def test_mission_control_binds_public_web_research_to_wi_ops_database() -> None:
    source = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert 'database=root/"wi.sqlite3"' in source
    assert "PublicWebResearch(database,httpd.ledger,daily_limit=30," in source


def test_worker_heartbeat_variants_share_the_runtime_host_database() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    assert "HeadquartersWorkerHeartbeat(database=database,ledger=ledger," in source
    assert "DurableWorkerHeartbeat(database=database,ledger=ledger)" in source
    assert "worker_pool=(WorkerSupervisor(" in source
    assert "if worker_execution_ready and principals else None)" in source


def test_worker_thread_start_sites_are_explicit_and_inventory_visible() -> None:
    source = (ROOT / "src/wi/worker_supervisor.py").read_text(encoding="utf-8")
    assert "threading.Thread(" in source
    assert "self._thread.start()" in source
    assert "ThreadPoolExecutor(" in source
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    lifecycle = batch["candidate_triage"]["lifecycle"]
    assert lifecycle["construction_candidates"] == 2
    assert lifecycle["start_candidates"] == 2


def test_skill_candidate_artifacts_remain_a_separate_root_from_wi_ops() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    assert 'ArtifactStore(database.parent/"skill-candidate-artifacts")' in source
    assert "SkillCandidateRegistry(database,artifact_store=skill_candidate_artifacts," in source


def test_registry_and_batch_four_remain_partial_and_unexecuted() -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
    assert batch["summary"]["cumulative_reviewed"] == 369
    assert batch["summary"]["remaining_unreviewed"] == 114
    assert batch["execution_performed"] is False
