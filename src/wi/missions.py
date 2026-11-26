"""Mission registry with explicit transitions and verifiable owner approvals."""
from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from dataclasses import dataclass
from .ledger import EventLedger

TRANSITIONS = {
    "DRAFT": {"PLANNED", "CANCELLED"},
    "PLANNED": {"AWAITING_APPROVAL", "QUEUED", "CANCELLED"},
    "AWAITING_APPROVAL": {"QUEUED", "CANCELLED"},
    "QUEUED": {"RUNNING", "CANCELLED"},
    "RUNNING": {"BLOCKED", "AWAITING_REVIEW", "COMPLETED", "FAILED", "CANCELLED"},
    "BLOCKED": {"QUEUED", "CANCELLED"},
    "AWAITING_REVIEW": {"COMPLETED", "FAILED", "QUEUED", "CANCELLED"},
    "COMPLETED": set(), "FAILED": set(), "CANCELLED": set(),
}

@dataclass(frozen=True)
class Mission:
    mission_id: str
    title: str
    department: str
    status: str
    acceptance: tuple[str, ...]
    owner_approval_required: bool
    approval_ref: str | None
    created_by: str

class MissionStore:
    """Workflow state. The API layer must authenticate owner_id; this class is not an auth system."""
    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str):
        if not owner_id.strip(): raise ValueError("owner_id is required")
        self.database=str(database); self.ledger=ledger; self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS missions (
                mission_id TEXT PRIMARY KEY, title TEXT NOT NULL, department TEXT NOT NULL,
                status TEXT NOT NULL, acceptance_json TEXT NOT NULL,
                owner_approval_required INTEGER NOT NULL, approval_ref TEXT,
                created_by TEXT NOT NULL, updated_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS mission_approvals (
                approval_ref TEXT PRIMARY KEY, mission_id TEXT NOT NULL,
                approved_by TEXT NOT NULL, action_digest TEXT NOT NULL, approved_at TEXT NOT NULL)""")

    def create(self, *, mission_id: str, title: str, department: str,
               acceptance: list[str], created_by: str, owner_approval_required: bool = True) -> Mission:
        if not all(isinstance(x,str) and x.strip() for x in (mission_id,title,department,created_by)):
            raise ValueError("Mission identity fields must be non-empty")
        if not acceptance or any(not isinstance(x,str) or not x.strip() for x in acceptance):
            raise ValueError("At least one non-empty acceptance criterion is required")
        with sqlite3.connect(self.database) as db:
            if db.execute("SELECT 1 FROM missions WHERE mission_id=?",(mission_id,)).fetchone():
                raise ValueError(f"Mission already exists: {mission_id}")
        event=self.ledger.append(actor_id=created_by,actor_version="unknown",domain=department,
            event_type="mission.created",aggregate_id=mission_id,correlation_id=mission_id,
            payload={"title":title,"acceptance":acceptance,"owner_approval_required":owner_approval_required})
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO missions VALUES (?,?,?,?,?,?,?,?,?)",
                (mission_id,title,department,"DRAFT",json.dumps(acceptance),int(owner_approval_required),None,created_by,event.timestamp_utc))
        return self.get(mission_id)

    def record_owner_approval_authenticated(self, *, owner_sessions, owner_session: str,
            mission_id: str, approval_ref: str, action_digest: str) -> None:
        """Verify a durable owner session before recording a mission approval."""
        identity = owner_sessions.verify(owner_session)
        self.record_owner_approval(mission_id=mission_id, approval_ref=approval_ref,
            owner_id=identity.owner_id, action_digest=action_digest)

    def record_owner_approval(self, *, mission_id: str, approval_ref: str,
                              owner_id: str, action_digest: str) -> None:
        if owner_id != self.owner_id: raise PermissionError("Only the configured owner can approve a mission")
        if not all(x.strip() for x in (mission_id,approval_ref,action_digest)):
            raise ValueError("Mission, approval reference and exact action digest are required")
        mission=self.get(mission_id)
        if mission.status not in {"PLANNED","AWAITING_APPROVAL","BLOCKED","AWAITING_REVIEW"}:
            raise ValueError("Mission is not in an approvable state")
        event=self.ledger.append(actor_id=owner_id,actor_version="owner",domain=mission.department,
            event_type="mission.owner_approved",aggregate_id=mission_id,correlation_id=mission_id,
            payload={"approval_ref":approval_ref,"action_digest":action_digest})
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO mission_approvals VALUES (?,?,?,?,?)",
                (approval_ref,mission_id,owner_id,action_digest,event.timestamp_utc))

    def transition(self, mission_id: str, new_status: str, *, actor_id: str,
                    approval_ref: str | None = None, action_digest: str | None = None) -> Mission:
        current=self.get(mission_id)
        if new_status not in TRANSITIONS.get(current.status,set()):
            raise ValueError(f"Invalid mission transition: {current.status} -> {new_status}")
        if new_status == "QUEUED" and current.owner_approval_required:
            if not approval_ref or not action_digest:
                raise PermissionError("A recorded owner approval bound to this exact action is required")
            with sqlite3.connect(self.database) as db:
                approval=db.execute("""SELECT mission_id,approved_by,action_digest FROM mission_approvals
                    WHERE approval_ref=?""",(approval_ref,)).fetchone()
            if approval is None or approval[0]!=mission_id or approval[1]!=self.owner_id or approval[2]!=action_digest:
                raise PermissionError("Owner approval does not match this mission and exact action")
        event=self.ledger.append(actor_id=actor_id,actor_version="unknown",domain=current.department,
            event_type="mission.status_changed",aggregate_id=mission_id,correlation_id=mission_id,
            payload={"from":current.status,"to":new_status,"approval_ref":approval_ref,
                     "action_digest":action_digest})
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE missions SET status=?, approval_ref=COALESCE(?,approval_ref), updated_at=? WHERE mission_id=?",
                       (new_status,approval_ref,event.timestamp_utc,mission_id))
        return self.get(mission_id)

    def get(self, mission_id: str) -> Mission:
        with sqlite3.connect(self.database) as db:
            db.row_factory=sqlite3.Row
            row=db.execute("SELECT * FROM missions WHERE mission_id=?",(mission_id,)).fetchone()
        if row is None: raise KeyError(mission_id)
        return Mission(row["mission_id"],row["title"],row["department"],row["status"],
            tuple(json.loads(row["acceptance_json"])),bool(row["owner_approval_required"]),
            row["approval_ref"],row["created_by"])
