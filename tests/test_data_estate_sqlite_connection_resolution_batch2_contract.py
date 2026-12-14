"""Deferred static regressions for AXIOM-148 SQLite connection attribution batch 2."""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_COUNTS = {
    "src/wi/accounting_controls.py": 8,
    "src/wi/executive_alerts.py": 8,
    "src/wi/financial_recovery.py": 8,
    "src/wi/governance.py": 8,
    "src/wi/model_probes.py": 8,
    "src/wi/operations.py": 8,
    "src/wi/institutional.py": 7,
    "src/wi/learning_memory.py": 7,
    "src/wi/mission_control.py": 7,
    "src/wi/owner_channel.py": 7,
}
BATCH = ROOT / "config" / "wi_sqlite_connection_resolution_batch2_2026-12-14.json"
REGISTRY = ROOT / "config" / "wi_data_estate_writer_registry_2026-12-13.json"


def _connect_calls(relative: str) -> list[ast.Call]:
    tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
    return [node for node in ast.walk(tree) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "sqlite3" and node.func.attr == "connect"]


def test_ten_module_slice_matches_76_exact_sqlite_connection_candidates() -> None:
    observed = {path: len(_connect_calls(path)) for path in MODULE_COUNTS}
    assert observed == MODULE_COUNTS
    assert sum(observed.values()) == 76


def test_file_backed_connection_arguments_are_attributed_and_memory_is_ephemeral() -> None:
    for relative in MODULE_COUNTS:
        calls = _connect_calls(relative)
        for call in calls:
            assert call.args
            argument = ast.unparse(call.args[0])
            if relative == "src/wi/financial_recovery.py" and argument == "':memory:'":
                continue
            if relative == "src/wi/mission_control.py":
                assert argument in {"self.server.database", "database"}
            else:
                assert argument == "self.database"
    financial = [ast.unparse(call.args[0]) for call in _connect_calls("src/wi/financial_recovery.py")]
    assert financial.count("':memory:'") == 1
    assert financial.count("self.database") == 7


def test_runtime_host_composes_owner_finance_and_governance_services_on_shared_database() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    for fragment in (
        "owner_channel=OwnerChannel(database,ledger",
        "council_governance=CouncilGovernance(database,ledger",
        "executive_alerts=(ExecutiveAlertQueue(database,",
        "model_evidence_archive=ModelEvidenceArchive(database,ledger",
        "institutional_graph=(InstitutionalGraph(database,ledger)",
        "decision_journal=(DecisionJournal(database,ledger",
        "accounting_controls=(AccountingControlService(database,",
        "financial_recovery=(FinancialRecoveryControlPlane(database,",
    ):
        assert fragment in source


def test_operations_store_and_http_handler_use_mission_control_database() -> None:
    source = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert "httpd.operations=OperationsStore(database,httpd.ledger" in source
    calls = _connect_calls("src/wi/mission_control.py")
    targets = [ast.unparse(call.args[0]) for call in calls]
    assert targets.count("self.server.database") == 6
    assert targets.count("database") == 1


def test_institutional_module_groups_three_classes_on_wi_ops() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    for fragment in (
        "InstitutionalGraph(database,ledger)",
        "DecisionJournal(database,ledger,owner_id=owner_id",
        "OpportunityRegistry(database,ledger=ledger",
    ):
        assert fragment in source
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    item = next(x for x in batch["modules"] if x["path"] == "src/wi/institutional.py")
    assert item["connection_count"] == 7
    assert item["classes"] == ["InstitutionalGraph", "DecisionJournal", "OpportunityRegistry"]


def test_learning_memory_is_directly_composed_by_mission_control_on_wi_ops() -> None:
    source = (ROOT / "src/wi/learning_memory.py").read_text(encoding="utf-8")
    runtime_host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    mission_control = (ROOT / "src/wi/mission_control.py").read_text(encoding="utf-8")
    assert "Path(ledger.database).resolve()!=Path(self.database).resolve()" in source
    assert "LearningMemory(" not in runtime_host
    assert "httpd.learning_memory=LearningMemory(database,httpd.ledger,owner_id=owner_id)" in mission_control
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    item = next(x for x in batch["modules"] if x["path"] == "src/wi/learning_memory.py")
    assert item["resolution_status"] == "DIRECT_MISSIONCONTROL_BINDING"
    assert item["store"] == "WI-OPS"
    assert item["binding"] == "Mission Control:5519"


def test_registry_and_batch_two_remain_partial_and_unexecuted() -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
    assert batch["summary"]["cumulative_reviewed"] == 255
    assert batch["summary"]["remaining_unreviewed"] == 228
    assert batch["execution_performed"] is False
