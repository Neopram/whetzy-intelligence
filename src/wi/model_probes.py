"""Explicit, read-only discovery probes for zero-cost model candidates.

No probe is run by RuntimeHost. Probes use fixed endpoints, bounded responses,
refuse redirects and never send prompts, credentials or user data.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from datetime import datetime, timezone
from urllib.error import URLError, HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler
from typing import Any


class ProbeUnavailable(RuntimeError):
    pass


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _FixedReadOnlyProbe:
    timeout_seconds = 5
    max_response_bytes = 512 * 1024

    def __init__(self, *, timeout_seconds: int = 5):
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int) or not 1 <= timeout_seconds <= 15:
            raise ValueError("Probe timeout must be between 1 and 15 seconds")
        self.timeout_seconds = timeout_seconds
        self.opener = build_opener(_NoRedirect())

    def _get_json(self, url: str) -> tuple[dict[str, Any], bytes]:
        request = Request(url, headers={"Accept": "application/json", "User-Agent": "WI-ReadOnly-Model-Probe/1.0"}, method="GET")
        try:
            with self.opener.open(request, timeout=self.timeout_seconds) as response:
                if response.geturl() != url:
                    raise ProbeUnavailable("Probe endpoint redirect was rejected")
                raw = response.read(self.max_response_bytes + 1)
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            raise ProbeUnavailable("Read-only provider probe failed") from exc
        if len(raw) > self.max_response_bytes:
            raise ProbeUnavailable("Provider response exceeded the bounded probe size")
        try:
            value = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProbeUnavailable("Provider returned invalid JSON") from exc
        if not isinstance(value, dict):
            raise ProbeUnavailable("Provider response must be a JSON object")
        return value, raw

    @staticmethod
    def _snapshot(raw: bytes, source: str) -> dict[str, Any]:
        digest = hashlib.sha256(raw).hexdigest()
        return {"source": source, "evidence_ref": "sha256:" + digest,
                "snapshot_sha256": digest, "snapshot_content_b64": base64.b64encode(raw).decode("ascii"),
                "observed_at": datetime.now(timezone.utc).isoformat(),
                "read_only": True, "prompt_sent": False, "credentials_sent": False}


class OpenRouterPublicCatalogProbe(_FixedReadOnlyProbe):
    """Discovers public catalog entries; it does not verify account quota or terms."""
    ENDPOINT = "https://openrouter.ai/api/v1/models"

    def probe(self) -> dict[str, Any]:
        payload, raw = self._get_json(self.ENDPOINT)
        models = payload.get("data")
        if not isinstance(models, list):
            raise ProbeUnavailable("OpenRouter model catalog has no data list")
        free = []
        for model in models:
            if not isinstance(model, dict):
                continue
            model_id = model.get("id")
            pricing = model.get("pricing")
            if not isinstance(model_id, str) or not model_id.endswith(":free") or not isinstance(pricing, dict):
                continue
            prompt, completion = pricing.get("prompt"), pricing.get("completion")
            try:
                zero_cost = float(prompt) == 0 and float(completion) == 0
            except (TypeError, ValueError):
                zero_cost = False
            if zero_cost:
                free.append(model_id)
        return {**self._snapshot(raw, self.ENDPOINT), "provider": "OpenRouter",
                "public_catalog_entries": len(models), "public_zero_price_candidates": sorted(set(free)),
                "account_quota_verified": False, "terms_verified": False,
                "benchmark_verified": False, "candidate_enablement_allowed": False}


class LocalOllamaProbe(_FixedReadOnlyProbe):
    """Checks only the fixed loopback Ollama endpoint; no model generation is invoked."""
    BASE_URL = "http://127.0.0.1:11434"

    def probe(self) -> dict[str, Any]:
        tags, tags_raw = self._get_json(self.BASE_URL + "/api/tags")
        version, version_raw = self._get_json(self.BASE_URL + "/api/version")
        models = tags.get("models")
        if not isinstance(models, list):
            raise ProbeUnavailable("Local Ollama tags response has no models list")
        names = sorted({item.get("name") for item in models
                        if isinstance(item, dict) and isinstance(item.get("name"), str)})
        combined = tags_raw + b"\n" + version_raw
        evidence = self._snapshot(combined, self.BASE_URL + "/api/tags + /api/version")
        return {**evidence, "provider": "Ollama Local", "version": str(version.get("version", "unknown"))[:80],
                "installed_models": names, "local_host_verified": True,
                "model_generation_invoked": False, "candidate_enablement_allowed": False}
