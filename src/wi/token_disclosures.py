"""Evidence-bound disclosure drafts and human review; publication is impossible here."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class TokenDisclosureError(ValueError):
    pass


RISK_PATTERNS = {
    "RETURN_PROMISE": re.compile(r"\b(guaranteed?\s+(?:profit|return)|risk[- ]free|稳赚|rentabilidad garantizada)\b", re.I),
    "PRICE_PREDICTION": re.compile(r"\b(will\s+(?:moon|double|10x|increase)|price\s+target|guaranteed\s+price)\b", re.I),
    "URGENCY_PRESSURE": re.compile(r"\b(last chance|buy now|limited time|don't miss out|act now)\b", re.I),
    "SOLICITATION": re.compile(r"\b(buy now|invest now|send funds|subscribe now|purchase tokens|presale|public sale)\b", re.I),
    "UNVERIFIED_ENDORSEMENT": re.compile(r"\b(approved by regulators|regulator[- ]approved|audited and safe|fully compliant)\b", re.I),
}


def _text(value: Any, field: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise TokenDisclosureError(f"{field} is required and bounded")
    return value.strip()


def _digest(value: Any, field: str) -> str:
    value = _text(value, field, 64)
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        raise TokenDisclosureError(f"{field} must be lowercase SHA-256")
    return value


def _list(value: Any, field: str, maximum: int = 20) -> list[str]:
    if not isinstance(value, list) or not 1 <= len(value) <= maximum:
        raise TokenDisclosureError(f"{field} must contain 1..{maximum} entries")
    items = [_text(x, field, 500) for x in value]
    if len({x.casefold() for x in items}) != len(items):
        raise TokenDisclosureError(f"{field} contains duplicates")
    return items


class TokenDisclosureRegistry:
    """FGT-only append-only drafts. Approval is internal-reference only, never publication."""
    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, *, owner_sessions: Any, owner_id: str = "FGT"):
        if owner_sessions is None:
            raise ValueError("FGT Owner session authority is required")
        self.database = str(Path(database).resolve())
        authority_database = getattr(owner_sessions, "database", None)
        if authority_database is not None and Path(authority_database).resolve() != Path(self.database).resolve():
            raise ValueError("Disclosure registry and OwnerSessionAuthority must share one canonical database")
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS token_disclosure_drafts(
                disclosure_id TEXT PRIMARY KEY,
                proposal_id TEXT NOT NULL REFERENCES token_readiness_proposals(proposal_id),
                revision INTEGER NOT NULL,
                version INTEGER NOT NULL,
                title TEXT NOT NULL,
                audience TEXT NOT NULL,
                channel_hypothesis TEXT NOT NULL,
                body TEXT NOT NULL,
                source_digests_json TEXT NOT NULL,
                conflict_statement TEXT NOT NULL,
                claims_json TEXT NOT NULL,
                risk_flags_json TEXT NOT NULL,
                content_sha256 TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('PENDING_HUMAN_REVIEW','APPROVED_INTERNAL_REFERENCE_ONLY','REJECTED')),
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(proposal_id,revision) REFERENCES token_readiness_revisions(proposal_id,revision),
                UNIQUE(proposal_id,version));
            CREATE TABLE IF NOT EXISTS token_disclosure_reviews(
                review_id TEXT PRIMARY KEY,
                disclosure_id TEXT NOT NULL REFERENCES token_disclosure_drafts(disclosure_id),
                decision TEXT NOT NULL CHECK(decision IN ('APPROVE_INTERNAL_REFERENCE_ONLY','REJECT')),
                rationale TEXT NOT NULL,
                reviewer_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(disclosure_id));
            CREATE TRIGGER IF NOT EXISTS token_disclosure_drafts_no_update
            BEFORE UPDATE ON token_disclosure_drafts BEGIN SELECT RAISE(ABORT,'disclosure drafts are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS token_disclosure_drafts_no_delete
            BEFORE DELETE ON token_disclosure_drafts BEGIN SELECT RAISE(ABORT,'disclosure drafts are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS token_disclosure_reviews_no_update
            BEFORE UPDATE ON token_disclosure_reviews BEGIN SELECT RAISE(ABORT,'disclosure reviews are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS token_disclosure_reviews_no_delete
            BEFORE DELETE ON token_disclosure_reviews BEGIN SELECT RAISE(ABORT,'disclosure reviews are immutable'); END;
            """)

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> str:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("An active caller-owned Owner transaction is required")
        database_row = _connection.execute("PRAGMA database_list").fetchone()
        if database_row is None or Path(database_row[2]).resolve() != Path(self.database).resolve():
            raise PermissionError("Owner verification must use the canonical disclosure database")
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise PermissionError("Valid FGT Owner session required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Constitutional FGT Owner authorization required")
        return identity.owner_id

    def create_draft(self, *, owner_session: str, proposal_id: str, revision: int,
                     title: str, audience: str, channel_hypothesis: str, body: str,
                     source_digests: list[str], conflict_statement: str,
                     claims: list[str]) -> dict[str, Any]:
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
            raise TokenDisclosureError("revision must be a positive integer")
        title = _text(title, "title", 160)
        audience = _text(audience, "audience", 120)
        channel = _text(channel_hypothesis, "channel_hypothesis", 160)
        body = _text(body, "body", 12000)
        conflict = _text(conflict_statement, "conflict_statement", 1200)
        claims = _list(claims, "claims")
        if not isinstance(source_digests, list) or not 1 <= len(source_digests) <= 20:
            raise TokenDisclosureError("source_digests must contain 1..20 SHA-256 references")
        digests = [_digest(x, "source_digest") for x in source_digests]
        flags = sorted({name for name, pattern in RISK_PATTERNS.items()
                        if pattern.search(body) or any(pattern.search(x) for x in claims)})
        content = {"proposal_id": proposal_id, "revision": revision, "title": title,
                   "audience": audience, "channel_hypothesis": channel, "body": body,
                   "source_digests": digests, "conflict_statement": conflict, "claims": claims}
        canonical = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(canonical.encode()).hexdigest()
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        disclosure_id = "td-" + uuid.uuid4().hex
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_session, _connection=db)
            exists = db.execute("SELECT 1 FROM token_readiness_revisions WHERE proposal_id=? AND revision=?",
                                (proposal_id, revision)).fetchone()
            if not exists:
                raise TokenDisclosureError("Disclosure must reference an existing proposal revision")
            version = db.execute("SELECT COALESCE(MAX(version),0)+1 FROM token_disclosure_drafts WHERE proposal_id=?",
                                 (proposal_id,)).fetchone()[0]
            db.execute("INSERT INTO token_disclosure_drafts VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (disclosure_id, proposal_id, revision, version, title, audience, channel, body,
                 json.dumps(digests), conflict, json.dumps(claims), json.dumps(flags), digest,
                 "PENDING_HUMAN_REVIEW", actor, now))
        return {"disclosure_id": disclosure_id, "version": version, "content_sha256": digest,
                "risk_flags": flags, "status": "PENDING_HUMAN_REVIEW",
                "publication": "DISABLED", "investor_solicitation": "DISABLED",
                "launch_eligibility": "BLOCKED"}

    def review(self, *, owner_session: str, disclosure_id: str, decision: str,
               rationale: str) -> dict[str, Any]:
        if decision not in {"APPROVE_INTERNAL_REFERENCE_ONLY", "REJECT"}:
            raise TokenDisclosureError("Only internal-reference approval or rejection is allowed")
        rationale = _text(rationale, "rationale", 1600)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        review_id = "tdr-" + uuid.uuid4().hex
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_session, _connection=db)
            row = db.execute("SELECT status,risk_flags_json FROM token_disclosure_drafts WHERE disclosure_id=?",
                             (disclosure_id,)).fetchone()
            if row is None:
                raise TokenDisclosureError("Unknown disclosure draft")
            prior_review = db.execute(
                "SELECT 1 FROM token_disclosure_reviews WHERE disclosure_id=? LIMIT 1",
                (disclosure_id,),
            ).fetchone()
            if prior_review is not None or row[0] != "PENDING_HUMAN_REVIEW":
                raise TokenDisclosureError("Disclosure has already received a review decision")
            if decision == "APPROVE_INTERNAL_REFERENCE_ONLY" and json.loads(row[1]):
                raise TokenDisclosureError("Risk flags must be remediated in a new immutable draft before approval")
            db.execute("INSERT INTO token_disclosure_reviews VALUES(?,?,?,?,?,?)",
                       (review_id, disclosure_id, decision, rationale, actor, now))
            # Status is immutable on the draft; current review projection is derived from review table.
        return {"review_id": review_id, "disclosure_id": disclosure_id,
                "decision": decision, "reviewer_id": actor,
                "publication": "DISABLED", "investor_solicitation": "DISABLED",
                "approval_scope": "INTERNAL_REFERENCE_ONLY" if decision.startswith("APPROVE") else "NONE",
                "launch_eligibility": "BLOCKED"}

    def list_drafts(self, *, owner_session: str, limit: int = 100) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise TokenDisclosureError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT d.*, r.decision, r.rationale, r.reviewer_id
                FROM token_disclosure_drafts d
                LEFT JOIN token_disclosure_reviews r ON r.disclosure_id=d.disclosure_id
                ORDER BY d.created_at DESC LIMIT ?""", (limit,)).fetchall()
            return [{"disclosure_id": x["disclosure_id"], "proposal_id": x["proposal_id"],
                     "revision": x["revision"], "version": x["version"], "title": x["title"],
                     "audience": x["audience"], "channel_hypothesis": x["channel_hypothesis"],
                     "content_sha256": x["content_sha256"], "risk_flags": json.loads(x["risk_flags_json"]),
                     "status": "PENDING_HUMAN_REVIEW" if x["decision"] is None else
                        ("APPROVED_INTERNAL_REFERENCE_ONLY" if x["decision"].startswith("APPROVE") else "REJECTED"),
                     "review_decision": x["decision"], "reviewer_id": x["reviewer_id"],
                     "publication": "DISABLED", "investor_solicitation": "DISABLED",
                     "launch_eligibility": "BLOCKED"} for x in rows]
