"""Research-only market signal dossiers with independent review and chamber approval.

No method in this module connects to a broker, submits orders, allocates capital or
provides individualized suitability advice. It records a research conclusion for FGT.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .ledger import EventLedger, utc_now


REQUIRED_DESKS = {
    "market_intelligence", "strategy", "quant", "execution_research",
    "risk", "red_team", "independent_verification",
}
REQUIRED_CHAMBER_ROLES = {
    "market_intelligence", "strategy", "quant", "risk", "independent_verification",
}
PASS_DECISIONS = {"PASS", "FAIL", "ABSTAIN"}


class ResearchSignalService:
    """Build an evidence dossier and require all specialist gates before presentation."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str = "FGT"):
        if not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS research_signals(
                signal_id TEXT PRIMARY KEY, instrument TEXT NOT NULL, venue TEXT NOT NULL,
                horizon TEXT NOT NULL, thesis TEXT NOT NULL, invalidation TEXT NOT NULL,
                source_asof TEXT NOT NULL, data_quality_ref TEXT NOT NULL,
                backtest_ref TEXT NOT NULL, cost_model_ref TEXT NOT NULL,
                risk_ref TEXT NOT NULL, expiry_utc TEXT NOT NULL, status TEXT NOT NULL,
                created_by TEXT NOT NULL, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS signal_reviews(
                signal_id TEXT NOT NULL REFERENCES research_signals(signal_id),
                desk TEXT NOT NULL, reviewer_id TEXT NOT NULL, decision TEXT NOT NULL,
                evidence_ref TEXT NOT NULL, rationale TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY(signal_id,desk))""")
            db.execute("""CREATE TABLE IF NOT EXISTS signal_reviewers(
                agent_id TEXT NOT NULL, desk TEXT NOT NULL, qualification_ref TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(agent_id,desk))""")
            db.execute("""CREATE TABLE IF NOT EXISTS signal_chamber_members(
                member_id TEXT PRIMARY KEY, role TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1)""")
            db.execute("""CREATE TABLE IF NOT EXISTS signal_desk_reviewers(
                reviewer_id TEXT NOT NULL, desk TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY(reviewer_id,desk))""")
            db.execute("""CREATE TABLE IF NOT EXISTS signal_chamber_votes(
                signal_id TEXT NOT NULL REFERENCES research_signals(signal_id),
                voter_id TEXT NOT NULL, vote TEXT NOT NULL, rationale_ref TEXT NOT NULL,
                created_at TEXT NOT NULL, PRIMARY KEY(signal_id,voter_id))""")

    def create(self, *, signal_id: str, instrument: str, venue: str, horizon: str,
               thesis: str, invalidation: str, source_asof: str, data_quality_ref: str,
               backtest_ref: str, cost_model_ref: str, risk_ref: str, expiry_utc: str,
               created_by: str) -> dict:
        """Create a draft research dossier; all evidence references must be resolvable."""
        fields = (signal_id, instrument, venue, horizon, thesis, invalidation, source_asof,
                  data_quality_ref, backtest_ref, cost_model_ref, risk_ref, expiry_utc, created_by)
        if any(not isinstance(x, str) or not x.strip() for x in fields):
            raise ValueError("All signal fields and evidence references are required")
        try:
            source_dt = datetime.fromisoformat(source_asof.replace("Z", "+00:00"))
            expiry_dt = datetime.fromisoformat(expiry_utc.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("source_asof and expiry_utc must be ISO-8601 timestamps") from None
        now = datetime.now(timezone.utc)
        if (source_dt.tzinfo is None or expiry_dt.tzinfo is None
                or source_dt > now or expiry_dt <= now):
            raise ValueError("Signal timestamps must be timezone-aware, source time cannot be future, and expiry must be future")
        created_at = utc_now()
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO research_signals VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'DRAFT',?,?)",
                       (signal_id, instrument, venue, horizon, thesis, invalidation, source_asof,
                        data_quality_ref, backtest_ref, cost_model_ref, risk_ref, expiry_utc,
                        created_by, created_at))
        self.ledger.append(actor_id=created_by, actor_version="signals-v1", domain="FINANCIAL-RESEARCH",
            event_type="signal.draft_created", aggregate_id=signal_id, correlation_id=signal_id,
            payload={"instrument": instrument, "venue": venue, "horizon": horizon,
                     "source_asof": source_asof, "expiry_utc": expiry_utc})
        return self.get(signal_id)

    def submit_for_review(self, *, signal_id: str, actor_id: str) -> dict:
        """Move a dossier into specialist review; submission is not an endorsement."""
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT status FROM research_signals WHERE signal_id=?", (signal_id,)).fetchone()
            if row is None:
                raise KeyError(signal_id)
            if row[0] != "DRAFT":
                raise ValueError("Only draft signals can enter review")
            db.execute("UPDATE research_signals SET status='IN_REVIEW' WHERE signal_id=?", (signal_id,))
        self.ledger.append(actor_id=actor_id, actor_version="signals-v1", domain="FINANCIAL-RESEARCH",
            event_type="signal.review_started", aggregate_id=signal_id, correlation_id=signal_id,
            payload={})
        return self.get(signal_id)

    def register_reviewer(self, *, agent_id: str, desk: str, qualification_ref: str,
                          actor_id: str) -> dict:
        """Register a reviewer for one desk; FGT must provide qualification evidence."""
        if actor_id != self.owner_id:
            raise PermissionError("Only FGT can configure qualified financial reviewers")
        if desk not in REQUIRED_DESKS or not all(
            isinstance(x, str) and x.strip() for x in (agent_id, qualification_ref)
        ):
            raise ValueError("A valid desk, agent and qualification evidence are required")
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO signal_reviewers VALUES(?,?,?,1)",
                       (agent_id, desk, qualification_ref))
        self.ledger.append(actor_id=actor_id, actor_version="signals-v1", domain="FINANCIAL-RESEARCH",
            event_type="signal.reviewer_registered", aggregate_id=agent_id,
            correlation_id=agent_id, payload={"desk": desk, "qualification_ref": qualification_ref})
        return {"agent_id": agent_id, "desk": desk, "active": True}

    def register_desk_reviewer(self, *, reviewer_id: str, desk: str, actor_id: str) -> dict:
        """Bind an agent to a specialist review desk; only FGT configures assignments."""
        if actor_id != self.owner_id:
            raise PermissionError("Only FGT may configure specialist reviewer assignments")
        if not isinstance(reviewer_id, str) or not reviewer_id.strip() or desk not in REQUIRED_DESKS:
            raise ValueError("A reviewer ID and valid specialist desk are required")
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO signal_desk_reviewers VALUES(?,?,1)", (reviewer_id, desk))
        self.ledger.append(actor_id=actor_id, actor_version="signals-v1", domain="FINANCIAL-RESEARCH",
            event_type="signal.reviewer_registered", aggregate_id=reviewer_id,
            correlation_id=reviewer_id, payload={"desk": desk})
        return {"reviewer_id": reviewer_id, "desk": desk, "active": True}

    def review(self, *, signal_id: str, desk: str, reviewer_id: str,
               decision: str, evidence_ref: str, rationale: str) -> dict:
        """Record one independent decision per required desk from a registered reviewer."""
        if desk not in REQUIRED_DESKS or decision not in PASS_DECISIONS:
            raise ValueError("Unknown review desk or decision")
        if not all(isinstance(x, str) and x.strip() for x in (reviewer_id, evidence_ref, rationale)):
            raise ValueError("Reviewer, evidence and rationale are required")
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT status,created_by FROM research_signals WHERE signal_id=?",
                             (signal_id,)).fetchone()
            if row is None:
                raise KeyError(signal_id)
            if row[0] != "IN_REVIEW":
                raise ValueError("Signal is not in review")
            if row[1] == reviewer_id:
                raise PermissionError("Signal author cannot independently review their own dossier")
            reviewer = db.execute("SELECT active FROM signal_reviewers WHERE agent_id=? AND desk=?",
                                  (reviewer_id, desk)).fetchone()
            if reviewer is None or not reviewer[0]:
                raise PermissionError("Reviewer is not qualified and registered for this desk")
            db.execute("INSERT INTO signal_reviews VALUES(?,?,?,?,?,?,?)",
                       (signal_id, desk, reviewer_id, decision, evidence_ref, rationale, utc_now()))
            if decision == "FAIL":
                db.execute("UPDATE research_signals SET status='REJECTED' WHERE signal_id=?", (signal_id,))
        self.ledger.append(actor_id=reviewer_id, actor_version="signals-v1", domain="FINANCIAL-RESEARCH",
            event_type="signal.specialist_review", aggregate_id=signal_id, correlation_id=signal_id,
            payload={"desk": desk, "decision": decision, "evidence_ref": evidence_ref})
        return self.review_status(signal_id)

    def register_chamber_member(self, *, member_id: str, role: str, actor_id: str) -> dict:
        """Register an eligible chamber voter; only the configured owner may change membership."""
        if actor_id != self.owner_id:
            raise PermissionError("Only FGT can configure Financial Markets Chamber membership")
        if not isinstance(member_id, str) or not member_id.strip() or role not in REQUIRED_CHAMBER_ROLES:
            raise ValueError("member_id and a valid Financial Markets Chamber role are required")
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO signal_chamber_members(member_id,role,active) VALUES(?,?,1)",
                       (member_id, role))
        self.ledger.append(actor_id=actor_id, actor_version="signals-v1", domain="FINANCIAL-RESEARCH",
            event_type="signal.chamber_member_registered", aggregate_id=member_id,
            correlation_id=member_id, payload={"role": role})
        return {"member_id": member_id, "role": role, "active": True}

    def vote_chamber(self, *, signal_id: str, voter_id: str, vote: str, rationale_ref: str) -> dict:
        """Record a vote only from a registered, active chamber member after specialist review."""
        if vote not in {"APPROVE", "REJECT", "ABSTAIN"}:
            raise ValueError("Invalid chamber vote")
        if not rationale_ref.strip():
            raise ValueError("Vote rationale is required")
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT status FROM research_signals WHERE signal_id=?", (signal_id,)).fetchone()
            if row is None:
                raise KeyError(signal_id)
            if row[0] != "IN_REVIEW":
                raise ValueError("Signal is not in review")
            member = db.execute("SELECT role,active FROM signal_chamber_members WHERE member_id=?",
                                (voter_id,)).fetchone()
            if member is None or not member[1]:
                raise PermissionError("Voter is not a registered active chamber member")
            if member[0] not in REQUIRED_CHAMBER_ROLES:
                raise PermissionError("Voter role is not eligible for this chamber")
            author = db.execute("SELECT created_by FROM research_signals WHERE signal_id=?",
                                (signal_id,)).fetchone()[0]
            reviewers = {row[0] for row in db.execute(
                "SELECT reviewer_id FROM signal_reviews WHERE signal_id=?", (signal_id,)).fetchall()}
            if voter_id == author or voter_id in reviewers:
                raise PermissionError("Signal authors and specialist reviewers cannot vote on their own dossier")
            reviews = db.execute("SELECT desk,decision FROM signal_reviews WHERE signal_id=?",
                                 (signal_id,)).fetchall()
            passed = {desk for desk, decision in reviews if decision == "PASS"}
            if passed != REQUIRED_DESKS:
                raise PermissionError("All specialist desks must pass before chamber voting")
            db.execute("INSERT INTO signal_chamber_votes VALUES(?,?,?,?,?)",
                       (signal_id, voter_id, vote, rationale_ref, utc_now()))
        self.ledger.append(actor_id=voter_id, actor_version="signals-v1", domain="FINANCIAL-RESEARCH",
            event_type="signal.chamber_vote", aggregate_id=signal_id, correlation_id=signal_id,
            payload={"vote": vote, "rationale_ref": rationale_ref})
        return self.chamber_status(signal_id)

    def present_to_owner(self, *, signal_id: str, actor_id: str,
                         required_fraction: float = 0.667) -> dict:
        """Publish an approved research dossier to FGT; denominator comes from registered membership."""
        if isinstance(required_fraction, bool) or not isinstance(required_fraction, (int, float)) or not 0.5 < required_fraction <= 1:
            raise ValueError("Invalid chamber threshold")
        if actor_id not in {"WI", self.owner_id}:
            raise PermissionError("Only WI or FGT may present an approved dossier to FGT")
        signal = self.get(signal_id)
        expiry = datetime.fromisoformat(signal["expiry_utc"].replace("Z", "+00:00"))
        if datetime.now(timezone.utc) >= expiry:
            raise PermissionError("Signal dossier has expired and cannot be presented")
        reviews = self.review_status(signal_id)
        if reviews["passed_desks"] != sorted(REQUIRED_DESKS):
            raise PermissionError("Specialist review is incomplete or failed")
        if not reviews["risk_pass"] or not reviews["independent_verification_pass"]:
            raise PermissionError("Risk and independent verification must both pass")
        votes = self.chamber_status(signal_id)
        with sqlite3.connect(self.database) as db:
            eligible_voters = db.execute(
                "SELECT COUNT(*) FROM signal_chamber_members WHERE active=1").fetchone()[0]
        with sqlite3.connect(self.database) as db:
            active_roles = {row[0] for row in db.execute(
                "SELECT role FROM signal_chamber_members WHERE active=1").fetchall()}
        if eligible_voters < 5 or not REQUIRED_CHAMBER_ROLES.issubset(active_roles):
            raise PermissionError("Financial Markets Chamber requires at least five voters and all core roles")
        with sqlite3.connect(self.database) as db:
            approved_roles = {row[0] for row in db.execute("""SELECT DISTINCT m.role
                FROM signal_chamber_votes v JOIN signal_chamber_members m ON m.member_id=v.voter_id
                WHERE v.signal_id=? AND v.vote='APPROVE' AND m.active=1""", (signal_id,)).fetchall()}
        if not REQUIRED_CHAMBER_ROLES.issubset(approved_roles):
            raise PermissionError("Each core chamber role must record an affirmative vote")
        if votes["approval_votes"] / eligible_voters < required_fraction:
            raise PermissionError("Financial Markets Chamber threshold not reached")
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT status FROM research_signals WHERE signal_id=?", (signal_id,)).fetchone()
            if row is None:
                raise KeyError(signal_id)
            if row[0] != "IN_REVIEW":
                raise ValueError("Signal is not eligible for presentation")
            db.execute("UPDATE research_signals SET status='PRESENTED_TO_FGT' WHERE signal_id=?", (signal_id,))
        self.ledger.append(actor_id=actor_id, actor_version="signals-v1", domain="FINANCIAL-RESEARCH",
            event_type="signal.presented_to_fgt", aggregate_id=signal_id, correlation_id=signal_id,
            payload={"approval_votes": votes["approval_votes"], "eligible_voters": eligible_voters,
                     "required_fraction": required_fraction, "execution_enabled": False})
        return self.get(signal_id)

    def review_status(self, signal_id: str) -> dict:
        with sqlite3.connect(self.database) as db:
            rows = db.execute("SELECT desk,decision FROM signal_reviews WHERE signal_id=?", (signal_id,)).fetchall()
        passed = sorted(desk for desk, decision in rows if decision == "PASS")
        failed = sorted(desk for desk, decision in rows if decision == "FAIL")
        return {"passed_desks": passed, "failed_desks": failed,
                "risk_pass": any(d == "risk" and v == "PASS" for d, v in rows),
                "independent_verification_pass": any(d == "independent_verification" and v == "PASS" for d, v in rows),
                "complete": set(passed) == REQUIRED_DESKS and not failed}

    def chamber_status(self, signal_id: str) -> dict:
        with sqlite3.connect(self.database) as db:
            rows = db.execute("SELECT vote,COUNT(*) FROM signal_chamber_votes WHERE signal_id=? GROUP BY vote",
                              (signal_id,)).fetchall()
        counts = {vote: count for vote, count in rows}
        return {"approval_votes": counts.get("APPROVE", 0), "rejection_votes": counts.get("REJECT", 0),
                "abstentions": counts.get("ABSTAIN", 0)}

    def get(self, signal_id: str) -> dict:
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM research_signals WHERE signal_id=?", (signal_id,)).fetchone()
        if row is None:
            raise KeyError(signal_id)
        return dict(row)
