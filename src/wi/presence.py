"""Versioned event producer for agent presence and office-location projections.

Callers must authenticate the runtime session before invoking this service. This module
validates the event contract and records it; it is not itself an authentication mechanism.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .ledger import EventLedger

ALLOWED_PRESENCE = {
    "WORKING", "RESEARCHING", "REVIEWING", "IN_MEETING",
    "WAITING", "BLOCKED", "IDLE", "RECREATION", "OFFLINE",
}


class PresenceService:
    """Validate and append explicit agent-location events for the virtual office."""

    def __init__(self, ledger: EventLedger, layout_path: str | Path | None = None):
        self.ledger = ledger
        self.layout_path = Path(layout_path) if layout_path else (
            Path(__file__).resolve().parents[2] / "config" / "office_layout.json"
        )

    def _layout(self) -> dict[str, Any]:
        """Load the current floor registry; invalid configuration fails closed."""
        layout = json.loads(self.layout_path.read_text(encoding="utf-8"))
        if layout.get("schema_version") != "1.0.0" or not isinstance(layout.get("floors"), dict):
            raise ValueError("Unsupported office layout schema")
        return layout

    def record(self, *, agent_id: str, runtime_version: str, session_ref: str,
               floor_id: str, location_id: str, status: str,
               mission_id: str | None = None) -> dict[str, Any]:
        """Append a validated presence event from an already-authenticated runtime.

        session_ref is an opaque audit reference, never a bearer token or secret. The
        caller must establish session identity before this method is invoked.
        """
        for value, label in ((agent_id, "agent_id"), (runtime_version, "runtime_version"),
                             (session_ref, "session_ref"), (floor_id, "floor_id"),
                             (location_id, "location_id")):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{label} is required")
        if runtime_version.strip().lower() in {"unknown", "unassigned"}:
            raise ValueError("A concrete runtime version is required for presence events")
        if status not in ALLOWED_PRESENCE:
            raise ValueError("Unsupported presence status")
        if mission_id is not None and (not isinstance(mission_id, str) or not mission_id.strip()):
            raise ValueError("mission_id must be null or a non-empty string")
        layout = self._layout()
        floor = layout["floors"].get(floor_id)
        if floor is None or location_id not in {room["id"] for room in floor.get("rooms", [])}:
            raise ValueError("Presence location must reference a configured room on the selected floor")
        event = self.ledger.append(
            actor_id=agent_id, actor_version=runtime_version, domain=floor_id,
            event_type="agent.location.changed", aggregate_id=agent_id,
            correlation_id=mission_id or agent_id,
            payload={"schema_version": "1.0.0", "floor_id": floor_id,
                     "location_id": location_id, "status": status, "mission_id": mission_id,
                     "session_ref": session_ref},
        )
        return {"agent_id": agent_id, "floor_id": floor_id, "location_id": location_id,
                "status": status, "mission_id": mission_id, "event_id": event.event_id,
                "timestamp_utc": event.timestamp_utc}
