"""Deferred static source-contract regressions for AXIOM-156 batch 3."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "config/wi_writer_transaction_attribution_batch3_2026-12-14.json"
REGISTRY = ROOT / "config/wi_data_estate_writer_registry_2026-12-13.json"
GATE = ROOT / "config/wi_final_verification_gate.json"

def _source(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")

def test_scanner_counts_and_source_shas_reconcile() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    s = batch["summary"]
    assert s["modules_reviewed"] == 8
    assert s["sqlite_connection_candidates_in_slice"] == 30
    assert s["sql_domain_write_candidates"] == 38
    assert s["schema_ddl_candidates"] == 22
    assert s["explicit_transaction_boundary_candidates"] == 32
    assert s["filesystem_mutation_candidates"] == 41
    assert s["real_filesystem_mutation_operations"] == 16
    assert s["string_normalization_false_positives"] == 25
    assert s["filesystem_temporary_artifact_candidates"] == 3
    assert s["sqlite_attach_detach_candidates"] == 1
    assert all(len(m["source_blob_sha"]) == 40 for m in batch["modules"])

def test_context_registry_mutations_and_access_audits_share_eventledger_transaction() -> None:
    source = _source("src/wi/context_registry.py")
    assert "Context registry and ledger must share one database" in source
    assert "self.ledger.append_in_transaction(db" in source
    assert "context.published" in source
    assert "context.retrieved" in source
    assert "context.legal_hold.placed" in source
    assert "context.legal_hold.released" in source
    assert "context.retention.expired" in source
    assert "self.encryption_provider.encrypt(plaintext)" in source
    assert "stored_content = base64.b64encode(ciphertext)" in source

def test_schedule_registry_materialization_and_poller_states_are_durable() -> None:
    source = _source("src/wi/schedule_registry.py")
    assert "Schedule registry and event ledger must share one database" in source
    assert "schedule.occurrence.materialized" in source
    assert "schedule.poll.completed" in source
    assert "schedule.poll.failed" in source
    assert "NEVER_POLLED" in source
    assert "throttled_count=throttled_count+1" in source
    assert 'name="wi-schedule-poller"' in source
    assert "self._thread.start()" in source
    assert "def wait_stopped" in source

def test_schedule_dispatch_has_deterministic_recovery_and_flags_owner_revocation_window() -> None:
    schedule = _source("src/wi/schedule_registry.py")
    scheduler = _source("src/wi/scheduler.py")
    dispatch = schedule[schedule.index("def dispatch_occurrence("):schedule.index("def materialize_due(")]
    enqueue = scheduler[scheduler.index("def enqueue("):scheduler.index("def claim_next(")]
    assert 'auth_db.execute("BEGIN IMMEDIATE")' in dispatch
    assert "self.scheduler.enqueue(" in dispatch
    assert "except sqlite3.IntegrityError" in dispatch
    assert "hashlib.sha256(occurrence_id.encode())" in dispatch
    assert "owner_session" not in enqueue
    assert "task.queued" in enqueue

def test_aqil_attaches_operational_authority_but_writes_local_catalog_events() -> None:
    auth = _source("src/wi/aqil_authorization.py")
    market = _source("src/wi/institutional_market_data.py")
    host = _source("src/wi/runtime_host.py")
    assert "ATTACH DATABASE ? AS wi_operating_auth" in auth
    assert "Canonical WI_OPERATING authority database is unavailable" in auth
    assert "BEGIN IMMEDIATE" in auth
    assert "aqil_market_catalog_events" in market
    assert "self._event(db" in market
    assert "OWNER_RECORDED_UNVERIFIED" in market
    assert "QUARANTINED_NOT_RESEARCH_READY" in market
    assert '"network_access": "DISABLED"' in market
    assert 'database.parent/"institutional_research"/"aqil_market_data.sqlite3"' in host

def test_dpapi_credential_vault_is_current_user_atomic_and_opt_in_disabled() -> None:
    dpapi = _source("src/wi/windows_dpapi.py")
    host = _source("src/wi/runtime_host.py")
    config = json.loads((ROOT / "config/whetzy_github_app.json").read_text(encoding="utf-8"))
    assert "CryptProtectData" in dpapi
    assert "CRYPTPROTECT_UI_FORBIDDEN" in dpapi
    assert "tempfile.mkstemp" in dpapi
    assert "os.replace(temporary, self.path)" in dpapi
    assert config["enabled"] is False
    assert config["status"] == "NOT_CONFIGURED"
    assert config["credential_vault"]["secret_material_in_repository"] is False
    assert config["credential_vault"]["default_path"] == "%LOCALAPPDATA%/WI/credentials/whetzy-github-app-vault.json"
    assert "must remain outside the WI repository" in host

def test_pdf_ingestion_uses_offline_temporary_file_and_always_unlinks() -> None:
    source = _source("src/wi/pdf_ingestion.py")
    assert 'os.environ.get("HF_HUB_OFFLINE", "").lower()' in source
    assert 'tempfile.mkstemp(suffix=".pdf", prefix="wi-knowledge-")' in source
    assert "path.write_bytes(fetched.content)" in source
    assert "finally:" in source and "path.unlink(missing_ok=True)" in source
    assert "no automatic model download" in source

def test_backup_cli_is_read_only_online_backup_with_integrity_and_chain_verification() -> None:
    source = _source("scripts/backup_wi.py")
    assert "mode=ro" in source
    assert "source_db.backup(destination_db" in source
    assert "PRAGMA integrity_check" in source
    assert "PRAGMA foreign_key_check" in source
    assert "inspect_history(EventLedger(destination))" in source
    assert "LOCAL_SIDECAR_NOT_AN_INDEPENDENT_EXTERNAL_TRUST_ANCHOR" in source
    assert "os.replace(manifest_temp, manifest_path)" in source
    assert "destination.unlink(missing_ok=True)" in source

def test_backup_wrapper_uses_external_user_acl_and_task_definition_is_not_live_evidence() -> None:
    wrapper = _source("scripts/backup_local.ps1")
    task = _source("scripts/register_backup_task.ps1")
    assert "WI-Backups" in wrapper
    assert "BackupRoot.StartsWith($SourceDataRootPrefix" in wrapper
    assert "icacls $BackupRoot /inheritance:r /grant:r" in wrapper
    assert "New-ScheduledTaskTrigger -Daily -At $At" in task
    assert "LogonType Interactive" in task
    assert "RunLevel Limited" in task
    assert "Register-ScheduledTask" in task

def test_scheduler_cross_reference_and_global_gates_remain_fail_closed() -> None:
    scheduler = _source("src/wi/scheduler.py")
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    gate = json.loads(GATE.read_text(encoding="utf-8"))
    assert "BEGIN IMMEDIATE" in scheduler
    assert "self.ledger.append_in_transaction(db" in scheduler
    assert "automatic_execution" in scheduler
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
    assert gate["automatic_test_execution"] is False
    assert gate["final_suite_authorized"] is False
