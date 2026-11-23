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

    def create(self, *, agent_id: str, display_name: str, department: str, role: str,
               runtime_version: str, declared_style: dict[str, str] | None = None) -> AgentProfile:
        if not all(x.strip() for x in (agent_id, display_name, department, role, runtime_version)):
            raise ValueError("Profile identity fields must be non-empty")
        style = declared_style or {}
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
        return self.get(agent_id)

    def get(self, agent_id: str) -> AgentProfile:
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM agent_profiles WHERE agent_id=? ORDER BY profile_version DESC LIMIT 1",
                             (agent_id,)).fetchone()
        if row is None:
            raise KeyError(agent_id)
        return AgentProfile(row["agent_id"], row["display_name"], row["department"], row["role"],
            row["runtime_version"], row["profile_version"], json.loads(row["declared_style"]),
            json.loads(row["observed_dimensions"]))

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
