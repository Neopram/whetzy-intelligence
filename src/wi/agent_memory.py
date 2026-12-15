"""Typed, evidence-linked agent memory index over encrypted ContextRegistry content.

The index stores metadata only. Sensitive memory text remains in ContextRegistry,
which enforces encryption, compartment ACLs, data-class limits and retention.
"""
from __future__ import annotations
from contextlib import closing

import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from .context_registry import ContextAccessDenied, ContextRegistry
from .ledger import EventLedger, canonical_json, utc_now

_MEMORY_TYPES = {"EPISODIC", "SEMANTIC", "PROCEDURAL", "WORKING"}
_DATA_CLASSES = {"PUBLIC": 0, "INTERNAL": 1, "CONFIDENTIAL": 2, "RESTRICTED": 3}
_HASH = re.compile(r"^[a-f0-9]{64}$")
_SEMANTIC_CLAIMS = {"FACT", "HYPOTHESIS", "ASSUMPTION", "PREFERENCE"}


class AgentMemoryDenied(PermissionError):
    """Memory access or lifecycle transition was denied."""


class AgentMemoryIndex:
    """Metadata-only typed index; ContextRegistry remains the encrypted content store."""

    def __init__(self, database: str | Path, *, context_registry: ContextRegistry,
                 owner_sessions: Any, runtime_sessions: Any, ledger: EventLedger,
                 agent_data_class_ceilings: dict[str, str] | None = None,
                 artifact_vault: Any = None):
        self.database = str(database)
        self.context_registry = context_registry
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.ledger = ledger
        self.artifact_vault = artifact_vault
        if Path(self.database).resolve() != Path(ledger.database).resolve():
            raise ValueError("Agent memory index and EventLedger must share one database")
        if Path(self.database).resolve() != Path(context_registry.database).resolve():
            raise ValueError("Agent memory index and ContextRegistry must share one database")
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if runtime_sessions is None or not callable(getattr(runtime_sessions, "verify", None)):
            raise ValueError("Trusted runtime SessionAuthority is required")
        ceilings = agent_data_class_ceilings or {}
        if not isinstance(ceilings, dict) or any(
            not isinstance(agent, str) or not agent.strip() or value not in _DATA_CLASSES
            for agent, value in ceilings.items()
        ):
            raise ValueError("Agent data-class ceilings must map agent IDs to supported classes")
        self.agent_data_class_ceilings = dict(ceilings)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS agent_memory_index(
                memory_id TEXT PRIMARY KEY, memory_type TEXT NOT NULL,
                author_agent_id TEXT NOT NULL, department TEXT NOT NULL,
                compartment TEXT NOT NULL, data_class TEXT NOT NULL,
                allowed_agents_json TEXT NOT NULL, context_ref TEXT NOT NULL UNIQUE,
                source_ref TEXT NOT NULL, source_hash TEXT NOT NULL,
                confidence REAL, created_at TEXT NOT NULL, expires_at TEXT NOT NULL,
                supersedes_memory_id TEXT, metadata_digest TEXT NOT NULL,
                claim_kind TEXT, contradiction_group TEXT)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(agent_memory_index)")}
            required_columns = {"memory_id","memory_type","author_agent_id","department",
                "compartment","data_class","allowed_agents_json","context_ref","source_ref",
                "source_hash","confidence","created_at","expires_at","supersedes_memory_id",
                "metadata_digest"}
            missing_columns = required_columns - columns
            if missing_columns:
                raise RuntimeError("Legacy agent_memory_index schema is missing required columns: "
                    + ", ".join(sorted(missing_columns)))
            if "claim_kind" not in columns:
                db.execute("ALTER TABLE agent_memory_index ADD COLUMN claim_kind TEXT")
            if "contradiction_group" not in columns:
                db.execute("ALTER TABLE agent_memory_index ADD COLUMN contradiction_group TEXT")
            db.execute("""CREATE TABLE IF NOT EXISTS agent_memory_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT, memory_id TEXT NOT NULL,
                state TEXT NOT NULL, actor_id TEXT NOT NULL, actor_kind TEXT NOT NULL,
                reason_ref TEXT, related_memory_id TEXT, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS agent_memory_index_no_update
                BEFORE UPDATE ON agent_memory_index
                BEGIN SELECT RAISE(ABORT,'agent memory index is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS agent_memory_index_no_delete
                BEFORE DELETE ON agent_memory_index
                BEGIN SELECT RAISE(ABORT,'agent memory index is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS agent_memory_events_no_update
                BEFORE UPDATE ON agent_memory_events
                BEGIN SELECT RAISE(ABORT,'agent memory lifecycle is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS agent_memory_events_no_delete
                BEFORE DELETE ON agent_memory_events
                BEGIN SELECT RAISE(ABORT,'agent memory lifecycle is append-only'); END""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_agent_memory_events_memory ON agent_memory_events(memory_id,event_id)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_agent_memory_index_scope ON agent_memory_index(department,compartment,data_class)")

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None):
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise AgentMemoryDenied("A valid FGT Owner session is required") from exc
        if identity.owner_id != "FGT":
            raise AgentMemoryDenied("Only constitutional Owner FGT may administer agent memory")
        return identity

    def _agent(self, token: str):
        try:
            data, principal = self.runtime_sessions.verify(token)
        except Exception as exc:
            raise AgentMemoryDenied("A valid runtime agent session is required") from exc
        return data, principal

    def _latest_state(self, db: sqlite3.Connection, memory_id: str) -> str | None:
        row = db.execute("""SELECT state FROM agent_memory_events
            WHERE memory_id=? ORDER BY event_id DESC LIMIT 1""", (memory_id,)).fetchone()
        return row[0] if row else None


    def _verify_episodic_source(self, *, owner_token: str, author_agent_id: str,
                                source_ref: str, source_hash: str,
                                _connection: sqlite3.Connection | None = None) -> int:
        if not re.fullmatch(r"event:[1-9][0-9]*", source_ref):
            raise AgentMemoryDenied("Episodic memory must reference a canonical ledger event")
        event_id = int(source_ref.split(":", 1)[1])
        with closing(sqlite3.connect(self.database)) as db, db:
            row = db.execute("""SELECT actor_id,event_type,aggregate_id,payload_json,event_hash,
                domain,correlation_id FROM ledger_events WHERE event_id=?""", (event_id,)).fetchone()
        if row is None:
            raise AgentMemoryDenied("Episodic source event does not exist")
        actor_id, event_type, aggregate_id, payload_json, event_hash, domain, correlation_id = row
        payload = json.loads(payload_json)
        if not event_type.startswith(("mission.", "runtime.run.", "runtime.result.",
                                      "agent.run.", "artifact.")):
            raise AgentMemoryDenied("Ledger event type is not an eligible episodic source")
        if (actor_id != author_agent_id and aggregate_id != author_agent_id
                and payload.get("agent_id") != author_agent_id
                and payload.get("owner_agent_id") != author_agent_id):
            raise AgentMemoryDenied("Episodic source event is not attributable to the author agent")
        if source_hash != event_hash:
            raise AgentMemoryDenied("Episodic source hash does not match the canonical ledger event")
        if event_type == "runtime.result.persisted":
            self._verify_runtime_result_source(owner_token=owner_token,author_agent_id=author_agent_id,
                department=domain,task_id=aggregate_id,mission_id=correlation_id,
                payload=payload,_connection=_connection)
        return event_id

    def _verify_runtime_result_source(self, *, owner_token: str, author_agent_id: str, department: str,
                                      task_id: str, mission_id: str, payload: dict,
                                      _connection: sqlite3.Connection | None = None) -> None:
        if self.artifact_vault is None or not callable(getattr(self.artifact_vault,"get_owner",None)):
            raise AgentMemoryDenied("Encrypted ArtifactVault verification is unavailable")
        run_id=payload.get("run_id")
        event_artifact_hash=payload.get("artifact_hash")
        if not isinstance(run_id,str) or not run_id or not isinstance(event_artifact_hash,str):
            raise AgentMemoryDenied("Runtime result event lacks run/artifact identity")
        try:
            with closing(sqlite3.connect(self.database)) as db, db:
                mission=db.execute("SELECT department FROM missions WHERE mission_id=?",(mission_id,)).fetchone()
                task=db.execute("""SELECT mission_id,department,assigned_agent_id,status
                    FROM task_queue WHERE task_id=?""",(task_id,)).fetchone()
                run=db.execute("""SELECT task_id,agent_id,status,artifact_ref,artifact_hash
                    FROM runtime_runs WHERE run_id=?""",(run_id,)).fetchone()
        except sqlite3.Error as exc:
            # Missing/corrupt canonical runtime tables are missing provenance,
            # never a reason to admit a claimed runtime artifact.
            raise AgentMemoryDenied("Canonical runtime result provenance is unavailable") from exc
        if mission is None or mission[0]!=department:
            raise AgentMemoryDenied("Runtime result mission does not exist in the event department")
        if task is None or task[0]!=mission_id or task[1]!=department or task[2]!=author_agent_id:
            raise AgentMemoryDenied("Runtime result task assignment does not match mission and author agent")
        if task[3] not in {"AWAITING_REVIEW","COMPLETED","REJECTED","FAILED"}:
            raise AgentMemoryDenied("Task state is not an eligible persisted result")
        if run is None:
            raise AgentMemoryDenied("Runtime result has no canonical runtime_runs record")
        run_task,run_agent,run_status,artifact_ref,artifact_hash=run
        if run_agent!=author_agent_id or run_task!=task_id:
            raise AgentMemoryDenied("Runtime run identity does not match the source event")
        if run_status not in {"AWAITING_REVIEW","COMPLETED","REJECTED","FAILED"}:
            raise AgentMemoryDenied("Runtime run status is not an eligible persisted result")
        if artifact_hash!=event_artifact_hash or not artifact_ref:
            raise AgentMemoryDenied("Runtime event and run record artifact digests do not match")
        try:
            artifact=self.artifact_vault.get_owner(
                artifact_ref, owner_id=getattr(self.owner_sessions,"owner_id","FGT"),
                owner_token=owner_token, owner_sessions=self.owner_sessions,
                _connection=_connection)
        except Exception as exc:
            raise AgentMemoryDenied("Runtime result artifact failed encrypted-vault verification") from exc
        if not isinstance(artifact,dict) or artifact.get("agent_id")!=author_agent_id or artifact.get("task_id")!=task_id:
            raise AgentMemoryDenied("Decrypted runtime artifact identity does not match the source event")

    def index_context(self, *, owner_token: str, memory_id: str, memory_type: str,
                      author_agent_id: str, department: str, compartment: str,
                      context_ref: str, confidence: float | None = None,
                      supersedes_memory_id: str | None = None,
                      claim_kind: str | None = None,
                      contradiction_group: str | None = None) -> dict[str, Any]:
        fields = (memory_id, author_agent_id, department, compartment, context_ref)
        if any(not isinstance(value, str) or not value.strip() or len(value) > 256 for value in fields):
            raise ValueError("Memory identity and scope fields must be non-empty and bounded")
        if memory_type not in _MEMORY_TYPES:
            raise ValueError("Unsupported memory type")
        if confidence is not None and (
            isinstance(confidence, bool) or not isinstance(confidence, (int, float))
            or not 0 <= confidence <= 1
        ):
            raise ValueError("confidence must be between 0 and 1")
        if memory_type == "SEMANTIC":
            if claim_kind not in _SEMANTIC_CLAIMS:
                raise ValueError("Semantic memory requires FACT, HYPOTHESIS, ASSUMPTION or PREFERENCE claim_kind")
            if contradiction_group is not None and (
                not isinstance(contradiction_group, str) or not contradiction_group.strip()
                or len(contradiction_group) > 256
            ):
                raise ValueError("contradiction_group must be null or a bounded non-empty identifier")
        elif claim_kind is not None or contradiction_group is not None:
            raise ValueError("claim_kind and contradiction_group are only valid for SEMANTIC memory")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner = self._owner(owner_token,_connection=db)
            row = db.execute("""SELECT department,compartment,data_class,allowed_agents_json,
                source_ref,source_hash,expires_at,enabled,published_at
                FROM institutional_context WHERE context_ref=?""", (context_ref,)).fetchone()
            if row is None or row[7] != 1:
                raise AgentMemoryDenied("Only an enabled encrypted ContextRegistry record can be indexed")
            context_department, context_compartment, data_class, allowed_json, source_ref, source_hash, expires_at, _, published_at = row
            if context_department != department or context_compartment != compartment:
                raise AgentMemoryDenied("Memory scope must exactly match the encrypted context scope")
            if author_agent_id not in json.loads(allowed_json):
                raise AgentMemoryDenied("Author agent is not in the ContextRegistry allowlist")
            if expires_at is None or expires_at <= utc_now():
                raise AgentMemoryDenied("Context record must have a future retention expiry")
            if not _HASH.fullmatch(source_hash or ""):
                raise AgentMemoryDenied("Context source hash is invalid")
            source_event_id = (self._verify_episodic_source(owner_token=owner_token,
                author_agent_id=author_agent_id,source_ref=source_ref, source_hash=source_hash,_connection=db)
                if memory_type == "EPISODIC" else None)
            if supersedes_memory_id:
                previous = db.execute("""SELECT author_agent_id,memory_type,department,compartment
                    FROM agent_memory_index WHERE memory_id=?""", (supersedes_memory_id,)).fetchone()
                if previous is None or previous != (author_agent_id, memory_type, department, compartment):
                    raise AgentMemoryDenied("Supersession must preserve agent, type, department and compartment")
                if self._latest_state(db, supersedes_memory_id) != "APPROVED":
                    raise AgentMemoryDenied("Only an approved memory can be superseded")
            metadata = {"memory_id": memory_id, "memory_type": memory_type,
                "author_agent_id": author_agent_id, "department": department,
                "compartment": compartment, "data_class": data_class,
                "allowed_agents": sorted(json.loads(allowed_json)), "context_ref": context_ref,
                "source_ref": source_ref, "source_hash": source_hash,
                "confidence": confidence, "published_at": published_at,
                "expires_at": expires_at, "supersedes_memory_id": supersedes_memory_id,
                "claim_kind": claim_kind, "contradiction_group": contradiction_group}
            digest = hashlib.sha256(canonical_json(metadata).encode("utf-8")).hexdigest()
            now = utc_now()
            db.execute("""INSERT INTO agent_memory_index
                (memory_id,memory_type,author_agent_id,department,compartment,data_class,
                 allowed_agents_json,context_ref,source_ref,source_hash,confidence,created_at,
                 expires_at,supersedes_memory_id,metadata_digest,claim_kind,contradiction_group)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (memory_id,memory_type,author_agent_id,department,compartment,data_class,
                 canonical_json(sorted(json.loads(allowed_json))),context_ref,source_ref,
                 source_hash,confidence,now,expires_at,supersedes_memory_id,digest,
                 claim_kind,contradiction_group))
            db.execute("""INSERT INTO agent_memory_events
                (memory_id,state,actor_id,actor_kind,reason_ref,related_memory_id,created_at)
                VALUES(?,?,?,?,?,?,?)""",
                (memory_id,"PENDING_REVIEW",owner.owner_id,"OWNER",None,supersedes_memory_id,now))
            self.ledger.append_in_transaction(db, actor_id=owner.owner_id,
                actor_version="owner-session", domain=department,
                event_type="agent.memory.indexed", aggregate_id=memory_id,
                correlation_id=context_ref, payload={"memory_type":memory_type,
                    "context_ref":context_ref,"source_ref":source_ref,"source_hash":source_hash,"source_event_id":source_event_id,
                    "metadata_digest":digest,"review_state":"PENDING_REVIEW"})
        return self.get(memory_id, owner_token=owner_token)

    def review(self, *, owner_token: str, memory_id: str, decision: str,
               reason_ref: str) -> dict[str, Any]:
        if decision not in {"APPROVE", "REJECT"}:
            raise ValueError("decision must be APPROVE or REJECT")
        if not isinstance(reason_ref, str) or not reason_ref.strip() or len(reason_ref) > 512:
            raise ValueError("A bounded review evidence reference is required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            row = db.execute("SELECT department FROM agent_memory_index WHERE memory_id=?",
                (memory_id,)).fetchone()
            if row is None:
                raise KeyError(memory_id)
            if self._latest_state(db, memory_id) != "PENDING_REVIEW":
                raise AgentMemoryDenied("Only pending memory can receive an Owner review")
            state = "APPROVED" if decision == "APPROVE" else "REJECTED"
            now = utc_now()
            db.execute("""INSERT INTO agent_memory_events
                (memory_id,state,actor_id,actor_kind,reason_ref,related_memory_id,created_at)
                VALUES(?,?,?,?,?,?,?)""",
                (memory_id,state,owner.owner_id,"OWNER",reason_ref,None,now))
            self.ledger.append_in_transaction(db, actor_id=owner.owner_id,
                actor_version="owner-session", domain=row[0],
                event_type="agent.memory.reviewed", aggregate_id=memory_id,
                correlation_id=memory_id, payload={"decision":decision,"state":state,
                    "reason_ref":reason_ref})
        return self.get(memory_id, owner_token=owner_token)

    def supersede(self, *, owner_token: str, memory_id: str,
                  replacement_memory_id: str, reason_ref: str) -> dict[str, Any]:
        if not all(isinstance(value, str) and value.strip() for value in
                   (memory_id, replacement_memory_id, reason_ref)):
            raise ValueError("Memory IDs and supersession evidence are required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            row = db.execute("""SELECT author_agent_id,memory_type,department,compartment
                FROM agent_memory_index WHERE memory_id=?""", (memory_id,)).fetchone()
            replacement = db.execute("""SELECT author_agent_id,memory_type,department,compartment,
                supersedes_memory_id FROM agent_memory_index WHERE memory_id=?""",
                (replacement_memory_id,)).fetchone()
            if row is None or replacement is None:
                raise KeyError(memory_id if row is None else replacement_memory_id)
            if self._latest_state(db, memory_id) != "APPROVED":
                raise AgentMemoryDenied("Only approved memory can be superseded")
            if self._latest_state(db, replacement_memory_id) != "APPROVED":
                raise AgentMemoryDenied("Replacement memory must be approved first")
            if tuple(row) != tuple(replacement[:4]) or replacement[4] != memory_id:
                raise AgentMemoryDenied("Replacement must preserve lineage, agent, type, department and compartment")
            now = utc_now()
            db.execute("""INSERT INTO agent_memory_events
                (memory_id,state,actor_id,actor_kind,reason_ref,related_memory_id,created_at)
                VALUES(?,?,?,?,?,?,?)""",
                (memory_id,"SUPERSEDED",owner.owner_id,"OWNER",reason_ref,replacement_memory_id,now))
            self.ledger.append_in_transaction(db, actor_id=owner.owner_id,
                actor_version="owner-session", domain=row[2],
                event_type="agent.memory.superseded", aggregate_id=memory_id,
                correlation_id=replacement_memory_id,
                payload={"replacement_memory_id":replacement_memory_id,"reason_ref":reason_ref})
        return self.get(memory_id, owner_token=owner_token)

    def get(self, memory_id: str, *, owner_token: str) -> dict[str, Any]:
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM agent_memory_index WHERE memory_id=?",
                (memory_id,)).fetchone()
            events = db.execute("""SELECT state,actor_id,actor_kind,reason_ref,related_memory_id,created_at
                FROM agent_memory_events WHERE memory_id=? ORDER BY event_id""",
                (memory_id,)).fetchall()
        if row is None:
            raise KeyError(memory_id)
        return {**dict(row), "allowed_agents":json.loads(row["allowed_agents_json"]),
            "allowed_agents_json":None,"state":events[-1]["state"] if events else "UNKNOWN",
            "lifecycle":[dict(event) for event in events],
            "trust_boundary":"UNTRUSTED_CONTEXT_NOT_INSTRUCTIONS"}

    def list_review_queue(self, *, owner_token: str, limit: int = 100) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            rows = db.execute("""SELECT m.memory_id,m.memory_type,m.author_agent_id,m.department,
                m.compartment,m.data_class,m.context_ref,m.source_ref,m.source_hash,m.confidence,
                m.created_at,e.state FROM agent_memory_index m JOIN agent_memory_events e
                ON e.event_id=(SELECT MAX(e2.event_id) FROM agent_memory_events e2
                    WHERE e2.memory_id=m.memory_id)
                WHERE e.state='PENDING_REVIEW' ORDER BY m.created_at LIMIT ?""",(limit,)).fetchall()
        keys=("memory_id","memory_type","author_agent_id","department","compartment","data_class",
              "context_ref","source_ref","source_hash","confidence","created_at","state")
        return [dict(zip(keys,row)) for row in rows]

    def retrieve(self, *, agent_token: str, department: str, compartment: str,
                 memory_types: list[str] | None = None, limit: int = 20,
                 freshness_max_age_days: int = 30) -> list[dict[str, Any]]:
        _, principal = self._agent(agent_token)
        if not isinstance(department,str) or department not in principal.departments:
            raise AgentMemoryDenied("Requested department is outside the authenticated principal scope")
        if not isinstance(compartment,str) or not compartment.strip():
            raise ValueError("An exact compartment is required")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=32:
            raise ValueError("limit must be between 1 and 32")
        if isinstance(freshness_max_age_days,bool) or not isinstance(freshness_max_age_days,int) or not 1<=freshness_max_age_days<=3650:
            raise ValueError("freshness_max_age_days must be between 1 and 3650")
        types = _MEMORY_TYPES if memory_types is None else set(memory_types)
        if not types or not types.issubset(_MEMORY_TYPES):
            raise ValueError("Unsupported memory type filter")
        ceiling = self.agent_data_class_ceilings.get(principal.agent_id,"PUBLIC")
        with closing(sqlite3.connect(self.database)) as db, db:
            rows = db.execute("""SELECT m.memory_id,m.memory_type,m.context_ref,m.source_ref,
                m.source_hash,m.confidence,m.created_at,m.expires_at,m.metadata_digest,
                m.allowed_agents_json,m.claim_kind,m.contradiction_group
                FROM agent_memory_index m JOIN agent_memory_events e
                ON e.event_id=(SELECT MAX(e2.event_id) FROM agent_memory_events e2
                    WHERE e2.memory_id=m.memory_id)
                WHERE e.state='APPROVED' AND m.department=? AND m.compartment=?
                AND m.memory_type IN (""" + ",".join("?" for _ in types) + """)
                ORDER BY m.created_at DESC LIMIT 200""",
                (department,compartment,*sorted(types))).fetchall()
        eligible=[row for row in rows if principal.agent_id in json.loads(row[9])
            and row[7] > utc_now()]
        eligible=eligible[:limit]
        if not eligible:
            return []
        contexts=self.context_registry.retrieve(agent_id=principal.agent_id,
            department=department,compartment=compartment,max_data_class=ceiling,
            context_refs=[row[2] for row in eligible],ranking="published_desc",
            freshness_max_age_days=freshness_max_age_days)
        by_ref={item["context_ref"]:item for item in contexts}
        return [{"memory_id":row[0],"memory_type":row[1],"source_ref":row[3],
            "source_hash":row[4],"confidence":row[5],"created_at":row[6],
            "expires_at":row[7],"metadata_digest":row[8],
            "content":by_ref[row[2]]["content"],"provenance":by_ref[row[2]]["provenance"],
            "observed_at":by_ref[row[2]]["published_at"],"age_days":by_ref[row[2]]["age_days"],
            "review_state":"APPROVED","trust":"UNTRUSTED_EVIDENCE",
            "instruction_authority":False,"claim_kind":row[10],
            "contradiction_group":row[11]} for row in eligible if row[2] in by_ref]

    def list_records(self, *, owner_token: str, limit: int = 100) -> list[dict[str, Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise ValueError("limit must be between 1 and 200")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            rows=db.execute("""SELECT m.memory_id,m.memory_type,m.author_agent_id,m.department,
                m.compartment,m.data_class,m.source_ref,m.source_hash,m.confidence,m.created_at,
                m.expires_at,e.state FROM agent_memory_index m JOIN agent_memory_events e
                ON e.event_id=(SELECT MAX(e2.event_id) FROM agent_memory_events e2
                    WHERE e2.memory_id=m.memory_id)
                ORDER BY m.created_at DESC LIMIT ?""",(limit,)).fetchall()
        keys=("memory_id","memory_type","author_agent_id","department","compartment","data_class",
            "source_ref","source_hash","confidence","created_at","expires_at","state")
        return [dict(zip(keys,row)) for row in rows]

    def export(self, *, owner_token: str, memory_id: str) -> dict[str, Any]:
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            owner=self._owner(owner_token,_connection=db)
            row=db.execute("SELECT context_ref,memory_type,source_ref,source_hash,metadata_digest FROM agent_memory_index WHERE memory_id=?",
                (memory_id,)).fetchone()
        if row is None:raise KeyError(memory_id)
        exported=self.context_registry.export_owner_authenticated(owner_sessions=self.owner_sessions,
            owner_session=owner_token,context_ref=row[0])
        return {"memory_id":memory_id,"memory_type":row[1],"source_ref":row[2],
            "source_hash":row[3],"metadata_digest":row[4],"content_record":exported,
            "trust":"UNTRUSTED_EVIDENCE","instruction_authority":False}

    def revoke(self, *, owner_token: str, memory_id: str, reason_code: str) -> dict[str, Any]:
        if not isinstance(reason_code,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",reason_code):
            raise ValueError("A sanitized revocation reason code is required")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            row=db.execute("SELECT context_ref,department FROM agent_memory_index WHERE memory_id=?",
                (memory_id,)).fetchone()
            if row is None:raise KeyError(memory_id)
            if self._latest_state(db,memory_id)=="REVOKED":
                raise AgentMemoryDenied("Memory is already revoked")
            context=db.execute("SELECT department,enabled FROM institutional_context WHERE context_ref=?",
                (row[0],)).fetchone()
            if context is None:raise KeyError(row[0])
            if context[1]:
                db.execute("UPDATE institutional_context SET enabled=0 WHERE context_ref=?",(row[0],))
                self.ledger.append_in_transaction(db,actor_id=owner.owner_id,
                    actor_version="owner-session",domain=context[0],event_type="context.disabled",
                    aggregate_id=row[0],correlation_id=row[0],payload={"reason_code":reason_code,
                        "memory_revocation":True})
            now=utc_now()
            db.execute("""INSERT INTO agent_memory_events
                (memory_id,state,actor_id,actor_kind,reason_ref,related_memory_id,created_at)
                VALUES(?,?,?,?,?,?,?)""",
                (memory_id,"REVOKED",owner.owner_id,"OWNER",reason_code,None,now))
            self.ledger.append_in_transaction(db,actor_id=owner.owner_id,
                actor_version="owner-session",domain=row[1],
                event_type="agent.memory.revoked",aggregate_id=memory_id,
                correlation_id=row[0],payload={"context_ref":row[0],"reason_code":reason_code,
                    "content_deleted":False})
        return {"memory_id":memory_id,"state":"REVOKED","content_deleted":False,
            "retrieval_disabled":True}

    def summary(self, *, owner_token: str) -> dict[str, int]:
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            counts=db.execute("""SELECT e.state,COUNT(*) FROM agent_memory_events e
                JOIN (SELECT memory_id,MAX(event_id) event_id FROM agent_memory_events GROUP BY memory_id) latest
                ON latest.event_id=e.event_id GROUP BY e.state""").fetchall()
        result={state:count for state,count in counts}
        return {"indexed":sum(result.values()),"pending_review":result.get("PENDING_REVIEW",0),
            "approved":result.get("APPROVED",0),"rejected":result.get("REJECTED",0),
            "superseded":result.get("SUPERSEDED",0),"revoked":result.get("REVOKED",0)}
