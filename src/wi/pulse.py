"""Institutional Pulse: structured feedback for agents, teams, leadership and FGT.

Surveys are governance evidence, not elections, permission grants or claims about
agent sentience. Authentication and respondent eligibility must be enforced by the
calling API before these methods are exposed.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from .ledger import EventLedger, utc_now


SUBJECT_TYPES = {"agent", "team", "department", "chamber", "hierarchy", "mission", "wi_director", "owner_interface"}
SENTIMENTS = {"POSITIVE", "NEGATIVE", "IMPROVEMENT", "MIXED", "ABSTAIN"}


class InstitutionalPulse:
    """Create surveys and retain auditable feedback with sample-size-aware summaries."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str = "FGT"):
        if not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(Path(database).resolve())
        self.ledger = ledger
        if Path(self.database).resolve() != Path(self.ledger.database).resolve():
            raise ValueError("InstitutionalPulse and EventLedger must share one canonical database")
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS pulse_surveys(
                survey_id TEXT PRIMARY KEY, subject_type TEXT NOT NULL, subject_id TEXT NOT NULL,
                created_by TEXT NOT NULL, question TEXT NOT NULL, purpose TEXT NOT NULL,
                audience TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL,
                closes_at TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS pulse_responses(
                survey_id TEXT NOT NULL REFERENCES pulse_surveys(survey_id),
                respondent_id TEXT NOT NULL, sentiment TEXT NOT NULL, score INTEGER,
                feedback TEXT NOT NULL, evidence_refs_json TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY(survey_id,respondent_id))""")

    def create_survey(self, *, survey_id: str, subject_type: str, subject_id: str,
                      created_by: str, question: str, purpose: str, audience: str,
                      closes_at: str | None = None) -> dict:
        """Create a bounded survey; only FGT may create owner-performance reviews."""
        required = (survey_id, subject_id, created_by, question, purpose, audience)
        if any(not isinstance(x, str) or not x.strip() for x in required):
            raise ValueError("Survey identifiers, question, purpose and audience are required")
        if subject_type not in SUBJECT_TYPES:
            raise ValueError("Unsupported survey subject_type")
        if subject_type == "owner_interface" and created_by != self.owner_id:
            raise PermissionError("Only FGT can authorize a survey of the owner interface")
        created_at = utc_now()
        if closes_at is not None:
            try:
                close_dt = datetime.fromisoformat(closes_at.replace("Z", "+00:00"))
            except (AttributeError, ValueError):
                raise ValueError("closes_at must be an ISO-8601 timestamp") from None
            if close_dt.tzinfo is None or close_dt <= datetime.now(timezone.utc):
                raise ValueError("closes_at must be a future timezone-aware timestamp")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("INSERT INTO pulse_surveys VALUES(?,?,?,?,?,?,?,'OPEN',?,?)",
                       (survey_id, subject_type, subject_id, created_by, question,
                        purpose, audience, created_at, closes_at))
            self.ledger.append_in_transaction(db, actor_id=created_by, actor_version="pulse-v1",
                domain="GOVERNANCE", event_type="pulse.survey_created", aggregate_id=survey_id,
                correlation_id=survey_id,
                payload={"subject_type": subject_type, "subject_id": subject_id,
                         "purpose": purpose, "audience": audience})
        return {"survey_id": survey_id, "subject_type": subject_type,
                "subject_id": subject_id, "status": "OPEN"}

    def respond(self, *, survey_id: str, respondent_id: str, sentiment: str,
                feedback: str, evidence_refs: list[str] | None = None,
                score: int | None = None) -> dict:
        """Record one response per respondent; negative and critical feedback is valid."""
        if not isinstance(respondent_id, str) or not respondent_id.strip():
            raise ValueError("respondent_id is required")
        if sentiment not in SENTIMENTS:
            raise ValueError("Invalid sentiment")
        if not isinstance(feedback, str) or not feedback.strip() or len(feedback) > 10000:
            raise ValueError("Feedback must contain 1-10000 characters")
        if score is not None and (isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5):
            raise ValueError("score must be an integer between 1 and 5")
        if len(feedback) > 2000:
            raise ValueError("feedback must be no longer than 2000 characters")
        refs = evidence_refs or []
        if any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise ValueError("Evidence references must be non-empty strings")
        with closing(sqlite3.connect(self.database)) as db, db:
            survey = db.execute("SELECT status,subject_type,closes_at FROM pulse_surveys WHERE survey_id=?",
                                (survey_id,)).fetchone()
            if survey is None:
                raise KeyError(survey_id)
            if survey[0] != "OPEN":
                raise ValueError("Survey is not open")
            if survey[2]:
                close_dt = datetime.fromisoformat(survey[2].replace("Z", "+00:00"))
                if datetime.now(timezone.utc) >= close_dt:
                    raise ValueError("Survey response window has expired")
            if survey[1] == "owner_interface" and sentiment == "ABSTAIN":
                pass
            db.execute("INSERT INTO pulse_responses VALUES(?,?,?,?,?,?,?)",
                       (survey_id, respondent_id, sentiment, score, feedback,
                        json.dumps(refs), utc_now()))
            self.ledger.append_in_transaction(db, actor_id=respondent_id, actor_version="pulse-v1",
                domain="GOVERNANCE", event_type="pulse.response_submitted",
                aggregate_id=survey_id, correlation_id=survey_id,
                payload={"sentiment": sentiment, "score": score, "evidence_refs": refs})
        return {"survey_id": survey_id, "respondent_id": respondent_id, "recorded": True}

    def close_survey(self, *, survey_id: str, actor_id: str) -> dict:
        """Close a survey without deleting its negative, positive or mixed responses."""
        with closing(sqlite3.connect(self.database)) as db, db:
            row = db.execute("SELECT created_by,status FROM pulse_surveys WHERE survey_id=?",
                             (survey_id,)).fetchone()
            if row is None:
                raise KeyError(survey_id)
            if row[1] != "OPEN":
                raise ValueError("Survey is already closed")
            if actor_id not in {self.owner_id, row[0]}:
                raise PermissionError("Only the survey creator or FGT may close it")
            db.execute("UPDATE pulse_surveys SET status='CLOSED' WHERE survey_id=?", (survey_id,))
            self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="pulse-v1",
                domain="GOVERNANCE", event_type="pulse.survey_closed",
                aggregate_id=survey_id, correlation_id=survey_id, payload={})
        return self.summary(survey_id)

    def summary(self, survey_id: str, *, minimum_sample: int = 3) -> dict:
        """Return counts and mean only when sample size meets the configured threshold."""
        if isinstance(minimum_sample, bool) or not isinstance(minimum_sample, int) or minimum_sample < 1:
            raise ValueError("minimum_sample must be a positive integer")
        with closing(sqlite3.connect(self.database)) as db, db:
            survey = db.execute("SELECT subject_type,subject_id,status FROM pulse_surveys WHERE survey_id=?",
                                (survey_id,)).fetchone()
            if survey is None:
                raise KeyError(survey_id)
            rows = db.execute("SELECT sentiment,score FROM pulse_responses WHERE survey_id=?",
                              (survey_id,)).fetchall()
        counts = {name: 0 for name in SENTIMENTS}
        scores = []
        for sentiment, score in rows:
            counts[sentiment] += 1
            if score is not None:
                scores.append(score)
        n = len(rows)
        return {"survey_id": survey_id, "subject_type": survey[0], "subject_id": survey[1],
                "status": survey[2], "response_count": n, "sentiment_counts": counts,
                "mean_score": (sum(scores) / len(scores)) if len(scores) >= minimum_sample else None,
                "score_sample_size": len(scores),
                "aggregate_publishable": n >= minimum_sample,
                "small_sample_notice": None if n >= minimum_sample else "Qualitative only; suppress precise aggregate."}
