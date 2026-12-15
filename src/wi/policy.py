"""Deterministic, default-deny capability policy and exact-action approval engine."""
from __future__ import annotations
import hashlib
import json
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from contextlib import closing

RISK_ORDER={"R0":0,"R1":1,"R2":2,"R3":3,"R4":4,"R5":5}
RESERVED_ACTION_MARKERS=("payment","withdraw","custody","wallet","exchange","trading",
    "token","mint","deploy","production","contract","legal","ownership","hiring",
    "payroll","transfer","sign_transaction","authority","sensitive_data")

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
    target_id:str|None=None
    scope:str|None=None
    amount:str|None=None
    quantity:str|None=None
    approval_nonce:str|None=None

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

def _decimal(value:str|None,field:str)->Decimal|None:
    if value is None:return None
    if not isinstance(value,str) or not value.strip():raise ValueError(f"{field} must be a decimal string")
    try:result=Decimal(value)
    except InvalidOperation as exc:raise ValueError(f"{field} must be a finite decimal") from exc
    if not result.is_finite() or result<0:raise ValueError(f"{field} must be finite and non-negative")
    return result

def _action_document(action:Action)->dict[str,Any]:
    return {"action_name":f"{action.resource}:{action.operation}",
        "agent_id":action.agent_id,"mission_id":action.mission_id,
        "compartment":action.compartment,"risk":action.risk,
        "target_id":action.target_id,"scope":action.scope,
        "amount":action.amount,"quantity":action.quantity,"arguments":action.payload}

def digest_action(action:Action)->str:
    return digest_payload(_action_document(action))

def _is_reserved(action:Action)->bool:
    combined=(action.resource+":"+action.operation+":"+str(action.scope or "")).lower().replace("-","_")
    return any(marker in combined for marker in RESERVED_ACTION_MARKERS)

