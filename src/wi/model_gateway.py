"""Provider-neutral model eligibility and routing under WI's zero-budget policy.

This module selects among explicitly configured candidates. It does not discover providers,
verify live quota or make network calls. A connector/runtime must refresh that evidence.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class NoEligibleModel(RuntimeError):
    """Raised when no model satisfies the task, privacy and free-tier constraints."""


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


class ModelGateway:
    """Select the best eligible model from an owner-maintained, evidence-bearing catalog."""

    def __init__(self, catalog_path: str | Path):
        self.catalog_path = Path(catalog_path)

    def _catalog(self) -> dict[str, Any]:
        """Load and minimally validate the versioned, non-secret model catalog."""
        data = json.loads(self.catalog_path.read_text(encoding="utf-8"))
        if data.get("schema_version") != "1.0.0" or not isinstance(data.get("models"), list):
            raise ValueError("Unsupported or malformed model catalog")
        return data

    def select(self, *, task_category: str, required_context: int,
               data_class: str, required_capabilities: set[str] | None = None,
               director_priority: bool = False) -> ModelChoice:
        """Rank only free, terms-verified and privacy-compatible model candidates."""
        if not task_category.strip() or not data_class.strip():
            raise ValueError("task_category and data_class are required")
        if isinstance(required_context, bool) or not isinstance(required_context, int) or required_context < 1:
            raise ValueError("required_context must be a positive integer")
        required = required_capabilities or set()
        catalog = self._catalog()
        policy = catalog.get("selection_policy", {})
        eligible = []
        for model in catalog["models"]:
            if model.get("enabled") is not True or model.get("available") is not True:
                continue
            if model.get("price_per_million_tokens_eur") != 0:
                continue
            if policy.get("require_terms_verified", True) and model.get("terms_verified") is not True:
                continue
            if model.get("free_quota_remaining") is None or model.get("free_quota_remaining", 0) <= 0:
                continue
            if model.get("context_window", 0) < required_context:
                continue
            if data_class not in model.get("allowed_data_classes", []):
                continue
            capabilities = set(model.get("capabilities", []))
            if not required.issubset(capabilities):
                continue
            benchmark = model.get("benchmarks", {}).get(task_category)
            if not isinstance(benchmark, dict):
                continue
            quality = benchmark.get("quality")
            reliability = benchmark.get("reliability")
            latency = benchmark.get("latency_score", 0.5)
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1
                   for v in (quality, reliability, latency)):
                continue
            # Quality and reliability dominate. Latency is a smaller tie-breaker.
            if director_priority:
                # The Director prioritizes benchmarked quality over latency; policy stays unchanged.
                score = float(quality) * 0.65 + float(reliability) * 0.30 + float(latency) * 0.05
            else:
                score = float(quality) * 0.55 + float(reliability) * 0.35 + float(latency) * 0.10
            eligible.append((score, model))
        if not eligible:
            raise NoEligibleModel(
                "No eligible zero-cost model meets the task, quota, terms, context and data-class requirements"
            )
        score, model = max(eligible, key=lambda item: item[0])
        return ModelChoice(
            provider=model["provider"], model_id=model["model_id"],
            context_window=model["context_window"], score=round(score, 6),
            benchmark_version=model["benchmark_version"], free_tier_verified=True,
            data_classes=tuple(model["allowed_data_classes"]),
            capabilities=tuple(model.get("capabilities", [])),
        )
