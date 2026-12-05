"""Unified, evidence-first institutional governance engine.

This module coordinates councils, chambers and committees without replacing their
specialist services. Every mutation requires a verified Owner or runtime session.
A resolution is a governance record only; it never grants runtime permissions or
executes financial, deployment, publication or custody actions.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now


class InstitutionalGovernanceError(RuntimeError):
    """A governance transition or authority check failed."""


class InstitutionalGovernanceEngine:
    """Policy-driven governance workflow backed by SQLite and the event ledger."""

    EXTRA_BODIES = {
        "whetzy-council": ("Whetzy Council", "council"),
        "financial-council": ("Financial Council", "council"),
        "contribution-merit": ("Contribution & Merit Committee", "committee"),
        "nominations-succession": ("Nominations & Succession Committee", "committee"),
    }

    def __init__(
        self,
        database: str | Path,
        ledger: EventLedger,
        *,
        chamber_config: str | Path,
        agent_config: str | Path,
        owner_sessions: Any,
        runtime_sessions: Any,
        owner_id: str = "FGT",
    ):
        if owner_sessions is None or runtime_sessions is None:
            raise ValueError("Trusted Owner and runtime session authorities are required")
        self.database = str(Path(database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("InstitutionalGovernance and EventLedger must share one database")
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        self.policy = json.loads(Path(chamber_config).read_text(encoding="utf-8"))
        ratification_policy = self.policy.get("owner_ratification", {})
        if not isinstance(ratification_policy, dict):
            raise ValueError("owner_ratification policy must be an object")
        self.ratification_max_age_seconds = ratification_policy.get("max_age_seconds", 2592000)
        self.ratification_future_skew_seconds = ratification_policy.get("max_future_skew_seconds", 60)
        self.ratification_expiry_boundary_inclusive = ratification_policy.get("expiry_boundary_inclusive", True)
        if type(self.ratification_expiry_boundary_inclusive) is not bool:
            raise ValueError("owner ratification expiry_boundary_inclusive must be boolean")
        if type(self.ratification_max_age_seconds) is not int or self.ratification_max_age_seconds <= 0:
            raise ValueError("owner ratification max_age_seconds must be a positive integer")
        if type(self.ratification_future_skew_seconds) is not int or self.ratification_future_skew_seconds < 0:
            raise ValueError("owner ratification max_future_skew_seconds must be a non-negative integer")
        agents = json.loads(Path(agent_config).read_text(encoding="utf-8"))
        if not isinstance(agents, list):
            raise ValueError("Agent configuration must be a list")
        self.agent_ids = {
            item.get("agent_id") for item in agents
            if isinstance(item, dict) and isinstance(item.get("agent_id"), str)
        }
        if not self.agent_ids:
            raise ValueError("No registered agent identities were found")
        if self.policy.get("owner_identity") != owner_id:
            raise ValueError("Constitutional Owner identity does not match runtime Owner")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()
        self._register_configured_bodies()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS governance_bodies(
                body_id TEXT PRIMARY KEY, name TEXT NOT NULL, body_type TEXT NOT NULL,
                policy_json TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
            CREATE TABLE IF NOT EXISTS governance_seats(
                seat_id TEXT PRIMARY KEY, body_id TEXT NOT NULL REFERENCES governance_bodies(body_id),
                agent_id TEXT NOT NULL, seat_type TEXT NOT NULL, voting INTEGER NOT NULL,
                scope_json TEXT NOT NULL, appointment_ref TEXT NOT NULL,
                starts_at TEXT NOT NULL, ends_at TEXT, active INTEGER NOT NULL DEFAULT 1,
                appointed_by TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_gov_seats_body ON governance_seats(body_id,active,voting);
            CREATE UNIQUE INDEX IF NOT EXISTS uq_gov_active_agent_seat
                ON governance_seats(body_id,agent_id) WHERE active=1;
            CREATE TABLE IF NOT EXISTS governance_dockets(
                docket_id TEXT PRIMARY KEY, body_id TEXT NOT NULL REFERENCES governance_bodies(body_id),
                title TEXT NOT NULL, question TEXT NOT NULL, impact TEXT NOT NULL,
                policy_json TEXT NOT NULL, author_id TEXT NOT NULL, evidence_json TEXT NOT NULL,
                status TEXT NOT NULL, requires_owner INTEGER NOT NULL,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS governance_attendance(
                docket_id TEXT NOT NULL REFERENCES governance_dockets(docket_id),
                seat_id TEXT NOT NULL REFERENCES governance_seats(seat_id),
                agent_id TEXT NOT NULL, attended_at TEXT NOT NULL,
                PRIMARY KEY(docket_id,seat_id));
            CREATE TABLE IF NOT EXISTS governance_motions(
                motion_id TEXT PRIMARY KEY, docket_id TEXT NOT NULL REFERENCES governance_dockets(docket_id),
                seat_id TEXT NOT NULL REFERENCES governance_seats(seat_id),
                agent_id TEXT NOT NULL, text TEXT NOT NULL, evidence_json TEXT NOT NULL,
                created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS governance_amendments(
                amendment_id TEXT PRIMARY KEY, docket_id TEXT NOT NULL REFERENCES governance_dockets(docket_id),
                motion_id TEXT NOT NULL REFERENCES governance_motions(motion_id),
                seat_id TEXT NOT NULL REFERENCES governance_seats(seat_id),
                agent_id TEXT NOT NULL, text TEXT NOT NULL, evidence_json TEXT NOT NULL,
                created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS governance_recusals(
                docket_id TEXT NOT NULL REFERENCES governance_dockets(docket_id),
                seat_id TEXT NOT NULL REFERENCES governance_seats(seat_id),
                reason_ref TEXT NOT NULL, declared_by TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY(docket_id,seat_id));
            CREATE TABLE IF NOT EXISTS governance_votes(
                docket_id TEXT NOT NULL REFERENCES governance_dockets(docket_id),
                motion_id TEXT NOT NULL REFERENCES governance_motions(motion_id),
                seat_id TEXT NOT NULL REFERENCES governance_seats(seat_id),
                agent_id TEXT NOT NULL, choice TEXT NOT NULL, rationale_ref TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY(docket_id,motion_id,seat_id));
            CREATE TABLE IF NOT EXISTS governance_resolutions(
                docket_id TEXT PRIMARY KEY REFERENCES governance_dockets(docket_id),
                motion_id TEXT NOT NULL, outcome TEXT NOT NULL, tally_json TEXT NOT NULL,
                decision_digest TEXT NOT NULL, owner_decision TEXT,
                owner_rationale_ref TEXT, resolved_at TEXT NOT NULL, owner_ratified_at TEXT);
            CREATE TABLE IF NOT EXISTS governance_ratification_invalidations(
                docket_id TEXT PRIMARY KEY REFERENCES governance_resolutions(docket_id),
                invalidated_at TEXT NOT NULL, invalidated_by TEXT NOT NULL,
                evidence_ref TEXT NOT NULL, reason TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS governance_ratification_invalidations_no_update
                BEFORE UPDATE ON governance_ratification_invalidations
                BEGIN SELECT RAISE(ABORT,'governance ratification invalidations are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS governance_ratification_invalidations_no_delete
                BEFORE DELETE ON governance_ratification_invalidations
                BEGIN SELECT RAISE(ABORT,'governance ratification invalidations are immutable'); END;
            CREATE TABLE IF NOT EXISTS governance_decision_journal(
                entry_id TEXT PRIMARY KEY,docket_id TEXT NOT NULL REFERENCES governance_dockets(docket_id),
                event_type TEXT NOT NULL,actor_id TEXT NOT NULL,at TEXT NOT NULL,
                payload_json TEXT NOT NULL,payload_digest TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_governance_decision_journal
                ON governance_decision_journal(docket_id,at,entry_id);
            CREATE UNIQUE INDEX IF NOT EXISTS uq_governance_decision_context
                ON governance_decision_journal(docket_id) WHERE event_type='CONTEXT_RECORDED';
            CREATE UNIQUE INDEX IF NOT EXISTS uq_governance_decision_outcome
                ON governance_decision_journal(docket_id) WHERE event_type='OUTCOME_RECORDED';
            CREATE TRIGGER IF NOT EXISTS governance_decision_journal_no_update
                BEFORE UPDATE ON governance_decision_journal
                BEGIN SELECT RAISE(ABORT,'governance decision journal is append-only'); END;
            CREATE TRIGGER IF NOT EXISTS governance_decision_journal_no_delete
                BEFORE DELETE ON governance_decision_journal
                BEGIN SELECT RAISE(ABORT,'governance decision journal is append-only'); END;
            CREATE TRIGGER IF NOT EXISTS governance_votes_no_update
                BEFORE UPDATE ON governance_votes
                BEGIN SELECT RAISE(ABORT,'governance votes are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS governance_votes_no_delete
                BEFORE DELETE ON governance_votes
                BEGIN SELECT RAISE(ABORT,'governance votes are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS governance_recusals_no_update
                BEFORE UPDATE ON governance_recusals
                BEGIN SELECT RAISE(ABORT,'governance recusals are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS governance_recusals_no_delete
                BEFORE DELETE ON governance_recusals
                BEGIN SELECT RAISE(ABORT,'governance recusals are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS governance_motions_no_update
                BEFORE UPDATE ON governance_motions
                BEGIN SELECT RAISE(ABORT,'governance motions are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS governance_motions_no_delete
                BEFORE DELETE ON governance_motions
                BEGIN SELECT RAISE(ABORT,'governance motions are immutable'); END;
            """)
            columns = {row["name"] for row in db.execute("PRAGMA table_info(governance_resolutions)")}
            if "owner_ratified_at" not in columns:
                db.execute("ALTER TABLE governance_resolutions ADD COLUMN owner_ratified_at TEXT")
            db.execute("""CREATE TRIGGER IF NOT EXISTS governance_resolutions_ratification_once
                BEFORE UPDATE ON governance_resolutions
                WHEN OLD.owner_decision IS NOT NULL
                  OR NEW.docket_id IS NOT OLD.docket_id
                  OR NEW.motion_id IS NOT OLD.motion_id
                  OR NEW.tally_json IS NOT OLD.tally_json
                  OR NEW.decision_digest IS NOT OLD.decision_digest
                  OR NEW.resolved_at IS NOT OLD.resolved_at
                  OR NEW.owner_decision IS NULL
                  OR NEW.owner_decision NOT IN ('RATIFY','REJECT','REQUEST_REASSESSMENT')
                  OR NEW.owner_rationale_ref IS NULL
                  OR (NEW.owner_decision='RATIFY' AND
                      (NEW.outcome!='RATIFIED' OR NEW.owner_ratified_at IS NULL))
                  OR (NEW.owner_decision='REJECT' AND
                      (NEW.outcome!='OWNER_REJECTED' OR NEW.owner_ratified_at IS NOT NULL))
                  OR (NEW.owner_decision='REQUEST_REASSESSMENT' AND
                      (NEW.outcome!='REASSESSMENT_REQUESTED' OR NEW.owner_ratified_at IS NOT NULL))
                BEGIN SELECT RAISE(ABORT,'governance resolution ratification is immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS governance_resolutions_no_delete
                BEFORE DELETE ON governance_resolutions
                BEGIN SELECT RAISE(ABORT,'governance resolutions are immutable'); END""")

    def _register_configured_bodies(self) -> None:
        configured = self.policy.get("chambers", [])
        if not isinstance(configured, list):
            raise ValueError("chambers must be a list")
        bodies: dict[str, tuple[str, str, dict[str, Any]]] = {}
        for item in configured:
            body_id, name = item.get("id"), item.get("name")
            if not isinstance(body_id, str) or not body_id or not isinstance(name, str) or not name:
                raise ValueError("Every configured body needs an id and name")
            profile = dict(item)
            body_type = "committee" if item.get("independent") or item.get("no_custody") else "chamber"
            bodies[body_id] = (name, body_type, profile)
        for body_id, (name, body_type) in self.EXTRA_BODIES.items():
            bodies.setdefault(body_id, (name, body_type, {
                "quorum_percent": 50, "ordinary_majority": 0.5,
                "high_impact_majority": 0.667,
            }))
        with self._connect() as db:
            for body_id, (name, body_type, profile) in bodies.items():
                db.execute("""INSERT INTO governance_bodies(body_id,name,body_type,policy_json,active)
                    VALUES(?,?,?,?,1) ON CONFLICT(body_id) DO UPDATE SET
                    name=excluded.name,body_type=excluded.body_type,policy_json=excluded.policy_json""",
                    (body_id, name, body_type, canonical_json(profile)))

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None) -> str:
        identity = (self.owner_sessions.verify(token, _connection=_connection)
                    if _connection is not None else self.owner_sessions.verify(token))
        if identity.owner_id != self.owner_id:
            raise PermissionError("Authenticated session is not the constitutional Owner")
        return identity.owner_id

    def _agent(self, token: str, *, _connection: sqlite3.Connection | None = None) -> str:
        _claims, principal = (self.runtime_sessions.verify(token, _connection=_connection)
                              if _connection is not None else self.runtime_sessions.verify(token))
        agent_id = getattr(principal, "agent_id", None)
        if not isinstance(agent_id, str) or agent_id not in self.agent_ids:
            raise PermissionError("Runtime principal is not a registered institutional agent")
        return agent_id

    def _seat(self, db: sqlite3.Connection, *, body_id: str, agent_id: str,
              voting: bool | None = None) -> sqlite3.Row:
        row = db.execute("""SELECT * FROM governance_seats
            WHERE body_id=? AND agent_id=? AND active=1
            AND starts_at<=? AND (ends_at IS NULL OR ends_at>?)
            ORDER BY created_at DESC LIMIT 1""",
            (body_id, agent_id, utc_now(), utc_now())).fetchone()
        if row is None or (voting is True and not row["voting"]):
            raise PermissionError("Agent has no active seat with the required scope")
        return row

    def appoint_seat(self, *, owner_token: str, seat_id: str, body_id: str,
                     agent_id: str, seat_type: str, voting: bool,
                     appointment_ref: str, scope: list[str] | None = None,
                     starts_at: str | None = None, ends_at: str | None = None) -> None:
        if not all(isinstance(x, str) and x.strip() for x in
                   (seat_id, body_id, agent_id, seat_type, appointment_ref)):
            raise ValueError("Seat, body, agent, type and appointment evidence are required")
        if agent_id not in self.agent_ids:
            raise ValueError("Agent identity is not present in the canonical 39-profile registry")
        if not isinstance(voting, bool):
            raise ValueError("voting must be boolean")
        if scope is None:
            scope = ["BODY"]
        if not isinstance(scope, list) or not scope or any(not isinstance(x, str) or not x.strip() for x in scope):
            raise ValueError("Seat scope must contain non-empty strings")
        start = starts_at or utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            if not db.execute("SELECT 1 FROM governance_bodies WHERE body_id=? AND active=1",
                              (body_id,)).fetchone():
                raise KeyError(body_id)
            db.execute("""INSERT INTO governance_seats
                (seat_id,body_id,agent_id,seat_type,voting,scope_json,appointment_ref,
                 starts_at,ends_at,active,appointed_by,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,1,?,?)""",
                (seat_id, body_id, agent_id, seat_type, int(voting), canonical_json(scope),
                 appointment_ref, start, ends_at, actor, utc_now()))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="owner-session",domain=body_id,
                event_type="governance.seat_appointed",aggregate_id=seat_id,correlation_id=seat_id,
                payload={"agent_id":agent_id,"seat_type":seat_type,"voting":voting,
                         "appointment_ref":appointment_ref,"scope":scope})

    def revoke_seat(self, *, owner_token: str, seat_id: str, reason_ref: str) -> None:
        if not isinstance(reason_ref, str) or not reason_ref.strip():
            raise ValueError("Revocation evidence is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            changed = db.execute("UPDATE governance_seats SET active=0 WHERE seat_id=? AND active=1",
                                 (seat_id,)).rowcount
            if changed != 1:
                raise KeyError(seat_id)
            body = db.execute("SELECT body_id FROM governance_seats WHERE seat_id=?", (seat_id,)).fetchone()[0]
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="owner-session",domain=body,
                event_type="governance.seat_revoked",aggregate_id=seat_id,correlation_id=seat_id,
                payload={"reason_ref":reason_ref})

    def create_docket(self, *, agent_token: str, docket_id: str, body_id: str,
                      title: str, question: str, evidence_refs: list[str],
                      impact: str = "ORDINARY", requires_owner: bool = True) -> None:
        if not all(isinstance(x, str) and x.strip() for x in
                   (docket_id, body_id, title, question)):
            raise ValueError("Docket identity, title and question are required")
        if not isinstance(impact, str) or impact not in {"ORDINARY", "HIGH", "CRITICAL"}:
            raise ValueError("Unsupported impact class")
        if not isinstance(requires_owner, bool):
            raise ValueError("requires_owner must be boolean")
        if not isinstance(evidence_refs, list) or not evidence_refs or any(
            not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ValueError("At least one evidence reference is required")
        now = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._agent(agent_token, _connection=db)
            body = db.execute("SELECT policy_json FROM governance_bodies WHERE body_id=? AND active=1",
                              (body_id,)).fetchone()
            if body is None:
                raise KeyError(body_id)
            db.execute("""INSERT INTO governance_dockets
                (docket_id,body_id,title,question,impact,policy_json,author_id,evidence_json,
                 status,requires_owner,created_at,updated_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (docket_id, body_id, title.strip(), question.strip(), impact,
                 body["policy_json"], actor, canonical_json(evidence_refs),
                 "DRAFT", int(bool(requires_owner or impact in {"HIGH", "CRITICAL"})), now, now))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="runtime-session",domain=body_id,
                event_type="governance.docket_created",aggregate_id=docket_id,correlation_id=docket_id,
                payload={"title":title,"impact":impact,"evidence_refs":evidence_refs,
                         "requires_owner":bool(requires_owner)})
            return {
                "docket_id": docket_id,
                "body_id": body_id,
                "title": title.strip(),
                "question": question.strip(),
                "impact": impact,
                "evidence_refs": list(evidence_refs),
                "status": "DRAFT",
                "requires_owner": bool(requires_owner or impact in {"HIGH", "CRITICAL"}),
                "created_at": now,
            }

    def convene(self, *, agent_token: str, docket_id: str) -> None:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._agent(agent_token, _connection=db)
            row = db.execute("SELECT body_id,status FROM governance_dockets WHERE docket_id=?",
                             (docket_id,)).fetchone()
            if row is None:
                raise KeyError(docket_id)
            if row["status"] not in {"DRAFT", "SUSPENDED"}:
                raise InstitutionalGovernanceError("Docket cannot be convened from its current state")
            seat = self._seat(db, body_id=row["body_id"], agent_id=actor)
            if seat["seat_type"] not in {"chair", "presiding", "secretary"}:
                raise PermissionError("Only an appointed chair, presiding officer or secretary may convene")
            db.execute("UPDATE governance_dockets SET status='CONVENED',updated_at=? WHERE docket_id=?",
                       (utc_now(), docket_id))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="runtime-session",domain=row["body_id"],
                event_type="governance.docket_convened",aggregate_id=docket_id,correlation_id=docket_id,
                payload={"presiding_seat":seat["seat_id"]})

    def attend(self, *, agent_token: str, docket_id: str) -> None:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._agent(agent_token, _connection=db)
            docket = db.execute("SELECT body_id,status FROM governance_dockets WHERE docket_id=?",
                                (docket_id,)).fetchone()
            if docket is None:
                raise KeyError(docket_id)
            if docket["status"] != "CONVENED":
                raise InstitutionalGovernanceError("Attendance is only recorded for a convened docket")
            seat = self._seat(db, body_id=docket["body_id"], agent_id=actor)
            db.execute("INSERT INTO governance_attendance VALUES(?,?,?,?)",
                       (docket_id, seat["seat_id"], actor, utc_now()))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="runtime-session",domain=docket["body_id"],
                event_type="governance.attendance_recorded",aggregate_id=docket_id,
                correlation_id=docket_id,payload={"seat_id":seat["seat_id"]})

    def suspend_docket(self, *, agent_token: str, docket_id: str, reason_ref: str) -> None:
        if not isinstance(reason_ref, str) or not reason_ref.strip():
            raise ValueError("Suspension rationale is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._agent(agent_token, _connection=db)
            row = db.execute("SELECT body_id,status FROM governance_dockets WHERE docket_id=?",
                             (docket_id,)).fetchone()
            if row is None:
                raise KeyError(docket_id)
            if row["status"] != "CONVENED":
                raise InstitutionalGovernanceError("Only a convened docket can be suspended")
            seat = self._seat(db, body_id=row["body_id"], agent_id=actor)
            if seat["seat_type"] not in {"chair", "presiding", "secretary"}:
                raise PermissionError("Only the presiding officer may suspend a docket")
            db.execute("UPDATE governance_dockets SET status='SUSPENDED',updated_at=? WHERE docket_id=?",
                       (utc_now(), docket_id))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="runtime-session",domain=row["body_id"],
                event_type="governance.docket_suspended",aggregate_id=docket_id,
                correlation_id=docket_id,payload={"reason_ref":reason_ref})

    def submit_amendment(self, *, agent_token: str, docket_id: str, motion_id: str,
                         amendment_id: str, text: str, evidence_refs: list[str]) -> None:
        if not all(isinstance(x, str) and x.strip() for x in (amendment_id, text)):
            raise ValueError("Amendment identity and text are required")
        if not isinstance(evidence_refs, list) or not evidence_refs or any(
            not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ValueError("Amendment evidence references are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._agent(agent_token, _connection=db)
            docket = db.execute("SELECT body_id,status FROM governance_dockets WHERE docket_id=?",
                                (docket_id,)).fetchone()
            if docket is None:
                raise KeyError(docket_id)
            if docket["status"] != "CONVENED":
                raise InstitutionalGovernanceError("Amendments require a convened docket")
            if not db.execute("SELECT 1 FROM governance_motions WHERE docket_id=? AND motion_id=?",
                              (docket_id, motion_id)).fetchone():
                raise KeyError(motion_id)
            seat = self._seat(db, body_id=docket["body_id"], agent_id=actor)
            if not db.execute("SELECT 1 FROM governance_attendance WHERE docket_id=? AND seat_id=?",
                              (docket_id, seat["seat_id"])).fetchone():
                raise PermissionError("Amendment author must be recorded as attending")
            db.execute("INSERT INTO governance_amendments VALUES(?,?,?,?,?,?,?,?)",
                       (amendment_id, docket_id, motion_id, seat["seat_id"], actor,
                        text.strip(), canonical_json(evidence_refs), utc_now()))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="runtime-session",domain=docket["body_id"],
                event_type="governance.amendment_submitted",aggregate_id=docket_id,
                correlation_id=amendment_id,payload={"motion_id":motion_id,"amendment_id":amendment_id,
                    "evidence_refs":evidence_refs})

    def recuse(self, *, agent_token: str, docket_id: str, reason_ref: str) -> None:
        if not isinstance(reason_ref,str) or not reason_ref.strip():
            raise ValueError("Conflict-of-interest evidence is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._agent(agent_token, _connection=db)
            docket = db.execute("SELECT body_id,status FROM governance_dockets WHERE docket_id=?",
                                (docket_id,)).fetchone()
            if docket is None:raise KeyError(docket_id)
            if docket["status"] != "CONVENED":
                raise InstitutionalGovernanceError("Recusal must be declared during a convened docket")
            seat = self._seat(db, body_id=docket["body_id"], agent_id=actor)
            db.execute("INSERT INTO governance_recusals VALUES(?,?,?,?,?)",
                       (docket_id, seat["seat_id"], reason_ref, actor, utc_now()))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="runtime-session",
                domain=docket["body_id"],event_type="governance.member_recused",
                aggregate_id=docket_id,correlation_id=docket_id,
                payload={"seat_id":seat["seat_id"],"reason_ref":reason_ref})

    def submit_motion(self, *, agent_token: str, docket_id: str, motion_id: str,
                      text: str, evidence_refs: list[str]) -> None:
        if not all(isinstance(x, str) and x.strip() for x in (motion_id, text)):
            raise ValueError("Motion identity and text are required")
        if not isinstance(evidence_refs, list) or not evidence_refs or any(
            not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ValueError("Motion evidence references are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._agent(agent_token, _connection=db)
            docket = db.execute("SELECT body_id,status FROM governance_dockets WHERE docket_id=?",
                                (docket_id,)).fetchone()
            if docket is None:raise KeyError(docket_id)
            if docket["status"] != "CONVENED":
                raise InstitutionalGovernanceError("Motions require a convened docket")
            seat = self._seat(db, body_id=docket["body_id"], agent_id=actor)
            if not db.execute("SELECT 1 FROM governance_attendance WHERE docket_id=? AND seat_id=?",
                              (docket_id, seat["seat_id"])).fetchone():
                raise PermissionError("Motion author must be recorded as attending")
            at=utc_now()
            db.execute("INSERT INTO governance_motions VALUES(?,?,?,?,?,?,?)",
                       (motion_id, docket_id, seat["seat_id"], actor, text.strip(),
                        canonical_json(evidence_refs), at))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="runtime-session",
                domain=docket["body_id"],event_type="governance.motion_submitted",
                aggregate_id=docket_id,correlation_id=motion_id,
                payload={"motion_id":motion_id,"evidence_refs":evidence_refs})

    def vote(self, *, agent_token: str, docket_id: str, motion_id: str,
             choice: str, rationale_ref: str) -> None:
        if choice not in {"FOR", "AGAINST", "ABSTAIN"} or not isinstance(rationale_ref,str) or not rationale_ref.strip():
            raise ValueError("Vote choice and rationale are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._agent(agent_token, _connection=db)
            docket = db.execute("SELECT body_id,status,author_id FROM governance_dockets WHERE docket_id=?",
                                (docket_id,)).fetchone()
            if docket is None:raise KeyError(docket_id)
            if docket["status"] != "CONVENED":
                raise InstitutionalGovernanceError("Votes require a convened docket")
            if actor == docket["author_id"]:
                raise PermissionError("Docket authors cannot vote on their own proposal")
            motion = db.execute("SELECT agent_id FROM governance_motions WHERE docket_id=? AND motion_id=?",
                                (docket_id, motion_id)).fetchone()
            if motion is None:raise KeyError(motion_id)
            if motion["agent_id"] == actor:
                raise PermissionError("Motion authors cannot vote on their own motion")
            seat = self._seat(db, body_id=docket["body_id"], agent_id=actor, voting=True)
            if not db.execute("SELECT 1 FROM governance_attendance WHERE docket_id=? AND seat_id=?",
                              (docket_id, seat["seat_id"])).fetchone():
                raise PermissionError("Voting requires recorded attendance")
            if db.execute("SELECT 1 FROM governance_recusals WHERE docket_id=? AND seat_id=?",
                          (docket_id, seat["seat_id"])).fetchone():
                raise PermissionError("Recused seats cannot vote")
            at=utc_now()
            db.execute("INSERT INTO governance_votes VALUES(?,?,?,?,?,?,?)",
                       (docket_id, motion_id, seat["seat_id"], actor, choice, rationale_ref, at))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="runtime-session",
                domain=docket["body_id"],event_type="governance.vote_cast",
                aggregate_id=docket_id,correlation_id=motion_id,
                payload={"seat_id":seat["seat_id"],"choice":choice,"rationale_ref":rationale_ref})

    def close_docket(self, *, agent_token: str, docket_id: str, motion_id: str) -> dict[str, Any]:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._agent(agent_token, _connection=db)
            docket = db.execute("SELECT * FROM governance_dockets WHERE docket_id=?",
                                (docket_id,)).fetchone()
            if docket is None:
                raise KeyError(docket_id)
            if docket["status"] != "CONVENED":
                raise InstitutionalGovernanceError("Only a convened docket can be closed")
            chair = self._seat(db, body_id=docket["body_id"], agent_id=actor)
            if chair["seat_type"] not in {"chair", "presiding", "secretary"}:
                raise PermissionError("Only the presiding officer may close a docket")
            if not db.execute("SELECT 1 FROM governance_attendance WHERE docket_id=? AND seat_id=?",
                              (docket_id, chair["seat_id"])).fetchone():
                raise PermissionError("Presiding officer must be recorded as attending")
            motion = db.execute("SELECT * FROM governance_motions WHERE docket_id=? AND motion_id=?",
                                (docket_id, motion_id)).fetchone()
            if motion is None:
                raise KeyError(motion_id)
            policy = json.loads(docket["policy_json"])
            eligible = db.execute("""SELECT COUNT(*) FROM governance_seats
                WHERE body_id=? AND active=1 AND voting=1 AND starts_at<=?
                AND (ends_at IS NULL OR ends_at>?)""",
                (docket["body_id"], utc_now(), utc_now())).fetchone()[0]
            attendance = db.execute("""SELECT COUNT(*) FROM governance_attendance a
                JOIN governance_seats s ON s.seat_id=a.seat_id
                WHERE a.docket_id=? AND s.voting=1 AND s.active=1
                AND s.starts_at<=? AND (s.ends_at IS NULL OR s.ends_at>?)
                AND NOT EXISTS(SELECT 1 FROM governance_recusals r
                    WHERE r.docket_id=a.docket_id AND r.seat_id=a.seat_id)""",
                (docket_id, utc_now(), utc_now())).fetchone()[0]
            votes = db.execute("""SELECT v.choice,COUNT(*) FROM governance_votes v
                JOIN governance_seats s ON s.seat_id=v.seat_id
                WHERE v.docket_id=? AND v.motion_id=? AND s.active=1
                AND s.starts_at<=? AND (s.ends_at IS NULL OR s.ends_at>?)
                AND NOT EXISTS(SELECT 1 FROM governance_recusals r
                    WHERE r.docket_id=v.docket_id AND r.seat_id=v.seat_id)
                GROUP BY v.choice""", (docket_id, motion_id, utc_now(), utc_now())).fetchall()
            tally = {row[0]: row[1] for row in votes}
            quorum_percent = float(policy.get("quorum_percent", 50))
            quorum_required = max(1, math.ceil(eligible * quorum_percent / 100))
            quorum_met = eligible > 0 and attendance >= quorum_required
            cast = tally.get("FOR", 0) + tally.get("AGAINST", 0)
            threshold = float(policy.get("high_impact_majority", 0.667)
                              if docket["impact"] in {"HIGH", "CRITICAL"}
                              else policy.get("ordinary_majority", 0.5))
            passed = quorum_met and cast > 0 and tally.get("FOR", 0) / cast >= threshold
            outcome = "APPROVED_PENDING_OWNER" if passed and docket["requires_owner"] else (
                "APPROVED" if passed else "REJECTED")
            amendments = db.execute("""SELECT amendment_id,agent_id,text,evidence_json
                FROM governance_amendments WHERE docket_id=? AND motion_id=? ORDER BY created_at,amendment_id""",
                (docket_id, motion_id)).fetchall()
            amendment_records = [{"amendment_id": row["amendment_id"], "agent_id": row["agent_id"],
                "text": row["text"], "evidence_refs": json.loads(row["evidence_json"])}
                for row in amendments]
            digest_material = {"docket_id": docket_id, "motion_id": motion_id,
                "policy": policy, "eligible": eligible, "attendance": attendance,
                "tally": tally, "amendments": amendment_records,
                "quorum_met": quorum_met, "threshold": threshold, "outcome": outcome}
            import hashlib
            digest = hashlib.sha256(canonical_json(digest_material).encode("utf-8")).hexdigest()
            resolved_at=utc_now()
            db.execute("UPDATE governance_dockets SET status='CLOSED',updated_at=? WHERE docket_id=?",
                       (resolved_at, docket_id))
            db.execute("""INSERT INTO governance_resolutions
                (docket_id,motion_id,outcome,tally_json,decision_digest,owner_decision,
                 owner_rationale_ref,resolved_at) VALUES(?,?,?,?,?,NULL,NULL,?)""",
                (docket_id, motion_id, outcome, canonical_json({**tally, "eligible": eligible,
                 "attendance": attendance, "quorum_met": quorum_met, "threshold": threshold}),
                 digest, resolved_at))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="runtime-session",
                domain=docket["body_id"],event_type="governance.docket_resolved",
                aggregate_id=docket_id,correlation_id=docket_id,
                payload={"motion_id":motion_id,"outcome":outcome,"decision_digest":digest,
                         "tally":tally,"quorum_met":quorum_met})
        return {"docket_id": docket_id, "outcome": outcome, "decision_digest": digest,
                "tally": tally, "eligible": eligible, "attendance": attendance,
                "quorum_met": quorum_met, "threshold": threshold}

    def ratify_resolution(self, *, owner_token: str, docket_id: str,
                          decision: str, rationale_ref: str) -> None:
        if decision not in {"RATIFY", "REJECT", "REQUEST_REASSESSMENT"}:
            raise ValueError("Unsupported Owner decision")
        if not isinstance(rationale_ref, str) or not rationale_ref.strip():
            raise ValueError("Owner rationale evidence is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            row = db.execute("""SELECT r.outcome,r.decision_digest,d.body_id,d.requires_owner
                FROM governance_resolutions r JOIN governance_dockets d USING(docket_id)
                WHERE r.docket_id=?""", (docket_id,)).fetchone()
            if row is None:
                raise KeyError(docket_id)
            if row["outcome"] != "APPROVED_PENDING_OWNER" or not row["requires_owner"]:
                raise InstitutionalGovernanceError("Resolution is not awaiting Owner ratification")
            final = "RATIFIED" if decision == "RATIFY" else (
                "OWNER_REJECTED" if decision == "REJECT" else "REASSESSMENT_REQUESTED")
            ratified_at = utc_now() if decision == "RATIFY" else None
            db.execute("""UPDATE governance_resolutions SET outcome=?,owner_decision=?,
                owner_rationale_ref=?,owner_ratified_at=?
                WHERE docket_id=? AND owner_decision IS NULL""",
                (final, decision, rationale_ref, ratified_at, docket_id))
            if db.execute("SELECT changes()").fetchone()[0] != 1:
                raise InstitutionalGovernanceError("Resolution already received an Owner decision")
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="owner-session",
                domain=row["body_id"],event_type="governance.owner_ratification",
                aggregate_id=docket_id,correlation_id=docket_id,
                payload={"decision":decision,"rationale_ref":rationale_ref,
                         "decision_digest":row["decision_digest"],"final_status":final})

    def get_resolution(self, docket_id: str) -> dict[str, Any]:
        with self._connect() as db:
            row = db.execute("""SELECT d.docket_id,d.body_id,d.title,d.status,
                r.motion_id,r.outcome,r.tally_json,r.decision_digest,r.owner_decision,
                r.owner_rationale_ref,r.resolved_at,r.owner_ratified_at
                FROM governance_dockets d LEFT JOIN governance_resolutions r USING(docket_id)
                WHERE d.docket_id=?""", (docket_id,)).fetchone()
        if row is None:
            raise KeyError(docket_id)
        return dict(row) | {"tally": json.loads(row["tally_json"]) if row["tally_json"] else None}

    def require_owner_ratified_resolution(self, *, owner_token: str,
                                          docket_id: str,
                                          required_evidence_refs: list[str] | None = None,
                                          _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        """Return a fresh FGT proof; an optional caller transaction makes check-and-consume atomic."""
        self._owner(owner_token)
        if not isinstance(docket_id, str) or not docket_id.strip():
            raise ValueError("Governance docket ID is required")
        required = [] if required_evidence_refs is None else required_evidence_refs
        if not isinstance(required, list) or any(
            not isinstance(ref, str) or not ref.strip() for ref in required
        ):
            raise ValueError("Required governance evidence bindings must be non-empty strings")

        def load_proof_row(db: sqlite3.Connection) -> sqlite3.Row | None:
            return db.execute("""SELECT r.docket_id,r.outcome,r.owner_decision,
                r.decision_digest,r.owner_rationale_ref,r.resolved_at,r.owner_ratified_at,
                d.evidence_json,i.invalidated_at
                FROM governance_resolutions r
                JOIN governance_dockets d ON d.docket_id=r.docket_id
                LEFT JOIN governance_ratification_invalidations i ON i.docket_id=r.docket_id
                WHERE r.docket_id=?""", (docket_id.strip(),)).fetchone()

        if _connection is None:
            with self._connect() as db:
                row = load_proof_row(db)
        else:
            row = load_proof_row(_connection)
        if row is None:
            raise KeyError(docket_id)
        if row["outcome"] != "RATIFIED" or row["owner_decision"] != "RATIFY":
            raise PermissionError("A closed, FGT-ratified resolution is required")
        if row["invalidated_at"] is not None:
            raise PermissionError("Owner ratification has been explicitly invalidated")
        try:
            ratified_time = datetime.fromisoformat(str(row["owner_ratified_at"]).replace("Z", "+00:00"))
            current_time = datetime.fromisoformat(utc_now().replace("Z", "+00:00"))
            if ratified_time.tzinfo is None or current_time.tzinfo is None:
                raise ValueError("Timezone-aware timestamps are required")
        except (TypeError, ValueError) as exc:
            raise InstitutionalGovernanceError("Owner ratification timestamp is missing or invalid") from exc
        age_seconds = (current_time - ratified_time).total_seconds()
        if age_seconds < -self.ratification_future_skew_seconds:
            raise PermissionError("Owner ratification timestamp is in the future")
        expired = (age_seconds > self.ratification_max_age_seconds
                   if self.ratification_expiry_boundary_inclusive
                   else age_seconds >= self.ratification_max_age_seconds)
        if expired:
            raise PermissionError("Owner ratification has expired; a fresh FGT decision is required")
        digest = row["decision_digest"]
        if not isinstance(digest, str) or len(digest) != 64:
            raise InstitutionalGovernanceError("Ratified governance decision has no canonical digest")
        docket_refs = set(json.loads(row["evidence_json"]))
        missing = sorted(set(required) - docket_refs)
        if missing:
            raise PermissionError("Ratified docket is not bound to the exact target: " + ", ".join(missing))
        return {
            "docket_id": row["docket_id"],
            "decision_digest": digest,
            "owner_decision": row["owner_decision"],
            "owner_rationale_ref": row["owner_rationale_ref"],
            "resolved_at": row["resolved_at"],
            "owner_ratified_at": row["owner_ratified_at"],
            "resolution_status": row["outcome"],
            "bound_evidence_refs": sorted(set(required)),
        }

    def invalidate_owner_ratification(self, *, owner_token: str, docket_id: str,
                                      evidence_ref: str, reason: str) -> None:
        """Permanently invalidate a ratification; this action is append-only."""
        if not isinstance(docket_id, str) or not docket_id.strip():
            raise ValueError("Governance docket ID is required")
        if not isinstance(evidence_ref, str) or not evidence_ref.strip() or len(evidence_ref) > 500:
            raise ValueError("Ratification invalidation evidence must be non-empty and bounded")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 1000:
            raise ValueError("Ratification invalidation reason must be non-empty and bounded")
        now = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            row = db.execute(
                "SELECT outcome,owner_decision FROM governance_resolutions WHERE docket_id=?",
                (docket_id.strip(),),
            ).fetchone()
            if row is None:
                raise KeyError(docket_id)
            if row["outcome"] != "RATIFIED" or row["owner_decision"] != "RATIFY":
                raise PermissionError("Only a ratified Owner decision can be invalidated")
            db.execute("""INSERT INTO governance_ratification_invalidations
                (docket_id,invalidated_at,invalidated_by,evidence_ref,reason)
                VALUES(?,?,?,?,?)""",
                (docket_id.strip(), now, actor, evidence_ref.strip(), reason.strip()))
            self.ledger.append_in_transaction(
                db, actor_id=actor, actor_version="owner-session",
                domain="institutional-governance", event_type="governance.ratification_invalidated",
                aggregate_id=docket_id.strip(), correlation_id=docket_id.strip(),
                payload={"evidence_ref": evidence_ref.strip(), "reason": reason.strip()},
            )

    @staticmethod
    def _journal_refs(values: list[str], field: str, *, required: bool = False) -> list[str]:
        if not isinstance(values,list) or (required and not values) or len(values)>50 or any(
            not isinstance(value,str) or not value.strip() or len(value)>500 for value in values
        ):
            raise ValueError(f"{field} must contain bounded non-empty evidence references")
        return values

    def append_decision_context(self, *, owner_token: str, docket_id: str,
                                context_refs: list[str], alternatives: list[dict[str, Any]],
                                assumptions: list[str], dissent_refs: list[str],
                                risks: list[str], recommendation_ref: str,
                                implementation_refs: list[str] | None = None) -> dict[str, Any]:
        if not isinstance(docket_id,str) or not docket_id.strip():
            raise ValueError("docket_id is required")
        context_refs=self._journal_refs(context_refs,"context_refs",required=True)
        dissent_refs=self._journal_refs(dissent_refs,"dissent_refs")
        implementation_refs=self._journal_refs(implementation_refs or [],"implementation_refs")
        if not isinstance(alternatives,list) or not alternatives or len(alternatives)>20:
            raise ValueError("At least one bounded alternative is required")
        normalized_alternatives=[]
        for alternative in alternatives:
            if not isinstance(alternative,dict) or not isinstance(alternative.get("label"),str) or not alternative["label"].strip():
                raise ValueError("Each alternative requires a label")
            refs=self._journal_refs(alternative.get("evidence_refs",[]),"alternative.evidence_refs")
            normalized_alternatives.append({"label":alternative["label"].strip(),"evidence_refs":refs})
        for field,values in (("assumptions",assumptions),("risks",risks)):
            if not isinstance(values,list) or len(values)>50 or any(
                not isinstance(value,str) or not value.strip() or len(value)>1000 for value in values
            ):
                raise ValueError(f"{field} must contain bounded non-empty statements")
        if not isinstance(recommendation_ref,str) or not recommendation_ref.strip():
            raise ValueError("recommendation_ref is required")
        at=utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            row=db.execute("""SELECT d.title,d.question,d.evidence_json,r.decision_digest,
                r.owner_decision,r.owner_rationale_ref,r.outcome
                FROM governance_dockets d JOIN governance_resolutions r USING(docket_id)
                WHERE d.docket_id=?""",(docket_id,)).fetchone()
            if row is None:raise KeyError(docket_id)
            if row["owner_decision"] is None or row["outcome"] not in {
                "RATIFIED","OWNER_REJECTED","REASSESSMENT_REQUESTED"
            }:
                raise InstitutionalGovernanceError("Decision context can be journaled only after an authenticated FGT decision")
            if db.execute("""SELECT 1 FROM governance_decision_journal
                WHERE docket_id=? AND event_type='CONTEXT_RECORDED'""",(docket_id,)).fetchone():
                raise InstitutionalGovernanceError("Decision context is already journaled; append a new linked docket for reconsideration")
            payload={"title":row["title"],"question":row["question"],
                "canonical_evidence_refs":json.loads(row["evidence_json"]),
                "context_refs":context_refs,"alternatives":normalized_alternatives,
                "assumptions":assumptions,"dissent_refs":dissent_refs,"risks":risks,
                "recommendation_ref":recommendation_ref,"implementation_refs":implementation_refs,
                "decision_digest":row["decision_digest"],"owner_decision":row["owner_decision"],
                "owner_rationale_ref":row["owner_rationale_ref"],"resolution_outcome":row["outcome"]}
            digest=hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
            entry_id="dj-"+secrets.token_hex(16)
            db.execute("""INSERT INTO governance_decision_journal
                (entry_id,docket_id,event_type,actor_id,at,payload_json,payload_digest)
                VALUES(?,?,'CONTEXT_RECORDED',?,?,?,?)""",
                (entry_id,docket_id,actor,at,canonical_json(payload),digest))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="owner-session",
                domain="governance",event_type="governance.decision_context_journaled",
                aggregate_id=docket_id,correlation_id=entry_id,
                payload={"entry_id":entry_id,"decision_digest":row["decision_digest"],
                         "payload_digest":digest,"owner_decision":row["owner_decision"]})
        return {"entry_id":entry_id,"docket_id":docket_id,"event_type":"CONTEXT_RECORDED",
                "at":at,"payload_digest":digest}

    def link_implementation(self, *, owner_token: str, docket_id: str,
                            mission_id: str, version_id: str,
                            review_case_id: str) -> dict[str, Any]:
        """Bind a ratified decision to an Owner-approved mission and independently reviewed immutable artifact version."""
        for value, field in ((docket_id, "docket_id"), (mission_id, "mission_id"),
                             (version_id, "version_id"), (review_case_id, "review_case_id")):
            if not isinstance(value, str) or not value.strip() or len(value) > 200:
                raise ValueError(f"{field} must be a bounded non-empty identifier")
        at = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            decision = db.execute("""SELECT d.author_id,r.outcome,r.owner_decision,r.decision_digest
                FROM governance_dockets d JOIN governance_resolutions r USING(docket_id)
                WHERE d.docket_id=?""", (docket_id,)).fetchone()
            if decision is None or decision["outcome"] != "RATIFIED" or decision["owner_decision"] != "RATIFY":
                raise InstitutionalGovernanceError("Implementation can be linked only to an FGT-ratified decision")
            if not db.execute("""SELECT 1 FROM governance_decision_journal
                WHERE docket_id=? AND event_type='CONTEXT_RECORDED'""", (docket_id,)).fetchone():
                raise InstitutionalGovernanceError("Append the decision context before linking implementation")
            try:
                mission = db.execute("""SELECT mission_id,title,department,status,acceptance_json,
                    owner_approval_required,approval_ref,created_by
                    FROM missions WHERE mission_id=?""", (mission_id,)).fetchone()
                approval = db.execute("""SELECT approval_ref,approved_by,action_digest,approved_at
                    FROM mission_approvals WHERE mission_id=? AND approved_by=?
                    ORDER BY approved_at DESC LIMIT 1""", (mission_id, self.owner_id)).fetchone()
                version = db.execute("""SELECT version_id,asset_id,product_version,asset_registry_version,
                    development_plan_id,artifact_ref,artifact_sha256,metadata_json,metadata_sha256,owner_id
                    FROM product_versions WHERE version_id=?""", (version_id,)).fetchone()
                review_case = db.execute("""SELECT case_id,asset_id,version_id,product_version,
                    artifact_ref,artifact_sha256,author_id,authorship_evidence_json,
                    source_metadata_sha256 FROM asset_review_cases WHERE case_id=?""",
                    (review_case_id,)).fetchone()
                review_decisions = db.execute("""SELECT category,reviewer_id,decision,payload_sha256
                    FROM asset_review_decisions WHERE case_id=? ORDER BY category""",
                    (review_case_id,)).fetchall()
            except sqlite3.OperationalError as exc:
                raise InstitutionalGovernanceError("Canonical mission, product-version and asset-review registries must be initialized") from exc
            if mission is None or mission["owner_approval_required"] != 1 or approval is None:
                raise InstitutionalGovernanceError("Implementation task must have a recorded FGT approval")
            if mission["approval_ref"] is not None and mission["approval_ref"] != approval["approval_ref"]:
                raise InstitutionalGovernanceError("Mission status projection does not match its canonical Owner approval record")
            if mission["status"] not in {"PLANNED","AWAITING_APPROVAL","QUEUED","RUNNING","BLOCKED","AWAITING_REVIEW","COMPLETED","FAILED"}:
                raise InstitutionalGovernanceError("Implementation task is not in a linkable lifecycle state")
            if version is None:
                raise InstitutionalGovernanceError("Exact immutable product version does not exist")
            metadata_digest = hashlib.sha256(version["metadata_json"].encode("utf-8")).hexdigest()
            if metadata_digest != version["metadata_sha256"]:
                raise InstitutionalGovernanceError("Product version metadata integrity check failed")
            if (version["artifact_ref"] != "sha256:" + version["artifact_sha256"]
                    or not re.fullmatch(r"[0-9a-f]{64}", version["artifact_sha256"])):
                raise InstitutionalGovernanceError("Product artifact reference and SHA-256 digest do not match")
            if version["owner_id"] != self.owner_id or not re.fullmatch(r"pv-[0-9a-f]{32}", version_id):
                raise InstitutionalGovernanceError("Product version is not owned by FGT or has an invalid identity")
            if review_case is None or (
                review_case["version_id"] != version_id
                or review_case["asset_id"] != version["asset_id"]
                or review_case["product_version"] != version["product_version"]
                or review_case["artifact_ref"] != version["artifact_ref"]
                or review_case["artifact_sha256"] != version["artifact_sha256"]
                or review_case["source_metadata_sha256"] != version["metadata_sha256"]
            ):
                raise InstitutionalGovernanceError("Independent review case does not match the exact product artifact/version")
            try:
                authorship_refs = json.loads(review_case["authorship_evidence_json"])
            except (TypeError, json.JSONDecodeError) as exc:
                raise InstitutionalGovernanceError("Independent artifact review lacks valid authorship evidence") from exc
            if not isinstance(authorship_refs, list) or not authorship_refs or any(
                not isinstance(ref, str) or not ref.strip() for ref in authorship_refs
            ):
                raise InstitutionalGovernanceError("Independent artifact review requires non-empty authorship evidence")
            expected_categories = {"FUNCTIONAL","TECHNICAL","SECURITY","LICENSE"}
            decisions_by_category = {row["category"]: row for row in review_decisions}
            reviewers = [row["reviewer_id"] for row in review_decisions]
            if (set(decisions_by_category) != expected_categories
                    or any(row["decision"] != "APPROVED" for row in review_decisions)
                    or len(set(reviewers)) != len(reviewers)
                    or review_case["author_id"] in reviewers):
                raise InstitutionalGovernanceError("All four independent artifact-review categories must be APPROVED by distinct non-authors")
            mission_acceptance = json.loads(mission["acceptance_json"])
            mission_snapshot = {
                "mission_id": mission["mission_id"], "title": mission["title"],
                "department": mission["department"], "status_at_link": mission["status"],
                "acceptance": mission_acceptance, "created_by": mission["created_by"],
                "owner_approval_required": bool(mission["owner_approval_required"]),
                "approval_ref": approval["approval_ref"],
                "approval_action_digest": approval["action_digest"],
                "approved_by": approval["approved_by"], "approved_at": approval["approved_at"],
            }
            mission_digest = hashlib.sha256(canonical_json(mission_snapshot).encode("utf-8")).hexdigest()
            version_snapshot = {
                "version_id": version["version_id"], "asset_id": version["asset_id"],
                "product_version": version["product_version"],
                "asset_registry_version": version["asset_registry_version"],
                "development_plan_id": version["development_plan_id"],
                "artifact_ref": version["artifact_ref"],
                "artifact_sha256": version["artifact_sha256"],
                "metadata_sha256": version["metadata_sha256"],
            }
            review_snapshot = {
                "review_case_id": review_case_id,
                "author_id": review_case["author_id"],
                "reviewer_ids": sorted(reviewers),
                "decisions": {key: decisions_by_category[key]["decision"] for key in sorted(expected_categories)},
                "decision_digests": {key: decisions_by_category[key]["payload_sha256"] for key in sorted(expected_categories)},
            }
            existing = db.execute("""SELECT payload_json FROM governance_decision_journal
                WHERE docket_id=? AND event_type='IMPLEMENTATION_LINKED'""", (docket_id,)).fetchall()
            for row in existing:
                payload = json.loads(row["payload_json"])
                if payload.get("mission_id") == mission_id or payload.get("version_id") == version_id:
                    raise InstitutionalGovernanceError("Mission and product version may each be linked only once per decision")
            payload = {
                "mission_id": mission_id, "mission_snapshot": mission_snapshot,
                "mission_snapshot_sha256": mission_digest, "version": version_snapshot,
                "review": review_snapshot, "decision_digest": decision["decision_digest"],
                "linked_by": actor, "linked_at": at,
            }
            digest = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
            entry_id = "dj-" + secrets.token_hex(16)
            db.execute("""INSERT INTO governance_decision_journal
                (entry_id,docket_id,event_type,actor_id,at,payload_json,payload_digest)
                VALUES(?,?,'IMPLEMENTATION_LINKED',?,?,?,?)""",
                (entry_id, docket_id, actor, at, canonical_json(payload), digest))
            self.ledger.append_in_transaction(db, actor_id=actor, actor_version="owner-session",
                domain="governance", event_type="governance.implementation_linked",
                aggregate_id=docket_id, correlation_id=entry_id,
                payload={"entry_id": entry_id, "mission_id": mission_id,
                         "version_id": version_id, "payload_digest": digest})
        return {"link_id": entry_id, "docket_id": docket_id, "mission_id": mission_id,
                "version_id": version_id, "mission_snapshot_sha256": mission_digest,
                "payload_digest": digest, "status": "LINKED_TO_RATIFIED_DECISION"}

    def review_implementation(self, *, agent_token: str, docket_id: str,
                              link_id: str, review_state: str,
                              rationale_ref: str, evidence_refs: list[str]) -> dict[str, Any]:
        if not isinstance(review_state, str) or review_state not in {"ACCEPTED","REWORK_REQUIRED","REJECTED"}:
            raise ValueError("Unsupported post-implementation review state")
        if not isinstance(rationale_ref, str) or not rationale_ref.strip() or len(rationale_ref) > 500:
            raise ValueError("A bounded review rationale reference is required")
        evidence_refs = self._journal_refs(evidence_refs, "evidence_refs", required=True)
        at = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            claims, principal = self.runtime_sessions.verify(agent_token, _connection=db)
            reviewer_id = getattr(principal, "agent_id", None)
            if not isinstance(reviewer_id, str) or reviewer_id not in self.agent_ids:
                raise PermissionError("Implementation reviewer must be a registered institutional agent")
            allowed_departments = {"whetzy-audit","financial-audit","global-audit","research-ventures"}
            allowed_skills = {"quality-assurance","systematic-review","audit-trail-integrity"}
            if not (set(getattr(principal, "departments", ())) & allowed_departments
                    and set(getattr(principal, "skills", ())) & allowed_skills):
                raise PermissionError("Independent implementation review requires an approved audit/research department and review competency")
            link = db.execute("""SELECT payload_json FROM governance_decision_journal
                WHERE entry_id=? AND docket_id=? AND event_type='IMPLEMENTATION_LINKED'""",
                (link_id, docket_id)).fetchone()
            if link is None:
                raise InstitutionalGovernanceError("Unknown implementation link")
            payload = json.loads(link["payload_json"])
            mission_id = payload["mission_id"]
            version_id = payload["version"]["version_id"]
            review_case_id = payload["review"]["review_case_id"]
            docket = db.execute("SELECT author_id FROM governance_dockets WHERE docket_id=?",
                                (docket_id,)).fetchone()
            mission = db.execute("""SELECT mission_id,title,department,status,acceptance_json,
                owner_approval_required,created_by FROM missions WHERE mission_id=?""",
                (mission_id,)).fetchone()
            approval = db.execute("""SELECT approval_ref,approved_by,action_digest,approved_at
                FROM mission_approvals WHERE mission_id=? AND approved_by=?
                ORDER BY approved_at DESC LIMIT 1""", (mission_id, self.owner_id)).fetchone()
            version = db.execute("""SELECT owner_id,artifact_ref,artifact_sha256,metadata_json,metadata_sha256
                FROM product_versions WHERE version_id=?""", (version_id,)).fetchone()
            case = db.execute("""SELECT author_id,version_id,artifact_ref,artifact_sha256,
                source_metadata_sha256 FROM asset_review_cases WHERE case_id=?""",
                (review_case_id,)).fetchone()
            prior_reviewers = {row[0] for row in db.execute(
                "SELECT reviewer_id FROM asset_review_decisions WHERE case_id=?",
                (review_case_id,)).fetchall()}
            if mission is None or mission["status"] not in {"COMPLETED","FAILED"}:
                raise InstitutionalGovernanceError("Post-implementation review requires a terminal mission status")
            linked_mission = payload["mission_snapshot"]
            current_acceptance = json.loads(mission["acceptance_json"])
            if (mission["mission_id"] != linked_mission["mission_id"]
                    or mission["title"] != linked_mission["title"]
                    or mission["department"] != linked_mission["department"]
                    or current_acceptance != linked_mission["acceptance"]
                    or mission["created_by"] != linked_mission["created_by"]
                    or bool(mission["owner_approval_required"]) != linked_mission["owner_approval_required"]
                    or approval is None or approval["approval_ref"] != linked_mission["approval_ref"]
                    or approval["action_digest"] != linked_mission["approval_action_digest"]
                    or approval["approved_by"] != self.owner_id):
                raise InstitutionalGovernanceError("Implementation task no longer matches its ratified decision snapshot")
            linked_version = payload["version"]
            if (version is None or version["owner_id"] != self.owner_id
                    or version["artifact_ref"] != linked_version["artifact_ref"]
                    or version["artifact_sha256"] != linked_version["artifact_sha256"]
                    or version["metadata_sha256"] != linked_version["metadata_sha256"]
                    or hashlib.sha256(version["metadata_json"].encode("utf-8")).hexdigest() != version["metadata_sha256"]
                    or version["artifact_ref"] != "sha256:" + version["artifact_sha256"]):
                raise InstitutionalGovernanceError("Implementation artifact version no longer matches the immutable decision link")
            if (case is None or case["version_id"] != version_id
                    or case["artifact_ref"] != version["artifact_ref"]
                    or case["artifact_sha256"] != version["artifact_sha256"]
                    or case["source_metadata_sha256"] != version["metadata_sha256"]):
                raise InstitutionalGovernanceError("Independent review case no longer matches the linked artifact version")
            if review_state == "ACCEPTED" and mission["status"] != "COMPLETED":
                raise InstitutionalGovernanceError("A failed implementation cannot receive ACCEPTED review")
            if (reviewer_id in {self.owner_id, docket["author_id"], mission["created_by"],
                                case["author_id"], version["owner_id"]}
                    or reviewer_id in prior_reviewers):
                raise PermissionError("Post-implementation reviewer must be independent of decision, task and artifact authors/reviewers")
            existing = db.execute("""SELECT payload_json FROM governance_decision_journal
                WHERE docket_id=? AND event_type='IMPLEMENTATION_REVIEWED'""", (docket_id,)).fetchall()
            if any(json.loads(row["payload_json"]).get("link_id") == link_id for row in existing):
                raise InstitutionalGovernanceError("This implementation link already has an immutable post-implementation review")
            review_payload = {
                "link_id": link_id, "mission_id": mission_id, "version_id": version_id,
                "reviewer_id": reviewer_id, "review_state": review_state,
                "mission_terminal_status": mission["status"],
                "rationale_ref": rationale_ref.strip(), "evidence_refs": evidence_refs,
                "reviewed_at": at,
            }
            digest = hashlib.sha256(canonical_json(review_payload).encode("utf-8")).hexdigest()
            entry_id = "dj-" + secrets.token_hex(16)
            db.execute("""INSERT INTO governance_decision_journal
                (entry_id,docket_id,event_type,actor_id,at,payload_json,payload_digest)
                VALUES(?,?,'IMPLEMENTATION_REVIEWED',?,?,?,?)""",
                (entry_id, docket_id, reviewer_id, at, canonical_json(review_payload), digest))
            self.ledger.append_in_transaction(db, actor_id=reviewer_id, actor_version="runtime-session",
                domain="governance", event_type="governance.implementation_reviewed",
                aggregate_id=docket_id, correlation_id=entry_id,
                payload={"entry_id": entry_id, "link_id": link_id,
                         "review_state": review_state, "payload_digest": digest})
        return {"review_id": entry_id, "link_id": link_id, "review_state": review_state,
                "reviewer_id": reviewer_id, "payload_digest": digest}

    def append_decision_outcome(self, *, owner_token: str, docket_id: str,
                                outcome: str, outcome_refs: list[str],
                                implementation_refs: list[str] | None = None) -> dict[str, Any]:
        if not isinstance(outcome,str) or not outcome.strip() or len(outcome)>2000:
            raise ValueError("A bounded post-decision outcome statement is required")
        outcome_refs=self._journal_refs(outcome_refs,"outcome_refs",required=True)
        implementation_refs=self._journal_refs(implementation_refs or [],"implementation_refs")
        at=utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            if not db.execute("SELECT 1 FROM governance_dockets WHERE docket_id=?",(docket_id,)).fetchone():
                raise KeyError(docket_id)
            if not db.execute("""SELECT 1 FROM governance_decision_journal
                WHERE docket_id=? AND event_type='CONTEXT_RECORDED'""",(docket_id,)).fetchone():
                raise InstitutionalGovernanceError("Decision context must be recorded before its outcome")
            if db.execute("""SELECT 1 FROM governance_decision_journal
                WHERE docket_id=? AND event_type='OUTCOME_RECORDED'""",(docket_id,)).fetchone():
                raise InstitutionalGovernanceError("Decision outcome is append-only and already recorded")
            linked_rows = db.execute("""SELECT entry_id,payload_json FROM governance_decision_journal
                WHERE docket_id=? AND event_type='IMPLEMENTATION_LINKED'""", (docket_id,)).fetchall()
            implementation_reviews = []
            if linked_rows:
                linked_missions = set()
                for linked in linked_rows:
                    linked_payload = json.loads(linked["payload_json"])
                    linked_missions.add(linked_payload["mission_id"])
                    review_rows = db.execute("""SELECT payload_json FROM governance_decision_journal
                        WHERE docket_id=? AND event_type='IMPLEMENTATION_REVIEWED'""", (docket_id,)).fetchall()
                    review_payload = next((json.loads(item["payload_json"]) for item in review_rows
                        if json.loads(item["payload_json"]).get("link_id") == linked["entry_id"]), None)
                    if review_payload is None:
                        raise InstitutionalGovernanceError("Every linked implementation task requires an independent post-implementation review")
                    implementation_reviews.append({
                        "link_id": linked["entry_id"], "mission_id": linked_payload["mission_id"],
                        "review_state": review_payload["review_state"],
                        "review_id": next(item["entry_id"] for item in db.execute(
                            "SELECT entry_id,payload_json FROM governance_decision_journal WHERE docket_id=? AND event_type='IMPLEMENTATION_REVIEWED'",
                            (docket_id,)).fetchall()
                            if json.loads(item["payload_json"]).get("link_id") == linked["entry_id"]),
                    })
                if not linked_missions.issubset(set(implementation_refs)):
                    raise InstitutionalGovernanceError("Outcome must reference every linked implementation mission")
            payload={"outcome":outcome.strip(),"outcome_refs":outcome_refs,
                     "implementation_refs":implementation_refs,
                     "implementation_reviews":implementation_reviews}
            digest=hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
            entry_id="dj-"+secrets.token_hex(16)
            db.execute("""INSERT INTO governance_decision_journal
                (entry_id,docket_id,event_type,actor_id,at,payload_json,payload_digest)
                VALUES(?,?,'OUTCOME_RECORDED',?,?,?,?)""",
                (entry_id,docket_id,actor,at,canonical_json(payload),digest))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="owner-session",
                domain="governance",event_type="governance.decision_outcome_journaled",
                aggregate_id=docket_id,correlation_id=entry_id,
                payload={"entry_id":entry_id,"payload_digest":digest})
        return {"entry_id":entry_id,"docket_id":docket_id,"event_type":"OUTCOME_RECORDED",
                "at":at,"payload_digest":digest}

    def list_decision_journal(self, *, owner_token: str, docket_id: str) -> dict[str, Any]:
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_token, _connection=db)
            docket=db.execute("""SELECT docket_id,body_id,title,question,evidence_json
                FROM governance_dockets WHERE docket_id=?""",(docket_id,)).fetchone()
            if docket is None:raise KeyError(docket_id)
            resolution=db.execute("""SELECT outcome,decision_digest,owner_decision,
                owner_rationale_ref,resolved_at FROM governance_resolutions WHERE docket_id=?""",
                (docket_id,)).fetchone()
            rows=db.execute("""SELECT entry_id,event_type,actor_id,at,payload_json,payload_digest
                FROM governance_decision_journal WHERE docket_id=? ORDER BY at,entry_id""",
                (docket_id,)).fetchall()
        return {"docket":{"docket_id":docket["docket_id"],"body_id":docket["body_id"],
                "title":docket["title"],"question":docket["question"],
                "evidence_refs":json.loads(docket["evidence_json"])},
            "canonical_resolution":dict(resolution) if resolution else None,
            "journal":[{"entry_id":row["entry_id"],"event_type":row["event_type"],
                "actor_id":row["actor_id"],"at":row["at"],
                "payload":json.loads(row["payload_json"]),"payload_digest":row["payload_digest"]}
                for row in rows]}

    def list_agent_seats(self, *, agent_token: str) -> dict[str, Any]:
        """List only the authenticated agent's currently active governance seats."""
        actor = self._agent(agent_token)
        now = utc_now()
        with self._connect() as db:
            rows = db.execute("""SELECT s.seat_id,s.body_id,b.name AS body_name,
                s.seat_type,s.voting,s.scope_json,s.appointment_ref,s.starts_at,s.ends_at
                FROM governance_seats s JOIN governance_bodies b ON b.body_id=s.body_id
                WHERE s.agent_id=? AND s.active=1 AND s.starts_at<=?
                AND (s.ends_at IS NULL OR s.ends_at>?)
                ORDER BY s.body_id,s.created_at,s.seat_id""", (actor, now, now)).fetchall()
        return {
            "agent_id": actor,
            "seats": [
                {
                    "seat_id": row["seat_id"],
                    "body_id": row["body_id"],
                    "body_name": row["body_name"],
                    "seat_type": row["seat_type"],
                    "voting": bool(row["voting"]),
                    "scope": json.loads(row["scope_json"]),
                    "appointment_ref": row["appointment_ref"],
                    "starts_at": row["starts_at"],
                    "ends_at": row["ends_at"],
                }
                for row in rows
            ],
            "read_only": True,
            "decision_authority": "FGT_RESERVED",
        }

    def list_agent_dockets(self, *, agent_token: str, body_id: str,
                           limit: int = 100) -> dict[str, Any]:
        """List dockets only for a body where the authenticated agent has an active seat."""
        actor = self._agent(agent_token)
        if not isinstance(body_id, str) or not body_id.strip():
            raise ValueError("Body identity is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("Docket limit must be an integer between 1 and 200")
        now = utc_now()
        with self._connect() as db:
            self._seat(db, body_id=body_id.strip(), agent_id=actor)
            rows = db.execute("""SELECT d.docket_id,d.body_id,d.title,d.question,d.impact,
                d.author_id,d.status,d.requires_owner,d.created_at,d.updated_at,
                (SELECT COUNT(*) FROM governance_motions m WHERE m.docket_id=d.docket_id) AS motion_count
                FROM governance_dockets d WHERE d.body_id=?
                ORDER BY d.updated_at DESC,d.docket_id DESC LIMIT ?""",
                (body_id.strip(), limit)).fetchall()
        return {
            "agent_id": actor,
            "body_id": body_id.strip(),
            "dockets": [
                {
                    "docket_id": row["docket_id"],
                    "body_id": row["body_id"],
                    "title": row["title"],
                    "question": row["question"],
                    "impact": row["impact"],
                    "author_id": row["author_id"],
                    "status": row["status"],
                    "requires_owner": bool(row["requires_owner"]),
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "motion_count": row["motion_count"],
                }
                for row in rows
            ],
            "limit": limit,
            "as_of": now,
            "read_only": True,
            "decision_authority": "FGT_RESERVED",
        }

    def get_agent_docket(self, *, agent_token: str, docket_id: str) -> dict[str, Any]:
        """Read a full docket only when the authenticated agent has an active seat in its body."""
        actor = self._agent(agent_token)
        if not isinstance(docket_id, str) or not docket_id.strip():
            raise ValueError("Docket identity is required")
        with self._connect() as db:
            docket = db.execute("SELECT * FROM governance_dockets WHERE docket_id=?",
                                (docket_id.strip(),)).fetchone()
            if docket is None:
                raise KeyError(docket_id)
            self._seat(db, body_id=docket["body_id"], agent_id=actor)
            collections = {}
            for key, table in (
                ("attendance", "governance_attendance"),
                ("motions", "governance_motions"),
                ("amendments", "governance_amendments"),
                ("votes", "governance_votes"),
                ("recusals", "governance_recusals"),
            ):
                rows = db.execute(f"SELECT * FROM {table} WHERE docket_id=?",
                                  (docket_id.strip(),)).fetchall()
                collections[key] = [dict(row) for row in rows]
            resolution = db.execute("SELECT * FROM governance_resolutions WHERE docket_id=?",
                                    (docket_id.strip(),)).fetchone()
        result = dict(docket)
        if "policy_json" in result:
            result["policy"] = json.loads(result.pop("policy_json"))
        if "evidence_refs_json" in result:
            result["evidence_refs"] = json.loads(result.pop("evidence_refs_json"))
        result.update(collections)
        result["resolution"] = dict(resolution) if resolution else None
        result.update({
            "read_only": True,
            "decision_authority": "FGT_RESERVED",
            "votes_execute_actions": False,
        })
        return result

    def list_dockets(self, *, owner_token: str, limit: int = 100) -> dict[str, Any]:
        """Return a bounded FGT-only projection of real governance docket records."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("Docket limit must be an integer between 1 and 500")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_token, _connection=db)
            rows = db.execute("""SELECT d.docket_id,d.body_id,b.name AS body_name,
                d.title,d.question,d.impact,d.author_id,d.status,d.requires_owner,
                d.created_at,d.updated_at,
                (SELECT COUNT(*) FROM governance_attendance a WHERE a.docket_id=d.docket_id) AS attendance_count,
                (SELECT COUNT(*) FROM governance_motions m WHERE m.docket_id=d.docket_id) AS motion_count,
                (SELECT COUNT(*) FROM governance_votes v WHERE v.docket_id=d.docket_id) AS vote_count,
                (SELECT COUNT(*) FROM governance_recusals r WHERE r.docket_id=d.docket_id) AS recusal_count,
                r.outcome AS resolution_outcome,r.owner_decision,r.resolved_at
                FROM governance_dockets d
                JOIN governance_bodies b ON b.body_id=d.body_id
                LEFT JOIN governance_resolutions r ON r.docket_id=d.docket_id
                ORDER BY d.updated_at DESC,d.docket_id DESC LIMIT ?""", (limit,)).fetchall()
        return {
            "dockets": [
                {
                    "docket_id": row["docket_id"],
                    "body_id": row["body_id"],
                    "body_name": row["body_name"],
                    "title": row["title"],
                    "question": row["question"],
                    "impact": row["impact"],
                    "author_id": row["author_id"],
                    "status": row["status"],
                    "requires_owner": bool(row["requires_owner"]),
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "attendance_count": row["attendance_count"],
                    "motion_count": row["motion_count"],
                    "vote_count": row["vote_count"],
                    "recusal_count": row["recusal_count"],
                    "resolution_outcome": row["resolution_outcome"],
                    "owner_decision": row["owner_decision"],
                    "resolved_at": row["resolved_at"],
                }
                for row in rows
            ],
            "limit": limit,
            "as_of": utc_now(),
            "read_only": True,
            "decision_authority": "FGT_RESERVED",
            "votes_execute_actions": False,
        }

    def get_docket(self, *, owner_token: str, docket_id: str) -> dict[str, Any]:
        """Return the canonical docket, motions, attendance, votes and resolution to FGT."""
        if not isinstance(docket_id, str) or not docket_id.strip():
            raise ValueError("Docket identity is required")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_token, _connection=db)
            docket = db.execute("""SELECT d.*,b.name AS body_name
                FROM governance_dockets d JOIN governance_bodies b ON b.body_id=d.body_id
                WHERE d.docket_id=?""", (docket_id.strip(),)).fetchone()
            if docket is None:
                raise KeyError(docket_id)
            attendance = db.execute("""SELECT seat_id,agent_id,attended_at
                FROM governance_attendance WHERE docket_id=? ORDER BY attended_at,seat_id""",
                (docket_id.strip(),)).fetchall()
            motions = db.execute("""SELECT motion_id,agent_id,text,evidence_json,created_at
                FROM governance_motions WHERE docket_id=? ORDER BY created_at,motion_id""",
                (docket_id.strip(),)).fetchall()
            recusals = db.execute("""SELECT seat_id,reason_ref,declared_by,created_at
                FROM governance_recusals WHERE docket_id=? ORDER BY created_at,seat_id""",
                (docket_id.strip(),)).fetchall()
            resolution = db.execute("""SELECT motion_id,outcome,tally_json,decision_digest,
                owner_decision,owner_rationale_ref,resolved_at
                FROM governance_resolutions WHERE docket_id=?""", (docket_id.strip(),)).fetchone()
            journal_count = db.execute("""SELECT COUNT(*) FROM governance_decision_journal
                WHERE docket_id=?""", (docket_id.strip(),)).fetchone()[0]
            motion_records = []
            for motion in motions:
                votes = db.execute("""SELECT seat_id,agent_id,choice,rationale_ref,created_at
                    FROM governance_votes WHERE docket_id=? AND motion_id=?
                    ORDER BY created_at,seat_id""", (docket_id.strip(), motion["motion_id"])).fetchall()
                amendments = db.execute("""SELECT amendment_id,agent_id,text,evidence_json,created_at
                    FROM governance_amendments WHERE docket_id=? AND motion_id=?
                    ORDER BY created_at,amendment_id""", (docket_id.strip(), motion["motion_id"])).fetchall()
                motion_records.append({
                    "motion_id": motion["motion_id"],
                    "agent_id": motion["agent_id"],
                    "text": motion["text"],
                    "evidence_refs": json.loads(motion["evidence_json"]),
                    "created_at": motion["created_at"],
                    "votes": [dict(row) for row in votes],
                    "amendments": [
                        {
                            "amendment_id": row["amendment_id"],
                            "agent_id": row["agent_id"],
                            "text": row["text"],
                            "evidence_refs": json.loads(row["evidence_json"]),
                            "created_at": row["created_at"],
                        }
                        for row in amendments
                    ],
                })
        policy = json.loads(docket["policy_json"])
        resolution_record = None
        if resolution is not None:
            resolution_record = dict(resolution)
            resolution_record["tally"] = json.loads(resolution_record.pop("tally_json"))
        return {
            "docket": {
                "docket_id": docket["docket_id"],
                "body_id": docket["body_id"],
                "body_name": docket["body_name"],
                "title": docket["title"],
                "question": docket["question"],
                "impact": docket["impact"],
                "policy": policy,
                "author_id": docket["author_id"],
                "evidence_refs": json.loads(docket["evidence_json"]),
                "status": docket["status"],
                "requires_owner": bool(docket["requires_owner"]),
                "created_at": docket["created_at"],
                "updated_at": docket["updated_at"],
            },
            "attendance": [dict(row) for row in attendance],
            "motions": motion_records,
            "recusals": [dict(row) for row in recusals],
            "resolution": resolution_record,
            "journal_entry_count": journal_count,
            "read_only": True,
            "decision_authority": "FGT_RESERVED",
            "votes_execute_actions": False,
        }

    def list_bodies(self, *, owner_token: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_token, _connection=db)
            rows = db.execute("SELECT body_id,name,body_type,policy_json,active FROM governance_bodies ORDER BY body_id").fetchall()
        return [{"body_id": row["body_id"], "name": row["name"], "body_type": row["body_type"],
                 "policy": json.loads(row["policy_json"]), "active": bool(row["active"])} for row in rows]

    def list_seats(self, body_id: str, *, owner_token: str) -> list[dict[str, Any]]:
        if not isinstance(body_id, str) or not body_id.strip():
            raise ValueError("Body identity is required")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_token, _connection=db)
            rows = db.execute("""SELECT seat_id,agent_id,seat_type,voting,scope_json,
                appointment_ref,starts_at,ends_at,active,appointed_by
                FROM governance_seats WHERE body_id=? ORDER BY created_at,seat_id""", (body_id,)).fetchall()
        return [{"seat_id": row["seat_id"], "agent_id": row["agent_id"], "seat_type": row["seat_type"],
                 "voting": bool(row["voting"]), "scope": json.loads(row["scope_json"]),
                 "appointment_ref": row["appointment_ref"], "starts_at": row["starts_at"],
                 "ends_at": row["ends_at"], "active": bool(row["active"]),
                 "appointed_by": row["appointed_by"]} for row in rows]
