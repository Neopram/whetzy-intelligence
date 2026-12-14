"""Deferred static regressions for AXIOM-151 SQLite connection attribution batch 1."""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_LINES = {
    "src/wi/pulse.py": [34, 65, 94, 118, 137],
    "src/wi/runtime_operations.py": [68, 90, 119, 166, 186],
    "src/wi/tax_obligations.py": [50, 113, 140, 155, 169],
    "src/wi/whetzy_gateway.py": [43, 199, 255, 286, 320],
    "src/wi/runtime_administration.py": [33, 82, 100, 116],
    "src/wi/runtime_host.py": [181, 231, 248, 541],
    "src/wi/evolution_evaluator.py": [48, 156, 181],
    "src/wi/executive_authority.py": [57, 91, 140],
    "src/wi/external_notifications.py": [36, 55, 80],
    "src/wi/mission_plan_dispatcher.py": [47, 240, 288],
    "src/wi/runtime_watchdog.py": [25, 51, 75],
}
BATCH = ROOT / "config" / "wi_sqlite_connection_resolution_batch5_2026-12-14.json"
REGISTRY = ROOT / "config" / "wi_data_estate_writer_registry_2026-12-13.json"


def _connection_calls(relative: str) -> list[ast.Call]:
    tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
    calls = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "sqlite3"
        and node.func.attr == "connect"
    ]
    return sorted(calls, key=lambda node: node.lineno)


def test_eleven_module_slice_matches_43_exact_sqlite_connection_candidates() -> None:
    observed = {path: [call.lineno for call in _connection_calls(path)] for path in MODULE_LINES}
    assert observed == MODULE_LINES
    assert sum(map(len, observed.values())) == 43


def test_connection_arguments_distinguish_runtime_host_lifecycle_from_services() -> None:
    for relative, expected_lines in MODULE_LINES.items():
        calls = _connection_calls(relative)
        assert [call.lineno for call in calls] == expected_lines
        for call in calls:
            assert call.args
            arg = ast.unparse(call.args[0])
            if relative == "src/wi/runtime_host.py" and call.lineno == 541:
                assert arg == "database"
            else:
                assert arg == "self.database"


def test_runtime_host_composes_wi_ops_services_and_lifecycle_on_canonical_database() -> None:
    source = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    assert "database=Path(database).resolve()" in source
    for fragment in (
        "RuntimeAdministration(owner_sessions=owner_sessions,",
        "WhetzyGovernanceGateway(database,owner_sessions=owner_sessions,",
        "ExecutiveAuthority(database,owner_sessions=owner_sessions,",
        "ExternalNotificationPolicy(database,owner_sessions=owner_sessions,",
        "TaxObligationRegistry(database,owner_sessions=owner_sessions,",
        "EvolutionEvaluator(database,candidate_registry=skill_candidates,",
        "MissionPlanDispatcher(database=str(database),ledger=ledger,owner_id=owner_id,",
        "lifecycle=RuntimeHostLifecycle(database=database,ledger=ledger)",
        "RuntimeWatchdog(database=database,ledger=ledger,lifecycle=lifecycle)",
        "RuntimeOperationsSupervisor(database=database,ledger=ledger,lifecycle=lifecycle,",
    ):
        assert fragment in source


def test_runtime_administration_derives_and_checks_ledger_database_identity() -> None:
    source = (ROOT / "src/wi/runtime_administration.py").read_text(encoding="utf-8")
    assert "self.database = str(Path(ledger.database).resolve())" in source
    assert "Path(owner_sessions.database).resolve() != Path(self.database).resolve()" in source
    assert "Path(runtime_sessions.database).resolve() != Path(self.database).resolve()" in source


def test_runtime_operations_thread_start_is_ready_and_managed_service_gated() -> None:
    source = (ROOT / "src/wi/runtime_operations.py").read_text(encoding="utf-8")
    assert 'self.lifecycle.status().get("state") != "READY"' in source
    assert 'self not in getattr(self.lifecycle, "managed_services", [])' in source
    assert "self.schedule_poller.start()" in source
    assert "threading.Thread(" in source and "self._thread.start()" in source
    assert "def stop(self)" in source and "def wait_stopped(self" in source


def test_external_delivery_and_evolution_execution_remain_disabled_by_default() -> None:
    notifications = (ROOT / "src/wi/external_notifications.py").read_text(encoding="utf-8")
    evolution = (ROOT / "src/wi/evolution_evaluator.py").read_text(encoding="utf-8")
    runtime_host = (ROOT / "src/wi/runtime_host.py").read_text(encoding="utf-8")
    assert 'channels[channel].get("enabled") is not False' in notifications
    assert 'channels[channel].get("destination_allowlist") != []' in notifications
    assert '"send_adapter_present":False' in notifications
    assert "sandbox_adapter=None" in runtime_host
    assert "No candidate code is executed unless a trusted OS/WASM sandbox adapter is injected" in evolution


def test_institutional_pulse_is_explicitly_unresolved_not_assigned_by_guess() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    pulse = next(x for x in batch["unresolved"] if x["path"] == "src/wi/pulse.py")
    assert pulse["connection_candidates"] == 5
    assert pulse["status"] == "CALLER_AND_STORE_UNRESOLVED_IN_REVIEWED_PRIMARY_ROOTS"


def test_batch_and_writer_registry_remain_partial_and_fail_closed() -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
    assert batch["summary"]["cumulative_reviewed"] == 412
    assert batch["summary"]["remaining_unreviewed"] == 71
    assert batch["execution_performed"] is False
