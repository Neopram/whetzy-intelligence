"""Voluntary, revocable internal-agent token research interest; never an entitlement."""
from __future__ import annotations

import hashlib
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class TokenParticipationError(ValueError):
    pass


def _ref(value: Any,field: str)->str:
    if not isinstance(value,str) or not re.fullmatch(r"[0-9a-f]{64}",value):
        raise TokenParticipationError(f"{field} must be a lowercase SHA-256 digest")
    return value


class TokenParticipationRegistry:
    SCOPES={"RESEARCH","DOCUMENTATION","PAPER_SIMULATION"}

    def __init__(self,database: str|Path,*,owner_sessions: Any,runtime_sessions: Any,owner_id: str="FGT"):
        if owner_sessions is None or runtime_sessions is None:
            raise ValueError("Owner and runtime session authorities are required")
        self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions
        self.runtime_sessions=runtime_sessions;self.owner_id=owner_id
        for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions)):
            authority_database=getattr(authority,"database",None)
            if authority_database is not None and Path(authority_database).resolve()!=Path(self.database).resolve():
                raise ValueError(f"Token participation and {label} must share one canonical SQLite database")
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS token_agent_interest_declarations(
                declaration_id TEXT PRIMARY KEY,proposal_id TEXT NOT NULL,agent_id TEXT NOT NULL,
                version INTEGER NOT NULL,interested INTEGER NOT NULL CHECK(interested IN (0,1)),
                scope TEXT NOT NULL CHECK(scope IN ('RESEARCH','DOCUMENTATION','PAPER_SIMULATION')),
                conflict_disclosure_sha256 TEXT NOT NULL,declaration_sha256 TEXT NOT NULL,
                created_at TEXT NOT NULL,UNIQUE(proposal_id,agent_id,version));
            CREATE TRIGGER IF NOT EXISTS token_interest_no_update
            BEFORE UPDATE ON token_agent_interest_declarations BEGIN SELECT RAISE(ABORT,'interest declarations are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS token_interest_no_delete
            BEFORE DELETE ON token_agent_interest_declarations BEGIN SELECT RAISE(ABORT,'interest declarations are immutable'); END;
            """)

    def _owner(self,token: str,*,_connection:sqlite3.Connection)->None:
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Owner authorization requires the active participation transaction")
        try: identity=self.owner_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Valid FGT Owner session required") from exc
        if getattr(identity,"owner_id",None)!=self.owner_id:
            raise PermissionError("Constitutional FGT Owner authorization required")

    def _agent(self,token: str,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Agent authorization requires the active participation transaction")
        try: return self.runtime_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Verified internal Agent session required") from exc

    def declare(self,*,agent_token: str,proposal_id: str,interested: bool,scope: str,
                conflict_disclosure_sha256: str,declaration_sha256: str)->dict[str,Any]:
        if not isinstance(interested,bool): raise TokenParticipationError("interested must be boolean")
        if scope not in self.SCOPES: raise TokenParticipationError("Unsupported participation scope")
        conflict=_ref(conflict_disclosure_sha256,"conflict_disclosure_sha256")
        declaration=_ref(declaration_sha256,"declaration_sha256")
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        declaration_id="tip-"+uuid.uuid4().hex
        with sqlite3.connect(self.database) as db:
            db.execute("BEGIN IMMEDIATE")
            _,principal=self._agent(agent_token,_connection=db)
            agent_id=getattr(principal,"agent_id",None)
            departments=set(getattr(principal,"departments",()) or ())
            if not isinstance(agent_id,str) or not agent_id:
                raise PermissionError("Verified Agent identity unavailable")
            if "whetzy" in {str(x).casefold() for x in departments}:
                raise PermissionError("Whetzy-domain agents are outside WI token participation")
            if not db.execute("SELECT 1 FROM token_readiness_proposals WHERE proposal_id=?",(proposal_id,)).fetchone():
                raise TokenParticipationError("Unknown token proposal")
            row=db.execute("SELECT MAX(version) FROM token_agent_interest_declarations WHERE proposal_id=? AND agent_id=?",
                (proposal_id,agent_id)).fetchone()
            version=(row[0] or 0)+1
            db.execute("INSERT INTO token_agent_interest_declarations VALUES(?,?,?,?,?,?,?,?,?)",
                (declaration_id,proposal_id,agent_id,version,int(interested),scope,conflict,declaration,now))
        return {"declaration_id":declaration_id,"proposal_id":proposal_id,"agent_id":agent_id,
            "version":version,"interested":interested,"scope":scope,
            "status":"RECORDED_VOLUNTARY_REVOCABLE",
            "ownership":"NONE","beneficial_interest":"NONE","token_allocation":"NONE",
            "compensation":"NONE","wallet":"NONE","voting_right":"NONE","financial_entitlement":"NONE"}

    def list_declarations(self,*,owner_session: str,proposal_id: str|None=None,limit: int=100)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=300:
            raise TokenParticipationError("limit must be between 1 and 300")
        with sqlite3.connect(self.database) as db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            if proposal_id is None:
                rows=db.execute("""SELECT d.* FROM token_agent_interest_declarations d
                    JOIN (SELECT proposal_id,agent_id,MAX(version) version
                        FROM token_agent_interest_declarations GROUP BY proposal_id,agent_id) latest
                    ON latest.proposal_id=d.proposal_id AND latest.agent_id=d.agent_id AND latest.version=d.version
                    ORDER BY d.created_at DESC LIMIT ?""",(limit,)).fetchall()
            else:
                rows=db.execute("""SELECT * FROM token_agent_interest_declarations
                    WHERE proposal_id=? AND version=(SELECT MAX(version) FROM token_agent_interest_declarations x
                    WHERE x.proposal_id=token_agent_interest_declarations.proposal_id
                    AND x.agent_id=token_agent_interest_declarations.agent_id)
                    ORDER BY created_at DESC LIMIT ?""",(proposal_id,limit)).fetchall()
            return [{"declaration_id":r["declaration_id"],"proposal_id":r["proposal_id"],
                "agent_id":r["agent_id"],"version":r["version"],"interested":bool(r["interested"]),
                "scope":r["scope"],"conflict_disclosure_sha256":r["conflict_disclosure_sha256"],
                "declaration_sha256":r["declaration_sha256"],"created_at":r["created_at"],
                "ownership":"NONE","token_allocation":"NONE","compensation":"NONE",
                "wallet":"NONE","voting_right":"NONE","financial_entitlement":"NONE"} for r in rows]
