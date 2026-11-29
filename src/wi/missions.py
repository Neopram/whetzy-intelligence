"""Mission registry with atomic domain/audit transactions and owner-bound approvals."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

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
    """Mission workflow state; the mission rows and EventLedger must share one SQLite file."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(Path(database).resolve())
        ledger_database = str(Path(ledger.database).resolve())
        if self.database != ledger_database:
            raise ValueError("MissionStore and EventLedger must use the same SQLite database")
        self.ledger = ledger
        self.owner_id = owner_id.strip()
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS missions (
                mission_id TEXT PRIMARY KEY, title TEXT NOT NULL, department TEXT NOT NULL,
                status TEXT NOT NULL, acceptance_json TEXT NOT NULL,
                owner_approval_required INTEGER NOT NULL DEFAULT 1, approval_ref TEXT,
                created_by TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT '')""")
            mission_columns = {row[1] for row in db.execute("PRAGMA table_info(missions)")}
            required_mission_columns = {"mission_id", "title", "department", "status",
                "acceptance_json", "created_by"}
            missing_mission_columns = required_mission_columns - mission_columns
            if missing_mission_columns:
                raise RuntimeError("Legacy missions table is missing non-additive identity columns: "
                    + ", ".join(sorted(missing_mission_columns)))
            mission_additions = {
                "owner_approval_required": "INTEGER NOT NULL DEFAULT 1",
                "approval_ref": "TEXT",
                "updated_at": "TEXT NOT NULL DEFAULT ''",
            }
            for column, definition in mission_additions.items():
                if column not in mission_columns:
                    db.execute(f"ALTER TABLE missions ADD COLUMN {column} {definition}")
            db.execute("""CREATE TABLE IF NOT EXISTS mission_approvals (
                approval_ref TEXT PRIMARY KEY, mission_id TEXT NOT NULL,
                approved_by TEXT NOT NULL, action_digest TEXT NOT NULL DEFAULT '',
                approved_at TEXT NOT NULL DEFAULT '')""")
            approval_columns = {row[1] for row in db.execute("PRAGMA table_info(mission_approvals)")}
            required_approval_columns = {"approval_ref", "mission_id", "approved_by"}
            missing_approval_columns = required_approval_columns - approval_columns
            if missing_approval_columns:
                raise RuntimeError("Legacy mission_approvals table is missing non-additive identity columns: "
                    + ", ".join(sorted(missing_approval_columns)))
            approval_additions = {
                "action_digest": "TEXT NOT NULL DEFAULT ''",
                "approved_at": "TEXT NOT NULL DEFAULT ''",
            }
            for column, definition in approval_additions.items():
                if column not in approval_columns:
                    db.execute(f"ALTER TABLE mission_approvals ADD COLUMN {column} {definition}")
            db.execute("CREATE INDEX IF NOT EXISTS idx_mission_approvals_mission ON mission_approvals(mission_id)")

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database, timeout=10)

    @staticmethod
    def _from_row(row: sqlite3.Row) -> Mission:
        return Mission(row["mission_id"], row["title"], row["department"], row["status"],
            tuple(json.loads(row["acceptance_json"])), bool(row["owner_approval_required"]),
            row["approval_ref"], row["created_by"])

    def create(self, *, mission_id: str, title: str, department: str,
               acceptance: list[str], created_by: str, owner_approval_required: bool = True) -> Mission:
        if not all(isinstance(x, str) and x.strip() for x in
                   (mission_id, title, department, created_by)):
            raise ValueError("Mission identity fields must be non-empty")
        if not isinstance(acceptance, list) or not acceptance or any(
                not isinstance(x, str) or not x.strip() for x in acceptance):
            raise ValueError("At least one non-empty acceptance criterion is required")
        if not isinstance(owner_approval_required, bool):
            raise ValueError("owner_approval_required must be a boolean")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM missions WHERE mission_id=?", (mission_id,)).fetchone():
                raise ValueError(f"Mission already exists: {mission_id}")
            event = self.ledger.append_in_transaction(db, actor_id=created_by,
                actor_version="unknown", domain=department, event_type="mission.created",
                aggregate_id=mission_id, correlation_id=mission_id,
                payload={"title": title, "acceptance": acceptance,
                         "owner_approval_required": owner_approval_required})
            db.execute("""INSERT INTO missions
                (mission_id,title,department,status,acceptance_json,owner_approval_required,
                 approval_ref,created_by,updated_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                (mission_id, title, department, "DRAFT", json.dumps(acceptance),
                 int(owner_approval_required), None, created_by, event.timestamp_utc))
        return self.get(mission_id)

    def record_owner_approval_authenticated(self, *, owner_sessions, owner_session: str,
            mission_id: str, approval_ref: str, action_digest: str) -> None:
        """Verify Owner session and persist approval/audit under the same write transaction."""
        authority_database = str(Path(owner_sessions.database).resolve())
        if authority_database != self.database:
            raise ValueError("OwnerSessionAuthority and MissionStore must use the same SQLite database")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            identity = owner_sessions.verify(owner_session, _connection=db)
            self._record_owner_approval_in_transaction(db, mission_id=mission_id,
                approval_ref=approval_ref, owner_id=identity.owner_id, action_digest=action_digest)

    def record_owner_approval(self, *, mission_id: str, approval_ref: str,
                              owner_id: str, action_digest: str) -> None:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._record_owner_approval_in_transaction(db, mission_id=mission_id,
                approval_ref=approval_ref, owner_id=owner_id, action_digest=action_digest)

    def _record_owner_approval_in_transaction(self, db: sqlite3.Connection, *,
            mission_id: str, approval_ref: str, owner_id: str, action_digest: str) -> None:
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner can approve a mission")
        if not all(isinstance(x, str) and x.strip() for x in
                   (mission_id, approval_ref, action_digest)):
            raise ValueError("Mission, approval reference and exact action digest are required")
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM missions WHERE mission_id=?", (mission_id,)).fetchone()
        if row is None:
            raise KeyError(mission_id)
        mission = self._from_row(row)
        if mission.status not in {"PLANNED", "AWAITING_APPROVAL", "BLOCKED", "AWAITING_REVIEW"}:
            raise ValueError("Mission is not in an approvable state")
        event = self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
            domain=mission.department, event_type="mission.owner_approved",
            aggregate_id=mission_id, correlation_id=mission_id,
            payload={"approval_ref": approval_ref, "action_digest": action_digest})
        db.execute("""INSERT INTO mission_approvals
            (approval_ref,mission_id,approved_by,action_digest,approved_at) VALUES(?,?,?,?,?)""",
            (approval_ref, mission_id, owner_id, action_digest, event.timestamp_utc))

    def transition(self, mission_id: str, new_status: str, *, actor_id: str,
                   approval_ref: str | None = None, action_digest: str | None = None) -> Mission:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM missions WHERE mission_id=?", (mission_id,)).fetchone()
            if row is None:
                raise KeyError(mission_id)
            current = self._from_row(row)
            if new_status not in TRANSITIONS.get(current.status, set()):
                raise ValueError(f"Invalid mission transition: {current.status} -> {new_status}")
            if new_status == "QUEUED" and current.owner_approval_required:
                if not approval_ref or not action_digest:
                    raise PermissionError("A recorded owner approval bound to this exact action is required")
                approval = db.execute("""SELECT mission_id,approved_by,action_digest
                    FROM mission_approvals WHERE approval_ref=?""", (approval_ref,)).fetchone()
                if (approval is None or approval[0] != mission_id
                        or approval[1] != self.owner_id or approval[2] != action_digest):
                    raise PermissionError("Owner approval does not match this mission and exact action")
            event = self.ledger.append_in_transaction(db, actor_id=actor_id,
                actor_version="unknown", domain=current.department,
                event_type="mission.status_changed", aggregate_id=mission_id,
                correlation_id=mission_id,
                payload={"from": current.status, "to": new_status,
                         "approval_ref": approval_ref, "action_digest": action_digest})
            db.execute("""UPDATE missions SET status=?, approval_ref=COALESCE(?,approval_ref),
                updated_at=? WHERE mission_id=?""",
                (new_status, approval_ref, event.timestamp_utc, mission_id))
        return self.get(mission_id)

    def get(self, mission_id: str) -> Mission:
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM missions WHERE mission_id=?", (mission_id,)).fetchone()
        if row is None:
            raise KeyError(mission_id)
        return self._from_row(row)
