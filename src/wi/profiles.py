"""Versioned agent profiles with explicit unknowns and provenance."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from .ledger import EventLedger

PROFILE_DIMENSIONS = (
    "epistemic_humility", "calibration", "curiosity", "persistence", "risk_sensitivity",
    "creativity", "conscientiousness", "collaboration", "dissent_willingness",
    "communication_directness", "abstraction_preference", "response_to_correction",
    "context_switch_tolerance",
)

@dataclass(frozen=True)
class AgentProfile:
    agent_id: str
    display_name: str
    department: str
    role: str
    runtime_version: str
    profile_version: int
    declared_style: dict[str, str]
    observed_dimensions: dict[str, dict[str, Any]]
    metadata: dict[str, Any]
    metadata_version: int

class ProfileStore:
    def __init__(self, database: str | Path, ledger: EventLedger):
        self.database = str(database)
        self.ledger = ledger
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS agent_profiles (
                agent_id TEXT NOT NULL, profile_version INTEGER NOT NULL,
                display_name TEXT NOT NULL, department TEXT NOT NULL, role TEXT NOT NULL,
                runtime_version TEXT NOT NULL, declared_style TEXT NOT NULL,
                observed_dimensions TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY(agent_id, profile_version))""")
            db.execute("""CREATE TABLE IF NOT EXISTS agent_profile_metadata(
                agent_id TEXT NOT NULL, metadata_version INTEGER NOT NULL,
                metadata_json TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY(agent_id, metadata_version))""")

    def create(self, *, agent_id: str, display_name: str, department: str, role: str,
               runtime_version: str, declared_style: dict[str, str] | None = None,
               metadata: dict[str, Any] | None = None) -> AgentProfile:
        if not all(x.strip() for x in (agent_id, display_name, department, role, runtime_version)):
            raise ValueError("Profile identity fields must be non-empty")
        style = declared_style or {}
        metadata = metadata or {}
        if not isinstance(metadata, dict):
            raise ValueError("Profile metadata must be an object")
        metadata_json = json.dumps(metadata, sort_keys=True)
        observed = {key: {"value": None, "status": "UNKNOWN", "sample_size": 0,
                          "confidence": None, "source_event_ids": []} for key in PROFILE_DIMENSIONS}
        with sqlite3.connect(self.database) as db:
            exists = db.execute("SELECT 1 FROM agent_profiles WHERE agent_id=?", (agent_id,)).fetchone()
            if exists:
                raise ValueError(f"Agent already exists: {agent_id}")
            db.execute("INSERT INTO agent_profiles VALUES (?,1,?,?,?,?,?,?,?)",
                       (agent_id, display_name, department, role, runtime_version,
                        json.dumps(style, sort_keys=True), json.dumps(observed, sort_keys=True), "pending"))
        event = self.ledger.append(actor_id="WI", actor_version="core", domain=department,
            event_type="agent.profile.created", aggregate_id=agent_id, correlation_id=agent_id,
            payload={"display_name": display_name, "role": role, "runtime_version": runtime_version})
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_profiles SET created_at=? WHERE agent_id=? AND profile_version=1",
                       (event.timestamp_utc, agent_id))
            if metadata:
                db.execute("INSERT INTO agent_profile_metadata VALUES(?,1,?,?)",
                           (agent_id, metadata_json, event.timestamp_utc))
        if metadata:
            self.ledger.append(actor_id="WI", actor_version="core", domain=department,
                event_type="agent.profile_metadata.created", aggregate_id=agent_id,
                correlation_id=agent_id, payload={"metadata_version": 1,
                    "metadata_keys": sorted(metadata.keys())})
        return self.get(agent_id)

    def get(self, agent_id: str) -> AgentProfile:
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM agent_profiles WHERE agent_id=? ORDER BY profile_version DESC LIMIT 1",
                             (agent_id,)).fetchone()
        if row is None:
            raise KeyError(agent_id)
        with sqlite3.connect(self.database) as db:
            metadata_row = db.execute("""SELECT metadata_version,metadata_json
                FROM agent_profile_metadata WHERE agent_id=?
                ORDER BY metadata_version DESC LIMIT 1""", (agent_id,)).fetchone()
        metadata_version = metadata_row[0] if metadata_row else 0
        metadata = json.loads(metadata_row[1]) if metadata_row else {}
        return AgentProfile(row["agent_id"], row["display_name"], row["department"], row["role"],
            row["runtime_version"], row["profile_version"], json.loads(row["declared_style"]),
            json.loads(row["observed_dimensions"]), metadata, metadata_version)

    def set_metadata(self, *, agent_id: str, metadata: dict[str, Any],
                     actor_id: str = "WI") -> AgentProfile:
        """Append a new metadata version without rewriting identity or skill evidence."""
        if not isinstance(metadata, dict):
            raise ValueError("Profile metadata must be an object")
        metadata_json = json.dumps(metadata, sort_keys=True)
        current = self.get(agent_id)
        if current.metadata == metadata:
            return current
        next_version = current.metadata_version + 1
        event = self.ledger.append(actor_id=actor_id, actor_version="core",
            domain=current.department, event_type="agent.profile_metadata.updated",
            aggregate_id=agent_id, correlation_id=agent_id,
            payload={"metadata_version": next_version, "metadata_keys": sorted(metadata.keys())})
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO agent_profile_metadata VALUES(?,?,?,?)",
                       (agent_id, next_version, metadata_json, event.timestamp_utc))
        return self.get(agent_id)

    def assign_runtime_version(self, *, agent_id: str, expected_runtime_version: str,
                               new_runtime_version: str, actor_id: str, owner_id: str,
                               approval_ref: str) -> AgentProfile:
        """Owner-authorized immutable profile version change; never activates a worker."""
        if actor_id != owner_id:
            raise PermissionError("Only the Owner may assign an agent runtime version")
        if not approval_ref.strip() or not new_runtime_version.strip() or new_runtime_version == "unassigned":
            raise ValueError("A non-empty approval reference and assigned runtime version are required")
        current = self.get(agent_id)
        if current.runtime_version != expected_runtime_version:
            raise ValueError("Expected runtime version does not match the current profile")
        next_version = current.profile_version + 1
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO agent_profiles VALUES (?,?,?,?,?,?,?,?,?)",
                (agent_id, next_version, current.display_name, current.department, current.role,
                 new_runtime_version, json.dumps(current.declared_style, sort_keys=True),
                 json.dumps(current.observed_dimensions, sort_keys=True), "pending"))
        event = self.ledger.append(actor_id=actor_id, actor_version="owner",
            domain=current.department, event_type="agent.runtime_version.assigned",
            aggregate_id=agent_id, correlation_id=agent_id,
            payload={"previous_runtime_version": expected_runtime_version,
                     "runtime_version": new_runtime_version, "profile_version": next_version,
                     "approval_ref": approval_ref})
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_profiles SET created_at=? WHERE agent_id=? AND profile_version=?",
                       (event.timestamp_utc, agent_id, next_version))
        return self.get(agent_id)

    def add_observation(self, *, agent_id: str, runtime_version: str, dimension: str,
                        value: float, sample_size: int, confidence: float,
                        evaluator: str, evidence_ref: str) -> AgentProfile:
        if dimension not in PROFILE_DIMENSIONS:
            raise ValueError("Unknown profile dimension")
        if not 0 <= value <= 1 or not 0 <= confidence <= 1 or sample_size < 1:
            raise ValueError("value/confidence must be 0..1 and sample_size >= 1")
        current = self.get(agent_id)
        observed = dict(current.observed_dimensions)
        old = dict(observed[dimension])
        old.update({"value": value, "status": "OBSERVED", "sample_size": sample_size,
                    "confidence": confidence, "evaluator": evaluator,
                    "runtime_version": runtime_version, "evidence_ref": evidence_ref})
        observed[dimension] = old
        next_version = current.profile_version + 1
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO agent_profiles VALUES (?,?,?,?,?,?,?,?,?)",
                (agent_id, next_version, current.display_name, current.department, current.role,
                 runtime_version, json.dumps(current.declared_style, sort_keys=True),
                 json.dumps(observed, sort_keys=True), "pending"))
        event = self.ledger.append(actor_id=evaluator, actor_version=runtime_version,
            domain=current.department, event_type="agent.profile.observation", aggregate_id=agent_id,
            correlation_id=agent_id, payload={"dimension": dimension, "value": value,
            "sample_size": sample_size, "confidence": confidence, "evidence_ref": evidence_ref})
        observed[dimension]["source_event_ids"] = [event.event_id]
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_profiles SET observed_dimensions=?, created_at=? WHERE agent_id=? AND profile_version=?",
                       (json.dumps(observed, sort_keys=True), event.timestamp_utc, agent_id, next_version))
        return self.get(agent_id)
