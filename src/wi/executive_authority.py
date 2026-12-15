"""JARVIS executive identity and bounded authority boundary.
JARVIS may observe, analyze, coordinate and prepare recommendations. This
service deliberately exposes no execution, grant, payment or deployment API.
All checks require a verified FGT Owner session and are recorded in the
existing event ledger plus an append-only local audit table.
"""
from __future__ import annotations
import hashlib
import sqlite3
from pathlib import Path
from typing import Any
from .ledger import EventLedger, canonical_json, utc_now
from contextlib import closing

class ExecutiveAuthorityError(PermissionError):
    """JARVIS mandate or Owner authentication boundary rejected a request."""

class ExecutiveAuthority:
    PRINCIPAL_ID = "JARVIS"
    OWNER_ID = "FGT"
    ALLOWED_SCOPES = frozenset({"OBSERVE", "ANALYZE", "COORDINATE", "PREPARE", "RECOMMEND"})
    ALLOWED_ACTION_SCOPES = {
        "READ_STATUS": "OBSERVE", "READ_TELEMETRY": "OBSERVE",
        "READ_GOVERNANCE": "OBSERVE", "READ_MISSION": "OBSERVE",
        "ANALYZE_EVIDENCE": "ANALYZE", "COMPARE_OPTIONS": "ANALYZE",
        "COORDINATE_INTERNAL": "COORDINATE", "DRAFT_PLAN": "PREPARE",
        "PREPARE_RECOMMENDATION": "PREPARE", "RECOMMEND_ACTION": "RECOMMEND",
    }
    RESERVED_ACTIONS = frozenset({
        "SPEND", "SPENDING", "CONTRACT", "CONTRACTS", "HIRE", "HIRING",
        "DEPLOY_PRODUCTION", "PRODUCTION_DEPLOYMENT", "CHANGE_LEGAL", "CHANGE_IP",
        "CHANGE_OWNERSHIP", "SENSITIVE_DATA_ACCESS", "PAYMENT", "PAYMENTS",
        "WITHDRAW", "WITHDRAWAL", "CUSTODY", "LIVE_TRADE", "LIVE_TRADING",
        "TOKEN_ISSUANCE", "TOKEN_ALLOCATION", "CHANGE_AUTHORITY", "TRANSFER_FUNDS",
        "SIGN_TRANSACTION",
    })
    RESERVED_SCOPE_PREFIXES = (
        "FINANCIAL_EXECUTION", "PRODUCTION_EXECUTION", "CUSTODY", "PAYMENT",
        "WITHDRAWAL", "LEGAL_CHANGE", "OWNERSHIP_CHANGE", "AUTHORITY_ADMIN",
    )

    def __init__(self, database: str | Path, *, owner_sessions: Any,
                 ledger: EventLedger, owner_id: str = "FGT"):
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if owner_id != self.OWNER_ID:
            raise ValueError("JARVIS constitutional Owner must be FGT")
        self.database = str(Path(database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("ExecutiveAuthority and EventLedger must share one database")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("ExecutiveAuthority and OwnerSessionAuthority must share one database")
        self.owner_sessions = owner_sessions
        self.ledger = ledger
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS executive_authority_audit(
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL,
                principal_id TEXT NOT NULL, owner_id TEXT NOT NULL, action TEXT NOT NULL,
                scope TEXT NOT NULL, target_id TEXT, decision TEXT NOT NULL,
                reason TEXT NOT NULL, context_digest TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS executive_authority_audit_no_update
                BEFORE UPDATE ON executive_authority_audit
                BEGIN SELECT RAISE(ABORT, 'executive authority audit is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS executive_authority_audit_no_delete
                BEFORE DELETE ON executive_authority_audit
                BEGIN SELECT RAISE(ABORT, 'executive authority audit is append-only'); END""")

    @staticmethod
    def _normalize(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
        return value.strip().upper().replace("-", "_").replace(" ", "_")

    def _owner(self, token: str) -> str:
        try:
            identity = self.owner_sessions.verify(token)
        except Exception as exc:
            raise ExecutiveAuthorityError("A valid authenticated FGT Owner session is required") from exc
        if identity.owner_id != self.owner_id:
            raise ExecutiveAuthorityError("Authenticated session is not constitutional Owner FGT")
        return identity.owner_id

    def _record(self, *, owner_token: str, owner_id: str, action: str, scope: str,
                target_id: str | None, decision: str, reason: str,
                context: dict[str, Any]) -> None:
        digest = hashlib.sha256(canonical_json(context).encode("utf-8")).hexdigest()
        at = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            identity = self.owner_sessions.verify(owner_token, _connection=db)
            if identity.owner_id != self.owner_id or identity.owner_id != owner_id:
                raise ExecutiveAuthorityError("Owner session changed before authority audit commit")
            db.execute("""INSERT INTO executive_authority_audit
                (at,principal_id,owner_id,action,scope,target_id,decision,reason,context_digest)
                VALUES(?,?,?,?,?,?,?,?,?)""",
                (at, self.PRINCIPAL_ID, owner_id, action, scope, target_id,
                 decision, reason, digest))
            self.ledger.append_in_transaction(db, actor_id=self.PRINCIPAL_ID,
                actor_version="executive-authority-v1", domain="executive",
                event_type="executive.authority_checked",
                aggregate_id=f"{action}:{scope}", correlation_id=target_id or digest[:24],
                payload={"owner_id": owner_id, "action": action, "scope": scope,
                         "target_id": target_id, "decision": decision, "reason": reason,
                         "context_digest": digest})

    def authorize(self, *, owner_token: str, action: str, scope: str,
                  target_id: str | None = None,
                  context: dict[str, Any] | None = None) -> dict[str, Any]:
        owner_id = self._owner(owner_token)
        action_key = self._normalize(action, "action")
        scope_key = self._normalize(scope, "scope")
        if target_id is not None and (not isinstance(target_id, str) or not target_id.strip()):
            raise ValueError("target_id must be null or a non-empty string")
        if context is None:
            context = {}
        if not isinstance(context, dict):
            raise ValueError("context must be an object")
        canonical_json(context)
        if action_key in self.RESERVED_ACTIONS or any(
            scope_key.startswith(prefix) for prefix in self.RESERVED_SCOPE_PREFIXES
        ):
            decision, reason = "DENY", "FGT_RESERVED_NON_DELEGABLE"
        elif action_key not in self.ALLOWED_ACTION_SCOPES:
            decision, reason = "DENY", "ACTION_NOT_IN_JARVIS_MANDATE"
        elif scope_key not in self.ALLOWED_SCOPES or self.ALLOWED_ACTION_SCOPES[action_key] != scope_key:
            decision, reason = "DENY", "SCOPE_NOT_IN_JARVIS_MANDATE"
        else:
            decision, reason = "ALLOW", "WITHIN_BOUNDED_EXECUTIVE_MANDATE"
        self._record(owner_token=owner_token, owner_id=owner_id, action=action_key, scope=scope_key,
                     target_id=target_id, decision=decision, reason=reason, context=context)
        return {"principal_id": self.PRINCIPAL_ID, "owner_id": owner_id,
                "action": action_key, "scope": scope_key, "target_id": target_id,
                "allowed": decision == "ALLOW", "decision": decision, "reason": reason,
                "execution_performed": False, "authority_granted": False}

    def snapshot(self, *, owner_token: str) -> dict[str, Any]:
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            try:
                identity=self.owner_sessions.verify(owner_token,_connection=db)
            except Exception as exc:
                raise ExecutiveAuthorityError("A valid authenticated FGT Owner session is required") from exc
            if identity.owner_id != self.owner_id:
                raise ExecutiveAuthorityError("Authenticated session is not constitutional Owner FGT")
            owner_id=identity.owner_id
            count = db.execute("SELECT COUNT(*) FROM executive_authority_audit").fetchone()[0]
        return {"principal_id": self.PRINCIPAL_ID, "authenticated_owner": owner_id,
                "mandate_status": "BOUNDED_READ_AND_PREPARATION_ONLY",
                "allowed_scopes": sorted(self.ALLOWED_SCOPES),
                "reserved_actions": sorted(self.RESERVED_ACTIONS), "default_deny": True,
                "rank_xp_academy_or_votes_grant_authority": False,
                "execution_capability": False, "delegation_administration": False,
                "external_notifications": "DISABLED", "audit_records": count}
