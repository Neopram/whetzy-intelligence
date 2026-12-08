"""Evidence-grounded agent reflections over canonical mission/run/artifact records."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now


class ReflectionDenied(PermissionError):
    """Reflection submission or review failed a canonical evidence boundary."""


class ReflectionJournal:
    """Append-only reflections; self-assessment never changes mission or task status."""

    def __init__(self, database: str | Path, *, missions: Any, artifact_vault: Any,
                 runtime_sessions: Any, owner_sessions: Any, ledger: EventLedger,
                 agent_data_class_ceilings: dict[str, str] | None = None):
        self.database = str(database)
        self.missions = missions
        self.artifact_vault = artifact_vault
        self.runtime_sessions = runtime_sessions
        self.owner_sessions = owner_sessions
        self.ledger = ledger
        for label, component in (("missions",missions),("artifact vault",artifact_vault)):
            if Path(component.database).resolve() != Path(self.database).resolve():
                raise ValueError(f"Reflection journal and {label} must share one database")
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("Reflection journal and EventLedger must share one database")
        if runtime_sessions is None or owner_sessions is None:
            raise ValueError("Trusted runtime and Owner session authorities are required")
        self.agent_data_class_ceilings = dict(agent_data_class_ceilings or {})
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS agent_reflections(
                reflection_id TEXT PRIMARY KEY, agent_id TEXT NOT NULL, mission_id TEXT NOT NULL,
                task_id TEXT NOT NULL, run_id TEXT NOT NULL, content_ref TEXT NOT NULL,
                content_hash TEXT NOT NULL, mission_status TEXT NOT NULL,
                task_status TEXT NOT NULL, run_status TEXT NOT NULL,
                source_event_id INTEGER NOT NULL, source_artifact_hash TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS agent_reflection_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT, reflection_id TEXT NOT NULL,
                state TEXT NOT NULL, actor_id TEXT NOT NULL, actor_kind TEXT NOT NULL,
                evidence_ref TEXT, created_at TEXT NOT NULL)""")
            for table in ("agent_reflections","agent_reflection_events"):
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_update BEFORE UPDATE ON {table}
                    BEGIN SELECT RAISE(ABORT,'{table} is append-only'); END""")
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_delete BEFORE DELETE ON {table}
                    BEGIN SELECT RAISE(ABORT,'{table} is append-only'); END""")

    def _agent(self, token: str, *, _connection: sqlite3.Connection | None = None):
        try:
            return self.runtime_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise ReflectionDenied("A valid runtime agent session is required") from exc

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None):
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise ReflectionDenied("A valid FGT Owner session is required") from exc
        if identity.owner_id != "FGT":
            raise ReflectionDenied("Only constitutional Owner FGT may inspect reflection records")
        return identity

    def _latest_state(self, db: sqlite3.Connection, reflection_id: str) -> str | None:
        row = db.execute("""SELECT state FROM agent_reflection_events
            WHERE reflection_id=? ORDER BY event_id DESC LIMIT 1""",(reflection_id,)).fetchone()
        return row[0] if row else None

    def create(self, *, agent_token: str, reflection_id: str, mission_id: str,
               run_id: str, intended_outcome: str, self_reported_outcome: str,
               failure_modes: list[str], assumptions: list[str], dissent_refs: list[str],
               reusable_lessons: list[str], confidence: float,
               evidence_refs: list[str]) -> dict[str, Any]:
        _, principal = self._agent(agent_token)
        if any(not isinstance(value,str) or not value.strip() or len(value)>512
               for value in (reflection_id,mission_id,run_id,intended_outcome,self_reported_outcome)):
            raise ValueError("Reflection identity and outcome fields must be bounded and non-empty")
        if isinstance(confidence,bool) or not isinstance(confidence,(int,float)) or not 0<=confidence<=1:
            raise ValueError("confidence must be between 0 and 1")
        for name, values in (("failure_modes",failure_modes),("assumptions",assumptions),
                             ("dissent_refs",dissent_refs),("reusable_lessons",reusable_lessons),
                             ("evidence_refs",evidence_refs)):
            if not isinstance(values,list) or len(values)>30 or any(
                not isinstance(value,str) or not value.strip() or len(value)>1024 for value in values
            ):
                raise ValueError(f"{name} must be a bounded list of non-empty strings")
        if not evidence_refs:
            raise ValueError("At least one canonical evidence reference is required")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            _, transaction_principal = self._agent(agent_token, _connection=db)
            if (transaction_principal.agent_id != principal.agent_id
                    or transaction_principal.runtime_version != principal.runtime_version):
                raise ReflectionDenied("Agent session changed or was revoked before reflection evidence read")
            principal = transaction_principal
            row = db.execute("""SELECT r.task_id,r.agent_id,r.status,r.artifact_ref,r.artifact_hash,
                q.mission_id,q.department,q.assigned_agent_id,q.status,m.status
                FROM runtime_runs r JOIN task_queue q ON q.task_id=r.task_id
                JOIN missions m ON m.mission_id=q.mission_id WHERE r.run_id=?""",(run_id,)).fetchone()
            if row is None:
                raise ReflectionDenied("Reflection must reference an existing runtime run and mission task")
            task_id,run_agent,run_status,artifact_ref,artifact_hash,linked_mission,department,assigned_agent,task_status,mission_status=row
            if linked_mission != mission_id or run_agent != principal.agent_id or assigned_agent != principal.agent_id:
                raise ReflectionDenied("Run, task, mission and authenticated agent identities do not match")
            if department not in principal.departments:
                raise ReflectionDenied("Mission department is outside the authenticated agent scope")
            if run_status not in {"AWAITING_REVIEW","COMPLETED"} or task_status not in {"AWAITING_REVIEW","COMPLETED"}:
                raise ReflectionDenied("Only persisted run outputs awaiting review or completed may be reflected")
            events=db.execute("""SELECT event_id,actor_id,correlation_id,payload_json,event_hash
                FROM ledger_events WHERE event_type='runtime.result.persisted' AND aggregate_id=?
                ORDER BY event_id DESC""",(task_id,)).fetchall()
        source_event=None
        for event in events:
            payload=json.loads(event[3])
            if payload.get("run_id")==run_id and event[1]==principal.agent_id and event[2]==mission_id:
                source_event=event
                break
        if source_event is None:
            raise ReflectionDenied("Canonical runtime.result.persisted event for this run is missing")
        if "artifact:"+artifact_hash not in evidence_refs or f"event:{source_event[0]}" not in evidence_refs:
            raise ReflectionDenied("Reflection evidence must include the exact run artifact hash and persisted event")
        ceiling=self.agent_data_class_ceilings.get(principal.agent_id,"PUBLIC")
        try:
            artifact=self.artifact_vault.get(artifact_ref,agent_id=principal.agent_id,
                department=department,max_data_class=ceiling,agent_token=agent_token)
        except PermissionError as exc:
            raise ReflectionDenied("Live Agent authority could not authorize the evidence read") from exc
        actual_hash=hashlib.sha256(canonical_json(artifact).encode("utf-8")).hexdigest()
        if actual_hash != artifact_hash:
            raise ReflectionDenied("Runtime artifact digest does not match the canonical run record")
        content={"intended_outcome":intended_outcome,"self_reported_outcome":self_reported_outcome,
            "canonical_observed_state":{"mission_status":mission_status,"task_status":task_status,
                "run_status":run_status,"task_id":task_id,"run_id":run_id},
            "failure_modes":failure_modes,"assumptions":assumptions,"dissent_refs":dissent_refs,
            "reusable_lessons":reusable_lessons,"confidence":float(confidence),
            "evidence_refs":evidence_refs,"source_event_hash":source_event[4],
            "source_artifact_hash":artifact_hash,
            "self_assessment_is_not_acceptance":True}
        content_ref,content_hash=self.artifact_vault.put_runtime(content,actor_id=principal.agent_id,
            department=department,agent_id=principal.agent_id,data_class="INTERNAL")
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _, transaction_principal = self._agent(agent_token, _connection=db)
            if (transaction_principal.agent_id != principal.agent_id
                    or transaction_principal.runtime_version != principal.runtime_version):
                raise ReflectionDenied("Agent session changed or was revoked before reflection commit")
            principal = transaction_principal
            db.execute("""INSERT INTO agent_reflections
                (reflection_id,agent_id,mission_id,task_id,run_id,content_ref,content_hash,
                 mission_status,task_status,run_status,source_event_id,source_artifact_hash,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (reflection_id,principal.agent_id,mission_id,task_id,run_id,content_ref,content_hash,
                 mission_status,task_status,run_status,source_event[0],artifact_hash,now))
            db.execute("""INSERT INTO agent_reflection_events
                (reflection_id,state,actor_id,actor_kind,evidence_ref,created_at)
                VALUES(?,?,?,?,?,?)""",(reflection_id,"PENDING_REVIEW",principal.agent_id,"AGENT",
                    f"event:{source_event[0]}",now))
            self.ledger.append_in_transaction(db,actor_id=principal.agent_id,
                actor_version=principal.runtime_version,domain=department,
                event_type="agent.reflection.created",aggregate_id=reflection_id,
                correlation_id=run_id,payload={"mission_id":mission_id,"task_id":task_id,
                    "run_id":run_id,"content_hash":content_hash,"source_event_id":source_event[0],
                    "source_artifact_hash":artifact_hash,"review_state":"PENDING_REVIEW",
                    "mission_status_unchanged":True})
        return {"reflection_id":reflection_id,"state":"PENDING_REVIEW",
            "content_ref":content_ref,"content_hash":content_hash,
            "mission_status":mission_status,"task_status":task_status,"run_status":run_status,
            "mission_or_task_mutated":False}

    def review(self, *, reviewer_token: str, reflection_id: str,
               decision: str, evidence_ref: str) -> dict[str, Any]:
        _, reviewer=self._agent(reviewer_token)
        if decision not in {"ACCEPT","REJECT"}:
            raise ValueError("decision must be ACCEPT or REJECT")
        if not isinstance(evidence_ref,str) or not evidence_ref.strip() or len(evidence_ref)>512:
            raise ValueError("Independent review evidence reference is required")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _, transaction_reviewer = self._agent(reviewer_token, _connection=db)
            if (transaction_reviewer.agent_id != reviewer.agent_id
                    or transaction_reviewer.runtime_version != reviewer.runtime_version):
                raise ReflectionDenied("Reviewer session changed or was revoked before reflection review")
            reviewer = transaction_reviewer
            row=db.execute("SELECT agent_id,mission_id FROM agent_reflections WHERE reflection_id=?",
                (reflection_id,)).fetchone()
            if row is None:raise KeyError(reflection_id)
            if row[0]==reviewer.agent_id:
                raise ReflectionDenied("Reflection authors cannot review their own reflection")
            if not ({"review","audit"} & set(reviewer.skills)):
                raise ReflectionDenied("Reviewer principal lacks an independent review/audit skill")
            if self._latest_state(db,reflection_id)!="PENDING_REVIEW":
                raise ReflectionDenied("Only pending reflections can receive independent review")
            state="REVIEWED" if decision=="ACCEPT" else "REJECTED"
            now=utc_now()
            db.execute("""INSERT INTO agent_reflection_events
                (reflection_id,state,actor_id,actor_kind,evidence_ref,created_at)
                VALUES(?,?,?,?,?,?)""",(reflection_id,state,reviewer.agent_id,"INDEPENDENT_REVIEWER",
                    evidence_ref,now))
            self.ledger.append_in_transaction(db,actor_id=reviewer.agent_id,
                actor_version="runtime-session",domain="reflection",
                event_type="agent.reflection.reviewed",aggregate_id=reflection_id,
                correlation_id=row[1],payload={"decision":decision,"state":state,
                    "evidence_ref":evidence_ref,"mission_mutated":False})
        return {"reflection_id":reflection_id,"state":state,"mission_mutated":False}

    def get(self, *, owner_token: str, reflection_id: str) -> dict[str, Any]:
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN")
            identity=self._owner(owner_token,_connection=db)
            row=db.execute("SELECT * FROM agent_reflections WHERE reflection_id=?",
                (reflection_id,)).fetchone()
            events=db.execute("""SELECT state,actor_id,actor_kind,evidence_ref,created_at
                FROM agent_reflection_events WHERE reflection_id=? ORDER BY event_id""",
                (reflection_id,)).fetchall()
            if row is None:raise KeyError(reflection_id)
            content=self.artifact_vault.get_owner(row["content_ref"],
                owner_id=identity.owner_id,owner_token=owner_token,
                owner_sessions=self.owner_sessions,_connection=db)
        digest=hashlib.sha256(canonical_json(content).encode("utf-8")).hexdigest()
        if digest!=row["content_hash"]:
            raise RuntimeError("Reflection content integrity verification failed")
        return {**dict(row),"content":content,"state":events[-1]["state"] if events else "UNKNOWN",
            "events":[dict(event) for event in events],"mission_mutated":False}

    def list(self, *, owner_token: str, limit: int = 100) -> list[dict[str, Any]]:
        self._owner(owner_token)
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise ValueError("limit must be between 1 and 200")
        with closing(sqlite3.connect(self.database)) as db, db:
            rows=db.execute("""SELECT r.reflection_id,r.agent_id,r.mission_id,r.task_id,r.run_id,
                r.mission_status,r.task_status,r.run_status,r.created_at,e.state
                FROM agent_reflections r JOIN agent_reflection_events e
                ON e.event_id=(SELECT MAX(e2.event_id) FROM agent_reflection_events e2
                    WHERE e2.reflection_id=r.reflection_id)
                ORDER BY r.created_at DESC LIMIT ?""",(limit,)).fetchall()
        keys=("reflection_id","agent_id","mission_id","task_id","run_id","mission_status",
              "task_status","run_status","created_at","state")
        return [dict(zip(keys,row)) for row in rows]
