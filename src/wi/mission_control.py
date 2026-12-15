"""Loopback WI Mission Control with read-only telemetry and Owner-authenticated local actions."""
from __future__ import annotations
import argparse
import hashlib
import hmac
import json
import os
import re
import sqlite3
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from .ledger import EventLedger
from .continuity import inspect_history
from .knowledge import KnowledgeStore
from .context_registry import ContextAccessDenied
from .whetzy_stewardship import WhetzyStewardship
from .operations import OperationsStore
from .research_intelligence import ResearchIntelligence
from .coordination import CoordinationFabric
from .owner_coordination_bridge import OwnerCoordinationBridge, OwnerCoordinationBridgeError
from .jarvis_mission_contracts import JarvisMissionContractService, JarvisMissionContractError
from .mission_plan_contract_bridge import JarvisMissionPlanBridge
from .owner_auth import verify_mission_control_principal, configured_owner_id, OwnerSessionAuthority, OwnerAuthenticationError
from .provider_readiness import provider_readiness, research_provider_readiness
from .competency_audit import audit_agent_competencies
from .public_web_research import PublicWebResearch
from .learning_memory import LearningMemory
from .providers import TavilySearchAdapter, ProviderUnavailable
from .resource_telemetry import resource_snapshot
from .whetzy_integration_status import whetzy_integration_status
from .clearance import RISK_MINIMUM_CLEARANCE, COMPARTMENT_MINIMUM_CLEARANCE
from .policy import Action
from .runtime import RuntimeDenied
from .commercial_orders import OrderAuthorizationDenied
from contextlib import closing

ROOT=Path(__file__).resolve().parents[2]
UI_ROOT=ROOT/"ui"
OFFICE_LAYOUT=ROOT/"config"/"office_layout.json"
_OWNER_AUTH_FAILURES={}
_OWNER_AUTH_LOCK=threading.Lock()

ASSETS={"index.html":"text/html; charset=utf-8","app.js":"text/javascript; charset=utf-8","office-3d.js":"text/javascript; charset=utf-8","wealth-capital.js":"text/javascript; charset=utf-8","style.css":"text/css; charset=utf-8","quant-lab.html":"text/html; charset=utf-8","quant-lab.js":"text/javascript; charset=utf-8","quant-lab.css":"text/css; charset=utf-8"}


def project_process_manager_status(value):
    """Expose only primitive operational flags from an untrusted process adapter."""
    if not isinstance(value, dict):
        raise TypeError("Process manager status must be an object")
    result = {"available": True}
    state = value.get("state")
    if isinstance(state, str) and state in {
            "PREPARED_NOT_STARTED", "STARTING", "READY", "DEGRADED", "STOPPING", "STOPPED", "FAILED"}:
        result["state"] = state
    for key in ("live", "ready", "degraded"):
        item = value.get(key)
        if isinstance(item, bool):
            result[key] = item
    service_count = value.get("service_count")
    if isinstance(service_count, int) and not isinstance(service_count, bool) and service_count >= 0:
        result["service_count"] = service_count
    return result


def project_model_probe_result(probe_name, value):
    """Expose a bounded provider-specific model-probe DTO, never adapter passthrough data."""
    if not isinstance(value, dict):
        raise TypeError("Model probe result must be an object")
    if probe_name == "openrouter_public_catalog":
        expected_source = "https://openrouter.ai/api/v1/models"
        expected_provider = "OpenRouter"
    elif probe_name == "ollama_local":
        expected_source = "http://127.0.0.1:11434/api/tags + /api/version"
        expected_provider = "Ollama Local"
    else:
        raise ValueError("Unsupported model probe")

    source = value.get("source")
    provider = value.get("provider")
    digest = value.get("snapshot_sha256")
    observed_at = value.get("observed_at")
    evidence_ref = value.get("evidence_ref")
    if source != expected_source or provider != expected_provider:
        raise ValueError("Model probe provenance does not match its configured adapter")
    if (not isinstance(digest, str) or len(digest) != 64
            or any(char not in "0123456789abcdef" for char in digest)
            or evidence_ref != "sha256:" + digest):
        raise ValueError("Model probe content address is invalid")
    if (not isinstance(observed_at, str) or not observed_at or len(observed_at) > 64
            or any(ord(char) < 32 for char in observed_at)):
        raise ValueError("Model probe observation timestamp is invalid")

    projected = {
        "provider": expected_provider,
        "source": expected_source,
        "evidence_ref": evidence_ref,
        "snapshot_sha256": digest,
        "observed_at": observed_at,
    }
    boolean_fields = ("read_only", "prompt_sent", "credentials_sent",
                      "candidate_enablement_allowed")
    if probe_name == "openrouter_public_catalog":
        boolean_fields += ("account_quota_verified", "terms_verified", "benchmark_verified")
        count = value.get("public_catalog_entries")
        if isinstance(count, int) and not isinstance(count, bool) and 0 <= count <= 1000000:
            projected["public_catalog_entries"] = count
        candidates = value.get("public_zero_price_candidates")
        if isinstance(candidates, list):
            projected["public_zero_price_candidates"] = [
                item for item in candidates[:32]
                if isinstance(item, str) and 0 < len(item) <= 128
                and not any(ord(char) < 32 for char in item)
            ]
    else:
        boolean_fields += ("local_host_verified", "model_generation_invoked")
        version = value.get("version")
        if isinstance(version, str) and len(version) <= 80 and not any(ord(char) < 32 for char in version):
            projected["version"] = version
        models = value.get("installed_models")
        if isinstance(models, list):
            projected["installed_models"] = [
                item for item in models[:32]
                if isinstance(item, str) and 0 < len(item) <= 128
                and not any(ord(char) < 32 for char in item)
            ]
    for key in boolean_fields:
        if isinstance(value.get(key), bool):
            projected[key] = value[key]
    return projected


def project_model_probe_archive(value, *, digest):
    if not isinstance(value, dict):
        raise TypeError("Model probe archive receipt must be an object")
    evidence_id = value.get("evidence_id")
    evidence_ref = value.get("evidence_ref")
    if (not isinstance(evidence_id, str) or not evidence_id or len(evidence_id) > 64
            or value.get("snapshot_sha256") != digest
            or evidence_ref != "sha256:" + digest
            or not isinstance(value.get("idempotent"), bool)):
        raise ValueError("Model probe archive receipt is invalid")
    return {"evidence_id": evidence_id, "snapshot_sha256": digest,
            "evidence_ref": evidence_ref, "idempotent": value["idempotent"]}


