"""Deferred source-wide caller reconciliation for unresolved SQLite components."""
from __future__ import annotations
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNRESOLVED = ("InstitutionalPulse","ResearchSignalService","QuotaManager","InferenceUsageLedger","ContributionLedger","TokenLaunchAgent")
BATCH = ROOT / "config" / "wi_unresolved_sqlite_caller_reconciliation_2026-12-14.json"
REGISTRY = ROOT / "config" / "wi_data_estate_writer_registry_2026-12-13.json"

def _tracked_python_files():
    return sorted((ROOT / "src").rglob("*.py")) + sorted((ROOT / "scripts").rglob("*.py"))

def _constructor_calls(class_name: str):
    found=[]
    for path in _tracked_python_files():
        tree=ast.parse(path.read_text(encoding="utf-8"),filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node,ast.Call): continue
            func=node.func
            name=func.id if isinstance(func,ast.Name) else func.attr if isinstance(func,ast.Attribute) else None
            if name==class_name: found.append((path.relative_to(ROOT).as_posix(),node.lineno))
    return sorted(found)

def test_all_six_unresolved_components_have_no_tracked_python_constructor_call() -> None:
    for name in UNRESOLVED: assert _constructor_calls(name)==[]

def test_jarvis_mission_contract_has_two_mission_control_constructor_calls() -> None:
    assert _constructor_calls("JarvisMissionContractService")==[("src/wi/mission_control.py",3886),("src/wi/mission_control.py",3917)]

def test_pulse_and_research_signal_services_require_eventledger_identity_if_instantiated() -> None:
    pulse=(ROOT/"src/wi/pulse.py").read_text(encoding="utf-8")
    signals=(ROOT/"src/wi/signals.py").read_text(encoding="utf-8")
    assert "InstitutionalPulse and EventLedger must share one canonical database" in pulse
    assert "ResearchSignalService and EventLedger must share one canonical database" in signals

def test_quota_and_usage_stores_are_injected_not_constructed_by_tracked_roots() -> None:
    source=(ROOT/"src/wi/model_orchestration.py").read_text(encoding="utf-8")
    assert "quota_manager:QuotaManager" in source
    assert "usage_ledger:InferenceUsageLedger" in source
    assert _constructor_calls("QuotaManager")==[]
    assert _constructor_calls("InferenceUsageLedger")==[]

def test_token_launch_agent_is_explicitly_legacy_offline_and_not_runtime_http_wired() -> None:
    audit=(ROOT/"scripts/wi_privileged_service_authorization_inventory.py").read_text(encoding="utf-8")
    assert "legacy offline sandbox" in audit
    assert "TokenLaunchAgent.legacy_offline_not_runtime_or_http_wired" in audit
    assert _constructor_calls("TokenLaunchAgent")==[]

def test_reconciliation_does_not_promote_partial_inventory_to_complete_or_active() -> None:
    batch=json.loads(BATCH.read_text(encoding="utf-8"))
    registry=json.loads(REGISTRY.read_text(encoding="utf-8"))
    assert batch["unresolved_connection_candidates"]==27
    assert batch["tracked_python_files_scanned"]==174
    assert registry["coverage_status"]=="PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
