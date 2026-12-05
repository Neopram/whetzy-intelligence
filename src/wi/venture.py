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

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str,
                 owner_sessions: Any = None, runtime_sessions: Any = None, governance: Any = None):
        self.database = str(Path(database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("VentureFoundry and EventLedger must share one database")
        if owner_sessions is not None and Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("VentureFoundry and OwnerSessionAuthority must share one database")
        if runtime_sessions is None or not callable(getattr(runtime_sessions, "verify", None)):
            raise ValueError("VentureFoundry requires a trusted Runtime SessionAuthority")
        if Path(runtime_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("VentureFoundry and RuntimeSessionAuthority must share one database")
        if governance is not None and Path(governance.database).resolve() != Path(self.database).resolve():
            raise ValueError("VentureFoundry and InstitutionalGovernance must share one database")
        self.runtime_sessions = runtime_sessions
        self.ledger = ledger
        self.owner_id = owner_id
        self.owner_sessions = owner_sessions
        self.governance = governance
        if not owner_id.strip():
            raise ValueError("owner_id is required")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS ventures (
                venture_id TEXT PRIMARY KEY, title TEXT NOT NULL, problem_statement TEXT NOT NULL,
                evidence_refs_json TEXT NOT NULL, validation_plan TEXT, prototype_ref TEXT,
                audit_ref TEXT, cost_ceiling_eur REAL NOT NULL, stage TEXT NOT NULL,
                created_by TEXT NOT NULL, updated_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS venture_governance_decisions (
                decision_id INTEGER PRIMARY KEY AUTOINCREMENT,
                venture_id TEXT NOT NULL REFERENCES ventures(venture_id),
                from_stage TEXT NOT NULL, to_stage TEXT NOT NULL,
                governance_docket_id TEXT NOT NULL, governance_decision_digest TEXT NOT NULL,
                evidence_ref TEXT NOT NULL, decided_by TEXT NOT NULL, decided_at TEXT NOT NULL,
                UNIQUE(venture_id,to_stage), UNIQUE(governance_docket_id))""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS venture_governance_decisions_no_update
                BEFORE UPDATE ON venture_governance_decisions
                BEGIN SELECT RAISE(ABORT,'venture governance decision proofs are append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS venture_governance_decisions_no_delete
                BEFORE DELETE ON venture_governance_decisions
                BEGIN SELECT RAISE(ABORT,'venture governance decision proofs are append-only'); END""")

    def _agent(self, token: str, actor_id: str, *, _connection: sqlite3.Connection) -> str:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Venture agent authorization requires the active write transaction")
        if not isinstance(token, str) or not token:
            raise PermissionError("A signed runtime agent session is required")
        try:
            _, principal = self.runtime_sessions.verify(token, _connection=_connection)
        except Exception:
            principal = None
        if principal is not None:
            if not getattr(principal, "enabled", False) or principal.agent_id != actor_id:
                raise PermissionError("Venture actor must match the enabled authenticated runtime principal")
            return principal.agent_id
        if self.owner_sessions is not None:
            try:
                owner = self.owner_sessions.verify(token, _connection=_connection)
            except Exception as exc:
                raise PermissionError("A valid runtime agent or Owner session is required") from exc
            if getattr(owner, "owner_id", None) != actor_id or actor_id != self.owner_id:
                raise PermissionError("Venture actor must match the authenticated configured Owner")
            return owner.owner_id
        raise PermissionError("A valid runtime agent session is required")

    def propose(self, *, venture_id: str, title: str, problem_statement: str,
                evidence_refs: list[str], cost_ceiling_eur: float, created_by: str,
                agent_token: str) -> dict[str, Any]:
        """Register a problem thesis with evidence and an explicit zero-budget ceiling."""
        fields = (venture_id, title, problem_statement, created_by)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("Venture identity and problem fields are required")
        if not evidence_refs or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            raise ValueError("Venture proposal requires evidence references")
        if isinstance(cost_ceiling_eur, bool) or not isinstance(cost_ceiling_eur, (int, float)) or cost_ceiling_eur != 0:
            raise ValueError("Initial WI venture prototypes must have a zero EUR cost ceiling")
        now = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._agent(agent_token, created_by, _connection=db)
            db.execute("""INSERT INTO ventures
                (venture_id,title,problem_statement,evidence_refs_json,validation_plan,prototype_ref,
                 audit_ref,cost_ceiling_eur,stage,created_by,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (venture_id, title, problem_statement, json.dumps(evidence_refs),
                 None, None, None, 0.0, "DISCOVERED", created_by, now))
            event = self.ledger.append_in_transaction(db, actor_id=created_by,
                actor_version="authenticated-session", domain="VENTURES", event_type="venture.proposed",
                aggregate_id=venture_id, correlation_id=venture_id,
                payload={"title": title, "problem_statement": problem_statement,
                         "evidence_refs": evidence_refs, "cost_ceiling_eur": 0})
        return self.get(venture_id) | {"event_id": event.event_id}

    def attach_validation(self, *, venture_id: str, validation_plan: str,
                          actor_id: str, agent_token: str,
                          evidence_refs: list[str]) -> dict[str, Any]:
        """Attach a falsifiable, low-cost validation plan before prototype work."""
        if not isinstance(validation_plan, str) or not validation_plan.strip() or not evidence_refs:
            raise ValueError("Validation plan and evidence references are required")
        now = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._agent(agent_token, actor_id, _connection=db)
            row = db.execute("SELECT stage FROM ventures WHERE venture_id=?", (venture_id,)).fetchone()
            if row is None:
                raise KeyError(venture_id)
            if row[0] != "EVIDENCE_DOSSIER":
                raise ValueError("Validation plan can only be attached after evidence dossier stage")
            changed = db.execute("""UPDATE ventures SET validation_plan=?, evidence_refs_json=?, updated_at=?
                WHERE venture_id=? AND stage='EVIDENCE_DOSSIER'""",
                (validation_plan, json.dumps(evidence_refs), now, venture_id)).rowcount
            if changed != 1:
                raise RuntimeError("Venture stage changed during validation update")
            event = self.ledger.append_in_transaction(db, actor_id=actor_id,
                actor_version="authenticated-session", domain="VENTURES", event_type="venture.validation.designed",
                aggregate_id=venture_id, correlation_id=venture_id,
                payload={"validation_plan": validation_plan, "evidence_refs": evidence_refs})
        return self.get(venture_id) | {"event_id": event.event_id}

    def attach_prototype(self, *, venture_id: str, prototype_ref: str,
                         actor_id: str, agent_token: str, cost_eur: float) -> dict[str, Any]:
        """Record an isolated prototype artifact; reject any positive spend."""
        if not isinstance(prototype_ref, str) or not prototype_ref.strip():
            raise ValueError("A prototype reference is required")
        if isinstance(cost_eur, bool) or not isinstance(cost_eur, (int, float)) or cost_eur != 0:
            raise ValueError("Sandbox prototypes must have zero EUR cost")
        now = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._agent(agent_token, actor_id, _connection=db)
            row = db.execute("SELECT stage FROM ventures WHERE venture_id=?", (venture_id,)).fetchone()
            if row is None:
                raise KeyError(venture_id)
            if row[0] != "SANDBOX_PROTOTYPE":
                raise ValueError("Prototype artifact requires the sandbox prototype stage")
            changed = db.execute("""UPDATE ventures SET prototype_ref=?, updated_at=?
                WHERE venture_id=? AND stage='SANDBOX_PROTOTYPE'""",
                (prototype_ref, now, venture_id)).rowcount
            if changed != 1:
                raise RuntimeError("Venture stage changed during prototype update")
            event = self.ledger.append_in_transaction(db, actor_id=actor_id,
                actor_version="authenticated-session", domain="VENTURES", event_type="venture.prototype.recorded",
                aggregate_id=venture_id, correlation_id=venture_id,
                payload={"prototype_ref": prototype_ref, "cost_eur": 0})
        return self.get(venture_id) | {"event_id": event.event_id}

    def transition(self, venture_id: str, target: str, *, actor_id: str,
                   evidence_ref: str | None = None,
                   governance_docket_id: str | None = None,
                   governance_decision_digest: str | None = None,
                   owner_token: str | None = None,
                   agent_token: str | None = None) -> dict[str, Any]:
        """Advance one stage; commercial decision stages require a persisted FGT ratification proof."""
        if not isinstance(target, str) or target not in VENTURE_STAGES:
            raise ValueError("Unknown venture stage")
        decision_stages = {"OWNER_DECISION", "APPROVED_PILOT", "REJECTED", "PARKED"}
        if target in decision_stages:
            if not isinstance(governance_docket_id, str) or not governance_docket_id.strip() or len(governance_docket_id) > 256:
                raise ValueError("A ratified institutional governance docket is required for this venture decision")
            if governance_decision_digest is not None and (
                not isinstance(governance_decision_digest, str) or len(governance_decision_digest) != 64
                or any(char not in "0123456789abcdef" for char in governance_decision_digest)
            ):
                raise ValueError("A supplied ratification digest must be a canonical SHA-256 value")
            if not isinstance(evidence_ref, str) or not evidence_ref.strip() or len(evidence_ref) > 500:
                raise ValueError("Decision evidence reference must be non-empty and bounded")
            if self.owner_sessions is None or self.governance is None:
                raise PermissionError("Authenticated Owner sessions and institutional governance are required")
            if not isinstance(owner_token, str) or not owner_token:
                raise PermissionError("A verified FGT Owner session is required for venture decision stages")
            if agent_token is not None:
                raise ValueError("Decision stages use Owner ratification, not an agent session")
        else:
            if governance_docket_id is not None or governance_decision_digest is not None or owner_token is not None:
                raise ValueError("Governance proof and Owner session are only accepted for decision stages")
            if not isinstance(agent_token, str) or not agent_token:
                raise PermissionError("A signed runtime agent or Owner session is required for venture stage transitions")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ValueError("Venture transition actor is required")
        now = utc_now()
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            if target in decision_stages:
                try:
                    owner_identity = self.owner_sessions.verify(owner_token, _connection=db)
                except Exception as exc:
                    raise PermissionError("A verified FGT Owner session is required") from exc
                if getattr(owner_identity, "owner_id", None) != self.owner_id:
                    raise PermissionError("Only the configured constitutional Owner may decide venture stages")
                actor_id = owner_identity.owner_id
                proof = self.governance.require_owner_ratified_resolution(
                    owner_token=owner_token,
                    docket_id=governance_docket_id.strip(),
                    required_evidence_refs=[f"venture:{venture_id}", f"venture-stage:{target}",
                        f"venture-decision-evidence:{evidence_ref}"],
                    _connection=db,
                )
                if (proof.get("resolution_status") != "RATIFIED"
                        or proof.get("owner_decision") != "RATIFY"
                        or proof.get("docket_id") != governance_docket_id.strip()
                        or (governance_decision_digest is not None
                            and governance_decision_digest != proof.get("decision_digest"))):
                    raise PermissionError("Venture transition requires a current FGT ratification bound to this exact venture and stage")
                governance_docket_id = proof["docket_id"]
                governance_decision_digest = proof["decision_digest"]
            else:
                actor_id = self._agent(agent_token, actor_id, _connection=db)
            row = db.execute("SELECT * FROM ventures WHERE venture_id=?", (venture_id,)).fetchone()
            if row is None:
                raise KeyError(venture_id)
            record = dict(row)
            current_stage = record["stage"]
            if target not in VENTURE_STAGES.get(current_stage, set()):
                raise ValueError(f"Invalid venture transition: {current_stage} -> {target}")
            if target == "OWNER_DECISION" and not evidence_ref:
                raise ValueError("Independent audit evidence is required before owner decision")
            if target == "APPROVED_PILOT" and not evidence_ref:
                raise ValueError("Owner approval reference is required")
            if target == "APPROVED_PILOT" and record["cost_ceiling_eur"] != 0:
                raise ValueError("Zero-budget mode cannot approve a paid pilot")
            if target == "INDEPENDENT_REVIEW" and not record["prototype_ref"]:
                raise ValueError("Sandbox prototype evidence is required before independent review")
            if target in decision_stages:
                db.execute("""INSERT INTO venture_governance_decisions
                    (venture_id,from_stage,to_stage,governance_docket_id,
                     governance_decision_digest,evidence_ref,decided_by,decided_at)
                    VALUES(?,?,?,?,?,?,?,?)""",
                    (venture_id,current_stage,target,governance_docket_id,
                     governance_decision_digest,evidence_ref,actor_id,now))
            if target == "OWNER_DECISION":
                db.execute("UPDATE ventures SET audit_ref=?, stage=?, updated_at=? WHERE venture_id=?",
                    (evidence_ref,target,now,venture_id))
            else:
                db.execute("UPDATE ventures SET stage=?, updated_at=? WHERE venture_id=?",
                    (target,now,venture_id))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version=("owner" if target in decision_stages else "authenticated-session"),
                domain="VENTURES", event_type="venture.stage.changed", aggregate_id=venture_id,
                correlation_id=venture_id, payload={"from":current_stage,"to":target,
                    "evidence_ref":evidence_ref,"governance_docket_id":governance_docket_id,
                    "governance_decision_digest":governance_decision_digest,
                    "owner_approval_ref":evidence_ref if target=="APPROVED_PILOT" else None})
        return self.get(venture_id) | {"event_id":event.event_id}

    def get(self, venture_id: str, *, _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        """Return a venture dossier with its stage and evidence links."""
        if _connection is None:
            with self._connect() as db:
                return self.get(venture_id, _connection=db)
        _connection.row_factory = sqlite3.Row
        row = _connection.execute("SELECT * FROM ventures WHERE venture_id=?", (venture_id,)).fetchone()
        if row is None:
            raise KeyError(venture_id)
        result = dict(row)
        result["evidence_refs"] = json.loads(result.pop("evidence_refs_json"))
        decisions = _connection.execute("""SELECT from_stage,to_stage,governance_docket_id,
            governance_decision_digest,evidence_ref,decided_by,decided_at
            FROM venture_governance_decisions WHERE venture_id=? ORDER BY decision_id""",
            (venture_id,)).fetchall()
        result["governance_decisions"] = [dict(item) for item in decisions]
        return result
