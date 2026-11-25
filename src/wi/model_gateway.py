"""Provider-neutral model eligibility under zero-budget and data-governance policy.

The gateway evaluates owner-maintained evidence only. It does not probe providers, infer
free quota, verify legal terms on the network, or silently fall back to paid services.
"""
from __future__ import annotations

import json
import re
from urllib.parse import urlsplit
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class NoEligibleModel(RuntimeError):
    """Raised when no model satisfies task, evidence, cost, quota and privacy constraints."""


@dataclass(frozen=True)
class ModelChoice:
    provider: str
    model_id: str
    context_window: int
    score: float
    benchmark_version: str
    free_tier_verified: bool
    data_classes: tuple[str, ...]
    capabilities: tuple[str, ...]
    region: str
    terms_evidence_ref: str
    quota_evidence_ref: str
    benchmark_evidence_ref: str
    terms_evidence_sha256: str
    quota_evidence_sha256: str
    benchmark_evidence_sha256: str


class ModelGateway:
    """Select the best candidate whose policy evidence is complete and sufficiently fresh."""

    def __init__(self, catalog_path: str | Path, *, evidence_verifier=None):
        self.catalog_path = Path(catalog_path)
        self.evidence_verifier = evidence_verifier

    def _catalog(self) -> dict[str, Any]:
        data = json.loads(self.catalog_path.read_text(encoding="utf-8"))
        if data.get("schema_version") != "1.0.0" or not isinstance(data.get("models"), list):
            raise ValueError("Unsupported or malformed model catalog")
        return data

    @staticmethod
    def _fresh_timestamp(value: Any, *, max_age_hours: int, now: datetime) -> bool:
        if not isinstance(value, str) or not value.strip():
            return False
        try:
            observed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return False
        if observed.tzinfo is None:
            return False
        age = (now - observed.astimezone(timezone.utc)).total_seconds()
        return -300 <= age <= max_age_hours * 3600

    @staticmethod
    def _positive_int(value: Any) -> bool:
        return isinstance(value, int) and not isinstance(value, bool) and value > 0

    @staticmethod
    def _evidence_ref(value: Any) -> bool:
        if not isinstance(value, str) or not value.strip():
            return False
        if re.fullmatch(r"sha256:[0-9a-f]{64}", value):
            return True
        try:
            parsed = urlsplit(value)
        except ValueError:
            return False
        return (parsed.scheme == "https" and bool(parsed.hostname)
                and parsed.username is None and parsed.password is None
                and not parsed.fragment)

    @staticmethod
    def _evidence_digest(value: Any) -> bool:
        return isinstance(value, str) and bool(re.fullmatch(r"[0-9a-f]{64}", value))
    @classmethod
    def _valid_evidence(cls, reference: Any, digest: Any) -> bool:
        if not cls._evidence_ref(reference) or not cls._evidence_digest(digest):
            return False
        if reference.startswith("sha256:"):
            return reference[7:] == digest
        return True

    def _evidence_valid(self, reference: Any, digest: Any) -> bool:
        if not self._valid_evidence(reference, digest):
            return False
        if self.evidence_verifier is None:
            return True
        try:
            return self.evidence_verifier(reference=reference, digest=digest) is True
        except Exception:
            return False
    def select(self, *, task_category: str, required_context: int,
               data_class: str, required_capabilities: set[str] | None = None,
               director_priority: bool = False, required_region: str | None = None) -> ModelChoice:
        if not isinstance(task_category, str) or not task_category.strip():
            raise ValueError("task_category is required")
        if not isinstance(data_class, str) or not data_class.strip():
            raise ValueError("data_class is required")
        if isinstance(required_context, bool) or not isinstance(required_context, int) or required_context < 1:
            raise ValueError("required_context must be a positive integer")
        if required_region not in {None, "EU", "LOCAL", "ANY"}:
            raise ValueError("required_region must be EU, LOCAL, ANY or None")
        required = required_capabilities or set()
        if not isinstance(required, set) or any(not isinstance(x, str) or not x for x in required):
            raise ValueError("required_capabilities must be a set of non-empty strings")

        catalog = self._catalog()
        policy = catalog.get("selection_policy", {})
        max_age = policy.get("max_evidence_age_hours", 24)
        if not self._positive_int(max_age) or max_age > 720:
            raise ValueError("max_evidence_age_hours must be an integer from 1 to 720")
        now = datetime.now(timezone.utc)
        eligible = []

        for model in catalog["models"]:
            if not isinstance(model, dict):
                continue
            if model.get("enabled") is not True or model.get("available") is not True:
                continue
            price = model.get("price_per_million_tokens_eur")
            if isinstance(price, bool) or not isinstance(price, (int, float)) or price != 0:
                continue
            if policy.get("no_paid_fallback", True) is not True:
                continue
            if policy.get("require_terms_verified", True) and model.get("terms_verified") is not True:
                continue
            if not self._evidence_valid(model.get("terms_evidence_ref"), model.get("terms_evidence_sha256")):
                continue
            if not self._fresh_timestamp(model.get("terms_verified_at"), max_age_hours=max_age, now=now):
                continue
            if not self._positive_int(model.get("free_quota_remaining")):
                continue
            if not self._positive_int(model.get("free_daily_limit")):
                continue
            if not self._positive_int(model.get("free_requests_per_minute")):
                continue
            if not self._valid_evidence(model.get("quota_evidence_ref"), model.get("quota_evidence_sha256")):
                continue
            if not self._fresh_timestamp(model.get("quota_observed_at"), max_age_hours=max_age, now=now):
                continue
            if not self._fresh_timestamp(model.get("observed_at"), max_age_hours=max_age, now=now):
                continue
            if not self._positive_int(model.get("context_window")) or model["context_window"] < required_context:
                continue
            allowed_classes = model.get("allowed_data_classes")
            if not isinstance(allowed_classes, list) or data_class not in allowed_classes:
                continue
            capabilities = model.get("capabilities")
            if not isinstance(capabilities, list) or not required.issubset(set(capabilities)):
                continue

            # Non-public data is denied unless provider routing and review are explicitly approved.
            eu_region_verified = (
                model.get("eu_in_region_routing") is True
                and self._valid_evidence(model.get("region_evidence_ref"), model.get("region_evidence_sha256"))
                and self._fresh_timestamp(model.get("region_verified_at"), max_age_hours=max_age, now=now)
            )
            local_execution_verified = (
                model.get("local_execution") is True
                and self._valid_evidence(model.get("local_host_evidence_ref"), model.get("local_host_evidence_sha256"))
                and self._fresh_timestamp(model.get("local_host_verified_at"), max_age_hours=max_age, now=now)
            )
            region = "LOCAL" if required_region == "LOCAL" and local_execution_verified else (
                "EU" if eu_region_verified else "LOCAL" if local_execution_verified else "NON_EU_OR_UNKNOWN"
            )
            if required_region == "EU" and not eu_region_verified:
                continue
            if required_region == "LOCAL" and not local_execution_verified:
                continue
            if required_region == "ANY" and region == "NON_EU_OR_UNKNOWN":
                continue
            if data_class != "PUBLIC":
                if not eu_region_verified and not local_execution_verified:
                    continue
                if model.get("data_policy_based_routing") is not True:
                    continue
                if model.get("provider_data_review") != "APPROVED":
                    continue

            benchmark_version = model.get("benchmark_version")
            benchmark_ref = model.get("benchmark_evidence_ref")
            if not isinstance(benchmark_version, str) or not benchmark_version.strip() or benchmark_version == "not_evaluated":
                continue
            if not self._valid_evidence(benchmark_ref, model.get("benchmark_evidence_sha256")):
                continue
            if not self._fresh_timestamp(model.get("benchmark_observed_at"), max_age_hours=max_age, now=now):
                continue
            benchmarks = model.get("benchmarks")
            if not isinstance(benchmarks, dict):
                continue
            benchmark = benchmarks.get(task_category)
            if not isinstance(benchmark, dict):
                continue
            quality, reliability, latency = (
                benchmark.get("quality"), benchmark.get("reliability"), benchmark.get("latency_score", 0.5)
            )
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1
                   for v in (quality, reliability, latency)):
                continue
            if director_priority:
                score = float(quality) * 0.65 + float(reliability) * 0.30 + float(latency) * 0.05
            else:
                score = float(quality) * 0.55 + float(reliability) * 0.35 + float(latency) * 0.10
            eligible.append((score, model, region, benchmark_version, benchmark_ref))

        if not eligible:
            raise NoEligibleModel(
                "No model has fresh, evidenced zero-cost terms/quota/benchmark data and compatible region/privacy policy"
            )
        score, model, region, benchmark_version, benchmark_ref = max(eligible, key=lambda item: item[0])
        return ModelChoice(
            provider=model["provider"], model_id=model["model_id"],
            context_window=model["context_window"], score=round(score, 6),
            benchmark_version=benchmark_version, free_tier_verified=True,
            data_classes=tuple(model["allowed_data_classes"]),
            capabilities=tuple(model.get("capabilities", [])), region=region,
            terms_evidence_ref=model["terms_evidence_ref"],
            quota_evidence_ref=model["quota_evidence_ref"],
            benchmark_evidence_ref=benchmark_ref,
            terms_evidence_sha256=model["terms_evidence_sha256"],
            quota_evidence_sha256=model["quota_evidence_sha256"],
            benchmark_evidence_sha256=model["benchmark_evidence_sha256"],
        )
