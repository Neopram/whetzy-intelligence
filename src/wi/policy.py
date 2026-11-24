"""Deterministic, default-deny capability policy engine.

This module is a policy primitive, not an authentication system. The HTTP/UI boundary
must authenticate owner_id and never accept it from an agent-controlled payload.
"""
from __future__ import annotations
import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

RISK_ORDER={"R0":0,"R1":1,"R2":2,"R3":3,"R4":4,"R5":5}
@dataclass(frozen=True)
class Action:
    agent_id:str
    mission_id:str
    compartment:str
    resource:str
    operation:str
    risk:str
    payload:dict
    approval_ref:str|None=None
@dataclass(frozen=True)
class Decision:
    allowed:bool
    reason:str
    grant_id:str|None=None
    action_digest:str|None=None

def digest_payload(payload:dict)->str:
    encoded=json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()

def _utc(value:str|None=None)->datetime:
    if value is None:return datetime.now(timezone.utc)
    dt=datetime.fromisoformat(value.replace("Z","+00:00"))
    if dt.tzinfo is None:raise ValueError("Timestamp must include timezone")
    return dt.astimezone(timezone.utc)

class PolicyEngine:
    """Exact-scope grants with expiry, quota and action-bound owner approval."""
    def __init__(self,database:str|Path,*,owner_id:str):
        if not owner_id.strip():raise ValueError("owner_id is required")
        self.database=str(database);self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS capability_grants(
                grant_id TEXT PRIMARY KEY, agent_id TEXT NOT NULL, mission_id TEXT NOT NULL,
                compartment TEXT NOT NULL, resource TEXT NOT NULL, operation TEXT NOT NULL,
                risk TEXT NOT NULL, max_calls INTEGER NOT NULL, calls_used INTEGER NOT NULL DEFAULT 0,
                expires_at TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
                created_by TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS action_approvals(
                approval_ref TEXT PRIMARY KEY, mission_id TEXT NOT NULL, agent_id TEXT NOT NULL,
                resource TEXT NOT NULL, operation TEXT NOT NULL, payload_digest TEXT NOT NULL,
                expires_at TEXT NOT NULL, approved_by TEXT NOT NULL, consumed_at TEXT)""")
            approval_columns={row[1] for row in db.execute("PRAGMA table_info(action_approvals)").fetchall()}
            if "consumed_at" not in approval_columns:
                db.execute("ALTER TABLE action_approvals ADD COLUMN consumed_at TEXT")
            db.execute("""CREATE TABLE IF NOT EXISTS policy_audit(
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, agent_id TEXT NOT NULL,
                mission_id TEXT NOT NULL, resource TEXT NOT NULL, operation TEXT NOT NULL,
                decision TEXT NOT NULL, reason TEXT NOT NULL, action_digest TEXT NOT NULL)""")

    def grant(self,*,grant_id:str,agent_id:str,mission_id:str,compartment:str,
              resource:str,operation:str,risk:str,max_calls:int,expires_at:str,
              actor_id:str)->None:
        if actor_id!=self.owner_id:raise PermissionError("Only owner-authorized administration may grant capabilities")
        if risk not in RISK_ORDER or risk=="R5":raise ValueError("Unknown or prohibited risk class")
        if max_calls<1:raise ValueError("max_calls must be positive")
        if _utc(expires_at)<=_utc():raise ValueError("Grant expiry must be in the future")
        values=(grant_id,agent_id,mission_id,compartment,resource,operation,risk,max_calls,
                expires_at,actor_id)
        if any(not isinstance(x,str) or not x.strip() for x in values if not isinstance(x,int)):
            raise ValueError("Grant fields must be non-empty")
        with sqlite3.connect(self.database) as db:
            db.execute("""INSERT INTO capability_grants
                (grant_id,agent_id,mission_id,compartment,resource,operation,risk,max_calls,expires_at,created_by)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",values)

    def approve_action(self,*,approval_ref:str,mission_id:str,agent_id:str,resource:str,
                       operation:str,payload:dict,expires_at:str,owner_id:str)->str:
        if owner_id!=self.owner_id:raise PermissionError("Only owner can approve exact external action")
        if _utc(expires_at)<=_utc():raise ValueError("Approval expiry must be in the future")
        digest=digest_payload(payload)
        with sqlite3.connect(self.database) as db:
            db.execute("""INSERT INTO action_approvals
                (approval_ref,mission_id,agent_id,resource,operation,payload_digest,expires_at,approved_by,consumed_at)
                VALUES(?,?,?,?,?,?,?,?,NULL)""",
                (approval_ref,mission_id,agent_id,resource,operation,digest,expires_at,owner_id))
        return digest

    def revoke(self,grant_id:str,*,actor_id:str)->None:
        if actor_id!=self.owner_id:raise PermissionError("Only owner can revoke capability grants")
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE capability_grants SET enabled=0 WHERE grant_id=?",(grant_id,))

    def authorize(self,action:Action,*,now:str|None=None)->Decision:
        """Atomically decide, consume quota/approval, and append the audit record.

        A single BEGIN IMMEDIATE transaction serializes competing requests for the
        same grant. Audit writes share that transaction, avoiding nested SQLite
        writers and preventing quota consumption without its corresponding audit.
        """
        at=_utc(now)
        digest=digest_payload(action.payload)
        with sqlite3.connect(self.database,timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")

            def decide(allowed:bool,reason:str,grant_id:str|None=None)->Decision:
                db.execute("""INSERT INTO policy_audit(at,agent_id,mission_id,resource,operation,
                    decision,reason,action_digest) VALUES(?,?,?,?,?,?,?,?)""",
                    (at.isoformat(),action.agent_id,action.mission_id,action.resource,
                     action.operation,"ALLOW" if allowed else "DENY",reason,digest))
                return Decision(allowed,reason,grant_id,digest)

            if action.risk not in RISK_ORDER or action.risk=="R5":
                return decide(False,"prohibited_or_unknown_risk")

            rows=db.execute("""SELECT grant_id,risk,max_calls,calls_used,expires_at FROM capability_grants
                WHERE agent_id=? AND mission_id=? AND compartment=? AND resource=? AND operation=? AND enabled=1
                ORDER BY max_calls ASC, grant_id ASC""",
                (action.agent_id,action.mission_id,action.compartment,action.resource,action.operation)).fetchall()
            match=None
            for row in rows:
                if (RISK_ORDER.get(row[1],99)>=RISK_ORDER[action.risk]
                    and _utc(row[4])>at and row[3]<row[2]):
                    match=row
                    break
            if match is None:
                return decide(False,"no_matching_active_capability")

            if action.risk in {"R3","R4"}:
                if not action.approval_ref:
                    return decide(False,"owner_approval_required")
                approval=db.execute("""SELECT mission_id,agent_id,resource,operation,payload_digest,
                    expires_at,approved_by,consumed_at FROM action_approvals WHERE approval_ref=?""",
                    (action.approval_ref,)).fetchone()
                if (approval is None or approval[0]!=action.mission_id or approval[1]!=action.agent_id
                    or approval[2]!=action.resource or approval[3]!=action.operation
                    or approval[4]!=digest or _utc(approval[5])<=at or approval[6]!=self.owner_id
                    or approval[7] is not None):
                    return decide(False,"approval_missing_expired_mismatched_or_replayed")
                consumed=db.execute("""UPDATE action_approvals SET consumed_at=?
                    WHERE approval_ref=? AND consumed_at IS NULL""",
                    (at.isoformat(),action.approval_ref)).rowcount
                if consumed!=1:
                    return decide(False,"approval_missing_expired_mismatched_or_replayed")

            updated=db.execute("""UPDATE capability_grants SET calls_used=calls_used+1
                WHERE grant_id=? AND enabled=1 AND calls_used<max_calls""",(match[0],)).rowcount
            if updated!=1:
                return decide(False,"capability_quota_exhausted")
            return decide(True,"authorized_within_exact_grant",match[0])

    def _record(self,action:Action,allowed:bool,reason:str,grant_id:str|None,digest:str|None=None)->Decision:
        value=digest or digest_payload(action.payload)
        with sqlite3.connect(self.database) as db:
            db.execute("""INSERT INTO policy_audit(at,agent_id,mission_id,resource,operation,decision,reason,action_digest)
                VALUES(?,?,?,?,?,?,?,?)""",(_utc().isoformat(),action.agent_id,action.mission_id,
                action.resource,action.operation,"ALLOW" if allowed else "DENY",reason,value))
        return Decision(allowed,reason,grant_id,value)
