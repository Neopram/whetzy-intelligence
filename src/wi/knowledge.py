"""Versioned, provenance-first institutional knowledge registry.

External content is untrusted and quarantined by default. This module stores evidence
and review decisions; it does not train model weights or execute retrieved instructions.
The HTTP/API boundary must authenticate actor identities before invoking write methods.

Security contract:
- owner_token paths verify the live Owner session inside the same SQLite transaction as governance writes.
- Legacy actor_id / reviewer_id paths are compatibility/internal interfaces. Comparing an actor string with owner_id is not proof of authentication.
- Connector/research attribution fields identify the claimed source actor; they do not authenticate a connector, researcher, department or runtime principal.
- Do not expose raw write/read methods as HTTP, agent or worker capabilities. A future adapter must authenticate a bounded principal and bind that identity to the operation transaction before calling these primitives.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .ledger import EventLedger, canonical_json, utc_now

SOURCE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
CLAIM_STATUSES = {
    "UNVERIFIED", "SUPPORTED", "CONTESTED", "CONTRADICTED",
    "INSUFFICIENT_EVIDENCE", "SUPERSEDED",
}
CLAIM_TYPES = {"FACTUAL", "CAUSAL", "FORECAST", "INTERPRETIVE", "NORMATIVE"}
EVIDENCE_RELATIONS = {"SUPPORTS", "CONTRADICTS", "CONTEXT"}
LICENSE_STATUSES = {"verified", "public_domain", "open_license", "permission_required", "unknown"}
PERSPECTIVE_LABELS = {"self_described", "independently_documented", "not_assessed", "disputed"}


def _text(value: Any, field: str, limit: int = 4000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} must be a non-empty string of at most {limit} characters")
    return value.strip()


def _safe_url(value: str) -> tuple[str, str]:
    value = _text(value, "url", 4096)
    parsed = urlsplit(value)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        raise PermissionError("Only public HTTPS URLs without embedded credentials are accepted")
    if parsed.port not in (None, 443):
        raise PermissionError("Only the standard HTTPS port is accepted")
    if parsed.fragment:
        value = value.split("#", 1)[0]
    return value, host


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class Source:
    source_id: str
    url: str
    host: str
    publisher: str
    license_status: str
    purpose: str
    department: str
    enabled: bool
    approved_by: str | None


class KnowledgeStore:
    """SQLite knowledge/evidence store with append-only decision events."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str | None = None,
                 max_document_bytes: int = 2_000_000, owner_sessions: Any = None):
        if max_document_bytes < 1024:
            raise ValueError("max_document_bytes must be at least 1024")
        self.database = str(Path(database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("KnowledgeStore and EventLedger must share one database")
        self.ledger = ledger
        self.owner_id = owner_id
        self.owner_sessions = owner_sessions
        if owner_sessions is not None and hasattr(owner_sessions, "database") and Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("KnowledgeStore and OwnerSessionAuthority must share one database")
        self.max_document_bytes = max_document_bytes
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        return db

    def _require_owner(self, actor_id: str) -> None:
        """Legacy identity-string guard; this is NOT session authentication.

        Externally reachable governance adapters must use owner_token so the live
        Owner session is checked inside the operation's SQLite transaction.
        """
        if not self.owner_id or actor_id != self.owner_id:
            raise PermissionError("Only the configured owner can perform this knowledge-governance action")

    def _initialize(self):
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS knowledge_sources(
                source_id TEXT PRIMARY KEY, url TEXT NOT NULL, host TEXT NOT NULL,
                publisher TEXT NOT NULL, license_status TEXT NOT NULL, purpose TEXT NOT NULL,
                department TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 0,
                approved_by TEXT, rights_evidence_ref TEXT, created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS knowledge_documents(
                document_id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES knowledge_sources(source_id),
                requested_url TEXT NOT NULL, canonical_url TEXT NOT NULL, title TEXT NOT NULL,
                publisher TEXT NOT NULL, published_at TEXT, retrieved_at TEXT NOT NULL,
                content_type TEXT NOT NULL, byte_count INTEGER NOT NULL, sha256 TEXT NOT NULL,
                extracted_text TEXT NOT NULL, metadata_json TEXT NOT NULL,
                rights_status TEXT NOT NULL, content_blob BLOB NOT NULL, review_status TEXT NOT NULL DEFAULT 'QUARANTINED',
                reviewed_by TEXT, review_reason TEXT, created_at TEXT NOT NULL,
                UNIQUE(source_id, sha256)
            );
            CREATE INDEX IF NOT EXISTS idx_knowledge_docs_status ON knowledge_documents(review_status, retrieved_at);
            CREATE INDEX IF NOT EXISTS idx_knowledge_docs_hash ON knowledge_documents(sha256);
            CREATE TABLE IF NOT EXISTS knowledge_claims(
                claim_id TEXT PRIMARY KEY, normalized_claim TEXT NOT NULL, claim_type TEXT NOT NULL,
                scope TEXT NOT NULL, time_window TEXT NOT NULL, status TEXT NOT NULL,
                confidence_rationale TEXT NOT NULL, counter_hypotheses_json TEXT NOT NULL,
                created_by TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                assessed_by TEXT, assessment_reason TEXT, next_review_at TEXT
            );
            CREATE TABLE IF NOT EXISTS claim_evidence(
                claim_id TEXT NOT NULL REFERENCES knowledge_claims(claim_id),
                document_id TEXT NOT NULL REFERENCES knowledge_documents(document_id),
                relation TEXT NOT NULL, excerpt TEXT NOT NULL, locator TEXT NOT NULL,
                attached_by TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY(claim_id, document_id, relation, locator)
            );
            CREATE TABLE IF NOT EXISTS source_perspectives(
                publisher_key TEXT PRIMARY KEY, publisher TEXT NOT NULL, label TEXT NOT NULL,
                description TEXT NOT NULL, evidence_refs_json TEXT NOT NULL,
                scope TEXT NOT NULL DEFAULT 'publisher_or_outlet_only',
                reviewed_by TEXT NOT NULL, reviewed_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS knowledge_reviews(
                review_id TEXT PRIMARY KEY, target_type TEXT NOT NULL, target_id TEXT NOT NULL,
                decision TEXT NOT NULL, reviewer_id TEXT NOT NULL, reason TEXT NOT NULL,
                evidence_refs_json TEXT NOT NULL, created_at TEXT NOT NULL
            );
            """)
            columns = {row[1] for row in db.execute("PRAGMA table_info(knowledge_documents)").fetchall()}
            if "content_blob" not in columns:
                db.execute("ALTER TABLE knowledge_documents ADD COLUMN content_blob BLOB NOT NULL DEFAULT X''")

    def register_source(self, *, source_id: str, url: str, publisher: str,
                        license_status: str, purpose: str, department: str,
                        actor_id: str | None = None, owner_token: str | None = None) -> Source:
        if owner_token is None:
            self._require_owner(actor_id)
        source_id = _text(source_id, "source_id", 63)
        if not SOURCE_ID.fullmatch(source_id):
            raise ValueError("source_id must be lowercase alphanumeric with hyphens")
        url, host = _safe_url(url)
        publisher = _text(publisher, "publisher", 300)
        purpose = _text(purpose, "purpose", 1000)
        department = _text(department, "department", 80)
        if license_status not in LICENSE_STATUSES:
            raise ValueError("Unsupported license_status")
        now = _now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if owner_token is not None:
                actor_id = self._authorize_owner_read(db, owner_token)
            db.execute("""INSERT INTO knowledge_sources
                (source_id,url,host,publisher,license_status,purpose,department,enabled,
                 approved_by,created_at,updated_at)
                VALUES(?,?,?,?,?,?,?,0,?,?,?)""",
                (source_id,url,host,publisher,license_status,purpose,department,actor_id,now,now))
            self.ledger.append_in_transaction(db,actor_id=actor_id, actor_version="owner", domain="knowledge",
                event_type="knowledge.source.registered", aggregate_id=source_id,
                correlation_id=source_id, payload={"host":host,"publisher":publisher,
                    "license_status":license_status,"enabled":False})
        return self.get_source(source_id)

    def enable_source(self, *, source_id: str, rights_evidence_ref: str, actor_id: str | None = None, owner_token: str | None = None) -> Source:
        if owner_token is None:
            self._require_owner(actor_id)
        rights_evidence_ref = _text(rights_evidence_ref, "rights_evidence_ref", 300)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if owner_token is not None:
                actor_id = self._authorize_owner_read(db, owner_token)
            row = db.execute("SELECT * FROM knowledge_sources WHERE source_id=?", (source_id,)).fetchone()
            if not row:
                raise KeyError(source_id)
            if row["license_status"] in {"unknown", "permission_required"}:
                raise PermissionError("Unknown or permission-required rights cannot be enabled")
            db.execute("UPDATE knowledge_sources SET enabled=1, approved_by=?, rights_evidence_ref=?, updated_at=? WHERE source_id=?",
                       (actor_id,rights_evidence_ref,_now(),source_id))
            self.ledger.append_in_transaction(db,actor_id=actor_id, actor_version="owner", domain="knowledge",
                event_type="knowledge.source.enabled", aggregate_id=source_id,
                correlation_id=source_id, payload={"rights_evidence_ref":rights_evidence_ref})
        return self.get_source(source_id)

    def disable_source(self, *, source_id: str, actor_id: str | None = None, reason: str = "", owner_token: str | None = None) -> Source:
        if owner_token is None:
            self._require_owner(actor_id)
        reason = _text(reason, "reason", 1000)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if owner_token is not None:
                actor_id = self._authorize_owner_read(db, owner_token)
            cur = db.execute("UPDATE knowledge_sources SET enabled=0, updated_at=? WHERE source_id=?",
                             (_now(),source_id))
            if cur.rowcount != 1:
                raise KeyError(source_id)
            self.ledger.append_in_transaction(db,actor_id=actor_id, actor_version="owner", domain="knowledge",
                event_type="knowledge.source.disabled", aggregate_id=source_id,
                correlation_id=source_id, payload={"reason":reason})
        return self.get_source(source_id)

    def get_source(self, source_id: str) -> Source:
        with self._connect() as db:
            row = db.execute("SELECT * FROM knowledge_sources WHERE source_id=?", (source_id,)).fetchone()
        if not row:
            raise KeyError(source_id)
        return Source(row["source_id"],row["url"],row["host"],row["publisher"],
                      row["license_status"],row["purpose"],row["department"],
                      bool(row["enabled"]),row["approved_by"])

    def list_sources(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("""SELECT source_id,url,publisher,license_status,department,enabled,
                approved_by,updated_at FROM knowledge_sources ORDER BY source_id""").fetchall()
        return [dict(row) for row in rows]

    def ingest_document(self, *, source_id: str, requested_url: str, canonical_url: str,
                        title: str, publisher: str, content: str | bytes, content_type: str,
                        actor_id: str, published_at: str | None = None,
                        metadata: dict[str, Any] | None = None,
                        expected_sha256: str | None = None) -> dict[str, Any]:
        """Persist connector-fetched content as QUARANTINED; never auto-publish.

        actor_id is connector attribution only. This primitive does not authenticate
        the connector; keep it behind a trusted ingestion adapter until a bounded,
        transaction-bound connector principal is available.
        """
        requested_url, requested_host = _safe_url(requested_url)
        canonical_url, canonical_host = _safe_url(canonical_url)
        raw = content.encode("utf-8") if isinstance(content,str) else content
        if not isinstance(raw,bytes) or not raw or len(raw)>self.max_document_bytes:
            raise ValueError("Document content is empty, invalid or exceeds configured size")
        digest = hashlib.sha256(raw).hexdigest()
        if expected_sha256 and digest.lower() != expected_sha256.lower():
            raise ValueError("Content SHA-256 does not match the supplied digest")
        if content_type.split(";",1)[0].strip().lower() not in {
            "text/html","text/plain","application/pdf","application/json"
        }:
            raise ValueError("Unsupported content type")
        extracted = raw.decode("utf-8",errors="replace") if isinstance(content,str) or content_type.startswith("text/") or content_type=="application/json" else ""
        if not extracted and content_type=="application/pdf":
            extracted = "[PDF binary stored; parse through the approved offline PDF parser]"
        title = _text(title,"title",500)
        publisher = _text(publisher,"publisher",300)
        if metadata is not None and not isinstance(metadata,dict):
            raise ValueError("metadata must be an object")
        metadata_json = canonical_json(metadata or {})
        document_id = "doc-" + hashlib.sha256((source_id + ":" + digest).encode("utf-8")).hexdigest()[:24]
        retrieved_at = _now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # Re-read source status after acquiring the write lock; a stale pre-read
            # must not authorize ingestion after Owner disablement or rights changes.
            source = db.execute("""SELECT host,enabled,license_status
                FROM knowledge_sources WHERE source_id=?""", (source_id,)).fetchone()
            if source is None:
                raise KeyError(source_id)
            if not source["enabled"]:
                raise PermissionError("Source is disabled or has not passed owner rights approval")
            if requested_host != source["host"] or canonical_host != source["host"]:
                raise PermissionError("Document URL host must exactly match its registered source host")
            rights_status = source["license_status"]
            if rights_status in {"unknown", "permission_required"}:
                raise PermissionError("Current source rights do not permit document ingestion")
            db.execute("""INSERT OR IGNORE INTO knowledge_documents
                (document_id,source_id,requested_url,canonical_url,title,publisher,published_at,
                 retrieved_at,content_type,byte_count,sha256,extracted_text,metadata_json,
                 rights_status,content_blob,review_status,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'QUARANTINED',?)""",
                (document_id,source_id,requested_url,canonical_url,title,publisher,published_at,
                 retrieved_at,content_type,len(raw),digest,extracted,metadata_json,rights_status,raw,retrieved_at))
            row = db.execute("SELECT * FROM knowledge_documents WHERE source_id=? AND sha256=?",
                             (source_id,digest)).fetchone()
            self.ledger.append_in_transaction(db,actor_id=actor_id, actor_version="connector", domain="knowledge",
                event_type="knowledge.document.quarantined", aggregate_id=document_id,
                correlation_id=source_id, payload={"source_id":source_id,"sha256":digest,
                    "byte_count":len(raw),"content_type":content_type,"review_status":"QUARANTINED"})
        return self._document_summary(row)

    @staticmethod
    def _document_summary(row: sqlite3.Row) -> dict[str, Any]:
        return {key:row[key] for key in (
            "document_id","source_id","canonical_url","title","publisher","published_at",
            "retrieved_at","content_type","byte_count","sha256","rights_status","review_status",
            "reviewed_by","review_reason"
        )}

    @staticmethod
    def _require_current_reviewed_document(row: sqlite3.Row) -> None:
        """Fail closed unless review and live source/document rights still permit use."""
        if row["review_status"] != "REVIEWED":
            raise PermissionError("Document must be reviewed before evidence or retrieval use")
        if not row["source_enabled"]:
            raise PermissionError("Source is disabled; reviewed evidence use is suspended")
        if row["current_license_status"] in {"unknown", "permission_required"}:
            raise PermissionError("Current source rights do not permit evidence or document retrieval")
        if row["rights_status"] in {"unknown", "permission_required"}:
            raise PermissionError("Document rights are not cleared for evidence or retrieval use")

    def _get_current_reviewed_document_row(
        self, db: sqlite3.Connection, document_id: str
    ) -> sqlite3.Row:
        """Resolve one document and validate its current review/source-rights state."""
        row = db.execute("""SELECT d.*, s.enabled AS source_enabled,
                s.license_status AS current_license_status
            FROM knowledge_documents d
            JOIN knowledge_sources s ON s.source_id=d.source_id
            WHERE d.document_id=?""", (document_id,)).fetchone()
        if not row:
            raise KeyError(document_id)
        self._require_current_reviewed_document(row)
        return row

    def _get_reviewed_document_bytes_in_transaction(
        self, db: sqlite3.Connection, document_id: str
    ) -> tuple[dict[str, Any], bytes]:
        """Resolve reviewed bytes only after rechecking current source/document rights."""
        row = self._get_current_reviewed_document_row(db, document_id)
        return self._document_summary(row), bytes(row["content_blob"])

    def get_reviewed_document_bytes(self, document_id: str) -> tuple[dict[str, Any], bytes]:
        """Return rights-cleared reviewed bytes for trusted internal composition only.

        This raw primitive does not authenticate the caller or enforce department,
        compartment, claim, or purpose scope. Never expose it directly.
        """
        with self._connect() as db:
            db.execute("BEGIN")
            return self._get_reviewed_document_bytes_in_transaction(db, document_id)

    def get_reviewed_document_bytes_authenticated(
        self, *, document_id: str, owner_token: str
    ) -> tuple[dict[str, Any], bytes]:
        """Return reviewed bytes to the authenticated Owner on the same read snapshot.

        This Owner-only facade does not grant department/agent access. A future
        bounded reader must add a separate purpose/compartment entitlement contract.
        """
        if self.owner_sessions is None:
            raise PermissionError(
                "Persistent OwnerSessionAuthority is required for reviewed document-byte access"
            )
        with self._connect() as db:
            db.execute("BEGIN")
            self._authorize_owner_read(db, owner_token)
            return self._get_reviewed_document_bytes_in_transaction(db, document_id)

    def list_documents(self, *, review_status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connect() as db:
            if review_status:
                rows = db.execute("SELECT * FROM knowledge_documents WHERE review_status=? ORDER BY retrieved_at DESC LIMIT ?",
                                  (review_status,limit)).fetchall()
            else:
                rows = db.execute("SELECT * FROM knowledge_documents ORDER BY retrieved_at DESC LIMIT ?",
                                  (limit,)).fetchall()
        return [self._document_summary(row) for row in rows]

    def review_document(self, *, document_id: str, decision: str, reason: str,
                        evidence_refs: list[str], reviewer_id: str | None = None, actor_id: str | None = None,
                        owner_token: str | None = None) -> dict[str, Any]:
        if owner_token is None:
            self._require_owner(actor_id)
            if reviewer_id != actor_id:
                raise PermissionError("Authenticated actor must be the document reviewer")
        if decision not in {"ACCEPT","REJECT"}:
            raise ValueError("decision must be ACCEPT or REJECT")
        reason = _text(reason,"reason",2000)
        if not evidence_refs or any(not isinstance(x,str) or not x.strip() for x in evidence_refs):
            raise ValueError("At least one review evidence reference is required")
        if owner_token is None and (not isinstance(reviewer_id, str) or not reviewer_id.strip() or reviewer_id == "unknown"):
            raise ValueError("A named reviewer is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if owner_token is not None:
                actor_id = self._authorize_owner_read(db, owner_token)
                reviewer_id = actor_id
            row = db.execute("""SELECT d.*, s.enabled AS source_enabled,
                    s.license_status AS current_license_status
                FROM knowledge_documents d
                JOIN knowledge_sources s ON s.source_id=d.source_id
                WHERE d.document_id=?""", (document_id,)).fetchone()
            if not row:
                raise KeyError(document_id)
            if decision == "ACCEPT":
                if not row["source_enabled"]:
                    raise PermissionError("Source is disabled; document cannot be accepted")
                if row["current_license_status"] in {"unknown", "permission_required"}:
                    raise PermissionError("Current source rights are not cleared for institutional knowledge")
                if row["rights_status"] in {"unknown", "permission_required"}:
                    raise PermissionError("Document rights are not cleared for institutional knowledge")
            status = "REVIEWED" if decision == "ACCEPT" else "REJECTED"
            db.execute("UPDATE knowledge_documents SET review_status=?,reviewed_by=?,review_reason=? WHERE document_id=?",
                       (status,reviewer_id,reason,document_id))
            review_id = "review-" + hashlib.sha256((document_id+reviewer_id+reason).encode()).hexdigest()[:20]
            db.execute("INSERT OR REPLACE INTO knowledge_reviews VALUES(?,?,?,?,?,?,?,?)",
                       (review_id,"DOCUMENT",document_id,decision,reviewer_id,reason,
                        canonical_json(evidence_refs),_now()))
            updated = db.execute("SELECT * FROM knowledge_documents WHERE document_id=?", (document_id,)).fetchone()
            self.ledger.append_in_transaction(db,actor_id=actor_id, actor_version="owner", domain="knowledge",
                event_type="knowledge.document.reviewed", aggregate_id=document_id,
                correlation_id=document_id, payload={"decision":decision,"reviewer_id":reviewer_id,
                    "reason":reason,"evidence_refs":evidence_refs})
        return self._document_summary(updated)

    def create_claim(self, *, claim_id: str, normalized_claim: str, claim_type: str,
                     scope: str, time_window: str, created_by: str,
                     counter_hypotheses: list[str] | None = None) -> dict[str, Any]:
        """Create a research claim; created_by is attribution, not authentication.

        Keep this raw intake primitive behind a trusted adapter until WI has a
        transaction-bound bounded research principal contract.
        """
        if claim_type not in CLAIM_TYPES:
            raise ValueError("Unsupported claim_type")
        claim_id = _text(claim_id,"claim_id",120)
        normalized_claim = _text(normalized_claim,"normalized_claim",2000)
        scope = _text(scope,"scope",1000)
        time_window = _text(time_window,"time_window",300)
        created_by = _text(created_by,"created_by",120)
        hypotheses = counter_hypotheses or []
        if any(not isinstance(x,str) or not x.strip() for x in hypotheses):
            raise ValueError("counter_hypotheses must contain non-empty strings")
        now = _now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO knowledge_claims
                (claim_id,normalized_claim,claim_type,scope,time_window,status,
                 confidence_rationale,counter_hypotheses_json,created_by,created_at,updated_at)
                VALUES(?,?,?,?,?,'UNVERIFIED','Not yet assessed',?,?,?,?)""",
                (claim_id,normalized_claim,claim_type,scope,time_window,canonical_json(hypotheses),
                 created_by,now,now))
            self.ledger.append_in_transaction(db,actor_id=created_by,actor_version="research",domain="knowledge",
                event_type="knowledge.claim.created",aggregate_id=claim_id,correlation_id=claim_id,
                payload={"claim_type":claim_type,"scope":scope,"time_window":time_window})
        return self.get_claim(claim_id)

    def attach_evidence(self, *, claim_id: str, document_id: str, relation: str,
                        excerpt: str, locator: str, actor_id: str) -> None:
        """Attach evidence only while the document and its current source rights remain eligible.

        actor_id is caller attribution, not an authenticated research principal.
        """
        if relation not in EVIDENCE_RELATIONS:
            raise ValueError("Unsupported evidence relation")
        excerpt = _text(excerpt,"excerpt",2000)
        locator = _text(locator,"locator",300)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._get_current_reviewed_document_row(db, document_id)
            db.execute("INSERT INTO claim_evidence VALUES(?,?,?,?,?,?,?)",
                       (claim_id,document_id,relation,excerpt,locator,actor_id,_now()))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="research",domain="knowledge",
                event_type="knowledge.claim.evidence_attached",aggregate_id=claim_id,
                correlation_id=claim_id,payload={"document_id":document_id,"relation":relation,
                    "locator":locator})

    def assess_claim(self, *, claim_id: str, status: str, confidence_rationale: str,
                     assessment_reason: str, next_review_at: str | None,
                     reviewer_id: str | None = None, actor_id: str | None = None,
                     owner_token: str | None = None) -> dict[str, Any]:
        """Assess only with evidence whose review and current source rights remain eligible.

        A disabled source, newly restricted source license, stale review state or
        restricted document rights blocks assessment before any state or ledger write.
        """
        if owner_token is None:
            self._require_owner(actor_id)
            if reviewer_id != actor_id:
                raise PermissionError("Authenticated actor must be the claim assessor")
        if status not in CLAIM_STATUSES - {"UNVERIFIED"}:
            raise ValueError("Unsupported assessed claim status")
        rationale = _text(confidence_rationale,"confidence_rationale",2000)
        reason = _text(assessment_reason,"assessment_reason",2000)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if owner_token is not None:
                actor_id = self._authorize_owner_read(db, owner_token)
                reviewer_id = actor_id
            claim = db.execute("SELECT * FROM knowledge_claims WHERE claim_id=?", (claim_id,)).fetchone()
            if not claim:
                raise KeyError(claim_id)
            if reviewer_id == claim["created_by"]:
                raise PermissionError("Claim author cannot independently assess their own claim")
            evidence_rows = db.execute("""SELECT ce.relation, d.review_status, d.rights_status,
                    s.enabled AS source_enabled, s.license_status AS current_license_status
                FROM claim_evidence ce
                LEFT JOIN knowledge_documents d ON d.document_id=ce.document_id
                LEFT JOIN knowledge_sources s ON s.source_id=d.source_id
                WHERE ce.claim_id=?""", (claim_id,)).fetchall()
            for evidence_row in evidence_rows:
                self._require_current_reviewed_document(evidence_row)
            counts = {
                "supporting": sum(row["relation"] == "SUPPORTS" for row in evidence_rows),
                "contradicting": sum(row["relation"] == "CONTRADICTS" for row in evidence_rows),
                "total": len(evidence_rows),
            }
            if not counts["total"] and status != "INSUFFICIENT_EVIDENCE":
                raise ValueError("This assessment requires reviewed evidence; use INSUFFICIENT_EVIDENCE when evidence is absent")
            if status == "SUPPORTED" and not counts["supporting"]:
                raise ValueError("SUPPORTED requires at least one supporting evidence item")
            if status == "CONTRADICTED" and not counts["contradicting"]:
                raise ValueError("CONTRADICTED requires at least one contradicting evidence item")
            if status == "CONTESTED" and not (counts["supporting"] and counts["contradicting"]):
                raise ValueError("CONTESTED requires both supporting and contradicting evidence")
            now = _now()
            db.execute("""UPDATE knowledge_claims SET status=?,confidence_rationale=?,
                assessed_by=?,assessment_reason=?,next_review_at=?,updated_at=? WHERE claim_id=?""",
                (status,rationale,reviewer_id,reason,next_review_at,now,claim_id))
            db.execute("INSERT INTO knowledge_reviews VALUES(?,?,?,?,?,?,?,?)",
                ("review-"+hashlib.sha256((claim_id+reviewer_id+now).encode()).hexdigest()[:20],
                 "CLAIM",claim_id,status,reviewer_id,reason,"[]",now))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="owner",domain="knowledge",
                event_type="knowledge.claim.assessed",aggregate_id=claim_id,correlation_id=claim_id,
                payload={"status":status,"reviewer_id":reviewer_id,"reason":reason,
                    "supporting":counts["supporting"] or 0,"contradicting":counts["contradicting"] or 0})
        return self.get_claim(claim_id)

    def get_claim(self, claim_id: str) -> dict[str, Any]:
        with self._connect() as db:
            row = db.execute("SELECT * FROM knowledge_claims WHERE claim_id=?", (claim_id,)).fetchone()
            if not row:
                raise KeyError(claim_id)
            evidence = db.execute("""SELECT ce.document_id,ce.relation,ce.excerpt,ce.locator,
                kd.canonical_url,kd.title,kd.publisher,kd.sha256
                FROM claim_evidence ce JOIN knowledge_documents kd ON kd.document_id=ce.document_id
                WHERE ce.claim_id=? ORDER BY ce.created_at""",(claim_id,)).fetchall()
        result = dict(row)
        result["counter_hypotheses"] = json.loads(result.pop("counter_hypotheses_json"))
        result["evidence"] = [dict(item) for item in evidence]
        return result

    def record_source_perspective(self, *, publisher_key: str, publisher: str, label: str,
                                  description: str, evidence_refs: list[str],
                                  reviewer_id: str | None = None, actor_id: str | None = None,
                                  owner_token: str | None = None) -> dict[str, Any]:
        if owner_token is None:
            self._require_owner(actor_id)
            if reviewer_id != actor_id:
                raise PermissionError("Authenticated actor must review publisher perspective metadata")
        publisher_key = _text(publisher_key,"publisher_key",120)
        publisher = _text(publisher,"publisher",300)
        description = _text(description,"description",2000)
        if label not in PERSPECTIVE_LABELS:
            raise ValueError("Unsupported perspective label")
        if not evidence_refs:
            raise ValueError("Perspective metadata requires cited evidence")
        if owner_token is None and (not isinstance(reviewer_id, str) or not reviewer_id.strip()):
            raise ValueError("reviewer_id is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if owner_token is not None:
                actor_id = self._authorize_owner_read(db, owner_token)
                reviewer_id = actor_id
            for ref in evidence_refs:
                exists = db.execute("SELECT 1 FROM knowledge_documents WHERE document_id=? AND review_status='REVIEWED'",
                                    (ref,)).fetchone()
                if not exists:
                    raise PermissionError("Perspective evidence must reference reviewed documents")
            db.execute("""INSERT OR REPLACE INTO source_perspectives
                (publisher_key,publisher,label,description,evidence_refs_json,reviewed_by,reviewed_at)
                VALUES(?,?,?,?,?,?,?)""",
                (publisher_key,publisher,label,description,canonical_json(evidence_refs),reviewer_id,_now()))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="owner",domain="knowledge",
                event_type="knowledge.source_perspective.reviewed",aggregate_id=publisher_key,
                correlation_id=publisher_key,payload={"label":label,"evidence_refs":evidence_refs,
                    "scope":"publisher_or_outlet_only"})
        return self.get_source_perspective(publisher_key)

    def get_source_perspective(self, publisher_key: str) -> dict[str, Any]:
        with self._connect() as db:
            row = db.execute("SELECT * FROM source_perspectives WHERE publisher_key=?",
                             (publisher_key,)).fetchone()
        if not row:
            raise KeyError(publisher_key)
        result = dict(row)
        result["evidence_refs"] = json.loads(result.pop("evidence_refs_json"))
        return result

    def list_claims(self, *, status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connect() as db:
            if status:
                rows = db.execute("""SELECT claim_id,normalized_claim,claim_type,scope,time_window,
                    status,confidence_rationale,created_by,created_at,updated_at,assessed_by,
                    assessment_reason,next_review_at FROM knowledge_claims
                    WHERE status=? ORDER BY updated_at DESC LIMIT ?""",(status,limit)).fetchall()
            else:
                rows = db.execute("""SELECT claim_id,normalized_claim,claim_type,scope,time_window,
                    status,confidence_rationale,created_by,created_at,updated_at,assessed_by,
                    assessment_reason,next_review_at FROM knowledge_claims
                    ORDER BY updated_at DESC LIMIT ?""",(limit,)).fetchall()
        return [dict(row) for row in rows]


    def _authorize_owner_read(self, db: sqlite3.Connection, owner_token: str) -> str:
        """Verify the Owner credential while the caller transaction is active.

        With persistent OwnerSessionAuthority configured, verification reads the live,
        revocable Owner session through this exact connection. Without it, the legacy
        bootstrap bearer-token fallback is used; that fallback has no per-session
        revocation semantics and must not be described as a persistent session.
        """
        if self.owner_sessions is None:
            from .owner_auth import verify_owner_token
            identity = verify_owner_token(owner_token)
            actor_id = identity["actor_id"]
        else:
            identity = self.owner_sessions.verify(owner_token, _connection=db)
            actor_id = identity.owner_id
        if not self.owner_id or actor_id != self.owner_id:
            raise PermissionError("Authenticated session is not the configured KnowledgeStore Owner")
        return actor_id

    def summary_authenticated(self, *, owner_token: str) -> dict[str, int]:
        with self._connect() as db:
            db.execute("BEGIN")
            self._authorize_owner_read(db, owner_token)
            sources = db.execute("SELECT COUNT(*) FROM knowledge_sources").fetchone()[0]
            enabled = db.execute("SELECT COUNT(*) FROM knowledge_sources WHERE enabled=1").fetchone()[0]
            docs = db.execute("SELECT COUNT(*) FROM knowledge_documents").fetchone()[0]
            quarantine = db.execute("SELECT COUNT(*) FROM knowledge_documents WHERE review_status='QUARANTINED'").fetchone()[0]
            reviewed = db.execute("SELECT COUNT(*) FROM knowledge_documents WHERE review_status='REVIEWED'").fetchone()[0]
            claims = db.execute("SELECT COUNT(*) FROM knowledge_claims").fetchone()[0]
            contested = db.execute("SELECT COUNT(*) FROM knowledge_claims WHERE status='CONTESTED'").fetchone()[0]
        return {"sources":sources,"enabled_sources":enabled,"documents":docs,
                "quarantined_documents":quarantine,"reviewed_documents":reviewed,
                "claims":claims,"contested_claims":contested}

    def list_sources_authenticated(self, *, owner_token: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            db.execute("BEGIN")
            self._authorize_owner_read(db, owner_token)
            rows = db.execute("""SELECT source_id,url,publisher,license_status,department,enabled,
                approved_by,updated_at FROM knowledge_sources ORDER BY source_id""").fetchall()
        return [dict(row) for row in rows]

    def list_documents_authenticated(self, *, owner_token: str,
                                     review_status: str | None = None,
                                     limit: int = 100) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connect() as db:
            db.execute("BEGIN")
            self._authorize_owner_read(db, owner_token)
            if review_status:
                rows = db.execute("SELECT * FROM knowledge_documents WHERE review_status=? ORDER BY retrieved_at DESC LIMIT ?",
                                  (review_status, limit)).fetchall()
            else:
                rows = db.execute("SELECT * FROM knowledge_documents ORDER BY retrieved_at DESC LIMIT ?",
                                  (limit,)).fetchall()
        return [self._document_summary(row) for row in rows]

    def list_claims_authenticated(self, *, owner_token: str,
                                  status: str | None = None,
                                  limit: int = 100) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connect() as db:
            db.execute("BEGIN")
            self._authorize_owner_read(db, owner_token)
            if status:
                rows = db.execute("""SELECT claim_id,normalized_claim,claim_type,scope,time_window,
                    status,confidence_rationale,created_by,created_at,updated_at,assessed_by,
                    assessment_reason,next_review_at FROM knowledge_claims
                    WHERE status=? ORDER BY updated_at DESC LIMIT ?""", (status, limit)).fetchall()
            else:
                rows = db.execute("""SELECT claim_id,normalized_claim,claim_type,scope,time_window,
                    status,confidence_rationale,created_by,created_at,updated_at,assessed_by,
                    assessment_reason,next_review_at FROM knowledge_claims
                    ORDER BY updated_at DESC LIMIT ?""", (limit,)).fetchall()
        return [dict(row) for row in rows]

    def summary(self) -> dict[str, int]:
        with self._connect() as db:
            sources = db.execute("SELECT COUNT(*) FROM knowledge_sources").fetchone()[0]
            enabled = db.execute("SELECT COUNT(*) FROM knowledge_sources WHERE enabled=1").fetchone()[0]
            docs = db.execute("SELECT COUNT(*) FROM knowledge_documents").fetchone()[0]
            quarantine = db.execute("SELECT COUNT(*) FROM knowledge_documents WHERE review_status='QUARANTINED'").fetchone()[0]
            reviewed = db.execute("SELECT COUNT(*) FROM knowledge_documents WHERE review_status='REVIEWED'").fetchone()[0]
            claims = db.execute("SELECT COUNT(*) FROM knowledge_claims").fetchone()[0]
            contested = db.execute("SELECT COUNT(*) FROM knowledge_claims WHERE status='CONTESTED'").fetchone()[0]
        return {"sources":sources,"enabled_sources":enabled,"documents":docs,
                "quarantined_documents":quarantine,"reviewed_documents":reviewed,
                "claims":claims,"contested_claims":contested}
