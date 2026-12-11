"""Immutable, non-sensitive skill candidates with artifact lineage.

This registry only accepts proposals and evaluation reports. It does not install,
activate, grant capabilities or modify runtime code.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now

_FORBIDDEN_KEYS = {
    "password", "secret", "api_key", "apikey", "access_token", "refresh_token",
    "private_key", "client_secret", "authorization", "cookie", "email", "phone",
    "address", "passport", "tax_id", "bank_account",
}
_HASH = re.compile(r"^[a-f0-9]{64}$")


class SkillCandidateDenied(PermissionError):
    """Candidate proposal or review crossed an identity/lineage boundary."""


def _check_non_sensitive(value: Any, path: str = "candidate") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower().replace("-", "_")
            if normalized in _FORBIDDEN_KEYS:
                raise ValueError(f"Non-sensitive candidate content cannot contain {path}.{key}")
            _check_non_sensitive(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _check_non_sensitive(child, f"{path}[{index}]")


class SkillCandidateRegistry:
    """Stores immutable skill proposals; promotion is deliberately unavailable."""

    def __init__(self, database: str | Path, *, artifact_store: Any,
                 runtime_sessions: Any, owner_sessions: Any, ledger: EventLedger):
        self.database = str(database)
        self.artifact_store = artifact_store
        self.runtime_sessions = runtime_sessions
        self.owner_sessions = owner_sessions
        self.ledger = ledger
        if Path(self.database).resolve() != Path(ledger.database).resolve():
            raise ValueError("Skill candidate registry and EventLedger must share one database")
        for name, authority in (("runtime", runtime_sessions), ("Owner", owner_sessions)):
            if authority is None or not callable(getattr(authority, "verify", None)):
                raise ValueError(f"Trusted {name} session authority is required")
        if not callable(getattr(artifact_store, "put", None)) or not callable(getattr(artifact_store, "get", None)):
            raise ValueError("Immutable ArtifactStore is required")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS skill_candidates(
                candidate_id TEXT PRIMARY KEY, skill_id TEXT NOT NULL, author_agent_id TEXT NOT NULL,
                parent_candidate_id TEXT, rollback_candidate_id TEXT, artifact_ref TEXT NOT NULL,
                artifact_hash TEXT NOT NULL, rationale TEXT NOT NULL, risk_class TEXT NOT NULL,
                evidence_json TEXT NOT NULL, created_at TEXT NOT NULL)""")
            columns={row[1] for row in db.execute("PRAGMA table_info(skill_candidates)")}
            if "candidate_kind" not in columns:
                db.execute("ALTER TABLE skill_candidates ADD COLUMN candidate_kind TEXT NOT NULL DEFAULT 'SKILL'")
            if "target_id" not in columns:
                db.execute("ALTER TABLE skill_candidates ADD COLUMN target_id TEXT NOT NULL DEFAULT ''")
            db.execute("""CREATE TABLE IF NOT EXISTS skill_candidate_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT, candidate_id TEXT NOT NULL,
                state TEXT NOT NULL, actor_id TEXT NOT NULL, actor_kind TEXT NOT NULL,
                evidence_ref TEXT, test_suite_id TEXT, result_digest TEXT, created_at TEXT NOT NULL)""")
            for table in ("skill_candidates", "skill_candidate_events"):
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_update BEFORE UPDATE ON {table}
                    BEGIN SELECT RAISE(ABORT,'{table} is append-only'); END""")
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_delete BEFORE DELETE ON {table}
                    BEGIN SELECT RAISE(ABORT,'{table} is append-only'); END""")

    def _owner(self, token: str):
        try:
            identity = self.owner_sessions.verify(token)
        except Exception as exc:
            raise SkillCandidateDenied("A valid FGT Owner session is required") from exc
        if identity.owner_id != "FGT":
            raise SkillCandidateDenied("Only constitutional Owner FGT may administer candidate records")
        return identity

    def _agent(self, token: str, *, _connection: sqlite3.Connection | None = None):
        try:
            data, principal = self.runtime_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise SkillCandidateDenied("A valid runtime agent session is required") from exc
        return data, principal

    def _state(self, db: sqlite3.Connection, candidate_id: str) -> str | None:
        row = db.execute("""SELECT state FROM skill_candidate_events
            WHERE candidate_id=? ORDER BY event_id DESC LIMIT 1""", (candidate_id,)).fetchone()
        return row[0] if row else None

    def propose(self, *, agent_token: str, candidate_id: str, content: dict[str, Any],
                rationale: str, risk_class: str, evidence_refs: list[str],
                skill_id: str | None = None, candidate_kind: str = "SKILL",
                target_id: str | None = None, parent_candidate_id: str | None = None,
                rollback_candidate_id: str | None = None) -> dict[str, Any]:
        claims, author = self._agent(agent_token)
        if not all(isinstance(value, str) and value.strip() and len(value) <= 256
                   for value in (candidate_id, rationale, risk_class)):
            raise ValueError("Candidate identity, rationale and risk class are required and bounded")
        if skill_id is not None and (
            not isinstance(skill_id,str) or not skill_id.strip() or len(skill_id)>256
        ):
            raise ValueError("skill_id must be null or a bounded non-empty identifier")
        if risk_class not in {"R0", "R1", "R2", "R3", "R4", "R5"}:
            raise ValueError("risk_class must be one of R0..R5")
        if candidate_kind not in {"SKILL","PROFILE","PROMPT","WORKFLOW"}:
            raise ValueError("candidate_kind must be SKILL, PROFILE, PROMPT or WORKFLOW")
        target=target_id or skill_id
        if not isinstance(target,str) or not target.strip() or len(target)>256:
            raise ValueError("A bounded target_id is required")
        if candidate_kind=="SKILL":
            if not skill_id or skill_id not in author.skills or target!=skill_id:
                raise SkillCandidateDenied("Agent may revise only a skill assigned to their principal")
        elif candidate_kind=="PROFILE":
            if target!=author.agent_id or "profile-author" not in author.skills:
                raise SkillCandidateDenied("Profile proposals require profile-author scope and may target only the author's profile")
        elif candidate_kind=="PROMPT":
            if "prompt-engineering" not in author.skills:
                raise SkillCandidateDenied("Prompt proposals require prompt-engineering scope")
        elif candidate_kind=="WORKFLOW":
            if "workflow-design" not in author.skills:
                raise SkillCandidateDenied("Workflow proposals require workflow-design scope")
        if not isinstance(content, dict) or not content:
            raise ValueError("Candidate content must be a non-empty object")
        _check_non_sensitive(content)
        if candidate_kind=="PROFILE":
            allowed_profile_fields={"display_name","description","bio","personality",
                "strengths","weaknesses","interests","communication_style","goals"}
            if not set(content).issubset(allowed_profile_fields):
                raise ValueError("Profile candidates may change descriptive fields only")
        encoded = canonical_json(content).encode("utf-8")
        if len(encoded) > 200_000:
            raise ValueError("Skill candidate exceeds 200 KiB")
        if not isinstance(evidence_refs, list) or not 1 <= len(evidence_refs) <= 30:
            raise ValueError("One to 30 evidence references are required")
        if any(not isinstance(ref, str) or not ref.strip() or len(ref) > 512 for ref in evidence_refs):
            raise ValueError("Evidence references must be bounded non-empty strings")
        if len(set(evidence_refs)) != len(evidence_refs):
            raise ValueError("Evidence references must be unique")
        with closing(sqlite3.connect(self.database)) as db, db:
            for related_id in (parent_candidate_id, rollback_candidate_id):
                if related_id:
                    row = db.execute("SELECT candidate_kind,COALESCE(NULLIF(target_id,''),skill_id) FROM skill_candidates WHERE candidate_id=?",
                        (related_id,)).fetchone()
                    if row is None or row != (candidate_kind,target):
                        raise SkillCandidateDenied("Parent and rollback candidates must target the same candidate family and entity")
        artifact_ref, artifact_hash = self.artifact_store.put(content)
        if not _HASH.fullmatch(artifact_hash):
            raise RuntimeError("ArtifactStore returned an invalid candidate digest")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            transaction_claims, transaction_author = self._agent(agent_token, _connection=db)
            if (transaction_claims.get("nonce") != claims.get("nonce")
                    or transaction_author.agent_id != author.agent_id
                    or transaction_author.runtime_version != author.runtime_version):
                raise SkillCandidateDenied("Author runtime session changed or was revoked before candidate commit")
            author = transaction_author
            db.execute("""INSERT INTO skill_candidates
                (candidate_id,skill_id,author_agent_id,parent_candidate_id,rollback_candidate_id,
                 artifact_ref,artifact_hash,rationale,risk_class,evidence_json,created_at,candidate_kind,target_id)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (candidate_id,skill_id or target,author.agent_id,parent_candidate_id,rollback_candidate_id,
                 artifact_ref,artifact_hash,rationale,risk_class,canonical_json(evidence_refs),now,
                 candidate_kind,target))
            db.execute("""INSERT INTO skill_candidate_events
                (candidate_id,state,actor_id,actor_kind,evidence_ref,test_suite_id,result_digest,created_at)
                VALUES(?,?,?,?,?,?,?,?)""",
                (candidate_id,"PROPOSED",author.agent_id,"AGENT",None,None,None,now))
            self.ledger.append_in_transaction(db, actor_id=author.agent_id,
                actor_version=author.runtime_version, domain="academy",
                event_type="skill.candidate.proposed", aggregate_id=candidate_id,
                correlation_id=candidate_id, payload={"skill_id":skill_id or target,
                    "candidate_kind":candidate_kind,"target_id":target,
                    "artifact_ref":artifact_ref,"artifact_hash":artifact_hash,
                    "parent_candidate_id":parent_candidate_id,"risk_class":risk_class,
                    "evidence_count":len(evidence_refs),"promotion_performed":False})
        return {"candidate_id":candidate_id,"skill_id":skill_id or target,"candidate_kind":candidate_kind,
            "target_id":target,"author_agent_id":author.agent_id,
            "artifact_ref":artifact_ref,"artifact_hash":artifact_hash,"state":"PROPOSED",
            "promotion_performed":False,"capabilities_changed":False}

    def report_evaluation(self, *, reviewer_token: str, candidate_id: str,
                          evaluation_ref: str, test_suite_id: str,
                          result_digest: str, security_review_ref: str) -> dict[str, Any]:
        claims, reviewer = self._agent(reviewer_token)
        if not all(isinstance(value, str) and value.strip() and len(value) <= 512
                   for value in (evaluation_ref,test_suite_id,security_review_ref)):
            raise ValueError("Evaluation and security-review evidence references are required")
        if not isinstance(result_digest,str) or not _HASH.fullmatch(result_digest):
            raise ValueError("A SHA-256 evaluation result digest is required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            transaction_claims, transaction_reviewer = self._agent(reviewer_token, _connection=db)
            if (transaction_claims.get("nonce") != claims.get("nonce")
                    or transaction_reviewer.agent_id != reviewer.agent_id
                    or transaction_reviewer.runtime_version != reviewer.runtime_version):
                raise SkillCandidateDenied("Reviewer runtime session changed or was revoked before evaluation commit")
            reviewer = transaction_reviewer
            row = db.execute("SELECT author_agent_id,skill_id FROM skill_candidates WHERE candidate_id=?",
                (candidate_id,)).fetchone()
            if row is None:
                raise KeyError(candidate_id)
            if row[0] == reviewer.agent_id:
                raise SkillCandidateDenied("Candidate authors cannot review their own work")
            if self._state(db,candidate_id) != "PROPOSED":
                raise SkillCandidateDenied("Only a proposed candidate can receive an initial evaluation report")
            now = utc_now()
            db.execute("""INSERT INTO skill_candidate_events
                (candidate_id,state,actor_id,actor_kind,evidence_ref,test_suite_id,result_digest,created_at)
                VALUES(?,?,?,?,?,?,?,?)""",
                (candidate_id,"EVALUATION_REPORTED_UNVERIFIED",reviewer.agent_id,"AGENT",
                 evaluation_ref,test_suite_id,result_digest,now))
            self.ledger.append_in_transaction(db, actor_id=reviewer.agent_id,
                actor_version=reviewer.runtime_version, domain="academy",
                event_type="skill.candidate.evaluation_reported", aggregate_id=candidate_id,
                correlation_id=candidate_id, payload={"evaluation_ref":evaluation_ref,
                    "test_suite_id":test_suite_id,"result_digest":result_digest,
                    "security_review_ref":security_review_ref,
                    "verification_state":"UNVERIFIED","promotion_performed":False})
        return {"candidate_id":candidate_id,"state":"EVALUATION_REPORTED_UNVERIFIED",
            "verification_state":"UNVERIFIED","owner_approval_allowed":False,
            "promotion_performed":False}

    def get(self, *, owner_token: str, candidate_id: str) -> dict[str, Any]:
        self._owner(owner_token)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM skill_candidates WHERE candidate_id=?",
                (candidate_id,)).fetchone()
            events = db.execute("""SELECT state,actor_id,actor_kind,evidence_ref,test_suite_id,
                result_digest,created_at FROM skill_candidate_events
                WHERE candidate_id=? ORDER BY event_id""",(candidate_id,)).fetchall()
        if row is None:
            raise KeyError(candidate_id)
        content = self.artifact_store.get(row["artifact_ref"])
        digest = hashlib.sha256(canonical_json(content).encode("utf-8")).hexdigest()
        if digest != row["artifact_hash"]:
            raise RuntimeError("Skill candidate artifact integrity verification failed")
        return {**dict(row),"target_id":row["target_id"] or row["skill_id"],
            "evidence_refs":json.loads(row["evidence_json"]),
            "evidence_json":None,"content":content,
            "state":events[-1]["state"] if events else "UNKNOWN",
            "events":[dict(event) for event in events],
            "activation_allowed":False,"promotion_allowed":False}

    def list_candidates(self, *, owner_token: str, limit: int = 100) -> list[dict[str, Any]]:
        self._owner(owner_token)
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise ValueError("limit must be between 1 and 200")
        with closing(sqlite3.connect(self.database)) as db, db:
            rows = db.execute("""SELECT c.candidate_id,c.skill_id,c.author_agent_id,c.parent_candidate_id,
                c.rollback_candidate_id,c.artifact_ref,c.artifact_hash,c.risk_class,c.created_at,e.state,
                c.candidate_kind,COALESCE(NULLIF(c.target_id,''),c.skill_id)
                FROM skill_candidates c JOIN skill_candidate_events e
                ON e.event_id=(SELECT MAX(e2.event_id) FROM skill_candidate_events e2
                    WHERE e2.candidate_id=c.candidate_id)
                ORDER BY c.created_at DESC LIMIT ?""",(limit,)).fetchall()
        keys=("candidate_id","skill_id","author_agent_id","parent_candidate_id","rollback_candidate_id",
              "artifact_ref","artifact_hash","risk_class","created_at","state","candidate_kind","target_id")
        return [dict(zip(keys,row)) for row in rows]

    def summary(self, *, owner_token: str) -> dict[str, int]:
        self._owner(owner_token)
        with closing(sqlite3.connect(self.database)) as db, db:
            counts=db.execute("""SELECT e.state,COUNT(*) FROM skill_candidate_events e
                JOIN (SELECT candidate_id,MAX(event_id) event_id FROM skill_candidate_events GROUP BY candidate_id) latest
                ON latest.event_id=e.event_id GROUP BY e.state""").fetchall()
        result={state:count for state,count in counts}
        return {"candidates":sum(result.values()),"proposed":result.get("PROPOSED",0),
            "evaluation_reported_unverified":result.get("EVALUATION_REPORTED_UNVERIFIED",0),
            "promoted":0,"activated":0}
