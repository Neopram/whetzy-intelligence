"""Evidence-backed opportunity discovery and default-deny eligibility review.

This registry stores source references and review metadata only. It performs no
web polling, application submission, outreach, scanning, contracting or spending.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now


class OpportunityDenied(PermissionError):
    """An opportunity action failed its authenticated authority boundary."""


class OpportunityValidationError(ValueError):
    """An opportunity record or eligibility matrix is invalid."""


class OpportunityRegistry:
    CATEGORIES = {"GRANT", "CREDIT", "AFFILIATE", "BOUNTY", "PARTNERSHIP", "DEMAND", "OTHER"}
    RESEARCH_DEPARTMENTS = {"research-ventures", "research", "venture-foundry"}
    RESEARCH_SKILLS = {
        "source-evaluation", "evidence-synthesis", "market-research",
        "commercial-research", "buyer-research",
    }
    MATRIX = {
        "country_eligibility": {"ELIGIBLE", "INELIGIBLE", "UNKNOWN"},
        "entity_eligibility": {"ELIGIBLE", "INELIGIBLE", "UNKNOWN"},
        "terms_status": {"REVIEWED_ACCEPTABLE", "PROHIBITED", "UNKNOWN"},
        "ip_license_status": {"CLEAR", "RESTRICTED", "UNKNOWN"},
        "tax_status": {"REVIEWED", "REQUIRES_ADVICE", "UNKNOWN"},
        "deadline_status": {"OPEN", "CLOSED", "UNKNOWN"},
        "activity_scope": {"IN_SCOPE", "OUT_OF_SCOPE", "UNKNOWN"},
    }
    ELIGIBLE_VALUES = {
        "country_eligibility": "ELIGIBLE",
        "entity_eligibility": "ELIGIBLE",
        "terms_status": "REVIEWED_ACCEPTABLE",
        "ip_license_status": "CLEAR",
        "tax_status": "REVIEWED",
        "deadline_status": "OPEN",
        "activity_scope": "IN_SCOPE",
    }

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, *, ledger: EventLedger,
                 owner_sessions: Any, runtime_sessions: Any, owner_id: str = "FGT"):
        if owner_id != "FGT":
            raise ValueError("Opportunity governance is bound to constitutional Owner FGT")
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if runtime_sessions is None or not callable(getattr(runtime_sessions, "verify", None)):
            raise ValueError("Trusted runtime SessionAuthority is required")
        self.database = str(database)
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("Opportunity registry and EventLedger must share one database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS opportunity_records(
                    opportunity_id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    jurisdiction TEXT NOT NULL,
                    source_ref TEXT NOT NULL,
                    source_sha256 TEXT NOT NULL,
                    evidence_refs_json TEXT NOT NULL,
                    discovered_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS opportunity_review_events(
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    opportunity_id TEXT NOT NULL REFERENCES opportunity_records(opportunity_id),
                    state TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    decision_ref TEXT NOT NULL,
                    matrix_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_opportunity_category
                    ON opportunity_records(category, expires_at);
                CREATE INDEX IF NOT EXISTS idx_opportunity_review_history
                    ON opportunity_review_events(opportunity_id, event_id);
                CREATE TRIGGER IF NOT EXISTS opportunity_records_no_update
                    BEFORE UPDATE ON opportunity_records
                    BEGIN SELECT RAISE(ABORT,'opportunity records are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS opportunity_records_no_delete
                    BEFORE DELETE ON opportunity_records
                    BEGIN SELECT RAISE(ABORT,'opportunity records are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS opportunity_review_events_no_update
                    BEFORE UPDATE ON opportunity_review_events
                    BEGIN SELECT RAISE(ABORT,'opportunity review events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS opportunity_review_events_no_delete
                    BEFORE DELETE ON opportunity_review_events
                    BEGIN SELECT RAISE(ABORT,'opportunity review events are append-only'); END;
            """)

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None):
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise OpportunityDenied("Authenticated FGT Owner session required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise OpportunityDenied("Only constitutional Owner FGT may review eligibility")
        return identity

    def _actor(self, *, owner_token: str | None, agent_token: str | None,
               _connection: sqlite3.Connection | None = None):
        if bool(owner_token) == bool(agent_token):
            raise OpportunityDenied("Supply exactly one authenticated Owner or agent session")
        if owner_token:
            owner = self._owner(owner_token, _connection=_connection)
            return owner.owner_id
        try:
            _, principal = self.runtime_sessions.verify(agent_token, _connection=_connection)
        except Exception as exc:
            raise OpportunityDenied("Valid runtime agent session required") from exc
        if not (set(principal.departments) & self.RESEARCH_DEPARTMENTS):
            raise OpportunityDenied("Agent is outside authorized opportunity research departments")
        if not (set(principal.skills) & self.RESEARCH_SKILLS):
            raise OpportunityDenied("Agent lacks an approved opportunity research competency")
        return principal.agent_id

    @staticmethod
    def _timestamp(value: str, field: str) -> datetime:
        if not isinstance(value, str) or not value.strip():
            raise OpportunityValidationError(f"{field} must be a timezone-aware timestamp")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise OpportunityValidationError(f"{field} is invalid") from exc
        if parsed.tzinfo is None:
            raise OpportunityValidationError(f"{field} must include a timezone")
        return parsed.astimezone(timezone.utc)

    def create(self, *, opportunity_id: str, category: str, title: str,
               jurisdiction: str, source_ref: str, source_sha256: str,
               evidence_refs: list[str], expires_at: str,
               agent_token: str | None = None, owner_token: str | None = None,
               discovered_at: str | None = None) -> dict[str, Any]:
        actor = self._actor(owner_token=owner_token, agent_token=agent_token)
        if not isinstance(opportunity_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{2,127}", opportunity_id):
            raise OpportunityValidationError("Invalid opportunity identifier")
        if not isinstance(category, str) or category not in self.CATEGORIES:
            raise OpportunityValidationError("Unsupported opportunity category")
        for field, value in (("title", title), ("jurisdiction", jurisdiction), ("source_ref", source_ref)):
            if not isinstance(value, str) or not value.strip() or len(value) > 1000:
                raise OpportunityValidationError(f"{field} must be a non-empty bounded string")
        if not isinstance(source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", source_sha256):
            raise OpportunityValidationError("Source requires a lowercase SHA-256 digest")
        if not isinstance(evidence_refs, list) or not 1 <= len(evidence_refs) <= 20:
            raise OpportunityValidationError("One to twenty evidence references are required")
        if any(not isinstance(x, str) or not x.strip() or len(x) > 512 for x in evidence_refs):
            raise OpportunityValidationError("Evidence references must be bounded non-empty strings")
        if source_ref not in evidence_refs:
            raise OpportunityValidationError("Primary source reference must be included in evidence references")
        discovered = self._timestamp(discovered_at or utc_now(), "discovered_at")
        expires = self._timestamp(expires_at, "expires_at")
        if expires <= discovered:
            raise OpportunityValidationError("Opportunity expiry must follow discovery time")
        now = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_actor = self._actor(owner_token=owner_token, agent_token=agent_token,
                                            _connection=db)
            if transaction_actor != actor:
                raise OpportunityDenied("Actor session changed or was revoked before opportunity commit")
            actor = transaction_actor
            db.execute("""INSERT INTO opportunity_records
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (opportunity_id, category, title.strip(), jurisdiction.strip(), source_ref.strip(),
                 source_sha256, canonical_json(list(dict.fromkeys(evidence_refs))),
                 discovered.isoformat(), expires.isoformat(), actor, now))
            initial = "EXPIRED" if expires <= datetime.now(timezone.utc) else "DISCOVERED"
            db.execute("""INSERT INTO opportunity_review_events
                (opportunity_id,state,actor_id,decision_ref,matrix_json,created_at)
                VALUES(?,?,?,?,?,?)""",
                (opportunity_id, initial, actor, "discovery-recorded", "{}", now))
            self.ledger.append_in_transaction(db, actor_id=actor, actor_version="authenticated-session",
                domain="opportunity-intelligence", event_type="opportunity.discovered",
                aggregate_id=opportunity_id, correlation_id=opportunity_id,
                payload={"category": category, "source_sha256": source_sha256,
                         "expires_at": expires.isoformat(), "state": initial})
        return self.get(opportunity_id=opportunity_id, owner_token=owner_token, agent_token=agent_token)

    def assess_eligibility(self, *, owner_token: str, opportunity_id: str,
                           matrix: dict[str, Any], decision_ref: str) -> dict[str, Any]:
        owner = self._owner(owner_token)
        if not isinstance(decision_ref, str) or not decision_ref.strip() or len(decision_ref) > 512:
            raise OpportunityValidationError("Owner eligibility decision evidence is required")
        if not isinstance(matrix, dict) or set(matrix) - (set(self.MATRIX) | {
            "program_authorization_ref", "scope_evidence_ref", "target_allowlist"
        }):
            raise OpportunityValidationError("Eligibility matrix contains unsupported fields")
        normalized = {}
        for field, allowed in self.MATRIX.items():
            value = matrix.get(field, "UNKNOWN")
            if not isinstance(value, str) or value not in allowed:
                raise OpportunityValidationError(f"Invalid eligibility value for {field}")
            normalized[field] = value
        if any(normalized[k] != v for k, v in self.ELIGIBLE_VALUES.items()):
            state = "BLOCKED"
        else:
            state = "ELIGIBLE"
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner = self._owner(owner_token, _connection=db)
            if transaction_owner.nonce != owner.nonce:
                raise OpportunityDenied("Owner session changed or was revoked before eligibility decision commit")
            owner = transaction_owner
            row = db.execute("SELECT category,expires_at FROM opportunity_records WHERE opportunity_id=?",
                             (opportunity_id,)).fetchone()
            if row is None:
                raise KeyError(opportunity_id)
            expiry = self._timestamp(row[1], "expires_at")
            bounty_invalid = False
            bounty_fields = {"program_authorization_ref", "scope_evidence_ref", "target_allowlist"}
            if row[0] == "BOUNTY":
                auth_ref = matrix.get("program_authorization_ref")
                scope_ref = matrix.get("scope_evidence_ref")
                targets = matrix.get("target_allowlist")
                bounty_invalid = (
                    not isinstance(auth_ref, str) or not auth_ref.strip() or len(auth_ref) > 512
                    or not isinstance(scope_ref, str) or not scope_ref.strip() or len(scope_ref) > 512
                    or not isinstance(targets, list) or not 1 <= len(targets) <= 100
                )
                if isinstance(targets, list):
                    bounty_invalid = bounty_invalid or any(
                        not isinstance(x, str) or not x.strip() or len(x) > 512 for x in targets
                    )
                    if not bounty_invalid:
                        bounty_invalid = len(set(targets)) != len(targets)
                normalized.update({
                    "program_authorization_ref": auth_ref if isinstance(auth_ref, str) else None,
                    "scope_evidence_ref": scope_ref if isinstance(scope_ref, str) else None,
                    "target_allowlist": targets if isinstance(targets, list) else [],
                    "active_testing_enabled": False,
                })
            elif bounty_fields & set(matrix):
                raise OpportunityValidationError("Bounty authorization fields are valid only for BOUNTY opportunities")
            if expiry <= datetime.now(timezone.utc):
                state = "EXPIRED"
            elif bounty_invalid:
                state = "BLOCKED"
            now = utc_now()
            db.execute("""INSERT INTO opportunity_review_events
                (opportunity_id,state,actor_id,decision_ref,matrix_json,created_at)
                VALUES(?,?,?,?,?,?)""",
                (opportunity_id, state, owner.owner_id, decision_ref.strip(), canonical_json(normalized), now))
            self.ledger.append_in_transaction(db, actor_id=owner.owner_id, actor_version="owner-session",
                domain="opportunity-intelligence", event_type="opportunity.eligibility.reviewed",
                aggregate_id=opportunity_id, correlation_id=opportunity_id,
                payload={"state": state, "decision_ref": decision_ref.strip(),
                         "matrix_digest": hashlib.sha256(canonical_json(normalized).encode()).hexdigest(),
                         "active_testing_enabled": False})
        return self.get(opportunity_id=opportunity_id, owner_token=owner_token)

    def get(self, *, opportunity_id: str,
            agent_token: str | None = None, owner_token: str | None = None) -> dict[str, Any]:
        actor = self._actor(owner_token=owner_token, agent_token=agent_token)
        with self._connect() as db:
            row = db.execute("""SELECT opportunity_id,category,title,jurisdiction,source_ref,
                source_sha256,evidence_refs_json,discovered_at,expires_at,created_by
                FROM opportunity_records WHERE opportunity_id=?""", (opportunity_id,)).fetchone()
            if row is None:
                raise KeyError(opportunity_id)
            if actor != self.owner_id and row[9] != actor:
                raise OpportunityDenied("Agents may inspect only their own discovery records")
            latest = db.execute("""SELECT state,actor_id,decision_ref,matrix_json,created_at
                FROM opportunity_review_events WHERE opportunity_id=?
                ORDER BY event_id DESC LIMIT 1""", (opportunity_id,)).fetchone()
        keys = ("opportunity_id","category","title","jurisdiction","source_ref","source_sha256",
                "evidence_refs_json","discovered_at","expires_at","created_by")
        return dict(zip(keys, row)) | {
            "evidence_refs": json.loads(row[6]),
            "state": latest[0],
            "reviewed_by": latest[1],
            "decision_ref": latest[2],
            "eligibility": json.loads(latest[3]),
            "updated_at": latest[4],
            "external_actions_enabled": False,
        }

    def list(self, *, owner_token: str | None = None,
             agent_token: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        actor = self._actor(owner_token=owner_token, agent_token=agent_token)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be 1..500")
        with self._connect() as db:
            if actor == self.owner_id:
                rows = db.execute("SELECT opportunity_id FROM opportunity_records ORDER BY created_at DESC LIMIT ?",
                                  (limit,)).fetchall()
            else:
                rows = db.execute("SELECT opportunity_id FROM opportunity_records WHERE created_by=? ORDER BY created_at DESC LIMIT ?",
                                  (actor, limit)).fetchall()
        return [self.get(opportunity_id=row[0], owner_token=owner_token, agent_token=agent_token)
                for row in rows]
