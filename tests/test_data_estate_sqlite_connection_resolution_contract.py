"""Deferred static regressions for AXIOM-148 SQLite connection attribution batch 1."""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_COUNTS = {
    "src/wi/academy.py": 30,
    "src/wi/runtime.py": 23,
    "src/wi/artifact_vault.py": 22,
    "src/wi/research_intelligence.py": 16,
    "src/wi/resource_budgets.py": 15,
    "src/wi/runtime_key_rotation.py": 14,
    "src/wi/signals.py": 14,
    "src/wi/agent_memory.py": 13,
    "src/wi/context_registry.py": 13,
    "src/wi/scheduler.py": 12,
}
BATCH = ROOT / "config" / "wi_sqlite_connection_resolution_batch1_2026-12-14.json"
REGISTRY = ROOT / "config" / "wi_data_estate_writer_registry_2026-12-13.json"


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _connect_calls(path: Path) -> list[ast.Call]:
    tree = _tree(path)
    return [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "sqlite3"
        and node.func.attr == "connect"
    ]


def test_ten_module_slice_matches_172_exact_sqlite_connection_candidates() -> None:
    observed = {path: len(_connect_calls(ROOT / path)) for path in MODULE_COUNTS}
    assert observed == MODULE_COUNTS
    assert sum(observed.values()) == 172


def test_connection_targets_are_self_database_in_all_ten_modules() -> None:
    for relative in MODULE_COUNTS:
        calls = _connect_calls(ROOT / relative)
        assert calls
        assert all(call.args and ast.unparse(call.args[0]) == "self.database" for call in calls)


def test_runtime_host_direct_database_bindings_map_to_wi_ops() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    for fragment in (
        "scheduler=TaskScheduler(database,",
        "sessions=SessionAuthority(secret_bytes,principals,database=database)",
        "resource_budgets=ResourceBudgetLedger(database=database",
        "context_registry=ContextRegistry(database=database",
        "key_rotation=RuntimeKeyRotationCoordinator(database=database",
        "agent_memory=(AgentMemoryIndex(database,",
        "academy=(AcademyService(database,",
        "runtime=AgentRuntime(database=database",
    ):
        assert fragment in source


def test_artifact_vault_is_composed_on_wi_ops_and_founder_personal_instances() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    assert "artifact_vault=EncryptedArtifactVault(database=database" in source
    assert "founder_personal_vault=(EncryptedArtifactVault(founder_personal_database," in source
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    item = next(x for x in batch["modules"] if x["path"] == "src/wi/artifact_vault.py")
    assert item["connection_count"] == 22
    assert item["store_bindings"] == ["WI-OPS", "FOUNDER-PERSONAL"]


def test_research_intelligence_is_bound_by_mission_control_composition() -> None:
    source = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert "httpd.research_intelligence=ResearchIntelligence(database,httpd.ledger" in source
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    item = next(x for x in batch["modules"] if x["path"] == "src/wi/research_intelligence.py")
    assert item["store_bindings"] == ["WI-OPS"]


def test_research_signal_service_requires_ledger_identity_but_has_no_reviewed_root_binding() -> None:
    source = (ROOT / "src/wi/signals.py").read_text(encoding="utf-8")
    runtime_host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    mission_control = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert "Path(database).resolve()!=Path(ledger.database).resolve()" in source
    assert "ResearchSignalService(" not in runtime_host
    assert "ResearchSignalService(" not in mission_control
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    item = next(x for x in batch["modules"] if x["path"] == "src/wi/signals.py")
    assert item["resolution_status"] == "CALLER_NOT_FOUND_IN_REVIEWED_COMPOSITION_ROOTS"
    assert item["explicit_transaction_boundary_candidates"] == 0
    assert "as db, db:" in source


def test_registry_and_batch_report_remain_partial_and_unexecuted() -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
    assert batch["summary"]["reviewed_connection_candidates"] == 172
    assert batch["summary"]["remaining_unreviewed_connection_candidates"] == 311
    assert batch["execution_performed"] is False
