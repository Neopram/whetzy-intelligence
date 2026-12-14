"""Deferred static regressions for AXIOM-149 SQLite connection attribution batch 1."""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_COUNTS = {
    "src/wi/accounting_period_close.py": 6,
    "src/wi/accounting_policy_registry.py": 6,
    "src/wi/agent_economy_policies.py": 6,
    "src/wi/coordination.py": 6,
    "src/wi/marketplace_deliverable_assurance.py": 6,
    "src/wi/model_orchestration.py": 6,
    "src/wi/owner_auth.py": 6,
    "src/wi/read_only_pilot.py": 6,
    "src/wi/reconciliation.py": 6,
    "src/wi/reflections.py": 6,
}
BATCH = ROOT / "config" / "wi_sqlite_connection_resolution_batch3_2026-12-14.json"
REGISTRY = ROOT / "config" / "wi_data_estate_writer_registry_2026-12-13.json"


def _connect_calls(relative: str) -> list[ast.Call]:
    tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
    return [node for node in ast.walk(tree) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "sqlite3" and node.func.attr == "connect"]


def test_ten_module_slice_matches_60_exact_sqlite_connection_candidates() -> None:
    observed = {path: len(_connect_calls(path)) for path in MODULE_COUNTS}
    assert observed == MODULE_COUNTS
    assert sum(observed.values()) == 60


def test_connection_calls_use_self_database_in_all_ten_modules() -> None:
    for relative in MODULE_COUNTS:
        calls = _connect_calls(relative)
        assert calls
        assert all(call.args and ast.unparse(call.args[0]) == "self.database" for call in calls)


def test_runtime_host_binds_accounting_marketplace_pilot_reconciliation_and_reflections() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    for fragment in (
        "AccountingPeriodCloseService(database,",
        "AccountingPolicyRegistry(database,",
        "AgentEconomyPolicyRegistry(database,",
        "MarketplaceDeliverableAssurance(database,",
        "ReadOnlyPilot(database=database,ledger=ledger",
        "ActionReconciler(database,owner_id=owner_id,ledger=ledger)",
        "ReflectionJournal(database,missions=missions,artifact_vault=artifact_vault,",
    ):
        assert fragment in source


def test_mission_control_binds_owner_authority_and_coordination_to_same_database() -> None:
    source = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert "OwnerSessionAuthority(session_secret,database" in source
    assert "CoordinationFabric(database,httpd.ledger" in source
    assert "RuntimeHost OwnerSessionAuthority must be the exact Mission Control OwnerSessionAuthority" in source


def test_model_orchestration_callers_remain_unresolved_in_primary_roots() -> None:
    runtime_host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    mission_control = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert "QuotaManager(" not in runtime_host and "InferenceUsageLedger(" not in runtime_host
    assert "QuotaManager(" not in mission_control and "InferenceUsageLedger(" not in mission_control
    source = (ROOT / "src/wi/model_orchestration.py").read_text(encoding="utf-8")
    assert "class QuotaManager:" in source and "class InferenceUsageLedger:" in source
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    item = next(x for x in batch["modules"] if x["path"] == "src/wi/model_orchestration.py")
    assert item["connection_count"] == 6
    assert item["resolution_status"] == "CALLER_NOT_FOUND_IN_PRIMARY_COMPOSITION_ROOTS"


def test_reflection_artifact_write_precedes_database_and_ledger_commit() -> None:
    source = (ROOT / "src/wi/reflections.py").read_text(encoding="utf-8")
    assert "content_ref,content_hash=self.artifact_vault.put_runtime(" in source
    assert source.index("content_ref,content_hash=self.artifact_vault.put_runtime(") < source.index("INSERT INTO agent_reflections")
    assert "self.ledger.append_in_transaction(db" in source
    assert "Path(ledger.database).resolve()" in source


def test_registry_and_batch_three_remain_partial_and_unexecuted() -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
    assert batch["summary"]["cumulative_reviewed"] == 308
    assert batch["summary"]["remaining_unreviewed"] == 175
    assert batch["execution_performed"] is False
