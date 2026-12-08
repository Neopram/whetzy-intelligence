"""Versioned agent profiles with evidence, independent observations and Owner authority."""
from __future__ import annotations
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from .ledger import EventLedger,utc_now
from contextlib import closing

PROFILE_DIMENSIONS=(
 "epistemic_humility","calibration","curiosity","persistence","risk_sensitivity",
 "creativity","conscientiousness","collaboration","dissent_willingness",
 "communication_directness","abstraction_preference","response_to_correction",
 "context_switch_tolerance",
)
_FORBIDDEN_METADATA_KEYS={"permissions","permission","clearance","tools","capabilities",
 "authority","budget","spending_limit","autonomy_level","enabled","runtime_version"}

@dataclass(frozen=True)
class AgentProfile:
    agent_id:str
    display_name:str
    department:str
    role:str
    runtime_version:str
    profile_version:int
    declared_style:dict[str,str]
    observed_dimensions:dict[str,dict[str,Any]]
    metadata:dict[str,Any]
    metadata_version:int

def _validate_metadata(value:Any)->None:
    if isinstance(value,dict):
        for key,child in value.items():
            if not isinstance(key,str) or key.strip().lower() in _FORBIDDEN_METADATA_KEYS:
                raise ValueError("Profile metadata cannot define permissions, clearance, tools, authority or runtime state")
            _validate_metadata(child)
    elif isinstance(value,list):
        for child in value:_validate_metadata(child)

