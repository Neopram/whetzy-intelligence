"""FGT-authenticated, design-only token readiness charter.

This module records research proposals and explicit no-token alternatives. It has
no chain, wallet, signer, mint, transfer, sale, exchange, or publication adapter.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from .service_authorization import require_canonical_authority_database
from typing import Any


class TokenReadinessError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _text(value: Any, field: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise TokenReadinessError(f"{field} must be non-empty and <= {limit} characters")
    return value.strip()


def _string_list(value: Any, field: str, *, minimum: int = 1, maximum: int = 20) -> list[str]:
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise TokenReadinessError(f"{field} must contain {minimum}..{maximum} items")
    normalized = [_text(item, field, 300) for item in value]
    if len({item.casefold() for item in normalized}) != len(normalized):
        raise TokenReadinessError(f"{field} must not contain duplicates")
    return normalized


def _digest(value: str) -> str:
    result = _text(value, "evidence_ref", 256)
    if not re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", result):
        raise TokenReadinessError("evidence_ref must be a lowercase SHA-256 digest or sha256-prefixed digest")
    return result.removeprefix("sha256:")


class TokenReadinessRegistry:
    """Immutable FGT-only proposal charter and non-token decision record."""

    DISTRIBUTION_MODELS = {"NONE", "COMMUNITY", "PRIVATE", "PUBLIC_OFFER_HYPOTHESIS", "OTHER"}
    DECISIONS = {"NO_GO", "DEFER", "DESIGN_ONLY"}

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, *, owner_sessions: Any, owner_id: str = "FGT"):
        if owner_sessions is None:
            raise ValueError("FGT Owner session authority is required")
        self.database = require_canonical_authority_database(database, OwnerSessionAuthority=owner_sessions)
        self.owner_sessions = owner_sessions
        self.owner_id = _text(owner_id, "owner_id", 128)
        if self.owner_id != "FGT":
            raise ValueError("TokenReadinessRegistry requires the canonical FGT Owner identity")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS token_readiness_proposals(
                    proposal_id TEXT PRIMARY KEY,
                    current_revision INTEGER NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('RESEARCH_ONLY','NO_GO','DEFERRED','DESIGN_ONLY')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS token_readiness_revisions(
                    proposal_id TEXT NOT NULL REFERENCES token_readiness_proposals(proposal_id),
                    revision INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    purpose TEXT NOT NULL,
                    token_necessity TEXT NOT NULL,
                    alternatives_json TEXT NOT NULL,
                    issuer_hypothesis TEXT NOT NULL,
                    jurisdiction_hypotheses_json TEXT NOT NULL,
                    rights_summary TEXT NOT NULL,
                    distribution_model TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY(proposal_id, revision)
                );
                CREATE TABLE IF NOT EXISTS token_readiness_decisions(
                    decision_id TEXT PRIMARY KEY,
                    proposal_id TEXT NOT NULL REFERENCES token_readiness_proposals(proposal_id),
                    revision INTEGER NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('NO_GO','DEFER','DESIGN_ONLY')),
                    rationale TEXT NOT NULL,
                    evidence_sha256 TEXT NOT NULL,
                    decided_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(proposal_id,revision) REFERENCES token_readiness_revisions(proposal_id,revision)
                );
                CREATE TABLE IF NOT EXISTS token_readiness_legal_dossiers(
                    dossier_id TEXT PRIMARY KEY,
                    proposal_id TEXT NOT NULL REFERENCES token_readiness_proposals(proposal_id),
                    revision INTEGER NOT NULL,
                    jurisdiction_code TEXT NOT NULL,
                    rights_and_functions TEXT NOT NULL,
                    distribution_assumption TEXT NOT NULL,
                    classification_hypothesis TEXT NOT NULL,
                    legal_topics_json TEXT NOT NULL,
                    review_scope TEXT NOT NULL,
                    source_evidence_sha256 TEXT NOT NULL,
                    counsel_identity_ref TEXT,
                    counsel_memo_sha256 TEXT,
                    as_of_date TEXT NOT NULL,
                    evidence_state TEXT NOT NULL CHECK(evidence_state IN ('COUNSEL_EVIDENCE_NOT_PROVIDED','EVIDENCE_RECORDED_NOT_VERIFIED')),
                    recorded_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(proposal_id,revision) REFERENCES token_readiness_revisions(proposal_id,revision)
                );
                CREATE TRIGGER IF NOT EXISTS token_readiness_legal_dossiers_no_update
                BEFORE UPDATE ON token_readiness_legal_dossiers BEGIN SELECT RAISE(ABORT,'legal dossiers are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS token_readiness_legal_dossiers_no_delete
                BEFORE DELETE ON token_readiness_legal_dossiers BEGIN SELECT RAISE(ABORT,'legal dossiers are immutable'); END;
                CREATE TABLE IF NOT EXISTS token_readiness_issuer_dossiers(
                    issuer_dossier_id TEXT PRIMARY KEY,
                    proposal_id TEXT NOT NULL REFERENCES token_readiness_proposals(proposal_id),
                    revision INTEGER NOT NULL,
                    issuer_type TEXT NOT NULL CHECK(issuer_type IN ('WI_ENTITY_CANDIDATE','EXTERNAL_ENTITY_CANDIDATE','NO_ISSUER')),
                    accountable_party_ref TEXT NOT NULL,
                    jurisdiction_code TEXT NOT NULL,
                    legal_entity_evidence_sha256 TEXT,
                    beneficial_ownership_evidence_sha256 TEXT,
                    governance_evidence_sha256 TEXT,
                    governance_model TEXT NOT NULL,
                    liability_scope TEXT NOT NULL,
                    founder_personal_separate INTEGER NOT NULL CHECK(founder_personal_separate=1),
                    whetzy_excluded INTEGER NOT NULL CHECK(whetzy_excluded=1),
                    agent_ownership_disabled INTEGER NOT NULL CHECK(agent_ownership_disabled=1),
                    verification_state TEXT NOT NULL CHECK(verification_state='UNVERIFIED'),
                    recorded_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(proposal_id,revision) REFERENCES token_readiness_revisions(proposal_id,revision)
                );
                CREATE TRIGGER IF NOT EXISTS token_readiness_issuer_no_update
                BEFORE UPDATE ON token_readiness_issuer_dossiers BEGIN SELECT RAISE(ABORT,'issuer dossiers are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS token_readiness_issuer_no_delete
                BEFORE DELETE ON token_readiness_issuer_dossiers BEGIN SELECT RAISE(ABORT,'issuer dossiers are immutable'); END;
                CREATE TABLE IF NOT EXISTS token_readiness_events(
                    event_id TEXT PRIMARY KEY,
                    proposal_id TEXT NOT NULL REFERENCES token_readiness_proposals(proposal_id),
                    actor_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS token_readiness_revisions_no_update
                BEFORE UPDATE ON token_readiness_revisions BEGIN SELECT RAISE(ABORT,'token readiness revisions are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS token_readiness_revisions_no_delete
                BEFORE DELETE ON token_readiness_revisions BEGIN SELECT RAISE(ABORT,'token readiness revisions are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS token_readiness_decisions_no_update
                BEFORE UPDATE ON token_readiness_decisions BEGIN SELECT RAISE(ABORT,'token readiness decisions are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS token_readiness_decisions_no_delete
                BEFORE DELETE ON token_readiness_decisions BEGIN SELECT RAISE(ABORT,'token readiness decisions are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS token_readiness_events_no_update
                BEFORE UPDATE ON token_readiness_events BEGIN SELECT RAISE(ABORT,'token readiness events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS token_readiness_events_no_delete
                BEFORE DELETE ON token_readiness_events BEGIN SELECT RAISE(ABORT,'token readiness events are append-only'); END;
            """)

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> str:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Owner authorization requires the active token-readiness transaction")
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise PermissionError("Valid FGT Owner session required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Constitutional FGT Owner authorization required")
        return self.owner_id

    @staticmethod
    def _event(db: sqlite3.Connection, proposal_id: str, actor: str, event_type: str, payload: str) -> None:
        db.execute("INSERT INTO token_readiness_events VALUES(?,?,?,?,?,?)",
            (str(uuid.uuid4()), proposal_id, actor, event_type,
             hashlib.sha256(payload.encode("utf-8")).hexdigest(), _now()))

    def create_proposal(self, *, owner_session: str, name: str, symbol: str, purpose: str,
                        token_necessity: str, alternatives: list[str], issuer_hypothesis: str,
                        jurisdiction_hypotheses: list[str], rights_summary: str,
                        distribution_model: str = "NONE") -> dict[str, Any]:
        name = _text(name, "name", 120)
        symbol = _text(symbol, "symbol", 20).upper()
        if not re.fullmatch(r"[A-Z0-9_]+", symbol):
            raise TokenReadinessError("symbol may contain only uppercase letters, digits and underscore")
        purpose = _text(purpose, "purpose", 1200)
        necessity = _text(token_necessity, "token_necessity", 1600)
        alternatives = _string_list(alternatives, "alternatives", minimum=2, maximum=12)
        if not any(x.casefold() in {"no token", "no-token", "non-token", "no_token"} for x in alternatives):
            raise TokenReadinessError("alternatives must explicitly include a NO_TOKEN alternative")
        issuer = _text(issuer_hypothesis, "issuer_hypothesis", 500)
        jurisdictions = _string_list(jurisdiction_hypotheses, "jurisdiction_hypotheses", maximum=12)
        rights = _text(rights_summary, "rights_summary", 1600)
        if distribution_model not in self.DISTRIBUTION_MODELS:
            raise TokenReadinessError("Unsupported distribution model")
        proposal_id = "tr-" + uuid.uuid4().hex
        now = _now()
        payload = {"name":name,"symbol":symbol,"purpose":purpose,"token_necessity":necessity,
            "alternatives":alternatives,"issuer_hypothesis":issuer,"jurisdiction_hypotheses":jurisdictions,
            "rights_summary":rights,"distribution_model":distribution_model}
        canonical = json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_session,_connection=db)
            db.execute("INSERT INTO token_readiness_proposals VALUES(?,1,'RESEARCH_ONLY',?,?)",
                (proposal_id,now,now))
            db.execute("""INSERT INTO token_readiness_revisions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (proposal_id,1,name,symbol,purpose,necessity,json.dumps(alternatives,ensure_ascii=False),
                 issuer,json.dumps(jurisdictions,ensure_ascii=False),rights,distribution_model,digest,actor,now))
            self._event(db,proposal_id,actor,"PROPOSAL_CREATED",canonical)
        return {"proposal_id":proposal_id,"revision":1,"status":"RESEARCH_ONLY",
            "payload_sha256":digest,"no_token_alternative_required":True,
            "issuance":"DISABLED","wallets":"DISABLED","publication":"DISABLED"}

    def record_legal_dossier(self, *, owner_session: str, proposal_id: str,
                             jurisdiction_code: str, rights_and_functions: str,
                             distribution_assumption: str, classification_hypothesis: str,
                             legal_topics: list[str], review_scope: str,
                             source_evidence_sha256: str, as_of_date: str,
                             counsel_identity_ref: str | None = None,
                             counsel_memo_sha256: str | None = None) -> dict[str, Any]:
        jurisdiction=_text(jurisdiction_code,"jurisdiction_code",12).upper()
        if not re.fullmatch(r"[A-Z0-9-]{2,12}",jurisdiction):
            raise TokenReadinessError("jurisdiction_code must be a bounded jurisdiction identifier")
        rights=_text(rights_and_functions,"rights_and_functions",2000)
        distribution=_text(distribution_assumption,"distribution_assumption",1200)
        classification=_text(classification_hypothesis,"classification_hypothesis",500)
        topics=_string_list(legal_topics,"legal_topics",maximum=12)
        allowed={"MICA","FINANCIAL_SERVICES","AML_CFT","SANCTIONS","TAX","COMPANY_LAW","CONSUMER","PRIVACY","MARKETING","OTHER"}
        if any(x not in allowed for x in topics):
            raise TokenReadinessError("Unsupported legal topic")
        scope=_text(review_scope,"review_scope",1200)
        source_digest=_digest(source_evidence_sha256)
        try:
            as_of=date.fromisoformat(as_of_date).isoformat()
        except (TypeError,ValueError) as exc:
            raise TokenReadinessError("as_of_date must be an ISO YYYY-MM-DD date") from exc
        counsel_ref=None if counsel_identity_ref is None else _text(counsel_identity_ref,"counsel_identity_ref",256)
        counsel_digest=None if counsel_memo_sha256 is None else _digest(counsel_memo_sha256)
        if (counsel_ref is None) != (counsel_digest is None):
            raise TokenReadinessError("Counsel identity reference and memo digest must be supplied together")
        dossier_id="tld-"+uuid.uuid4().hex
        now=_now()
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_session,_connection=db)
            row=db.execute("SELECT current_revision FROM token_readiness_proposals WHERE proposal_id=?",(proposal_id,)).fetchone()
            if row is None:
                raise TokenReadinessError("Unknown token proposal")
            revision=row[0]
            evidence_state="EVIDENCE_RECORDED_NOT_VERIFIED" if counsel_ref else "COUNSEL_EVIDENCE_NOT_PROVIDED"
            db.execute("""INSERT INTO token_readiness_legal_dossiers VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (dossier_id,proposal_id,revision,jurisdiction,rights,distribution,classification,
                 json.dumps(topics,sort_keys=True),scope,source_digest,counsel_ref,counsel_digest,
                 as_of,evidence_state,actor,now))
            self._event(db,proposal_id,actor,"LEGAL_DOSSIER_RECORDED",
                json.dumps({"dossier_id":dossier_id,"revision":revision,"jurisdiction":jurisdiction,
                    "evidence_state":evidence_state,"source_evidence_sha256":source_digest},sort_keys=True))
        return {"dossier_id":dossier_id,"proposal_id":proposal_id,"revision":revision,
            "jurisdiction_code":jurisdiction,"evidence_state":evidence_state,
            "legal_conclusion":"UNASSESSED","launch_eligibility":"BLOCKED"}

    def list_legal_dossiers(self, *, owner_session: str, proposal_id: str | None = None,
                            limit: int = 50) -> list[dict[str, Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise TokenReadinessError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            if proposal_id is None:
                rows=db.execute("SELECT * FROM token_readiness_legal_dossiers ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
            else:
                rows=db.execute("SELECT * FROM token_readiness_legal_dossiers WHERE proposal_id=? ORDER BY created_at DESC LIMIT ?",(proposal_id,limit)).fetchall()
            return [{"dossier_id":r["dossier_id"],"proposal_id":r["proposal_id"],"revision":r["revision"],
                "jurisdiction_code":r["jurisdiction_code"],"rights_and_functions":r["rights_and_functions"],
                "distribution_assumption":r["distribution_assumption"],"classification_hypothesis":r["classification_hypothesis"],
                "legal_topics":json.loads(r["legal_topics_json"]),"review_scope":r["review_scope"],
                "source_evidence_sha256":r["source_evidence_sha256"],"counsel_identity_ref":r["counsel_identity_ref"],
                "counsel_memo_sha256":r["counsel_memo_sha256"],"as_of_date":r["as_of_date"],
                "evidence_state":r["evidence_state"],"legal_conclusion":"UNASSESSED",
                "launch_eligibility":"BLOCKED"} for r in rows]

    def record_issuer_dossier(self, *, owner_session: str, proposal_id: str,
                              issuer_type: str, accountable_party_ref: str,
                              jurisdiction_code: str, governance_model: str,
                              liability_scope: str,
                              legal_entity_evidence_sha256: str | None = None,
                              beneficial_ownership_evidence_sha256: str | None = None,
                              governance_evidence_sha256: str | None = None) -> dict[str, Any]:
        if issuer_type not in {"WI_ENTITY_CANDIDATE","EXTERNAL_ENTITY_CANDIDATE","NO_ISSUER"}:
            raise TokenReadinessError("Issuer type must be a legal-entity hypothesis or NO_ISSUER; AI agents are never issuers")
        party=_text(accountable_party_ref,"accountable_party_ref",256)
        jurisdiction=_text(jurisdiction_code,"jurisdiction_code",12).upper()
        if not re.fullmatch(r"[A-Z0-9-]{2,12}",jurisdiction):
            raise TokenReadinessError("jurisdiction_code must be a bounded jurisdiction identifier")
        governance=_text(governance_model,"governance_model",1200)
        liabilities=_text(liability_scope,"liability_scope",1200)
        def optional_digest(value,field):
            return None if value is None else _digest(value)
        legal=optional_digest(legal_entity_evidence_sha256,"legal_entity_evidence_sha256")
        beneficial=optional_digest(beneficial_ownership_evidence_sha256,"beneficial_ownership_evidence_sha256")
        governance_digest=optional_digest(governance_evidence_sha256,"governance_evidence_sha256")
        if issuer_type=="NO_ISSUER" and any((legal,beneficial,governance_digest)):
            raise TokenReadinessError("NO_ISSUER dossier cannot attach entity or ownership evidence")
        dossier_id="tio-"+uuid.uuid4().hex
        now=_now()
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_session,_connection=db)
            row=db.execute("SELECT current_revision FROM token_readiness_proposals WHERE proposal_id=?",(proposal_id,)).fetchone()
            if row is None:
                raise TokenReadinessError("Unknown token proposal")
            revision=row[0]
            db.execute("""INSERT INTO token_readiness_issuer_dossiers VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (dossier_id,proposal_id,revision,issuer_type,party,jurisdiction,legal,beneficial,
                 governance_digest,governance,liabilities,1,1,1,"UNVERIFIED",actor,now))
            self._event(db,proposal_id,actor,"ISSUER_DOSSIER_RECORDED",
                json.dumps({"issuer_dossier_id":dossier_id,"revision":revision,"issuer_type":issuer_type,
                    "jurisdiction":jurisdiction,"verification_state":"UNVERIFIED",
                    "founder_personal_separate":True,"whetzy_excluded":True,"agent_ownership_disabled":True},sort_keys=True))
        return {"issuer_dossier_id":dossier_id,"proposal_id":proposal_id,"revision":revision,
            "verification_state":"UNVERIFIED","founder_personal_separate":True,
            "whetzy_excluded":True,"agent_ownership_disabled":True,"launch_eligibility":"BLOCKED"}

    def list_issuer_dossiers(self, *, owner_session: str, proposal_id: str | None = None,
                             limit: int = 50) -> list[dict[str, Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise TokenReadinessError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            if proposal_id is None:
                rows=db.execute("SELECT * FROM token_readiness_issuer_dossiers ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
            else:
                rows=db.execute("SELECT * FROM token_readiness_issuer_dossiers WHERE proposal_id=? ORDER BY created_at DESC LIMIT ?",(proposal_id,limit)).fetchall()
            return [{"issuer_dossier_id":r["issuer_dossier_id"],"proposal_id":r["proposal_id"],
                "revision":r["revision"],"issuer_type":r["issuer_type"],
                "accountable_party_ref":r["accountable_party_ref"],"jurisdiction_code":r["jurisdiction_code"],
                "legal_entity_evidence_sha256":r["legal_entity_evidence_sha256"],
                "beneficial_ownership_evidence_sha256":r["beneficial_ownership_evidence_sha256"],
                "governance_evidence_sha256":r["governance_evidence_sha256"],
                "governance_model":r["governance_model"],"liability_scope":r["liability_scope"],
                "verification_state":r["verification_state"],"founder_personal_separate":bool(r["founder_personal_separate"]),
                "whetzy_excluded":bool(r["whetzy_excluded"]),"agent_ownership_disabled":bool(r["agent_ownership_disabled"]),
                "launch_eligibility":"BLOCKED"} for r in rows]

    def record_decision(self, *, owner_session: str, proposal_id: str, decision: str,
                        rationale: str, evidence_ref: str) -> dict[str, Any]:
        if decision not in self.DECISIONS:
            raise TokenReadinessError("Decision must be NO_GO, DEFER or DESIGN_ONLY")
        rationale = _text(rationale,"rationale",1600)
        digest = _digest(evidence_ref)
        now = _now()
        decision_id = "td-" + uuid.uuid4().hex
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            actor = self._owner(owner_session,_connection=db)
            row = db.execute("SELECT current_revision FROM token_readiness_proposals WHERE proposal_id=?",
                (proposal_id,)).fetchone()
            if row is None:
                raise TokenReadinessError("Unknown token proposal")
            revision = row[0]
            db.execute("INSERT INTO token_readiness_decisions VALUES(?,?,?,?,?,?,?,?)",
                (decision_id,proposal_id,revision,decision,rationale,digest,actor,now))
            status = {"NO_GO":"NO_GO","DEFER":"DEFERRED","DESIGN_ONLY":"DESIGN_ONLY"}[decision]
            db.execute("UPDATE token_readiness_proposals SET status=?,updated_at=? WHERE proposal_id=?",
                (status,now,proposal_id))
            self._event(db,proposal_id,actor,"FOUNDER_DECISION:"+decision,
                json.dumps({"decision_id":decision_id,"revision":revision,"rationale":rationale,
                    "evidence_sha256":digest},sort_keys=True))
        return {"decision_id":decision_id,"proposal_id":proposal_id,"revision":revision,
            "decision":decision,"status":status,"issuance":"DISABLED","financial_rights":"NONE"}

    def list_proposals(self, *, owner_session: str, limit: int = 50) -> list[dict[str, Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1 <= limit <= 200:
            raise TokenReadinessError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            rows=db.execute("""SELECT p.proposal_id,p.current_revision,p.status,p.created_at,p.updated_at,
                r.name,r.symbol,r.purpose,r.token_necessity,r.alternatives_json,r.issuer_hypothesis,
                r.jurisdiction_hypotheses_json,r.rights_summary,r.distribution_model,r.payload_sha256
                FROM token_readiness_proposals p JOIN token_readiness_revisions r
                ON r.proposal_id=p.proposal_id AND r.revision=p.current_revision
                ORDER BY p.created_at DESC LIMIT ?""",(limit,)).fetchall()
            result=[]
            for row in rows:
                decisions=db.execute("""SELECT decision_id,revision,decision,rationale,evidence_sha256,decided_by,created_at
                    FROM token_readiness_decisions WHERE proposal_id=? ORDER BY created_at""",(row["proposal_id"],)).fetchall()
                result.append({"proposal_id":row["proposal_id"],"revision":row["current_revision"],
                    "status":row["status"],"name":row["name"],"symbol":row["symbol"],
                    "purpose":row["purpose"],"token_necessity":row["token_necessity"],
                    "alternatives":json.loads(row["alternatives_json"]),
                    "issuer_hypothesis":row["issuer_hypothesis"],
                    "jurisdiction_hypotheses":json.loads(row["jurisdiction_hypotheses_json"]),
                    "rights_summary":row["rights_summary"],"distribution_model":row["distribution_model"],
                    "payload_sha256":row["payload_sha256"],"decisions":[dict(d) for d in decisions],
                    "issuance":"DISABLED","wallets":"DISABLED","publication":"DISABLED"})
        return result