def project_supervisor_runs(value, *, allowed_agent_ids=None):
    """Project supervisor history onto a bounded DTO with typed identifier contracts."""
    if not isinstance(value, list):
        raise TypeError("Supervisor run history must be a list")
    allowed_agents = set(allowed_agent_ids) if allowed_agent_ids is not None else None

    def safe_text(item, maximum):
        if (not isinstance(item, str) or len(item) > maximum
                or any(ord(character) < 32 for character in item)):
            return None
        return item

    def safe_integer(item):
        return item if isinstance(item, int) and not isinstance(item, bool) and item >= 0 else None

    def safe_identifier(item, maximum):
        value = safe_text(item, maximum)
        if value is None or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", value):
            return None
        if re.search(r"(?i)(bearer|access[_-]?token|api[_-]?key|secret|password|credential|sk-[A-Za-z0-9]{12,})", value):
            return None
        return value

    def safe_agent_result(item):
        if not isinstance(item, dict):
            return None
        projected = {}
        agent_id = item.get("agent_id")
        if (isinstance(agent_id, str) and len(agent_id) <= 128
                and (allowed_agents is None or agent_id in allowed_agents)):
            projected["agent_id"] = agent_id
        status = item.get("status")
        if isinstance(status, str) and status in {"IDLE", "AWAITING_REVIEW", "ERROR", "UNKNOWN"}:
            projected["status"] = status
        if "task_id" in item:
            raw = item["task_id"]
            projected["task_id"] = None if raw is None else safe_identifier(raw, 160)
            if projected["task_id"] is None and raw is not None:
                projected.pop("task_id")
        if "run_id" in item:
            raw = item["run_id"]
            if raw is None:
                projected["run_id"] = None
            elif isinstance(raw, str) and re.fullmatch(r"[0-9a-f]{32}", raw):
                projected["run_id"] = raw
        if "artifact_hash" in item:
            raw = item["artifact_hash"]
            if raw is None:
                projected["artifact_hash"] = None
            elif isinstance(raw, str) and re.fullmatch(r"[0-9a-f]{64}", raw):
                projected["artifact_hash"] = raw
        if "error" in item:
            raw = item["error"]
            if raw is None:
                projected["error"] = None
            elif isinstance(raw, str) and re.fullmatch(r"[A-Z][A-Za-z0-9]{0,63}", raw):
                projected["error"] = raw
        return projected

    projected_rows = []
    for row in value[:50]:
        if not isinstance(row, dict):
            raise TypeError("Supervisor run record must be an object")
        raw_result = row.get("result")
        row_request_id = safe_identifier(row.get("request_id"), 128)
        result_request_id = (safe_identifier(raw_result.get("request_id"), 128)
                             if isinstance(raw_result, dict) else None)
        request_id_matches = (row_request_id is not None
                              and row_request_id == result_request_id)
        projected = {}
        if request_id_matches:
            projected["request_id"] = row_request_id
        status = row.get("status")
        if isinstance(status, str) and status in {
                "RUNNING", "COMPLETED", "CANCELLED", "RECONCILED_NO_REPLAY"}:
            projected["status"] = status
        if request_id_matches:
            for key in ("started_at", "completed_at"):
                raw = row.get(key)
                if raw is None and key == "completed_at":
                    projected[key] = None
                elif (isinstance(raw, str) and re.fullmatch(
                        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", raw)):
                    projected[key] = raw

        if isinstance(raw_result, dict):
            result = {}
            if request_id_matches:
                result["request_id"] = result_request_id
            for key, maximum in (("reconciliation_decision", 128),
                                 ("uncertain_side_effects_disposition", 64)):
                if key not in raw_result:
                    continue
                item = safe_identifier(raw_result[key], maximum)
                if item is not None:
                    result[key] = item
            status = raw_result.get("status")
            if isinstance(status, str) and status in {
                    "RUNNING", "COMPLETED", "CANCELLED", "IN_PROGRESS_OR_INTERRUPTED",
                    "RECONCILED_NO_REPLAY"}:
                result["status"] = status
            in_flight = raw_result.get("agent_in_flight")
            if in_flight is None and "agent_in_flight" in raw_result:
                result["agent_in_flight"] = None
            elif (isinstance(in_flight, str) and
                    (allowed_agents is None or in_flight in allowed_agents)):
                result["agent_in_flight"] = in_flight
            for key in ("agents_considered", "completed_agents"):
                if key in raw_result:
                    item = safe_integer(raw_result[key])
                    if item is not None:
                        result[key] = item
            for key in ("continuous_supervision", "automatic_replay",
                        "idempotent_replay", "uncertain_side_effects_review_required"):
                if isinstance(raw_result.get(key), bool):
                    result[key] = raw_result[key]
            for key in ("results", "partial_results"):
                records = raw_result.get(key)
                if isinstance(records, list):
                    result[key] = [item for item in
                                   (safe_agent_result(record) for record in records[:50])
                                   if item is not None]
            refs = raw_result.get("reconciliation_evidence_refs")
            if isinstance(refs, list):
                result["reconciliation_evidence_refs"] = [
                    item for item in (safe_identifier(ref, 256) for ref in refs[:50])
                    if item is not None
                ]
            projected["result"] = result
        elif raw_result is None:
            projected["result"] = None
        projected_rows.append(projected)
    return projected_rows


def project_executive_telemetry(value):
    """Project executive telemetry onto bounded, source-specific public DTOs."""
    if not isinstance(value, dict) or not isinstance(value.get("sources"), dict):
        raise TypeError("Executive telemetry must contain a source mapping")
    if value.get("principal_id") != "JARVIS" or value.get("owner_id") != "FGT":
        raise ValueError("Executive telemetry principal is invalid")

    def text_value(item, maximum=160):
        if (not isinstance(item, str) or not item or len(item) > maximum
                or any(ord(character) < 32 for character in item)):
            return None
        return item

    def integer_value(item):
        return item if isinstance(item, int) and not isinstance(item, bool) and item >= 0 else None

    def boolean_fields(source, keys):
        return {key: source[key] for key in keys if isinstance(source.get(key), bool)}

    def integer_fields(source, keys):
        return {key: integer_value(source[key]) for key in keys
                if key in source and integer_value(source[key]) is not None}

    def text_fields(source, keys, maximum=160):
        result = {}
        for key in keys:
            if key not in source:
                continue
            raw = source[key]
            if raw is None and key in {"latest_event_at", "stopped_at", "runner_error_code",
                                       "oldest_materialized_utc", "last_materialized_at"}:
                result[key] = None
                continue
            item = text_value(raw, maximum)
            if item is not None:
                result[key] = item
        return result

    def project_value(name, raw):
        if raw is None:
            return None
        if not isinstance(raw, dict):
            raise TypeError("Executive telemetry source value must be an object")
        if name == "ledger":
            result = boolean_fields(raw, ("chain_valid",))
            result.update(integer_fields(raw, ("event_count",)))
            result.update(text_fields(raw, ("latest_event_at",), 64))
            return result
        if name == "missions":
            result = integer_fields(raw, ("total",))
            counts = raw.get("by_status")
            if isinstance(counts, dict):
                result["by_status"] = {
                    key: count for key, count in
                    ((text_value(k, 64), integer_value(v)) for k, v in list(counts.items())[:32])
                    if key is not None and count is not None
                }
            return result
        if name == "runtime":
            result = boolean_fields(raw, ("live", "ready", "workers_started", "providers_called",
                "shutdown_requested", "automatic_replay", "workers_drained"))
            result.update(text_fields(raw, ("state", "started_at", "stopped_at", "recovery_status"), 64))
            result.update(integer_fields(raw, ("worker_supervisors", "managed_services", "active_ticks")))
            checks = raw.get("checks")
            if isinstance(checks, dict):
                result["checks"] = {
                    key: item for key, item in
                    ((text_value(k, 64), v) for k, v in list(checks.items())[:32])
                    if key is not None and isinstance(item, bool)
                }
            return result
        if name == "workers":
            result = boolean_fields(raw, ("background_thread_alive",))
            result.update(text_fields(raw, ("supervisor", "runner_error_code"), 64))
            result.update(integer_fields(raw, ("active_workers", "heartbeat_errors")))
            workers = raw.get("workers")
            if isinstance(workers, list):
                projected = []
                for worker in workers[:100]:
                    if not isinstance(worker, dict):
                        continue
                    item = text_fields(worker, ("agent_id", "status"), 128)
                    item.update(integer_fields(worker, ("completed_runs", "errors", "cancelled_runs")))
                    projected.append(item)
                result["workers"] = projected
            return result
        if name == "scheduler":
            result = boolean_fields(raw, ("read_only", "automatic_dispatch", "automatic_replay"))
            result.update(integer_fields(raw, ("schedule_count",)))
            result.update(text_fields(raw, ("observed_at",), 64))
            schedules = raw.get("schedules")
            if isinstance(schedules, list):
                projected = []
                for schedule in schedules[:100]:
                    if not isinstance(schedule, dict):
                        continue
                    item = boolean_fields(schedule, ("enabled",))
                    item.update(text_fields(schedule, ("schedule_id", "oldest_materialized_utc",
                        "last_materialized_at"), 160))
                    item.update(integer_fields(schedule, ("total_occurrences", "materialized",
                        "dispatched", "overdue_materialized_count", "oldest_materialized_age_seconds")))
                    projected.append(item)
                result["schedules"] = projected
            return result
        if name == "resource_budgets":
            result = {"scope_count": integer_value(raw.get("scope_count"))}
            for collection, fields in (
                ("primary_scopes", ("period", "provider", "task_id", "agent_id", "department", "unit")),
                ("auxiliary_scopes", ("period", "dimension", "scope_id", "unit")),
            ):
                rows = raw.get(collection)
                if isinstance(rows, list):
                    projected = []
                    for row in rows[:100]:
                        if not isinstance(row, dict):
                            continue
                        item = text_fields(row, fields, 160)
                        item.update(integer_fields(row, ("reservation_count", "outstanding_units",
                            "settled_units", "overrun_count", "measured_settled_units",
                            "estimated_settled_units", "estimated_settlement_count")))
                        projected.append(item)
                    result[collection] = projected
            return {key: item for key, item in result.items() if item is not None}
        if name == "provider_adapters":
            result = boolean_fields(raw, ("configured_ready",))
            return result
        return {}

    expected_sources = {
        "ledger": "EventLedger.verify_chain+ledger_events",
        "missions": "SQLite.missions",
        "runtime": "RuntimeHostLifecycle.status",
        "workers": "WorkerSupervisor.status",
        "scheduler": "ScheduleRegistry.metrics",
        "resource_budgets": "ResourceBudgetLedger.summary",
        "provider_adapters": "runtime_host.provider_execution_ready+model_adapters",
        "security_findings": "security_findings_registry",
        "business_finance": "business_finance_registry",
    }
    sources = {}
    for name, expected_source in expected_sources.items():
        source = value["sources"].get(name)
        if not isinstance(source, dict) or source.get("source") != expected_source:
            continue
        projected = {"source": expected_source}
        status = source.get("status")
        if isinstance(status, str) and status in {"VERIFIED", "UNAVAILABLE", "MISSING", "STALE", "ERROR"}:
            projected["status"] = status
        for key in ("observed_at", "expires_at"):
            item = text_value(source.get(key), 64)
            if item is not None:
                projected[key] = item
        freshness = integer_value(source.get("freshness_seconds"))
        if freshness is not None and freshness <= 86400:
            projected["freshness_seconds"] = freshness
        detail = text_value(source.get("detail"), 256)
        if detail is not None:
            projected["detail"] = detail
        projected["value"] = project_value(name, source.get("value"))
        sources[name] = projected

    observed_at = text_value(value.get("observed_at"), 64)
    freshness_seconds = integer_value(value.get("freshness_seconds"))
    if observed_at is None or freshness_seconds is None or freshness_seconds > 86400:
        raise ValueError("Executive telemetry envelope freshness is invalid")
    return {"principal_id": "JARVIS", "owner_id": "FGT",
            "observed_at": observed_at,
            "freshness_seconds": freshness_seconds, "read_only": True,
            "polling_performed": False, "external_calls_performed": False,
            "sources": sources}


def resolve_deployment_network_policy(bind_host: str, environ=None, port: int = 8765) -> dict:
    """Resolve loopback, trusted local-tunnel, or private-service ingress policies.

    LOCAL_TUNNEL keeps the WI origin bound to loopback on the Windows host. A local
    cloudflared process forwards one protected HTTPS hostname to that loopback address,
    overriding the upstream Host header and preserving the browser HTTPS Origin.
    PRIVATE_GATEWAY is for a service listening on its private container interface.
    """
    env = os.environ if environ is None else environ
    private_mode = str(env.get("WI_PRIVATE_DEPLOYMENT", "false")).strip().lower() == "true"
    local_tunnel_mode = str(env.get("WI_LOCAL_TUNNEL_MODE", "false")).strip().lower() == "true"
    if private_mode and local_tunnel_mode:
        raise ValueError("WI_PRIVATE_DEPLOYMENT and WI_LOCAL_TUNNEL_MODE cannot both be enabled")

    if not private_mode and not local_tunnel_mode:
        if bind_host not in {"127.0.0.1", "localhost"}:
            raise ValueError("Mission Control must bind to loopback unless a trusted private mode is explicitly enabled")
        return {
            "private_deployment_mode": False,
            "private_access_mode": "LOOPBACK_ONLY",
            "private_allowed_host": "",
            "private_allowed_origin": "",
        }

    raw_host = str(env.get("WI_PRIVATE_ALLOWED_HOST", ""))
    if not raw_host or raw_host != raw_host.strip() or any(ch.isspace() for ch in raw_host):
        raise ValueError("WI_PRIVATE_ALLOWED_HOST must be an exact upstream Host value")
    parsed_host = urlsplit("//" + raw_host)
    try:
        host_port = parsed_host.port
    except ValueError as exc:
        raise ValueError("WI_PRIVATE_ALLOWED_HOST contains an invalid port") from exc
    hostname = parsed_host.hostname
    if (not hostname or parsed_host.netloc.lower() != raw_host.lower()
            or parsed_host.username or parsed_host.password or parsed_host.path
            or parsed_host.query or parsed_host.fragment
            or any(ch in raw_host for ch in "/?#@")):
        raise ValueError("WI_PRIVATE_ALLOWED_HOST must be one exact hostname with an optional port")
    if host_port != port:
        raise ValueError(f"WI_PRIVATE_ALLOWED_HOST must include the application port {port}")

    if local_tunnel_mode:
        if bind_host != "127.0.0.1":
            raise ValueError("WI_LOCAL_TUNNEL_MODE must bind Mission Control to the exact 127.0.0.1 address")
        if hostname.lower() != "127.0.0.1":
            raise ValueError("WI_LOCAL_TUNNEL_MODE must use the exact 127.0.0.1 upstream Host header")
        access_mode = "LOCAL_TRUSTED_TUNNEL"
    else:
        if bind_host != "0.0.0.0":
            raise ValueError("Private service deployment mode must bind to 0.0.0.0 inside its private network")
        if hostname.lower() in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("WI_PRIVATE_DEPLOYMENT requires a non-loopback private service Host")
        access_mode = "PRIVATE_GATEWAY"

    raw_origin = str(env.get("WI_PRIVATE_ALLOWED_ORIGIN", ""))
    if not raw_origin or raw_origin != raw_origin.strip() or any(ch.isspace() for ch in raw_origin):
        raise ValueError("WI_PRIVATE_ALLOWED_ORIGIN must be one exact HTTPS origin")
    parsed_origin = urlsplit(raw_origin)
    try:
        origin_port = parsed_origin.port
    except ValueError as exc:
        raise ValueError("WI_PRIVATE_ALLOWED_ORIGIN contains an invalid port") from exc
    origin_hostname = parsed_origin.hostname
    if (parsed_origin.scheme != "https" or not parsed_origin.netloc or not origin_hostname
            or parsed_origin.username or parsed_origin.password or parsed_origin.path
            or parsed_origin.query or parsed_origin.fragment
            or origin_hostname.lower() in {"localhost", "127.0.0.1", "::1"}
            or any(ch in raw_origin for ch in "\\?#@")):
        raise ValueError("WI_PRIVATE_ALLOWED_ORIGIN must be a single HTTPS origin without path, query or fragment")
    if origin_port is not None and not 1 <= origin_port <= 65535:
        raise ValueError("WI_PRIVATE_ALLOWED_ORIGIN port must be between 1 and 65535")
    allowed_origin = "https://" + parsed_origin.netloc.lower()

    if len(env.get("WI_OWNER_ACCESS_TOKEN", "")) < 32:
        raise ValueError("Private deployment requires WI_OWNER_ACCESS_TOKEN with at least 32 characters")
    if len(env.get("WI_OWNER_SESSION_SECRET", "")) < 32:
        raise ValueError("Private deployment requires WI_OWNER_SESSION_SECRET with at least 32 characters")

    return {
        "private_deployment_mode": True,
        "private_access_mode": access_mode,
        "private_allowed_host": raw_host.lower(),
        "private_allowed_origin": allowed_origin,
    }

def is_platform_health_probe(server, path: str) -> bool:
    """Only private service gateways may bypass Host validation for the platform probe.

    The loopback-bound Cloudflare tunnel must enforce the exact 127.0.0.1 Host even
    for /api/health; its health probe is local and does not need this exception.
    """
    return (
        getattr(server, "private_access_mode", "") == "PRIVATE_GATEWAY"
        and path == "/api/health"
    )


def attach_runtime_host(server, runtime_host):
    """Attach a prepared host only after validating every shared identity boundary."""
    if getattr(server,"runtime_host",None) is not None:
        raise RuntimeError("A runtime host is already attached")
    original_verifier=server.verify_principal
    sessions=runtime_host["sessions"]
    if runtime_host.get("owner_sessions") is not getattr(server,"owner_sessions",None):
        raise RuntimeError("RuntimeHost OwnerSessionAuthority must be the exact Mission Control OwnerSessionAuthority")
    owner_id=server.coordination.owner_id
    knowledge=getattr(server,"knowledge",None)
    if knowledge is not None and (
        getattr(knowledge,"database",None) is None
        or Path(knowledge.database).resolve()!=Path(server.database).resolve()
        or getattr(knowledge,"owner_id",None)!=owner_id
        or getattr(knowledge,"owner_sessions",None) is not getattr(server,"owner_sessions",None)
    ):
        raise RuntimeError("KnowledgeStore must use Mission Control's canonical database, OwnerSessionAuthority and Owner identity")

    def verify_with_runtime(token):
        try:
            return original_verifier(token)
        except PermissionError:
            try:
                _,principal=sessions.verify(token)
            except Exception:
                raise PermissionError("Invalid or expired WI principal session") from None
            return {"actor_id":principal.agent_id,"role":"AGENT",
                "departments":list(principal.departments),
                "compartments":list(principal.departments)}

    reviewer_authority=runtime_host.get("reviewer_authority")
    research=getattr(server,"research_intelligence",None)
    if research is not None and (
        getattr(research,"database",None) is None
        or Path(research.database).resolve()!=Path(server.database).resolve()
        or getattr(research,"owner_sessions",None) is not getattr(server,"owner_sessions",None)
        or getattr(research,"owner_id",None)!=owner_id
    ):
        raise RuntimeError("ResearchIntelligence must use Mission Control's canonical database, OwnerSessionAuthority and Owner identity")
    if reviewer_authority is not None:
        if research is None:
            raise RuntimeError("ResearchIntelligence is required for reviewer authority attachment")
        canonical_owner_sessions = getattr(server,"owner_sessions",None)
        if (getattr(reviewer_authority,"database",None) is None
                or Path(reviewer_authority.database).resolve()!=Path(research.database).resolve()
                or getattr(reviewer_authority,"owner_id",None)!=owner_id
                or getattr(reviewer_authority,"runtime_sessions",None) is not sessions
                or getattr(reviewer_authority,"owner_sessions",None) is not canonical_owner_sessions):
            raise RuntimeError("ResearchIntelligence and its reviewer authority must use Mission Control's exact canonical OwnerSessionAuthority, RuntimeHost SessionAuthority and database")

    graph_access=runtime_host.get("institutional_graph_access")
    if graph_access is not None:
        if (Path(graph_access.graph.database).resolve()!=Path(server.database).resolve()
                or graph_access.owner_sessions is not getattr(server,"owner_sessions",None)):
            raise RuntimeError("Institutional graph access is not bound to Mission Control's canonical Owner database and session authority")

    decision_journal=runtime_host.get("decision_journal")
    if decision_journal is not None:
        if Path(decision_journal.database).resolve()!=Path(server.database).resolve():
            raise RuntimeError("DecisionJournal is not bound to Mission Control's canonical database")
        if getattr(decision_journal,"runtime_sessions",None) is not sessions:
            raise RuntimeError("DecisionJournal must use the exact RuntimeHost SessionAuthority")

    owner_bridge=OwnerCoordinationBridge(
        coordination=server.coordination,runtime_host=runtime_host,owner_id=owner_id)

    # Commit the in-memory attachment only after every boundary above has passed.
    server.verify_principal=verify_with_runtime
    server.coordination.verify_token=verify_with_runtime
    server.runtime_host=runtime_host
    if reviewer_authority is not None:
        research.reviewer_authority=reviewer_authority
    server.institutional_graph_access=graph_access
    server.decision_journal=decision_journal
    server.owner_coordination_bridge=owner_bridge
    return {"status":"PREPARED_NOT_STARTED","agents":list(runtime_host["agent_ids"]),
        "owner_bridge":"ATTACHED","workers_started":False}


def _project_runtime_component_status(value, fields):
    """Project component telemetry through an explicit scalar-field allowlist."""
    if not isinstance(value, dict):
        return {}
    projected = {}
    for field in fields:
        if field not in value:
            continue
        item = value[field]
        if item is None or type(item) in (str, bool, int, float):
            projected[field] = item
    return projected


def _project_runtime_lifecycle_status(value):
    projected = _project_runtime_component_status(value, (
        "state", "live", "ready", "started_at", "stopped_at",
        "workers_started", "providers_called", "shutdown_requested",
        "automatic_replay", "worker_supervisors", "managed_services",
        "active_ticks", "workers_drained",
    ))
    checks = value.get("checks") if isinstance(value, dict) else None
    if isinstance(checks, dict):
        projected["checks"] = _project_runtime_component_status(
            checks, ("database", "ledger"))
    return projected


def _project_runtime_worker_status(value):
    projected = _project_runtime_component_status(value, (
        "supervisor", "background_thread_alive", "runner_error_code",
        "active_workers", "heartbeat_errors",
    ))
    workers = value.get("workers") if isinstance(value, dict) else None
    if isinstance(workers, list):
        projected["workers"] = [
            _project_runtime_component_status(worker, (
                "agent_id", "status", "completed_runs", "errors", "cancelled_runs"))
            for worker in workers[:32] if isinstance(worker, dict)
        ]
    return projected


def _project_runtime_operations_status(value):
    projected = _project_runtime_component_status(value, (
        "state", "started", "watchdog_interval_seconds",
        "retention_interval_seconds", "last_watchdog",
        "last_error_code", "external_effects_enabled",
    ))
    retention = value.get("retention") if isinstance(value, dict) else None
    if isinstance(retention, dict):
        projected["retention"] = _project_runtime_component_status(
            retention, ("last_success_at", "status", "mailbox_payloads_erased",
                        "artifacts_expired", "contexts_expired"))
    return projected


def _project_runtime_mailbox_status(value):
    return _project_runtime_component_status(value, (
        "state", "started", "worker_count", "poll_interval_seconds",
        "max_messages_per_cycle", "processed_messages", "failed_messages",
        "attempted_messages", "empty_cycles", "error_count",
        "last_error_code", "last_activity_at", "model_calls_possible",
        "external_actions_enabled",
    ))


class Handler(BaseHTTPRequestHandler):
    server_version="WI-MissionControl/0.1"
    def log_message(self,fmt,*args):
        # Request targets can contain secrets by mistake; keep HTTP access logs silent.
        return

    def _send(self,status,body,content_type):
        payload=body if isinstance(body,bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; connect-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("Referrer-Policy","no-referrer")
        self.end_headers()
        self.wfile.write(payload)

    def _host_allowed(self):
        host_header=self.headers.get("Host","")
        if not host_header or any(ch.isspace() for ch in host_header):
            return False
        if getattr(self.server,"private_deployment_mode",False):
            expected=getattr(self.server,"private_allowed_host","")
            return bool(expected) and hmac.compare_digest(host_header.lower(),expected)
        parsed=urlsplit("//"+host_header)
        return (parsed.hostname in {"127.0.0.1","localhost","::1"}
                and not parsed.username and not parsed.password
                and not parsed.path and not parsed.query and not parsed.fragment)

    def _origin_allowed(self):
        origin=self.headers.get("Origin","")
        if not origin:
            return False
        if getattr(self.server,"private_deployment_mode",False):
            expected=getattr(self.server,"private_allowed_origin","")
            parsed=urlsplit(origin)
            return (parsed.scheme=="https" and bool(expected)
                    and hmac.compare_digest(origin,expected))
        parsed=urlsplit(origin)
        host=self.headers.get("Host","")
        return (parsed.scheme=="http" and bool(parsed.netloc)
                and parsed.netloc.lower()==host.lower()
                and not parsed.path and not parsed.query and not parsed.fragment
                and not parsed.username and not parsed.password)

    def _owner_token(self):
        header=self.headers.get("Authorization","")
        if not header.startswith("Bearer "):
            raise PermissionError("Owner bearer token required")
        token=header[7:]
        client=self.client_address[0] if self.client_address else "unknown"
        now=time.monotonic()
        # Keep throttle state on the serving instance. A module-global IP bucket
        # leaks failed attempts across independent embedded/test servers that all
        # originate from 127.0.0.1, and can lock a healthy new server out.
        with _OWNER_AUTH_LOCK:
            failures=getattr(self.server,"_owner_auth_failures",None)
            if failures is None:
                failures={}
                setattr(self.server,"_owner_auth_failures",failures)
            attempts=[stamp for stamp in failures.get(client,[]) if now-stamp<60]
            failures[client]=attempts
            if len(attempts)>=20:
                raise PermissionError("Owner authentication rate limit exceeded")
        try:
            self.server.verify_principal(token)
        except PermissionError:
            with _OWNER_AUTH_LOCK:
                failures=getattr(self.server,"_owner_auth_failures",{})
                failures.setdefault(client,[]).append(now)
            raise
        return token

    def _owner_sessions_for(self, owner_id: str, owner_session: str | None = None):
        """Resolve the authority for this Owner identity and, when supplied, this token."""
        candidates = [authority for authority in (
            getattr(self.server,"owner_sessions",None),
            getattr(self.server,"memory_owner_sessions",None))
            if getattr(authority,"owner_id",None)==owner_id]
        if owner_session is not None:
            for authority in candidates:
                try:
                    authority.verify(owner_session)
                    return authority
                except PermissionError:
                    continue
            raise PermissionError("No attached OwnerSessionAuthority accepts this session")
        if candidates:
            return candidates[0]
        raise PermissionError("Matching OwnerSessionAuthority is not attached")

    def _owner_principal(self):
        """Return the verified principal for a bearer token; callers enforce its role."""
        token=self._owner_token()
        principal=self.server.verify_principal(token)
        if not isinstance(principal,dict):
            raise PermissionError("Invalid principal")
        return token,principal

    def do_GET(self):
        path=urlsplit(self.path).path
        # The health projection contains no credentials or private business data. It is
        # intentionally reachable by the platform health probe even when that probe's
        # Host header is not the application gateway Host.
        health_probe=is_platform_health_probe(self.server,path)
        if not self._host_allowed() and not health_probe:
            self._send(403,"Forbidden","text/plain; charset=utf-8"); return
        owner_only_paths={
            "/api/institution/roadmap","/api/institution/departments",
            "/api/operations/plans","/api/ventures","/api/research/summary",
            "/api/research/providers/status","/api/providers/status",
            "/api/academy/competency-audit","/api/wallet/readiness",
            "/api/learning/summary","/api/coordination/summary",
            "/api/runtime/resources","/api/runtime/status","/api/runtime/runs",
            "/api/office-layout","/api/presence","/api/events","/api/agents",
            "/api/tasks","/api/missions",
        }
        owner_only=(path.startswith(("/api/whetzy/","/api/institution/",
                "/api/operations/","/api/research/","/api/runtime/","/api/knowledge/"))
            or path in owner_only_paths
            or (path.startswith("/api/agents/") and path.endswith("/events")))
        if owner_only:
            try:
                owner_token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8")
                return
            if not isinstance(principal,dict) or principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8")
                return
        if path=="/api/health":
            report=inspect_history(self.server.ledger)
            self._json({"service":"wi-mission-control","status":"controlled_local","owner_mutations":"authenticated_only","history_chain_valid":report.chain_valid,
                "event_count":report.event_count,"runtime":"not_started","external_connectors":"disabled"})
            return
        if path.startswith("/api/knowledge/"):
            knowledge=self.server.knowledge
            if path=="/api/knowledge/summary": self._json(knowledge.summary_authenticated(owner_token=owner_token)); return
            if path=="/api/knowledge/sources": self._json(knowledge.list_sources_authenticated(owner_token=owner_token)); return
            if path=="/api/knowledge/documents": self._json(knowledge.list_documents_authenticated(owner_token=owner_token,limit=100)); return
            if path=="/api/knowledge/claims": self._json(knowledge.list_claims_authenticated(owner_token=owner_token,limit=100)); return
            self._send(404,"Unknown knowledge endpoint","text/plain; charset=utf-8"); return

        if path.startswith("/api/whetzy/"):
            if path == "/api/whetzy/integration-status":
                runtime_host = getattr(self.server, "runtime_host", None)
                self._json(whetzy_integration_status(runtime_host, self.server.ledger)); return
            stewardship = self.server.whetzy_stewardship
            if path == "/api/whetzy/summary":
                self._json(stewardship.summary()); return
            if path == "/api/whetzy/proposals":
                self._json(stewardship.list(limit=100)); return
            self._send(404, "Unknown Whetzy stewardship endpoint", "text/plain; charset=utf-8"); return

        if path=="/api/institution/roadmap":
            try: roadmap=json.loads((ROOT/"config"/"ten_leap_status.json").read_text(encoding="utf-8"))
            except (OSError,json.JSONDecodeError): roadmap={"leaps":[],"release_state":{"production_ready":False}}
            self._json(roadmap); return
        if path=="/api/institution/departments":
            self._json(self.server.operations.department_inventory()); return
        if path=="/api/operations/plans":
            self._json(self.server.operations.list_plans()); return
        if path=="/api/ventures":
            self._json(self.server.operations.list_opportunities()); return
        if path=="/api/research/summary":
            self._json(self.server.research_intelligence.summary_authenticated(owner_token=owner_token)); return
        if path=="/api/research/providers/status":
            self._json(research_provider_readiness(ROOT/"config"/"research_provider_catalog.json")); return
        if path=="/api/providers/status":
            self._json(provider_readiness(ROOT/"config"/"model_catalog.json")); return
        if path=="/api/academy/competency-audit":
            self._json(audit_agent_competencies(agents_path=ROOT/"config"/"agents.json",skills_path=ROOT/"config"/"skill_taxonomy.json",departments_path=ROOT/"config"/"departments.json")); return
        if path=="/api/wallet/readiness":
            try: wallet=json.loads((ROOT/"config"/"wallet_connection_manifest.json").read_text(encoding="utf-8"))
            except (OSError,json.JSONDecodeError): wallet={"wallet_connection_mode":"UNAVAILABLE"}
            self._json({"mode":wallet.get("wallet_connection_mode"),"permission":wallet.get("default_permission"),"custody":wallet.get("custody"),"connected":False,"live_execution":wallet.get("live_execution",{}).get("enabled",False),"chains":wallet.get("chain_allowlist",[])}); return
        if path=="/api/learning/summary":
            self._json(self.server.learning_memory.summary()); return
        if path in {"/api/agent/academy/curricula","/api/agent/academy/certifications","/api/agent/academy/progress"}:
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer ") or not header[7:].strip():
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None);service=host.get("academy") if host else None
            if service is None:
                self._send(503,"Academy service is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:];principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Agent principal required","text/plain; charset=utf-8"); return
                if path=="/api/agent/academy/curricula":result=service.list_curricula(agent_token=token)
                elif path=="/api/agent/academy/certifications":result=service.list_certifications(agent_token=token)
                else:result=service.my_progress(agent_token=token)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if (path in {"/api/agent/governance/seats","/api/agent/governance/dockets"}
                or path.startswith("/api/agent/governance/dockets/")):
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Verified internal Agent principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            governance=host.get("institutional_governance") if isinstance(host,dict) else None
            if governance is None:
                self._send(503,"Institutional governance engine is not attached","text/plain; charset=utf-8"); return
            try:
                if path=="/api/agent/governance/seats":
                    self._json(governance.list_agent_seats(agent_token=token)); return
                if path.startswith("/api/agent/governance/dockets/"):
                    docket_id=path.rsplit("/",1)[-1]
                    self._json(governance.get_agent_docket(agent_token=token,docket_id=docket_id)); return
                query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
                body_id=query.get("body_id",[""])[0]
                raw_limit=query.get("limit",["100"])[0]
                if not raw_limit.isdigit():
                    self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
                self._json(governance.list_agent_dockets(agent_token=token,
                    body_id=body_id,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"No active seat in the requested governance body","text/plain; charset=utf-8"); return
            except KeyError:
                self._send(404,"Governance body not found","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path=="/api/agent/memory":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            memory=host.get("agent_memory") if host else None
            if memory is None:
                self._send(503,"Authenticated agent memory service is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:]
                principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Agent principal required","text/plain; charset=utf-8"); return
                query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
                raw_limit=query.get("limit",["20"])[0]
                raw_age=query.get("freshness_days",["30"])[0]
                if not raw_limit.isdigit() or not raw_age.isdigit():
                    raise ValueError("limit and freshness_days must be integers")
                types_raw=query.get("types",[""])[0]
                types=[value for value in types_raw.split(",") if value] or None
                result=memory.retrieve(agent_token=token,
                    department=query.get("department",[""])[0],
                    compartment=query.get("compartment",[""])[0],
                    memory_types=types,limit=int(raw_limit),freshness_max_age_days=int(raw_age))
                self._json({"items":result,"count":len(result),"trust":"UNTRUSTED_EVIDENCE",
                    "instruction_authority":False}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path in {"/api/owner/memory/summary","/api/owner/memory/review-queue","/api/owner/memory/records",
                    "/api/owner/profiles","/api/owner/skill-candidates",
                    "/api/owner/reflections","/api/owner/evolution/evaluator",
                    "/api/owner/evolution/evaluations","/api/owner/academy/summary",
                    "/api/owner/academy/curricula","/api/owner/academy/enrollments",
                    "/api/owner/academy/assessments","/api/owner/academy/certifications",
                    "/api/owner/academy/mentorships","/api/owner/academy/promotions",
                    "/api/owner/academy/succession-roles"} or path.startswith((
                    "/api/owner/memory/records/","/api/owner/skill-candidates/",
                    "/api/owner/reflections/")):
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            if not host:
                self._send(503,"Prepared runtime host is not attached","text/plain; charset=utf-8"); return
            try:
                if path=="/api/owner/memory/summary":
                    service=host.get("agent_memory")
                    if service is None: raise RuntimeError("Agent memory service is not attached")
                    self._json(service.summary(owner_token=token)); return
                if path=="/api/owner/memory/records":
                    service=host.get("agent_memory")
                    if service is None: raise RuntimeError("Agent memory service is not attached")
                    self._json(service.list_records(owner_token=token)); return
                if path=="/api/owner/memory/review-queue":
                    service=host.get("agent_memory")
                    if service is None: raise RuntimeError("Agent memory service is not attached")
                    self._json(service.list_review_queue(owner_token=token)); return
                if path.startswith("/api/owner/memory/records/") and path.endswith("/export"):
                    service=host.get("agent_memory")
                    if service is None: raise RuntimeError("Agent memory service is not attached")
                    memory_id=unquote(path[len("/api/owner/memory/records/"):-len("/export")])
                    if not memory_id or "/" in memory_id: raise ValueError("Invalid memory identifier")
                    self._json(service.export(owner_token=token,memory_id=memory_id)); return
                if path.startswith("/api/owner/memory/records/"):
                    service=host.get("agent_memory")
                    if service is None: raise RuntimeError("Agent memory service is not attached")
                    memory_id=unquote(path[len("/api/owner/memory/records/"):])
                    if not memory_id or "/" in memory_id: raise ValueError("Invalid memory identifier")
                    self._json(service.get(memory_id,owner_token=token)); return
                if path=="/api/owner/profiles":
                    store=host.get("profile_store")
                    if store is None: raise RuntimeError("Profile store is not attached")
                    self._json({agent_id:store.profile_version_history(agent_id,owner_token=token)
                        for agent_id in host.get("agent_ids",[])}); return
                if path=="/api/owner/skill-candidates":
                    service=host.get("skill_candidates")
                    if service is None: raise RuntimeError("Skill candidate registry is not attached")
                    self._json(service.list_candidates(owner_token=token)); return
                if path.startswith("/api/owner/skill-candidates/"):
                    service=host.get("skill_candidates")
                    if service is None: raise RuntimeError("Skill candidate registry is not attached")
                    candidate_id=unquote(path[len("/api/owner/skill-candidates/"):])
                    if not candidate_id or "/" in candidate_id: raise ValueError("Invalid candidate identifier")
                    self._json(service.get(owner_token=token,candidate_id=candidate_id)); return
                if path.startswith("/api/owner/academy/"):
                    service=host.get("academy")
                    if service is None: raise RuntimeError("Academy service is not attached")
                    if path=="/api/owner/academy/summary":result=service.summary(owner_token=token)
                    elif path=="/api/owner/academy/curricula":result=service.list_curricula(owner_token=token)
                    elif path=="/api/owner/academy/enrollments":result=service.list_enrollments(owner_token=token)
                    elif path=="/api/owner/academy/assessments":result=service.list_assessments(owner_token=token)
                    elif path=="/api/owner/academy/certifications":result=service.list_certifications(owner_token=token)
                    elif path=="/api/owner/academy/mentorships":result=service.list_mentorships(owner_token=token)
                    elif path=="/api/owner/academy/promotions":result=service.list_promotions(owner_token=token)
                    elif path=="/api/owner/academy/succession-roles":result=service.list_succession_roles(owner_token=token)
                    else: raise KeyError(path)
                    self._json(result); return
                if path=="/api/owner/evolution/evaluator":
                    service=host.get("evolution_evaluator")
                    if service is None: raise RuntimeError("Evolution evaluator is not attached")
                    self._json(service.status()); return
                if path=="/api/owner/evolution/evaluations":
                    service=host.get("evolution_evaluator")
                    if service is None: raise RuntimeError("Evolution evaluator is not attached")
                    self._json(service.list(owner_token=token)); return
                if path=="/api/owner/reflections":
                    service=host.get("reflections")
                    if service is None: raise RuntimeError("Reflection journal is not attached")
                    self._json(service.list(owner_token=token)); return
                if path.startswith("/api/owner/reflections/"):
                    service=host.get("reflections")
                    if service is None: raise RuntimeError("Reflection journal is not attached")
                    reflection_id=unquote(path[len("/api/owner/reflections/"):])
                    if not reflection_id or "/" in reflection_id: raise ValueError("Invalid reflection identifier")
                    self._json(service.get(owner_token=token,reflection_id=reflection_id)); return
            except KeyError:
                self._send(404,"Record not found","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Service unavailable","text/plain; charset=utf-8"); return
        if path=="/api/coordination/summary":
            self._json(self.server.coordination.summary()); return
        if path=="/api/owner/research/searches":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            self._json(self.server.public_web_research.list_authenticated(owner_token=token,limit=30)); return
        if path.startswith("/api/owner/research/searches/"):
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            search_id=unquote(path[len("/api/owner/research/searches/"):])
            self._json(self.server.public_web_research.get_authenticated(search_id,owner_token=token)); return
        if path.startswith("/api/owner/models/evidence/"):
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            archive=host.get("model_evidence_archive") if host else None
            if archive is None:
                self._send(503,"Model evidence archive is not attached","text/plain; charset=utf-8"); return
            if principal.get("actor_id") != getattr(archive,"owner_id",None):
                self._send(403,"Canonical model archive Owner principal required","text/plain; charset=utf-8"); return
            evidence_id=unquote(path[len("/api/owner/models/evidence/"):])
            try:
                self._json(archive.get_snapshot(owner_id=principal.get("actor_id"),evidence_id=evidence_id,
                    owner_sessions=self._owner_sessions_for(archive.owner_id,owner_session=token),owner_session=token)); return
            except PermissionError:
                self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
            except KeyError:
                self._send(404,"Model evidence not found","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Model evidence is unavailable or invalid","text/plain; charset=utf-8"); return
        if path == "/api/owner/runtime/retention-preview":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            operations=host.get("operations") if host else None
            if operations is None or not callable(getattr(operations,"retention_preview",None)):
                self._send(503,"Runtime retention preview is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["500"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                result=operations.retention_preview(owner_id=principal.get("actor_id"),limit=int(raw_limit))
                self._json(result); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Owner permission required","text/plain; charset=utf-8"); return
        if path == "/api/owner/runtime/service-status":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            manager=host.get("process_manager") if host else None
            if manager is None or not callable(getattr(manager,"status",None)):
                self._send(503,"Read-only process manager status is not attached","text/plain; charset=utf-8"); return
            try:
                result=manager.status(timeout_seconds=10)
                if not isinstance(result,dict):
                    raise TypeError("Process manager status must return an object")
                self._json({"read_only":True,"service_control_commands_issued":False,"process_manager":project_process_manager_status(result)}); return
            except Exception:
                self._send(503,"Process manager status query failed","text/plain; charset=utf-8"); return
        if path == "/api/owner/runtime/clearance":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            host=getattr(self.server,"runtime_host",None)
            expected_owner=(host.get("owner_id") if isinstance(host,dict) else None) or configured_owner_id()
            if principal.get("role")!="OWNER" or principal.get("actor_id")!=expected_owner:
                self._send(403,"Configured Owner principal required","text/plain; charset=utf-8"); return
            if not isinstance(host,dict):
                self._send(503,"Prepared runtime host is not attached","text/plain; charset=utf-8"); return
            principals=host.get("principals",[])
            tools=host.get("tools",{})
            self._json({
                "model":"C0-C5 clearance is an identity ceiling; R0-R5 is independent action risk",
                "clearance_levels":{"C0":"public","C1":"knowledge","C2":"division-confidential","C3":"restricted-audit-and-treasury-read","C4":"council-secret","C5":"constitutional-Owner-only"},
                "risk_minimum_clearance":RISK_MINIMUM_CLEARANCE,
                "compartment_minimum_clearance":COMPARTMENT_MINIMUM_CLEARANCE,
                "agent_clearance":[{"agent_id":p.agent_id,"clearance_level":p.clearance_level,
                    "compartments":list(p.compartments),"enabled":p.enabled}
                    for p in principals],
                "registered_tool_requirements":[{"tool_name":name,"resource":definition.resource,
                    "operation":definition.operation,"risk":definition.risk,
                    "compartment":definition.compartment,
                    "minimum_clearance":"C"+str(max(
                        (int(RISK_MINIMUM_CLEARANCE.get(definition.risk,"C5")[1:]),
                         int(COMPARTMENT_MINIMUM_CLEARANCE.get(definition.compartment,"C5")[1:]))
                    ))}
                    for name,definition in sorted(tools.items())],
                "default":"DENY","owner_reserved_actions":"NON_DELEGABLE",
                "rank_grants_permissions":False,"profile_declarations_are_authority":False
            }); return
        if path in {"/api/owner/business-studio/orders","/api/owner/business-studio/quotes"}:
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("commercial_orders") if host else None
            if service is None:
                self._send(503,"Commercial Order Service is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                rows=(service.list_orders(owner_token=token,limit=int(raw_limit)) if path.endswith("/orders")
                    else service.list_quotes(owner_token=token,limit=int(raw_limit)))
                self._json({"records":rows,"payment_events":"NO_VERIFIER_CONFIGURED",
                    "charges":"DISABLED","refunds":"DISABLED","bank_settlement":"NOT_VERIFIED"}); return
            except OrderAuthorizationDenied:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/business-studio/channels":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("channel_governance") if host else None
            if service is None:
                self._send(503,"Channel Governance service is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json({"channels":service.list_channels(owner_session=token,limit=int(raw_limit)),
                    "external_connection":"DISABLED","publication":"DISABLED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/business-studio/offers":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("commercial_catalog") if host else None
            if service is None:
                self._send(503,"Commercial catalogue is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json({"offers":service.list_offers(owner_session=token,limit=int(raw_limit)),
                    "publication":"DISABLED","payments":"DISABLED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/business-studio/assurance":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("marketplace_deliverable_assurance") if host else None
            if service is None:
                self._send(503,"Marketplace Deliverable Assurance is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.list_assurance(owner_session=token,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/business-studio/jobs":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("marketplace_job_contracts") if host else None
            if service is None:
                self._send(503,"Marketplace Job Contracts service is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json({"jobs":service.list_jobs(owner_session=token,limit=int(raw_limit)),
                    "activation":"DISABLED","external_contact":"DISABLED","payments":"DISABLED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path in {"/api/owner/business-studio/providers","/api/owner/business-studio/providers/capabilities"}:
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("external_provider_registry") if host else None
            if service is None:
                self._send(503,"External Provider Registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                rows=(service.list_providers(owner_session=token,limit=int(raw_limit))
                    if path.endswith("/providers") else service.list_capabilities(owner_session=token,limit=int(raw_limit)))
                self._json({"records":rows,"external_authentication":"NOT_CONFIGURED",
                    "provider_activation":"DISABLED","job_authority":"DENIED","payments":"DISABLED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path in {"/api/owner/business-studio/support/cases","/api/owner/business-studio/support/retention"}:
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("customer_success") if host else None
            if service is None:
                self._send(503,"Customer Success service is not attached","text/plain; charset=utf-8"); return
            try:
                if path.endswith("/retention"):
                    self._json(service.retention_preview(owner_session=token)); return
                query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
                raw_limit=query.get("limit",["50"])[0]
                if not raw_limit.isdigit(): raise ValueError("limit must be an integer")
                self._json({"cases":service.list_cases(owner_session=token,limit=int(raw_limit)),
                    "external_support":"DISABLED","customer_contact":"DISABLED",
                    "automatic_deletion":"DISABLED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/recovery":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("financial_recovery") if host else None
            if service is None:
                self._send(503,"Financial recovery control plane is not attached","text/plain; charset=utf-8"); return
            try:
                self._json(service.snapshot(owner_session=token)); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/recovery/retention-preview":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("financial_recovery") if host else None
            if service is None:
                self._send(503,"Financial recovery control plane is not attached","text/plain; charset=utf-8"); return
            try:
                self._json(service.retention_preview(owner_session=token)); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/period-close":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_period_close") if host else None
            if service is None:
                self._send(503,"Accounting period close service is not attached","text/plain; charset=utf-8"); return
            try:
                self._json({"packages":service.list_packages(owner_session=token,limit=100),
                    "period_close":"FGT_APPROVAL_REQUIRED","bank_authenticity":"NOT_VERIFIED",
                    "statutory_accounting":"NOT_CERTIFIED"}); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path.startswith("/api/owner/finance/period-close/"):
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_period_close") if host else None
            if service is None:
                self._send(503,"Accounting period close service is not attached","text/plain; charset=utf-8"); return
            package_id=unquote(path[len("/api/owner/finance/period-close/"):])
            try:
                self._json(service.get_package(owner_session=token,package_id=package_id)); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(404,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/tax-obligations":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("tax_obligations") if host else None
            if service is None:
                self._send(503,"Tax obligations register is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json({"obligations":service.list_obligations(owner_session=token,limit=int(raw_limit)),
                    "tax_determination":"UNASSESSED","filing":"DISABLED","payments":"DISABLED"}); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/treasury-compartments":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("treasury_compartments") if host else None
            if service is None:
                self._send(503,"Treasury compartment registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json({"compartments":service.list_compartments(owner_session=token,limit=int(raw_limit)),
                    "cash_movement":"DISABLED","custody":"DISABLED","withdrawals":"DISABLED"}); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/operations":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("financial_operations_workspace") if host else None
            if service is None:
                self._send(503,"Financial Operations workspace is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.snapshot(owner_session=token,limit=int(raw_limit))); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/documents":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_documents") if host else None
            if service is None:
                self._send(503,"Accounting document registry is not attached","text/plain; charset=utf-8"); return
            try:
                self._json({"documents":service.list_documents(owner_session=token,limit=100),
                    "journal_posting":"DISABLED","payments":"DISABLED","tax_treatment":"UNASSESSED"}); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/accounting-controls":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_controls") if host else None
            if service is None:
                self._send(503,"Accounting controls are not attached","text/plain; charset=utf-8"); return
            try:
                self._json({"opening_balances":service.list_openings(owner_session=token,limit=100),
                    "periods":service.list_periods(owner_session=token,limit=60),
                    "accounting_verification":host.get("accounting_book").verify() if host.get("accounting_book") else None,
                    "cash_movement":"DISABLED","bank_authenticity":"NOT_VERIFIED",
                    "statutory_accounting":"NOT_CERTIFIED"}); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/chart-templates":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_chart_templates") if host else None
            if service is None:
                self._send(503,"Accounting chart template registry is not attached","text/plain; charset=utf-8"); return
            try:
                self._json({"templates":service.list_templates(owner_session=token,limit=100),
                    "accounts_seeded":False,"opening_balances":"NOT_CREATED"}); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/finance/accounting-policies":
            try: token,principal=self._owner_principal()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            registry=host.get("accounting_policy_registry") if host else None
            if registry is None:
                self._send(503,"Accounting policy registry is not attached","text/plain; charset=utf-8"); return
            try:
                self._json({"policies":registry.list_policies(owner_session=token,limit=100),
                    "posting_enabled":False,"tax_filing":"DISABLED","statutory_accounting":"NOT_CERTIFIED"}); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/economy/policies":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            registry=host.get("agent_economy_policy_registry") if host else None
            if registry is None:
                self._send(503,"Agent economy policy registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json({"policies":registry.list_policies(owner_session=token,limit=int(raw_limit)),
                    "policy_effect":"SIMULATION_ONLY","award_execution":"DISABLED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/economy/governance":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            governance=host.get("institutional_governance") if host else None
            if governance is None:
                self._send(503,"Institutional governance engine is not attached","text/plain; charset=utf-8"); return
            try:
                bodies=governance.list_bodies(owner_token=token)
                self._json({"bodies":[{"body":body,"seats":governance.list_seats(body["body_id"],owner_token=token)} for body in bodies],
                    "decision_authority":"FGT_RESERVED","merit_to_permission_grant":False,
                    "votes_execute_actions":False}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/governance/dockets":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            governance=host.get("institutional_governance") if host else None
            if governance is None:
                self._send(503,"Institutional governance engine is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(governance.list_dockets(owner_token=token,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path.startswith("/api/owner/governance/dockets/"):
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            governance=host.get("institutional_governance") if host else None
            if governance is None:
                self._send(503,"Institutional governance engine is not attached","text/plain; charset=utf-8"); return
            docket_id=unquote(path[len("/api/owner/governance/dockets/"):].strip("/"))
            if not docket_id or "/" in docket_id:
                self._send(400,"A single docket ID is required","text/plain; charset=utf-8"); return
            try:
                self._json(governance.get_docket(owner_token=token,docket_id=docket_id)); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except KeyError:
                self._send(404,"Docket not found","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/economy/integrity":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("contribution_integrity") if host else None
            if service is None:
                self._send(503,"Contribution integrity analyzer is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("events_per_agent",["1000"])[0]
            if not raw_limit.isdigit():
                self._send(400,"events_per_agent must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.analyze(owner_session=token,events_per_agent=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/economy/contributions":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("agent_contribution_projection") if host else None
            if service is None:
                self._send(503,"Agent contribution projection is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_agents=query.get("limit_agents",["100"])[0]
            raw_events=query.get("events_per_agent",["1000"])[0]
            if not raw_agents.isdigit() or not raw_events.isdigit():
                self._send(400,"Projection limits must be integers","text/plain; charset=utf-8"); return
            try:
                result=service.snapshot(owner_session=token,limit_agents=int(raw_agents),events_per_agent=int(raw_events))
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/paper-markets":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_paper_market") if host else None
            if service is None:
                self._send(503,"Token paper market engine is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                result={"markets":service.list_markets(owner_session=token,limit=int(raw_limit)),
                    "live_orders":"DISABLED","wallets":"DISABLED","exchange":"DISABLED"}
                market_id=query.get("market_id",[None])[0]
                if market_id:
                    result["portfolio"]=service.portfolio(owner_session=token,market_id=market_id)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/participation":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_participation") if host else None
            if service is None:
                self._send(503,"Token participation registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            proposal_id=query.get("proposal_id",[None])[0]
            try:
                self._json({"declarations":service.list_declarations(owner_session=token,
                    proposal_id=proposal_id,limit=int(raw_limit)),
                    "ownership":"NONE","token_allocations":"NONE","compensation":"NONE"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/reviews":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_readiness_reviews") if host else None
            if service is None:
                self._send(503,"Token readiness review registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            artifact_id=query.get("artifact_id",[None])[0]
            try:
                self._json({"reviews":service.list_reviews(owner_session=token,
                    artifact_id=artifact_id,limit=int(raw_limit)),
                    "external_legal_clearance":"NOT_PROVIDED","external_security_audit":"NOT_PROVIDED",
                    "launch_eligibility":"BLOCKED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/aqil/risk-governance":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_risk_governance") if host else None
            if service is None:
                self._send(503,"AQIL risk governance is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.snapshot(owner_session=token,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/aqil/paper-portfolios":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_paper_portfolio") if host else None
            if service is None:
                self._send(503,"AQIL paper portfolio service is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.snapshot(owner_session=token,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/aqil/research-runs":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_research_pipeline") if host else None
            if service is None:
                self._send(503,"AQIL research pipeline is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.snapshot(owner_session=token,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/aqil/experiments":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_experiments") if host else None
            if service is None:
                self._send(503,"AQIL experiment registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.snapshot(owner_session=token,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/aqil/market-data/catalog":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_market_data") if host else None
            if service is None:
                self._send(503,"AQIL market-data catalog is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.snapshot(owner_session=token,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/wealth/boundary":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("founder_wealth_boundary") if host else None
            if service is None:
                self._send(503,"Founder wealth boundary is not attached","text/plain; charset=utf-8"); return
            try:
                self._json(service.snapshot(owner_session=token)); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/wealth/snapshots":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("founder_portfolio_snapshots") if host else None
            if service is None:
                self._send(503,"Founder personal portfolio snapshot service is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.list_snapshots(owner_session=token,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/wealth/reconciliations":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("founder_portfolio_reconciliation") if host else None
            if service is None:
                self._send(503,"Founder portfolio reconciliation service is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(service.list_reconciliations(owner_session=token,limit=int(raw_limit))); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/overview":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_readiness_overview") if host else None
            if service is None:
                self._send(503,"Token readiness overview is not attached","text/plain; charset=utf-8"); return
            try:
                self._json(service.snapshot(owner_session=token)); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/disclosures":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_disclosures") if host else None
            if service is None:
                self._send(503,"Token disclosure registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["100"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json({"disclosures":service.list_drafts(owner_session=token,limit=int(raw_limit)),
                    "publication":"DISABLED","investor_solicitation":"DISABLED","launch_eligibility":"BLOCKED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/contract-specs":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_contract_specs") if host else None
            if service is None:
                self._send(503,"Token contract specification registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            proposal_id=query.get("proposal_id",[None])[0]
            try:
                self._json({"specifications":service.list_specs(owner_session=token,
                    proposal_id=proposal_id,limit=int(raw_limit)),
                    "compilation":"NOT_COMPILED","deployment":"DISABLED","signing":"DISABLED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/tokenomics-scenarios":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("tokenomics_scenarios") if host else None
            if service is None:
                self._send(503,"Tokenomics scenario engine is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            proposal_id=query.get("proposal_id",[None])[0]
            try:
                self._json({"scenarios":service.list_scenarios(owner_session=token,
                    proposal_id=proposal_id,limit=int(raw_limit)),
                    "valuation":"NOT_COMPUTED","financial_entitlements_created":False,
                    "wallets":"DISABLED","issuance":"DISABLED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/issuer-dossiers":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_readiness") if host else None
            if service is None:
                self._send(503,"Token readiness registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            proposal_id=query.get("proposal_id",[None])[0]
            try:
                self._json({"issuer_dossiers":service.list_issuer_dossiers(owner_session=token,
                    proposal_id=proposal_id,limit=int(raw_limit)),
                    "issuer_verification":"UNVERIFIED","founder_personal_separate":True,
                    "whetzy_excluded":True,"agent_ownership_disabled":True,
                    "launch_eligibility":"BLOCKED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/legal-dossiers":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_readiness") if host else None
            if service is None:
                self._send(503,"Token readiness registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            proposal_id=query.get("proposal_id",[None])[0]
            try:
                self._json({"legal_dossiers":service.list_legal_dossiers(owner_session=token,
                    proposal_id=proposal_id,limit=int(raw_limit)),
                    "legal_conclusion":"UNASSESSED","launch_eligibility":"BLOCKED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/token-readiness/proposals":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_readiness") if host else None
            if service is None:
                self._send(503,"Token readiness registry is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json({"proposals":service.list_proposals(owner_session=token,limit=int(raw_limit)),
                    "launch":"DISABLED","wallets":"DISABLED","publication":"DISABLED"}); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/business-ventures/division":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            try:
                divisions=json.loads((ROOT/"config"/"institutional_divisions.json").read_text(encoding="utf-8"))
                staffing=json.loads((ROOT/"config"/"venture_studio_staffing.json").read_text(encoding="utf-8"))
                profiles=json.loads((ROOT/"config"/"agents.json").read_text(encoding="utf-8"))
                learning=json.loads((ROOT/"config"/"agent_academy_learning_paths.json").read_text(encoding="utf-8"))
                missions=json.loads((ROOT/"config"/"venture_studio_mission_templates.json").read_text(encoding="utf-8"))
                division=next((x for x in divisions.get("divisions",[])
                    if x.get("id")=="wi-business-ventures-revenue"),None)
                if division is None:
                    self._send(503,"Business Ventures & Revenue division registry is unavailable","text/plain; charset=utf-8"); return
                profile_by_id={x.get("agent_id"):x for x in profiles if isinstance(x,dict)}
                learning_by_id={x.get("agent_id"):x for x in learning.get("agent_paths",[])
                    if isinstance(x,dict)}
                studios=[]
                for studio in staffing.get("studios",[]):
                    candidates=[]
                    for agent_id in studio.get("talent_pool_profile_ids",[]):
                        profile=profile_by_id.get(agent_id,{})
                        path_record=learning_by_id.get(agent_id,{})
                        candidates.append({
                            "agent_id":agent_id,
                            "display_name":profile.get("display_name",agent_id),
                            "home_department":profile.get("department"),
                            "enrollment_state":path_record.get("enrollment_state","UNKNOWN"),
                            "qualification_state":path_record.get("qualification_state","UNKNOWN"),
                            "assignment_state":"PROFILE_ONLY",
                        })
                    studios.append({
                        **studio,
                        "lead_state":"VACANT" if not studio.get("lead_agent_id") else "ASSIGNED",
                        "talent_pool":candidates,
                        "active_assignment_count":sum(1 for assignment in staffing.get("current_assignments",[])
                            if assignment.get("studio_id")==studio.get("studio_id")),
                    })
                self._json({
                    "division":division,
                    "staffing_state":staffing.get("status","UNKNOWN"),
                    "division_lead":staffing.get("division_lead"),
                    "staffing_policy":staffing.get("staffing_policy"),
                    "studios":studios,
                    "mission_templates":missions.get("mission_templates",[]),
                    "mission_controls":missions.get("global_controls",{}),
                    "active_assignment_count":len(staffing.get("current_assignments",[])),
                    "default_budget_eur":staffing.get("staffing_policy",{}).get("default_budget_eur",0),
                    "portfolio_businesses":divisions.get("portfolio_businesses",[]),
                    "accounting_boundary":staffing.get("accounting_boundary",{}),
                    "revenue_evidence_state":"NO_VERIFIED_REVENUE_RETURNED_BY_THIS_STATIC_ORGANIZATION_PROJECTION",
                    "customer_contact_enabled":False,
                    "spend_enabled":False,
                    "whetzy_production_write_enabled":False,
                    "read_only":True,
                    "as_of":staffing.get("as_of"),
                }); return
            except (OSError,UnicodeDecodeError,json.JSONDecodeError,TypeError) as exc:
                self._send(503,"Business Ventures registry could not be loaded: "+type(exc).__name__,"text/plain; charset=utf-8"); return
        if path == "/api/owner/business-studio/workspace":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            workspace=host.get("business_studio_workspace") if host else None
            if workspace is None:
                self._send(503,"Business Studio workspace is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(workspace.snapshot(owner_token=token,limit=int(raw_limit))); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
        if path == "/api/owner/commercial/workspace":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            workspace=host.get("commercial_workspace") if host else None
            if workspace is None:
                self._send(503,"Commercial opportunity workspace is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(workspace.snapshot(owner_token=token,limit=int(raw_limit))); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
        if path == "/api/owner/pilots":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            pilot=host.get("read_only_pilot") if host else None
            if pilot is None:
                self._send(503,"Read-only pilot harness is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            raw_limit=query.get("limit",["50"])[0]
            if not raw_limit.isdigit():
                self._send(400,"limit must be an integer","text/plain; charset=utf-8"); return
            try:
                self._json(pilot.list_pilots_authenticated(
                    owner_sessions=self._owner_sessions_for(pilot.owner_id),owner_session=token,
                    limit=int(raw_limit))); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path.startswith("/api/owner/pilots/"):
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            pilot=host.get("read_only_pilot") if host else None
            if pilot is None:
                self._send(503,"Read-only pilot harness is not attached","text/plain; charset=utf-8"); return
            pilot_id=unquote(path[len("/api/owner/pilots/"):])
            if not pilot_id or "/" in pilot_id:
                self._send(400,"Invalid pilot identifier","text/plain; charset=utf-8"); return
            try:
                self._json(pilot.get_pilot_authenticated(
                    owner_sessions=self._owner_sessions_for(pilot.owner_id),owner_session=token,
                    pilot_id=pilot_id)); return
            except KeyError:
                self._send(404,"Pilot not found","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path == "/api/owner/models/policy-evidence":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            archive=host.get("model_evidence_archive") if host else None
            if archive is None:
                self._send(503,"Model evidence archive is not attached","text/plain; charset=utf-8"); return
            if principal.get("actor_id") != getattr(archive,"owner_id",None):
                self._send(403,"Canonical model archive Owner principal required","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            evidence_type=query.get("type",[None])[0]
            try:
                raw_limit=query.get("limit",["100"])[0]
                if not raw_limit.isdigit(): raise ValueError("limit must be an integer")
                limit=int(raw_limit)
                self._json(archive.list_policy_evidence(owner_id=principal.get("actor_id"),
                    evidence_type=evidence_type,limit=limit,
                    owner_sessions=self._owner_sessions_for(archive.owner_id),owner_session=token)); return
            except PermissionError:
                self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Model policy evidence is unavailable or invalid","text/plain; charset=utf-8"); return
        if path.startswith("/api/owner/models/policy-evidence/"):
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            archive=host.get("model_evidence_archive") if host else None
            if archive is None:
                self._send(503,"Model evidence archive is not attached","text/plain; charset=utf-8"); return
            if principal.get("actor_id") != getattr(archive,"owner_id",None):
                self._send(403,"Canonical model archive Owner principal required","text/plain; charset=utf-8"); return
            evidence_id=unquote(path[len("/api/owner/models/policy-evidence/"):])
            try:
                self._json(archive.get_policy_evidence(owner_id=principal.get("actor_id"),evidence_id=evidence_id,
                    owner_sessions=self._owner_sessions_for(archive.owner_id),owner_session=token)); return
            except PermissionError:
                self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
            except KeyError:
                self._send(404,"Model policy evidence not found","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Model policy evidence is unavailable or invalid","text/plain; charset=utf-8"); return
        if path in {"/api/agent/mailbox/inbox","/api/agent/mailbox/outbox"}:
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            mailbox=host.get("mailbox") if host else None
            if mailbox is None or not mailbox.protection_ready:
                self._send(503,"Encrypted runtime mailbox is not available","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                if path=="/api/agent/mailbox/inbox":
                    self._json(mailbox.list_inbox(recipient_token=token,limit=50)); return
                self._json(mailbox.list_outbox(sender_token=token,limit=50)); return
            except PermissionError:
                self._send(403,"Agent session is not authorized","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return

        if path=="/api/owner/runtime/actions/unresolved":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            reconciler=host.get("action_reconciler") if host else None
            if reconciler is None:
                self._send(503,"Prepared action reconciler is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            try:
                limit=int(query.get("limit",["200"])[0])
                self._json(reconciler.list_unresolved_authenticated(
                    owner_sessions=self._owner_sessions_for(reconciler.owner_id),owner_session=token,limit=limit)); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path=="/api/owner/runtime/actions/history":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            reconciler=host.get("action_reconciler") if host else None
            if reconciler is None:
                self._send(503,"Prepared action reconciler is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            agent_id=query.get("agent_id",[""])[0]
            idempotency_key=query.get("idempotency_key",[""])[0]
            try:
                self._json(reconciler.history_authenticated(owner_sessions=self._owner_sessions_for(reconciler.owner_id),
                    owner_session=token,agent_id=agent_id,idempotency_key=idempotency_key)); return
            except OwnerAuthenticationError:
                self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path=="/api/owner/resource-budgets/outstanding":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            budgets=host.get("resource_budgets") if host else None
            if budgets is None:
                self._send(503,"Prepared resource budget ledger is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            period=query.get("period",[None])[0]
            raw_limit=query.get("limit",["500"])[0]
            try:
                limit=int(raw_limit)
                self._json(budgets.list_outstanding_authenticated(
                    owner_sessions=self._owner_sessions_for(budgets.owner_id),owner_session=token,
                    period=period or None,limit=limit)); return
            except PermissionError:
                self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path=="/api/owner/resource-budgets/alerts":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            budgets=host.get("resource_budgets") if host else None
            if budgets is None:
                self._send(503,"Prepared resource budget ledger is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            period=query.get("period",[None])[0]
            if not period:
                self._send(400,"period is required","text/plain; charset=utf-8"); return
            try:
                self._json(budgets.evaluate_alerts_authenticated(
                    owner_sessions=self._owner_sessions_for(budgets.owner_id),owner_session=token,
                    period=period)); return
            except PermissionError:
                self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if path=="/api/owner/resource-budgets/summary":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            budgets=host.get("resource_budgets") if host else None
            if budgets is None:
                self._send(503,"Prepared resource budget ledger is not attached","text/plain; charset=utf-8"); return
            try:
                self._json(budgets.summary_authenticated(
                    owner_sessions=self._owner_sessions_for(budgets.owner_id),owner_session=token)); return
            except PermissionError:
                self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
        if path=="/api/owner/models/evidence":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            archive=host.get("model_evidence_archive") if host else None
            if archive is None:
                self._send(503,"Model evidence archive is not attached","text/plain; charset=utf-8"); return
            if principal.get("actor_id") != getattr(archive,"owner_id",None):
                self._send(403,"Canonical model archive Owner principal required","text/plain; charset=utf-8"); return
            try:
                self._json(archive.list_evidence(owner_id=principal.get("actor_id"),limit=100,
                    owner_sessions=self._owner_sessions_for(archive.owner_id),owner_session=token)); return
            except PermissionError:
                self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Model evidence inventory is unavailable or invalid","text/plain; charset=utf-8"); return
        if path=="/api/owner/mailbox/outbox":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER":
                self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            mailbox=host.get("mailbox") if host else None
            if mailbox is None:
                self._send(503,"Prepared runtime mailbox is not attached","text/plain; charset=utf-8"); return
            if principal.get("actor_id")!=mailbox.owner_id:
                self._send(403,"Canonical mailbox Owner principal required","text/plain; charset=utf-8"); return
            try:
                self._json(mailbox.list_owner_outbox_authenticated(
                    owner_sessions=self._owner_sessions_for(mailbox.owner_id),owner_session=token,limit=100)); return
            except PermissionError:
                self._send(401,"Invalid or revoked Owner session","text/plain; charset=utf-8"); return
        if path=="/api/owner/coordination/inbox":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            self._json(self.server.coordination.inbox(token=token,limit=100)); return
        if path.startswith("/api/owner/coordination/thread/"):
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            thread_id=unquote(path[len("/api/owner/coordination/thread/"):])
            self._json(self.server.coordination.thread(token=token,correlation_id=thread_id,limit=100)); return
        if path=="/api/owner/runtime/supervisor/runs":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            supervisor=host.get("supervisor") if host else None
            if supervisor is None:
                self._send(503,"Prepared runtime supervisor is not attached","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if (principal.get("role")!="OWNER"
                    or principal.get("actor_id")!=getattr(supervisor,"owner_id",None)):
                self._send(403,"Canonical supervisor Owner principal required","text/plain; charset=utf-8"); return
            try:
                sessions=self._owner_sessions_for(supervisor.owner_id,owner_session=token)
                self._json(project_supervisor_runs(supervisor.recent_runs(
                    limit=50,owner_sessions=sessions,owner_session=token),
                    allowed_agent_ids=supervisor.agent_ids)); return
            except PermissionError:
                self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
            except (TypeError, ValueError, RuntimeError, sqlite3.Error):
                self._send(503,"Supervisor run history is unavailable or invalid","text/plain; charset=utf-8"); return
        if path.startswith("/api/owner/governance/decisions/") and path.endswith("/journal"):
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            governance=host.get("institutional_governance") if host else None
            if governance is None:
                self._send(503,"Institutional governance engine is not attached","text/plain; charset=utf-8"); return
            docket_id=unquote(path[len("/api/owner/governance/decisions/"):-len("/journal")].strip("/"))
            try: self._json(governance.list_decision_journal(owner_token=token,docket_id=docket_id))
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8")
            except KeyError:
                self._send(404,"Record not found","text/plain; charset=utf-8")
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8")
            return
        if path=="/api/owner/executive/notifications/policy":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            policy=host.get("external_notifications") if host else None
            if policy is None:
                self._send(503,"External notification policy is not attached","text/plain; charset=utf-8"); return
            try: self._json(policy.snapshot(owner_token=token))
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8")
            return
        if path=="/api/owner/executive/briefing":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("executive_briefing") if host else None
            if service is None:
                self._send(503,"Executive briefing service is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query)
            try:
                result=service.get(owner_token=token,briefing_date=query.get("date",[None])[0])
                self._json({"briefing":result,"available":result is not None})
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8")
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8")
            return
        if path=="/api/owner/executive/alerts":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            queue=host.get("executive_alerts") if host else None
            if queue is None:
                self._send(503,"Executive alert queue is not attached","text/plain; charset=utf-8"); return
            query=parse_qs(urlsplit(self.path).query)
            try:
                limit=int(query.get("limit",["100"])[0])
                rows=queue.list(owner_token=token,status=query.get("status",[None])[0],
                    severity=query.get("severity",[None])[0],limit=limit)
                self._json({"alerts":rows,"summary":queue.summary(owner_token=token),
                    "external_delivery":"DISABLED"})
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8")
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8")
            return
        if path=="/api/owner/executive/telemetry":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            telemetry=host.get("executive_telemetry") if host else None
            if telemetry is None:
                self._send(503,"Executive telemetry is not attached","text/plain; charset=utf-8"); return
            try:
                snapshot=telemetry.snapshot(owner_token=token)
                self._json(project_executive_telemetry(snapshot))
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8")
            except (TypeError, ValueError):
                self._send(503,"Executive telemetry is unavailable or invalid","text/plain; charset=utf-8")
            return
        if path=="/api/owner/jarvis/authority":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            authority=host.get("executive_authority") if host else None
            if authority is None:
                self._send(503,"JARVIS executive authority is not attached","text/plain; charset=utf-8"); return
            try: self._json(authority.snapshot(owner_token=token))
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8")
            return
        if path=="/api/executive/summary":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            with closing(sqlite3.connect(self.server.database)) as db, db:
                counts={}
                for table,key in (("missions","missions"),("task_queue","tasks"),("runtime_runs","runtime_runs")):
                    try: counts[key]=db.execute("SELECT COUNT(*) FROM "+table).fetchone()[0]
                    except sqlite3.OperationalError: counts[key]=0
                try: counts["awaiting_owner_review"]=db.execute(
                    "SELECT COUNT(*) FROM missions WHERE status IN ('AWAITING_OWNER_REVIEW','AWAITING_REVIEW')").fetchone()[0]
                except sqlite3.OperationalError: counts["awaiting_owner_review"]=0
            report=inspect_history(self.server.ledger)
            attached=getattr(self.server,"runtime_host",None)
            whetzy_status=whetzy_integration_status(attached,self.server.ledger)
            self._json({"authenticated":True,"owner_id":self.server.verify_principal(token)["actor_id"],
                "counts":counts,"coordination":self.server.coordination.summary(),
                "whetzy_integration":whetzy_status,
                "history_chain_valid":report.chain_valid,
                "runtime_state":"PREPARED_DORMANT" if attached else "NOT_STARTED_OR_NOT_ATTACHED",
                "supervisor_mode":"OWNER_INVOKED_BOUNDED_TICK" if attached and attached.get("supervisor") else "DISABLED",
                "external_delivery":"DISABLED"})
            return
        if path=="/api/runtime/resources":
            self._json(resource_snapshot(getattr(self.server,"data_dir",ROOT)))
            return
        if path=="/api/runtime/status":
            model_file=ROOT/"config"/"model_catalog.json"
            try:
                catalog=json.loads(model_file.read_text(encoding="utf-8"))
                models=catalog.get("models",[])
                enabled=[x for x in models if x.get("enabled") is True and x.get("available") is True]
            except (OSError,json.JSONDecodeError):
                enabled=[]
            with closing(sqlite3.connect(self.server.database)) as db, db:
                tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                runs=0; pending=0
                if "runtime_runs" in tables:
                    runs=db.execute("SELECT COUNT(*) FROM runtime_runs").fetchone()[0]
                    pending=db.execute("SELECT COUNT(*) FROM runtime_runs WHERE status='AWAITING_REVIEW'").fetchone()[0]
            attached=getattr(self.server,"runtime_host",None)
            lifecycle=attached.get("lifecycle") if isinstance(attached,dict) else None
            lifecycle_raw=lifecycle.status() if lifecycle is not None else {"state":"NOT_ATTACHED","ready":False}
            lifecycle_status=_project_runtime_lifecycle_status(lifecycle_raw)
            supervisor=attached.get("supervisor") if attached else None
            worker_pool=attached.get("worker_supervisor") if attached else None
            worker_raw=worker_pool.status() if worker_pool is not None else {"supervisor":"NOT_CONFIGURED","active_workers":0}
            worker_status=_project_runtime_worker_status(worker_raw)
            worker_state=worker_status.get("supervisor")
            workers_started=worker_state in {"RUNNING","STOPPING"}
            operations=attached.get("operations") if attached else None
            operations_raw=(operations.status() if operations is not None and callable(getattr(operations,"status",None))
                else {"state":"STATUS_UNAVAILABLE" if operations is not None else "NOT_CONFIGURED"})
            operations_status=_project_runtime_operations_status(operations_raw)
            mailbox_processing=attached.get("mailbox_processing") if attached else None
            mailbox_raw=(mailbox_processing.status() if mailbox_processing is not None
                and callable(getattr(mailbox_processing,"status",None))
                else {"state":"NOT_CONFIGURED"})
            mailbox_processing_status=_project_runtime_mailbox_status(mailbox_raw)
            ready=lifecycle_status.get("state")=="READY"
            self._json({"kernel":"AVAILABLE_IN_CODE",
                "executor":"PREPARED_HOST_ATTACHED" if attached else "NOT_ATTACHED_TO_MISSION_CONTROL",
                "lifecycle":lifecycle_status,
                "provider_candidates_enabled":len(enabled),
                "live_model_adapters":len(attached.get("model_adapters",[])) if attached else 0,
                "active_agent_sessions":worker_status.get("active_workers",0),
                "prepared_agent_workers":len(attached.get("mailbox_workers",{})) if attached else 0,
                "worker_pool":worker_status,
                "operations":operations_status,
                "mailbox_processing":mailbox_processing_status,
                "supervisor_available":bool(supervisor),
                "supervisor_mode":"OWNER_INVOKED_BOUNDED_TICK" if supervisor and ready else "BLOCKED_UNTIL_READY" if supervisor else "DISABLED",
                "can_accept_supervisor_ticks":bool(supervisor and ready),
                "recorded_runs":runs,"awaiting_review":pending,
                "execution_enabled":bool(supervisor and ready),
                "workers_started":workers_started,
                "note":"Host is prepared but dormant until Owner activation. Activation does not start background workers, periodic operations, or provider calls." if attached and not ready else "Host lifecycle is READY; bounded Owner-invoked ticks are available. Worker-pool state is reported separately." if ready else "The runtime kernel is implemented, but no runtime host is attached or agent worker activated."})
            return
        if path=="/api/runtime/runs":
            with closing(sqlite3.connect(self.server.database)) as db, db:
                try:
                    rows=db.execute("SELECT run_id,task_id,agent_id,provider,model_id,status,artifact_hash,created_at FROM runtime_runs ORDER BY created_at DESC LIMIT 50").fetchall()
                except sqlite3.OperationalError: rows=[]
            self._json([{"run_id":r[0],"task_id":r[1],"agent_id":r[2],"provider":r[3],
                "model_id":r[4],"status":r[5],"artifact_hash":r[6],"created_at":r[7]} for r in rows])
            return
        if path=="/api/office-layout":
            try:
                layout=json.loads(OFFICE_LAYOUT.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                self._send(503,"Office layout configuration unavailable","text/plain; charset=utf-8"); return
            self._json(layout)
            return
        if path.startswith("/api/agents/") and path.endswith("/events"):
            agent_id=unquote(path[len("/api/agents/"):-len("/events")].strip("/"))
            if not agent_id or "/" in agent_id:
                self._send(400,"Invalid agent identifier","text/plain; charset=utf-8"); return
            events=[e for e in self.server.ledger.list_events(limit=10000,latest=True)
                    if e.actor_id==agent_id or e.aggregate_id==agent_id][:100]
            self._json([{"id":e.event_id,"time":e.timestamp_utc,"actor":e.actor_id,
                "domain":e.domain,"type":e.event_type,"aggregate":e.aggregate_id,
                "hash":e.event_hash} for e in events])
            return
        if path=="/api/presence":
            # Only explicit runtime location/presence events may place an agent in a live room.
            latest = {}
            try:
                layout = json.loads(OFFICE_LAYOUT.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                self._send(503, "Office layout configuration unavailable", "text/plain; charset=utf-8")
                return
            allowed_statuses = {"WORKING", "RESEARCHING", "REVIEWING", "IN_MEETING",
                                "WAITING", "BLOCKED", "IDLE", "RECREATION", "OFFLINE"}
            valid_rooms = {
                floor_id: {room["id"] for room in floor.get("rooms", [])}
                for floor_id, floor in layout.get("floors", {}).items()
            }
            for event in self.server.ledger.list_events(limit=10000, latest=True):
                if event.event_type not in {"agent.location.changed", "agent.presence.changed"}:
                    continue
                if event.aggregate_id in latest:
                    continue  # Events arrive newest-first; preserve the first valid event per agent.
                if event.actor_id != event.aggregate_id or event.actor_version.strip().lower() in {"", "unknown", "unassigned"}:
                    continue
                if event.payload.get("schema_version") != "1.0.0" or not event.payload.get("session_ref"):
                    continue
                location_id = event.payload.get("location_id")
                floor_id = event.payload.get("floor_id")
                status = event.payload.get("status", "UNKNOWN")
                mission_id = event.payload.get("mission_id")
                if (isinstance(location_id, str) and isinstance(floor_id, str)
                        and isinstance(status, str) and (mission_id is None or isinstance(mission_id, str))
                        and floor_id in valid_rooms and location_id in valid_rooms[floor_id]
                        and status in allowed_statuses):
                    latest[event.aggregate_id] = {
                        "agent_id": event.aggregate_id, "location_id": location_id,
                        "floor_id": floor_id, "status": status,
                        "mission_id": mission_id,
                        "event_id": event.event_id, "time": event.timestamp_utc,
                    }
            self._json(list(latest.values()))
            return
        if path=="/api/events":
            events=self.server.ledger.list_events(limit=100,latest=True)
            self._json([{"id":e.event_id,"time":e.timestamp_utc,"actor":e.actor_id,"version":e.actor_version,
                "domain":e.domain,"type":e.event_type,"aggregate":e.aggregate_id,"payload":e.payload,
                "hash":e.event_hash} for e in events])
            return
        if path=="/api/agents":
            with closing(sqlite3.connect(self.server.database)) as db, db:
                try:
                    rows=db.execute("""SELECT p.agent_id,p.display_name,p.department,p.role,
                        p.runtime_version,p.profile_version,COALESCE(m.metadata_json,'{}'),
                        COALESCE(m.metadata_version,0)
                        FROM agent_profiles p LEFT JOIN agent_profile_metadata m
                        ON m.agent_id=p.agent_id AND m.metadata_version=(
                            SELECT MAX(m2.metadata_version) FROM agent_profile_metadata m2
                            WHERE m2.agent_id=p.agent_id)
                        ORDER BY p.department,p.agent_id""").fetchall()
                except sqlite3.OperationalError:
                    try:
                        rows=db.execute("""SELECT agent_id,display_name,department,role,
                            runtime_version,profile_version,'{}',0
                            FROM agent_profiles ORDER BY department,agent_id""").fetchall()
                    except sqlite3.OperationalError:
                        rows=[]
            self._json([{"id":r[0],"name":r[1],"department":r[2],"role":r[3],
                "runtime":r[4],"profile_version":r[5],"metadata":json.loads(r[6]),
                "metadata_version":r[7]} for r in rows])
            return
        if path=="/api/tasks":
            with closing(sqlite3.connect(self.server.database)) as db, db:
                try:
                    rows = db.execute("""SELECT task_id, mission_id, title, department,
                        assigned_agent_id, required_skill, status, attempt_count, max_attempts,
                        lease_expires_at, last_error, updated_at, depends_on_json
                        FROM task_queue ORDER BY updated_at DESC LIMIT 100""").fetchall()
                except sqlite3.OperationalError:
                    rows = []
            self._json([{"id": r[0], "mission_id": r[1], "title": r[2],
                "department": r[3], "assigned_agent_id": r[4], "required_skill": r[5],
                "status": r[6], "attempt_count": r[7], "max_attempts": r[8],
                "lease_expires_at": r[9], "last_error": r[10], "updated_at": r[11],
                "depends_on": json.loads(r[12] or "[]")}
                for r in rows])
            return
        if path=="/api/missions":
            with closing(sqlite3.connect(self.server.database)) as db, db:
                try:
                    rows=db.execute("SELECT mission_id,title,department,status,acceptance_json,owner_approval_required,approval_ref FROM missions ORDER BY updated_at DESC LIMIT 100").fetchall()
                except sqlite3.OperationalError: rows=[]
            self._json([{"id":r[0],"title":r[1],"department":r[2],"status":r[3],
                "acceptance":json.loads(r[4]),"approval_required":bool(r[5]),"approval_ref":r[6]} for r in rows])
            return
        asset="index.html" if path=="/" else path.lstrip("/")
        if asset not in ASSETS:
            self._send(404,"Not found","text/plain; charset=utf-8"); return
        try: content=(UI_ROOT/asset).read_bytes()
        except OSError:
            self._send(503,"Mission Control UI assets unavailable","text/plain; charset=utf-8"); return
        self._send(200,content,ASSETS[asset])

    def do_POST(self):
        if not self._host_allowed():
            self._send(403,"Forbidden","text/plain; charset=utf-8"); return
        if not self._origin_allowed():
            self._send(403,"Cross-origin request denied","text/plain; charset=utf-8"); return
        request_path=urlsplit(self.path).path
        # KnowledgeStore is a read-only Owner observatory at the HTTP boundary.
        # Fail closed before any generic POST/message fallback can interpret its body.
        if request_path == "/api/knowledge" or request_path.startswith("/api/knowledge/"):
            self._send(405,"Knowledge endpoints are read-only","text/plain; charset=utf-8")
            return
        if request_path=="/api/agent/presence":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Verified internal Agent principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("presence_service") if isinstance(host,dict) else None
            if service is None:
                self._send(503,"Runtime presence service is not attached","text/plain; charset=utf-8"); return
            agent_id=principal.get("actor_id")
            runtime_principal=next((p for p in host.get("principals",[])
                if getattr(p,"agent_id",None)==agent_id),None)
            if runtime_principal is None:
                self._send(403,"Agent is not an active runtime principal","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=8000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                required={"floor_id","location_id","status"}
                allowed=required|{"mission_id"}
                if not isinstance(payload,dict) or not required.issubset(payload) or not set(payload).issubset(allowed):
                    raise ValueError("Presence payload must contain floor_id, location_id, status and optional mission_id")
                profile=host["profile_store"].get(agent_id)
                if profile.runtime_version!=runtime_principal.runtime_version:
                    self._send(403,"Agent runtime version no longer matches its registered profile","text/plain; charset=utf-8"); return
                result=service.record(agent_id=agent_id,
                    runtime_version=runtime_principal.runtime_version,
                    session_ref="session-sha256:"+hashlib.sha256(token.encode("utf-8")).hexdigest(),
                    floor_id=payload["floor_id"],location_id=payload["location_id"],
                    status=payload["status"],mission_id=payload.get("mission_id"))
                self._json(result); return
            except KeyError:
                self._send(403,"Agent profile is not registered","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Presence authorization denied","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path.startswith("/api/agent/governance/"):
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Verified internal Agent principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            governance=host.get("institutional_governance") if isinstance(host,dict) else None
            if governance is None:
                self._send(503,"Institutional governance engine is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=16000:
                    raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                if not isinstance(payload,dict):
                    raise ValueError("JSON object required")
                if request_path=="/api/agent/governance/dockets":
                    required={"docket_id","body_id","title","question","evidence_refs"}
                    allowed=required|{"impact","requires_owner"}
                    if not required.issubset(payload) or not set(payload).issubset(allowed):
                        raise ValueError("Docket payload requires docket_id, body_id, title, question, evidence_refs and optional impact/requires_owner")
                    governance.create_docket(agent_token=token,docket_id=payload["docket_id"],
                        body_id=payload["body_id"],title=payload["title"],question=payload["question"],
                        evidence_refs=payload["evidence_refs"],impact=payload.get("impact","ORDINARY"),
                        requires_owner=payload.get("requires_owner",True))
                    self._json({"status":"DRAFT_CREATED","docket_id":payload["docket_id"]}); return
                if request_path=="/api/agent/governance/dockets/convene":
                    if set(payload)!={"docket_id"}: raise ValueError("Convene requires exactly docket_id")
                    governance.convene(agent_token=token,docket_id=payload["docket_id"])
                    self._json({"status":"CONVENED","docket_id":payload["docket_id"]}); return
                if request_path=="/api/agent/governance/dockets/attend":
                    if set(payload)!={"docket_id"}: raise ValueError("Attendance requires exactly docket_id")
                    governance.attend(agent_token=token,docket_id=payload["docket_id"])
                    self._json({"status":"ATTENDANCE_RECORDED","docket_id":payload["docket_id"]}); return
                if request_path=="/api/agent/governance/dockets/suspend":
                    if set(payload)!={"docket_id","reason_ref"}: raise ValueError("Suspension requires exactly docket_id and reason_ref")
                    governance.suspend_docket(agent_token=token,docket_id=payload["docket_id"],reason_ref=payload["reason_ref"])
                    self._json({"status":"SUSPENDED","docket_id":payload["docket_id"]}); return
                if request_path=="/api/agent/governance/dockets/recuse":
                    if set(payload)!={"docket_id","reason_ref"}: raise ValueError("Recusal requires exactly docket_id and reason_ref")
                    governance.recuse(agent_token=token,docket_id=payload["docket_id"],reason_ref=payload["reason_ref"])
                    self._json({"status":"RECUSAL_RECORDED","docket_id":payload["docket_id"]}); return
                if request_path=="/api/agent/governance/dockets/amend":
                    expected={"docket_id","motion_id","amendment_id","text","evidence_refs"}
                    if set(payload)!=expected: raise ValueError("Amendment requires exactly docket_id, motion_id, amendment_id, text and evidence_refs")
                    governance.submit_amendment(agent_token=token,docket_id=payload["docket_id"],
                        motion_id=payload["motion_id"],amendment_id=payload["amendment_id"],
                        text=payload["text"],evidence_refs=payload["evidence_refs"])
                    self._json({"status":"AMENDMENT_RECORDED","amendment_id":payload["amendment_id"]}); return
                if request_path=="/api/agent/governance/motions":
                    expected={"docket_id","motion_id","text","evidence_refs"}
                    if set(payload)!=expected: raise ValueError("Motion requires exactly docket_id, motion_id, text and evidence_refs")
                    governance.submit_motion(agent_token=token,docket_id=payload["docket_id"],
                        motion_id=payload["motion_id"],text=payload["text"],evidence_refs=payload["evidence_refs"])
                    self._json({"status":"MOTION_RECORDED","motion_id":payload["motion_id"]}); return
                if request_path=="/api/agent/governance/votes":
                    expected={"docket_id","motion_id","choice","rationale_ref"}
                    if set(payload)!=expected: raise ValueError("Vote requires exactly docket_id, motion_id, choice and rationale_ref")
                    governance.vote(agent_token=token,docket_id=payload["docket_id"],motion_id=payload["motion_id"],
                        choice=payload["choice"],rationale_ref=payload["rationale_ref"])
                    self._json({"status":"VOTE_RECORDED","docket_id":payload["docket_id"],"motion_id":payload["motion_id"]}); return
                if request_path=="/api/agent/governance/dockets/close":
                    if set(payload)!={"docket_id","motion_id"}: raise ValueError("Docket close requires exactly docket_id and motion_id")
                    result=governance.close_docket(agent_token=token,docket_id=payload["docket_id"],motion_id=payload["motion_id"])
                    self._json(result); return
                self._send(404,"Unknown governance operation","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Governance action is outside the authenticated seat or mandate","text/plain; charset=utf-8"); return
            except KeyError:
                self._send(404,"Governance record not found","text/plain; charset=utf-8"); return
            except RuntimeError as exc:
                self._send(409,str(exc),"text/plain; charset=utf-8"); return
            except (ValueError,TypeError,json.JSONDecodeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/owner/runtime/action-approvals":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            host=getattr(self.server,"runtime_host",None)
            expected_owner=(host.get("owner_id") if isinstance(host,dict) else None) or configured_owner_id()
            if principal.get("role")!="OWNER" or principal.get("actor_id")!=expected_owner:
                self._send(403,"Configured Owner principal required","text/plain; charset=utf-8"); return
            policy=host.get("policy") if isinstance(host,dict) else None
            if policy is None:
                self._send(503,"Runtime policy engine is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"approval_ref","expires_at","action","max_amount","max_quantity"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Approval payload must contain exactly approval_ref, expires_at, action, max_amount and max_quantity")
                action_data=payload["action"]
                action_fields={"agent_id","mission_id","compartment","resource","operation",
                    "risk","payload","target_id","scope","amount","quantity"}
                if not isinstance(action_data,dict) or set(action_data)!=action_fields:
                    raise ValueError("Action must contain the complete exact-action identity and scope")
                action=Action(**action_data)
                result=policy.approve_action_authenticated(approval_ref=payload["approval_ref"],
                    action=action,expires_at=payload["expires_at"],owner_token=token,
                    max_amount=payload["max_amount"],max_quantity=payload["max_quantity"])
                self._json(result); return
            except PermissionError:
                self._send(403,"Exact-action approval denied","text/plain; charset=utf-8"); return
            except (ValueError,TypeError,KeyError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/aqil/risk-reviews":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_risk_governance") if host else None
            if service is None:
                self._send(503,"AQIL risk governance is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:];principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Verified internal Agent principal required","text/plain; charset=utf-8"); return
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=20_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"subject_type","subject_id","subject_sha256","review_scope","decision",
                    "rationale","evidence_sha256","conflict_of_interest","conflict_declaration_sha256"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Risk review payload contains missing or unknown fields")
                result=service.review(agent_token=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/owner/aqil/risk-decisions":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_risk_governance") if host else None
            if service is None:
                self._send(503,"AQIL risk governance is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"subject_type","subject_id","decision","rationale","evidence_sha256"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Owner risk decision contains missing or unknown fields")
                result=service.owner_decide(owner_session=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path in {"/api/owner/aqil/paper-portfolios/create",
                "/api/owner/aqil/paper-portfolios/market-snapshots",
                "/api/owner/aqil/paper-portfolios/simulate-order"}:
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_paper_portfolio") if host else None
            if service is None:
                self._send(503,"AQIL paper portfolio service is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=20_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                if not isinstance(payload,dict): raise ValueError("Paper portfolio payload must be an object")
                if request_path.endswith("/create"):
                    method=service.create_portfolio
                    expected={"name","base_currency","initial_cash"}
                elif request_path.endswith("/market-snapshots"):
                    method=service.record_market_snapshot
                    expected={"instrument_id","price","currency","as_of","source_data_sha256"}
                else:
                    method=service.simulate_order
                    expected={"portfolio_id","instrument_id","side","quantity","market_snapshot_id",
                        "idempotency_key","fee_bps","spread_bps","slippage_bps","latency_ms"}
                if set(payload)!=expected: raise ValueError("Paper portfolio payload contains missing or unknown fields")
                result=method(owner_session=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/owner/aqil/research-runs":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_research_pipeline") if host else None
            if service is None:
                self._send(503,"AQIL research pipeline is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=50_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"experiment_id","walk_forward_folds","holdout_start","holdout_end",
                    "purge_seconds","embargo_seconds","baseline_id","random_seed","reproduction_commit"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Research run plan contains missing or unknown fields")
                result=service.prepare_run(owner_session=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/owner/aqil/experiments":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_experiments") if host else None
            if service is None:
                self._send(503,"AQIL experiment registry is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=50_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"experiment_key","version","hypothesis","universe","benchmark","horizon","signal",
                    "feature_set","data_cutoff","target","costs","capacity","failure_modes","kill_criteria",
                    "dataset_ids","source_hashes","code_commit","holdout_commitment_sha256"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Experiment manifest contains missing or unknown fields")
                result=service.preregister(owner_session=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path in {"/api/owner/aqil/market-data/providers",
                "/api/owner/aqil/market-data/instruments","/api/owner/aqil/market-data/datasets"}:
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("aqil_market_data") if host else None
            if service is None:
                self._send(503,"AQIL market-data catalog is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=20_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                if not isinstance(payload,dict): raise ValueError("Catalog payload must be an object")
                if request_path.endswith("/providers"):
                    method=service.register_provider
                    expected={"provider_name","domain","license_type","territory","permitted_uses","rights_evidence_sha256"}
                elif request_path.endswith("/instruments"):
                    method=service.register_instrument
                    expected={"asset_class","symbol","venue","currency","identifier_type","identifier_value"}
                else:
                    method=service.register_dataset
                    expected={"instrument_id","provider_id","source_as_of","delay_seconds","calendar_id",
                        "corporate_actions_status","quality_flags","data_sha256"}
                    expected_optional={"revision_of","retention_days"}
                    if not expected.issubset(payload) or not set(payload).issubset(expected|expected_optional):
                        raise ValueError("Dataset manifest contains missing or unknown fields")
                    result=method(owner_session=token,**payload)
                    self._json(result); return
                if set(payload)!=expected:
                    raise ValueError("Catalog payload contains missing or unknown fields")
                result=method(owner_session=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/owner/wealth/risk":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("founder_portfolio_risk") if host else None
            if service is None:
                self._send(503,"Founder portfolio risk service is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=100_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                required={"reconciliation_id"}
                allowed=required|{"scenarios"}
                if not isinstance(payload,dict) or not required.issubset(payload) or not set(payload).issubset(allowed):
                    raise ValueError("Risk-analysis payload contains missing or unknown fields")
                result=service.analyze(owner_session=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/owner/wealth/reconciliations":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("founder_portfolio_reconciliation") if host else None
            if service is None:
                self._send(503,"Founder portfolio reconciliation service is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=1_000_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                required={"snapshot_id","records"}
                allowed=required|{"retention_days"}
                if not isinstance(payload,dict) or not required.issubset(payload) or not set(payload).issubset(allowed):
                    raise ValueError("Reconciliation payload contains missing or unknown fields")
                result=service.create_reconciliation(owner_session=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Service unavailable","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/owner/wealth/snapshots":
            try: token=self._owner_token()
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            principal=self.server.verify_principal(token)
            if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("founder_portfolio_snapshots") if host else None
            if service is None:
                self._send(503,"Founder personal portfolio snapshot service is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=1_900_000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                required={"source_payload","source_as_of","currency","account_pseudonym"}
                allowed=required|{"retention_days"}
                if not isinstance(payload,dict) or not required.issubset(payload) or not set(payload).issubset(allowed):
                    raise ValueError("Founder snapshot payload contains missing or unknown fields")
                result=service.create_snapshot(owner_session=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Service unavailable","text/plain; charset=utf-8"); return
            except (ValueError,TypeError) as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/token-readiness/paper-orders":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_paper_market") if host else None
            if service is None:
                self._send(503,"Token paper market engine is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:]
                principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Verified internal Agent principal required","text/plain; charset=utf-8"); return
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=8000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"market_id","side","quantity","rationale_sha256","idempotency_key"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Paper order payload contains missing or unknown fields")
                result=service.submit_order(agent_token=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/token-readiness/participation":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_participation") if host else None
            if service is None:
                self._send(503,"Token participation registry is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:]
                principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Verified internal Agent principal required","text/plain; charset=utf-8"); return
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=8000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"proposal_id","interested","scope","conflict_disclosure_sha256","declaration_sha256"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Participation payload contains missing or unknown fields")
                result=service.declare(agent_token=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/token-readiness/reviews":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("token_readiness_reviews") if host else None
            if service is None:
                self._send(503,"Token readiness review registry is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:]
                principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Verified internal Agent principal required","text/plain; charset=utf-8"); return
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"artifact_type","artifact_id","artifact_sha256","decision","rationale",
                    "review_scope","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Token review payload contains missing or unknown fields")
                result=service.review(agent_token=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/owner/session":
            authority=getattr(self.server,"owner_sessions",None)
            if authority is None:
                self._send(503,"Owner session authority is not configured","text/plain; charset=utf-8"); return
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Owner bootstrap credential required","text/plain; charset=utf-8"); return
            try: issued=authority.issue_from_bootstrap(header[7:])
            except PermissionError:
                self._send(401,"Owner bootstrap credential rejected","text/plain; charset=utf-8"); return
            self._json({"access_token":issued,"token_type":"Bearer","expires_in":authority.ttl_seconds})
            return
        if request_path=="/api/agent/finance/documents/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer ") or not header[7:].strip():
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired Agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Qualified accounting reviewer required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_documents") if host else None
            if service is None:
                self._send(503,"Accounting document registry is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"document_id","decision","rationale","evidence_ref","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Accounting document review payload contains missing or unknown fields")
                result=service.review_document(agent_token=token,**payload)
                self._json(result); return
            except RuntimeDenied:
                self._send(401,"Invalid, expired or revoked Agent session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/finance/period-close/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer ") or not header[7:].strip():
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired Agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Qualified accounting reviewer required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_period_close") if host else None
            if service is None:
                self._send(503,"Accounting period close service is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"package_id","decision","rationale","evidence_ref","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Period close review payload contains missing or unknown fields")
                self._json(service.review(agent_token=token,**payload)); return
            except RuntimeDenied:
                self._send(401,"Invalid, expired or revoked Agent session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/finance/tax-obligations/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer ") or not header[7:].strip():
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired Agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Qualified tax/accounting reviewer required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("tax_obligations") if host else None
            if service is None:
                self._send(503,"Tax obligations register is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"obligation_id","decision","rationale","evidence_ref","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Tax obligation review payload contains missing or unknown fields")
                self._json(service.review(agent_token=token,**payload)); return
            except RuntimeDenied:
                self._send(401,"Invalid, expired or revoked Agent session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/finance/treasury-compartments/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer ") or not header[7:].strip():
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired Agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Qualified finance reviewer required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("treasury_compartments") if host else None
            if service is None:
                self._send(503,"Treasury compartment registry is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"compartment_id","decision","rationale","evidence_ref","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Treasury review payload contains missing or unknown fields")
                self._json(service.review(agent_token=token,**payload)); return
            except RuntimeDenied:
                self._send(401,"Invalid, expired or revoked Agent session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/finance/opening-balances/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer ") or not header[7:].strip():
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired Agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Qualified accounting reviewer required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_controls") if host else None
            if service is None:
                self._send(503,"Accounting controls are not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=24000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"opening_id","decision","rationale","evidence_ref","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Opening-balance review payload contains missing or unknown fields")
                self._json(service.review_opening_balance(agent_token=token,**payload)); return
            except RuntimeDenied:
                self._send(401,"Invalid, expired or revoked Agent session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/finance/chart-templates/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer ") or not header[7:].strip():
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired Agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Qualified accounting reviewer required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_chart_templates") if host else None
            if service is None:
                self._send(503,"Accounting chart template registry is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"template_id","decision","rationale","evidence_ref","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Chart review payload contains missing or unknown fields")
                result=service.review(agent_token=token,**payload)
                self._json(result); return
            except RuntimeDenied:
                self._send(401,"Invalid, expired or revoked Agent session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/finance/accounting-policies/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer ") or not header[7:].strip():
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:]
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired Agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Qualified internal accounting reviewer required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("accounting_policy_registry") if host else None
            if service is None:
                self._send(503,"Accounting policy registry is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=10000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"policy_id","decision","rationale","evidence_ref","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Accounting policy review payload contains missing or unknown fields")
                result=service.review_policy(agent_token=token,**payload)
                self._json(result); return
            except RuntimeDenied:
                self._send(401,"Invalid, expired or revoked Agent session","text/plain; charset=utf-8"); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/business-studio/assurance/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("marketplace_deliverable_assurance") if host else None
            if service is None:
                self._send(503,"Marketplace Deliverable Assurance is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:]
                principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Qualified internal Agent reviewer required","text/plain; charset=utf-8"); return
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"submission_id","decision","rationale","evidence_ref","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Deliverable review payload contains missing or unknown fields")
                result=service.review_submission(agent_token=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/business-studio/providers/capabilities/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("external_provider_registry") if host else None
            if service is None:
                self._send(503,"External Provider Registry is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:]
                principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Verified internal Agent reviewer required","text/plain; charset=utf-8"); return
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=12000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"capability_id","decision","rationale","evidence_ref","conflict_of_interest","conflict_declaration_ref"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Capability review payload contains missing or unknown fields")
                result=service.review_capability(agent_token=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
        if request_path=="/api/agent/business-studio/support/cases":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer ") or not header[7:].strip():
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            token=header[7:].strip()
            try:
                principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Invalid or expired agent session","text/plain; charset=utf-8"); return
            if not isinstance(principal,dict) or principal.get("role")!="AGENT":
                self._send(403,"Verified internal Agent principal required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("customer_success") if host else None
            if service is None:
                self._send(503,"Customer Success service is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=8000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"customer_ref_hash","category","severity","summary","purpose_ref","order_id"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Support intake payload contains missing or unknown fields")
                result=service.open_case(agent_token=token,**payload)
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Service unavailable","text/plain; charset=utf-8"); return
        if request_path=="/api/agent/pilot/review":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            pilot=host.get("read_only_pilot") if host else None
            if pilot is None:
                self._send(503,"Read-only pilot harness is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=16000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                if not isinstance(payload,dict): raise ValueError("JSON object required")
                result=pilot.record_independent_pass(agent_token=header[7:],
                    pilot_id=payload.get("pilot_id"),evidence_refs=payload.get("evidence_refs"))
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except KeyError:
                self._send(404,"Pilot not found","text/plain; charset=utf-8"); return
        if request_path=="/api/agent/business-studio/reviews/decision":
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            service=host.get("asset_review") if host else None
            if service is None:
                self._send(503,"Independent AssetReviewService is not attached","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=16000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                expected={"case_id","category","decision","evidence_refs","findings","rationale"}
                if not isinstance(payload,dict) or set(payload)!=expected:
                    raise ValueError("Review payload contains missing or unknown fields")
                result=service.submit_decision(reviewer_session=header[7:],
                    case_id=payload["case_id"],category=payload["category"],decision=payload["decision"],
                    evidence_refs=payload["evidence_refs"],findings=payload["findings"],
                    rationale=payload["rationale"])
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except KeyError:
                self._send(404,"Review case not found","text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Service unavailable","text/plain; charset=utf-8"); return
        if request_path in {"/api/agent/mailbox/send","/api/agent/mailbox/claim","/api/agent/mailbox/acknowledge","/api/agent/mailbox/respond","/api/agent/mailbox/process-one"}:
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            mailbox=host.get("mailbox") if host else None
            if mailbox is None or not mailbox.protection_ready:
                self._send(503,"Encrypted runtime mailbox is not available","text/plain; charset=utf-8"); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=20000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                if not isinstance(payload,dict): raise ValueError("JSON object required")
                token=header[7:]
                if request_path=="/api/agent/mailbox/process-one":
                    identity=self.server.verify_principal(token)
                    if identity.get("role")!="AGENT":
                        self._send(403,"Agent principal required","text/plain; charset=utf-8"); return
                    lifecycle=host.get("lifecycle")
                    if lifecycle is None or lifecycle.status().get("state")!="READY":
                        self._send(503,"Runtime host must be READY before mailbox processing","text/plain; charset=utf-8"); return
                    workers=host.get("mailbox_workers") or {}
                    worker=workers.get(identity.get("actor_id"))
                    if worker is None:
                        self._send(403,"No mailbox worker is provisioned for this principal","text/plain; charset=utf-8"); return
                    if not host.get("worker_execution_ready",False):
                        self._send(503,"Protected worker execution prerequisites are not ready","text/plain; charset=utf-8"); return
                    result=worker.process_one()
                elif request_path=="/api/agent/mailbox/send":
                    result=mailbox.send(sender_token=token,recipient_id=payload.get("recipient_id"),
                        subject=payload.get("subject"),body=payload.get("body"),
                        idempotency_key=payload.get("idempotency_key"),
                        correlation_id=payload.get("correlation_id"),task_id=payload.get("task_id"),
                        ttl_seconds=payload.get("ttl_seconds",86400))
                elif request_path=="/api/agent/mailbox/claim":
                    result=mailbox.claim_next(recipient_token=token,lease_seconds=payload.get("lease_seconds",120))
                elif request_path=="/api/agent/mailbox/acknowledge":
                    result=mailbox.acknowledge_read(recipient_token=token,message_id=payload.get("message_id"),
                        claim_generation=payload.get("claim_generation"))
                else:
                    result=mailbox.respond(recipient_token=token,message_id=payload.get("message_id"),
                        subject=payload.get("subject"),body=payload.get("body"),
                        idempotency_key=payload.get("idempotency_key"),
                        claim_generation=payload.get("claim_generation"),
                        ttl_seconds=payload.get("ttl_seconds",86400))
                self._json(result)
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8")
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8")
            return
        if request_path in {"/api/agent/skill-candidates/propose",
                            "/api/agent/skill-candidates/evaluation",
                            "/api/agent/reflections/create",
                            "/api/agent/reflections/review"}:
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None)
            if not host:
                self._send(503,"Prepared runtime host is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:]
                principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Agent principal required","text/plain; charset=utf-8"); return
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=220000: raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                if not isinstance(payload,dict): raise ValueError("JSON object required")
                if request_path=="/api/agent/skill-candidates/propose":
                    service=host.get("skill_candidates")
                    if service is None: raise RuntimeError("Skill candidate registry is not attached")
                    result=service.propose(agent_token=token,candidate_id=payload.get("candidate_id"),
                        skill_id=payload.get("skill_id"),candidate_kind=payload.get("candidate_kind","SKILL"),
                        target_id=payload.get("target_id"),content=payload.get("content"),
                        rationale=payload.get("rationale"),risk_class=payload.get("risk_class"),
                        evidence_refs=payload.get("evidence_refs"),
                        parent_candidate_id=payload.get("parent_candidate_id"),
                        rollback_candidate_id=payload.get("rollback_candidate_id"))
                elif request_path=="/api/agent/skill-candidates/evaluation":
                    service=host.get("skill_candidates")
                    if service is None: raise RuntimeError("Skill candidate registry is not attached")
                    result=service.report_evaluation(reviewer_token=token,
                        candidate_id=payload.get("candidate_id"),evaluation_ref=payload.get("evaluation_ref"),
                        test_suite_id=payload.get("test_suite_id"),result_digest=payload.get("result_digest"),
                        security_review_ref=payload.get("security_review_ref"))
                elif request_path=="/api/agent/reflections/create":
                    service=host.get("reflections")
                    if service is None: raise RuntimeError("Reflection journal is not attached")
                    result=service.create(agent_token=token,reflection_id=payload.get("reflection_id"),
                        mission_id=payload.get("mission_id"),run_id=payload.get("run_id"),
                        intended_outcome=payload.get("intended_outcome"),
                        self_reported_outcome=payload.get("self_reported_outcome"),
                        failure_modes=payload.get("failure_modes"),assumptions=payload.get("assumptions"),
                        dissent_refs=payload.get("dissent_refs"),reusable_lessons=payload.get("reusable_lessons"),
                        confidence=payload.get("confidence"),evidence_refs=payload.get("evidence_refs"))
                else:
                    service=host.get("reflections")
                    if service is None: raise RuntimeError("Reflection journal is not attached")
                    result=service.review(reviewer_token=token,reflection_id=payload.get("reflection_id"),
                        decision=payload.get("decision"),evidence_ref=payload.get("evidence_ref"))
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Service unavailable","text/plain; charset=utf-8"); return
        if request_path in {"/api/agent/academy/enroll","/api/agent/academy/assess",
            "/api/agent/academy/promotion/propose","/api/agent/academy/merit/assess",
            "/api/agent/academy/succession/assess"}:
            header=self.headers.get("Authorization","")
            if not header.startswith("Bearer "):
                self._send(401,"Agent bearer token required","text/plain; charset=utf-8"); return
            host=getattr(self.server,"runtime_host",None);service=host.get("academy") if host else None
            if service is None:
                self._send(503,"Academy service is not attached","text/plain; charset=utf-8"); return
            try:
                token=header[7:];principal=self.server.verify_principal(token)
                if principal.get("role")!="AGENT":
                    self._send(403,"Agent principal required","text/plain; charset=utf-8"); return
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=220000:raise ValueError("Request body size is invalid")
                payload=json.loads(self.rfile.read(length))
                if not isinstance(payload,dict):raise ValueError("JSON object required")
                if request_path=="/api/agent/academy/enroll":
                    result=service.enroll(agent_token=token,enrollment_id=payload.get("enrollment_id"),
                        curriculum_id=payload.get("curriculum_id"),version=payload.get("version"))
                elif request_path=="/api/agent/academy/assess":
                    result=service.record_assessment(assessor_token=token,assessment_id=payload.get("assessment_id"),
                        enrollment_id=payload.get("enrollment_id"),skill_id=payload.get("skill_id"),rubric_scores=payload.get("rubric_scores"),
                        evidence_refs=payload.get("evidence_refs"))
                elif request_path=="/api/agent/academy/promotion/propose":
                    result=service.propose_promotion(agent_token=token,proposal_id=payload.get("proposal_id"),
                        department=payload.get("department"),proposed_state=payload.get("proposed_state"),
                        rationale=payload.get("rationale"),evidence_refs=payload.get("evidence_refs"))
                elif request_path=="/api/agent/academy/merit/assess":
                    result=service.assess_merit(assessor_token=token,agent_id=payload.get("agent_id"),
                        department=payload.get("department"),evidence_refs=payload.get("evidence_refs"),
                        dimensions=payload.get("dimensions"),
                        integrity_flags=payload.get("integrity_flags"),
                        review_case_id=payload.get("review_case_id"))
                else:
                    result=service.assess_succession(assessor_token=token,role_id=payload.get("role_id"),
                        candidate_agent_id=payload.get("candidate_agent_id"),
                        evidence_refs=payload.get("evidence_refs"),result=payload.get("result"))
                self._json(result); return
            except PermissionError:
                self._send(403,"Permission denied","text/plain; charset=utf-8"); return
            except ValueError as exc:
                self._send(400,str(exc),"text/plain; charset=utf-8"); return
            except RuntimeError:
                self._send(503,"Service unavailable","text/plain; charset=utf-8"); return
        if request_path not in {"/api/owner/jarvis/mission-contract/propose","/api/owner/jarvis/mission-plan/propose","/api/owner/missions/plan/propose","/api/owner/missions/plan/dispatch","/api/owner/memory/index","/api/owner/memory/review","/api/owner/memory/revoke","/api/owner/evolution/evaluate","/api/owner/academy/curricula/publish",
            "/api/owner/academy/certificates/issue","/api/owner/academy/certificates/revoke",
            "/api/owner/academy/mentorship/assign","/api/owner/academy/promotion/review",
            "/api/owner/academy/succession/roles/create","/api/owner/academy/succession/candidates/add",
            "/api/owner/academy/succession/appoint",
            "/api/owner/governance/decisions/context","/api/owner/governance/decisions/outcome",
            "/api/owner/governance/seats/appoint","/api/owner/governance/seats/revoke",
            "/api/owner/governance/resolutions/ratify","/api/owner/executive/briefing/generate","/api/owner/executive/alerts/acknowledge","/api/owner/executive/alerts/assign","/api/owner/executive/alerts/resolve","/api/owner/executive/alerts/lifecycle","/api/owner/coordination/messages","/api/owner/research/search","/api/owner/coordination/acknowledge","/api/owner/coordination/process","/api/owner/runtime/start","/api/owner/runtime/stop","/api/owner/runtime/workers/start","/api/owner/runtime/workers/stop","/api/owner/runtime/operations/start","/api/owner/runtime/operations/stop","/api/owner/runtime/mailbox/start","/api/owner/runtime/mailbox/stop","/api/owner/runtime/supervise","/api/owner/runtime/reconcile","/api/owner/runtime/actions/reconcile","/api/owner/runtime/rotate-key","/api/owner/runtime/retry-key-restart","/api/owner/tasks/reconcile-expired","/api/owner/schedules/dispatch","/api/owner/schedules/register","/api/owner/schedules/materialize","/api/owner/resource-budgets/set","/api/owner/context/publish","/api/owner/context/disable",
            "/api/owner/context/export","/api/owner/context/compartment-policy",
            "/api/owner/context/legal-hold/place","/api/owner/context/legal-hold/release",
            "/api/owner/context/retention/preview","/api/owner/context/retention/sweep",
            "/api/owner/context/legacy/inventory","/api/owner/context/legacy/migrate","/api/owner/pilot/prepare","/api/owner/pilot/accept","/api/owner/mailbox/retention-sweep","/api/owner/models/probe","/api/owner/models/policy-evidence","/api/owner/business-studio/ventures",
            "/api/owner/business-studio/development-plans","/api/owner/business-studio/product-versions",
            "/api/owner/business-studio/reviews/open","/api/owner/business-studio/releases/approve",
            "/api/owner/business-studio/offers","/api/owner/business-studio/offers/approve",
            "/api/owner/business-studio/channels","/api/owner/business-studio/channels/approve",
            "/api/owner/business-studio/listings/prepare","/api/owner/business-studio/quotes",
            "/api/owner/business-studio/quotes/approve","/api/owner/business-studio/orders",
            "/api/owner/business-studio/support/cases/status","/api/owner/business-studio/support/cases/legal-hold",
            "/api/owner/business-studio/support/cases/redact","/api/owner/business-studio/support/retention/redact",
            "/api/owner/token-readiness/proposals","/api/owner/token-readiness/decisions",
            "/api/owner/token-readiness/legal-dossiers","/api/owner/token-readiness/issuer-dossiers",
            "/api/owner/token-readiness/tokenomics-scenarios","/api/owner/token-readiness/contract-specs",
            "/api/owner/token-readiness/paper-markets",
            "/api/owner/finance/documents","/api/owner/finance/documents/approve",
            "/api/owner/finance/documents/payment-evidence",
            "/api/owner/finance/recovery/backups","/api/owner/finance/recovery/restore-preview",
            "/api/owner/finance/tax-obligations","/api/owner/finance/tax-obligations/approve",
            "/api/owner/finance/treasury-compartments",
            "/api/owner/finance/treasury-compartments/approve",
            "/api/owner/finance/treasury-compartments/suspend",
            "/api/owner/finance/accounting-policies","/api/owner/finance/accounting-policies/approve",
            "/api/owner/economy/reward-simulation",
            "/api/owner/business-studio/providers",
            "/api/owner/business-studio/providers/capabilities",
            "/api/owner/business-studio/providers/capabilities/approve",
            "/api/owner/business-studio/providers/revoke",
            "/api/owner/finance/cash-flow/forecast",
            "/api/owner/finance/chart-templates","/api/owner/finance/chart-templates/approve",
            "/api/owner/finance/period-close","/api/owner/finance/period-close/approve",
            "/api/owner/finance/accounting-controls/chart-apply",
            "/api/owner/finance/accounting-controls/opening-balances",
            "/api/owner/finance/accounting-controls/opening-balances/approve",
            "/api/owner/finance/accounting-controls/period-locks",
            "/api/owner/economy/policies","/api/owner/economy/policies/approve",
            "/api/owner/economy/policies/suspend","/api/owner/economy/reward-simulation/policy",
            "/api/owner/business-studio/jobs","/api/owner/business-studio/jobs/approve",
            "/api/owner/business-studio/jobs/cancel",
            "/api/owner/business-studio/assurance/submissions",
            "/api/owner/runtime/reconcile-key-rotation",
            "/api/owner/academy/artifact-review-grants",
            "/api/owner/academy/artifact-review-grants/revoke",
            "/api/owner/resource-budgets/reconcile",
            "/api/owner/resource-budgets/alert-policy"}:
            self._send(405,"Mutation is not exposed","text/plain; charset=utf-8"); return
        try: token=self._owner_token()
        except PermissionError:
            self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
        # These finance routes are constitutionally FGT-only. Authorize the
        # principal before parsing or reading the request body so an authenticated
        # non-FGT principal receives a stable denial, not payload-validation detail.
        fgt_finance_paths={
            "/api/owner/finance/recovery/backups",
            "/api/owner/finance/recovery/restore-preview",
            "/api/owner/finance/period-close",
            "/api/owner/finance/period-close/approve",
            "/api/owner/finance/tax-obligations",
            "/api/owner/finance/tax-obligations/approve",
            "/api/owner/finance/accounting-controls/chart-apply",
            "/api/owner/finance/accounting-controls/opening-balances",
            "/api/owner/finance/accounting-controls/opening-balances/approve",
            "/api/owner/finance/accounting-controls/period-locks",
            "/api/owner/finance/documents",
            "/api/owner/finance/documents/approve",
            "/api/owner/finance/documents/payment-evidence",
            "/api/owner/finance/chart-templates",
            "/api/owner/finance/chart-templates/approve",
            "/api/owner/finance/accounting-policies",
            "/api/owner/finance/accounting-policies/approve",
            "/api/owner/finance/cash-flow/forecast",
            "/api/owner/finance/treasury-compartments",
            "/api/owner/finance/treasury-compartments/approve",
            "/api/owner/finance/treasury-compartments/suspend",
        }
        fgt_principal=None
        if request_path in fgt_finance_paths:
            try:
                fgt_principal=self.server.verify_principal(token)
            except PermissionError:
                self._send(401,"Owner authentication required","text/plain; charset=utf-8"); return
            if (not isinstance(fgt_principal,dict)
                    or fgt_principal.get("role")!="OWNER"
                    or fgt_principal.get("actor_id")!="FGT"):
                self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
        try:
            length=int(self.headers.get("Content-Length","0"))
            body_limit=700000 if request_path=="/api/owner/models/policy-evidence" else 16000
            if not 1<=length<=body_limit: raise ValueError("Request body size is invalid")
            payload=json.loads(self.rfile.read(length))
            if not isinstance(payload,dict): raise ValueError("JSON object required")
            if request_path=="/api/owner/jarvis/mission-contract/propose":
                host=getattr(self.server,"runtime_host",None)
                authority=host.get("executive_authority") if isinstance(host,dict) else None
                if authority is None:
                    self._send(503,"Prepared JARVIS executive authority is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                expected_owner=(host.get("owner_id") or configured_owner_id())
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=expected_owner or expected_owner!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                expected={"founder_request_id","proposal"}
                if set(payload)!=expected:
                    raise ValueError("MissionContract proposal requires exactly founder_request_id and proposal")
                service=JarvisMissionContractService(coordination=self.server.coordination,
                    executive_authority=authority,owner_id=expected_owner)
                try:
                    result=service.prepare(owner_token=token,
                        founder_request_id=payload["founder_request_id"],proposal=payload["proposal"])
                    self._json(result); return
                except PermissionError:
                    self._send(403,"JARVIS preparation mandate denied","text/plain; charset=utf-8"); return
                except KeyError:
                    self._send(404,"Founder Direct Line source message not found","text/plain; charset=utf-8"); return
                except ValueError as exc:
                    self._send(400,str(exc),"text/plain; charset=utf-8"); return
                except JarvisMissionContractError as exc:
                    self._send(409,str(exc),"text/plain; charset=utf-8"); return
                except RuntimeError:
                    self._send(503,"JARVIS MissionContract service unavailable","text/plain; charset=utf-8"); return
            if request_path=="/api/owner/jarvis/mission-plan/propose":
                host=getattr(self.server,"runtime_host",None)
                authority=host.get("executive_authority") if isinstance(host,dict) else None
                dispatcher=host.get("plan_dispatcher") if isinstance(host,dict) else None
                if authority is None or dispatcher is None:
                    self._send(503,"Prepared JARVIS authority/dispatcher is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                expected_owner=(host.get("owner_id") or configured_owner_id())
                if (principal.get("role")!="OWNER" or principal.get("actor_id")!=expected_owner
                        or expected_owner!="FGT"):
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                expected={"founder_request_id","proposal","tasks"}
                if set(payload)!=expected:
                    raise ValueError("JARVIS mission-plan proposal requires exactly founder_request_id, proposal and tasks")
                try:
                    contract_service=JarvisMissionContractService(
                        coordination=self.server.coordination,
                        executive_authority=authority,owner_id=expected_owner)
                    bridge=JarvisMissionPlanBridge(
                        contract_service=contract_service,dispatcher=dispatcher)
                    result=bridge.propose_plan(
                        owner_token=token,founder_request_id=payload["founder_request_id"],
                        proposal=payload["proposal"],tasks=payload["tasks"])
                    self._json(result); return
                except PermissionError:
                    self._send(403,"JARVIS mission-plan preparation denied","text/plain; charset=utf-8"); return
                except KeyError:
                    self._send(404,"Founder Direct Line source message not found","text/plain; charset=utf-8"); return
                except ValueError as exc:
                    self._send(400,str(exc),"text/plain; charset=utf-8"); return
                except JarvisMissionContractError as exc:
                    self._send(409,str(exc),"text/plain; charset=utf-8"); return
                except RuntimeError:
                    self._send(503,"JARVIS mission-plan bridge unavailable","text/plain; charset=utf-8"); return
            if request_path in {"/api/owner/missions/plan/propose","/api/owner/missions/plan/dispatch"}:
                host=getattr(self.server,"runtime_host",None)
                dispatcher=host.get("plan_dispatcher") if isinstance(host,dict) else None
                if dispatcher is None:
                    self._send(503,"Prepared mission plan dispatcher is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                expected_owner=host.get("owner_id") or configured_owner_id()
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=expected_owner:
                    self._send(403,"Configured Owner principal required","text/plain; charset=utf-8"); return
                try:
                    if request_path.endswith("/propose"):
                        expected={"mission_id","objective","department","tasks"}
                        if set(payload)!=expected:
                            raise ValueError("Plan proposal requires exactly mission_id, objective, department and tasks")
                        result=dispatcher.propose(**payload,actor_id=principal["actor_id"])
                        self._json(result); return
                    expected={"mission_id","plan_digest","approval_ref"}
                    if set(payload)!=expected:
                        raise ValueError("Plan dispatch requires exactly mission_id, plan_digest and approval_ref")
                    result=dispatcher.approve_and_dispatch(**payload,
                        owner_sessions=self._owner_sessions_for(dispatcher.owner_id),owner_session=token)
                    self._json(result); return
                except LookupError as exc:
                    self._send(409,str(exc),"text/plain; charset=utf-8"); return
                except KeyError:
                    self._send(404,"Mission plan not found","text/plain; charset=utf-8"); return
            if request_path=="/api/owner/token-readiness/disclosures":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("token_disclosures") if host else None
                if service is None:
                    self._send(503,"Token disclosure registry is not attached","text/plain; charset=utf-8"); return
                expected={"proposal_id","revision","title","audience","channel_hypothesis","body",
                    "source_digests","conflict_statement","claims"}
                if set(payload)!=expected:
                    raise ValueError("Disclosure payload contains missing or unknown fields")
                result=service.create_draft(owner_session=token,**payload)
                self._json(result); return
            if request_path=="/api/owner/token-readiness/disclosures/reviews":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("token_disclosures") if host else None
                if service is None:
                    self._send(503,"Token disclosure registry is not attached","text/plain; charset=utf-8"); return
                expected={"disclosure_id","decision","rationale"}
                if set(payload)!=expected:
                    raise ValueError("Disclosure review payload contains missing or unknown fields")
                result=service.review(owner_session=token,**payload)
                self._json(result); return
            if request_path=="/api/owner/token-readiness/paper-markets":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("token_paper_market") if host else None
                if service is None:
                    self._send(503,"Token paper market engine is not attached","text/plain; charset=utf-8"); return
                expected={"proposal_id","scenario_id","reference_price","liquidity_capacity",
                    "fee_bps","slippage_bps","virtual_quote_budget","source_sha256","observed_at"}
                if set(payload)!=expected:
                    raise ValueError("Paper market payload contains missing or unknown fields")
                result=service.create_market(owner_session=token,**payload)
                self._json(result); return
            if request_path=="/api/owner/token-readiness/contract-specs":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("token_contract_specs") if host else None
                if service is None:
                    self._send(503,"Token contract specification registry is not attached","text/plain; charset=utf-8"); return
                expected={"proposal_id","spec_version","chain_family","token_standard","upgradeability_model",
                    "privileged_roles","supply_cap_rule","vesting_rule","emergency_controls","recovery_model",
                    "threats","invariants","source_spec_sha256","invariant_test_plan_sha256"}
                if set(payload)!=expected:
                    raise ValueError("Contract specification payload contains missing or unknown fields")
                result=service.record_spec(owner_session=token,**payload)
                self._json(result); return
            if request_path=="/api/owner/token-readiness/tokenomics-scenarios":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("tokenomics_scenarios") if host else None
                if service is None:
                    self._send(503,"Tokenomics scenario engine is not attached","text/plain; charset=utf-8"); return
                expected={"proposal_id","scenario_name","max_supply","decimals",
                    "allocation_percentages","vesting_schedule"}
                if set(payload)!=expected:
                    raise ValueError("Tokenomics scenario payload contains missing or unknown fields")
                result=service.create_scenario(owner_session=token,**payload)
                self._json(result); return
            if request_path=="/api/owner/token-readiness/issuer-dossiers":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("token_readiness") if host else None
                if service is None:
                    self._send(503,"Token readiness registry is not attached","text/plain; charset=utf-8"); return
                expected={"proposal_id","issuer_type","accountable_party_ref","jurisdiction_code",
                    "governance_model","liability_scope","legal_entity_evidence_sha256",
                    "beneficial_ownership_evidence_sha256","governance_evidence_sha256"}
                if set(payload)!=expected:
                    raise ValueError("Issuer dossier payload contains missing or unknown fields")
                result=service.record_issuer_dossier(owner_session=token,**payload)
                self._json(result); return
            if request_path=="/api/owner/token-readiness/legal-dossiers":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("token_readiness") if host else None
                if service is None:
                    self._send(503,"Token readiness registry is not attached","text/plain; charset=utf-8"); return
                expected={"proposal_id","jurisdiction_code","rights_and_functions","distribution_assumption",
                    "classification_hypothesis","legal_topics","review_scope","source_evidence_sha256",
                    "as_of_date","counsel_identity_ref","counsel_memo_sha256"}
                if set(payload)!=expected:
                    raise ValueError("Legal dossier payload contains missing or unknown fields")
                result=service.record_legal_dossier(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/token-readiness/proposals","/api/owner/token-readiness/decisions"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("token_readiness") if host else None
                if service is None:
                    self._send(503,"Token readiness registry is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/decisions"):
                    expected={"proposal_id","decision","rationale","evidence_ref"}
                    if set(payload)!=expected:
                        raise ValueError("Token decision payload contains missing or unknown fields")
                    result=service.record_decision(owner_session=token,**payload)
                else:
                    expected={"name","symbol","purpose","token_necessity","alternatives",
                        "issuer_hypothesis","jurisdiction_hypotheses","rights_summary","distribution_model"}
                    if set(payload)!=expected:
                        raise ValueError("Token proposal payload contains missing or unknown fields")
                    result=service.create_proposal(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/finance/recovery/backups",
                "/api/owner/finance/recovery/restore-preview"}:
                principal=fgt_principal
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("financial_recovery") if host else None
                if service is None:
                    self._send(503,"Financial recovery control plane is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/restore-preview"):
                    expected={"artifact_ref"}
                    if set(payload)!=expected: raise ValueError("Restore preview payload contains missing or unknown fields")
                    result=service.preview_restore(owner_session=token,**payload)
                else:
                    expected={"evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Backup payload contains missing or unknown fields")
                    result=service.create_encrypted_backup(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/finance/period-close","/api/owner/finance/period-close/approve"}:
                principal=fgt_principal
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("accounting_period_close") if host else None
                if service is None:
                    self._send(503,"Accounting period close service is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"package_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Period close approval payload contains missing or unknown fields")
                    result=service.approve_close(owner_session=token,**payload)
                else:
                    expected={"period","source_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Period close preparation payload contains missing or unknown fields")
                    result=service.prepare_close(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/finance/tax-obligations",
                "/api/owner/finance/tax-obligations/approve"}:
                principal=fgt_principal
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("tax_obligations") if host else None
                if service is None:
                    self._send(503,"Tax obligations register is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"obligation_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Tax approval payload contains missing or unknown fields")
                    result=service.approve_tracking(owner_session=token,**payload)
                else:
                    expected={"policy_id","obligation_type","jurisdiction_code","period_ref","due_date","currency",
                        "source_stated_amount_minor","counterparty_ref_hash","source_evidence_ref",
                        "source_document_sha256","adviser_review_ref","idempotency_key"}
                    if set(payload)!=expected: raise ValueError("Tax obligation payload contains missing or unknown fields")
                    result=service.create_draft(owner_session=token,**payload)
                self._json(result); return
            if request_path=="/api/owner/finance/cash-flow/forecast":
                principal=fgt_principal if fgt_principal is not None else self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("cash_flow_forecast") if host else None
                if service is None:
                    self._send(503,"Cash-flow forecast service is not attached","text/plain; charset=utf-8"); return
                expected={"currency","horizon_days","baseline_evidence_ref","inflow_best_bps","inflow_base_bps",
                    "inflow_worst_bps","outflow_best_bps","outflow_base_bps","outflow_worst_bps"}
                if set(payload)!=expected: raise ValueError("Cash-flow forecast payload contains missing or unknown fields")
                result=service.forecast(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/finance/treasury-compartments",
                "/api/owner/finance/treasury-compartments/approve",
                "/api/owner/finance/treasury-compartments/suspend"}:
                principal=fgt_principal if fgt_principal is not None else self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("treasury_compartments") if host else None
                if service is None:
                    self._send(503,"Treasury compartment registry is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"compartment_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Treasury approval payload contains missing or unknown fields")
                    result=service.approve(owner_session=token,**payload)
                elif request_path.endswith("/suspend"):
                    expected={"compartment_id","evidence_ref","reason"}
                    if set(payload)!=expected: raise ValueError("Treasury suspension payload contains missing or unknown fields")
                    result=service.suspend(owner_session=token,**payload)
                else:
                    expected={"compartment","version","currency","account_codes","max_exposure_minor",
                        "risk_limit_evidence_ref","classification_evidence_ref","risk_notes"}
                    if set(payload)!=expected: raise ValueError("Treasury compartment payload contains missing or unknown fields")
                    result=service.create_draft(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/finance/accounting-controls/chart-apply",
                "/api/owner/finance/accounting-controls/opening-balances",
                "/api/owner/finance/accounting-controls/opening-balances/approve",
                "/api/owner/finance/accounting-controls/period-locks"}:
                principal=fgt_principal
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("accounting_controls") if host else None
                if service is None:
                    self._send(503,"Accounting controls are not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/chart-apply"):
                    expected={"template_id","evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Chart application payload contains missing or unknown fields")
                    result=service.apply_chart(owner_session=token,**payload)
                elif request_path.endswith("/opening-balances/approve"):
                    expected={"opening_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Opening approval payload contains missing or unknown fields")
                    result=service.approve_and_post_opening_balance(owner_session=token,**payload)
                elif request_path.endswith("/period-locks"):
                    expected={"period","closed","evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Period lock payload contains missing or unknown fields")
                    result=service.set_period_lock(owner_session=token,**payload)
                else:
                    expected={"policy_id","template_id","effective_date","currency","lines",
                        "source_evidence_ref","source_sha256","idempotency_key"}
                    if set(payload)!=expected: raise ValueError("Opening-balance payload contains missing or unknown fields")
                    result=service.create_opening_balance(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/finance/documents","/api/owner/finance/documents/approve",
                "/api/owner/finance/documents/payment-evidence"}:
                principal=fgt_principal
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("accounting_documents") if host else None
                if service is None:
                    self._send(503,"Accounting document registry is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/payment-evidence"):
                    expected={"document_id","payment_direction","payment_date","currency","amount_minor",
                        "source_evidence_ref","source_document_sha256","idempotency_key"}
                    if set(payload)!=expected: raise ValueError("Payment evidence payload contains missing or unknown fields")
                    result=service.record_payment_evidence(owner_session=token,**payload)
                elif request_path.endswith("/approve"):
                    expected={"document_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Document approval payload contains missing or unknown fields")
                    result=service.approve_for_bookkeeping(owner_session=token,**payload)
                else:
                    expected={"entity_key","document_type","counterparty_ref_hash","document_reference",
                        "document_date","due_date","currency","source_stated_gross_minor","source_stated_tax_minor",
                        "expense_category","source_evidence_ref","source_document_sha256"}
                    if set(payload)!=expected: raise ValueError("Accounting document payload contains missing or unknown fields")
                    result=service.record_document(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/finance/chart-templates",
                "/api/owner/finance/chart-templates/approve"}:
                principal=fgt_principal
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("accounting_chart_templates") if host else None
                if service is None:
                    self._send(503,"Accounting chart template registry is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"template_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Chart approval payload contains missing or unknown fields")
                    result=service.approve_template(owner_session=token,**payload)
                else:
                    expected={"policy_id","template_name","version","accounts","source_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Chart template payload contains missing or unknown fields")
                    result=service.create_draft(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/finance/accounting-policies",
                "/api/owner/finance/accounting-policies/approve"}:
                principal=fgt_principal
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                registry=host.get("accounting_policy_registry") if host else None
                if registry is None:
                    self._send(503,"Accounting policy registry is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"policy_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Accounting policy approval payload contains missing or unknown fields")
                    result=registry.approve_internal_bookkeeping(owner_session=token,**payload)
                else:
                    expected={"entity_key","version","legal_entity_evidence_ref","jurisdiction_code",
                        "fiscal_year_start","accounting_basis","functional_currency","reporting_currency",
                        "accountant_review_ref","tax_adviser_review_ref"}
                    if set(payload)!=expected: raise ValueError("Accounting policy payload contains missing or unknown fields")
                    result=registry.create_policy(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/business-studio/economy/policies",
                "/api/owner/economy/policies","/api/owner/economy/policies/approve",
                "/api/owner/economy/policies/suspend","/api/owner/economy/reward-simulation/policy",
            "/api/owner/finance/accounting-policies","/api/owner/finance/accounting-policies/approve",
            "/api/owner/finance/chart-templates","/api/owner/finance/chart-templates/approve",
            "/api/owner/finance/accounting-controls/chart-apply","/api/owner/finance/accounting-controls/opening-balances",
            "/api/owner/finance/accounting-controls/opening-balances/approve","/api/owner/finance/accounting-controls/period-locks",
            "/api/owner/finance/treasury-compartments","/api/owner/finance/treasury-compartments/approve",
            "/api/owner/finance/treasury-compartments/suspend",
            "/api/owner/finance/tax-obligations","/api/owner/finance/tax-obligations/approve",
            "/api/owner/finance/period-close","/api/owner/finance/period-close/approve",
            "/api/owner/finance/recovery/backups","/api/owner/finance/recovery/restore-preview",
            "/api/owner/finance/cash-flow/forecast",
            "/api/owner/finance/documents","/api/owner/finance/documents/approve",
            "/api/owner/finance/documents/payment-evidence"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                registry=host.get("agent_economy_policy_registry") if host else None
                if registry is None:
                    self._send(503,"Agent economy policy registry is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"policy_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Policy approval payload contains missing or unknown fields")
                    result=registry.approve_for_simulation(owner_session=token,**payload)
                elif request_path.endswith("/suspend"):
                    expected={"policy_id","evidence_ref","reason"}
                    if set(payload)!=expected: raise ValueError("Policy suspension payload contains missing or unknown fields")
                    result=registry.suspend_policy(owner_session=token,**payload)
                elif request_path.endswith("/policy"):
                    expected={"policy_id","recognition_slots"}
                    if set(payload)!=expected: raise ValueError("Policy simulation payload contains missing or unknown fields")
                    simulator=host.get("agent_reward_simulator")
                    if simulator is None: raise ValueError("Reward simulator is not attached")
                    result=simulator.simulate_with_policy(owner_session=token,**payload)
                else:
                    expected={"policy_name","version","max_agent_share_percent","min_assessments",
                        "minimum_sample_size","policy_evidence_ref","supersedes_policy_id"}
                    if set(payload)!=expected: raise ValueError("Policy payload contains missing or unknown fields")
                    result=registry.create_policy(owner_session=token,**payload)
                self._json(result); return
            if request_path=="/api/owner/economy/reward-simulation":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                simulator=host.get("agent_reward_simulator") if host else None
                if simulator is None:
                    self._send(503,"Non-financial reward simulator is not attached","text/plain; charset=utf-8"); return
                expected={"recognition_slots","max_agent_share_percent"}
                if set(payload)!=expected:
                    raise ValueError("Reward simulation payload contains missing or unknown fields")
                result=simulator.simulate(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/business-studio/assurance/submissions",
                "/api/owner/business-studio/assurance/disputes",
                "/api/owner/business-studio/assurance/disputes/resolve"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("marketplace_deliverable_assurance") if host else None
                if service is None:
                    self._send(503,"Marketplace Deliverable Assurance is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/resolve"):
                    expected={"dispute_id","resolution","evidence_ref","rationale"}
                    if set(payload)!=expected: raise ValueError("Dispute resolution payload contains missing or unknown fields")
                    result=service.resolve_dispute(owner_session=token,**payload)
                elif request_path.endswith("/disputes"):
                    expected={"submission_id","category","reason","evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Dispute payload contains missing or unknown fields")
                    result=service.open_dispute(owner_session=token,**payload)
                else:
                    expected={"job_id","submission_ref","artifact_sha256","evidence_refs"}
                    if set(payload)!=expected: raise ValueError("Submission evidence payload contains missing or unknown fields")
                    result=service.record_submission(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/business-studio/jobs",
                "/api/owner/business-studio/jobs/approve","/api/owner/business-studio/jobs/cancel"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("marketplace_job_contracts") if host else None
                if service is None:
                    self._send(503,"Marketplace Job Contracts service is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"job_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Job approval payload contains missing or unknown fields")
                    result=service.approve_draft(owner_session=token,**payload)
                elif request_path.endswith("/cancel"):
                    expected={"job_id","evidence_ref","reason"}
                    if set(payload)!=expected: raise ValueError("Job cancellation payload contains missing or unknown fields")
                    result=service.cancel_draft(owner_session=token,**payload)
                else:
                    expected={"provider_id","capability_id","title","task_scope","deliverable_types",
                        "acceptance_criteria","deadline","budget_minor","currency","confidentiality_ref",
                        "ip_license_ref","cancellation_ref"}
                    if set(payload)!=expected: raise ValueError("Job contract payload contains missing or unknown fields")
                    result=service.create_draft(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/business-studio/providers",
                "/api/owner/business-studio/providers/capabilities",
                "/api/owner/business-studio/providers/capabilities/approve",
                "/api/owner/business-studio/providers/revoke"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("external_provider_registry") if host else None
                if service is None:
                    self._send(503,"External Provider Registry is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/capabilities/approve"):
                    expected={"capability_id","approval_evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Capability approval payload contains missing or unknown fields")
                    result=service.approve_capability(owner_session=token,**payload)
                elif request_path.endswith("/revoke"):
                    expected={"provider_id","evidence_ref","reason"}
                    if set(payload)!=expected: raise ValueError("Provider revocation payload contains missing or unknown fields")
                    result=service.revoke_provider(owner_session=token,**payload)
                elif request_path.endswith("/capabilities"):
                    expected={"provider_id","capability_name","version","scope","evidence_refs","expires_at"}
                    if set(payload)!=expected: raise ValueError("Capability payload contains missing or unknown fields")
                    result=service.record_capability(owner_session=token,**payload)
                else:
                    expected={"display_label","legal_entity_ref","accountable_person_ref","jurisdiction_code",
                        "legal_status_ref","tax_status_ref","terms_acceptance_ref","privacy_review_ref","data_processing_role"}
                    if set(payload)!=expected: raise ValueError("Provider dossier payload contains missing or unknown fields")
                    result=service.register_provider(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/business-studio/support/cases/status",
                "/api/owner/business-studio/support/cases/legal-hold",
                "/api/owner/business-studio/support/cases/redact",
                "/api/owner/business-studio/support/retention/redact",
            "/api/owner/business-studio/providers","/api/owner/business-studio/providers/capabilities",
            "/api/owner/business-studio/providers/capabilities/approve","/api/owner/business-studio/providers/revoke",
            "/api/owner/business-studio/jobs","/api/owner/business-studio/jobs/approve",
            "/api/owner/business-studio/jobs/cancel","/api/owner/business-studio/assurance/submissions",
            "/api/owner/business-studio/assurance/disputes","/api/owner/business-studio/assurance/disputes/resolve",
            "/api/owner/economy/reward-simulation","/api/owner/economy/policies",
            "/api/owner/economy/policies/approve","/api/owner/economy/policies/suspend",
            "/api/owner/economy/reward-simulation/policy"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("customer_success") if host else None
                if service is None:
                    self._send(503,"Customer Success service is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/status"):
                    expected={"case_id","status","evidence_ref","decision_note"}
                    if set(payload)!=expected: raise ValueError("Support status payload contains missing or unknown fields")
                    result=service.update_case(owner_session=token,**payload)
                elif request_path.endswith("/legal-hold"):
                    expected={"case_id","enabled","evidence_ref"}
                    if set(payload)!=expected: raise ValueError("Legal-hold payload contains missing or unknown fields")
                    result=service.set_legal_hold(owner_session=token,**payload)
                elif request_path.endswith("/redact") and request_path.endswith("/cases/redact"):
                    expected={"case_id","evidence_ref","reason"}
                    if set(payload)!=expected: raise ValueError("Case-redaction payload contains missing or unknown fields")
                    result=service.redact_case(owner_session=token,**payload)
                else:
                    expected={"evidence_ref","limit"}
                    if set(payload)!=expected: raise ValueError("Retention-redaction payload contains missing or unknown fields")
                    result=service.redact_expired(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/business-studio/quotes",
                "/api/owner/business-studio/quotes/approve","/api/owner/business-studio/orders"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("commercial_orders") if host else None
                if service is None:
                    self._send(503,"Commercial Order Service is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"quote_id","approval_evidence_ref"}
                    if set(payload)!=expected:
                        raise ValueError("Quote approval payload contains missing or unknown fields")
                    result=service.approve_quote_not_sent(owner_token=token,quote_id=payload["quote_id"],
                        approval_evidence_ref=payload["approval_evidence_ref"])
                elif request_path.endswith("/quotes"):
                    expected={"offer_id","buyer_ref_hash","source_evidence_ref","source_sha256","expires_at"}
                    if set(payload)!=expected:
                        raise ValueError("Quote payload contains missing or unknown fields")
                    result=service.create_quote(owner_token=token,**payload)
                else:
                    expected={"offer_id","provider","provider_order_ref","buyer_ref_hash","quote_id"}
                    if set(payload)!=expected:
                        raise ValueError("Order payload contains missing or unknown fields")
                    result=service.create_order(owner_token=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/business-studio/channels",
                "/api/owner/business-studio/channels/approve","/api/owner/business-studio/listings/prepare"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("channel_governance") if host else None
                if service is None:
                    self._send(503,"Channel Governance service is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"channel_id","owner_decision_ref"}
                    if set(payload)!=expected:
                        raise ValueError("Channel approval payload contains missing or unknown fields")
                    result=service.approve_configuration(owner_session=token,
                        channel_id=payload["channel_id"],owner_decision_ref=payload["owner_decision_ref"])
                elif request_path.endswith("/prepare"):
                    expected={"channel_id","offer_id"}
                    if set(payload)!=expected:
                        raise ValueError("Listing preparation payload contains missing or unknown fields")
                    result=service.prepare_listing(owner_session=token,
                        channel_id=payload["channel_id"],offer_id=payload["offer_id"])
                else:
                    expected={"channel_type","provider_name","legal_entity_ref","jurisdiction",
                        "currency","evidence_refs"}
                    if set(payload)!=expected:
                        raise ValueError("Channel payload contains missing or unknown fields")
                    result=service.register_channel(owner_session=token,**payload)
                self._json(result); return
            if request_path in {"/api/owner/business-studio/offers","/api/owner/business-studio/offers/approve"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("commercial_catalog") if host else None
                if service is None:
                    self._send(503,"Commercial catalogue is not attached","text/plain; charset=utf-8"); return
                if request_path.endswith("/approve"):
                    expected={"offer_id","approval_evidence_ref"}
                    if set(payload)!=expected:
                        raise ValueError("Offer-approval payload contains missing or unknown fields")
                    result=service.approve_for_channel_configuration(owner_session=token,
                        offer_id=payload["offer_id"],approval_evidence_ref=payload["approval_evidence_ref"])
                else:
                    expected={"version_id","product_type","title","description","currency","amount_minor",
                        "billing_interval","fulfillment_type","fulfillment_ref","terms_ref","support_policy_ref",
                        "pricing_model","pricing_details","territory_codes","entitlement_ref","previous_offer_id"}
                    if set(payload)!=expected:
                        raise ValueError("Offer payload contains missing or unknown fields")
                    result=service.create_offer(owner_session=token,**payload)
                self._json(result); return
            if request_path=="/api/owner/business-studio/ventures":
                host=getattr(self.server,"runtime_host",None)
                service=host.get("venture_studio") if host else None
                if service is None:
                    self._send(503,"Authenticated Venture Studio service is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                action=payload.get("action")
                venture_payload={key:value for key,value in payload.items() if key!="action"}
                result=service.execute(owner_token=token,action=action,payload=venture_payload)
                self._json(result); return
            if request_path in {"/api/owner/business-studio/development-plans",
                "/api/owner/business-studio/product-versions"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                if request_path.endswith("/development-plans"):
                    service=host.get("asset_development") if host else None
                    expected={"asset_id","objective","scope","acceptance_criteria","evidence_refs"}
                    if service is None:
                        self._send(503,"Asset Development Engine is not attached","text/plain; charset=utf-8"); return
                    if set(payload)!=expected:
                        raise ValueError("Development-plan payload contains missing or unknown fields")
                    result=service.create_plan(owner_session=token,asset_id=payload["asset_id"],
                        objective=payload["objective"],scope=payload["scope"],
                        acceptance_criteria=payload["acceptance_criteria"],evidence_refs=payload["evidence_refs"])
                else:
                    service=host.get("product_lifecycle") if host else None
                    expected={"asset_id","product_version","development_plan_id","artifact_ref",
                        "artifact_sha256","changelog","dependency_refs","license_status",
                        "license_evidence_refs","provenance_refs","rollback_ref"}
                    if service is None:
                        self._send(503,"Product Lifecycle is not attached","text/plain; charset=utf-8"); return
                    if set(payload)!=expected:
                        raise ValueError("Product-version payload contains missing or unknown fields")
                    result=service.record_version(owner_session=token,asset_id=payload["asset_id"],
                        product_version=payload["product_version"],development_plan_id=payload["development_plan_id"],
                        artifact_ref=payload["artifact_ref"],artifact_sha256=payload["artifact_sha256"],
                        changelog=payload["changelog"],dependency_refs=payload["dependency_refs"],
                        license_status=payload["license_status"],license_evidence_refs=payload["license_evidence_refs"],
                        provenance_refs=payload["provenance_refs"],rollback_ref=payload["rollback_ref"])
                self._json(result); return
            if request_path=="/api/owner/business-studio/reviews/open":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("asset_review") if host else None
                if service is None:
                    self._send(503,"AssetReviewService is not attached","text/plain; charset=utf-8"); return
                if set(payload)!={"version_id","opening_evidence_refs"}:
                    raise ValueError("Review-opening payload contains missing or unknown fields")
                result=service.open_case(owner_session=token,version_id=payload["version_id"],
                    opening_evidence_refs=payload["opening_evidence_refs"])
                self._json(result); return
            if request_path=="/api/owner/business-studio/releases/approve":
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                service=host.get("release_readiness") if host else None
                if service is None:
                    self._send(503,"ReleaseReadinessService is not attached","text/plain; charset=utf-8"); return
                if set(payload)!={"version_id","review_case_id","governance_docket_id","rights_evidence_refs","release_manifest"}:
                    raise ValueError("Release-approval payload contains missing or unknown fields")
                result=service.approve(owner_session=token,version_id=payload["version_id"],
                    review_case_id=payload["review_case_id"],rights_evidence_refs=payload["rights_evidence_refs"],
                    release_manifest=payload["release_manifest"],
                    governance_docket_id=payload["governance_docket_id"])
                self._json(result); return
            if request_path in {"/api/owner/governance/seats/appoint",
                                 "/api/owner/governance/seats/revoke",
                                 "/api/owner/governance/resolutions/ratify"}:
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER" or principal.get("actor_id")!="FGT":
                    self._send(403,"Constitutional FGT Owner principal required","text/plain; charset=utf-8"); return
                host=getattr(self.server,"runtime_host",None)
                governance=host.get("institutional_governance") if host else None
                if governance is None:
                    self._send(503,"Institutional governance engine is not attached","text/plain; charset=utf-8"); return
                try:
                    if request_path=="/api/owner/governance/seats/appoint":
                        required={"seat_id","body_id","agent_id","seat_type","voting","appointment_ref"}
                        allowed=required|{"scope","starts_at","ends_at"}
                        if not required.issubset(payload) or not set(payload).issubset(allowed):
                            raise ValueError("Seat appointment contains missing or unknown fields")
                        governance.appoint_seat(owner_token=token,seat_id=payload["seat_id"],
                            body_id=payload["body_id"],agent_id=payload["agent_id"],
                            seat_type=payload["seat_type"],voting=payload["voting"],
                            appointment_ref=payload["appointment_ref"],scope=payload.get("scope"),
                            starts_at=payload.get("starts_at"),ends_at=payload.get("ends_at"))
                        self._json({"status":"SEAT_APPOINTED","seat_id":payload["seat_id"]}); return
                    if request_path=="/api/owner/governance/seats/revoke":
                        if set(payload)!={"seat_id","reason_ref"}:
                            raise ValueError("Seat revocation requires exactly seat_id and reason_ref")
                        governance.revoke_seat(owner_token=token,seat_id=payload["seat_id"],
                            reason_ref=payload["reason_ref"])
                        self._json({"status":"SEAT_REVOKED","seat_id":payload["seat_id"]}); return
                    if set(payload)!={"docket_id","decision","rationale_ref"}:
                        raise ValueError("Resolution ratification requires exactly docket_id, decision and rationale_ref")
                    governance.ratify_resolution(owner_token=token,docket_id=payload["docket_id"],
                        decision=payload["decision"],rationale_ref=payload["rationale_ref"])
                    self._json({"status":"OWNER_DECISION_RECORDED","docket_id":payload["docket_id"],
                        "decision":payload["decision"]}); return
                except PermissionError:
                    self._send(403,"Governance Owner action denied","text/plain; charset=utf-8"); return
                except KeyError:
                    self._send(404,"Governance record not found","text/plain; charset=utf-8"); return
                except RuntimeError as exc:
                    self._send(409,str(exc),"text/plain; charset=utf-8"); return
                except (ValueError,TypeError) as exc:
                    self._send(400,str(exc),"text/plain; charset=utf-8"); return
            if request_path=="/api/owner/governance/decisions/context":
                host=getattr(self.server,"runtime_host",None)
                governance=host.get("institutional_governance") if host else None
                if governance is None:
                    self._send(503,"Institutional governance engine is not attached","text/plain; charset=utf-8"); return
                result=governance.append_decision_context(owner_token=token,docket_id=payload.get("docket_id"),
                    context_refs=payload.get("context_refs"),alternatives=payload.get("alternatives"),
                    assumptions=payload.get("assumptions"),dissent_refs=payload.get("dissent_refs"),
                    risks=payload.get("risks"),recommendation_ref=payload.get("recommendation_ref"),
                    implementation_refs=payload.get("implementation_refs"))
                self._json(result); return
            if request_path=="/api/owner/governance/decisions/outcome":
                host=getattr(self.server,"runtime_host",None)
                governance=host.get("institutional_governance") if host else None
                if governance is None:
                    self._send(503,"Institutional governance engine is not attached","text/plain; charset=utf-8"); return
                result=governance.append_decision_outcome(owner_token=token,docket_id=payload.get("docket_id"),
                    outcome=payload.get("outcome"),outcome_refs=payload.get("outcome_refs"),
                    implementation_refs=payload.get("implementation_refs"))
                self._json(result); return
            if request_path=="/api/owner/executive/briefing/generate":
                host=getattr(self.server,"runtime_host",None)
                service=host.get("executive_briefing") if host else None
                if service is None:
                    self._send(503,"Executive briefing service is not attached","text/plain; charset=utf-8"); return
                self._json(service.generate(owner_token=token,briefing_date=payload.get("briefing_date")))
                return
            if request_path.startswith("/api/owner/executive/alerts/"):
                host=getattr(self.server,"runtime_host",None)
                queue=host.get("executive_alerts") if host else None
                if queue is None:
                    self._send(503,"Executive alert queue is not attached","text/plain; charset=utf-8"); return
                if request_path=="/api/owner/executive/alerts/acknowledge":
                    result=queue.acknowledge(owner_token=token,alert_id=payload.get("alert_id"))
                elif request_path=="/api/owner/executive/alerts/assign":
                    result=queue.assign(owner_token=token,alert_id=payload.get("alert_id"),assigned_to=payload.get("assigned_to"))
                elif request_path=="/api/owner/executive/alerts/resolve":
                    result=queue.resolve(owner_token=token,alert_id=payload.get("alert_id"),resolution_ref=payload.get("resolution_ref"))
                elif request_path=="/api/owner/executive/alerts/lifecycle":
                    result=queue.evaluate_lifecycle(owner_token=token)
                else:
                    self._send(404,"Unknown executive alert operation","text/plain; charset=utf-8"); return
                self._json(result); return
            if request_path=="/api/owner/coordination/acknowledge":
                message_id=payload.get("message_id")
                if not isinstance(message_id,str) or not message_id.strip():
                    raise ValueError("message_id is required")
                self._json(self.server.coordination.acknowledge(token=token,message_id=message_id))
                return
            if request_path=="/api/owner/coordination/process":
                bridge=getattr(self.server,"owner_coordination_bridge",None)
                if bridge is None:
                    self._send(503,"Runtime host is not explicitly attached","text/plain; charset=utf-8"); return
                message_id=payload.get("message_id")
                if not isinstance(message_id,str) or not message_id.strip():
                    raise ValueError("message_id is required")
                self._json(bridge.process_one(owner_token=token,message_id=message_id))
                return
            if request_path in {"/api/owner/runtime/start","/api/owner/runtime/stop"}:
                host=getattr(self.server,"runtime_host",None)
                lifecycle=host.get("lifecycle") if isinstance(host,dict) else None
                if lifecycle is None:
                    self._send(503,"Runtime host lifecycle is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                expected_owner=host.get("owner_id") or configured_owner_id()
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=expected_owner:
                    self._send(403,"Configured Owner principal required","text/plain; charset=utf-8"); return
                if request_path=="/api/owner/runtime/start":
                    if payload:
                        raise ValueError("Runtime start accepts an empty JSON object")
                    result=_project_runtime_lifecycle_status(lifecycle.start())
                    self._json({"operation":"START","status":result,"workers_started":False,
                        "operations_started":False,"providers_called":False}); return
                allowed={"timeout_seconds"}
                if not set(payload).issubset(allowed):
                    raise ValueError("Runtime stop accepts only timeout_seconds")
                timeout_seconds=payload.get("timeout_seconds",30)
                result=_project_runtime_lifecycle_status(lifecycle.shutdown(timeout_seconds=timeout_seconds))
                if result.get("state")!="STOPPED":
                    self._send(503,json.dumps({"operation":"STOP","status":result,
                        "shutdown_complete":False}),"application/json; charset=utf-8"); return
                self._json({"operation":"STOP","status":result,"shutdown_complete":True}); return
            if request_path in {"/api/owner/runtime/workers/start","/api/owner/runtime/workers/stop",
                    "/api/owner/runtime/operations/start","/api/owner/runtime/operations/stop",
                    "/api/owner/runtime/mailbox/start","/api/owner/runtime/mailbox/stop"}:
                host=getattr(self.server,"runtime_host",None)
                if not isinstance(host,dict):
                    self._send(503,"Runtime host is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                expected_owner=host.get("owner_id") or configured_owner_id()
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=expected_owner:
                    self._send(403,"Configured Owner principal required","text/plain; charset=utf-8"); return
                lifecycle=host.get("lifecycle")
                if lifecycle is None or lifecycle.status().get("state")!="READY":
                    self._send(503,"Runtime lifecycle must be READY","text/plain; charset=utf-8"); return
                if request_path=="/api/owner/runtime/workers/start":
                    if set(payload)-{"max_tasks_per_agent"}:
                        raise ValueError("Worker start accepts only max_tasks_per_agent")
                    worker=host.get("worker_supervisor")
                    if worker is None or not host.get("worker_execution_ready",False):
                        self._send(503,"Worker execution prerequisites are not ready","text/plain; charset=utf-8"); return
                    limit=payload.get("max_tasks_per_agent",1)
                    if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=3:
                        raise ValueError("max_tasks_per_agent must be between 1 and 3")
                    worker_result=_project_runtime_worker_status(worker.start(max_tasks_per_agent=limit))
                    self._json({"operation":"WORKERS_START","status":worker_result,
                        "max_tasks_per_agent":limit,"provider_calls_possible":True,
                        "note":"Only eligible zero-cost models and configured resource budgets can be selected by AgentRuntime."}); return
                if request_path=="/api/owner/runtime/workers/stop":
                    if set(payload)-{"timeout_seconds"}:
                        raise ValueError("Worker stop accepts only timeout_seconds")
                    timeout=payload.get("timeout_seconds",30)
                    if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not 0<=timeout<=300:
                        raise ValueError("timeout_seconds must be between 0 and 300")
                    worker=host.get("worker_supervisor")
                    if worker is None:
                        self._send(503,"Worker supervisor is not attached","text/plain; charset=utf-8"); return
                    worker.stop()
                    stopped=worker.wait_stopped(timeout_seconds=timeout)
                    status=_project_runtime_worker_status(worker.status())
                    if not stopped:
                        self._send(503,json.dumps({"operation":"WORKERS_STOP","status":status,
                            "shutdown_complete":False}),"application/json; charset=utf-8"); return
                    self._json({"operation":"WORKERS_STOP","status":status,"shutdown_complete":True}); return
                mailbox_processing=host.get("mailbox_processing")
                if request_path=="/api/owner/runtime/mailbox/start":
                    if payload:
                        raise ValueError("Mailbox start accepts an empty JSON object")
                    if mailbox_processing is None:
                        self._send(503,"Mailbox processing prerequisites are not ready","text/plain; charset=utf-8"); return
                    if mailbox_processing not in getattr(lifecycle,"managed_services",[]):
                        lifecycle.attach_managed_service(mailbox_processing)
                    mailbox_result=_project_runtime_mailbox_status(mailbox_processing.start())
                    self._json({"operation":"MAILBOX_PROCESSING_START",
                        "status":mailbox_result,
                        "max_messages_per_cycle":mailbox_processing.max_messages_per_cycle,
                        "note":"Starts bounded internal agent message processing. Model calls may occur under the configured AgentRuntime policy."}); return
                if request_path=="/api/owner/runtime/mailbox/stop":
                    if set(payload)-{"timeout_seconds"}:
                        raise ValueError("Mailbox stop accepts only timeout_seconds")
                    timeout=payload.get("timeout_seconds",30)
                    if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not 0<=timeout<=300:
                        raise ValueError("timeout_seconds must be between 0 and 300")
                    if mailbox_processing is None:
                        self._send(503,"Mailbox processing supervisor is not attached","text/plain; charset=utf-8"); return
                    mailbox_processing.stop()
                    stopped=mailbox_processing.wait_stopped(timeout_seconds=timeout)
                    status=_project_runtime_mailbox_status(mailbox_processing.status())
                    if not stopped:
                        self._send(503,json.dumps({"operation":"MAILBOX_PROCESSING_STOP",
                            "status":status,"shutdown_complete":False}),"application/json; charset=utf-8"); return
                    self._json({"operation":"MAILBOX_PROCESSING_STOP","status":status,
                        "shutdown_complete":True}); return
                operations=host.get("operations")
                if operations is None:
                    self._send(503,"Runtime operations supervisor is not attached","text/plain; charset=utf-8"); return
                if request_path=="/api/owner/runtime/operations/start":
                    if payload:
                        raise ValueError("Operations start accepts an empty JSON object")
                    if operations not in getattr(lifecycle,"managed_services",[]):
                        lifecycle.attach_managed_service(operations)
                    operations_result=_project_runtime_operations_status(operations.start())
                    self._json({"operation":"OPERATIONS_START","status":operations_result,
                        "automatic_provider_calls":False,"note":"Starts watchdog, schedule polling and bounded retention maintenance."}); return
                if set(payload)-{"timeout_seconds"}:
                    raise ValueError("Operations stop accepts only timeout_seconds")
                timeout=payload.get("timeout_seconds",30)
                if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not 0<=timeout<=300:
                    raise ValueError("timeout_seconds must be between 0 and 300")
                operations.stop()
                stopped=operations.wait_stopped(timeout_seconds=timeout)
                status=_project_runtime_operations_status(operations.status())
                if not stopped:
                    self._send(503,json.dumps({"operation":"OPERATIONS_STOP","status":status,
                        "shutdown_complete":False}),"application/json; charset=utf-8"); return
                self._json({"operation":"OPERATIONS_STOP","status":status,"shutdown_complete":True}); return
            if request_path=="/api/owner/runtime/supervise":
                host=getattr(self.server,"runtime_host",None)
                lifecycle=host.get("lifecycle") if isinstance(host,dict) else None
                lifecycle_status=lifecycle.status() if lifecycle is not None else {}
                if lifecycle_status.get("state")!="READY":
                    self._send(503,"Runtime host lifecycle must be READY before task execution","text/plain; charset=utf-8"); return
                supervisor=host.get("supervisor") if host else None
                if supervisor is None:
                    self._send(503,"Prepared runtime supervisor is not attached","text/plain; charset=utf-8"); return
                request_id=payload.get("request_id")
                max_agents=payload.get("max_agents",4)
                principal=self.server.verify_principal(token)
                result=supervisor.run_once(owner_principal=principal,
                    request_id=request_id,max_agents=max_agents)
                self._json(result)
                return
            if request_path=="/api/owner/runtime/reconcile-key-rotation":
                host=getattr(self.server,"runtime_host",None)
                coordinator=host.get("key_rotation") if isinstance(host,dict) else None
                if coordinator is None:
                    self._send(503,"Runtime key rotation coordinator is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=coordinator.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                required={"operation_id","phase","observed_outcome","evidence_refs"}
                if not required.issubset(payload):
                    raise ValueError("Key rotation reconciliation requires operation_id, phase, observed_outcome and evidence_refs")
                phase=payload.get("phase")
                if phase=="stage":
                    if set(payload)-required-{"secret_version"}:
                        raise ValueError("Unexpected key staging reconciliation fields")
                    result=coordinator.reconcile_interrupted_stage(owner_session=token,
                        operation_id=payload["operation_id"],observed_outcome=payload["observed_outcome"],
                        evidence_refs=payload["evidence_refs"],secret_version=payload.get("secret_version"))
                elif phase=="activation":
                    if set(payload)!=required:
                        raise ValueError("Unexpected key activation reconciliation fields")
                    result=coordinator.reconcile_interrupted_activation(owner_session=token,
                        operation_id=payload["operation_id"],observed_outcome=payload["observed_outcome"],
                        evidence_refs=payload["evidence_refs"])
                elif phase=="restart":
                    if set(payload)!=required:
                        raise ValueError("Unexpected key restart reconciliation fields")
                    result=coordinator.reconcile_interrupted_restart(owner_session=token,
                        operation_id=payload["operation_id"],observed_outcome=payload["observed_outcome"],
                        evidence_refs=payload["evidence_refs"])
                else:
                    raise ValueError("phase must be stage, activation or restart")
                self._json(result)
                return
            if request_path=="/api/owner/runtime/retry-key-restart":
                host=getattr(self.server,"runtime_host",None)
                coordinator=host.get("key_rotation") if host else None
                if coordinator is None:
                    self._send(503,"Runtime key rotation coordinator is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=coordinator.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                if set(payload)-{"operation_id","timeout_seconds"} or not payload.get("operation_id"):
                    raise ValueError("Restart retry requires operation_id and optional timeout_seconds")
                result=coordinator.retry_pending_restart(owner_session=token,
                    operation_id=payload.get("operation_id"),
                    timeout_seconds=payload.get("timeout_seconds",120))
                self._json(result)
                return
            if request_path=="/api/owner/runtime/rotate-key":
                host=getattr(self.server,"runtime_host",None)
                coordinator=host.get("key_rotation") if host else None
                if coordinator is None:
                    self._send(503,"Runtime key rotation coordinator is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=coordinator.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                if set(payload)-{"operation_id","timeout_seconds"} or not payload.get("operation_id"):
                    raise ValueError("Key rotation requires operation_id and optional timeout_seconds")
                result=coordinator.rotate(owner_session=token,
                    operation_id=payload.get("operation_id"),
                    timeout_seconds=payload.get("timeout_seconds",120))
                self._json(result)
                return
            if request_path=="/api/owner/runtime/actions/reconcile":
                host=getattr(self.server,"runtime_host",None)
                reconciler=host.get("action_reconciler") if host else None
                if reconciler is None:
                    self._send(503,"Prepared action reconciler is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                expected={"agent_id","idempotency_key","decision","evidence_ref"}
                if set(payload)!=expected:
                    raise ValueError("Action reconciliation requires exactly agent_id, idempotency_key, decision and evidence_ref")
                try:
                    result=reconciler.resolve_authenticated(owner_sessions=self._owner_sessions_for(reconciler.owner_id),
                        owner_session=token,agent_id=payload["agent_id"],
                        idempotency_key=payload["idempotency_key"],decision=payload["decision"],
                        evidence_ref=payload["evidence_ref"])
                except OwnerAuthenticationError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                except KeyError:
                    self._send(404,"Unknown action idempotency key","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/runtime/reconcile":
                host=getattr(self.server,"runtime_host",None)
                supervisor=host.get("supervisor") if host else None
                if supervisor is None:
                    self._send(503,"Prepared runtime supervisor is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=supervisor.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                expected={"request_id","decision","evidence_refs","uncertain_side_effects_disposition"}
                if set(payload)!=expected:
                    raise ValueError("Supervisor reconciliation requires exactly request_id, decision, evidence_refs and uncertain_side_effects_disposition")
                try:
                    result=supervisor.resolve_interrupted_authenticated(
                        owner_sessions=self._owner_sessions_for(supervisor.owner_id),owner_session=token,
                        request_id=payload["request_id"],decision=payload["decision"],
                        evidence_refs=payload["evidence_refs"],
                        uncertain_side_effects_disposition=payload["uncertain_side_effects_disposition"])
                except OwnerAuthenticationError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path.startswith("/api/owner/academy/"):
                host=getattr(self.server,"runtime_host",None);service=host.get("academy") if host else None
                if service is None:
                    self._send(503,"Academy service is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                if request_path=="/api/owner/academy/artifact-review-grants":
                    if set(payload)!={"artifact_ref","learner_id","assessor_id","department","review_case_id","reason_ref"}:
                        raise ValueError("Artifact review grant payload has missing or unknown fields")
                    result=service.grant_assessor_artifact_access(owner_token=token,
                        artifact_ref=payload.get("artifact_ref"),learner_id=payload.get("learner_id"),
                        assessor_id=payload.get("assessor_id"),department=payload.get("department"),
                        review_case_id=payload.get("review_case_id"),reason_ref=payload.get("reason_ref"))
                elif request_path=="/api/owner/academy/artifact-review-grants/revoke":
                    if set(payload)!={"grant_id","reason_ref"}:
                        raise ValueError("Artifact review revocation payload has missing or unknown fields")
                    result=service.revoke_assessor_artifact_access(owner_token=token,
                        grant_id=payload.get("grant_id"),reason_ref=payload.get("reason_ref"))
                elif request_path=="/api/owner/academy/curricula/publish":
                    result=service.publish_curriculum(owner_token=token,course=payload.get("course"))
                elif request_path=="/api/owner/academy/certificates/issue":
                    result=service.issue_certificate(owner_token=token,
                        certificate_record_id=payload.get("certificate_record_id"),
                        assessment_id=payload.get("assessment_id"),approval_ref=payload.get("approval_ref"))
                elif request_path=="/api/owner/academy/certificates/revoke":
                    result=service.revoke_certificate(owner_token=token,
                        certificate_record_id=payload.get("certificate_record_id"),reason_ref=payload.get("reason_ref"))
                elif request_path=="/api/owner/academy/mentorship/assign":
                    result=service.assign_mentor(owner_token=token,assignment_id=payload.get("assignment_id"),
                        learner_id=payload.get("learner_id"),mentor_id=payload.get("mentor_id"),
                        skill_id=payload.get("skill_id"),department=payload.get("department"),
                        compartment=payload.get("compartment","PUBLIC"),goal=payload.get("goal"))
                elif request_path=="/api/owner/academy/promotion/review":
                    result=service.review_promotion(owner_token=token,proposal_id=payload.get("proposal_id"),
                        decision=payload.get("decision"),reason_ref=payload.get("reason_ref"))
                elif request_path=="/api/owner/academy/succession/roles/create":
                    result=service.create_succession_role(owner_token=token,role_id=payload.get("role_id"),
                        title=payload.get("title"),department=payload.get("department"),
                        incumbent_agent_id=payload.get("incumbent_agent_id"),criticality=payload.get("criticality"))
                elif request_path=="/api/owner/academy/succession/candidates/add":
                    result=service.add_succession_candidate(owner_token=token,role_id=payload.get("role_id"),
                        candidate_agent_id=payload.get("candidate_agent_id"))
                else:
                    result=service.appoint_successor(owner_token=token,role_id=payload.get("role_id"),
                        candidate_agent_id=payload.get("candidate_agent_id"),approval_ref=payload.get("approval_ref"))
                self._json(result); return
            if request_path=="/api/owner/evolution/evaluate":
                host=getattr(self.server,"runtime_host",None)
                service=host.get("evolution_evaluator") if host else None
                if service is None:
                    self._send(503,"Evolution evaluator is not attached","text/plain; charset=utf-8"); return
                if not service.status().get("execution_enabled"):
                    self._send(503,"No verified OS/WASM sandbox adapter is configured; candidate execution is disabled","text/plain; charset=utf-8"); return
                result=service.evaluate(owner_token=token,evaluation_id=payload.get("evaluation_id"),
                    candidate_id=payload.get("candidate_id"),suite_id=payload.get("suite_id","skill-procedure-v1"))
                self._json(result); return
            if request_path=="/api/owner/memory/index":
                host=getattr(self.server,"runtime_host",None)
                service=host.get("agent_memory") if host else None
                if service is None:
                    self._send(503,"Agent memory service is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                result=service.index_context(owner_token=token,
                    memory_id=payload.get("memory_id"),memory_type=payload.get("memory_type"),
                    author_agent_id=payload.get("author_agent_id"),department=payload.get("department"),
                    compartment=payload.get("compartment"),context_ref=payload.get("context_ref"),
                    confidence=payload.get("confidence"),supersedes_memory_id=payload.get("supersedes_memory_id"),
                    claim_kind=payload.get("claim_kind"),contradiction_group=payload.get("contradiction_group"))
                self._json(result); return
            if request_path=="/api/owner/memory/revoke":
                host=getattr(self.server,"runtime_host",None)
                service=host.get("agent_memory") if host else None
                if service is None:
                    self._send(503,"Agent memory service is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                result=service.revoke(owner_token=token,memory_id=payload.get("memory_id"),
                    reason_code=payload.get("reason_code"))
                self._json(result); return
            if request_path=="/api/owner/memory/review":
                host=getattr(self.server,"runtime_host",None)
                service=host.get("agent_memory") if host else None
                if service is None:
                    self._send(503,"Agent memory service is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                result=service.review(owner_token=token,memory_id=payload.get("memory_id"),
                    decision=payload.get("decision"),reason_ref=payload.get("reason_ref"))
                self._json(result); return
            if request_path=="/api/owner/context/publish":
                host=getattr(self.server,"runtime_host",None)
                registry=host.get("context_registry") if host else None
                if registry is None:
                    self._send(503,"Prepared context registry is not attached","text/plain; charset=utf-8"); return
                context_owner_sessions=getattr(self.server,"owner_sessions",None)
                if getattr(context_owner_sessions,"owner_id",None)!=registry.owner_id:
                    context_owner_sessions=getattr(self.server,"memory_owner_sessions",None)
                if getattr(context_owner_sessions,"owner_id",None)!=registry.owner_id:
                    self._send(503,"Matching OwnerSessionAuthority is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=registry.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                required={"context_ref","department","compartment","data_class","allowed_agents",
                    "source_ref","source_hash","provenance","content"}
                allowed=required|{"retention_days"}
                if not required.issubset(payload) or not set(payload).issubset(allowed):
                    raise ValueError("Context publication contains missing or unknown fields")
                try:
                    result=registry.publish_authenticated(owner_sessions=context_owner_sessions,
                        owner_session=token,context_ref=payload["context_ref"],
                        department=payload["department"],compartment=payload["compartment"],
                        data_class=payload["data_class"],allowed_agents=payload["allowed_agents"],
                        source_ref=payload["source_ref"],source_hash=payload["source_hash"],
                        provenance=payload["provenance"],content=payload["content"],
                        retention_days=payload.get("retention_days",365))
                except ContextAccessDenied:
                    self._send(401,"Invalid or revoked Owner session","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/context/disable":
                host=getattr(self.server,"runtime_host",None)
                registry=host.get("context_registry") if host else None
                if registry is None:
                    self._send(503,"Prepared context registry is not attached","text/plain; charset=utf-8"); return
                context_owner_sessions=getattr(self.server,"owner_sessions",None)
                if getattr(context_owner_sessions,"owner_id",None)!=registry.owner_id:
                    context_owner_sessions=getattr(self.server,"memory_owner_sessions",None)
                if getattr(context_owner_sessions,"owner_id",None)!=registry.owner_id:
                    self._send(503,"Matching OwnerSessionAuthority is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=registry.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                if set(payload)!={"context_ref","reason_code"}:
                    raise ValueError("Context disable requires exactly context_ref and reason_code")
                try:
                    registry.disable_authenticated(owner_sessions=context_owner_sessions,
                        owner_session=token,context_ref=payload["context_ref"],
                        reason_code=payload["reason_code"])
                except ContextAccessDenied:
                    self._send(401,"Invalid or revoked Owner session","text/plain; charset=utf-8"); return
                self._json({"disabled":True})
                return
            if request_path.startswith("/api/owner/context/") and request_path not in {
                    "/api/owner/context/publish","/api/owner/context/disable"}:
                host=getattr(self.server,"runtime_host",None)
                registry=host.get("context_registry") if host else None
                if registry is None:
                    self._send(503,"Prepared context registry is not attached","text/plain; charset=utf-8"); return
                context_owner_sessions=getattr(self.server,"owner_sessions",None)
                if getattr(context_owner_sessions,"owner_id",None)!=registry.owner_id:
                    context_owner_sessions=getattr(self.server,"memory_owner_sessions",None)
                if getattr(context_owner_sessions,"owner_id",None)!=registry.owner_id:
                    self._send(503,"Matching OwnerSessionAuthority is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=registry.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                try:
                    if request_path=="/api/owner/context/export":
                        if set(payload)!={"context_ref"}: raise ValueError("Context export requires context_ref")
                        result=registry.export_owner_authenticated(owner_sessions=context_owner_sessions,
                            owner_session=token,context_ref=payload["context_ref"])
                    elif request_path=="/api/owner/context/compartment-policy":
                        required={"department","compartment","allowed_agents","allowed_data_classes"}
                        if not required.issubset(payload) or not set(payload).issubset(required|{"enabled"}):
                            raise ValueError("Compartment policy contains missing or unknown fields")
                        result=registry.set_compartment_policy_authenticated(
                            owner_sessions=context_owner_sessions,owner_session=token,
                            department=payload["department"],compartment=payload["compartment"],
                            allowed_agents=payload["allowed_agents"],
                            allowed_data_classes=payload["allowed_data_classes"],
                            enabled=payload.get("enabled",True))
                    elif request_path=="/api/owner/context/legal-hold/place":
                        if set(payload)!={"context_ref","hold_ref","reason_ref"}:
                            raise ValueError("Legal hold placement requires context_ref, hold_ref and reason_ref")
                        result=registry.place_legal_hold_authenticated(
                            owner_sessions=context_owner_sessions,owner_session=token,
                            context_ref=payload["context_ref"],hold_ref=payload["hold_ref"],
                            reason_ref=payload["reason_ref"])
                    elif request_path=="/api/owner/context/legal-hold/release":
                        if set(payload)!={"context_ref","hold_ref","release_ref"}:
                            raise ValueError("Legal hold release requires context_ref, hold_ref and release_ref")
                        result=registry.release_legal_hold_authenticated(
                            owner_sessions=context_owner_sessions,owner_session=token,
                            context_ref=payload["context_ref"],hold_ref=payload["hold_ref"],
                            release_ref=payload["release_ref"])
                    elif request_path=="/api/owner/context/retention/preview":
                        if not set(payload).issubset({"limit"}): raise ValueError("Unexpected retention preview fields")
                        result=registry.retention_preview_authenticated(
                            owner_sessions=context_owner_sessions,owner_session=token,
                            limit=payload.get("limit",500))
                    elif request_path=="/api/owner/context/retention/sweep":
                        if not set(payload).issubset({"limit"}): raise ValueError("Unexpected retention sweep fields")
                        result={"disabled_count":registry.retention_sweep_authenticated(
                            owner_sessions=context_owner_sessions,owner_session=token,
                            limit=payload.get("limit",500))}
                    elif request_path=="/api/owner/context/legacy/inventory":
                        if not set(payload).issubset({"limit"}): raise ValueError("Unexpected legacy inventory fields")
                        result=registry.legacy_expiry_inventory_authenticated(
                            owner_sessions=context_owner_sessions,owner_session=token,
                            limit=payload.get("limit",500))
                    elif request_path=="/api/owner/context/legacy/migrate":
                        if set(payload)!={"retention_days","context_refs"}:
                            raise ValueError("Legacy migration requires retention_days and context_refs")
                        result=registry.migrate_legacy_expiry_authenticated(
                            owner_sessions=context_owner_sessions,owner_session=token,
                            retention_days=payload["retention_days"],context_refs=payload["context_refs"])
                    else:
                        self._send(404,"Unknown context administration route","text/plain; charset=utf-8"); return
                except ContextAccessDenied:
                    self._send(401,"Invalid or revoked Owner session","text/plain; charset=utf-8"); return
                self._json(result); return
            if request_path=="/api/owner/pilot/prepare":
                host=getattr(self.server,"runtime_host",None)
                pilot=host.get("read_only_pilot") if host else None
                if pilot is None:
                    self._send(503,"Read-only pilot harness is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                result=pilot.prepare(owner_token=token,
                    pilot_id=payload.get("pilot_id"),principal_ids=payload.get("principal_ids"),
                    approval_ref=payload.get("approval_ref"),scope=payload.get("scope"))
                self._json(result)
                return
            if request_path=="/api/owner/pilot/accept":
                host=getattr(self.server,"runtime_host",None)
                pilot=host.get("read_only_pilot") if host else None
                if pilot is None:
                    self._send(503,"Read-only pilot harness is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                result=pilot.record_owner_acceptance(owner_token=token,
                    pilot_id=payload.get("pilot_id"),acceptance_ref=payload.get("acceptance_ref"))
                self._json(result)
                return
            if request_path=="/api/owner/models/probe":
                host=getattr(self.server,"runtime_host",None)
                probes=host.get("model_probes") if host else None
                if probes is None:
                    self._send(503,"Read-only model probes are not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                archive=host.get("model_evidence_archive")
                if archive is None:
                    self._send(503,"Model evidence archive is not attached","text/plain; charset=utf-8"); return
                if principal.get("actor_id") != getattr(archive,"owner_id",None):
                    self._send(403,"Canonical model archive Owner principal required","text/plain; charset=utf-8"); return
                if set(payload) != {"probe"}:
                    raise ValueError("Model probe accepts exactly one probe field")
                probe_name=payload.get("probe")
                if not isinstance(probe_name,str) or probe_name not in {"openrouter_public_catalog","ollama_local"}:
                    raise ValueError("Unsupported read-only model probe")
                try:
                    result=probes[probe_name].probe()
                    projected=project_model_probe_result(probe_name,result)
                    archived=archive.record_probe(owner_id=principal.get("actor_id"),
                        probe_name=probe_name,result=result,
                        owner_sessions=self._owner_sessions_for(archive.owner_id),owner_session=token)
                    projected["archive"]=project_model_probe_archive(
                        archived,digest=projected["snapshot_sha256"])
                except PermissionError:
                    self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
                except (KeyError, TypeError, ValueError, RuntimeError, sqlite3.Error):
                    self._send(503,"Model probe is unavailable or invalid","text/plain; charset=utf-8"); return
                self._json(projected)
                return
            if request_path=="/api/owner/models/policy-evidence":
                host=getattr(self.server,"runtime_host",None)
                archive=host.get("model_evidence_archive") if host else None
                if archive is None:
                    self._send(503,"Model evidence archive is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                if principal.get("actor_id") != getattr(archive,"owner_id",None):
                    self._send(403,"Canonical model archive Owner principal required","text/plain; charset=utf-8"); return
                required={"evidence_type","source_ref","observed_at","snapshot_content_b64"}
                if not required.issubset(payload) or not set(payload).issubset(required | {"metadata"}):
                    raise ValueError("Policy evidence requires exactly the documented fields and optional metadata")
                try:
                    result=archive.record_policy_evidence(owner_id=principal.get("actor_id"),
                        owner_sessions=self._owner_sessions_for(archive.owner_id),owner_session=token,
                        evidence_type=payload["evidence_type"],
                        source_ref=payload["source_ref"],
                        observed_at=payload["observed_at"],
                        snapshot_content_b64=payload["snapshot_content_b64"],
                        metadata=payload.get("metadata"))
                except PermissionError:
                    self._send(401,"Invalid, revoked or non-canonical Owner session","text/plain; charset=utf-8"); return
                except RuntimeError:
                    self._send(503,"Model policy evidence archival is unavailable","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/mailbox/retention-sweep":
                host=getattr(self.server,"runtime_host",None)
                mailbox=host.get("mailbox") if host else None
                if mailbox is None:
                    self._send(503,"Prepared runtime mailbox is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=mailbox.owner_id:
                    self._send(403,"Canonical mailbox Owner principal required","text/plain; charset=utf-8"); return
                if not set(payload).issubset({"limit"}):
                    raise ValueError("Mailbox retention sweep accepts only an optional limit")
                try:
                    erased=mailbox.retention_sweep_authenticated(
                        owner_sessions=self._owner_sessions_for(mailbox.owner_id),
                        owner_session=token,limit=payload.get("limit",500))
                except PermissionError:
                    self._send(401,"Invalid or revoked Owner session","text/plain; charset=utf-8"); return
                self._json({"payloads_erased":erased,"retention_policy":"EXPIRED_PAYLOAD_ERASURE"})
                return
            if request_path=="/api/owner/resource-budgets/reconcile":
                host=getattr(self.server,"runtime_host",None)
                budgets=host.get("resource_budgets") if host else None
                if budgets is None:
                    self._send(503,"Prepared resource budget service is not attached","text/plain; charset=utf-8"); return
                principal=self.server.verify_principal(token)
                if principal.get("role")!="OWNER":
                    self._send(403,"Owner principal required","text/plain; charset=utf-8"); return
                allowed={"reservation_type","request_id","disposition","evidence_ref","accounted_units"}
                if not {"reservation_type","request_id","disposition","evidence_ref"}.issubset(payload) or not set(payload).issubset(allowed):
                    raise ValueError("Reservation reconciliation requires reservation_type, request_id, disposition, evidence_ref and optional accounted_units")
                try:
                    result=budgets.reconcile_reservation_authenticated(
                        owner_sessions=self._owner_sessions_for(budgets.owner_id),owner_session=token,
                        reservation_type=payload["reservation_type"],request_id=payload["request_id"],
                        disposition=payload["disposition"],evidence_ref=payload["evidence_ref"],
                        accounted_units=payload.get("accounted_units"))
                except OwnerAuthenticationError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                except KeyError:
                    self._send(404,"Unknown resource reservation","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/resource-budgets/alert-policy":
                host=getattr(self.server,"runtime_host",None)
                budgets=host.get("resource_budgets") if host else None
                if budgets is None:
                    self._send(503,"Prepared resource budget service is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=budgets.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                expected={"dimension","scope_id","period","warning_percent","critical_percent"}
                if set(payload)!=expected:
                    raise ValueError("Alert policy requires exactly dimension, scope_id, period, warning_percent and critical_percent")
                try:
                    result=budgets.set_alert_policy_authenticated(owner_sessions=self._owner_sessions_for(budgets.owner_id),
                        owner_session=token,dimension=payload["dimension"],scope_id=payload["scope_id"],
                        period=payload["period"],warning_percent=payload["warning_percent"],
                        critical_percent=payload["critical_percent"])
                except OwnerAuthenticationError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/resource-budgets/set":
                host=getattr(self.server,"runtime_host",None)
                budgets=host.get("resource_budgets") if host else None
                if budgets is None:
                    self._send(503,"Prepared resource budget service is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=budgets.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                expected={"dimension","scope_id","period","max_units"}
                if set(payload)!=expected:
                    raise ValueError("Budget limit requires exactly dimension, scope_id, period and max_units")
                try:
                    result=budgets.set_limit_authenticated(owner_sessions=self._owner_sessions_for(budgets.owner_id),
                        owner_session=token,dimension=payload["dimension"],scope_id=payload["scope_id"],
                        period=payload["period"],max_units=payload["max_units"])
                except OwnerAuthenticationError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/schedules/register":
                host=getattr(self.server,"runtime_host",None)
                registry=host.get("schedule_registry") if host else None
                if registry is None:
                    self._send(503,"Prepared schedule registry is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=registry.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                expected={"schedule_id","department","local_time","timezone_name","misfire_policy"}
                if set(payload) not in (expected,expected-{"misfire_policy"}):
                    raise ValueError("Schedule registration contains missing or unknown fields")
                try:
                    result=registry.register_daily_authenticated(owner_sessions=self._owner_sessions_for(registry.owner_id),
                        owner_session=token,schedule_id=payload["schedule_id"],
                        department=payload["department"],local_time=payload["local_time"],
                        timezone_name=payload["timezone_name"],
                        misfire_policy=payload.get("misfire_policy","SKIP"))
                except OwnerAuthenticationError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/schedules/materialize":
                host=getattr(self.server,"runtime_host",None)
                poller=host.get("schedule_poller") if host else None
                if poller is None:
                    self._send(503,"Prepared schedule poller is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=poller.registry.owner_id:
                    self._send(403,"Canonical schedule Owner principal required","text/plain; charset=utf-8"); return
                if payload:
                    raise ValueError("Schedule materialization does not accept request fields")
                try:
                    result=poller.poll_once_authenticated(
                        owner_sessions=self._owner_sessions_for(poller.registry.owner_id),
                        owner_session=token)
                except OwnerAuthenticationError:
                    self._send(401,"Invalid or revoked Owner session","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/schedules/dispatch":
                host=getattr(self.server,"runtime_host",None)
                registry=host.get("schedule_registry") if host else None
                if registry is None:
                    self._send(503,"Prepared schedule registry is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=registry.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                required={"occurrence_id","mission_id","title","assigned_agent_id","required_skill","task_payload"}
                allowed=required|{"max_attempts"}
                if not required.issubset(payload) or not set(payload).issubset(allowed):
                    raise ValueError("Schedule dispatch contains missing or unknown fields")
                try:
                    result=registry.dispatch_occurrence_authenticated(
                        owner_sessions=self._owner_sessions_for(registry.owner_id),owner_session=token,
                        occurrence_id=payload["occurrence_id"],mission_id=payload["mission_id"],
                        title=payload["title"],assigned_agent_id=payload["assigned_agent_id"],
                        required_skill=payload["required_skill"],payload=payload["task_payload"],
                        max_attempts=payload.get("max_attempts",3))
                except OwnerAuthenticationError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/tasks/reconcile-expired":
                host=getattr(self.server,"runtime_host",None)
                scheduler=host.get("scheduler") if host else None
                if scheduler is None:
                    self._send(503,"Prepared task scheduler is not attached","text/plain; charset=utf-8"); return
                try:
                    principal=self.server.verify_principal(token)
                except PermissionError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                if principal.get("role")!="OWNER" or principal.get("actor_id")!=scheduler.owner_id:
                    self._send(403,"Canonical Owner principal required","text/plain; charset=utf-8"); return
                expected={"task_id","decision","evidence_refs","uncertain_side_effects_disposition"}
                if set(payload)!=expected:
                    raise ValueError("Expired task reconciliation requires exactly task_id, decision, evidence_refs and uncertain_side_effects_disposition")
                try:
                    result=scheduler.owner_release_after_reconciliation_authenticated(
                        owner_sessions=self._owner_sessions_for(scheduler.owner_id),owner_session=token,
                        task_id=payload["task_id"],decision=payload["decision"],
                        evidence_refs=payload["evidence_refs"],
                        uncertain_side_effects_disposition=payload["uncertain_side_effects_disposition"])
                except OwnerAuthenticationError:
                    self._send(401,"Invalid or expired Owner session","text/plain; charset=utf-8"); return
                self._json(result)
                return
            if request_path=="/api/owner/research/search":
                query=payload.get("query")
                if not isinstance(query,str):raise ValueError("Public research query is required")
                research_catalog=json.loads((ROOT/"config"/"research_provider_catalog.json").read_text(encoding="utf-8"))
                tavily_enabled=any(x.get("provider")=="Tavily Search" and x.get("status")=="ENABLED" for x in research_catalog.get("providers",[]))
                if not tavily_enabled:raise ProviderUnavailable("Tavily remains disabled in the Owner-reviewed research provider catalog")
                adapter=TavilySearchAdapter.from_environment(daily_request_limit=30)
                result=self.server.public_web_research.search(query=query,actor_id=self.server.verify_principal(token)["actor_id"],adapter=adapter,owner_session=token)
                self._json(result);return
            recipient=payload.get("recipient_id"); subject=payload.get("subject"); body=payload.get("body")
            priority=payload.get("priority","NORMAL")
            if not isinstance(recipient,str) or not isinstance(subject,str) or not isinstance(body,str):
                raise ValueError("recipient_id, subject and body are required")
            message_id=secrets.token_hex(16)
            result=self.server.coordination.send(token=token,message_id=message_id,
                recipient_id=recipient,message_type="MESSAGE",priority=priority,
                subject=subject,body=body,correlation_id=message_id,
                evidence_refs=payload.get("evidence_refs",[]))
            self._json(result)
        except ProviderUnavailable:
            self._send(503,"Public search provider is not configured or unavailable","text/plain; charset=utf-8")
        except OrderAuthorizationDenied:
            self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8")
        except OwnerAuthenticationError:
            self._send(401,"Invalid, expired or revoked Owner session","text/plain; charset=utf-8")
        except PermissionError:
            self._send(403,"Permission denied","text/plain; charset=utf-8")
        except RuntimeError:
            self._send(503,"Runtime operation unavailable","text/plain; charset=utf-8")
        except sqlite3.IntegrityError:
            self._send(409,"Request conflicts with an existing record or integrity constraint","text/plain; charset=utf-8")
        except ValueError as exc:
            self._send(400,str(exc),"text/plain; charset=utf-8")
        except Exception:
            self._send(500,"Message could not be stored","text/plain; charset=utf-8")



    def _json(self,value):
        self._send(200,json.dumps(value,ensure_ascii=False,separators=(",",":")),"application/json; charset=utf-8")

def main():
    parser=argparse.ArgumentParser(prog="wi-mission-control")
    parser.add_argument("--data-dir",default=".wi-data")
    parser.add_argument("--host",default="127.0.0.1")
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    try:
        network_policy=resolve_deployment_network_policy(args.host, port=args.port)
    except ValueError as exc:
        parser.error(str(exc))
    root=Path(args.data_dir); root.mkdir(parents=True,exist_ok=True)
    database=root/"wi.sqlite3"
    owner_id=configured_owner_id()
    httpd=ThreadingHTTPServer((args.host,args.port),Handler)
    httpd.daemon_threads=True
    httpd.private_deployment_mode=network_policy["private_deployment_mode"]
    httpd.private_access_mode=network_policy["private_access_mode"]
    httpd.private_allowed_host=network_policy["private_allowed_host"]
    httpd.private_allowed_origin=network_policy["private_allowed_origin"]
    httpd.ledger=EventLedger(database)
    httpd.knowledge=KnowledgeStore(database,httpd.ledger,owner_id=owner_id)
    httpd.whetzy_stewardship=WhetzyStewardship(database,httpd.ledger,owner_id=None)
    httpd.operations=OperationsStore(database,httpd.ledger,owner_id=owner_id,
        department_catalog=ROOT/"config"/"departments.json")
    httpd.research_intelligence=ResearchIntelligence(database,httpd.ledger,owner_id=owner_id)
    def agent_directory():
        with closing(sqlite3.connect(database)) as db, db:
            try:
                rows=db.execute("SELECT p.agent_id,COALESCE(m.metadata_json,'{}') FROM agent_profiles p LEFT JOIN agent_profile_metadata m ON m.agent_id=p.agent_id AND m.metadata_version=(SELECT MAX(m2.metadata_version) FROM agent_profile_metadata m2 WHERE m2.agent_id=p.agent_id)").fetchall()
            except sqlite3.OperationalError:
                rows=[]
        directory={}
        for agent_id,raw in rows:
            try: metadata=json.loads(raw)
            except (TypeError,json.JSONDecodeError): metadata={}
            clearance=metadata.get("clearance",{}) if isinstance(metadata,dict) else {}
            directory[agent_id]={"compartments":clearance.get("compartments",[]) if isinstance(clearance,dict) else []}
        return directory
    session_secret=os.environ.get("WI_OWNER_SESSION_SECRET","").encode("utf-8")
    httpd.owner_sessions=(OwnerSessionAuthority(session_secret,database,
        owner_id=owner_id)
        if len(session_secret)>=32 else None)
    httpd.knowledge.owner_sessions = httpd.owner_sessions
    httpd.research_intelligence.owner_sessions = httpd.owner_sessions
    def verify_principal(token):
        return verify_mission_control_principal(token,httpd.owner_sessions)
    httpd.verify_principal=verify_principal
    httpd.coordination=CoordinationFabric(database,httpd.ledger,verify_token=verify_principal,agent_directory=agent_directory,owner_id=owner_id)
    httpd.public_web_research=PublicWebResearch(database,httpd.ledger,daily_limit=30,owner_sessions=httpd.owner_sessions,owner_id=owner_id)
    httpd.learning_memory=LearningMemory(database,httpd.ledger,owner_id=owner_id)
    httpd.owner_id=owner_id
    httpd.database=str(database)
    httpd.data_dir=str(root)
    # Explicit opt-in prepares a dormant host; it never starts workers or a polling loop.
    if os.environ.get("WI_PREPARE_RUNTIME_HOST","").lower()=="true":
        from .runtime_host import build_runtime_host
        prepared=build_runtime_host(root=ROOT,database=database,owner_sessions=httpd.owner_sessions)
        attachment=attach_runtime_host(httpd,prepared)
        print("WI runtime host prepared (dormant): "+json.dumps(attachment,sort_keys=True))
    network_label={
        "LOOPBACK_ONLY":"loopback-only, Owner-gated",
        "LOCAL_TRUSTED_TUNNEL":"loopback-bound, Cloudflare Access tunnel, Owner-gated",
        "PRIVATE_GATEWAY":"private-gateway-only, Owner-gated",
    }[httpd.private_access_mode]
    print(f"WI Mission Control ({network_label}) at http://{args.host}:{args.port}")
    try: httpd.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        runtime_host=getattr(httpd,"runtime_host",None)
        lifecycle=runtime_host.get("lifecycle") if isinstance(runtime_host,dict) else None
        if lifecycle is not None:
            try:
                shutdown_status=lifecycle.shutdown(timeout_seconds=30)
                print("WI runtime lifecycle shutdown: "+json.dumps(shutdown_status,sort_keys=True))
            except Exception as exc:
                # A failed graceful drain must remain visible; the process lease is not
                # force-closed here, so the next startup can classify it as interrupted.
                print("WI runtime lifecycle shutdown incomplete: "+type(exc).__name__)
        httpd.server_close()

if __name__=="__main__": main()
