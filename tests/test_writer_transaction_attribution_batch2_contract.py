"""Deferred static source-contract regressions for AXIOM-156 batch 2."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "config/wi_writer_transaction_attribution_batch2_2026-12-14.json"
REGISTRY = ROOT / "config/wi_data_estate_writer_registry_2026-12-13.json"
GATE = ROOT / "config/wi_final_verification_gate.json"

def _source(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")

def test_scanner_candidate_counts_and_exact_source_provenance_reconcile() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    summary = batch["summary"]
    assert summary["modules_reviewed"] == 8
    assert summary["sqlite_connection_candidates_in_slice"] == 69
    assert summary["sql_domain_write_candidates"] == 40
    assert summary["sql_mutation_candidates_after_trigger_ddl_false_positives"] == 35
    assert summary["write_tokens_inside_trigger_ddl_false_positives"] == 5
    assert summary["schema_ddl_candidates"] == 42
    assert summary["explicit_transaction_boundary_candidates"] == 54
    assert summary["filesystem_mutation_candidates"] == 43
    assert summary["real_filesystem_mutation_operations"] == 28
    assert summary["string_normalization_false_positives"] == 15
    assert all(len(item["source_blob_sha"]) == 40 for item in batch["modules"])

def test_resource_budget_mutations_pair_with_same_transaction_eventledger() -> None:
    source = _source("src/wi/resource_budgets.py")
    assert "Budget ledger and event ledger must share one database" in source
    for method in ("set_limit", "reserve", "reserve_auxiliary", "settle_auxiliary",
                   "release_auxiliary", "settle", "set_alert_policy",
                   "record_provider_usage_evidence", "reconcile_reservation", "release"):
        start = source.index(f"def {method}(")
        next_method = source.find("\n    def ", start + 1)
        segment = source[start: next_method if next_method >= 0 else len(source)]
        assert "append_in_transaction" in segment, method

def test_eventledger_requires_canonical_active_transaction_but_not_authentication() -> None:
    source = _source("src/wi/ledger.py")
    assert "self._require_same_database(db)" in source
    assert "if not db.in_transaction" in source
    assert "actor_id and actor_version are NOT authenticated" in source
    assert "communication_event_idempotency" in source
    assert "append_communication_event_in_transaction" in source

def test_artifact_vault_binds_authorities_and_separates_file_from_metadata_commit() -> None:
    source = _source("src/wi/artifact_vault.py")
    host = _source("src/wi/runtime_host.py")
    assert "Artifact vault and event ledger must share one database" in source
    assert '"OwnerSessionAuthority"' in source and '"SessionAuthority"' in source
    assert "temp.write_bytes(ciphertext)" in source and "os.replace(temp, target)" in source
    assert "self.resource_budgets.reserve_auxiliary" in source
    assert "self.resource_budgets.settle_auxiliary" in source
    assert "self.ledger.append_in_transaction(db" in source
    assert 'root=database.parent/"protected-artifacts"' in host

def test_artifact_vault_orphan_retention_backup_and_restore_are_journaled_or_compensated() -> None:
    source = _source("src/wi/artifact_vault.py")
    orphan = source[source.index("def reconcile_orphan_files"):source.index("def grant_review_access")]
    retention = source[source.index("def retention_sweep"):source.index("def set_legal_hold")]
    backup = source[source.index("def backup("):source.index("def restore_backup(")]
    restore = source[source.index("def restore_backup("):source.index("def verify_backup(")]
    assert "artifact_file_recovery" in orphan and "target.unlink()" in orphan
    assert "artifact.file.orphan_discovered" in orphan and "artifact.file.orphan_deleted" in orphan
    assert "artifact.retention.expired" in retention and "path.unlink()" in retention
    assert "destination.mkdir" in backup and "manifest.json" in backup
    assert "os.replace" in restore and "artifact.backup.restored" in restore

def test_financial_recovery_backup_is_multiphase_and_restore_preview_is_non_live() -> None:
    source = _source("src/wi/financial_recovery.py")
    assert "db.serialize()" in source
    assert "self.vault.put(" in source
    assert "INSERT INTO financial_backup_records" in source
    assert "INSERT INTO financial_recovery_events" in source
    assert "financial-backup-manifests" in source
    assert 'restored=sqlite3.connect(":memory:")' in source
    assert '"live_restore":"DISABLED"' in source
    assert '"external_backup_destination":"NOT_CONFIGURED"' in source

def test_runtime_operations_requires_managed_service_and_joins_poller_and_thread() -> None:
    source = _source("src/wi/runtime_operations.py")
    assert 'self not in getattr(self.lifecycle, "managed_services", [])' in source
    assert "self.schedule_poller.start()" in source
    assert 'name="wi-runtime-operations"' in source
    assert "self.schedule_poller.stop()" in source
    assert "self.schedule_poller.wait_stopped" in source
    assert "runtime.retention.sweep.completed" in source

def test_runtime_supervisor_is_owner_tick_and_mission_control_call_contract_is_flagged() -> None:
    supervisor = _source("src/wi/runtime_supervisor.py")
    mission = _source("src/wi/mission_control.py")
    assert "def run_once(self, *, owner_session: str" in supervisor
    assert "self.lifecycle.begin_tick()" in supervisor
    assert "self.lifecycle.end_tick()" in supervisor
    assert "automatic_replay" in supervisor
    assert "supervisor.run_once(owner_principal=principal" in mission

def test_runtime_host_drain_does_not_claim_to_drain_http_handlers_and_gates_remain_closed() -> None:
    host = _source("src/wi/runtime_host.py")
    mission = _source("src/wi/mission_control.py")
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    gate = json.loads(GATE.read_text(encoding="utf-8"))
    assert "self.wait_for_ticks(" in host
    assert "for service in self.managed_services" in host
    assert "for worker in self.worker_supervisors" in host
    assert "httpd.daemon_threads=True" in mission
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
    assert gate["automatic_test_execution"] is False
    assert gate["final_suite_authorized"] is False
