"""Owner-invoked, bounded runtime supervisor; no daemon or automatic polling."""
from __future__ import annotations
import json
import re
import sqlite3
from contextlib import closing, nullcontext
from pathlib import Path
from typing import Any
from .ledger import EventLedger, utc_now


class RuntimeSupervisor:
    """Run at most one queued task per selected enabled agent per explicit Owner tick.

    A durable RUNNING tick is never automatically replayed after interruption: it
    remains visible for reconciliation, avoiding duplicate model calls after crashes.
    """
    def __init__(self, *, database: str | Path, ledger: EventLedger, runtime: Any,
                 session_issuer: Any, agent_ids: list[str], owner_id: str,
                 shutdown_event: Any = None, shutdown_lock: Any = None, lifecycle: Any = None):
        if not owner_id.strip() or not agent_ids or len(agent_ids) > 32:
            raise ValueError("Owner and 1–32 enabled agents are required")
        if len(set(agent_ids)) != len(agent_ids):
            raise ValueError("Duplicate runtime agent identities are prohibited")
        self.database = str(database)
        self.ledger = ledger
        self.runtime = runtime
        self.session_issuer = session_issuer
        self.agent_ids = tuple(agent_ids)
        self.owner_id = owner_id
        self.shutdown_event = shutdown_event
        self.shutdown_lock = shutdown_lock
        self.lifecycle = lifecycle
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_supervisor_runs(
                request_id TEXT PRIMARY KEY, status TEXT NOT NULL,
                result_json TEXT, started_at TEXT NOT NULL, completed_at TEXT)""")
            required = {"request_id","status","result_json","started_at","completed_at"}
            actual = {row[1] for row in db.execute("PRAGMA table_info(runtime_supervisor_runs)")}
            missing = required - actual
            if missing:
                raise RuntimeError("Legacy runtime_supervisor_runs schema is missing required columns: "
                    + ", ".join(sorted(missing)))

    def _persist_progress(self, *, request_id: str, payload: dict[str, Any],
                          event_type: str, event_payload: dict[str, Any]) -> None:
        if Path(self.ledger.database).resolve() != Path(self.database).resolve():
            raise RuntimeError("Runtime supervisor and event ledger must share one database for atomic transitions")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE runtime_supervisor_runs SET result_json=?
                WHERE request_id=? AND status='RUNNING'""",
                (json.dumps(payload, sort_keys=True), request_id)).rowcount
            if changed != 1:
                raise RuntimeError("Supervisor tick is no longer running")
            self.ledger.append_in_transaction(db,actor_id=self.owner_id,actor_version="owner-session",
                domain="operations",event_type=event_type,aggregate_id=request_id,
                correlation_id=request_id,payload=event_payload)

    def run_once(self, *, owner_principal: dict[str, Any], request_id: str,
                 max_agents: int = 4, cancellation_event: Any = None) -> dict[str, Any]:
        if self.lifecycle is not None:
            if (not isinstance(owner_principal,dict) or owner_principal.get("role")!="OWNER"
                    or owner_principal.get("actor_id")!=self.owner_id):
                raise PermissionError("Only the authenticated configured Owner may invoke supervision")
            self.lifecycle.begin_tick()
            try:
                return self._run_once_admitted(owner_principal=owner_principal,
                    request_id=request_id,max_agents=max_agents,cancellation_event=cancellation_event)
            finally:
                self.lifecycle.end_tick()
        return self._run_once_admitted(owner_principal=owner_principal,
            request_id=request_id,max_agents=max_agents,cancellation_event=cancellation_event)

    def _run_once_admitted(self, *, owner_principal: dict[str, Any], request_id: str,
                 max_agents: int = 4, cancellation_event: Any = None) -> dict[str, Any]:
        if not isinstance(owner_principal, dict) or owner_principal.get("role") != "OWNER" or owner_principal.get("actor_id") != self.owner_id:
            raise PermissionError("Only the authenticated configured Owner may invoke supervision")
        if not isinstance(request_id, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", request_id):
            raise ValueError("A bounded idempotency request_id is required")
        if isinstance(max_agents, bool) or not isinstance(max_agents, int) or not 1 <= max_agents <= 8:
            raise ValueError("max_agents must be 1–8")
        if cancellation_event is None:
            cancellation_event = self.shutdown_event
        if Path(self.ledger.database).resolve() != Path(self.database).resolve():
            raise RuntimeError("Runtime supervisor and event ledger must share one database for atomic transitions")
        # The shared lifecycle lock makes shutdown and tick admission linearizable.
        # If shutdown wins, no tick is persisted; if admission wins, shutdown cancels it cooperatively.
        with self.shutdown_lock if self.shutdown_lock is not None else nullcontext():
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                existing = db.execute("SELECT status,result_json FROM runtime_supervisor_runs WHERE request_id=?",
                                      (request_id,)).fetchone()
                if existing:
                    if existing[0] != "RUNNING" and existing[1]:
                        return json.loads(existing[1])
                    partial = json.loads(existing[1]) if existing[1] else {}
                    return {"request_id": request_id, "status": "IN_PROGRESS_OR_INTERRUPTED",
                            "partial_results": partial.get("results", []),
                            "agents_completed": len(partial.get("results", [])),
                            "agent_in_flight": partial.get("agent_in_flight"),
                            "automatic_replay": False}
                # Reject a new tick before any durable row or ledger event is created.
                # Existing request IDs above remain readable/idempotent during shutdown.
                if cancellation_event is not None and cancellation_event.is_set():
                    raise RuntimeError("supervisor_shutdown_requested_before_tick_start")
                db.execute("INSERT INTO runtime_supervisor_runs VALUES (?,?,?,?,?)",
                           (request_id, "RUNNING", json.dumps({"request_id":request_id,"results":[],
                            "agents_considered":0,"agent_in_flight":None,"continuous_supervision":False},
                            sort_keys=True), utc_now(), None))
                self.ledger.append_in_transaction(db,actor_id=self.owner_id,actor_version="owner-session",
                    domain="operations",event_type="runtime.supervisor.tick_started",
                    aggregate_id=request_id,correlation_id=request_id,
                    payload={"max_agents":max_agents,"configured_agents":len(self.agent_ids),
                             "continuous_supervision":False})
            results: list[dict[str, Any]] = []
        for agent_id in self.agent_ids[:max_agents]:
            if cancellation_event is not None and cancellation_event.is_set():
                break
            partial = {"request_id":request_id,"status":"RUNNING","agents_considered":len(results),
                "results":results,"agent_in_flight":agent_id,"continuous_supervision":False}
            self._persist_progress(request_id=request_id,payload=partial,
                event_type="runtime.supervisor.agent_started",
                event_payload={"agent_id":agent_id,"completed_agents":len(results)})
            try:
                token = self.session_issuer(agent_id)
                if cancellation_event is not None and cancellation_event.is_set():
                    raise RuntimeError("supervisor_cancelled_before_agent_execution")
                if getattr(self.runtime,"supports_cancellation_event",False) is True:
                    result = self.runtime.execute_one(session_token=token,cancellation_event=cancellation_event)
                else:
                    result = self.runtime.execute_one(session_token=token)
                item = {"agent_id":agent_id,
                    "status":"IDLE" if result is None else result.get("status","UNKNOWN"),
                    "task_id":None if result is None else result.get("task_id"),
                    "run_id":None if result is None else result.get("run_id"),
                    "artifact_hash":None if result is None else result.get("artifact_hash"),
                    "error":None}
            except Exception as exc:
                item = {"agent_id":agent_id,"status":"ERROR","task_id":None,
                    "run_id":None,"artifact_hash":None,"error":type(exc).__name__}
            results.append(item)
            partial = {"request_id":request_id,"status":"RUNNING","agents_considered":len(results),
                "results":results,"agent_in_flight":None,"continuous_supervision":False}
            self._persist_progress(request_id=request_id,payload=partial,
                event_type="runtime.supervisor.agent_finished",
                event_payload={"agent_id":agent_id,"status":item["status"],
                    "task_id":item["task_id"],"run_id":item["run_id"],
                    "artifact_hash":item["artifact_hash"],"error":item["error"],
                    "completed_agents":len(results)})
        cancelled = cancellation_event is not None and cancellation_event.is_set()
        summary = {"request_id":request_id,"status":"CANCELLED" if cancelled else "COMPLETED",
            "agents_considered":len(results),
            "tasks_claimed":sum(1 for item in results if item["task_id"]),
            "awaiting_review":sum(1 for item in results if item["status"]=="AWAITING_REVIEW"),
            "idle_agents":sum(1 for item in results if item["status"]=="IDLE"),
            "errors":sum(1 for item in results if item["status"]=="ERROR"),
            "results":results,"agent_in_flight":None,"continuous_supervision":False}
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            changed=db.execute("""UPDATE runtime_supervisor_runs
                SET status=?,result_json=?,completed_at=? WHERE request_id=? AND status='RUNNING'""",
                (summary["status"],json.dumps(summary,sort_keys=True),utc_now(),request_id)).rowcount
            if changed != 1:
                raise RuntimeError("Supervisor tick state changed unexpectedly")
            self.ledger.append_in_transaction(db,actor_id=self.owner_id,actor_version="owner-session",
                domain="operations",event_type="runtime.supervisor.tick_cancelled" if cancelled
                    else "runtime.supervisor.tick_completed",
                aggregate_id=request_id,correlation_id=request_id,
                payload={"agents_considered":summary["agents_considered"],
                    "tasks_claimed":summary["tasks_claimed"],"awaiting_review":summary["awaiting_review"],
                    "idle_agents":summary["idle_agents"],"errors":summary["errors"],
                    "automatic_replay":False})
        return summary

    def resolve_interrupted_authenticated(self, *, owner_sessions: Any, owner_session: str,
            request_id: str, decision: str, evidence_refs: list[str],
            uncertain_side_effects_disposition: str | None = None) -> dict[str, Any]:
        """Resolve a supervisor tick with Owner verification in its write transaction."""
        return self.resolve_interrupted(owner_principal={"role":"OWNER","actor_id":self.owner_id},
            request_id=request_id,decision=decision,evidence_refs=evidence_refs,
            uncertain_side_effects_disposition=uncertain_side_effects_disposition,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def resolve_interrupted(self, *, owner_principal: dict[str, Any], request_id: str,
                             decision: str, evidence_refs: list[str],
                             uncertain_side_effects_disposition: str | None = None,
                             _owner_sessions: Any = None,
                             _owner_session: str | None = None) -> dict[str, Any]:
        """Owner-close an interrupted tick without replay; uncertain effects stay held."""
        if _owner_sessions is None and (not isinstance(owner_principal, dict)
                or owner_principal.get("role") != "OWNER"
                or owner_principal.get("actor_id") != self.owner_id):
            raise PermissionError("Only the authenticated configured Owner may reconcile a supervisor tick")
        if not isinstance(request_id, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", request_id):
            raise ValueError("A bounded request_id is required")
        if decision != "CLOSE_WITHOUT_REPLAY":
            raise ValueError("Only CLOSE_WITHOUT_REPLAY is supported")
        if not isinstance(evidence_refs, list) or not evidence_refs or len(evidence_refs) > 32:
            raise ValueError("One to 32 reconciliation evidence references are required")
        if any(not isinstance(ref, str) or not ref.strip() or len(ref) > 1024
               or any(ord(ch) < 32 for ch in ref) for ref in evidence_refs):
            raise ValueError("Reconciliation evidence references are invalid")
        if len(set(evidence_refs)) != len(evidence_refs):
            raise ValueError("Duplicate reconciliation evidence references are prohibited")
        if uncertain_side_effects_disposition not in {None, "HOLD_FOR_MANUAL_REVIEW"}:
            raise ValueError("Uncertain side effects may only remain held for manual review")
        if Path(self.ledger.database).resolve() != Path(self.database).resolve():
            raise RuntimeError("Runtime supervisor and event ledger must share one database for atomic transitions")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
            row = db.execute("SELECT status,result_json FROM runtime_supervisor_runs WHERE request_id=?",
                             (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
            payload = json.loads(row[1]) if row[1] else {"request_id": request_id}
            if row[0] == "RECONCILED_NO_REPLAY":
                same = (payload.get("reconciliation_evidence_refs") == evidence_refs
                        and payload.get("reconciliation_decision") == decision)
                if not same:
                    raise ValueError("A reconciled tick is immutable; evidence or decision differs")
                return {"request_id": request_id, "status": row[0],
                    "evidence_refs": evidence_refs, "agent_in_flight": payload.get("agent_in_flight"),
                    "completed_agents": len(payload.get("results", [])),
                    "uncertain_side_effects_disposition": payload.get("uncertain_side_effects_disposition", "NOT_APPLICABLE"),
                    "uncertain_side_effects_review_required": bool(payload.get("agent_in_flight")),
                    "automatic_replay": False, "idempotent_replay": True}
            if row[0] != "RUNNING":
                raise ValueError("Only an interrupted RUNNING tick can be reconciled")
            uncertain_agent = payload.get("agent_in_flight")
            if uncertain_agent and uncertain_side_effects_disposition != "HOLD_FOR_MANUAL_REVIEW":
                raise ValueError("An in-flight agent is uncertain; explicit HOLD_FOR_MANUAL_REVIEW acknowledgement is required")
            completed_agents = len(payload.get("results", []))
            payload.update({"status": "RECONCILED_NO_REPLAY",
                "reconciliation_decision": decision,
                "reconciliation_evidence_refs": evidence_refs,
                "uncertain_side_effects_disposition": "HOLD_FOR_MANUAL_REVIEW" if uncertain_agent else "NOT_APPLICABLE",
                "automatic_replay": False})
            changed = db.execute("""UPDATE runtime_supervisor_runs
                SET status='RECONCILED_NO_REPLAY',result_json=?,completed_at=?
                WHERE request_id=? AND status='RUNNING'""",
                (json.dumps(payload, sort_keys=True), utc_now(), request_id)).rowcount
            if changed != 1:
                raise ValueError("Supervisor tick changed during reconciliation")
            self.ledger.append_in_transaction(db,actor_id=self.owner_id,actor_version="owner-session",
                domain="operations",event_type="runtime.supervisor.tick_reconciled",
                aggregate_id=request_id,correlation_id=request_id,
                payload={"decision":decision,"evidence_refs":evidence_refs,
                    "agent_in_flight":uncertain_agent,"completed_agents":completed_agents,
                    "uncertain_side_effects_disposition":payload["uncertain_side_effects_disposition"],
                    "uncertain_side_effects_review_required":bool(uncertain_agent),
                    "automatic_replay":False})
        return {"request_id": request_id, "status": "RECONCILED_NO_REPLAY",
            "evidence_refs": evidence_refs, "agent_in_flight":uncertain_agent,
            "completed_agents":completed_agents,
            "uncertain_side_effects_disposition":payload["uncertain_side_effects_disposition"],
            "uncertain_side_effects_review_required":bool(uncertain_agent),
            "automatic_replay": False, "idempotent_replay": False}

    def recent_runs(self, *, limit: int = 20, owner_sessions=None,
                    owner_session: str | None = None) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit must be 1–100")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            if owner_sessions is not None or owner_session is not None:
                if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
                    raise PermissionError("Trusted OwnerSessionAuthority is required")
                if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
                    raise ValueError("OwnerSessionAuthority and RuntimeSupervisor must share one database")
                identity = owner_sessions.verify(owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
            rows = db.execute("""SELECT request_id,status,result_json,started_at,completed_at
                FROM runtime_supervisor_runs ORDER BY started_at DESC LIMIT ?""", (limit,)).fetchall()
        return [{"request_id": row[0], "status": row[1],
            "result": json.loads(row[2]) if row[2] else None,
            "started_at": row[3], "completed_at": row[4]} for row in rows]
