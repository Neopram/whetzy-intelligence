"""Deferred static source-contract regressions for AXIOM-156 batch 4."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "config/wi_provider_aqil_founder_governance_attribution_batch4_2026-12-14.json"
REGISTRY = ROOT / "config/wi_data_estate_writer_registry_2026-12-13.json"
GATE = ROOT / "config/wi_final_verification_gate.json"

def _source(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")

def test_batch_candidate_counts_and_source_shas_reconcile() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    s = batch["summary"]
    assert s["modules_reviewed"] == 10
    assert s["sqlite_connection_candidates_in_slice"] == 7
    assert s["sql_write_tokens"] == 34
    assert s["sql_write_trigger_ddl_false_positives"] == 7
    assert s["actual_domain_mutations"] == 27
    assert s["filesystem_mutation_candidates"] == 25
    assert s["real_filesystem_mutations"] == 3
    assert all(len(m["source_blob_sha"]) == 40 for m in batch["modules"])

def test_aqil_experiment_and_research_are_preregistered_and_blocked() -> None:
    experiment = _source("src/wi/aqil_experiment_registry.py")
    research = _source("src/wi/aqil_research_pipeline.py")
    assert "PREREGISTERED_NOT_EXECUTED" in experiment
    assert "NOT_ACCESSED" in experiment and "research_execution" in experiment
    assert "INSERT INTO aqil_experiment_events" in experiment
    assert "BLOCKED_NOT_EXECUTED_DATA_RIGHTS_UNVERIFIED" in research
    assert "execution_enabled=False" in research
    assert "executed=False" in research
    assert "holdout_access" in research and "NOT_ACCESSED" in research

def test_aqil_paper_portfolio_is_paper_only_and_market_inputs_unverified() -> None:
    source = _source("src/wi/aqil_paper_portfolio.py")
    assert "PAPER_ONLY" in source
    assert "UNVERIFIED_SIMULATION_INPUT" in source
    assert '"live_execution":"DISABLED"' in source
    assert "wallet_custody" in source and "DISABLED" in source
    assert "INSERT INTO aqil_paper_events" in source

def test_aqil_risk_governance_separates_internal_review_from_external_clearance() -> None:
    source = _source("src/wi/aqil_risk_governance.py")
    assert 'if review_scope == "LEGAL_RIGHTS"' in source
    assert "external_legal_clearance" in source
    assert "external_security_audit" in source
    assert "promotion" in source and "NOT_AUTHORIZED" in source
    assert "runtime_sessions.verify(agent_token" in source
    assert "owner_decide" in source

def test_founder_personal_receipts_are_separate_and_plaintext_fallback_is_forbidden() -> None:
    snapshots = _source("src/wi/founder_portfolio_snapshots.py")
    reconciliation = _source("src/wi/founder_portfolio_reconciliation.py")
    host = _source("src/wi/runtime_host.py")
    assert "ATTACH DATABASE ? AS wi_owner_auth" in snapshots
    assert "DISABLED_NO_APPROVED_ENCRYPTION_PROVIDER" in snapshots
    assert "plaintext_fallback" in snapshots and "FORBIDDEN" in snapshots
    assert "founder_portfolio_events" in snapshots
    assert "founder_portfolio_reconciliation_events" in reconciliation
    assert "independent_reconciliation" in reconciliation and "NOT_PERFORMED" in reconciliation
    assert 'database.parent/"founder_personal"/"founder_personal.sqlite3"' in host

def test_external_provider_approval_never_implies_runtime_or_payment_authority() -> None:
    source = _source("src/wi/external_provider_registry.py")
    assert "external_provider_events" in source
    assert "REVIEWED_NOT_OWNER_APPROVED" in source
    assert "OWNER_APPROVED_NOT_AUTHORIZED" in source
    assert '"runtime_access":"DENIED"' in source
    assert '"job_authority":"DENIED"' in source
    assert '"payment_rights":"DENIED"' in source
    assert "conflict_of_interest" in source

def test_whetzy_github_reader_is_scoped_read_only_and_audit_fail_closed() -> None:
    source = _source("src/wi/whetzy_github_reader.py")
    assert 'REPOSITORY = "Neopram/whetzy"' in source
    assert '"contents": "read"' in source and '"metadata": "read"' in source
    assert "_NoRedirectHandler" in source
    assert "whetzy.source_read_completed" in source
    assert "Read audit could not be committed; content withheld" in source
    assert '"model_ingestion_allowed":False' in source
    assert "MAX_RESPONSE_BYTES = 64 * 1024" in source

def test_provider_adapters_are_public_fixed_host_and_cancellation_bounded() -> None:
    source = _source("src/wi/providers.py")
    assert 'allowed_data_classes=("PUBLIC",)' in source
    assert "_NoRedirect" in source
    assert "response.read(1_000_001)" in source
    assert "watcher.join(timeout=1.0)" in source
    assert "self._requests_today" in source
    assert "self._usage_day" in source

def test_actual_agent_runtime_uses_persistent_quota_and_budget_not_uncomposed_orchestrator() -> None:
    runtime = _source("src/wi/runtime.py")
    host = _source("src/wi/runtime_host.py")
    orchestration = _source("src/wi/model_orchestration.py")
    assert "provider_daily_usage" in runtime
    assert "self.resource_budgets.reserve(" in runtime
    assert "self.resource_budgets.reserve_auxiliary(" in runtime
    assert "self.resource_budgets.settle(" in runtime
    assert "agent_execution_ready = bool(principals) and bool(adapters)" in host
    assert "class UniversalModelOrchestrator" in orchestration
    assert "UniversalModelOrchestrator(" not in host
    assert "QuotaManager(" not in host and "InferenceUsageLedger(" not in host

def test_runtime_session_is_reverified_after_context_manifest_before_provider_call() -> None:
    runtime = _source("src/wi/runtime.py")
    start = runtime.index("final_context_records=self._revalidate_context_records")
    end = runtime.index("provider_invoked = True", start)
    final_boundary = runtime[start:end]
    manifest = final_boundary.index("context_manifest=self._make_context_manifest")
    kwargs = final_boundary.index("provider_kwargs=", manifest)
    cancellation = final_boundary.rindex("self._raise_if_cancelled(cancellation_event)")
    session = final_boundary.rindex("self.sessions.verify(session_token)")
    preflight_except = final_boundary.index("            except Exception:", session)
    assert manifest < kwargs < cancellation < session < preflight_except
    assert final_boundary[session:preflight_except].strip() == "self.sessions.verify(session_token)"
    assert "provider_daily_usage SET requests=MAX(requests-1,0)" in final_boundary
    assert "revoked_or_cancelled_before_provider" in final_boundary
    assert "result=adapter.generate(**provider_kwargs)" in runtime[end:end+300]

def test_provider_catalogs_and_global_gates_remain_disabled() -> None:
    models = json.loads((ROOT / "config/model_catalog.json").read_text(encoding="utf-8"))
    research = json.loads((ROOT / "config/research_provider_catalog.json").read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    gate = json.loads(GATE.read_text(encoding="utf-8"))
    assert all(x["enabled"] is False and x["available"] is False and x["free_quota_remaining"] == 0 for x in models["models"])
    assert all(x["status"] != "ENABLED" for x in research["providers"])
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
    assert gate["automatic_test_execution"] is False
    assert gate["final_suite_authorized"] is False
