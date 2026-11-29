"""Evidence-first contribution ledger. It records review outcomes; it never pays rewards."""
from __future__ import annotations

import hashlib
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


class ContributionError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _digest(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ContributionError("Evidence and rationale must be lowercase SHA-256 digests")
    return value


class ContributionLedger:
    """Local evidence ledger with independent reviews and Owner approval; no settlement API."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("A file-backed database is required")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        return db

    def _initialize(self):
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS contributions (
                    contribution_id TEXT PRIMARY KEY,
                    contributor_id TEXT NOT NULL,
                    workstream TEXT NOT NULL,
                    description TEXT NOT NULL,
                    evidence_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN
                      ('SUBMITTED','UNDER_REVIEW','OWNER_REVIEW','OWNER_APPROVED','REJECTED')),
                    submitted_at TEXT NOT NULL,
                    owner_approval_ref TEXT
                );
                CREATE TABLE IF NOT EXISTS contribution_reviews (
                    review_id TEXT PRIMARY KEY,
                    contribution_id TEXT NOT NULL REFERENCES contributions(contribution_id),
                    reviewer_id TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('ACCEPT','REJECT')),
                    rationale_sha256 TEXT NOT NULL,
                    reviewed_at TEXT NOT NULL,
                    UNIQUE(contribution_id, reviewer_id)
                );
                CREATE TABLE IF NOT EXISTS contribution_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    contribution_id TEXT NOT NULL REFERENCES contributions(contribution_id),
                    actor_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS contribution_events_no_update
                BEFORE UPDATE ON contribution_events BEGIN
                  SELECT RAISE(ABORT,'contribution events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS contribution_events_no_delete
                BEFORE DELETE ON contribution_events BEGIN
                  SELECT RAISE(ABORT,'contribution events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS contribution_reviews_no_update
                BEFORE UPDATE ON contribution_reviews BEGIN
                  SELECT RAISE(ABORT,'reviews are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS contribution_reviews_no_delete
                BEFORE DELETE ON contribution_reviews BEGIN
                  SELECT RAISE(ABORT,'reviews are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS contribution_identity_immutable
                BEFORE UPDATE OF contributor_id,workstream,description,evidence_sha256,submitted_at
                ON contributions BEGIN
                  SELECT RAISE(ABORT,'submitted contribution identity is immutable'); END;
            """)

    def _event(self, db, contribution_id: str, actor_id: str, event_type: str, payload: str):
        db.execute(
            "INSERT INTO contribution_events "
            "(contribution_id,actor_id,event_type,payload_sha256,created_at) VALUES (?,?,?,?,?)",
            (contribution_id, actor_id, event_type, payload, _now()),
        )

    def submit(self, *, contributor_id: str, workstream: str, description: str,
               evidence_sha256: str) -> str:
        contributor = str(contributor_id).strip()
        stream = str(workstream).strip()
        detail = str(description).strip()
        digest = _digest(evidence_sha256)
        if not contributor or len(contributor) > 160 or not stream or len(stream) > 100:
            raise ContributionError("Contributor and bounded workstream are required")
        if not detail or len(detail) > 1000:
            raise ContributionError("A bounded contribution description is required")
        contribution_id = str(uuid.uuid4())
        payload = hashlib.sha256(
            f"{contributor}|{stream}|{detail}|{digest}".encode()
        ).hexdigest()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "INSERT INTO contributions VALUES (?,?,?,?,?,'SUBMITTED',?,NULL)",
                (contribution_id, contributor, stream, detail, digest, _now()),
            )
            self._event(db, contribution_id, contributor, "SUBMITTED", payload)
        return contribution_id

    def review(self, contribution_id: str, *, reviewer_id: str, decision: str,
               rationale_sha256: str) -> str:
        reviewer = str(reviewer_id).strip()
        choice = str(decision).upper()
        rationale = _digest(rationale_sha256)
        if not reviewer or len(reviewer) > 160 or choice not in {"ACCEPT", "REJECT"}:
            raise ContributionError("Reviewer and ACCEPT/REJECT decision are required")
        review_id = str(uuid.uuid4())
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            contribution = db.execute(
                "SELECT * FROM contributions WHERE contribution_id=?", (contribution_id,)
            ).fetchone()
            if contribution is None:
                raise ContributionError("Unknown contribution")
            if contribution["status"] not in {"SUBMITTED", "UNDER_REVIEW"}:
                raise ContributionError("Contribution is not open for review")
            if reviewer == contribution["contributor_id"]:
                raise ContributionError("Contributors cannot review their own work")
            db.execute(
                "INSERT INTO contribution_reviews VALUES (?,?,?,?,?,?)",
                (review_id, contribution_id, reviewer, choice, rationale, _now()),
            )
            if choice == "REJECT":
                status = "REJECTED"
            else:
                accepted = db.execute(
                    "SELECT COUNT(*) FROM contribution_reviews "
                    "WHERE contribution_id=? AND decision='ACCEPT'",
                    (contribution_id,),
                ).fetchone()[0]
                status = "OWNER_REVIEW" if accepted >= 2 else "UNDER_REVIEW"
            db.execute(
                "UPDATE contributions SET status=? WHERE contribution_id=?",
                (status, contribution_id),
            )
            event_payload = hashlib.sha256(
                f"{reviewer}|{choice}|{rationale}".encode()
            ).hexdigest()
            self._event(db, contribution_id, reviewer, f"REVIEW_{choice}", event_payload)
        return review_id

    def owner_approve(self, contribution_id: str, *, owner_id: str,
                      approval_reference: str) -> None:
        owner = str(owner_id).strip()
        reference = str(approval_reference).strip()
        if not owner or not reference or len(reference) > 300:
            raise ContributionError("Owner identity and bounded approval reference are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            contribution = db.execute(
                "SELECT * FROM contributions WHERE contribution_id=?", (contribution_id,)
            ).fetchone()
            if contribution is None or contribution["status"] != "OWNER_REVIEW":
                raise ContributionError("Two independent positive reviews are required first")
            reviewers = {
                row[0] for row in db.execute(
                    "SELECT reviewer_id FROM contribution_reviews WHERE contribution_id=?",
                    (contribution_id,),
                ).fetchall()
            }
            if owner == contribution["contributor_id"] or owner in reviewers:
                raise ContributionError(
                    "Owner approval must be independent of contributor and reviewers"
                )
            approval_hash = hashlib.sha256(reference.encode()).hexdigest()
            db.execute(
                "UPDATE contributions SET status='OWNER_APPROVED',owner_approval_ref=? "
                "WHERE contribution_id=?",
                (reference, contribution_id),
            )
            self._event(db, contribution_id, owner, "OWNER_APPROVED", approval_hash)

    def get(self, contribution_id: str) -> dict:
        with self._connect() as db:
            item = db.execute(
                "SELECT * FROM contributions WHERE contribution_id=?", (contribution_id,)
            ).fetchone()
            if item is None:
                raise ContributionError("Unknown contribution")
            reviews = db.execute(
                "SELECT reviewer_id,decision,rationale_sha256,reviewed_at "
                "FROM contribution_reviews WHERE contribution_id=? ORDER BY reviewed_at",
                (contribution_id,),
            ).fetchall()
            events = db.execute(
                "SELECT actor_id,event_type,payload_sha256,created_at "
                "FROM contribution_events WHERE contribution_id=? ORDER BY event_id",
                (contribution_id,),
            ).fetchall()
        result = dict(item)
        result["reviews"] = [dict(row) for row in reviews]
        result["events"] = [dict(row) for row in events]
        return result
