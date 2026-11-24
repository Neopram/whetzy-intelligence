"""Truthful, read-only status projection for the Whetzy business-unit control plane."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def whetzy_integration_status(runtime_host: Mapping[str, Any] | None) -> dict[str, Any]:
    """Report configured capabilities without implying a live connection or business activity."""
    host_attached = isinstance(runtime_host, Mapping)
    gateway = runtime_host.get("whetzy_governance_gateway") if host_attached else None
    reader = runtime_host.get("whetzy_github_reader") if host_attached else None
    reader_injected = reader is not None
    gateway_ready = gateway is not None
    return {
        "business_unit_id": "whetzy",
        "status": "client_injected_unverified" if reader_injected else (
            "authorization_gateway_ready" if gateway_ready else "not_connected"
        ),
        "runtime_host_attached": host_attached,
        "authorization_gateway_available": gateway_ready,
        "github_reader_injected": reader_injected,
        "live_connectivity_verified": False,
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
        "note": "Configuration status only. No Whetzy business data, users, revenue, agents or live connectivity are inferred.",
    }
