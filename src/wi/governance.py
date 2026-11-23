"""Council membership and WI Director contest governance."""
from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from .ledger import EventLedger

COUNCILS=("whetzy","financial")
DIRECTOR_OFFICE="WI_GLOBAL_DIRECTOR"
PERMANENT_ADVISER="WI"

class CouncilGovernance:
    """Stores council membership, director challenges, council votes and owner ratification.

    This module records governance decisions; it does not authenticate the human owner.
    A production API must bind owner_id to a verified authenticated principal.
    """
    def __init__(self,database: str|Path,ledger: EventLedger,owner_id: str):
        if not owner_id.strip(): raise ValueError("owner_id is required")
        self.database=str(database); self.ledger=ledger; self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.database) as db:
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
        self._ensure_permanent_seat()

    def _ensure_permanent_seat(self):
        for council in COUNCILS:
            with sqlite3.connect(self.database) as db:
                db.execute("""INSERT INTO council_members(council,agent_id,seat_type,voting,active)
                    VALUES(?,?, 'permanent_adviser',1,1)
                    ON CONFLICT(council,agent_id) DO UPDATE SET
                    seat_type='permanent_adviser', voting=1, active=1""",(council,PERMANENT_ADVISER))

    def add_member(self,*,council: str,agent_id: str,seat_type: str,voting: bool,actor_id: str):
        self._validate_council(council)
        if not all(x.strip() for x in (agent_id,seat_type,actor_id)): raise ValueError("member fields required")
        if agent_id==PERMANENT_ADVISER: raise ValueError("WI permanent seat is constitutionally reserved")
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO council_members VALUES(?,?,?,?,1)",(council,agent_id,seat_type,int(voting)))
        self.ledger.append(actor_id=actor_id,actor_version="governance-v1",domain=council,
            event_type="council.member_added",aggregate_id=agent_id,correlation_id=agent_id,
            payload={"seat_type":seat_type,"voting":voting})

    def remove_member(self,*,council: str,agent_id: str,actor_id: str):
        self._validate_council(council)
        if agent_id==PERMANENT_ADVISER: raise PermissionError("WI is a permanent member of both councils")
        with sqlite3.connect(self.database) as db:
            cursor=db.execute("UPDATE council_members SET active=0 WHERE council=? AND agent_id=?",(council,agent_id))
            if cursor.rowcount==0: raise KeyError(agent_id)
        self.ledger.append(actor_id=actor_id,actor_version="governance-v1",domain=council,
            event_type="council.member_removed",aggregate_id=agent_id,correlation_id=agent_id,payload={})

    def propose_director_challenge(self,*,challenge_id: str,candidate_id: str,
                                   assessment_ref: str,evidence_refs: list[str],actor_id: str):
        if not all(x.strip() for x in (challenge_id,candidate_id,assessment_ref,actor_id)) or not evidence_refs:
            raise ValueError("Challenge requires IDs and evidence references")
        if any(not isinstance(x,str) or not x.strip() for x in evidence_refs):
            raise ValueError("Evidence references must be non-empty strings")
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO director_challenges VALUES(?,?,?,?,'OPEN',?,?)",
                (challenge_id,candidate_id,assessment_ref,json.dumps(evidence_refs),actor_id,"pending"))
        event=self.ledger.append(actor_id=actor_id,actor_version="governance-v1",domain="global",
            event_type="director.challenge_proposed",aggregate_id=challenge_id,correlation_id=challenge_id,
            payload={"candidate_id":candidate_id,"assessment_ref":assessment_ref,"evidence_refs":evidence_refs})
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE director_challenges SET created_at=? WHERE challenge_id=?",(event.timestamp_utc,challenge_id))

    def vote(self,*,challenge_id: str,council: str,voter_id: str,vote: str,rationale_ref: str):
        self._validate_council(council)
        if vote not in {"SUPPORT","OPPOSE","ABSTAIN"}: raise ValueError("Invalid vote")
        if not rationale_ref.strip(): raise ValueError("Vote rationale reference required")
        with sqlite3.connect(self.database) as db:
            challenge=db.execute("SELECT status FROM director_challenges WHERE challenge_id=?",(challenge_id,)).fetchone()
            member=db.execute("SELECT voting,active FROM council_members WHERE council=? AND agent_id=?",(council,voter_id)).fetchone()
            if challenge is None: raise KeyError(challenge_id)
            if challenge[0]!="OPEN": raise ValueError("Challenge is not open")
            if member is None or not member[0] or not member[1]: raise PermissionError("Voter is not an active voting member")
            db.execute("INSERT INTO director_votes VALUES(?,?,?,?,?)",(challenge_id,council,voter_id,vote,rationale_ref))
        self.ledger.append(actor_id=voter_id,actor_version="governance-v1",domain=council,
            event_type="director.challenge_vote",aggregate_id=challenge_id,correlation_id=challenge_id,
            payload={"vote":vote,"rationale_ref":rationale_ref})

    def council_result(self,challenge_id: str,council: str) -> dict:
        self._validate_council(council)
        with sqlite3.connect(self.database) as db:
            eligible=db.execute("SELECT COUNT(*) FROM council_members WHERE council=? AND active=1 AND voting=1",(council,)).fetchone()[0]
            rows=db.execute("SELECT vote,COUNT(*) FROM director_votes WHERE challenge_id=? AND council=? GROUP BY vote",(challenge_id,council)).fetchall()
        counts={k:v for k,v in rows}
        support=counts.get("SUPPORT",0); oppose=counts.get("OPPOSE",0); abstain=counts.get("ABSTAIN",0)
        # Two-thirds of all active voting seats, not merely votes cast.
        approved=eligible>0 and support*3>=eligible*2
        return {"eligible_voters":eligible,"support":support,"oppose":oppose,"abstain":abstain,"two_thirds_reached":approved}

    def ratify_director(self,*,challenge_id: str,owner_id: str,decision: str,rationale_ref: str):
        if owner_id!=self.owner_id: raise PermissionError("Only the configured owner can ratify WI Director")
        if decision not in {"RATIFY","REJECT","REQUEST_REASSESSMENT"}: raise ValueError("Invalid owner decision")
        if not rationale_ref.strip(): raise ValueError("Owner rationale reference required")
        results={c:self.council_result(challenge_id,c) for c in COUNCILS}
        if decision=="RATIFY" and not all(x["two_thirds_reached"] for x in results.values()):
            raise PermissionError("Both councils must independently reach a two-thirds support threshold")
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT status,candidate_id FROM director_challenges WHERE challenge_id=?",(challenge_id,)).fetchone()
            if row is None: raise KeyError(challenge_id)
            if row[0]!="OPEN": raise ValueError("Challenge is not open")
            db.execute("INSERT INTO owner_ratifications VALUES(?,?,?,?,?)",
                (challenge_id,owner_id,decision,rationale_ref,"pending"))
            db.execute("UPDATE director_challenges SET status=? WHERE challenge_id=?",
                ("RATIFIED" if decision=="RATIFY" else "REJECTED" if decision=="REJECT" else "REASSESSMENT",challenge_id))
        event=self.ledger.append(actor_id=owner_id,actor_version="owner",domain="global",
            event_type="director.owner_ratification",aggregate_id=challenge_id,correlation_id=challenge_id,
            payload={"decision":decision,"candidate_id":row[1],"rationale_ref":rationale_ref,"council_results":results})
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE owner_ratifications SET decided_at=? WHERE challenge_id=?",(event.timestamp_utc,challenge_id))

    @staticmethod
    def _validate_council(council: str):
        if council not in COUNCILS: raise ValueError(f"Unknown council: {council}")
