"""Idempotent, authority-safe bootstrap of the descriptive agent roster."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .ledger import EventLedger
from .profiles import ProfileStore


UNASSIGNED_RUNTIME_VERSION = "unassigned"
_IDENTITY_KEYS = {
    "agent_id",
    "display_name",
    "department",
    "role",
    "runtime_version",
    "profile_version",
    "declared_style",
    "observed_dimensions",
}


def _validate_roster(roster: Any) -> list[dict[str, Any]]:
    if not isinstance(roster, list):
        raise ValueError("Agent roster must be a JSON array")
    seen: set[str] = set()
    required = ("agent_id", "display_name", "department", "role", "runtime_version")
    for index, item in enumerate(roster):
        if not isinstance(item, dict):
            raise ValueError(f"Agent roster item {index} must be an object")
        for key in required:
            value = item.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Agent roster item {index} requires non-empty {key}")
        agent_id = item["agent_id"]
        if agent_id in seen:
            raise ValueError(f"Duplicate agent_id in roster: {agent_id}")
        seen.add(agent_id)
        if item["runtime_version"] != UNASSIGNED_RUNTIME_VERSION:
            raise PermissionError(
                "Roster bootstrap cannot assign runtime versions; "
                "use the authenticated, approval-bound profile assignment flow"
            )
        style = item.get("declared_style", {})
        if not isinstance(style, dict) or any(
            not isinstance(key, str) or not isinstance(value, str)
            for key, value in style.items()
        ):
            raise ValueError(f"Declared style for {agent_id} must be a string map")
    return roster


def _descriptive_metadata(item: dict[str, Any]) -> dict[str, Any]:
    """Project descriptive roster fields without importing authority labels."""
    metadata = {
        key: value
        for key, value in item.items()
        if key not in _IDENTITY_KEYS and key != "clearance"
    }
    # This field is a proposed career-state description, not a permission source.
    # Drop its reserved key rather than weakening ProfileStore's metadata policy.
    career_seed = metadata.get("career_seed")
    if isinstance(career_seed, dict) and "permissions" in career_seed:
        career_seed = dict(career_seed)
        career_seed.pop("permissions", None)
        metadata["career_seed"] = career_seed
    return metadata


def bootstrap_agents(
    database: str | Path,
    ledger: EventLedger,
    registry_path: str | Path | None = None,
    *,
    owner_sessions: Any = None,
    owner_token: str | None = None,
) -> dict[str, Any]:
    """Create dormant profiles; existing metadata changes require an FGT session."""
    path = (
        Path(registry_path)
        if registry_path
        else Path(__file__).resolve().parents[2] / "config" / "agents.json"
    )
    roster = _validate_roster(json.loads(path.read_text(encoding="utf-8")))
    store = ProfileStore(database, ledger, owner_sessions=owner_sessions)
    created: list[str] = []
    existing: list[str] = []

    for item in roster:
        agent_id = item["agent_id"]
        metadata = _descriptive_metadata(item)
        style = item.get("declared_style", {})
        try:
            profile = store.get(agent_id)
        except KeyError:
            store.create(
                agent_id=agent_id,
                display_name=item["display_name"],
                department=item["department"],
                role=item["role"],
                runtime_version=UNASSIGNED_RUNTIME_VERSION,
                declared_style=style,
                metadata=metadata,
            )
            created.append(agent_id)
            continue

        immutable_identity = (
            profile.display_name,
            profile.department,
            profile.role,
            profile.declared_style,
        )
        roster_identity = (
            item["display_name"],
            item["department"],
            item["role"],
            style,
        )
        if immutable_identity != roster_identity:
            raise ValueError(
                f"Immutable profile identity/style differs from roster: {agent_id}"
            )

        # The roster sentinel never downgrades a separately assigned runtime.
        if profile.metadata != metadata:
            if owner_token is None:
                raise PermissionError(
                    f"Roster metadata changed for {agent_id}; an FGT Owner session is required"
                )
            store.set_metadata_authenticated(
                agent_id=agent_id,
                metadata=metadata,
                owner_token=owner_token,
            )
        existing.append(agent_id)

    return {"created": created, "existing": existing, "total": len(roster)}
