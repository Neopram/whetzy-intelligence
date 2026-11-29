"""Fail-closed read-only authorization gateway for Whetzy; does not fetch data."""
from __future__ import annotations
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from .ledger import EventLedger, canonical_json, utc_now

class WhetzyAccessDenied(PermissionError):
    """A Whetzy request has no valid exact-scope grant."""

class WhetzyGovernanceGateway:
    BUSINESS_UNIT = "whetzy"
    TARGET_REPOSITORY = "Neopram/whetzy"
    POLICY_VERSION = "whetzy-read-v1"
    ALLOWED_RESOURCES = {
        "github.repository.metadata", "github.repository.source",
    }
    ALLOWED_DATA_CLASSES = {"public", "internal"}
    MAX_GRANT_TTL_SECONDS = 86400
    MAX_CALLS = 1000

    def __init__(self, database: str | Path, *, owner_sessions: Any,
                 runtime_sessions: Any, ledger: EventLedger, owner_id: str = "FGT"):
        if owner_sessions is None or runtime_sessions is None or ledger is None:
            raise ValueError("Trusted Owner/runtime sessions and ledger are required")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("Owner identity is required")
        self.database = str(Path(database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("WhetzyGovernanceGateway and EventLedger must share one database")
        for authority_name, authority in (("OwnerSessionAuthority",owner_sessions),
                ("SessionAuthority",runtime_sessions)):
            if Path(authority.database).resolve()!=Path(self.database).resolve():
                raise ValueError(f"WhetzyGovernanceGateway and {authority_name} must share one database")
        self.owner_sessions, self.runtime_sessions = owner_sessions, runtime_sessions
        self.ledger, self.owner_id = ledger, owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS whetzy_access_grants(
                grant_id TEXT PRIMARY KEY, business_unit_id TEXT NOT NULL,
                agent_id TEXT NOT NULL, target_repository TEXT NOT NULL, target_ref TEXT NOT NULL,
                resource TEXT NOT NULL, operation TEXT NOT NULL, environment TEXT NOT NULL,
                purpose TEXT NOT NULL, data_class TEXT NOT NULL,
                max_calls INTEGER NOT NULL, calls_used INTEGER NOT NULL DEFAULT 0,
                expires_at TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
                created_by TEXT NOT NULL, created_at TEXT NOT NULL,
                revoked_at TEXT, revocation_ref TEXT,
                approval_ref TEXT NOT NULL, policy_version TEXT NOT NULL)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(whetzy_access_grants)")}
            if "approval_ref" not in columns:
                db.execute("ALTER TABLE whetzy_access_grants ADD COLUMN approval_ref TEXT NOT NULL DEFAULT 'legacy-unbound'")
            if "policy_version" not in columns:
                db.execute("ALTER TABLE whetzy_access_grants ADD COLUMN policy_version TEXT NOT NULL DEFAULT 'legacy-unbound'")
            db.execute("""CREATE TABLE IF NOT EXISTS whetzy_access_requests(
                request_id TEXT PRIMARY KEY, grant_id TEXT NOT NULL, agent_id TEXT NOT NULL,
                resource TEXT NOT NULL, operation TEXT NOT NULL, environment TEXT NOT NULL,
                purpose TEXT NOT NULL, data_class TEXT NOT NULL, authorized_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS whetzy_access_audit_outbox(
                outbox_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, actor_version TEXT NOT NULL,
                event_type TEXT NOT NULL, aggregate_id TEXT NOT NULL, correlation_id TEXT NOT NULL,
                payload_json TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('PENDING','RECONCILED')),
                created_at TEXT NOT NULL, reconciled_at TEXT, last_error TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_whetzy_audit_outbox_status ON whetzy_access_audit_outbox(status,created_at)")

    @staticmethod
    def _timestamp(value: str) -> datetime:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("ISO-8601 timestamp with timezone required")
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("Timestamp must include timezone")
        return parsed.astimezone(timezone.utc)

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None) -> str:
        identity = self.owner_sessions.verify(token, _connection=_connection) if _connection is not None else self.owner_sessions.verify(token)
        if identity.owner_id != self.owner_id:
            raise WhetzyAccessDenied("Only FGT may administer Whetzy grants")
        return identity.owner_id

    def create_read_grant(self, *, owner_token: str, grant_id: str, agent_id: str,
                          resource: str, target_repository: str, target_ref: str,
                          environment: str, purpose: str, data_class: str,
                          expires_at: str, max_calls: int,
                          reason_ref: str) -> None:
        required = (grant_id, agent_id, resource, target_repository, target_ref, environment, purpose, data_class, reason_ref)
        if any(not isinstance(v, str) or not v.strip() for v in required):
            raise ValueError("All grant identity, scope, purpose and evidence fields required")
        if len(purpose) > 240 or len(reason_ref) > 500 or len(grant_id) > 128 or len(agent_id) > 128:
            raise ValueError("Grant metadata exceeds the configured length limits")
        if target_repository != self.TARGET_REPOSITORY or not ((len(target_ref) == 40 and all(c in "0123456789abcdef" for c in target_ref))):
            raise WhetzyAccessDenied("Repository/ref is outside the explicit Whetzy source boundary")
        if resource not in self.ALLOWED_RESOURCES:
            raise WhetzyAccessDenied("Resource outside initial Whetzy read allowlist")
        if data_class not in self.ALLOWED_DATA_CLASSES:
            raise WhetzyAccessDenied("Personal, financial, secret and unknown data denied")
        if environment != "github_read_only":
            raise WhetzyAccessDenied("Only github_read_only environment is grantable")
        if isinstance(max_calls, bool) or not isinstance(max_calls, int) or not 1 <= max_calls <= self.MAX_CALLS:
            raise ValueError("Quota must be between 1 and 1000")
        expiry = self._timestamp(expires_at)
        now = datetime.now(timezone.utc)
        if expiry <= now or (expiry - now).total_seconds() > self.MAX_GRANT_TTL_SECONDS:
            raise ValueError("Grant expiry must be within the next 24 hours")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            db.execute("""INSERT INTO whetzy_access_grants
                (grant_id,business_unit_id,agent_id,target_repository,target_ref,resource,operation,
                 environment,purpose,data_class,max_calls,calls_used,expires_at,enabled,
                 created_by,created_at,revoked_at,revocation_ref,approval_ref,policy_version)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,0,?,1,?,?,NULL,NULL,?,?)""",
                (grant_id,self.BUSINESS_UNIT,agent_id,target_repository,target_ref,resource,"read",
                 environment,purpose,data_class,max_calls,expiry.isoformat(),actor,utc_now(),
                 reason_ref.strip(),self.POLICY_VERSION))
            self.ledger.append_in_transaction(db,actor_id=actor,actor_version="owner-session",domain="whetzy-access",
                event_type="whetzy.read_grant_created",aggregate_id=grant_id,correlation_id=grant_id,
                payload={"business_unit_id":self.BUSINESS_UNIT,"agent_id":agent_id,
                    "target_repository":target_repository,"target_ref":target_ref,"resource":resource,
                    "operation":"read","environment":environment,"purpose":purpose,"data_class":data_class,
                    "max_calls":max_calls,"expires_at":expiry.isoformat(),"approval_ref":reason_ref.strip(),
                    "policy_version":self.POLICY_VERSION})

    def revoke_read_grant(self, *, owner_token: str, grant_id: str, reason_ref: str) -> None:
        if not isinstance(grant_id,str) or not grant_id.strip() or not isinstance(reason_ref,str) or not reason_ref.strip():
            raise ValueError("Grant ID and revocation evidence are required")
        audit_error = None
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            now = utc_now()
            changed = db.execute("""UPDATE whetzy_access_grants
                SET enabled=0,revoked_at=?,revocation_ref=?
                WHERE grant_id=? AND enabled=1 AND revoked_at IS NULL""",
                (now,reason_ref.strip(),grant_id)).rowcount
            if changed != 1:
                raise WhetzyAccessDenied("Grant unknown, revoked or inactive")
            payload={"reason_ref":reason_ref.strip(),"policy_version":self.POLICY_VERSION}
            try:
                self.ledger.append_in_transaction(db,actor_id=actor,actor_version="owner-session",
                    domain="whetzy-access",event_type="whetzy.read_grant_revoked",
                    aggregate_id=grant_id,correlation_id=grant_id,payload=payload)
            except Exception as exc:
                db.execute("""INSERT INTO whetzy_access_audit_outbox
                    (outbox_id,actor_id,actor_version,event_type,aggregate_id,correlation_id,
                     payload_json,status,created_at,reconciled_at,last_error)
                    VALUES(?,?,?,'whetzy.read_grant_revoked',?,?,?,'PENDING',?,NULL,?)""",
                    (uuid.uuid4().hex,actor,"owner-session",grant_id,grant_id,
                     canonical_json(payload),now,str(exc)[:500]))
                audit_error=exc
        # The disabled grant and pending audit intent commit together. Never reactivate
        # an emergency-revoked grant merely because the hash-chain append was unavailable.
        if audit_error is not None:
            raise audit_error

    def reconcile_audit_outbox(self, *, owner_token: str, limit: int = 100) -> dict[str, int]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with sqlite3.connect(self.database,timeout=10) as db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_token,_connection=db)
            rows=db.execute("""SELECT outbox_id,actor_id,actor_version,event_type,
                aggregate_id,correlation_id,payload_json FROM whetzy_access_audit_outbox
                WHERE status='PENDING' ORDER BY created_at,outbox_id LIMIT ?""",(limit,)).fetchall()
            for row in rows:
                self.ledger.append_in_transaction(db,actor_id=row["actor_id"],
                    actor_version=row["actor_version"],domain="whetzy-access",
                    event_type=row["event_type"],aggregate_id=row["aggregate_id"],
                    correlation_id=row["correlation_id"],payload=json.loads(row["payload_json"]))
                db.execute("""UPDATE whetzy_access_audit_outbox SET status='RECONCILED',
                    reconciled_at=?,last_error=NULL WHERE outbox_id=? AND status='PENDING'""",
                    (utc_now(),row["outbox_id"]))
            pending=db.execute("SELECT COUNT(*) FROM whetzy_access_audit_outbox WHERE status='PENDING'").fetchone()[0]
        return {"reconciled":len(rows),"pending":pending}

    def authorize_read(self, *, runtime_token: str, grant_id: str, request_id: str,
                       resource: str, target_repository: str, target_ref: str,
                       environment: str, purpose: str, data_class: str) -> dict[str, Any]:
        if not isinstance(request_id,str) or not request_id.strip() or len(request_id) > 128:
            raise ValueError("Unique request ID of at most 128 characters required")
        if target_repository != self.TARGET_REPOSITORY or not (len(target_ref) == 40 and all(c in "0123456789abcdef" for c in target_ref))):
            raise WhetzyAccessDenied("Repository/ref outside explicit Whetzy source boundary")
        if resource not in self.ALLOWED_RESOURCES or data_class not in self.ALLOWED_DATA_CLASSES:
            raise WhetzyAccessDenied("Resource/data class outside read-only allowlist")
        if environment != "github_read_only":
            raise WhetzyAccessDenied("Only github_read_only environment is enabled")
        if not isinstance(purpose,str) or not purpose.strip() or len(purpose) > 240:
            raise ValueError("Declared purpose of at most 240 characters required")
        now = datetime.now(timezone.utc)
        with sqlite3.connect(self.database,timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            # Verify against the same locked database snapshot as the grant/quota write;
            # concurrent session revocation cannot race past this authorization.
            claims, principal = self.runtime_sessions.verify(runtime_token,_connection=db)
            row = db.execute("""SELECT agent_id,target_repository,target_ref,resource,operation,environment,purpose,data_class,
                max_calls,calls_used,expires_at,enabled,revoked_at,policy_version,approval_ref
                FROM whetzy_access_grants WHERE grant_id=? AND business_unit_id=?""",
                (grant_id,self.BUSINESS_UNIT)).fetchone()
            if row is None:
                raise WhetzyAccessDenied("No matching Whetzy grant")
            if (row[0]!=principal.agent_id or row[1]!=target_repository or row[2]!=target_ref
                or row[3]!=resource or row[4]!="read" or row[5]!=environment
                or row[6]!=purpose or row[7]!=data_class or not row[11] or row[12] is not None
                or row[13]!=self.POLICY_VERSION or not row[14] or row[14]=="legacy-unbound"):
                raise WhetzyAccessDenied("Whetzy grant scope mismatch or revoked")
            if self._timestamp(row[10]) <= now:
                raise WhetzyAccessDenied("Whetzy grant expired")
            if row[9] >= row[8]:
                raise WhetzyAccessDenied("Whetzy grant quota exhausted")
            try:
                db.execute("""INSERT INTO whetzy_access_requests
                    (request_id,grant_id,agent_id,resource,operation,environment,purpose,data_class,authorized_at)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                    (request_id,grant_id,principal.agent_id,resource,"read",environment,purpose,data_class,now.isoformat()))
            except sqlite3.IntegrityError:
                raise WhetzyAccessDenied("Request ID replay detected") from None
            changed = db.execute("""UPDATE whetzy_access_grants SET calls_used=calls_used+1
                WHERE grant_id=? AND enabled=1 AND calls_used<max_calls AND revoked_at IS NULL""",
                (grant_id,)).rowcount
            if changed != 1:
                raise WhetzyAccessDenied("Grant quota exhausted or revoked concurrently")
            self.ledger.append_in_transaction(db,actor_id=principal.agent_id,actor_version=principal.runtime_version,
                domain="whetzy-access",event_type="whetzy.read_authorized",aggregate_id=grant_id,
                correlation_id=request_id,payload={"business_unit_id":self.BUSINESS_UNIT,"target_repository":target_repository,
                    "target_ref":target_ref,"resource":resource,"operation":"read","environment":environment,
                    "purpose":purpose,"data_class":data_class,"request_id":request_id,
                    "runtime_nonce":claims["nonce"],"policy_version":self.POLICY_VERSION})
        # Authorization only: no connector or data retrieval is performed here.
        return {"authorized":True,"business_unit_id":self.BUSINESS_UNIT,
            "principal_id":principal.agent_id,"grant_id":grant_id,"request_id":request_id,
            "target_repository":target_repository,"target_ref":target_ref,"resource":resource,"operation":"read","environment":environment,"purpose":purpose,
            "data_class":data_class,"policy_version":self.POLICY_VERSION,
            "approval_ref":row[14],
            "note":"Authorization only; no connector or data retrieval was executed."}
