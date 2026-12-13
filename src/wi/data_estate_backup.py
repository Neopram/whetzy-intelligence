"""Pure contracts for a future WI multi-store backup set.

This module deliberately performs no filesystem, SQLite, network, encryption,
scheduling, pause/resume, backup, restore, or provider operation. It only
constructs a plan and validates a supplied manifest.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Mapping

BACKUP_SET_FORMAT = "WI_DATA_ESTATE_BACKUP_SET_V1"
STORE_PATHS = {
    "WI-OPS": "wi.sqlite3",
    "FOUNDER-PERSONAL": "founder_personal/founder_personal.sqlite3",
    "AQIL-MARKET-DATA": "institutional_research/aqil_market_data.sqlite3",
}
ARTIFACT_ROOTS = {
    "WI-OPS-PROTECTED-ARTIFACTS": {
        "path": "protected-artifacts",
        "capture_mode": "COPY",
        "parent_root_id": None,
    },
    "SKILL-CANDIDATE-ARTIFACTS": {
        "path": "skill-candidate-artifacts",
        "capture_mode": "COPY",
        "parent_root_id": None,
    },
    "FOUNDER-PERSONAL-ARTIFACTS": {
        "path": "founder_personal/artifacts",
        "capture_mode": "COPY",
        "parent_root_id": None,
    },
    "FINANCIAL-BACKUP-MANIFESTS": {
        "path": "protected-artifacts/financial-backup-manifests",
        "capture_mode": "INCLUDED_IN_PARENT",
        "parent_root_id": "WI-OPS-PROTECTED-ARTIFACTS",
    },
}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_GIT_SHA = re.compile(r"^[0-9a-f]{40}$")


def build_backup_set_plan(data_dir: str | Path) -> dict[str, Any]:
    """Return expected paths and hard preconditions; never touches the paths."""
    root = Path(os.path.abspath(os.path.expanduser(str(data_dir))))
    stores = [
        {"store_id": store_id, "source_path": str(root / relative)}
        for store_id, relative in STORE_PATHS.items()
    ]
    artifact_roots = [
        {
            "root_id": root_id,
            "source_path": str(root / spec["path"]),
            "capture_mode": spec["capture_mode"],
            "parent_root_id": spec["parent_root_id"],
        }
        for root_id, spec in ARTIFACT_ROOTS.items()
    ]
    return {
        "format": BACKUP_SET_FORMAT,
        "plan_status": "DESIGN_ONLY_NOT_EXECUTABLE",
        "filesystem_accessed": False,
        "database_opened": False,
        "stores": stores,
        "artifact_roots": artifact_roots,
        "required_preconditions": [
            "Owner-approved maintenance/quiescence protocol covers every writer in all three stores and all copied artifact roots",
            "All writers acknowledge quiescence before the first snapshot and remain quiesced until every store and root is captured",
            "Each SQLite copy uses the online backup API and is independently integrity/FK/domain checked",
            "Nested financial-backup-manifests is inventoried once through WI-OPS-PROTECTED-ARTIFACTS, not copied twice",
            "Each copied file is content-hashed and the root inventory is deterministically hashed",
            "The complete set manifest is signed and stored outside the source and backup failure domains",
            "Encryption key custody, key version, retention, access review and off-host receipt are evidenced",
        ],
        "blocked_reasons": [
            "No global quiescence adapter is implemented",
            "No all-store backup executor is implemented",
            "No approved off-host destination or independent signing service is configured",
            "No complete per-store schema contract registry exists",
        ],
        "execution_authorized": False,
    }


def validate_backup_set_manifest(manifest: Mapping[str, Any]) -> list[str]:
    """Validate manifest structure and evidence claims without opening any resource."""
    errors: list[str] = []

    def require(condition: bool, message: str) -> None:
        if not condition:
            errors.append(message)

    require(isinstance(manifest, Mapping), "manifest must be an object")
    if not isinstance(manifest, Mapping):
        return errors
    require(manifest.get("format") == BACKUP_SET_FORMAT, "unsupported manifest format")
    require(isinstance(manifest.get("backup_set_id"), str) and bool(manifest.get("backup_set_id", "").strip()),
            "backup_set_id is required")
    require(bool(_GIT_SHA.fullmatch(str(manifest.get("code_sha", "")))), "code_sha must be a full lowercase Git SHA")
    require(isinstance(manifest.get("source_host_id"), str) and bool(manifest.get("source_host_id", "").strip()),
            "source_host_id is required")
    for field in ("capture_started_at", "capture_completed_at"):
        require(isinstance(manifest.get(field), str) and bool(manifest.get(field, "").strip()),
                f"{field} is required")

    stores = manifest.get("stores")
    require(isinstance(stores, list), "stores must be an array")
    if isinstance(stores, list):
        ids = [x.get("store_id") for x in stores if isinstance(x, Mapping)]
        require(len(stores) == len(STORE_PATHS) and all(isinstance(value, str) for value in ids)
                and set(ids) == set(STORE_PATHS),
                "stores must contain exactly WI-OPS, FOUNDER-PERSONAL and AQIL-MARKET-DATA")
        for item in stores:
            if not isinstance(item, Mapping):
                errors.append("each store entry must be an object")
                continue
            sid = item.get("store_id", "<unknown>")
            require(bool(_SHA256.fullmatch(str(item.get("sha256", "")))), f"{sid}: sha256 is invalid")
            require(isinstance(item.get("bytes"), int) and not isinstance(item.get("bytes"), bool)
                    and item.get("bytes", -1) >= 0, f"{sid}: bytes must be a non-negative integer")
            require(item.get("integrity_check") == "ok", f"{sid}: integrity_check must be ok")
            require(item.get("foreign_key_errors") == 0, f"{sid}: foreign_key_errors must be zero")
            require(isinstance(item.get("schema_contract_id"), str) and bool(item.get("schema_contract_id", "").strip()),
                    f"{sid}: schema_contract_id is required; do not infer one from PRAGMA user_version")
            require(isinstance(item.get("captured_at"), str) and bool(item.get("captured_at", "").strip()),
                    f"{sid}: captured_at is required")
            require(isinstance(item.get("backup_ref"), str) and bool(item.get("backup_ref", "").strip()),
                    f"{sid}: backup_ref is required")
            require(isinstance(item.get("domain_checks"), list), f"{sid}: domain_checks must be an array")

    roots = manifest.get("artifact_roots")
    require(isinstance(roots, list), "artifact_roots must be an array")
    if isinstance(roots, list):
        ids = [x.get("root_id") for x in roots if isinstance(x, Mapping)]
        require(len(roots) == len(ARTIFACT_ROOTS) and all(isinstance(value, str) for value in ids)
                and set(ids) == set(ARTIFACT_ROOTS),
                "artifact_roots must contain exactly the four declared WI roots")
        for item in roots:
            if not isinstance(item, Mapping):
                errors.append("each artifact root entry must be an object")
                continue
            rid = item.get("root_id", "<unknown>")
            spec = ARTIFACT_ROOTS.get(rid) if isinstance(rid, str) else None
            if spec:
                require(item.get("capture_mode") == spec["capture_mode"], f"{rid}: capture_mode mismatch")
                require(item.get("parent_root_id") == spec["parent_root_id"], f"{rid}: parent_root_id mismatch")
            if item.get("capture_mode") == "COPY":
                require(bool(_SHA256.fullmatch(str(item.get("inventory_sha256", "")))),
                        f"{rid}: inventory_sha256 is invalid")
                require(isinstance(item.get("file_count"), int) and not isinstance(item.get("file_count"), bool)
                        and item.get("file_count", -1) >= 0, f"{rid}: file_count must be non-negative")
                require(isinstance(item.get("total_bytes"), int) and not isinstance(item.get("total_bytes"), bool)
                        and item.get("total_bytes", -1) >= 0, f"{rid}: total_bytes must be non-negative")

    consistency = manifest.get("consistency")
    require(isinstance(consistency, Mapping), "consistency evidence is required")
    if isinstance(consistency, Mapping):
        mode = consistency.get("mode")
        require(mode in ("QUIESCED", "BEST_EFFORT"), "consistency.mode must be QUIESCED or BEST_EFFORT")
        if mode == "QUIESCED":
            required_scopes = {"WI-OPS", "FOUNDER-PERSONAL", "AQIL-MARKET-DATA", "ARTIFACT_WRITERS"}
            scopes = consistency.get("writer_scopes")
            require(isinstance(scopes, list) and all(isinstance(scope, str) for scope in scopes)
                    and set(scopes) == required_scopes,
                    "QUIESCED requires acknowledgements for every store and artifact writer scope")
            require(bool(consistency.get("protocol_id")), "QUIESCED requires protocol_id")
            require(bool(consistency.get("owner_approval_ref")), "QUIESCED requires Owner approval reference")
            require(bool(consistency.get("quiescence_evidence_ref")), "QUIESCED requires evidence reference")
            require(bool(consistency.get("released_at")), "QUIESCED requires release timestamp after capture")
        elif mode == "BEST_EFFORT":
            require(bool(consistency.get("consistency_warning")),
                    "BEST_EFFORT requires an explicit warning; it is not an atomic recovery point")

    retention = manifest.get("retention")
    require(isinstance(retention, Mapping), "retention contract is required")
    if isinstance(retention, Mapping):
        for field in ("policy_id", "retention_class", "legal_hold_check_ref",
                      "access_review_ref", "encryption_key_version_ref"):
            require(bool(retention.get(field)), f"retention.{field} is required")

    attestation = manifest.get("attestation")
    require(isinstance(attestation, Mapping), "attestation is required")
    if isinstance(attestation, Mapping):
        require(bool(attestation.get("signature_algorithm")), "signature_algorithm is required")
        require(bool(attestation.get("signing_key_id")), "signing_key_id is required")
        require(bool(attestation.get("signature_ref")), "signature_ref is required; never place key material in manifest")
        require(bool(attestation.get("off_host_receipt_ref")), "off_host_receipt_ref is required")
        require(attestation.get("stored_outside_source_failure_domain") is True,
                "manifest must be stored outside the source failure domain")
        require(attestation.get("stored_outside_backup_failure_domain") is True,
                "manifest must be stored outside the backup failure domain")

    return errors
