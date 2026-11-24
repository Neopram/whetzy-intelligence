"""Stage-gated WI Autonomous Venture Foundry proposal pipeline.

This service moves evidence dossiers and sandbox prototypes through review. It never
incorporates companies, contacts customers, publishes products, spends money or deploys.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .ledger import EventLedger, utc_now


VENTURE_STAGES = {
    "DISCOVERED": {"EVIDENCE_DOSSIER", "REJECTED", "PARKED"},
    "EVIDENCE_DOSSIER": {"VALIDATION_DESIGNED", "REJECTED", "PARKED"},
    "VALIDATION_DESIGNED": {"SANDBOX_PROTOTYPE", "REJECTED", "PARKED"},
    "SANDBOX_PROTOTYPE": {"INDEPENDENT_REVIEW", "REJECTED", "PARKED"},
    "INDEPENDENT_REVIEW": {"OWNER_DECISION", "REJECTED", "PARKED"},
    "OWNER_DECISION": {"APPROVED_PILOT", "REJECTED", "PARKED"},
    "APPROVED_PILOT": {"PARKED"},
    "REJECTED": set(),
    "PARKED": set(),
}


class VentureFoundry:
    """Track venture hypotheses through evidence, sandbox validation and owner decision."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str):
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        if not owner_id.strip():
            raise ValueError("owner_id is required")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS ventures (
                venture_id TEXT PRIMARY KEY, title TEXT NOT NULL, problem_statement TEXT NOT NULL,
                evidence_refs_json TEXT NOT NULL, validation_plan TEXT, prototype_ref TEXT,
                audit_ref TEXT, cost_ceiling_eur REAL NOT NULL, stage TEXT NOT NULL,
                created_by TEXT NOT NULL, updated_at TEXT NOT NULL)""")

    def propose(self, *, venture_id: str, title: str, problem_statement: str,
                evidence_refs: list[str], cost_ceiling_eur: float, created_by: str) -> dict[str, Any]:
        """Register a problem thesis with evidence and an explicit zero-budget ceiling."""
        fields = (venture_id, title, problem_statement, created_by)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("Venture identity and problem fields are required")
        if not evidence_refs or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            raise ValueError("Venture proposal requires evidence references")
        if isinstance(cost_ceiling_eur, bool) or not isinstance(cost_ceiling_eur, (int, float)) or cost_ceiling_eur != 0:
            raise ValueError("Initial WI venture prototypes must have a zero EUR cost ceiling")
        now = utc_now()
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO ventures VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       (venture_id, title, problem_statement, json.dumps(evidence_refs),
                        None, None, None, 0.0, "DISCOVERED", created_by, now))
        event = self.ledger.append(actor_id=created_by, actor_version="unknown", domain="VENTURES",
            event_type="venture.proposed", aggregate_id=venture_id, correlation_id=venture_id,
            payload={"title": title, "problem_statement": problem_statement,
                     "evidence_refs": evidence_refs, "cost_ceiling_eur": 0})
        return self.get(venture_id) | {"event_id": event.event_id}

    def attach_validation(self, *, venture_id: str, validation_plan: str,
                          actor_id: str, evidence_refs: list[str]) -> dict[str, Any]:
        """Attach a falsifiable, low-cost validation plan before prototype work."""
        record = self.get(venture_id)
        if record["stage"] != "EVIDENCE_DOSSIER":
            raise ValueError("Validation plan can only be attached after evidence dossier stage")
        if not isinstance(validation_plan, str) or not validation_plan.strip() or not evidence_refs:
            raise ValueError("Validation plan and evidence references are required")
        now = utc_now()
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE ventures SET validation_plan=?, evidence_refs_json=?, updated_at=? WHERE venture_id=?",
                       (validation_plan, json.dumps(evidence_refs), now, venture_id))
        event = self.ledger.append(actor_id=actor_id, actor_version="unknown", domain="VENTURES",
            event_type="venture.validation.designed", aggregate_id=venture_id,
            correlation_id=venture_id, payload={"validation_plan": validation_plan,
                                                "evidence_refs": evidence_refs})
        return self.get(venture_id) | {"event_id": event.event_id}

    def attach_prototype(self, *, venture_id: str, prototype_ref: str,
                         actor_id: str, cost_eur: float) -> dict[str, Any]:
        """Record an isolated prototype artifact; reject any positive spend."""
        record = self.get(venture_id)
        if record["stage"] != "SANDBOX_PROTOTYPE":
            raise ValueError("Prototype artifact requires the sandbox prototype stage")
        if not isinstance(prototype_ref, str) or not prototype_ref.strip():
            raise ValueError("A prototype reference is required")
        if isinstance(cost_eur, bool) or not isinstance(cost_eur, (int, float)) or cost_eur != 0:
            raise ValueError("Sandbox prototypes must have zero EUR cost")
        now = utc_now()
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE ventures SET prototype_ref=?, updated_at=? WHERE venture_id=?",
                       (prototype_ref, now, venture_id))
        event = self.ledger.append(actor_id=actor_id, actor_version="unknown", domain="VENTURES",
            event_type="venture.prototype.recorded", aggregate_id=venture_id,
            correlation_id=venture_id, payload={"prototype_ref": prototype_ref, "cost_eur": 0})
        return self.get(venture_id) | {"event_id": event.event_id}

    def transition(self, venture_id: str, target: str, *, actor_id: str,
                   evidence_ref: str | None = None) -> dict[str, Any]:
        """Advance one stage; approval is owner-only and requires independent audit evidence."""
        record = self.get(venture_id)
        if target not in VENTURE_STAGES.get(record["stage"], set()):
            raise ValueError(f"Invalid venture transition: {record['stage']} -> {target}")
        if target == "OWNER_DECISION" and not evidence_ref:
            raise ValueError("Independent audit evidence is required before owner decision")
        if target == "APPROVED_PILOT" and actor_id != self.owner_id:
            raise PermissionError("Only the owner can approve a venture pilot")
        if target == "APPROVED_PILOT" and not evidence_ref:
            raise ValueError("Owner approval reference is required")
        if target == "APPROVED_PILOT" and record["cost_ceiling_eur"] != 0:
            raise ValueError("Zero-budget mode cannot approve a paid pilot")
        now = utc_now()
        with sqlite3.connect(self.database) as db:
            if target == "INDEPENDENT_REVIEW":
                if not record["prototype_ref"]:
                    raise ValueError("Sandbox prototype evidence is required before independent review")
            if target == "OWNER_DECISION":
                db.execute("UPDATE ventures SET audit_ref=?, stage=?, updated_at=? WHERE venture_id=?",
                           (evidence_ref, target, now, venture_id))
            else:
                db.execute("UPDATE ventures SET stage=?, updated_at=? WHERE venture_id=?",
                           (target, now, venture_id))
        event = self.ledger.append(actor_id=actor_id, actor_version="unknown", domain="VENTURES",
            event_type="venture.stage.changed", aggregate_id=venture_id,
            correlation_id=venture_id, payload={"from": record["stage"], "to": target,
                "evidence_ref": evidence_ref, "owner_approval_ref": evidence_ref if target == "APPROVED_PILOT" else None})
        return self.get(venture_id) | {"event_id": event.event_id}

    def get(self, venture_id: str) -> dict[str, Any]:
        """Return a venture dossier with its stage and evidence links."""
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM ventures WHERE venture_id=?", (venture_id,)).fetchone()
        if row is None:
            raise KeyError(venture_id)
        result = dict(row)
        result["evidence_refs"] = json.loads(result.pop("evidence_refs_json"))
        return result
