"""Council membership and WI Director contest governance.

Actor identifiers are attribution only. Every mutating operation requires an injected
trusted-principal authorizer and commits domain state plus its EventLedger event in one
canonical SQLite transaction.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Callable

from .ledger import EventLedger

COUNCILS = ("whetzy", "financial")
DIRECTOR_OFFICE = "WI_GLOBAL_DIRECTOR"
PERMANENT_ADVISER = "WI"
GovernanceAuthorizer = Callable[[sqlite3.Connection, str, str, str], None]


class CouncilGovernance:
    """Persist council decisions with fail-closed authorization and atomic audit."""

    def __init__(
        self, database: str | Path, ledger: EventLedger, owner_id: str,
        *, authorize: GovernanceAuthorizer | None = None,
    ):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(Path(database).resolve())
        self.ledger = ledger
        self.owner_id = owner_id
        self.authorize = authorize
        if Path(self.database) != Path(ledger.database).resolve():
            raise ValueError("CouncilGovernance and EventLedger must share one canonical SQLite database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS council_members(
                council TEXT NOT NULL, agent_id TEXT NOT NULL, seat_type TEXT NOT NULL,
                voting INTEGER NOT NULL, active INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY(council,agent_id))""")
            db.execute("""CREATE TABLE IF NOT EXISTS director_challenges(
                challenge_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, assessment_ref TEXT NOT NULL,
                evidence_json TEXT NOT NULL, status TEXT NOT NULL,
                created_by TEXT NOT NULL, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS director_votes(
                challenge_id TEXT NOT NULL, council TEXT NOT NULL, voter_id TEXT NOT NULL,
                vote TEXT NOT NULL, rationale_ref TEXT NOT NULL,
                PRIMARY KEY(challenge_id,council,voter_id))""")
            db.execute("""CREATE TABLE IF NOT EXISTS owner_ratifications(
                challenge_id TEXT PRIMARY KEY, owner_id TEXT NOT NULL,
                decision TEXT NOT NULL, rationale_ref TEXT NOT NULL, decided_at TEXT NOT NULL)""")

    def _authorize(self, db: sqlite3.Connection, actor_id: str, action: str, session_token: str) -> None:
        if self.authorize is None:
            raise PermissionError("CouncilGovernance requires a trusted authenticated-principal authorizer")
        self.authorize(db, actor_id, action, session_token)

    def _append(self, db: sqlite3.Connection, *, actor_id: str, domain: str,
                event_type: str, aggregate_id: str, payload: dict) -> None:
        self.ledger.append_in_transaction(
            db, actor_id=actor_id, actor_version="governance-v2", domain=domain,
            event_type=event_type, aggregate_id=aggregate_id,
            correlation_id=aggregate_id, payload=payload,
        )

    def provision_permanent_seats(self, *, actor_id: str, session_token: str) -> None:
        """Explicitly provision WI's constitutional seats with authorization and audit."""
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, actor_id, "governance.provision_permanent_seats", session_token)
            for council in COUNCILS:
                current = db.execute("""SELECT seat_type,voting,active FROM council_members
                    WHERE council=? AND agent_id=?""", (council, PERMANENT_ADVISER)).fetchone()
                if current == ("permanent_adviser", 1, 1):
                    continue
                db.execute("""INSERT INTO council_members(council,agent_id,seat_type,voting,active)
                    VALUES(?,?, 'permanent_adviser',1,1)
                    ON CONFLICT(council,agent_id) DO UPDATE SET
                    seat_type='permanent_adviser',voting=1,active=1""",
                    (council, PERMANENT_ADVISER))
                self._append(db, actor_id=actor_id, domain=council,
                             event_type="council.permanent_seat_provisioned",
                             aggregate_id=PERMANENT_ADVISER,
                             payload={"seat_type": "permanent_adviser", "voting": True,
                                      "active": True})

    def add_member(self, *, council: str, agent_id: str, seat_type: str,
                   voting: bool, actor_id: str, session_token: str) -> None:
        self._validate_council(council)
        if not all(isinstance(x, str) and x.strip() for x in (agent_id, seat_type, actor_id)):
            raise ValueError("member fields required")
        if agent_id == PERMANENT_ADVISER:
            raise ValueError("WI permanent seat is constitutionally reserved")
        if not isinstance(voting, bool):
            raise ValueError("voting must be boolean")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, actor_id, "governance.add_member", session_token)
            db.execute("INSERT INTO council_members VALUES(?,?,?,?,1)",
                       (council, agent_id, seat_type, int(voting)))
            self._append(db, actor_id=actor_id, domain=council,
                         event_type="council.member_added", aggregate_id=agent_id,
                         payload={"seat_type": seat_type, "voting": voting})

    def remove_member(self, *, council: str, agent_id: str, actor_id: str, session_token: str) -> None:
        self._validate_council(council)
        if agent_id == PERMANENT_ADVISER:
            raise PermissionError("WI is a permanent member of both councils")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, actor_id, "governance.remove_member", session_token)
            cursor = db.execute("""UPDATE council_members SET active=0
                WHERE council=? AND agent_id=? AND active=1""", (council, agent_id))
            if cursor.rowcount == 0:
                raise KeyError(agent_id)
            self._append(db, actor_id=actor_id, domain=council,
                         event_type="council.member_removed", aggregate_id=agent_id, payload={})

    def propose_director_challenge(self, *, challenge_id: str, candidate_id: str,
                                   assessment_ref: str, evidence_refs: list[str],
                                   actor_id: str, session_token: str) -> None:
        if not all(isinstance(x, str) and x.strip()
                   for x in (challenge_id, candidate_id, assessment_ref, actor_id)):
            raise ValueError("Challenge requires IDs and evidence references")
        if not isinstance(evidence_refs, list) or not evidence_refs or any(
            not isinstance(x, str) or not x.strip() for x in evidence_refs
        ):
            raise ValueError("Challenge requires non-empty evidence references")
        from .ledger import utc_now
        created_at = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, actor_id, "governance.propose_director_challenge", session_token)
            db.execute("INSERT INTO director_challenges VALUES(?,?,?,?,'OPEN',?,?)",
                       (challenge_id, candidate_id, assessment_ref,
                        json.dumps(evidence_refs), actor_id, created_at))
            self._append(db, actor_id=actor_id, domain="global",
                         event_type="director.challenge_proposed", aggregate_id=challenge_id,
                         payload={"candidate_id": candidate_id, "assessment_ref": assessment_ref,
                                  "evidence_refs": evidence_refs})

    def vote(self, *, challenge_id: str, council: str, voter_id: str,
             vote: str, rationale_ref: str, session_token: str) -> None:
        self._validate_council(council)
        if not isinstance(vote, str) or vote not in {"SUPPORT", "OPPOSE", "ABSTAIN"}:
            raise ValueError("Invalid vote")
        if not isinstance(rationale_ref, str) or not rationale_ref.strip():
            raise ValueError("Vote rationale reference required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, voter_id, "governance.vote", session_token)
            challenge = db.execute("SELECT status FROM director_challenges WHERE challenge_id=?",
                                    (challenge_id,)).fetchone()
            member = db.execute("""SELECT voting,active FROM council_members
                WHERE council=? AND agent_id=?""", (council, voter_id)).fetchone()
            if challenge is None:
                raise KeyError(challenge_id)
            if challenge[0] != "OPEN":
                raise ValueError("Challenge is not open")
            if member is None or not member[0] or not member[1]:
                raise PermissionError("Voter is not an active voting member")
            db.execute("INSERT INTO director_votes VALUES(?,?,?,?,?)",
                       (challenge_id, council, voter_id, vote, rationale_ref))
            self._append(db, actor_id=voter_id, domain=council,
                         event_type="director.challenge_vote", aggregate_id=challenge_id,
                         payload={"vote": vote, "rationale_ref": rationale_ref})

    @staticmethod
    def _council_result(db: sqlite3.Connection, challenge_id: str, council: str) -> dict:
        eligible = db.execute("""SELECT COUNT(*) FROM council_members
            WHERE council=? AND active=1 AND voting=1""", (council,)).fetchone()[0]
        rows = db.execute("""SELECT vote,COUNT(*) FROM director_votes
            WHERE challenge_id=? AND council=? GROUP BY vote""", (challenge_id, council)).fetchall()
        counts = {key: value for key, value in rows}
        support = counts.get("SUPPORT", 0)
        oppose = counts.get("OPPOSE", 0)
        abstain = counts.get("ABSTAIN", 0)
        approved = eligible > 0 and support * 3 >= eligible * 2
        return {"eligible_voters": eligible, "support": support, "oppose": oppose,
                "abstain": abstain, "two_thirds_reached": approved}

    def council_result(self, challenge_id: str, council: str, *, requester_id: str, session_token: str) -> dict:
        self._validate_council(council)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            self._authorize(db, requester_id, "governance.council_result", session_token)
            return self._council_result(db, challenge_id, council)

    def ratify_director(self, *, challenge_id: str, owner_id: str,
                        decision: str, rationale_ref: str, session_token: str) -> None:
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner can ratify WI Director")
        if not isinstance(decision, str) or decision not in {"RATIFY", "REJECT", "REQUEST_REASSESSMENT"}:
            raise ValueError("Invalid owner decision")
        if not isinstance(rationale_ref, str) or not rationale_ref.strip():
            raise ValueError("Owner rationale reference required")
        from .ledger import utc_now
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._authorize(db, owner_id, "governance.ratify_director", session_token)
            row = db.execute("""SELECT status,candidate_id FROM director_challenges
                WHERE challenge_id=?""", (challenge_id,)).fetchone()
            if row is None:
                raise KeyError(challenge_id)
            if row[0] != "OPEN":
                raise ValueError("Challenge is not open")
            results = {c: self._council_result(db, challenge_id, c) for c in COUNCILS}
            if decision == "RATIFY" and not all(x["two_thirds_reached"] for x in results.values()):
                raise PermissionError("Both councils must independently reach a two-thirds support threshold")
            decided_at = utc_now()
            db.execute("INSERT INTO owner_ratifications VALUES(?,?,?,?,?)",
                       (challenge_id, owner_id, decision, rationale_ref, decided_at))
            db.execute("UPDATE director_challenges SET status=? WHERE challenge_id=?",
                       ("RATIFIED" if decision == "RATIFY" else
                        "REJECTED" if decision == "REJECT" else "REASSESSMENT", challenge_id))
            self._append(db, actor_id=owner_id, domain="global",
                         event_type="director.owner_ratification", aggregate_id=challenge_id,
                         payload={"decision": decision, "candidate_id": row[1],
                                  "rationale_ref": rationale_ref, "council_results": results})

    @staticmethod
    def _validate_council(council: str) -> None:
        if council not in COUNCILS:
            raise ValueError(f"Unknown council: {council}")
