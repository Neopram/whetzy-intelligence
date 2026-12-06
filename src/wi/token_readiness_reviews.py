"""Authenticated internal completeness reviews for token-readiness evidence.

These reviews are not legal opinions, external audits, issuer verification, or launch approval.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class TokenReadinessReviewError(ValueError):
    pass


REVIEW_RULES={
    "LEGAL_DOSSIER":("LEGAL_DOSSIER_COMPLETENESS",{"legal-compliance","global-audit"}),
    "ISSUER_DOSSIER":("ISSUER_GOVERNANCE_COMPLETENESS",{"legal-compliance","governance","global-audit"}),
    "TOKENOMICS_SCENARIO":("TOKENOMICS_INTEGRITY",{"finance","global-audit"}),
    "CONTRACT_SPEC":("CONTRACT_SECURITY_SPEC_COMPLETENESS",{"security","global-audit"}),
}


def _text(value: Any,field: str,limit: int)->str:
    if not isinstance(value,str) or not value.strip() or len(value.strip())>limit:
        raise TokenReadinessReviewError(f"{field} is required and bounded")
    return value.strip()


class TokenReadinessReviewRegistry:
    def __init__(self,database: str|Path,*,owner_sessions: Any,runtime_sessions: Any,owner_id: str="FGT"):
        if owner_sessions is None or runtime_sessions is None:
            raise ValueError("Owner and runtime session authorities are required")
        self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions
        self.runtime_sessions=runtime_sessions;self.owner_id=owner_id
        for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions)):
            authority_database=getattr(authority,"database",None)
            if authority_database is not None and Path(authority_database).resolve()!=Path(self.database).resolve():
                raise ValueError(f"Token readiness review and {label} must share one canonical SQLite database")
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS token_readiness_reviews(
                review_id TEXT PRIMARY KEY,artifact_type TEXT NOT NULL,artifact_id TEXT NOT NULL,
                artifact_sha256 TEXT NOT NULL,review_category TEXT NOT NULL,decision TEXT NOT NULL
                    CHECK(decision IN ('COMPLETENESS_CONFIRMED','REMEDIATION_REQUIRED')),
                rationale TEXT NOT NULL,review_scope TEXT NOT NULL,reviewer_id TEXT NOT NULL,
                conflict_declaration_ref TEXT NOT NULL,created_at TEXT NOT NULL,
                UNIQUE(artifact_type,artifact_id,reviewer_id));
            CREATE TRIGGER IF NOT EXISTS token_readiness_reviews_no_update
            BEFORE UPDATE ON token_readiness_reviews BEGIN SELECT RAISE(ABORT,'token readiness reviews are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS token_readiness_reviews_no_delete
            BEFORE DELETE ON token_readiness_reviews BEGIN SELECT RAISE(ABORT,'token readiness reviews are immutable'); END;
            """)

    def _owner(self,token: str,*,_connection:sqlite3.Connection)->None:
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Owner authorization requires the active token-review transaction")
        try: identity=self.owner_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Valid FGT Owner session required") from exc
        if getattr(identity,"owner_id",None)!=self.owner_id:
            raise PermissionError("Constitutional FGT Owner authorization required")

    def _agent(self,token: str,required: set[str],*,_connection:sqlite3.Connection)->str:
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Agent authorization requires the active token-review transaction")
        try: _,principal=self.runtime_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Verified internal Agent session required") from exc
        agent_id=getattr(principal,"agent_id",None)
        departments=set(getattr(principal,"departments",()) or ())
        if not isinstance(agent_id,str) or not agent_id:
            raise PermissionError("Verified Agent identity is unavailable")
        if not departments.intersection(required):
            raise PermissionError("Agent department is not qualified for this review scope")
        return agent_id

    def _artifact_digest(self,artifact_type: str,artifact_id: str,*,db:sqlite3.Connection)->str:
        tables={
            "LEGAL_DOSSIER":("token_readiness_legal_dossiers","dossier_id"),
            "ISSUER_DOSSIER":("token_readiness_issuer_dossiers","issuer_dossier_id"),
            "TOKENOMICS_SCENARIO":("tokenomics_scenarios","scenario_id"),
            "CONTRACT_SPEC":("token_contract_specs","spec_id")}
        table,key=tables[artifact_type]
        db.row_factory=sqlite3.Row
        row=db.execute(f"SELECT * FROM {table} WHERE {key}=?",(artifact_id,)).fetchone()
        if row is None: raise TokenReadinessReviewError("Unknown review artifact")
        if artifact_type in {"TOKENOMICS_SCENARIO","CONTRACT_SPEC"}:
            return row["payload_sha256"]
        return hashlib.sha256(json.dumps(dict(row),sort_keys=True,separators=(",",":")).encode()).hexdigest()

    def review(self,*,agent_token: str,artifact_type: str,artifact_id: str,
               artifact_sha256: str,decision: str,rationale: str,review_scope: str,
               conflict_of_interest: bool,conflict_declaration_ref: str)->dict[str,Any]:
        if artifact_type not in REVIEW_RULES: raise TokenReadinessReviewError("Unsupported artifact type")
        category,departments=REVIEW_RULES[artifact_type]
        if not isinstance(conflict_of_interest,bool) or conflict_of_interest:
            raise PermissionError("Conflicted reviewers must recuse; no review decision recorded")
        conflict_ref=_text(conflict_declaration_ref,"conflict_declaration_ref",256)
        if decision not in {"COMPLETENESS_CONFIRMED","REMEDIATION_REQUIRED"}:
            raise TokenReadinessReviewError("Unsupported internal completeness decision")
        rationale=_text(rationale,"rationale",1600)
        scope=_text(review_scope,"review_scope",1200)
        digest=_text(artifact_sha256,"artifact_sha256",64)
        if len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
            raise TokenReadinessReviewError("artifact_sha256 must be lowercase SHA-256")
        review_id="trv-"+uuid.uuid4().hex
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        with sqlite3.connect(self.database) as db:
            db.execute("BEGIN IMMEDIATE")
            reviewer=self._agent(agent_token,departments,_connection=db)
            actual=self._artifact_digest(artifact_type,artifact_id,db=db)
            if actual!=digest: raise TokenReadinessReviewError("Review artifact digest does not match the current immutable artifact")
            try:
                db.execute("INSERT INTO token_readiness_reviews VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (review_id,artifact_type,artifact_id,digest,category,decision,rationale,scope,
                     reviewer,conflict_ref,now))
            except sqlite3.IntegrityError as exc:
                raise TokenReadinessReviewError("Reviewer has already reviewed this artifact") from exc
        return {"review_id":review_id,"artifact_type":artifact_type,"artifact_id":artifact_id,
            "review_category":category,"decision":decision,"reviewer_id":reviewer,
            "review_status":"INTERNAL_COMPLETENESS_ONLY_NOT_EXTERNAL_CLEARANCE",
            "legal_opinion":"NOT_PROVIDED","external_audit":"NOT_PROVIDED",
            "launch_eligibility":"BLOCKED"}

    def list_reviews(self,*,owner_session: str,artifact_id: str|None=None,limit: int=100)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=300:
            raise TokenReadinessReviewError("limit must be between 1 and 300")
        with sqlite3.connect(self.database) as db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            if artifact_id is None:
                rows=db.execute("SELECT * FROM token_readiness_reviews ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
            else:
                rows=db.execute("SELECT * FROM token_readiness_reviews WHERE artifact_id=? ORDER BY created_at DESC LIMIT ?",(artifact_id,limit)).fetchall()
            return [{"review_id":r["review_id"],"artifact_type":r["artifact_type"],
                "artifact_id":r["artifact_id"],"artifact_sha256":r["artifact_sha256"],
                "review_category":r["review_category"],"decision":r["decision"],
                "rationale":r["rationale"],"review_scope":r["review_scope"],
                "reviewer_id":r["reviewer_id"],"conflict_declaration_ref":r["conflict_declaration_ref"],
                "review_status":"INTERNAL_COMPLETENESS_ONLY_NOT_EXTERNAL_CLEARANCE",
                "legal_opinion":"NOT_PROVIDED","external_audit":"NOT_PROVIDED",
                "launch_eligibility":"BLOCKED"} for r in rows]
