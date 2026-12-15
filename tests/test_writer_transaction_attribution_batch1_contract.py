"""Deferred source-contract regressions for AXIOM-156 transaction attribution."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "config/wi_writer_transaction_attribution_batch1_2026-12-14.json"
REGISTRY = ROOT / "config/wi_data_estate_writer_registry_2026-12-13.json"
GATE = ROOT / "config/wi_final_verification_gate.json"


def _source(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_five_module_candidate_counts_and_source_blob_hashes_reconcile() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert batch["summary"]["sql_domain_write_candidates"] == 93
    assert batch["summary"]["false_positive_write_tokens_inside_trigger_ddl"] == 5
    assert batch["summary"]["schema_ddl_candidates"] == 40
    assert batch["summary"]["explicit_transaction_boundary_candidates"] == 88
    assert batch["summary"]["filesystem_mutation_candidates"] == 18
    assert sum(len(m["sql_write_lines"]) for m in batch["modules"]) == 93
    assert all(len(m["sha"]) == 40 for m in batch["modules"])


def test_institutional_governance_constructor_config_sync_is_explicitly_tracked() -> None:
    source = _source("src/wi/institutional_governance.py")
    assert "self._register_configured_bodies()" in source
    assert "INSERT INTO governance_bodies" in source
    segment = source[source.index("def _register_configured_bodies"):source.index("def _owner")]
    assert "append_in_transaction" not in segment
    assert "self.ledger.append_in_transaction(db" in source[source.index("def appoint_seat"):]


def test_mailbox_migration_and_business_event_paths_keep_distinct_dispositions() -> None:
    source = _source("src/wi/mailbox.py")
    assert "UPDATE agent_messages SET subject='[ENCRYPTED]'" in source
    assert "def _record_event" in source
    assert "append_communication_event_in_transaction(db, envelope)" in source
    assert "DELETE FROM agent_mailbox_rate_events" in source
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    mailbox = next(m for m in batch["modules"] if m["path"] == "src/wi/mailbox.py")
    assert 170 in mailbox["sql_write_lines"]
    assert any("Retention sweep" in finding for finding in mailbox["findings"])


def test_runtime_external_provider_and_tool_effects_have_durable_multiphase_states() -> None:
    source = _source("src/wi/runtime.py")
    assert "runtime.tool.action.dispatch_authorized" in source
    assert "definition.adapter.execute(input=input)" in source
    assert "runtime.tool.action.uncertain" in source
    assert "provider_invoked" in source and "provider_response_received" in source
    assert "runtime.mailbox.reply_started" in source
    assert "runtime.mailbox.reply_uncertain" in source
    assert "provider_daily_usage" in source


def test_session_authority_direct_write_surface_is_distinguished_from_owner_wrapper() -> None:
    runtime = _source("src/wi/runtime.py")
    administration = _source("src/wi/runtime_administration.py")
    start = runtime.index("class SessionAuthority")
    end = runtime.index("class ModelAdapter")
    authority = runtime[start:end]
    assert "def issue(" in authority and "def revoke_session(" in authority
    assert "def revoke_agent(" in authority and "def rotate_secret(" in authority
    assert "append_in_transaction" not in authority
    assert "self.ledger.append_in_transaction" in administration
    assert "runtime_admin_audit_outbox" in administration


def test_academy_derived_records_and_succession_share_the_caller_transaction() -> None:
    academy = _source("src/wi/academy.py")
    succession = _source("src/wi/succession.py")
    assert "Academy and SuccessionRegistry must share one database" in academy
    assert "record_assessment_in_transaction" in academy
    assert "self.career_service.record_in_transaction" in academy
    assert "self.succession_registry.create_role_in_transaction(" in academy
    assert "self._succession_event(db" in academy
    assert "self.ledger.append_in_transaction(" in succession


def test_scheduler_atomic_transition_pairs_queue_mutation_and_event_append() -> None:
    source = _source("src/wi/scheduler.py")
    helper = source[source.index("def _atomic_transition"):source.index("def heartbeat")]
    assert "BEGIN IMMEDIATE" in helper
    assert "result = mutate(db)" in helper
    assert "self.ledger.append_in_transaction(db, **event_kwargs)" in helper
    assert "additional_event_kwargs" in helper
    assert "HOLD_FOR_MANUAL_REVIEW" in source
    assert "automatic_replay" in source


def test_artifact_and_parallel_execution_boundaries_are_not_resident_services() -> None:
    source = _source("src/wi/runtime.py")
    artifact = source[source.index("class ArtifactStore"):source.index("class AgentRuntime")]
    parallel = source[source.index("def execute_parallel"):source.index("def review(")]
    assert "temp.write_bytes(data)" in artifact
    assert "os.replace(temp,destination)" in artifact
    assert "ThreadPoolExecutor(max_workers=min(max_workers,len(session_tokens)))" in parallel
    assert "for future in as_completed(futures)" in parallel
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert batch["summary"]["thread_or_process_construction_candidates"] == 1
    assert batch["summary"]["thread_process_or_loop_start_candidates"] == 1


def test_global_writer_registry_and_final_execution_gate_remain_fail_closed() -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    gate = json.loads(GATE.read_text(encoding="utf-8"))
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert registry["coverage_status"] == "PARTIAL_STATIC_DISCOVERY"
    assert registry["complete"] is False
    assert registry["quiescence_implementation_present"] is False
    assert registry["activation_allowed"] is False
    assert registry["execution_performed"] is False
    assert gate["automatic_test_execution"] is False
    assert gate["final_suite_authorized"] is False
    assert gate["candidate_sha"] is None
    assert gate["owner_authorization"]["approved"] is False
    assert batch["execution_performed"] is False
