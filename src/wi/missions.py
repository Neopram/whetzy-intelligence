"""Mission registry with explicit state transitions and approval gates."""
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
    def __init__(self, database: str | Path, ledger: EventLedger):
        self.database=str(database); self.ledger=ledger
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS missions (
                mission_id TEXT PRIMARY KEY, title TEXT NOT NULL, department TEXT NOT NULL,
                status TEXT NOT NULL, acceptance_json TEXT NOT NULL,
                owner_approval_required INTEGER NOT NULL, approval_ref TEXT,
                created_by TEXT NOT NULL, updated_at TEXT NOT NULL)""")

    def create(self, *, mission_id: str, title: str, department: str,
               acceptance: list[str], created_by: str, owner_approval_required: bool = True) -> Mission:
        if not all(isinstance(x,str) and x.strip() for x in (mission_id,title,department,created_by)):
            raise ValueError("Mission identity fields must be non-empty")
        if not acceptance or any(not isinstance(x,str) or not x.strip() for x in acceptance):
            raise ValueError("At least one non-empty acceptance criterion is required")
        event=self.ledger.append(actor_id=created_by,actor_version="unknown",domain=department,
            event_type="mission.created",aggregate_id=mission_id,correlation_id=mission_id,
            payload={"title":title,"acceptance":acceptance,"owner_approval_required":owner_approval_required})
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO missions VALUES (?,?,?,?,?,?,?,?,?)",
                (mission_id,title,department,"DRAFT",json.dumps(acceptance),int(owner_approval_required),None,created_by,event.timestamp_utc))
        return self.get(mission_id)

    def transition(self, mission_id: str, new_status: str, *, actor_id: str,
                    approval_ref: str | None = None) -> Mission:
        current=self.get(mission_id)
        if new_status not in TRANSITIONS.get(current.status,set()):
            raise ValueError(f"Invalid mission transition: {current.status} -> {new_status}")
        if new_status == "QUEUED" and current.owner_approval_required and not (current.approval_ref or approval_ref):
            raise PermissionError("Owner approval reference required before queueing this mission")
        if new_status == "QUEUED" and approval_ref is not None and not approval_ref.strip():
            raise ValueError("Approval reference cannot be blank")
        event=self.ledger.append(actor_id=actor_id,actor_version="unknown",domain=current.department,
            event_type="mission.status_changed",aggregate_id=mission_id,correlation_id=mission_id,
            payload={"from":current.status,"to":new_status,"approval_ref":approval_ref})
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE missions SET status=?, approval_ref=COALESCE(?,approval_ref), created_at=? WHERE mission_id=?",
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
