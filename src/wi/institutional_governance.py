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
import secrets
import sqlite3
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
        self.database = str(database)
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        self.policy = json.loads(Path(chamber_config).read_text(encoding="utf-8"))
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
            db.executescript("""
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
                owner_rationale_ref TEXT, resolved_at TEXT NOT NULL);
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

    def _owner(self, token: str) -> str:
        identity = self.owner_sessions.verify(token)
        if identity.owner_id != self.owner_id:
            raise PermissionError("Authenticated session is not the constitutional Owner")
        return identity.owner_id

    def _agent(self, token: str) -> str:
        _claims, principal = self.runtime_sessions.verify(token)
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
        actor = self._owner(owner_token)
        if not all(isinstance(x, str) and x.strip() for x in
                   (seat_id, body_id, agent_id, seat_type, appointment_ref)):
            raise ValueError("Seat, body, agent, type and appointment evidence are required")
        if agent_id not in self.agent_ids:
            raise ValueError("Agent identity is not present in the canonical 39-profile registry")
        if not isinstance(voting, bool):
            raise ValueError("voting must be boolean")
        scope = scope or ["BODY"]
        if not isinstance(scope, list) or not scope or any(not isinstance(x, str) or not x.strip() for x in scope):
            raise ValueError("Seat scope must contain non-empty strings")
        start = starts_at or utc_now()
        with self._connect() as db:
            if not db.execute("SELECT 1 FROM governance_bodies WHERE body_id=? AND active=1",
                              (body_id,)).fetchone():
                raise KeyError(body_id)
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO governance_seats
                (seat_id,body_id,agent_id,seat_type,voting,scope_json,appointment_ref,
                 starts_at,ends_at,active,appointed_by,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,1,?,?)""",
                (seat_id, body_id, agent_id, seat_type, int(voting), canonical_json(scope),
                 appointment_ref, start, ends_at, actor, utc_now()))
        self.ledger.append(actor_id=actor, actor_version="owner-session", domain=body_id,
            event_type="governance.seat_appointed", aggregate_id=seat_id,
            correlation_id=seat_id, payload={"agent_id": agent_id, "seat_type": seat_type,
            "voting": voting, "appointment_ref": appointment_ref, "scope": scope})

    def revoke_seat(self, *, owner_token: str, seat_id: str, reason_ref: str) -> None:
        actor = self._owner(owner_token)
        if not reason_ref.strip():
            raise ValueError("Revocation evidence is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("UPDATE governance_seats SET active=0 WHERE seat_id=? AND active=1",
                                 (seat_id,)).rowcount
            if changed != 1:
                raise KeyError(seat_id)
            body = db.execute("SELECT body_id FROM governance_seats WHERE seat_id=?", (seat_id,)).fetchone()[0]
        self.ledger.append(actor_id=actor, actor_version="owner-session", domain=body,
            event_type="governance.seat_revoked", aggregate_id=seat_id,
            correlation_id=seat_id, payload={"reason_ref": reason_ref})

    def create_docket(self, *, agent_token: str, docket_id: str, body_id: str,
                      title: str, question: str, evidence_refs: list[str],
                      impact: str = "ORDINARY", requires_owner: bool = True) -> None:
        actor = self._agent(agent_token)
        if not all(isinstance(x, str) and x.strip() for x in
                   (docket_id, body_id, title, question)):
            raise ValueError("Docket identity, title and question are required")
        if impact not in {"ORDINARY", "HIGH", "CRITICAL"}:
            raise ValueError("Unsupported impact class")
        if not isinstance(evidence_refs, list) or not evidence_refs or any(
            not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ValueError("At least one evidence reference is required")
        now = utc_now()
        with self._connect() as db:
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
        self.ledger.append(actor_id=actor, actor_version="runtime-session", domain=body_id,
            event_type="governance.docket_created", aggregate_id=docket_id,
            correlation_id=docket_id, payload={"title": title, "impact": impact,
            "evidence_refs": evidence_refs, "requires_owner": bool(requires_owner)})

    def convene(self, *, agent_token: str, docket_id: str) -> None:
        actor = self._agent(agent_token)
        with self._connect() as db:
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
        self.ledger.append(actor_id=actor, actor_version="runtime-session", domain=row["body_id"],
            event_type="governance.docket_convened", aggregate_id=docket_id,
            correlation_id=docket_id, payload={"presiding_seat": seat["seat_id"]})

    def attend(self, *, agent_token: str, docket_id: str) -> None:
        actor = self._agent(agent_token)
        with self._connect() as db:
            docket = db.execute("SELECT body_id,status FROM governance_dockets WHERE docket_id=?",
                                (docket_id,)).fetchone()
            if docket is None:
                raise KeyError(docket_id)
            if docket["status"] != "CONVENED":
                raise InstitutionalGovernanceError("Attendance is only recorded for a convened docket")
            seat = self._seat(db, body_id=docket["body_id"], agent_id=actor)
            db.execute("INSERT INTO governance_attendance VALUES(?,?,?,?)",
                       (docket_id, seat["seat_id"], actor, utc_now()))
        self.ledger.append(actor_id=actor, actor_version="runtime-session", domain=docket["body_id"],
            event_type="governance.attendance_recorded", aggregate_id=docket_id,
            correlation_id=docket_id, payload={"seat_id": seat["seat_id"]})

    def suspend_docket(self, *, agent_token: str, docket_id: str, reason_ref: str) -> None:
        actor = self._agent(agent_token)
        if not reason_ref.strip():
            raise ValueError("Suspension rationale is required")
        with self._connect() as db:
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
        self.ledger.append(actor_id=actor, actor_version="runtime-session", domain=row["body_id"],
            event_type="governance.docket_suspended", aggregate_id=docket_id,
            correlation_id=docket_id, payload={"reason_ref": reason_ref})

    def submit_amendment(self, *, agent_token: str, docket_id: str, motion_id: str,
                         amendment_id: str, text: str, evidence_refs: list[str]) -> None:
        actor = self._agent(agent_token)
        if not all(isinstance(x, str) and x.strip() for x in (amendment_id, text)):
            raise ValueError("Amendment identity and text are required")
        if not isinstance(evidence_refs, list) or not evidence_refs or any(
            not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ValueError("Amendment evidence references are required")
        with self._connect() as db:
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
        self.ledger.append(actor_id=actor, actor_version="runtime-session", domain=docket["body_id"],
            event_type="governance.amendment_submitted", aggregate_id=docket_id,
            correlation_id=amendment_id, payload={"motion_id": motion_id,
            "amendment_id": amendment_id, "evidence_refs": evidence_refs})

    def recuse(self, *, agent_token: str, docket_id: str, reason_ref: str) -> None:
        actor = self._agent(agent_token)
        if not isinstance(reason_ref,str) or not reason_ref.strip():
            raise ValueError("Conflict-of-interest evidence is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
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
        actor = self._agent(agent_token)
        if not all(isinstance(x, str) and x.strip() for x in (motion_id, text)):
            raise ValueError("Motion identity and text are required")
        if not isinstance(evidence_refs, list) or not evidence_refs or any(
            not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ValueError("Motion evidence references are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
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
        actor = self._agent(agent_token)
        if choice not in {"FOR", "AGAINST", "ABSTAIN"} or not isinstance(rationale_ref,str) or not rationale_ref.strip():
            raise ValueError("Vote choice and rationale are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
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
        actor = self._agent(agent_token)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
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
        actor = self._owner(owner_token)
        if decision not in {"RATIFY", "REJECT", "REQUEST_REASSESSMENT"}:
            raise ValueError("Unsupported Owner decision")
        if not rationale_ref.strip():
            raise ValueError("Owner rationale evidence is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT r.outcome,r.decision_digest,d.body_id,d.requires_owner
                FROM governance_resolutions r JOIN governance_dockets d USING(docket_id)
                WHERE r.docket_id=?""", (docket_id,)).fetchone()
            if row is None:
                raise KeyError(docket_id)
            if row["outcome"] != "APPROVED_PENDING_OWNER" or not row["requires_owner"]:
                raise InstitutionalGovernanceError("Resolution is not awaiting Owner ratification")
            final = "RATIFIED" if decision == "RATIFY" else (
                "OWNER_REJECTED" if decision == "REJECT" else "REASSESSMENT_REQUESTED")
            db.execute("""UPDATE governance_resolutions SET outcome=?,owner_decision=?,
                owner_rationale_ref=? WHERE docket_id=? AND owner_decision IS NULL""",
                (final, decision, rationale_ref, docket_id))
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
                r.owner_rationale_ref,r.resolved_at
                FROM governance_dockets d LEFT JOIN governance_resolutions r USING(docket_id)
                WHERE d.docket_id=?""", (docket_id,)).fetchone()
        if row is None:
            raise KeyError(docket_id)
        return dict(row) | {"tally": json.loads(row["tally_json"]) if row["tally_json"] else None}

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
        actor=self._owner(owner_token)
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

    def append_decision_outcome(self, *, owner_token: str, docket_id: str,
                                outcome: str, outcome_refs: list[str],
                                implementation_refs: list[str] | None = None) -> dict[str, Any]:
        actor=self._owner(owner_token)
        if not isinstance(outcome,str) or not outcome.strip() or len(outcome)>2000:
            raise ValueError("A bounded post-decision outcome statement is required")
        outcome_refs=self._journal_refs(outcome_refs,"outcome_refs",required=True)
        implementation_refs=self._journal_refs(implementation_refs or [],"implementation_refs")
        at=utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM governance_dockets WHERE docket_id=?",(docket_id,)).fetchone():
                raise KeyError(docket_id)
            if not db.execute("""SELECT 1 FROM governance_decision_journal
                WHERE docket_id=? AND event_type='CONTEXT_RECORDED'""",(docket_id,)).fetchone():
                raise InstitutionalGovernanceError("Decision context must be recorded before its outcome")
            if db.execute("""SELECT 1 FROM governance_decision_journal
                WHERE docket_id=? AND event_type='OUTCOME_RECORDED'""",(docket_id,)).fetchone():
                raise InstitutionalGovernanceError("Decision outcome is append-only and already recorded")
            payload={"outcome":outcome.strip(),"outcome_refs":outcome_refs,
                     "implementation_refs":implementation_refs}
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
        self._owner(owner_token)
        with self._connect() as db:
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

    def list_bodies(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT body_id,name,body_type,policy_json,active FROM governance_bodies ORDER BY body_id").fetchall()
        return [{"body_id": row["body_id"], "name": row["name"], "body_type": row["body_type"],
                 "policy": json.loads(row["policy_json"]), "active": bool(row["active"])} for row in rows]

    def list_seats(self, body_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("""SELECT seat_id,agent_id,seat_type,voting,scope_json,
                appointment_ref,starts_at,ends_at,active,appointed_by
                FROM governance_seats WHERE body_id=? ORDER BY created_at,seat_id""", (body_id,)).fetchall()
        return [{"seat_id": row["seat_id"], "agent_id": row["agent_id"], "seat_type": row["seat_type"],
                 "voting": bool(row["voting"]), "scope": json.loads(row["scope_json"]),
                 "appointment_ref": row["appointment_ref"], "starts_at": row["starts_at"],
                 "ends_at": row["ends_at"], "active": bool(row["active"]),
                 "appointed_by": row["appointed_by"]} for row in rows]
