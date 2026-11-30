"""Fail-closed read-only authorization gateway for Whetzy; does not fetch data."""
from __future__ import annotations
import hashlib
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
    POLICY_VERSION = "whetzy-read-v2"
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
                approval_ref TEXT NOT NULL, policy_version TEXT NOT NULL,
                owner_approval_event_id INTEGER NOT NULL DEFAULT 0,
                approval_digest TEXT NOT NULL DEFAULT 'legacy-unbound')""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(whetzy_access_grants)")}
            if "approval_ref" not in columns:
                db.execute("ALTER TABLE whetzy_access_grants ADD COLUMN approval_ref TEXT NOT NULL DEFAULT 'legacy-unbound'")
            if "policy_version" not in columns:
                db.execute("ALTER TABLE whetzy_access_grants ADD COLUMN policy_version TEXT NOT NULL DEFAULT 'legacy-unbound'")
            if "owner_approval_event_id" not in columns:
                db.execute("ALTER TABLE whetzy_access_grants ADD COLUMN owner_approval_event_id INTEGER NOT NULL DEFAULT 0")
            if "approval_digest" not in columns:
                db.execute("ALTER TABLE whetzy_access_grants ADD COLUMN approval_digest TEXT NOT NULL DEFAULT 'legacy-unbound'")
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

    def _verify_owner_grant_approval(self, db: sqlite3.Connection, row: sqlite3.Row) -> tuple[int, str]:
        """Verify the exact FGT-authenticated grant event bound to this persisted scope."""
        approval_event_id = row["owner_approval_event_id"]
        if isinstance(approval_event_id, bool) or not isinstance(approval_event_id, int) or approval_event_id <= 0:
            raise WhetzyAccessDenied("Owner grant approval evidence is missing")

        binding = {
            "business_unit_id": row["business_unit_id"],
            "grant_id": row["grant_id"],
            "agent_id": row["agent_id"],
            "target_repository": row["target_repository"],
            "target_ref": row["target_ref"],
            "resource": row["resource"],
            "operation": row["operation"],
            "environment": row["environment"],
            "purpose": row["purpose"],
            "data_class": row["data_class"],
            "max_calls": row["max_calls"],
            "expires_at": row["expires_at"],
            "created_by": row["created_by"],
            "approval_reason_ref": row["approval_ref"],
            "policy_version": row["policy_version"],
        }
        expected_digest = hashlib.sha256(canonical_json(binding).encode("utf-8")).hexdigest()
        if row["approval_digest"] != expected_digest:
            raise WhetzyAccessDenied("Owner grant approval digest does not match the stored grant")

        event = db.execute("""SELECT event_id,timestamp_utc,actor_id,actor_version,domain,event_type,
            aggregate_id,correlation_id,payload_json,previous_hash,event_hash
            FROM ledger_events WHERE event_id=?""", (approval_event_id,)).fetchone()
        if event is None:
            raise WhetzyAccessDenied("Owner grant approval event is missing from the EventLedger")

        expected_payload = binding | {"approval_digest": expected_digest}
        try:
            actual_payload = json.loads(event["payload_json"])
        except (TypeError, json.JSONDecodeError):
            raise WhetzyAccessDenied("Owner grant approval event payload is invalid") from None
        if (
            event["actor_id"] != self.owner_id
            or event["actor_version"] != "owner-session"
            or event["domain"] != "whetzy-access"
            or event["event_type"] != "whetzy.read_grant_created"
            or event["aggregate_id"] != row["grant_id"]
            or event["correlation_id"] != row["grant_id"]
            or actual_payload != expected_payload
        ):
            raise WhetzyAccessDenied("Owner grant approval event is not bound to this exact scope")

        # Verify the referenced ledger entry's own hash and its immediate predecessor link.
        previous = db.execute(
            "SELECT event_hash FROM ledger_events WHERE event_id < ? ORDER BY event_id DESC LIMIT 1",
            (approval_event_id,),
        ).fetchone()
        expected_previous_hash = previous["event_hash"] if previous else "GENESIS"
        if event["previous_hash"] != expected_previous_hash:
            raise WhetzyAccessDenied("Owner grant approval event chain link is invalid")
        material = canonical_json({
            "timestamp_utc": event["timestamp_utc"],
            "actor_id": event["actor_id"],
            "actor_version": event["actor_version"],
            "domain": event["domain"],
            "event_type": event["event_type"],
            "aggregate_id": event["aggregate_id"],
            "correlation_id": event["correlation_id"],
            "payload_json": event["payload_json"],
            "previous_hash": event["previous_hash"],
        })
        expected_event_hash = hashlib.sha256(material.encode("utf-8")).hexdigest()
        if event["event_hash"] != expected_event_hash:
            raise WhetzyAccessDenied("Owner grant approval event hash is invalid")
        return approval_event_id, expected_digest

    def create_read_grant(self, *, owner_token: str, grant_id: str, agent_id: str,
                          resource: str, target_repository: str, target_ref: str,
                          environment: str, purpose: str, data_class: str,
                          expires_at: str, max_calls: int,
                          reason_ref: str) -> dict[str, Any]:
        """Create a read grant and its exact-scope FGT approval evidence atomically.

        The live Owner session is the approval action. reason_ref is supporting
        rationale only; it is not treated as proof of approval. The authoritative
        approval reference returned to callers is the EventLedger event ID + digest.
        """
        required = (grant_id, agent_id, resource, target_repository, target_ref, environment, purpose, data_class, reason_ref)
        if any(not isinstance(v, str) or not v.strip() for v in required):
            raise ValueError("All grant identity, scope, purpose and rationale fields required")
        if len(purpose) > 240 or len(reason_ref) > 500 or len(grant_id) > 128 or len(agent_id) > 128:
            raise ValueError("Grant metadata exceeds the configured length limits")
        if target_repository != self.TARGET_REPOSITORY or not (
            len(target_ref) == 40 and all(c in "0123456789abcdef" for c in target_ref)
        ):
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
        created_at = utc_now()

        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            binding = {
                "business_unit_id": self.BUSINESS_UNIT,
                "grant_id": grant_id,
                "agent_id": agent_id,
                "target_repository": target_repository,
                "target_ref": target_ref,
                "resource": resource,
                "operation": "read",
                "environment": environment,
                "purpose": purpose,
                "data_class": data_class,
                "max_calls": max_calls,
                "expires_at": expiry.isoformat(),
                "created_by": actor,
                "approval_reason_ref": reason_ref.strip(),
                "policy_version": self.POLICY_VERSION,
            }
            approval_digest = hashlib.sha256(canonical_json(binding).encode("utf-8")).hexdigest()
            db.execute("""INSERT INTO whetzy_access_grants
                (grant_id,business_unit_id,agent_id,target_repository,target_ref,resource,operation,
                 environment,purpose,data_class,max_calls,calls_used,expires_at,enabled,
                 created_by,created_at,revoked_at,revocation_ref,approval_ref,policy_version,
                 owner_approval_event_id,approval_digest)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,0,?,1,?,?,NULL,NULL,?,?,0,?)""",
                (grant_id,self.BUSINESS_UNIT,agent_id,target_repository,target_ref,resource,"read",
                 environment,purpose,data_class,max_calls,expiry.isoformat(),actor,created_at,
                 reason_ref.strip(),self.POLICY_VERSION,approval_digest))
            event = self.ledger.append_in_transaction(
                db, actor_id=actor, actor_version="owner-session", domain="whetzy-access",
                event_type="whetzy.read_grant_created", aggregate_id=grant_id,
                correlation_id=grant_id,
                payload=binding | {"approval_digest": approval_digest},
            )
            changed = db.execute("""UPDATE whetzy_access_grants
                SET owner_approval_event_id=?
                WHERE grant_id=? AND approval_digest=? AND owner_approval_event_id=0""",
                (event.event_id,grant_id,approval_digest)).rowcount
            if changed != 1:
                raise RuntimeError("Could not bind the Owner approval event to the read grant")

        return {
            "grant_id": grant_id,
            "owner_approval_event_id": event.event_id,
            "approval_digest": approval_digest,
            "approval_reason_ref": reason_ref.strip(),
            "policy_version": self.POLICY_VERSION,
        }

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
        if target_repository != self.TARGET_REPOSITORY or not (
            len(target_ref) == 40 and all(c in "0123456789abcdef" for c in target_ref)
        ):
            raise WhetzyAccessDenied("Repository/ref outside explicit Whetzy source boundary")
        if resource not in self.ALLOWED_RESOURCES or data_class not in self.ALLOWED_DATA_CLASSES:
            raise WhetzyAccessDenied("Resource/data class outside read-only allowlist")
        if environment != "github_read_only":
            raise WhetzyAccessDenied("Only github_read_only environment is enabled")
        if not isinstance(purpose,str) or not purpose.strip() or len(purpose) > 240:
            raise ValueError("Declared purpose of at most 240 characters required")
        now = datetime.now(timezone.utc)
        with sqlite3.connect(self.database,timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            # Verify against the same locked database snapshot as the grant/quota write;
            # concurrent session revocation cannot race past this authorization.
            claims, principal = self.runtime_sessions.verify(runtime_token,_connection=db)
            row = db.execute("""SELECT grant_id,business_unit_id,agent_id,target_repository,target_ref,resource,operation,
                environment,purpose,data_class,max_calls,calls_used,expires_at,enabled,created_by,created_at,
                revoked_at,revocation_ref,approval_ref,policy_version,owner_approval_event_id,approval_digest
                FROM whetzy_access_grants WHERE grant_id=? AND business_unit_id=?""",
                (grant_id,self.BUSINESS_UNIT)).fetchone()
            if row is None:
                raise WhetzyAccessDenied("No matching Whetzy grant")
            if (
                row["agent_id"] != principal.agent_id
                or row["target_repository"] != target_repository
                or row["target_ref"] != target_ref
                or row["resource"] != resource
                or row["operation"] != "read"
                or row["environment"] != environment
                or row["purpose"] != purpose
                or row["data_class"] != data_class
                or not row["enabled"]
                or row["revoked_at"] is not None
                or row["policy_version"] != self.POLICY_VERSION
            ):
                raise WhetzyAccessDenied("Whetzy grant scope mismatch or revoked")
            approval_event_id, approval_digest = self._verify_owner_grant_approval(db, row)
            if self._timestamp(row["expires_at"]) <= now:
                raise WhetzyAccessDenied("Whetzy grant expired")
            if row["calls_used"] >= row["max_calls"]:
                raise WhetzyAccessDenied("Whetzy grant quota exhausted")
            try:
                db.execute("""INSERT INTO whetzy_access_requests
                    (request_id,grant_id,agent_id,resource,operation,environment,purpose,data_class,authorized_at)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                    (request_id,grant_id,principal.agent_id,resource,"read",environment,purpose,data_class,now.isoformat()))
            except sqlite3.IntegrityError:
                raise WhetzyAccessDenied("Request ID replay detected") from None
            changed = db.execute("""UPDATE whetzy_access_grants SET calls_used=calls_used+1
                WHERE grant_id=? AND enabled=1 AND calls_used<max_calls AND revoked_at IS NULL
                AND approval_digest=? AND owner_approval_event_id=?""",
                (grant_id,approval_digest,approval_event_id)).rowcount
            if changed != 1:
                raise WhetzyAccessDenied("Grant quota exhausted, approval changed or grant revoked concurrently")
            self.ledger.append_in_transaction(
                db,actor_id=principal.agent_id,actor_version=principal.runtime_version,
                domain="whetzy-access",event_type="whetzy.read_authorized",aggregate_id=grant_id,
                correlation_id=request_id,payload={"business_unit_id":self.BUSINESS_UNIT,
                    "target_repository":target_repository,"target_ref":target_ref,"resource":resource,
                    "operation":"read","environment":environment,"purpose":purpose,
                    "data_class":data_class,"request_id":request_id,
                    "runtime_nonce":claims["nonce"],"policy_version":self.POLICY_VERSION,
                    "owner_approval_event_id":approval_event_id,"approval_digest":approval_digest})
        # Authorization only: no connector or data retrieval is performed here.
        return {"authorized":True,"business_unit_id":self.BUSINESS_UNIT,
            "principal_id":principal.agent_id,"actor_version":principal.runtime_version,
            "authorization_mode":"runtime_principal","grant_id":grant_id,"request_id":request_id,
            "target_repository":target_repository,"target_ref":target_ref,"resource":resource,
            "operation":"read","environment":environment,"purpose":purpose,"data_class":data_class,
            "policy_version":self.POLICY_VERSION,"approval_ref":row["approval_ref"],
            "owner_approval_event_id":approval_event_id,"approval_digest":approval_digest,
            "note":"Authorization only; no connector or data retrieval was executed."}


    def authorize_owner_read(self, *, owner_token: str, grant_id: str, request_id: str,
                             resource: str, target_repository: str, target_ref: str,
                             environment: str, purpose: str, data_class: str) -> dict[str, Any]:
        """Authorize one direct FGT read against an exact, FGT-created grant.

        This path is deliberately distinct from agent authorization. It grants no
        runtime principal, and it performs no network or data-fetch operation.
        """
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 128:
            raise ValueError("Unique request ID of at most 128 characters required")
        if target_repository != self.TARGET_REPOSITORY or not (
            len(target_ref) == 40 and all(c in "0123456789abcdef" for c in target_ref)
        ):
            raise WhetzyAccessDenied("Repository/ref outside explicit Whetzy source boundary")
        if resource not in self.ALLOWED_RESOURCES or data_class not in self.ALLOWED_DATA_CLASSES:
            raise WhetzyAccessDenied("Resource/data class outside read-only allowlist")
        if environment != "github_read_only":
            raise WhetzyAccessDenied("Only github_read_only environment is enabled")
        if not isinstance(purpose, str) or not purpose.strip() or len(purpose) > 240:
            raise ValueError("Declared purpose of at most 240 characters required")
        now = datetime.now(timezone.utc)
        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_token, _connection=db)
            if actor != self.owner_id:
                raise WhetzyAccessDenied("Only the constitutional Owner may invoke a direct Whetzy read")
            row = db.execute("""SELECT grant_id,business_unit_id,agent_id,target_repository,target_ref,resource,operation,
                environment,purpose,data_class,max_calls,calls_used,expires_at,enabled,created_by,created_at,
                revoked_at,revocation_ref,approval_ref,policy_version,owner_approval_event_id,approval_digest
                FROM whetzy_access_grants WHERE grant_id=? AND business_unit_id=?""",
                (grant_id, self.BUSINESS_UNIT)).fetchone()
            if row is None:
                raise WhetzyAccessDenied("No matching Whetzy grant")
            if (
                row["agent_id"] != actor
                or row["created_by"] != actor
                or row["target_repository"] != target_repository
                or row["target_ref"] != target_ref
                or row["resource"] != resource
                or row["operation"] != "read"
                or row["environment"] != environment
                or row["purpose"] != purpose
                or row["data_class"] != data_class
                or not row["enabled"]
                or row["revoked_at"] is not None
                or row["policy_version"] != self.POLICY_VERSION
            ):
                raise WhetzyAccessDenied("Owner grant scope mismatch, non-Owner grant or revoked")
            approval_event_id, approval_digest = self._verify_owner_grant_approval(db, row)
            if self._timestamp(row["expires_at"]) <= now:
                raise WhetzyAccessDenied("Whetzy Owner grant expired")
            if row["calls_used"] >= row["max_calls"]:
                raise WhetzyAccessDenied("Whetzy Owner grant quota exhausted")
            try:
                db.execute("""INSERT INTO whetzy_access_requests
                    (request_id,grant_id,agent_id,resource,operation,environment,purpose,data_class,authorized_at)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                    (request_id, grant_id, actor, resource, "read", environment, purpose,
                     data_class, now.isoformat()))
            except sqlite3.IntegrityError:
                raise WhetzyAccessDenied("Request ID replay detected") from None
            changed = db.execute("""UPDATE whetzy_access_grants SET calls_used=calls_used+1
                WHERE grant_id=? AND enabled=1 AND calls_used<max_calls AND revoked_at IS NULL
                AND approval_digest=? AND owner_approval_event_id=? AND agent_id=? AND created_by=?""",
                (grant_id, approval_digest, approval_event_id, actor, actor)).rowcount
            if changed != 1:
                raise WhetzyAccessDenied("Owner grant quota exhausted, approval changed or grant revoked concurrently")
            event = self.ledger.append_in_transaction(
                db,
                actor_id=actor,
                actor_version="owner-session",
                domain="whetzy-access",
                event_type="whetzy.read_authorized",
                aggregate_id=grant_id,
                correlation_id=request_id,
                payload={
                    "business_unit_id": self.BUSINESS_UNIT,
                    "target_repository": target_repository,
                    "target_ref": target_ref,
                    "resource": resource,
                    "operation": "read",
                    "environment": environment,
                    "purpose": purpose,
                    "data_class": data_class,
                    "request_id": request_id,
                    "authorization_mode": "owner_invoked",
                    "policy_version": self.POLICY_VERSION,
                    "owner_approval_event_id": approval_event_id,
                    "approval_digest": approval_digest,
                },
            )
        return {
            "authorized": True,
            "business_unit_id": self.BUSINESS_UNIT,
            "principal_id": actor,
            "actor_version": "owner-session",
            "authorization_mode": "owner_invoked",
            "grant_id": grant_id,
            "request_id": request_id,
            "target_repository": target_repository,
            "target_ref": target_ref,
            "resource": resource,
            "operation": "read",
            "environment": environment,
            "purpose": purpose,
            "data_class": data_class,
            "policy_version": self.POLICY_VERSION,
            "approval_ref": row["approval_ref"],
            "owner_approval_event_id": approval_event_id,
            "approval_digest": approval_digest,
            "authorization_event_id": event.event_id,
            "note": "FGT Owner authorization only; no connector or data retrieval occurs inside the gateway.",
        }