class ProfileStore:
    """Canonical versioned descriptive profiles; profile data never grants runtime authority."""
    def __init__(self,database:str|Path,ledger:EventLedger,*,owner_sessions:Any=None,runtime_sessions:Any=None):
        self.database=str(database);self.ledger=ledger
        self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS agent_profiles(
                agent_id TEXT NOT NULL,profile_version INTEGER NOT NULL,
                display_name TEXT NOT NULL,department TEXT NOT NULL,role TEXT NOT NULL,
                runtime_version TEXT NOT NULL,declared_style TEXT NOT NULL,
                observed_dimensions TEXT NOT NULL,created_at TEXT NOT NULL,
                PRIMARY KEY(agent_id,profile_version))""")
            db.execute("""CREATE TABLE IF NOT EXISTS agent_profile_metadata(
                agent_id TEXT NOT NULL,metadata_version INTEGER NOT NULL,
                metadata_json TEXT NOT NULL,created_at TEXT NOT NULL,
                PRIMARY KEY(agent_id,metadata_version))""")
            columns={row[1] for row in db.execute("PRAGMA table_info(agent_profiles)").fetchall()}
            for name,kind in (("parent_profile_version","INTEGER"),("change_kind","TEXT NOT NULL DEFAULT 'LEGACY'"),
                              ("approval_ref","TEXT")):
                if name not in columns:db.execute(f"ALTER TABLE agent_profiles ADD COLUMN {name} {kind}")
            db.execute("""CREATE TRIGGER IF NOT EXISTS agent_profiles_no_update BEFORE UPDATE ON agent_profiles
                BEGIN SELECT RAISE(ABORT,'agent profile versions are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS agent_profiles_no_delete BEFORE DELETE ON agent_profiles
                BEGIN SELECT RAISE(ABORT,'agent profile versions are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS agent_profile_metadata_no_update BEFORE UPDATE ON agent_profile_metadata
                BEGIN SELECT RAISE(ABORT,'agent profile metadata versions are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS agent_profile_metadata_no_delete BEFORE DELETE ON agent_profile_metadata
                BEGIN SELECT RAISE(ABORT,'agent profile metadata versions are immutable'); END""")

    def _owner(self,token:str,*,_connection:sqlite3.Connection|None=None):
        if self.owner_sessions is None or not callable(getattr(self.owner_sessions,"verify",None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        identity=self.owner_sessions.verify(token,_connection=_connection)
        if identity.owner_id!="FGT":raise PermissionError("Only constitutional Owner FGT may administer profiles")
        return identity

    def create(self,*,agent_id:str,display_name:str,department:str,role:str,
               runtime_version:str,declared_style:dict[str,str]|None=None,
               metadata:dict[str,Any]|None=None)->AgentProfile:
        """Bootstrap-only profile creation; does not enable or activate an agent."""
        fields=(agent_id,display_name,department,role,runtime_version)
        if any(not isinstance(x,str) or not x.strip() for x in fields):
            raise ValueError("Profile identity fields must be non-empty")
        # "unassigned" is a valid dormant roster sentinel. Actual runtime assignment
        # remains a separate Owner-authenticated, approval-bound profile transition.
        style=declared_style or {};metadata=metadata or {}
        if not isinstance(style,dict) or any(not isinstance(k,str) or not isinstance(v,str) for k,v in style.items()):
            raise ValueError("Declared style must be a string map")
        if not isinstance(metadata,dict):raise ValueError("Profile metadata must be an object")
        _validate_metadata(metadata)
        observed={key:{"value":None,"status":"UNKNOWN","sample_size":0,
            "confidence":None,"source_event_ids":[]} for key in PROFILE_DIMENSIONS}
        at=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM agent_profiles WHERE agent_id=?",(agent_id,)).fetchone():
                raise ValueError(f"Agent already exists: {agent_id}")
            db.execute("""INSERT INTO agent_profiles
                (agent_id,profile_version,display_name,department,role,runtime_version,
                 declared_style,observed_dimensions,created_at,parent_profile_version,change_kind,approval_ref)
                VALUES(?,1,?,?,?,?,?,?,?,NULL,'BOOTSTRAP',NULL)""",
                (agent_id,display_name,department,role,runtime_version,json.dumps(style,sort_keys=True),
                 json.dumps(observed,sort_keys=True),at))
            self.ledger.append_in_transaction(db,actor_id="WI",actor_version="profile-bootstrap",
                domain=department,event_type="agent.profile.created",aggregate_id=agent_id,
                correlation_id=agent_id,payload={"display_name":display_name,"role":role,
                    "runtime_version":runtime_version,"profile_version":1})
            if metadata:
                db.execute("INSERT INTO agent_profile_metadata VALUES(?,?,?,?)",
                    (agent_id,1,json.dumps(metadata,sort_keys=True),at))
                self.ledger.append_in_transaction(db,actor_id="WI",actor_version="profile-bootstrap",
                    domain=department,event_type="agent.profile_metadata.created",aggregate_id=agent_id,
                    correlation_id=agent_id,payload={"metadata_version":1,"metadata_keys":sorted(metadata)})
        return self.get(agent_id)

    def get(self,agent_id:str)->AgentProfile:
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory=sqlite3.Row
            row=db.execute("SELECT * FROM agent_profiles WHERE agent_id=? ORDER BY profile_version DESC LIMIT 1",
                (agent_id,)).fetchone()
            metadata_row=db.execute("""SELECT metadata_version,metadata_json FROM agent_profile_metadata
                WHERE agent_id=? ORDER BY metadata_version DESC LIMIT 1""",(agent_id,)).fetchone()
        if row is None:raise KeyError(agent_id)
        metadata_version=metadata_row[0] if metadata_row else 0
        metadata=json.loads(metadata_row[1]) if metadata_row else {}
        return AgentProfile(row["agent_id"],row["display_name"],row["department"],row["role"],
            row["runtime_version"],row["profile_version"],json.loads(row["declared_style"]),
            json.loads(row["observed_dimensions"]),metadata,metadata_version)

    def profile_version_history(self,agent_id:str,*,owner_token:str)->list[dict[str,Any]]:
        """Return immutable descriptive profile lineage to an authenticated FGT Owner."""
        self._owner(owner_token)
        with closing(sqlite3.connect(self.database)) as db, db:
            rows=db.execute("""SELECT agent_id,profile_version,display_name,department,role,
                runtime_version,created_at,parent_profile_version,change_kind,approval_ref
                FROM agent_profiles WHERE agent_id=? ORDER BY profile_version""",(agent_id,)).fetchall()
            metadata=db.execute("""SELECT metadata_version,metadata_json,created_at
                FROM agent_profile_metadata WHERE agent_id=? ORDER BY metadata_version""",(agent_id,)).fetchall()
        if not rows:raise KeyError(agent_id)
        metadata_history=[{"metadata_version":row[0],"metadata":json.loads(row[1]),
            "created_at":row[2]} for row in metadata]
        return [{"agent_id":row[0],"profile_version":row[1],"display_name":row[2],
            "department":row[3],"role":row[4],"runtime_version":row[5],"created_at":row[6],
            "parent_profile_version":row[7],"change_kind":row[8],"approval_ref":row[9],
            "metadata_history":metadata_history,"runtime_activation_performed":False,
            "permissions_changed":False} for row in rows]

    def set_metadata(self,**_legacy:Any)->AgentProfile:
        raise PermissionError("Unauthenticated metadata mutation is disabled; use set_metadata_authenticated")

    def set_metadata_authenticated(self,*,agent_id:str,metadata:dict[str,Any],owner_token:str)->AgentProfile:
        owner=self._owner(owner_token)
        if not isinstance(metadata,dict):raise ValueError("Profile metadata must be an object")
        _validate_metadata(metadata)
        current=self.get(agent_id)
        if current.metadata==metadata:return current
        next_version=current.metadata_version+1;at=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner=self._owner(owner_token,_connection=db)
            if transaction_owner.nonce!=owner.nonce:
                raise PermissionError("Owner session changed or was revoked before profile metadata commit")
            owner=transaction_owner
            latest=db.execute("SELECT MAX(metadata_version) FROM agent_profile_metadata WHERE agent_id=?",
                (agent_id,)).fetchone()[0] or 0
            if latest!=current.metadata_version:raise ValueError("Profile metadata changed concurrently; reload before retrying")
            db.execute("INSERT INTO agent_profile_metadata VALUES(?,?,?,?)",
                (agent_id,next_version,json.dumps(metadata,sort_keys=True),at))
            self.ledger.append_in_transaction(db,actor_id=owner.owner_id,actor_version="owner-session",
                domain=current.department,event_type="agent.profile_metadata.updated",
                aggregate_id=agent_id,correlation_id=agent_id,
                payload={"metadata_version":next_version,"metadata_keys":sorted(metadata)})
        return self.get(agent_id)

    def assign_runtime_version(self,**_legacy:Any)->AgentProfile:
        raise PermissionError("Unauthenticated actor_id/owner_id runtime assignments are disabled")

    def assign_runtime_version_authenticated(self,*,agent_id:str,expected_runtime_version:str,
            new_runtime_version:str,owner_token:str,approval_ref:str)->AgentProfile:
        owner=self._owner(owner_token)
        if not isinstance(approval_ref,str) or not approval_ref.strip() or not isinstance(new_runtime_version,str) or not new_runtime_version.strip() or new_runtime_version=="unassigned":
            raise ValueError("A non-empty approval reference and assigned runtime version are required")
        current=self.get(agent_id)
        if current.runtime_version!=expected_runtime_version:
            raise ValueError("Expected runtime version does not match the current profile")
        next_version=current.profile_version+1;at=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner=self._owner(owner_token,_connection=db)
            if transaction_owner.nonce!=owner.nonce:
                raise PermissionError("Owner session changed or was revoked before runtime-version assignment commit")
            owner=transaction_owner
            latest=db.execute("SELECT MAX(profile_version) FROM agent_profiles WHERE agent_id=?",
                (agent_id,)).fetchone()[0]
            if latest!=current.profile_version:raise ValueError("Profile changed concurrently; reload before retrying")
            db.execute("""INSERT INTO agent_profiles
                (agent_id,profile_version,display_name,department,role,runtime_version,
                 declared_style,observed_dimensions,created_at,parent_profile_version,change_kind,approval_ref)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (agent_id,next_version,current.display_name,current.department,current.role,new_runtime_version,
                 json.dumps(current.declared_style,sort_keys=True),json.dumps(current.observed_dimensions,sort_keys=True),
                 at,current.profile_version,"RUNTIME_VERSION_ASSIGNMENT",approval_ref))
            self.ledger.append_in_transaction(db,actor_id=owner.owner_id,actor_version="owner-session",
                domain=current.department,event_type="agent.runtime_version.assigned",
                aggregate_id=agent_id,correlation_id=agent_id,
                payload={"previous_runtime_version":expected_runtime_version,"runtime_version":new_runtime_version,
                    "profile_version":next_version,"parent_profile_version":current.profile_version,
                    "approval_ref":approval_ref,"runtime_activation_performed":False})
        return self.get(agent_id)

    def add_observation(self,**_legacy:Any)->AgentProfile:
        raise PermissionError("Unauthenticated evaluator identity is disabled; use add_observation_authenticated")

    def add_observation_authenticated(self,*,agent_id:str,dimension:str,value:float,sample_size:int,
            confidence:float,evaluator_token:str,evidence_ref:str)->AgentProfile:
        if self.runtime_sessions is None or not callable(getattr(self.runtime_sessions,"verify",None)):
            raise PermissionError("Trusted runtime SessionAuthority is required")
        token_data,evaluator=self.runtime_sessions.verify(evaluator_token)
        evaluator_id=evaluator.agent_id;runtime_version=evaluator.runtime_version
        if evaluator_id==agent_id:raise PermissionError("An agent cannot evaluate its own profile")
        if dimension not in PROFILE_DIMENSIONS:raise ValueError("Unknown profile dimension")
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not 0<=value<=1:
            raise ValueError("value must be between 0 and 1")
        if isinstance(confidence,bool) or not isinstance(confidence,(int,float)) or not 0<=confidence<=1:
            raise ValueError("confidence must be between 0 and 1")
        if isinstance(sample_size,bool) or not isinstance(sample_size,int) or sample_size<1:
            raise ValueError("sample_size must be a positive integer")
        if not isinstance(evidence_ref,str) or not evidence_ref.strip():raise ValueError("Evidence reference is required")
        current=self.get(agent_id);observed=dict(current.observed_dimensions)
        dimension_value=dict(observed[dimension])
        next_version=current.profile_version+1;at=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            transaction_token_data,transaction_evaluator=self.runtime_sessions.verify(
                evaluator_token,_connection=db)
            if (transaction_token_data.get("nonce")!=token_data.get("nonce")
                    or transaction_evaluator.agent_id!=evaluator_id
                    or transaction_evaluator.runtime_version!=runtime_version):
                raise PermissionError("Evaluator session changed or was revoked before profile observation commit")
            latest=db.execute("SELECT MAX(profile_version) FROM agent_profiles WHERE agent_id=?",
                (agent_id,)).fetchone()[0]
            if latest!=current.profile_version:raise ValueError("Profile changed concurrently; reload before retrying")
            event=self.ledger.append_in_transaction(db,actor_id=evaluator_id,actor_version=runtime_version,
                domain=current.department,event_type="agent.profile.observation",
                aggregate_id=agent_id,correlation_id=agent_id,
                payload={"dimension":dimension,"value":float(value),"sample_size":sample_size,
                    "confidence":float(confidence),"evidence_ref":evidence_ref,
                    "evaluator_id":evaluator_id,"runtime_version":runtime_version})
            dimension_value.update({"value":float(value),"status":"OBSERVED","sample_size":sample_size,
                "confidence":float(confidence),"evaluator":evaluator_id,"runtime_version":runtime_version,
                "evidence_ref":evidence_ref,"source_event_ids":[event.event_id]})
            observed[dimension]=dimension_value
            db.execute("""INSERT INTO agent_profiles
                (agent_id,profile_version,display_name,department,role,runtime_version,
                 declared_style,observed_dimensions,created_at,parent_profile_version,change_kind,approval_ref)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,NULL)""",
                (agent_id,next_version,current.display_name,current.department,current.role,
                 current.runtime_version,json.dumps(current.declared_style,sort_keys=True),
                 json.dumps(observed,sort_keys=True),event.timestamp_utc,current.profile_version,"OBSERVATION"))
        return self.get(agent_id)
