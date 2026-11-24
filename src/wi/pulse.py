"""Institutional Pulse: structured feedback for agents, teams, leadership and FGT.

Surveys are governance evidence, not elections, permission grants or claims about
agent sentience. Authentication and respondent eligibility must be enforced by the
calling API before these methods are exposed.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .ledger import EventLedger, utc_now


SUBJECT_TYPES = {"agent", "department", "hierarchy", "mission", "wi_director", "owner_interface"}
SENTIMENTS = {"POSITIVE", "NEGATIVE", "IMPROVEMENT", "MIXED", "ABSTAIN"}


class InstitutionalPulse:
    """Create surveys and retain auditable feedback with sample-size-aware summaries."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str = "FGT"):
        if not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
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
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO pulse_surveys VALUES(?,?,?,?,?,?,?,'OPEN',?,?)",
                       (survey_id, subject_type, subject_id, created_by, question,
                        purpose, audience, created_at, closes_at))
        self.ledger.append(actor_id=created_by, actor_version="pulse-v1", domain="GOVERNANCE",
            event_type="pulse.survey_created", aggregate_id=survey_id, correlation_id=survey_id,
            payload={"subject_type": subject_type, "subject_id": subject_id,
                     "purpose": purpose, "audience": audience})
        return {"survey_id": survey_id, "subject_type": subject_type,
                "subject_id": subject_id, "status": "OPEN"}

    def respond(self, *, survey_id: str, respondent_id: str, sentiment: str,
                feedback: str, evidence_refs: list[str] | None = None,
                score: int | None = None) -> dict:
        """Record one response per respondent; negative and critical feedback is valid."""
        if not respondent_id.strip():
            raise ValueError("respondent_id is required")
        if sentiment not in SENTIMENTS:
            raise ValueError("Invalid sentiment")
        if not isinstance(feedback, str) or not feedback.strip():
            raise ValueError("Feedback must not be empty")
        if score is not None and (isinstance(score, bool) or not 1 <= score <= 5):
            raise ValueError("score must be between 1 and 5")
        refs = evidence_refs or []
        if any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise ValueError("Evidence references must be non-empty strings")
        with sqlite3.connect(self.database) as db:
            survey = db.execute("SELECT status,subject_type FROM pulse_surveys WHERE survey_id=?",
                                (survey_id,)).fetchone()
            if survey is None:
                raise KeyError(survey_id)
            if survey[0] != "OPEN":
                raise ValueError("Survey is not open")
            if survey[1] == "owner_interface" and sentiment == "ABSTAIN":
                pass
            db.execute("INSERT INTO pulse_responses VALUES(?,?,?,?,?,?,?)",
                       (survey_id, respondent_id, sentiment, score, feedback,
                        json.dumps(refs), utc_now()))
        self.ledger.append(actor_id=respondent_id, actor_version="pulse-v1", domain="GOVERNANCE",
            event_type="pulse.response_submitted", aggregate_id=survey_id, correlation_id=survey_id,
            payload={"sentiment": sentiment, "score": score, "evidence_refs": refs})
        return {"survey_id": survey_id, "respondent_id": respondent_id, "recorded": True}

    def close_survey(self, *, survey_id: str, actor_id: str) -> dict:
        """Close a survey without deleting its negative, positive or mixed responses."""
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT created_by,status FROM pulse_surveys WHERE survey_id=?",
                             (survey_id,)).fetchone()
            if row is None:
                raise KeyError(survey_id)
            if row[1] != "OPEN":
                raise ValueError("Survey is already closed")
            if actor_id not in {self.owner_id, row[0]}:
                raise PermissionError("Only the survey creator or FGT may close it")
            db.execute("UPDATE pulse_surveys SET status='CLOSED' WHERE survey_id=?", (survey_id,))
        self.ledger.append(actor_id=actor_id, actor_version="pulse-v1", domain="GOVERNANCE",
            event_type="pulse.survey_closed", aggregate_id=survey_id, correlation_id=survey_id,
            payload={})
        return self.summary(survey_id)

    def summary(self, survey_id: str, *, minimum_sample: int = 3) -> dict:
        """Return counts and mean only when sample size meets the configured threshold."""
        if minimum_sample < 1:
            raise ValueError("minimum_sample must be positive")
        with sqlite3.connect(self.database) as db:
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