class PolicyEngine:
    """Exact-scope grants with session-authenticated, one-time exact-action approvals."""
    def __init__(self,database:str|Path,*,owner_id:str,owner_sessions:Any=None,ledger:Any=None):
        if not isinstance(owner_id,str) or not owner_id.strip():raise ValueError("owner_id is required")
        self.database=str(database);self.owner_id=owner_id
        self.owner_sessions=owner_sessions;self.ledger=ledger
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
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
            columns={row[1] for row in db.execute("PRAGMA table_info(action_approvals)").fetchall()}
            migrations={
                "target_id":"TEXT","scope":"TEXT","max_amount":"TEXT","max_quantity":"TEXT",
                "nonce":"TEXT","approver_session_nonce":"TEXT","action_digest":"TEXT"
            }
            for name,kind in migrations.items():
                if name not in columns:db.execute(f"ALTER TABLE action_approvals ADD COLUMN {name} {kind}")
            db.execute("""CREATE TABLE IF NOT EXISTS policy_audit(
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, agent_id TEXT NOT NULL,
                mission_id TEXT NOT NULL, resource TEXT NOT NULL, operation TEXT NOT NULL,
                decision TEXT NOT NULL, reason TEXT NOT NULL, action_digest TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS policy_audit_no_update BEFORE UPDATE ON policy_audit
                BEGIN SELECT RAISE(ABORT,'policy audit is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS policy_audit_no_delete BEFORE DELETE ON policy_audit
                BEGIN SELECT RAISE(ABORT,'policy audit is append-only'); END""")

    def _owner_identity(self,owner_token:str,*,_connection:sqlite3.Connection|None=None):
        if self.owner_sessions is None or not callable(getattr(self.owner_sessions,"verify",None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        identity=self.owner_sessions.verify(owner_token,_connection=_connection)
        if identity.owner_id!=self.owner_id:
            raise PermissionError("Only the authenticated constitutional Owner may administer capabilities")
        return identity

    def grant(self,**_legacy:Any)->None:
        raise PermissionError("Unauthenticated actor_id-string grants are disabled; use grant_authenticated")

    def grant_authenticated(self,*,grant_id:str,agent_id:str,mission_id:str,compartment:str,
              resource:str,operation:str,risk:str,max_calls:int,expires_at:str,
              owner_token:str)->None:
        identity=self._owner_identity(owner_token)
        values=(grant_id,agent_id,mission_id,compartment,resource,operation,risk,expires_at)
        if any(not isinstance(x,str) or not x.strip() for x in values):
            raise ValueError("Grant fields must be non-empty")
        if risk not in RISK_ORDER or risk=="R5":raise ValueError("Unknown or prohibited risk class")
        if any(marker in (resource+":"+operation).lower().replace("-","_") for marker in RESERVED_ACTION_MARKERS):
            raise PermissionError("FGT-reserved capabilities cannot be granted")
        if isinstance(max_calls,bool) or not isinstance(max_calls,int) or max_calls<1:raise ValueError("max_calls must be positive")
        expiry=_utc(expires_at)
        if expiry<=_utc():raise ValueError("Grant expiry must be in the future")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            transaction_identity=self._owner_identity(owner_token,_connection=db)
            if transaction_identity.nonce!=identity.nonce:
                raise PermissionError("Owner session changed or was revoked before capability grant commit")
            identity=transaction_identity
            db.execute("""INSERT INTO capability_grants
                (grant_id,agent_id,mission_id,compartment,resource,operation,risk,max_calls,expires_at,created_by)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (grant_id,agent_id,mission_id,compartment,resource,operation,risk,max_calls,
                 expiry.isoformat(),identity.owner_id))
            if self.ledger is not None:
                self.ledger.append_in_transaction(db,actor_id=identity.owner_id,
                    actor_version="owner-session",domain="policy",event_type="policy.capability_granted",
                    aggregate_id=grant_id,correlation_id=grant_id,
                    payload={"agent_id":agent_id,"mission_id":mission_id,"compartment":compartment,
                        "resource":resource,"operation":operation,"risk":risk,"max_calls":max_calls,
                        "expires_at":expiry.isoformat()})

    def approve_action(self,**_legacy:Any)->str:
        raise PermissionError("Unauthenticated legacy approvals are disabled; use approve_action_authenticated")

    def approve_action_authenticated(self,*,approval_ref:str,action:Action,expires_at:str,
                                     owner_token:str,max_amount:str|None=None,
                                     max_quantity:str|None=None)->dict[str,str|None]:
        if self.owner_sessions is None or not callable(getattr(self.owner_sessions,"verify",None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        identity=self._owner_identity(owner_token)
        if not isinstance(approval_ref,str) or not approval_ref.strip():raise ValueError("approval_ref is required")
        if action.risk not in {"R3","R4"}:raise ValueError("Exact-action approval is reserved for R3/R4 actions")
        if not isinstance(action.payload,dict):raise ValueError("Action arguments must be a JSON object")
        if any(not isinstance(value,str) or not value.strip() for value in
               (action.agent_id,action.mission_id,action.compartment,action.resource,action.operation)):
            raise ValueError("Canonical action identity fields are required")
        if _is_reserved(action):raise PermissionError("FGT-reserved financial, production, custody or authority actions cannot be approved")
        if not isinstance(action.target_id,str) or not action.target_id.strip():
            raise ValueError("Exact-action approval requires a canonical target_id")
        if not isinstance(action.scope,str) or not action.scope.strip():
            raise ValueError("Exact-action approval requires an explicit scope")
        if action.approval_ref is not None or action.approval_nonce is not None:
            raise ValueError("Approval creation must not include an existing approval reference or nonce")
        requested_amount=_decimal(action.amount,"action.amount")
        requested_quantity=_decimal(action.quantity,"action.quantity")
        maximum_amount=_decimal(max_amount,"max_amount")
        maximum_quantity=_decimal(max_quantity,"max_quantity")
        if (requested_amount is None)!=(maximum_amount is None):
            raise ValueError("Requested amount and maximum amount must be supplied together")
        if (requested_quantity is None)!=(maximum_quantity is None):
            raise ValueError("Requested quantity and maximum quantity must be supplied together")
        if requested_amount is not None and requested_amount>maximum_amount:
            raise ValueError("Requested amount exceeds approved maximum")
        if requested_quantity is not None and requested_quantity>maximum_quantity:
            raise ValueError("Requested quantity exceeds approved maximum")
        expiry=_utc(expires_at)
        if expiry<=_utc():raise ValueError("Approval expiry must be in the future")
        digest=digest_action(action);nonce=secrets.token_urlsafe(32)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            transaction_identity=self._owner_identity(owner_token,_connection=db)
            if transaction_identity.nonce!=identity.nonce:
                raise PermissionError("Owner session changed or was revoked before action approval commit")
            identity=transaction_identity
            db.execute("""INSERT INTO action_approvals
                (approval_ref,mission_id,agent_id,resource,operation,payload_digest,expires_at,
                 approved_by,consumed_at,target_id,scope,max_amount,max_quantity,nonce,
                 approver_session_nonce,action_digest)
                VALUES(?,?,?,?,?,?,?,?,NULL,?,?,?,?,?,?,?)""",
                (approval_ref,action.mission_id,action.agent_id,action.resource,action.operation,
                 digest_payload(action.payload),expiry.isoformat(),identity.owner_id,action.target_id,
                 action.scope,max_amount,max_quantity,nonce,identity.nonce,digest))
            if self.ledger is not None:
                self.ledger.append_in_transaction(db,actor_id=identity.owner_id,
                    actor_version="owner-session",domain="policy",event_type="policy.exact_action_approved",
                    aggregate_id=approval_ref,correlation_id=approval_ref,
                    payload={"agent_id":action.agent_id,"mission_id":action.mission_id,
                        "action_name":f"{action.resource}:{action.operation}","target_id":action.target_id,
                        "scope":action.scope,"action_digest":digest,"expires_at":expiry.isoformat(),
                        "max_amount":max_amount,"max_quantity":max_quantity})
        return {"approval_ref":approval_ref,"nonce":nonce,"action_digest":digest,
                "expires_at":expiry.isoformat(),"approver_id":identity.owner_id,
                "approver_session_nonce":identity.nonce}

    def revoke(self,grant_id:str,*,actor_id:str)->None:
        raise PermissionError("Unauthenticated actor_id-string revocations are disabled; use revoke_authenticated")

    def revoke_authenticated(self,grant_id:str,*,owner_token:str)->None:
        identity=self._owner_identity(owner_token)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            transaction_identity=self._owner_identity(owner_token,_connection=db)
            if transaction_identity.nonce!=identity.nonce:
                raise PermissionError("Owner session changed or was revoked before capability revocation commit")
            identity=transaction_identity
            changed=db.execute("UPDATE capability_grants SET enabled=0 WHERE grant_id=? AND enabled=1",
                (grant_id,)).rowcount
            if changed!=1:raise KeyError(grant_id)
            if self.ledger is not None:
                self.ledger.append_in_transaction(db,actor_id=identity.owner_id,
                    actor_version="owner-session",domain="policy",event_type="policy.capability_revoked",
                    aggregate_id=grant_id,correlation_id=grant_id,payload={})

    def authorize(self,action:Action,*,now:str|None=None)->Decision:
        at=_utc(now);digest=digest_action(action)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            def decide(allowed:bool,reason:str,grant_id:str|None=None)->Decision:
                db.execute("""INSERT INTO policy_audit(at,agent_id,mission_id,resource,operation,
                    decision,reason,action_digest) VALUES(?,?,?,?,?,?,?,?)""",
                    (at.isoformat(),action.agent_id,action.mission_id,action.resource,
                     action.operation,"ALLOW" if allowed else "DENY",reason,digest))
                if self.ledger is not None:
                    self.ledger.append_in_transaction(db,actor_id=action.agent_id,
                        actor_version="policy-engine-v2",domain="policy",
                        event_type="policy.action_decided",aggregate_id=f"{action.mission_id}:{action.resource}",
                        correlation_id=action.mission_id,
                        payload={"resource":action.resource,"operation":action.operation,
                            "decision":"ALLOW" if allowed else "DENY","reason":reason,"action_digest":digest})
                return Decision(allowed,reason,grant_id,digest)

            if action.risk not in RISK_ORDER or action.risk=="R5":
                return decide(False,"prohibited_or_unknown_risk")
            if _is_reserved(action):
                return decide(False,"fgt_reserved_action_non_delegable")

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
            if match is None:return decide(False,"no_matching_active_capability")

            if action.risk in {"R3","R4"}:
                if not action.approval_ref or not action.approval_nonce:
                    return decide(False,"owner_exact_action_approval_required")
                approval=db.execute("""SELECT mission_id,agent_id,resource,operation,payload_digest,
                    expires_at,approved_by,consumed_at,target_id,scope,max_amount,max_quantity,
                    nonce,approver_session_nonce,action_digest
                    FROM action_approvals WHERE approval_ref=?""",(action.approval_ref,)).fetchone()
                if approval is None:
                    return decide(False,"approval_missing_expired_mismatched_or_replayed")
                (mission_id,agent_id,resource,operation,payload_hash,expires_at,approved_by,
                 consumed_at,target_id,scope,max_amount,max_quantity,nonce,session_nonce,stored_digest)=approval
                if (mission_id!=action.mission_id or agent_id!=action.agent_id or resource!=action.resource
                    or operation!=action.operation or payload_hash!=digest_payload(action.payload)
                    or target_id!=action.target_id or scope!=action.scope or nonce!=action.approval_nonce
                    or stored_digest!=digest or _utc(expires_at)<=at or approved_by!=self.owner_id
                    or consumed_at is not None or not session_nonce):
                    return decide(False,"approval_missing_expired_mismatched_or_replayed")
                session=db.execute("""SELECT owner_id,expires_at,revoked_at FROM owner_sessions WHERE nonce=?""",
                    (session_nonce,)).fetchone()
                if (session is None or session[0]!=self.owner_id or session[2] is not None
                    or session[1]<=int(at.timestamp())):
                    return decide(False,"approver_session_invalid_or_revoked")
                requested_amount=_decimal(action.amount,"action.amount")
                requested_quantity=_decimal(action.quantity,"action.quantity")
                approved_amount=_decimal(max_amount,"approved max_amount")
                approved_quantity=_decimal(max_quantity,"approved max_quantity")
                if ((requested_amount is None)!=(approved_amount is None)
                    or (requested_quantity is None)!=(approved_quantity is None)
                    or (requested_amount is not None and requested_amount>approved_amount)
                    or (requested_quantity is not None and requested_quantity>approved_quantity)):
                    return decide(False,"approved_amount_or_quantity_limit_exceeded")
                consumed=db.execute("""UPDATE action_approvals SET consumed_at=?
                    WHERE approval_ref=? AND consumed_at IS NULL""",(at.isoformat(),action.approval_ref)).rowcount
                if consumed!=1:return decide(False,"approval_missing_expired_mismatched_or_replayed")

            updated=db.execute("""UPDATE capability_grants SET calls_used=calls_used+1
                WHERE grant_id=? AND enabled=1 AND calls_used<max_calls""",(match[0],)).rowcount
            if updated!=1:return decide(False,"capability_quota_exhausted")
            return decide(True,"authorized_within_exact_grant",match[0])
