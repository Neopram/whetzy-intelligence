"""Truthful, read-only status projection for the Whetzy business-unit control plane."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def whetzy_integration_status(
    runtime_host: Mapping[str, Any] | None, ledger: Any | None = None
) -> dict[str, Any]:
    """Report configured capabilities and observed ledger evidence without inventing activity."""
    host_attached = isinstance(runtime_host, Mapping)
    gateway = runtime_host.get("whetzy_governance_gateway") if host_attached else None
    reader = runtime_host.get("whetzy_github_reader") if host_attached else None
    reader_injected = reader is not None
    gateway_ready = gateway is not None
    last_success = None
    audit_observation_status = "not_supplied" if ledger is None else "available_no_successful_read_observed"
    if ledger is not None:
        try:
            events = ledger.list_events(limit=10000, latest=True)
            last_success = next(
                (event for event in events if event.event_type == "whetzy.source_read_completed"),
                None,
            )
            if last_success is not None:
                audit_observation_status = "successful_read_observed_in_latest_10000_events"
        except Exception:
            audit_observation_status = "unavailable"
    if last_success is not None and reader_injected:
        status = "read_observed_current_connectivity_unverified"
    elif reader_injected:
        status = "client_injected_unverified"
    elif gateway_ready:
        status = "authorization_gateway_ready"
    else:
        status = "not_connected"
    return {
        "business_unit_id": "whetzy",
        "status": status,
        "runtime_host_attached": host_attached,
        "authorization_gateway_available": gateway_ready,
        "github_reader_injected": reader_injected,
        "successful_source_read_observed": last_success is not None,
        "last_successful_source_read_at": last_success.timestamp_utc if last_success else None,
        "last_successful_source_read_path": last_success.payload.get("path") if last_success else None,
        "audit_observation_status": audit_observation_status,
        "audit_observation_window": "latest_10000_events",
        "current_connectivity_verified": False,
        "live_whetzy_data_available": False,
        "business_metrics": None,
        "active_whetzy_agents": None,
        "effective_autonomy_level": 1,
        "effective_autonomy_label": "observer_only",
        "initial_target_autonomy_level": 2,
        "long_term_target_autonomy_level": 5,
        "read_grant_required": True,
        "owner_approval_required": True,
        "write_access_enabled": False,
        "production_access_enabled": False,
        "financial_access_enabled": False,
        "model_ingestion_enabled": False,
        "source_license_review": "not_assessed",
        "prompt_injection_review": "not_assessed",
        "note": "Configuration and bounded audit evidence only. No Whetzy users, revenue, active agents, business metrics or current connectivity are inferred.",
    }
