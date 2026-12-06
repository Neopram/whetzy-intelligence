"""Knowledge Academy primitives: source provenance, mentoring and skill evidence.

This module deliberately does not fetch URLs or execute PDF parsers. Network retrieval,
PDF parsing, OCR and model calls belong in isolated adapters that must authenticate,
enforce allowlists, scan content and pass policy checks before calling these services.
The registry stores provenance and review state; it is not a license oracle.
"""
from __future__ import annotations
from contextlib import closing

import ipaddress
import json
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

from .ledger import EventLedger, utc_now


def _required(value: str, name: str) -> str:
    """Reject blank identifiers and labels before persistence."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")
    return value.strip()


def _public_http_url(value: str) -> str:
    """Reject obviously unsafe URL forms; the fetch adapter must also defend against DNS rebinding."""
    value = _required(value, "source_url")
    parsed = urlsplit(value)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme not in {"https", "http"} or not host or parsed.username or parsed.password:
        raise ValueError("Source URL must be an HTTP(S) URL without embedded credentials")
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".localhost", ".local", ".internal")):
        raise ValueError("Local and internal network targets are not allowed")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and (address.is_private or address.is_loopback or address.is_link_local
                                or address.is_reserved or address.is_multicast or address.is_unspecified):
        raise ValueError("Non-public IP targets are not allowed")
    # The fetch proxy must resolve DNS itself, re-check every redirect and pin public
    # destination IPs; this preflight alone cannot prevent DNS rebinding.
    return value


class KnowledgeRegistry:
    """Register source metadata and promote reviewed sources into department libraries."""

    def __init__(self, database: str | Path, ledger: EventLedger):
        self.database = str(database)
        self.ledger = ledger
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("KnowledgeRegistry and EventLedger must share one database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS knowledge_sources(
                source_id TEXT PRIMARY KEY, url TEXT NOT NULL, title TEXT NOT NULL,
                publisher TEXT NOT NULL, source_kind TEXT NOT NULL, compartment TEXT NOT NULL,
                published_at TEXT, retrieved_at TEXT NOT NULL, sha256 TEXT NOT NULL,
                page_count INTEGER, license_status TEXT NOT NULL, terms_reviewed INTEGER NOT NULL,
                security_scanned INTEGER NOT NULL, redistribution_allowed INTEGER NOT NULL,
                status TEXT NOT NULL, metadata_json TEXT NOT NULL, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS mentorship_assignments(
                assignment_id TEXT PRIMARY KEY, learner_id TEXT NOT NULL, mentor_id TEXT NOT NULL,
                department TEXT NOT NULL, goal TEXT NOT NULL, mentor_evidence_ref TEXT NOT NULL,
                clearance_compatible INTEGER NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS skill_assessments(
                assessment_id TEXT PRIMARY KEY, learner_id TEXT NOT NULL, skill_id TEXT NOT NULL,
                evaluator_id TEXT NOT NULL, rubric_version TEXT NOT NULL, score REAL NOT NULL,
                sample_size INTEGER NOT NULL, evidence_ref TEXT NOT NULL, runtime_version TEXT NOT NULL,
                created_at TEXT NOT NULL)""")

    def latest_assessment_in_transaction(self, db: sqlite3.Connection, *,
                                         learner_id: str, skill_id: str,
                                         runtime_version: str,
                                         minimum_score: float = 0.8,
                                         minimum_sample_size: int = 3) -> dict | None:
        """Return the latest currently valid skill assessment in a caller-owned transaction.

        The caller must authenticate/authorize its operation on this same connection.
        This method only reads the canonical projection and never grants runtime access.
        """
        if not db.in_transaction:
            raise ValueError("Skill evidence read requires an active caller-owned transaction")
        actual_database = db.execute("PRAGMA database_list").fetchone()[2]
        if not actual_database or Path(actual_database).resolve() != Path(self.database).resolve():
            raise ValueError("Skill evidence read must use the KnowledgeRegistry canonical database")
        learner_id = _required(learner_id, "learner_id")
        skill_id = _required(skill_id, "skill_id")
        runtime_version = _required(runtime_version, "runtime_version")
        if (isinstance(minimum_score, bool) or not isinstance(minimum_score, (int, float))
                or not 0 <= minimum_score <= 1):
            raise ValueError("minimum_score must be between zero and one")
        if (isinstance(minimum_sample_size, bool) or not isinstance(minimum_sample_size, int)
                or minimum_sample_size < 1):
            raise ValueError("minimum_sample_size must be positive")
        table = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='skill_assessments'"
        ).fetchone()
        if table is None:
            raise RuntimeError("Canonical skill_assessments table is not provisioned")
        row = db.execute("""SELECT assessment_id,evaluator_id,rubric_version,score,
                sample_size,evidence_ref,runtime_version,created_at
            FROM skill_assessments WHERE learner_id=? AND skill_id=?
            ORDER BY created_at DESC,assessment_id DESC LIMIT 1""",
            (learner_id, skill_id)).fetchone()
        if row is None:
            return None
        assessment_id, evaluator_id, rubric_version, score, sample_size, evidence_ref, \
            assessed_runtime, created_at = row
        if (evaluator_id == learner_id or assessed_runtime != runtime_version
                or not isinstance(rubric_version, str) or not rubric_version.strip()
                or not isinstance(evidence_ref, str) or not evidence_ref.strip()
                or isinstance(score, bool) or not isinstance(score, (int, float))
                or float(score) < float(minimum_score)
                or isinstance(sample_size, bool) or not isinstance(sample_size, int)
                or sample_size < minimum_sample_size):
            return None
        # A later explicit Career stale event invalidates this evidence until a new
        # assessment is persisted. Revalidation must not be inferred from rank/title.
        stale_events = db.execute("""SELECT timestamp_utc,payload_json FROM ledger_events
            WHERE aggregate_id=? AND event_type='career.skill.staled'
            ORDER BY event_id DESC""", (learner_id,))
        for stale_timestamp, payload_json in stale_events:
            try:
                payload = json.loads(payload_json)
            except (TypeError, ValueError):
                # Any malformed invalidation event for this learner makes the
                # evidence state ambiguous; fail closed rather than skip it.
                return None
            if not isinstance(payload, dict):
                return None
            if payload.get("skill_id") == skill_id and stale_timestamp > created_at:
                return None
        return {
            "assessment_id": assessment_id,
            "learner_id": learner_id,
            "skill_id": skill_id,
            "evaluator_id": evaluator_id,
            "rubric_version": rubric_version,
            "score": float(score),
            "sample_size": sample_size,
            "evidence_ref": evidence_ref,
            "runtime_version": assessed_runtime,
            "created_at": created_at,
        }

    def register_source(self, *, source_id: str, url: str, title: str, publisher: str,
                        source_kind: str, compartment: str, sha256: str,
                        retrieved_at: str | None = None, published_at: str | None = None,
                        page_count: int | None = None, license_status: str = "UNKNOWN",
                        terms_reviewed: bool = False, security_scanned: bool = False,
                        redistribution_allowed: bool = False, metadata: dict | None = None,
                        actor_id: str = "WI") -> dict:
        """Register a source in quarantine; registration never fetches or trusts its content."""
        source_id = _required(source_id, "source_id")
        url = _public_http_url(url)
        for value, name in ((title, "title"), (publisher, "publisher"),
                            (source_kind, "source_kind"), (compartment, "compartment"),
                            (actor_id, "actor_id")):
            _required(value, name)
        if not isinstance(sha256, str) or len(sha256) != 64 or any(ch not in "0123456789abcdefABCDEF" for ch in sha256):
            raise ValueError("sha256 must be a 64-character hexadecimal digest")
        if page_count is not None and (isinstance(page_count, bool) or not isinstance(page_count, int) or page_count < 1):
            raise ValueError("page_count must be a positive integer when supplied")
        if not isinstance(terms_reviewed, bool) or not isinstance(security_scanned, bool) or not isinstance(redistribution_allowed, bool):
            raise ValueError("Review and redistribution flags must be booleans")
        if license_status not in {"UNKNOWN", "VERIFIED", "RESTRICTED", "PROHIBITED"}:
            raise ValueError("Invalid license_status")
        if not isinstance(metadata or {}, dict):
            raise ValueError("metadata must be an object")
        status = "QUARANTINE"
        created_at = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO knowledge_sources VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (source_id, url, title, publisher, source_kind, compartment, published_at,
                 retrieved_at or created_at, sha256.lower(), page_count, license_status,
                 int(terms_reviewed), int(security_scanned), int(redistribution_allowed),
                 status, json.dumps(metadata or {}, sort_keys=True), created_at))
            self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="knowledge-v1",
                domain=compartment, event_type="knowledge.source_registered",
                aggregate_id=source_id, correlation_id=source_id,
                payload={"url": url, "title": title, "publisher": publisher, "source_kind": source_kind,
                         "sha256": sha256.lower(), "status": status})
        return self.get_source(source_id)

    def review_source(self, *, source_id: str, reviewer_id: str, decision: str,
                      license_evidence_ref: str, security_evidence_ref: str,
                      terms_reviewed: bool, security_scanned: bool,
                      redistribution_allowed: bool = False) -> dict:
        """Approve retrieval use only after explicit terms, license and security evidence."""
        reviewer_id = _required(reviewer_id, "reviewer_id")
        license_evidence_ref = _required(license_evidence_ref, "license_evidence_ref")
        security_evidence_ref = _required(security_evidence_ref, "security_evidence_ref")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("source_id is required")
        if not isinstance(terms_reviewed, bool) or not isinstance(security_scanned, bool) or not isinstance(redistribution_allowed, bool):
            raise ValueError("Review and redistribution flags must be booleans")
        if decision not in {"APPROVE_INTERNAL_RETRIEVAL", "RESTRICT", "REJECT"}:
            raise ValueError("Invalid source review decision")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT compartment,license_status FROM knowledge_sources WHERE source_id=?",
                             (source_id,)).fetchone()
            if row is None:
                raise KeyError(source_id)
            if decision == "APPROVE_INTERNAL_RETRIEVAL":
                if row[1] != "VERIFIED" or not terms_reviewed or not security_scanned:
                    raise PermissionError("Verified license, terms review and security scan are required")
                status = "APPROVED_INTERNAL"
            elif decision == "RESTRICT":
                status = "RESTRICTED"
            else:
                status = "REJECTED"
            db.execute("""UPDATE knowledge_sources SET status=?, terms_reviewed=?,
                security_scanned=?, redistribution_allowed=? WHERE source_id=?""",
                (status, int(terms_reviewed), int(security_scanned),
                 int(redistribution_allowed), source_id))
            self.ledger.append_in_transaction(db, actor_id=reviewer_id, actor_version="knowledge-v1",
                domain=row[0], event_type="knowledge.source_reviewed",
                aggregate_id=source_id, correlation_id=source_id,
                payload={"decision": decision, "status": status,
                         "license_evidence_ref": license_evidence_ref,
                         "security_evidence_ref": security_evidence_ref,
                         "redistribution_allowed": bool(redistribution_allowed)})
        return self.get_source(source_id)

    def get_source(self, source_id: str) -> dict:
        """Return source metadata without downloading or exposing document contents."""
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM knowledge_sources WHERE source_id=?", (source_id,)).fetchone()
        if row is None:
            raise KeyError(source_id)
        result = dict(row)
        result["metadata"] = json.loads(result.pop("metadata_json"))
        return result

    def assign_mentor_in_transaction(self, db: sqlite3.Connection, *, assignment_id: str,
                                      learner_id: str, mentor_id: str, department: str,
                                      goal: str, mentor_evidence_ref: str,
                                      clearance_compatible: bool, mentor_evidence_verified: bool,
                                      actor_id: str) -> dict:
        """Write mentorship projection and ledger event in a caller-owned transaction."""
        if not db.in_transaction:
            raise ValueError("KnowledgeRegistry requires an active caller-owned transaction")
        actual_database = db.execute("PRAGMA database_list").fetchone()[2]
        if not actual_database or Path(actual_database).resolve() != Path(self.database).resolve():
            raise ValueError("KnowledgeRegistry and caller transaction must share one database")
        values = [_required(v, n) for v, n in (
            (assignment_id, "assignment_id"), (learner_id, "learner_id"),
            (mentor_id, "mentor_id"), (department, "department"), (goal, "goal"),
            (mentor_evidence_ref, "mentor_evidence_ref"), (actor_id, "actor_id"))]
        if learner_id == mentor_id:
            raise ValueError("An agent cannot mentor itself")
        if not isinstance(clearance_compatible, bool):
            raise ValueError("clearance_compatible must be a boolean policy result")
        if not clearance_compatible:
            raise PermissionError("Mentor and learner compartments are not compatible")
        if not isinstance(mentor_evidence_verified, bool):
            raise ValueError("mentor_evidence_verified must be a boolean assessment result")
        if not mentor_evidence_verified:
            raise PermissionError("Mentor capability must be independently verified before assignment")
        created_at = utc_now()
        db.execute("INSERT INTO mentorship_assignments VALUES(?,?,?,?,?,?,?,'ACTIVE',?)",
                   (values[0], values[1], values[2], values[3], values[4], values[5], 1, created_at))
        self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="knowledge-v1",
            domain=department, event_type="mentorship.assigned", aggregate_id=assignment_id,
            correlation_id=assignment_id,
            payload={"learner_id": learner_id, "mentor_id": mentor_id, "goal": goal,
                     "mentor_evidence_ref": mentor_evidence_ref})
        return {"assignment_id": assignment_id, "learner_id": learner_id, "mentor_id": mentor_id,
                "department": department, "goal": goal, "status": "ACTIVE"}

    def assign_mentor(self, *, assignment_id: str, learner_id: str, mentor_id: str,
                      department: str, goal: str, mentor_evidence_ref: str,
                      clearance_compatible: bool, mentor_evidence_verified: bool,
                      actor_id: str) -> dict:
        """Standalone atomic write for trusted internal callers."""
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            return self.assign_mentor_in_transaction(db, assignment_id=assignment_id,
                learner_id=learner_id, mentor_id=mentor_id, department=department, goal=goal,
                mentor_evidence_ref=mentor_evidence_ref, clearance_compatible=clearance_compatible,
                mentor_evidence_verified=mentor_evidence_verified, actor_id=actor_id)

    def record_assessment_in_transaction(self, db: sqlite3.Connection, *, assessment_id: str,
                                          learner_id: str, skill_id: str, evaluator_id: str,
                                          rubric_version: str, score: float, sample_size: int,
                                          evidence_ref: str, runtime_version: str,
                                          actor_id: str) -> dict:
        """Write the skill projection and its ledger event in a caller-owned transaction."""
        if not db.in_transaction:
            raise ValueError("KnowledgeRegistry requires an active caller-owned transaction")
        actual_database = db.execute("PRAGMA database_list").fetchone()[2]
        if not actual_database or Path(actual_database).resolve() != Path(self.database).resolve():
            raise ValueError("KnowledgeRegistry and caller transaction must share one database")
        for value, name in ((assessment_id, "assessment_id"), (learner_id, "learner_id"),
                            (skill_id, "skill_id"), (evaluator_id, "evaluator_id"),
                            (rubric_version, "rubric_version"), (evidence_ref, "evidence_ref"),
                            (runtime_version, "runtime_version"), (actor_id, "actor_id")):
            _required(value, name)
        if evaluator_id == learner_id:
            raise PermissionError("Self-certification is prohibited")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1:
            raise ValueError("score must be a number between 0 and 1")
        if isinstance(sample_size, bool) or not isinstance(sample_size, int) or sample_size < 1:
            raise ValueError("sample_size must be a positive integer")
        created_at = utc_now()
        db.execute("INSERT INTO skill_assessments VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (assessment_id, learner_id, skill_id, evaluator_id, rubric_version,
                    float(score), sample_size, evidence_ref, runtime_version, created_at))
        self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="knowledge-v1",
            domain="ACADEMY", event_type="academy.skill_assessed", aggregate_id=learner_id,
            correlation_id=assessment_id,
            payload={"skill_id": skill_id, "evaluator_id": evaluator_id,
                     "rubric_version": rubric_version, "score": float(score),
                     "sample_size": sample_size, "evidence_ref": evidence_ref,
                     "runtime_version": runtime_version})
        return {"assessment_id": assessment_id, "learner_id": learner_id, "skill_id": skill_id,
                "score": float(score), "sample_size": sample_size, "evaluator_id": evaluator_id}

    def record_assessment(self, *, assessment_id: str, learner_id: str, skill_id: str,
                          evaluator_id: str, rubric_version: str, score: float,
                          sample_size: int, evidence_ref: str, runtime_version: str,
                          actor_id: str) -> dict:
        """Standalone atomic write for trusted internal callers."""
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            return self.record_assessment_in_transaction(db, assessment_id=assessment_id,
                learner_id=learner_id, skill_id=skill_id, evaluator_id=evaluator_id,
                rubric_version=rubric_version, score=score, sample_size=sample_size,
                evidence_ref=evidence_ref, runtime_version=runtime_version, actor_id=actor_id)
