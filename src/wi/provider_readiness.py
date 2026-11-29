"""Read-only provider activation preflight; never exposes secrets or probes hosts."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

_ENV = {
    "GroqCloud": "WI_GROQ_API_KEY",
    "OpenRouter": "WI_OPENROUTER_API_KEY",
    "OpenRouter / NVIDIA": "WI_OPENROUTER_API_KEY",
    "Google Gemini": "WI_GEMINI_API_KEY",
}
_LOCAL_PROVIDERS = {"Ollama Local"}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _positive_number(value) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and value > 0
    )


def _fresh_timestamp(value, *, now: datetime, max_age_hours: float) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        observed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    if observed.tzinfo is None or observed.utcoffset() is None:
        return False
    age = (now - observed.astimezone(timezone.utc)).total_seconds()
    return 0 <= age <= max_age_hours * 3600


def _evidence_present(item: dict, prefix: str) -> bool:
    reference = item.get(f"{prefix}_evidence_ref")
    digest = item.get(f"{prefix}_evidence_sha256")
    return (
        isinstance(reference, str)
        and bool(reference.strip())
        and isinstance(digest, str)
        and _SHA256.fullmatch(digest) is not None
    )


def _now(value: datetime | None) -> datetime:
    result = value or datetime.now(timezone.utc)
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    return result.astimezone(timezone.utc)


def provider_readiness(catalog_path: str | Path, environment=None, *,
                       now: datetime | None = None) -> dict:
    """Summarize model catalog readiness without revealing values or contacting providers.

    Eligibility means only that catalog/evidence/host-credential preconditions are
    satisfied for an Owner review. It is not connectivity, benchmark execution,
    runtime start, or provider activation.
    """
    env = environment if environment is not None else os.environ
    current = _now(now)
    catalog = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
    policy = catalog.get("selection_policy", {})
    max_age = policy.get("max_evidence_age_hours", 24)
    if not isinstance(max_age, (int, float)) or isinstance(max_age, bool) or max_age <= 0:
        max_age = 24
    rows = []

    for item in catalog.get("models", []):
        provider = item.get("provider", "unknown")
        key = _ENV.get(provider)
        blockers = []

        if key is None and provider not in _LOCAL_PROVIDERS:
            credential_configured = None
            blockers.append("credential_mapping_unrecognized")
        elif key is not None:
            credential_configured = bool(env.get(key))
            if not credential_configured:
                blockers.append("host_credential_missing")
        else:
            credential_configured = None
            if item.get("local_execution") is not True:
                blockers.append("local_execution_not_declared")
            if not _evidence_present(item, "local_host"):
                blockers.append("local_host_evidence_missing_or_invalid")
            if not _fresh_timestamp(
                item.get("local_host_verified_at"), now=current, max_age_hours=max_age
            ):
                blockers.append("local_host_evidence_stale_or_missing")

        if item.get("enabled") is not True:
            blockers.append("catalog_entry_disabled")
        if item.get("available") is not True:
            blockers.append("model_availability_not_verified")
        if item.get("terms_verified") is not True:
            blockers.append("terms_not_verified")
        if not _evidence_present(item, "terms"):
            blockers.append("terms_evidence_missing_or_invalid")
        if not _fresh_timestamp(
            item.get("terms_verified_at"), now=current, max_age_hours=max_age
        ):
            blockers.append("terms_evidence_stale_or_missing")
        if not _positive_number(item.get("free_quota_remaining")):
            blockers.append("positive_free_quota_not_verified")
        if not _evidence_present(item, "quota"):
            blockers.append("quota_evidence_missing_or_invalid")
        if not _fresh_timestamp(
            item.get("quota_observed_at"), now=current, max_age_hours=max_age
        ):
            blockers.append("quota_evidence_stale_or_missing")
        benchmark_version = item.get("benchmark_version")
        if not isinstance(benchmark_version, str) or not benchmark_version.strip() or benchmark_version == "not_evaluated":
            blockers.append("benchmark_not_evaluated")
        if not _evidence_present(item, "benchmark"):
            blockers.append("benchmark_evidence_missing_or_invalid")
        if not _fresh_timestamp(
            item.get("benchmark_observed_at"), now=current, max_age_hours=max_age
        ):
            blockers.append("benchmark_evidence_stale_or_missing")
        if "PUBLIC" not in item.get("allowed_data_classes", []):
            blockers.append("public_data_class_not_allowed")

        rows.append({
            "provider": provider,
            "model_id": item.get("model_id"),
            "credential_configured": credential_configured,
            "activation": "ENABLED" if item.get("enabled") is True and item.get("available") is True else "DISABLED_IN_CATALOG",
            "free_quota_verified": bool(
                _positive_number(item.get("free_quota_remaining"))
                and _evidence_present(item, "quota")
                and _fresh_timestamp(item.get("quota_observed_at"), now=current, max_age_hours=max_age)
            ),
            "eligible_for_owner_activation_review": not blockers,
            "connectivity_verified": False,
            "blockers": blockers,
            "benchmark_version": benchmark_version or "not_evaluated",
            "data_classes": item.get("allowed_data_classes", []),
            "note": "Configuration-only preflight; no network, quota, cost, privacy, connectivity or model-quality probe was performed.",
        })

    eligible = sum(1 for row in rows if row["eligible_for_owner_activation_review"])
    return {
        "status": "CONFIGURATION_ONLY",
        "providers": rows,
        "enabled_models": sum(1 for row in rows if row["activation"] == "ENABLED"),
        "eligible_models_for_owner_review": eligible,
        "network_probed": False,
        "secret_values_exposed": False,
    }


def research_provider_readiness(catalog_path: str | Path, environment=None, *,
                                now: datetime | None = None) -> dict:
    """Check catalog/credential metadata; this never calls the research provider."""
    env = environment if environment is not None else os.environ
    current = _now(now)
    catalog = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
    providers = []
    for item in catalog.get("providers", []):
        key = item.get("credential_env")
        configured = bool(env.get(key)) if isinstance(key, str) and key else None
        max_age = item.get("max_evidence_age_hours", 24)
        if not isinstance(max_age, (int, float)) or isinstance(max_age, bool) or max_age <= 0:
            max_age = 24
        blockers = []
        if item.get("status") != "ENABLED":
            blockers.append("catalog_entry_disabled")
        if configured is not True:
            blockers.append("host_credential_missing")
        if not _positive_number(item.get("free_quota_remaining")):
            blockers.append("positive_free_quota_not_verified")
        if item.get("terms_verified") is not True:
            blockers.append("terms_not_verified")
        if not _evidence_present(item, "terms"):
            blockers.append("terms_evidence_missing_or_invalid")
        if not _fresh_timestamp(item.get("terms_verified_at"), now=current, max_age_hours=max_age):
            blockers.append("terms_evidence_stale_or_missing")
        if not _evidence_present(item, "quota"):
            blockers.append("quota_evidence_missing_or_invalid")
        if not _fresh_timestamp(item.get("quota_observed_at"), now=current, max_age_hours=max_age):
            blockers.append("quota_evidence_stale_or_missing")
        if "PUBLIC" not in item.get("allowed_data_classes", []):
            blockers.append("public_data_class_not_allowed")
        providers.append({
            "provider": item.get("provider"),
            "credential_configured": configured,
            "activation": item.get("status", "DISABLED"),
            "eligible_for_owner_activation_review": not blockers,
            "connectivity_verified": False,
            "blockers": blockers,
            "free_credits_per_month": item.get("free_credits_per_month"),
            "no_credit_card_required": item.get("no_credit_card_required"),
            "allowed_data_classes": item.get("allowed_data_classes", ["PUBLIC"]),
        })
    return {
        "status": "CONFIGURATION_ONLY",
        "providers": providers,
        "eligible_providers_for_owner_review": sum(
            1 for row in providers if row["eligible_for_owner_activation_review"]
        ),
        "network_probed": False,
        "secret_values_exposed": False,
    }
