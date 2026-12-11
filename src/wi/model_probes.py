"""Explicit, read-only discovery probes for zero-cost model candidates.

No probe is run by RuntimeHost. Probes use fixed endpoints, bounded responses,
refuse redirects and never send prompts, credentials or user data.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import sqlite3
from contextlib import closing
import uuid
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timezone
from urllib.error import URLError, HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now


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
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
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


_PROBE_METADATA_FIELDS = {
    "provider", "public_catalog_entries", "public_zero_price_candidates",
    "account_quota_verified", "terms_verified", "benchmark_verified",
    "candidate_enablement_allowed", "version", "installed_models",
    "local_host_verified", "model_generation_invoked", "read_only",
    "prompt_sent", "credentials_sent",
}
_SENSITIVE_METADATA_KEY = re.compile(
    r"(?:secret|token|password|credential|authorization|cookie|private.?key|api.?key|"
    r"session|bearer|access.?key|client.?secret)", re.IGNORECASE
)


def _bounded_evidence_metadata(value: Any) -> dict[str, Any]:
    """Validate metadata as a small JSON tree and reject credential-shaped fields."""
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > 64:
        raise ValueError("Evidence metadata must be a bounded object")
    budget = [256]

    def visit(item: Any, depth: int) -> Any:
        budget[0] -= 1
        if budget[0] < 0 or depth > 4:
            raise ValueError("Evidence metadata exceeds its structural limits")
        if item is None or isinstance(item, bool):
            return item
        if isinstance(item, int):
            if not -(2 ** 63) <= item < 2 ** 63:
                raise ValueError("Evidence metadata integer is out of range")
            return item
        if isinstance(item, float):
            import math
            if not math.isfinite(item):
                raise ValueError("Evidence metadata numbers must be finite")
            return item
        if isinstance(item, str):
            if len(item) > 1024 or any(ord(char) < 32 for char in item):
                raise ValueError("Evidence metadata text is invalid or too long")
            return item
        if isinstance(item, list):
            if len(item) > 32:
                raise ValueError("Evidence metadata list is too large")
            return [visit(child, depth + 1) for child in item]
        if isinstance(item, dict):
            if len(item) > 32:
                raise ValueError("Evidence metadata object is too large")
            projected = {}
            for key, child in item.items():
                if (not isinstance(key, str) or not key or len(key) > 64
                        or any(ord(char) < 32 for char in key)
                        or _SENSITIVE_METADATA_KEY.search(key)):
                    raise ValueError("Evidence metadata contains an unsafe field name")
                projected[key] = visit(child, depth + 1)
            return projected
        raise ValueError("Evidence metadata must contain only JSON values")

    return visit(value, 0)


def _probe_metadata(result: dict[str, Any]) -> dict[str, Any]:
    selected = {key: result[key] for key in _PROBE_METADATA_FIELDS if key in result}
    for key in ("public_zero_price_candidates", "installed_models"):
        if isinstance(selected.get(key), list):
            selected[key] = selected[key][:32]
    return _bounded_evidence_metadata(selected)


class ModelEvidenceArchive:
    """Append-only archive for raw, content-addressed public/local probe snapshots."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str,
                 encryption_provider=None):
        if Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Model evidence archive and ledger must share one database")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("Canonical Owner identity is required")
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        self.encryption_provider = encryption_provider
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS model_probe_evidence (
                evidence_id TEXT PRIMARY KEY, probe_name TEXT NOT NULL, source TEXT NOT NULL,
                observed_at TEXT NOT NULL, snapshot_sha256 TEXT NOT NULL UNIQUE,
                snapshot_bytes BLOB NOT NULL, metadata_json TEXT NOT NULL,
                created_by TEXT NOT NULL, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_model_probe_evidence_update
                BEFORE UPDATE ON model_probe_evidence
                BEGIN SELECT RAISE(ABORT, 'model probe evidence is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_model_probe_evidence_delete
                BEFORE DELETE ON model_probe_evidence
                BEGIN SELECT RAISE(ABORT, 'model probe evidence is append-only'); END""")
            db.execute("""CREATE TABLE IF NOT EXISTS model_policy_evidence (
                evidence_id TEXT PRIMARY KEY, evidence_type TEXT NOT NULL,
                source_ref TEXT NOT NULL, observed_at TEXT NOT NULL,
                snapshot_sha256 TEXT NOT NULL UNIQUE, snapshot_bytes BLOB NOT NULL,
                metadata_json TEXT NOT NULL, created_by TEXT NOT NULL, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_model_policy_evidence_update
                BEFORE UPDATE ON model_policy_evidence
                BEGIN SELECT RAISE(ABORT, 'model policy evidence is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_model_policy_evidence_delete
                BEFORE DELETE ON model_policy_evidence
                BEGIN SELECT RAISE(ABORT, 'model policy evidence is append-only'); END""")

    def _verify_owner_session_in_transaction(self, db, owner_sessions, owner_session) -> None:
        """Bind the Owner session check to the archive read/write transaction."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and model evidence archive must share one database")
        identity = owner_sessions.verify(owner_session, _connection=db)
        if identity.owner_id != self.owner_id:
            raise PermissionError("Authenticated session is not the canonical model archive Owner")

    def record_probe(self, *, owner_id: str, probe_name: str,
                     result: dict[str, Any], owner_sessions=None, owner_session: str | None = None) -> dict[str, Any]:
        if owner_id != self.owner_id:
            raise PermissionError("Canonical Owner identity required to archive model evidence")
        if not isinstance(probe_name, str) or probe_name not in {"openrouter_public_catalog", "ollama_local"}:
            raise ValueError("Unsupported model evidence probe")
        if not isinstance(result, dict):
            raise ValueError("Probe result must be an object")
        encoded = result.get("snapshot_content_b64")
        digest = result.get("snapshot_sha256")
        source = result.get("source")
        observed_at = result.get("observed_at")
        if not isinstance(encoded, str) or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("Probe snapshot is missing its content or SHA-256 digest")
        if probe_name == "openrouter_public_catalog" and source != OpenRouterPublicCatalogProbe.ENDPOINT:
            raise ValueError("OpenRouter probe source must match the fixed public catalog endpoint")
        if probe_name == "ollama_local" and source != (
                LocalOllamaProbe.BASE_URL + "/api/tags + /api/version"):
            raise ValueError("Local probe source must match the fixed Ollama loopback endpoint")
        if (not isinstance(observed_at, str) or not observed_at.strip()
                or len(observed_at) > 64 or any(ord(char) < 32 for char in observed_at)):
            raise ValueError("Probe observation timestamp is required and must be bounded")
        try:
            observed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("Probe observation timestamp must be ISO-8601") from exc
        if observed.tzinfo is None or (datetime.now(timezone.utc) - observed.astimezone(timezone.utc)).total_seconds() < -300:
            raise ValueError("Probe observation timestamp must be timezone-aware and not future-dated")
        if len(encoded) > 699052:
            raise ValueError("Archived probe snapshot exceeds its encoded size limit")
        try:
            raw = base64.b64decode(encoded, validate=True)
        except Exception as exc:
            raise ValueError("Probe snapshot encoding is invalid") from exc
        if not raw or len(raw) > 512 * 1024:
            raise ValueError("Archived probe snapshot must be between 1 byte and 512 KiB")
        actual = hashlib.sha256(raw).hexdigest()
        if actual != digest:
            raise ValueError("Probe snapshot digest does not match archived bytes")
        metadata = _probe_metadata(result)
        evidence_id = str(uuid.uuid4())
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if owner_sessions is not None or owner_session is not None:
                self._verify_owner_session_in_transaction(db, owner_sessions, owner_session)
            prior = db.execute("SELECT evidence_id,probe_name,source FROM model_probe_evidence WHERE snapshot_sha256=?",
                               (digest,)).fetchone()
            if prior:
                if prior[1] != probe_name or prior[2] != source:
                    raise ValueError("Identical snapshot bytes were already archived under a different source")
                return {"evidence_id": prior[0], "snapshot_sha256": digest,
                        "evidence_ref": "sha256:" + digest, "idempotent": True}
            db.execute("""INSERT INTO model_probe_evidence
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (evidence_id, probe_name, source, observed_at, digest, raw,
                 json.dumps(metadata, sort_keys=True), owner_id, utc_now()))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain="models", event_type="model.probe_snapshot_archived",
                aggregate_id=evidence_id, correlation_id=evidence_id,
                payload={"probe_name": probe_name, "source": source, "snapshot_sha256": digest,
                         "snapshot_bytes": len(raw)})
        return {"evidence_id": evidence_id, "snapshot_sha256": digest,
                "evidence_ref": "sha256:" + digest, "idempotent": False}


    def record_policy_evidence(self, *, owner_id: str, evidence_type: str,
                               source_ref: str, observed_at: str,
                               snapshot_content_b64: str,
                               metadata: dict[str, Any] | None = None,
                               owner_sessions=None, owner_session: str | None = None) -> dict[str, Any]:
        """Archive Owner-supplied terms/quota/benchmark/routing evidence immutably."""
        if owner_id != self.owner_id:
            raise PermissionError("Canonical Owner identity required to archive model policy evidence")
        if not isinstance(evidence_type, str) or evidence_type not in {
                "terms", "quota", "benchmark", "region", "local_host"}:
            raise ValueError("Unsupported model policy evidence type")
        if not isinstance(source_ref, str) or not source_ref.strip() or len(source_ref) > 2048:
            raise ValueError("A bounded evidence source reference is required")
        if any(ord(char) < 33 for char in source_ref):
            raise ValueError("Evidence source reference contains invalid whitespace")
        try:
            parsed = urlsplit(source_ref)
            hostname = parsed.hostname
            _ = parsed.port
        except ValueError as exc:
            raise ValueError("Evidence source reference is malformed") from exc
        if evidence_type == "local_host":
            if (parsed.scheme != "local" or not hostname or parsed.username is not None
                    or parsed.password is not None or parsed.query or parsed.fragment):
                raise ValueError("Local host evidence must use a credential-free local:// reference")
        elif (parsed.scheme != "https" or not hostname or parsed.username is not None
              or parsed.password is not None or parsed.query or parsed.fragment):
            raise ValueError("Remote policy evidence must use a credential-free HTTPS source")
        if (not isinstance(observed_at, str) or not observed_at.strip()
                or len(observed_at) > 64 or any(ord(char) < 32 for char in observed_at)):
            raise ValueError("Evidence observation timestamp is required and must be bounded")
        try:
            observed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Evidence timestamp must be ISO-8601") from None
        if observed.tzinfo is None or (datetime.now(timezone.utc) - observed.astimezone(timezone.utc)).total_seconds() < -300:
            raise ValueError("Evidence timestamp must be timezone-aware and not future-dated")
        if not isinstance(snapshot_content_b64, str):
            raise ValueError("Evidence snapshot must be base64 text")
        if len(snapshot_content_b64) > 699052:
            raise ValueError("Evidence snapshot exceeds its encoded size limit")
        try:
            raw = base64.b64decode(snapshot_content_b64, validate=True)
        except Exception:
            raise ValueError("Evidence snapshot base64 is invalid") from None
        if not raw or len(raw) > 512 * 1024:
            raise ValueError("Evidence snapshot must be between 1 byte and 512 KiB")
        metadata = _bounded_evidence_metadata(metadata)
        if (self.encryption_provider is None
                or not callable(getattr(self.encryption_provider, "encrypt", None))
                or not callable(getattr(self.encryption_provider, "decrypt", None))):
            raise ProbeUnavailable("Policy evidence archival requires an approved bidirectional encryption provider")
        try:
            ciphertext = self.encryption_provider.encrypt(raw)
        except Exception as exc:
            raise ProbeUnavailable("Policy evidence encryption failed") from exc
        if (not isinstance(ciphertext, bytes) or not ciphertext or ciphertext == raw
                or len(ciphertext) > 1024 * 1024):
            raise ProbeUnavailable("Policy evidence encryption provider returned invalid ciphertext")
        digest = hashlib.sha256(raw).hexdigest()
        evidence_id = str(uuid.uuid4())
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if owner_sessions is not None or owner_session is not None:
                self._verify_owner_session_in_transaction(db, owner_sessions, owner_session)
            prior = db.execute("SELECT evidence_id,evidence_type,source_ref FROM model_policy_evidence WHERE snapshot_sha256=?",
                               (digest,)).fetchone()
            if prior:
                if prior[1] != evidence_type or prior[2] != source_ref:
                    raise ValueError("Identical evidence bytes were archived under a different source/type")
                return {"evidence_id": prior[0], "snapshot_sha256": digest,
                        "evidence_ref": "sha256:" + digest, "idempotent": True}
            db.execute("""INSERT INTO model_policy_evidence VALUES(?,?,?,?,?,?,?,?,?)""",
                (evidence_id, evidence_type, source_ref, observed_at, digest, ciphertext,
                 canonical_json(metadata or {}), owner_id, utc_now()))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain="models", event_type="model.policy_evidence_archived",
                aggregate_id=evidence_id, correlation_id=evidence_id,
                payload={"evidence_type": evidence_type, "source_ref": source_ref,
                         "snapshot_sha256": digest, "snapshot_bytes": len(raw)})
        return {"evidence_id": evidence_id, "snapshot_sha256": digest,
                "evidence_ref": "sha256:" + digest, "idempotent": False}

    def verify_reference(self, *, reference: str, digest: str) -> bool:
        """Return true only when the exact digest/source is present in immutable archive."""
        if (not isinstance(reference, str) or not isinstance(digest, str)
                or not re.fullmatch(r"[0-9a-f]{64}", digest)):
            return False
        with closing(sqlite3.connect(self.database)) as db, db:
            if reference == "sha256:" + digest:
                probe = db.execute("""SELECT snapshot_bytes,snapshot_sha256 FROM model_probe_evidence
                    WHERE snapshot_sha256=?""", (digest,)).fetchone()
                policy = None if probe else db.execute("""SELECT snapshot_bytes,snapshot_sha256
                    FROM model_policy_evidence WHERE snapshot_sha256=?""", (digest,)).fetchone()
            else:
                probe = None
                policy = db.execute("""SELECT snapshot_bytes,snapshot_sha256 FROM model_policy_evidence
                    WHERE source_ref=? AND snapshot_sha256=?""", (reference, digest)).fetchone()
            if probe:
                raw = bytes(probe[0])
                return (0 < len(raw) <= 512 * 1024
                        and hashlib.sha256(raw).hexdigest() == probe[1] == digest)
            if policy and self.encryption_provider is not None:
                try:
                    ciphertext = bytes(policy[0])
                    if not ciphertext or len(ciphertext) > 1024 * 1024:
                        return False
                    plaintext = self.encryption_provider.decrypt(ciphertext)
                except Exception:
                    return False
                return (isinstance(plaintext, bytes) and 0 < len(plaintext) <= 512 * 1024
                        and hashlib.sha256(plaintext).hexdigest() == policy[1] == digest)
            return False

    def list_policy_evidence(self, *, owner_id: str, evidence_type: str | None = None,
                             limit: int = 100, owner_sessions=None,
                             owner_session: str | None = None) -> list[dict[str, Any]]:
        """Owner-only metadata inventory; ciphertext/content is never returned here."""
        if owner_id != self.owner_id:
            raise PermissionError("Canonical Owner identity required to list model policy evidence")
        if evidence_type is not None and (not isinstance(evidence_type, str)
                or evidence_type not in {"terms", "quota", "benchmark", "region", "local_host"}):
            raise ValueError("Unsupported model policy evidence type")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("Evidence limit must be between 1 and 500")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            if owner_sessions is not None or owner_session is not None:
                self._verify_owner_session_in_transaction(db, owner_sessions, owner_session)
            db.row_factory = sqlite3.Row
            if evidence_type is None:
                rows = db.execute("""SELECT evidence_id,evidence_type,source_ref,observed_at,
                    snapshot_sha256,length(snapshot_bytes) AS snapshot_bytes,metadata_json,created_at
                    FROM model_policy_evidence ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
            else:
                rows = db.execute("""SELECT evidence_id,evidence_type,source_ref,observed_at,
                    snapshot_sha256,length(snapshot_bytes) AS snapshot_bytes,metadata_json,created_at
                    FROM model_policy_evidence WHERE evidence_type=? ORDER BY created_at DESC LIMIT ?""",
                    (evidence_type, limit)).fetchall()
        projected = []
        for row in rows:
            item = dict(row)
            try:
                metadata = _bounded_evidence_metadata(json.loads(item.pop("metadata_json")))
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ProbeUnavailable("Archived policy evidence metadata is invalid") from exc
            item["metadata"] = metadata
            projected.append(item)
        return projected

    def get_policy_evidence(self, *, owner_id: str, evidence_id: str,
                            owner_sessions=None, owner_session: str | None = None) -> dict[str, Any]:
        if owner_id != self.owner_id:
            raise PermissionError("Canonical Owner identity required to read model policy evidence")
        if not isinstance(evidence_id, str) or not evidence_id.strip() or len(evidence_id) > 64:
            raise ValueError("A bounded evidence ID is required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            if owner_sessions is not None or owner_session is not None:
                self._verify_owner_session_in_transaction(db, owner_sessions, owner_session)
            row = db.execute("SELECT * FROM model_policy_evidence WHERE evidence_id=?",
                             (evidence_id,)).fetchone()
            if row is None:
                raise KeyError(evidence_id)
            ciphertext = bytes(row["snapshot_bytes"])
            if not ciphertext or len(ciphertext) > 1024 * 1024:
                raise ProbeUnavailable("Archived policy evidence exceeds its integrity bounds")
            if self.encryption_provider is None:
                raise ProbeUnavailable("Model policy evidence encryption provider is unavailable")
            try:
                raw = self.encryption_provider.decrypt(ciphertext)
            except Exception as exc:
                raise ProbeUnavailable("Archived model policy evidence cannot be decrypted") from exc
            if (not isinstance(raw, bytes) or not raw or len(raw) > 512 * 1024
                    or hashlib.sha256(raw).hexdigest() != row["snapshot_sha256"]):
                raise ProbeUnavailable("Archived model policy evidence failed integrity verification")
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain="models", event_type="model.policy_evidence_read",
                aggregate_id=evidence_id, correlation_id=evidence_id,
                payload={"evidence_type": row["evidence_type"],
                         "snapshot_sha256": row["snapshot_sha256"]})
            try:
                metadata = _bounded_evidence_metadata(json.loads(row["metadata_json"]))
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ProbeUnavailable("Archived policy evidence metadata is invalid") from exc
            return {"evidence_id": row["evidence_id"], "evidence_type": row["evidence_type"],
                    "source_ref": row["source_ref"], "observed_at": row["observed_at"],
                    "snapshot_sha256": row["snapshot_sha256"],
                    "snapshot_content_b64": base64.b64encode(raw).decode("ascii"),
                    "metadata": metadata}

    def list_evidence(self, *, owner_id: str, limit: int = 100, owner_sessions=None,
                       owner_session: str | None = None) -> list[dict[str, Any]]:
        if owner_id != self.owner_id:
            raise PermissionError("Canonical Owner identity required to list model evidence")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("Evidence limit must be between 1 and 500")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            if owner_sessions is not None or owner_session is not None:
                self._verify_owner_session_in_transaction(db, owner_sessions, owner_session)
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT evidence_id,probe_name,source,observed_at,
                snapshot_sha256,length(snapshot_bytes) AS snapshot_bytes,metadata_json,created_at
                FROM model_probe_evidence ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
        projected = []
        for row in rows:
            item = dict(row)
            try:
                metadata = json.loads(item.pop("metadata_json"))
                item["metadata"] = _probe_metadata(metadata)
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ProbeUnavailable("Archived model evidence metadata is invalid") from exc
            projected.append(item)
        return projected

    def get_snapshot(self, *, owner_id: str, evidence_id: str,
                     owner_sessions=None, owner_session: str | None = None) -> dict[str, Any]:
        if owner_id != self.owner_id:
            raise PermissionError("Canonical Owner identity required to read model evidence")
        if not isinstance(evidence_id, str) or not evidence_id.strip() or len(evidence_id) > 64:
            raise ValueError("A bounded evidence ID is required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            if owner_sessions is not None or owner_session is not None:
                self._verify_owner_session_in_transaction(db, owner_sessions, owner_session)
            row = db.execute("""SELECT evidence_id,probe_name,source,observed_at,
                snapshot_sha256,snapshot_bytes,metadata_json FROM model_probe_evidence
                WHERE evidence_id=?""", (evidence_id,)).fetchone()
            if row is None:
                raise KeyError(evidence_id)
            raw = bytes(row["snapshot_bytes"])
            if not raw or len(raw) > 512 * 1024:
                raise ProbeUnavailable("Archived model evidence exceeds its integrity bounds")
            if hashlib.sha256(raw).hexdigest() != row["snapshot_sha256"]:
                raise ProbeUnavailable("Archived model evidence failed its integrity check")
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain="models", event_type="model.probe_snapshot_read",
                aggregate_id=evidence_id, correlation_id=evidence_id,
                payload={"snapshot_sha256": row["snapshot_sha256"]})
            try:
                metadata = _probe_metadata(json.loads(row["metadata_json"]))
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ProbeUnavailable("Archived model evidence metadata is invalid") from exc
            return {"evidence_id": row["evidence_id"], "probe_name": row["probe_name"],
                    "source": row["source"], "observed_at": row["observed_at"],
                    "snapshot_sha256": row["snapshot_sha256"],
                    "snapshot_content_b64": base64.b64encode(raw).decode("ascii"),
                    "metadata": metadata}

