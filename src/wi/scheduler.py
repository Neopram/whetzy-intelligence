"""Durable, lease-based WI task queue primitives.

The scheduler records and leases work; it does not execute tools, call models or bypass
MissionStore approvals. A worker must authenticate separately before claiming or acting.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import secrets
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now
from .missions import MissionStore
from .clearance import (COMPARTMENT_MINIMUM_CLEARANCE, DATA_CLASS_MINIMUM_CLEARANCE,
                        RISK_ORDER, authorize_clearance)


_SENSITIVE_KEYS = {"api_key", "apikey", "access_token", "refresh_token", "token",
                   "password", "secret", "client_secret", "private_key",
                   "authorization", "cookie", "set_cookie"}
_RETRYABLE_ERROR_CODES = {"transient", "transient_error", "provider_timeout",
                          "provider_unavailable", "rate_limited", "transient_io"}
_TERMINAL_ERROR_CODES = {"runtime_denied", "no_eligible_model", "execution_cancelled",
                         "invalid_task_payload", "policy_denied"}
_UNCERTAIN_ERROR_CODES = {"provider_outcome_unknown", "provider_result_uncommitted"}


def _validate_task_payload(value: Any, path: str = "payload") -> None:
    """Reject secret-bearing keys and oversized/non-serializable task payloads."""
    if isinstance(value, dict):
        for key, nested in value.items():
            normalized = str(key).strip().lower().replace("-", "_")
            if normalized in _SENSITIVE_KEYS:
                raise ValueError(f"Secret-bearing field is prohibited in task payload: {path}.{key}")
            _validate_task_payload(nested, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, nested in enumerate(value):
            _validate_task_payload(nested, f"{path}[{index}]")


def _safe_code(value: str, label: str) -> str:
    """Restrict error/reason metadata to short non-secret machine codes."""
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", value):
        raise ValueError(f"{label} must be a short sanitized machine code")
    return value


def _lease_matches(task: dict[str, Any], agent_id: str, token: Any) -> bool:
    stored = task.get("lease_token")
    return (
        task.get("lease_owner") == agent_id
        and isinstance(stored, str) and isinstance(token, str)
        and 32 <= len(token) <= 128
        and secrets.compare_digest(stored, token)
    )


class TaskScheduler:
    """Persist queued tasks, leases, safe checkpoints and independently accepted results."""

    def __init__(self, database: str | Path, ledger: EventLedger,
                 missions: MissionStore, *, owner_id: str):
        if not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(Path(database).resolve())
        ledger_database = str(Path(ledger.database).resolve())
        mission_database = str(Path(missions.database).resolve())
        if self.database != ledger_database or self.database != mission_database:
            raise ValueError("TaskScheduler, MissionStore and EventLedger must use the same SQLite database")
        self.ledger = ledger
        self.missions = missions
        self.owner_id = owner_id
        # Production hosts inject the authenticated runtime authority after constructing
        # the scheduler. When present, raw reviewer/evaluator IDs are never trusted.
        self.runtime_sessions = None
        # The canonical runtime host injects the same Academy evidence registry
        # used by AgentRuntime; reviewer qualification must share its freshness rules.
        self.knowledge_registry = None
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            # Serialize legacy-column upgrades across concurrent process startup.
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS task_queue (
                task_id TEXT PRIMARY KEY, mission_id TEXT NOT NULL, title TEXT NOT NULL,
                department TEXT NOT NULL, assigned_agent_id TEXT NOT NULL, required_skill TEXT NOT NULL,
                status TEXT NOT NULL, payload_json TEXT NOT NULL, checkpoint_ref TEXT,
                checkpoint_hash TEXT, attempt_count INTEGER NOT NULL, max_attempts INTEGER NOT NULL,
                lease_owner TEXT, lease_expires_at TEXT, lease_token TEXT, evidence_refs_json TEXT NOT NULL,
                depends_on_json TEXT NOT NULL DEFAULT '[]',
                next_attempt_at TEXT,
                last_error TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(task_queue)")}
            if "lease_token" not in columns:
                db.execute("ALTER TABLE task_queue ADD COLUMN lease_token TEXT")
            if "depends_on_json" not in columns:
                db.execute("ALTER TABLE task_queue ADD COLUMN depends_on_json TEXT NOT NULL DEFAULT '[]'")
            if "next_attempt_at" not in columns:
                db.execute("ALTER TABLE task_queue ADD COLUMN next_attempt_at TEXT")
            db.execute("""CREATE TABLE IF NOT EXISTS task_submissions(
                task_id TEXT NOT NULL, attempt_count INTEGER NOT NULL, agent_id TEXT NOT NULL, artifact_ref TEXT NOT NULL,
                artifact_hash TEXT NOT NULL, submitted_at TEXT NOT NULL, review_status TEXT NOT NULL,
                PRIMARY KEY(task_id,attempt_count))""")
            db.execute("""CREATE TABLE IF NOT EXISTS task_lease_reconciliations(
                task_id TEXT NOT NULL, attempt_count INTEGER NOT NULL, decision TEXT NOT NULL,
                disposition TEXT NOT NULL, evidence_refs_json TEXT NOT NULL, recorded_at TEXT NOT NULL,
                PRIMARY KEY(task_id,attempt_count))""")
            expected = {
                "task_queue": {"task_id","mission_id","title","department","assigned_agent_id",
                    "required_skill","status","payload_json","checkpoint_ref","checkpoint_hash",
                    "attempt_count","max_attempts","lease_owner","lease_expires_at","lease_token",
                    "evidence_refs_json","depends_on_json","next_attempt_at","last_error","created_at","updated_at"},
                "task_submissions": {"task_id","attempt_count","agent_id","artifact_ref","artifact_hash",
                    "submitted_at","review_status"},
                "task_lease_reconciliations": {"task_id","attempt_count","decision","disposition",
                    "evidence_refs_json","recorded_at"},
            }
            for table, required in expected.items():
                actual = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
                missing = required - actual
                if missing:
                    raise RuntimeError(f"Legacy {table} schema is missing required columns: "
                        + ", ".join(sorted(missing)))
            db.execute("CREATE INDEX IF NOT EXISTS idx_task_queue_claim ON task_queue(status, assigned_agent_id, created_at)")

    def enqueue(self, *, task_id: str, mission_id: str, title: str, department: str,
                assigned_agent_id: str, required_skill: str, payload: dict[str, Any],
                max_attempts: int = 3, depends_on: list[str] | None = None,
                actor_id: str, actor_version: str) -> dict[str, Any]:
        """Queue a task only after its parent mission has reached QUEUED."""
        fields = (task_id, mission_id, title, department, assigned_agent_id, required_skill, actor_id)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("Task identity fields must be non-empty strings")
        if not isinstance(payload, dict):
            raise ValueError("Task payload must be an object")
        _validate_task_payload(payload)
        compartment = payload.get("compartment")
        risk_level = payload.get("risk_level")
        data_class = payload.get("data_class")
        if not isinstance(compartment, str) or compartment not in COMPARTMENT_MINIMUM_CLEARANCE:
            raise ValueError("Task payload requires a recognized security compartment")
        if not isinstance(risk_level, str) or risk_level not in RISK_ORDER or risk_level == "R5":
            raise ValueError("Agent task payload requires a permitted R0-R4 risk level")
        if not isinstance(data_class, str) or data_class not in DATA_CLASS_MINIMUM_CLEARANCE:
            raise ValueError("Task payload requires a recognized PUBLIC/INTERNAL/CONFIDENTIAL/RESTRICTED data class")
        dependencies=[] if depends_on is None else depends_on
        if not isinstance(dependencies,list) or any(not isinstance(item,str) or not item.strip() for item in dependencies):
            raise ValueError("depends_on must be a list of non-empty task IDs")
        if len(dependencies)!=len(set(dependencies)) or task_id in dependencies:
            raise ValueError("depends_on must contain unique task IDs and cannot include the task itself")
        payload_json = canonical_json(payload)
        if len(payload_json.encode("utf-8")) > 32768:
            raise ValueError("Task payload exceeds the 32 KiB metadata limit")
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or not 1 <= max_attempts <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        mission = self.missions.get(mission_id)
        if mission.status != "QUEUED":
            raise PermissionError("Parent mission must be queued with all required approvals")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            # The earlier MissionStore read is only a fast precheck. Revalidate the
            # persisted parent mission and dependencies under the queue write lock.
            mission_row = db.execute("SELECT status,department FROM missions WHERE mission_id=?",
                (mission_id,)).fetchone()
            if mission_row is None or mission_row[0] != "QUEUED" or mission_row[1] != department:
                raise PermissionError("Parent mission must still be QUEUED in the matching department")
            if dependencies:
                placeholders=",".join("?" for _ in dependencies)
                rows=db.execute(f"SELECT task_id,mission_id FROM task_queue WHERE task_id IN ({placeholders})",
                    tuple(dependencies)).fetchall()
                found={row[0] for row in rows if row[1]==mission_id}
                if found!=set(dependencies):
                    raise ValueError("Every dependency must already exist in the same mission; enqueue plans in topological order")
            db.execute("""INSERT INTO task_queue
                (task_id,mission_id,title,department,assigned_agent_id,required_skill,status,
                 payload_json,checkpoint_ref,checkpoint_hash,attempt_count,max_attempts,
                 lease_owner,lease_expires_at,lease_token,evidence_refs_json,depends_on_json,last_error,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (task_id, mission_id, title, department, assigned_agent_id, required_skill,
                 "QUEUED", payload_json, None, None, 0, max_attempts,
                 None, None, None, "[]", canonical_json(dependencies), None, now, now))
            event = self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version=actor_version,
                domain=department,event_type="task.queued",aggregate_id=task_id,correlation_id=mission_id,
                payload={"mission_id":mission_id,"assigned_agent_id":assigned_agent_id,
                         "required_skill":required_skill,"max_attempts":max_attempts,"depends_on":dependencies})
        return self.get(task_id) | {"event_id": event.event_id,
                                    "automatic_replay": False, "automatic_execution": False}

    def claim_next(self, *, agent_id: str, runtime_version: str,
                   session_token: str | None = None,
                   lease_seconds: int = 60) -> dict[str, Any] | None:
        """Atomically authenticate the Agent and lease its next eligible task."""
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("agent_id is required")
        if not isinstance(runtime_version, str) or not runtime_version.strip():
            raise ValueError("runtime_version is required")
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or not 5 <= lease_seconds <= 3600:
            raise ValueError("lease_seconds must be between 5 and 3600")
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat(timespec="microseconds").replace("+00:00", "Z")
        expires = (now_dt + timedelta(seconds=lease_seconds)).isoformat(timespec="microseconds").replace("+00:00", "Z")
        lease_token = secrets.token_urlsafe(32)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            principal = self._verify_agent_session_in_transaction(
                db, session_token=session_token, agent_id=agent_id, runtime_version=runtime_version)
            candidates = db.execute("""SELECT task_id, mission_id, department, attempt_count, depends_on_json
                FROM task_queue WHERE status='QUEUED' AND assigned_agent_id=?
                AND (next_attempt_at IS NULL OR next_attempt_at<=?)
                ORDER BY created_at, task_id""", (principal.agent_id, now)).fetchall()
            row = None
            for candidate in candidates:
                dependencies=json.loads(candidate[4] or "[]")
                if dependencies:
                    placeholders=",".join("?" for _ in dependencies)
                    dependency_rows=db.execute(
                        f"SELECT task_id,status FROM task_queue WHERE mission_id=? AND task_id IN ({placeholders})",
                        (candidate[1],*dependencies)).fetchall()
                    states={item[0]:item[1] for item in dependency_rows}
                    if len(states)!=len(dependencies) or any(states.get(dep)!="COMPLETED" for dep in dependencies):
                        continue
                row=candidate
                break
            if row is None:
                return None
            changed = db.execute("""UPDATE task_queue SET status='RUNNING', lease_owner=?,
                lease_expires_at=?, lease_token=?, next_attempt_at=NULL,
                attempt_count=attempt_count+1, updated_at=?
                WHERE task_id=? AND status='QUEUED'""",
                (agent_id, expires, lease_token, now, row[0])).rowcount
            if not changed:
                return None
            event = self.ledger.append_in_transaction(db,actor_id=agent_id,actor_version=runtime_version,
                domain=row[2],event_type="task.lease.claimed",aggregate_id=row[0],correlation_id=row[1],
                payload={"lease_expires_at":expires,"attempt":row[3]+1})
        return self._get(row[0], include_lease_token=True) | {"event_id": event.event_id}

    def _verify_agent_session_in_transaction(self, db: sqlite3.Connection, *,
            session_token: str | None, agent_id: str, runtime_version: str):
        """Verify a live Agent principal on the same connection as a lease mutation."""
        if not db.in_transaction:
            raise RuntimeError("Agent authorization requires the consuming scheduler transaction")
        if self.runtime_sessions is None or not isinstance(session_token, str) or not session_token:
            raise PermissionError("A live authenticated Agent session is required for this lease transition")
        if Path(getattr(self.runtime_sessions, "database", "")).resolve() != Path(self.database).resolve():
            raise PermissionError("RuntimeSessionAuthority must use the scheduler's canonical database")
        _, principal = self.runtime_sessions.verify(session_token, _connection=db)
        if principal.agent_id != agent_id or principal.runtime_version != runtime_version:
            raise PermissionError("Lease transition session does not match the Agent identity")
        return principal

    def _atomic_transition(self, *, event_kwargs: dict[str, Any], mutate,
                           extra_event_kwargs: dict[str, Any] | None = None,
                           additional_event_kwargs: list[dict[str, Any]] | None = None,
                           agent_session: tuple[str | None, str, str] | None = None) -> Any:
        """Commit an authorized task mutation and its ledger events atomically."""
        if Path(self.ledger.database).resolve() != Path(self.database).resolve():
            raise RuntimeError("Scheduler and event ledger must share one database for atomic transitions")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if agent_session is not None:
                self._verify_agent_session_in_transaction(db,
                    session_token=agent_session[0], agent_id=agent_session[1],
                    runtime_version=agent_session[2])
            result = mutate(db)
            event = self.ledger.append_in_transaction(db, **event_kwargs)
            if extra_event_kwargs is not None:
                self.ledger.append_in_transaction(db, **extra_event_kwargs)
            for additional in additional_event_kwargs or []:
                self.ledger.append_in_transaction(db, **additional)
            return event if result is None else (event, result)
    def heartbeat(self, *, task_id: str, agent_id: str, runtime_version: str,
                  lease_token: str, session_token: str | None = None,
                  lease_seconds: int = 60) -> dict[str, Any]:
        """Extend a lease only with the unguessable token issued for this attempt."""
        task = self._get(task_id, include_lease_token=True)
        if task["status"] != "RUNNING" or not _lease_matches(task, agent_id, lease_token):
            raise PermissionError("Agent does not own the current fenced task lease")
        if task["lease_expires_at"] and task["lease_expires_at"] < utc_now():
            raise PermissionError("Task lease has expired")
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or not 5 <= lease_seconds <= 3600:
            raise ValueError("lease_seconds must be between 5 and 3600")
        now_dt = datetime.now(timezone.utc)
        expires = (now_dt + timedelta(seconds=lease_seconds)).isoformat(timespec="microseconds").replace("+00:00", "Z")
        now = utc_now()
        def mutate(db):
            changed = db.execute("""UPDATE task_queue SET lease_expires_at=?, updated_at=?
                WHERE task_id=? AND status='RUNNING' AND lease_owner=? AND lease_token=? AND lease_expires_at>=?""",
                (expires, now, task_id, agent_id, lease_token, now)).rowcount
            if changed != 1:
                raise PermissionError("Task lease expired or was superseded before heartbeat")
        self._atomic_transition(event_kwargs={"actor_id":agent_id,"actor_version":runtime_version,
            "domain":task["department"],"event_type":"task.lease.renewed","aggregate_id":task_id,
            "correlation_id":task["mission_id"],"payload":{"lease_expires_at":expires}},mutate=mutate,
            agent_session=(session_token,agent_id,runtime_version))
        return self.get(task_id)

    def checkpoint(self, *, task_id: str, agent_id: str, runtime_version: str,
                   lease_token: str, artifact_ref: str,
                   session_token: str | None = None) -> dict[str, Any]:
        """Persist an artifact reference and checksum, never raw private model context."""
        if not isinstance(artifact_ref, str) or not artifact_ref.strip() or len(artifact_ref) > 1024:
            raise ValueError("artifact_ref must be a non-empty reference no longer than 1024 characters")
        task = self._get(task_id, include_lease_token=True)
        if task["status"] != "RUNNING" or not _lease_matches(task, agent_id, lease_token):
            raise PermissionError("Agent does not own the current fenced task lease")
        now = utc_now()
        if task["lease_expires_at"] and task["lease_expires_at"] < now:
            raise PermissionError("Task lease has expired")
        digest = hashlib.sha256(artifact_ref.encode("utf-8")).hexdigest()
        def mutate(db):
            changed = db.execute("""UPDATE task_queue SET checkpoint_ref=?, checkpoint_hash=?, updated_at=?
                WHERE task_id=? AND status='RUNNING' AND lease_owner=? AND lease_token=? AND lease_expires_at>=?""",
                (artifact_ref, digest, now, task_id, agent_id, lease_token, now)).rowcount
            if changed != 1:
                raise PermissionError("Task lease expired or was superseded before checkpoint")
        event = self._atomic_transition(event_kwargs={"actor_id":agent_id,"actor_version":runtime_version,
            "domain":task["department"],"event_type":"task.checkpoint.saved","aggregate_id":task_id,
            "correlation_id":task["mission_id"],"payload":{"checkpoint_hash":digest}},mutate=mutate,
            agent_session=(session_token,agent_id,runtime_version))
        return self.get(task_id) | {"event_id": event.event_id,
            "automatic_replay": False, "automatic_execution": False}


    def submit_for_review(self, *, task_id: str, agent_id: str, runtime_version: str,
                          lease_token: str, artifact_ref: str, artifact_hash: str,
                          evidence_refs: list[str], runtime_run: dict[str, Any] | None = None,
                          session_token: str | None = None) -> dict[str, Any]:
        """Atomically release the lease, create the submission/run record and append audit events."""
        task = self._get(task_id, include_lease_token=True)
        if task["status"] != "RUNNING" or not _lease_matches(task, agent_id, lease_token):
            raise PermissionError("Agent does not own the current fenced task lease")
        if task["lease_expires_at"] and task["lease_expires_at"] < utc_now():
            raise PermissionError("Task lease has expired")
        if not artifact_ref or len(artifact_ref) > 1024 or not re.fullmatch(r"[a-f0-9]{64}", artifact_hash):
            raise ValueError("Valid artifact reference and SHA-256 required")
        if not evidence_refs or any(not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ValueError("Evidence references required")
        if runtime_run is not None:
            required = ("run_id", "provider", "model_id", "status", "created_at")
            if not isinstance(runtime_run, dict) or any(
                not isinstance(runtime_run.get(key), str) or not runtime_run[key].strip()
                for key in required
            ):
                raise ValueError("Runtime run metadata is incomplete")
            if runtime_run["status"] != "AWAITING_REVIEW":
                raise ValueError("Runtime run must enter AWAITING_REVIEW with its task submission")
            if runtime_run.get("context_manifest_hash") is not None and not re.fullmatch(
                    r"[a-f0-9]{64}",runtime_run["context_manifest_hash"]):
                raise ValueError("Runtime context manifest hash must be SHA-256")
            if runtime_run.get("skill_assessment_id") is not None and (
                    not isinstance(runtime_run["skill_assessment_id"],str)
                    or not runtime_run["skill_assessment_id"].strip()
                    or len(runtime_run["skill_assessment_id"])>256):
                raise ValueError("Runtime skill assessment identity must be bounded metadata")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if self.runtime_sessions is None or not isinstance(session_token,str) or not session_token:
                raise PermissionError("A live authenticated Agent session is required for task submission")
            _, principal = self.runtime_sessions.verify(session_token,_connection=db)
            if principal.agent_id != agent_id or principal.runtime_version != runtime_version:
                raise PermissionError("Task submission session does not match the leased Agent identity")
            db.execute("INSERT INTO task_submissions VALUES (?,?,?,?,?,?,?)",
                       (task_id, task["attempt_count"], agent_id, artifact_ref, artifact_hash, now, "PENDING"))
            changed = db.execute("""UPDATE task_queue SET status='AWAITING_REVIEW', lease_owner=NULL,
                lease_expires_at=NULL, lease_token=NULL, evidence_refs_json=?, checkpoint_ref=?,
                checkpoint_hash=?, updated_at=?
                WHERE task_id=? AND status='RUNNING' AND lease_owner=? AND lease_token=? AND lease_expires_at>=?""",
                (canonical_json(evidence_refs), artifact_ref, artifact_hash, now,
                 task_id, agent_id, lease_token, now)).rowcount
            if not changed:
                raise PermissionError("Task lease changed during submission")
            event = self.ledger.append_in_transaction(db,actor_id=agent_id,actor_version=runtime_version,
                domain=task["department"],event_type="task.submitted_for_review",aggregate_id=task_id,
                correlation_id=task["mission_id"],
                payload={"artifact_hash":artifact_hash,"evidence_refs":evidence_refs})
            if runtime_run is not None:
                db.execute("INSERT INTO runtime_runs VALUES (?,?,?,?,?,?,?,?,?)",
                    (runtime_run["run_id"],task_id,agent_id,runtime_run["provider"],runtime_run["model_id"],
                     runtime_run["status"],artifact_ref,artifact_hash,runtime_run["created_at"]))
                run_event_payload={"run_id":runtime_run["run_id"],"artifact_hash":artifact_hash,
                    "provider":runtime_run["provider"],"model_id":runtime_run["model_id"]}
                if runtime_run.get("context_manifest_hash") is not None:
                    run_event_payload["context_manifest_hash"]=runtime_run["context_manifest_hash"]
                if runtime_run.get("skill_assessment_id") is not None:
                    run_event_payload["skill_assessment_id"]=runtime_run["skill_assessment_id"]
                run_event = self.ledger.append_in_transaction(db,actor_id=agent_id,actor_version=runtime_version,
                    domain=task["department"],event_type="runtime.result.persisted",aggregate_id=task_id,
                    correlation_id=task["mission_id"],payload=run_event_payload)
            else:
                run_event = None
        result = self.get(task_id) | {"event_id": event.event_id}
        if run_event is not None:
            result["runtime_event_id"] = run_event.event_id
        return result

    def _resolve_independent_reviewer(self, *, task: dict[str, Any], session_token: str | None,
                                     supplied_id: str | None, supplied_version: str | None,
                                     purpose: str, task_author_id: str,
                                     _connection: sqlite3.Connection | None = None) -> tuple[str, str, dict[str, Any]]:
        """Resolve a reviewer from a live signed session, never from caller-supplied labels."""
        if self.runtime_sessions is None:
            raise PermissionError("Task acceptance is disabled until a runtime session authority is configured")
        else:
            if not isinstance(session_token, str) or not session_token:
                raise PermissionError("A live authenticated reviewer session is required")
            _, principal = (self.runtime_sessions.verify(session_token, _connection=_connection)
                if _connection is not None else self.runtime_sessions.verify(session_token))
            reviewer_id = principal.agent_id
            reviewer_version = principal.runtime_version
            if supplied_id is not None and supplied_id != reviewer_id:
                raise PermissionError("Caller-supplied reviewer identity does not match the authenticated session")
            if supplied_version is not None and supplied_version != reviewer_version:
                raise PermissionError("Caller-supplied reviewer version does not match the authenticated session")
            if not isinstance(task_author_id, str) or not task_author_id.strip():
                raise PermissionError("Verified submission author identity is required for independent review")
            if reviewer_id == task_author_id:
                raise PermissionError("Task author cannot independently review the submission")
            if task.get("department") not in principal.departments:
                raise PermissionError("Reviewer is not authorized for this task department")
            payload = task.get("payload")
            if payload is None and isinstance(task.get("payload_json"), str):
                try:
                    payload = json.loads(task["payload_json"])
                except (TypeError, ValueError):
                    payload = None
            if not isinstance(payload, dict):
                raise PermissionError("Task security scope is unavailable; reviewer access defaults to deny")
            clearance = authorize_clearance(
                level=getattr(principal, "clearance_level", None),
                compartments=getattr(principal, "compartments", ()),
                required_compartment=payload.get("compartment"),
                risk=payload.get("risk_level"),
                data_class=payload.get("data_class"))
            if not clearance.allowed:
                raise PermissionError(
                    "Reviewer lacks the clearance or compartment required for this task: "
                    + clearance.reason)
            review_skills = {"audit", "independent-review"} & set(principal.skills)
            if not review_skills:
                raise PermissionError("Reviewer lacks an audit or independent-review skill grant")
            if _connection is None or not _connection.in_transaction:
                raise PermissionError("Reviewer qualification requires the active review transaction")
            registry=self.knowledge_registry
            if (registry is None or not callable(
                    getattr(registry,"latest_assessment_in_transaction",None))
                    or Path(getattr(registry,"database","")).resolve()!=Path(self.database).resolve()):
                raise PermissionError("Canonical KnowledgeRegistry is required for independent review")
            qualified_reviews=[]
            for review_skill in sorted(review_skills):
                assessment=registry.latest_assessment_in_transaction(
                    _connection,learner_id=reviewer_id,skill_id=review_skill,
                    runtime_version=reviewer_version)
                if (assessment is not None
                        and assessment.get("evaluator_id") != task_author_id):
                    qualified_reviews.append((review_skill,assessment))
            if not qualified_reviews:
                raise PermissionError(
                    "Reviewer qualification is missing, stale, version-mismatched or not independently assessed")
            review_skill,assessment=qualified_reviews[0]
            qualification = {"mode":"RUNTIME_SKILL_ASSESSMENT","skill_id":review_skill,
                "assessment_id":assessment["assessment_id"],
                "rubric_version":assessment["rubric_version"],
                "evidence_ref":assessment["evidence_ref"],
                "score":assessment["score"],"sample_size":assessment["sample_size"],
                "evaluator_id":assessment["evaluator_id"],
                "runtime_version":assessment["runtime_version"],
                "clearance":{"required_clearance":clearance.required_clearance,
                    "effective_clearance":clearance.effective_clearance,
                    "compartment":payload["compartment"],"risk":payload["risk_level"],
                    "data_class":payload["data_class"]}}
        if reviewer_id == task_author_id:
            raise PermissionError("Task author cannot independently review the submission")
        return reviewer_id, reviewer_version, qualification

    def review_submission(self, *, task_id: str, reviewer_id: str | None = None,
                          reviewer_version: str | None = None, reviewer_session: str | None = None,
                          decision: str, evidence_refs: list[str]) -> dict[str, Any]:
        """Accept/reject only through a live, qualified, independent runtime principal."""
        if decision not in {"ACCEPT", "REJECT"}:
            raise ValueError("ACCEPT/REJECT decision required")
        if not evidence_refs or any(not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ValueError("Independent review evidence required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            current = db.execute("""SELECT status,attempt_count,max_attempts,mission_id,
                department,assigned_agent_id,payload_json FROM task_queue WHERE task_id=?""", (task_id,)).fetchone()
            if current is None:
                raise KeyError(task_id)
            if current[0] != "AWAITING_REVIEW":
                raise ValueError("Task is not awaiting review")
            row = db.execute("""SELECT agent_id,artifact_ref,artifact_hash,review_status
                FROM task_submissions WHERE task_id=? AND attempt_count=?""",
                (task_id, current[1])).fetchone()
            if row is None or row[3] != "PENDING":
                raise ValueError("Submission missing or already reviewed")
            if not isinstance(row[0], str) or not row[0].strip():
                raise PermissionError("Verified submission author identity is unavailable")
            task = {"task_id":task_id,"status":current[0],"attempt_count":current[1],
                "max_attempts":current[2],"mission_id":current[3],"department":current[4],
                "assigned_agent_id":row[0],"payload_json":current[6]}
            reviewer_id, reviewer_version, reviewer_qualification = self._resolve_independent_reviewer(
                task=task, session_token=reviewer_session, supplied_id=reviewer_id,
                supplied_version=reviewer_version,
                purpose="submission_review", task_author_id=row[0],
                _connection=db)
            if row[0] == reviewer_id:
                raise PermissionError("Author cannot review own submission")
            status = "COMPLETED" if decision == "ACCEPT" else (
                "QUEUED" if task["attempt_count"] < task["max_attempts"] else "FAILED")
            reviewed_at = utc_now()
            changed = db.execute("""UPDATE task_submissions SET review_status=?
                WHERE task_id=? AND attempt_count=? AND review_status='PENDING'""",
                ("ACCEPTED" if decision == "ACCEPT" else "REJECTED",
                 task_id, task["attempt_count"])).rowcount
            if changed != 1:
                raise ValueError("Submission review state changed concurrently")
            changed = db.execute("""UPDATE task_queue SET status=?,last_error=?,updated_at=?
                WHERE task_id=? AND status='AWAITING_REVIEW'""",
                (status, None if decision == "ACCEPT" else "independent_review_rejected",
                 reviewed_at, task_id)).rowcount
            if changed != 1:
                raise ValueError("Task review state changed concurrently")
            runtime_runs_exists = db.execute("""SELECT 1 FROM sqlite_master
                WHERE type='table' AND name='runtime_runs'""").fetchone()
            if runtime_runs_exists:
                db.execute("UPDATE runtime_runs SET status=? WHERE task_id=?", (status, task_id))
            event = self.ledger.append_in_transaction(db,actor_id=reviewer_id,
                actor_version=reviewer_version,domain=task["department"],
                event_type="task.independent_review."+decision.lower(),
                aggregate_id=task_id,correlation_id=task["mission_id"],
                payload={"author_agent_id":row[0],"artifact_hash":row[2],
                    "evidence_refs":evidence_refs,
                    "reviewer_qualification":reviewer_qualification,"resulting_status":status})
        return self.get(task_id) | {"review_event_id": event.event_id,
            "artifact_ref": row[1], "artifact_hash": row[2]}

    def complete(self, *, task_id: str, agent_id: str, runtime_version: str,
                 lease_token: str, evaluator_id: str | None = None, evaluator_version: str | None = None,
                 evaluator_session: str | None = None,
                 evidence_refs: list[str], acceptance_passed: bool) -> dict[str, Any]:
        """Complete only with a live qualified evaluator, independent of the task author."""
        if not isinstance(acceptance_passed, bool) or acceptance_passed is not True:
            raise ValueError("Acceptance criteria must pass before completion")
        if not evidence_refs or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            raise ValueError("Completion requires evidence references")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM task_queue WHERE task_id=?", (task_id,)).fetchone()
            if row is None:
                raise KeyError(task_id)
            task = dict(row)
            if task["status"] != "RUNNING" or not _lease_matches(task, agent_id, lease_token):
                raise PermissionError("Agent does not own the current fenced task lease")
            if task["lease_expires_at"] and task["lease_expires_at"] < now:
                raise PermissionError("Task lease has expired")
            evaluator_id, evaluator_version, evaluator_qualification = self._resolve_independent_reviewer(
                task=task, session_token=evaluator_session, supplied_id=evaluator_id,
                supplied_version=evaluator_version, purpose="task_acceptance",
                task_author_id=agent_id, _connection=db)
            if evaluator_id == agent_id:
                raise PermissionError("Task completion requires an independent evaluator")
            changed = db.execute("""UPDATE task_queue SET status='COMPLETED', evidence_refs_json=?,
                lease_owner=NULL, lease_expires_at=NULL, lease_token=NULL, updated_at=?
                WHERE task_id=? AND status='RUNNING' AND lease_owner=? AND lease_token=? AND lease_expires_at>=?""",
                (canonical_json(evidence_refs), now, task_id, agent_id, lease_token, now)).rowcount
            if changed != 1:
                raise PermissionError("Task lease expired or was superseded before completion")
            runtime_runs_exists = db.execute("""SELECT 1 FROM sqlite_master
                WHERE type='table' AND name='runtime_runs'""").fetchone()
            if runtime_runs_exists:
                db.execute("UPDATE runtime_runs SET status='COMPLETED' WHERE task_id=?", (task_id,))
            event = self.ledger.append_in_transaction(db,
                actor_id=evaluator_id,actor_version=evaluator_version,domain=task["department"],
                event_type="task.accepted",aggregate_id=task_id,correlation_id=task["mission_id"],
                payload={"agent_id":agent_id,"evidence_refs":evidence_refs,
                    "acceptance_passed":True,"agent_runtime_version":runtime_version,
                    "evaluator_qualification":evaluator_qualification})
        return self.get(task_id) | {"event_id": event.event_id,
            "automatic_replay": False, "automatic_execution": False}

    def fail(self, *, task_id: str, agent_id: str, runtime_version: str,
             lease_token: str, error_code: str, session_token: str | None = None,
             runtime_failure_event: dict[str, Any] | None = None,
             additional_event_kwargs: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """Retry a failed task within its bounded attempt budget, else mark it failed."""
        task = self._get(task_id, include_lease_token=True)
        if task["status"] != "RUNNING" or not _lease_matches(task, agent_id, lease_token):
            raise PermissionError("Agent does not own the current fenced task lease")
        if task["lease_expires_at"] and task["lease_expires_at"] < utc_now():
            raise PermissionError("Task lease has expired")
        error_code = _safe_code(error_code, "error_code")
        transition_dt = datetime.now(timezone.utc)
        transition_at = transition_dt.isoformat(timespec="microseconds").replace("+00:00", "Z")
        next_attempt_at = None
        if error_code in _RETRYABLE_ERROR_CODES:
            if task["attempt_count"] < task["max_attempts"]:
                delay_seconds = min(300, 5 * (2 ** max(0, task["attempt_count"] - 1)))
                next_status = "QUEUED"
                next_attempt_at = (transition_dt + timedelta(seconds=delay_seconds)).isoformat(
                    timespec="microseconds").replace("+00:00", "Z")
            else:
                next_status = "FAILED"
        elif error_code in _TERMINAL_ERROR_CODES:
            next_status = "FAILED"
        elif error_code in _UNCERTAIN_ERROR_CODES:
            next_status = "BLOCKED_RECONCILIATION"
        else:
            # Unknown failure modes are not retried blindly. Owner must reconcile.
            next_status = "BLOCKED_RECONCILIATION"
        def mutate(db):
            changed = db.execute("""UPDATE task_queue SET status=?, lease_owner=NULL, lease_expires_at=NULL,
                lease_token=NULL, next_attempt_at=?, last_error=?, updated_at=?
                WHERE task_id=? AND status='RUNNING' AND lease_owner=? AND lease_token=? AND lease_expires_at>=?""",
                (next_status, next_attempt_at, error_code, transition_at, task_id, agent_id,
                 lease_token, transition_at)).rowcount
            if changed != 1:
                raise PermissionError("Task lease expired or was superseded before failure transition")
        event = self._atomic_transition(
            event_kwargs={"actor_id":agent_id,"actor_version":runtime_version,"domain":task["department"],
                "event_type":"task.failed","aggregate_id":task_id,"correlation_id":task["mission_id"],
                "payload":{"error_code":error_code,"next_status":next_status,
                           "attempt_count":task["attempt_count"],"next_attempt_at":next_attempt_at,
                           "retry_disposition":"BACKOFF_RETRY" if next_status=="QUEUED" else
                               "TERMINAL_FAILURE" if next_status=="FAILED" else "OWNER_RECONCILIATION_REQUIRED"}},
            mutate=mutate, extra_event_kwargs=runtime_failure_event,
            additional_event_kwargs=additional_event_kwargs,
            agent_session=(session_token,agent_id,runtime_version))
        return self.get(task_id) | {
            "event_id": event.event_id,
            "automatic_replay": False,
            "automatic_execution": False,
        }

    def cancel(self, *, task_id: str, owner_id: str,
               owner_sessions: Any, owner_session: str,
               reason_code: str) -> dict[str, Any]:
        """Cancel work only with a live canonical Owner session, fenced to the write transaction."""
        if owner_sessions is None or not isinstance(owner_session, str) or not owner_session:
            raise PermissionError("A live authenticated Owner session is required to cancel a task")
        if Path(getattr(owner_sessions, "database", "")).resolve() != Path(self.database).resolve():
            raise PermissionError("OwnerSessionAuthority must use the scheduler's canonical database")
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured Owner can cancel a task")
        reason_code = _safe_code(reason_code, "reason_code")
        cancelled_at = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id or identity.owner_id != owner_id:
                raise PermissionError("Authenticated session is not the configured Owner")
            task = db.execute("SELECT * FROM task_queue WHERE task_id=?", (task_id,)).fetchone()
            if task is None:
                raise KeyError(task_id)
            if task["status"] not in {"QUEUED", "RUNNING", "AWAITING_REVIEW"}:
                raise ValueError("Task cannot be cancelled from its current state")
            changed = db.execute("""UPDATE task_queue SET status='CANCELLED', lease_owner=NULL,
                lease_expires_at=NULL, lease_token=NULL, last_error=?, updated_at=?
                WHERE task_id=? AND updated_at=? AND status IN ('QUEUED','RUNNING','AWAITING_REVIEW')""",
                (reason_code, cancelled_at, task_id, task["updated_at"])).rowcount
            if changed != 1:
                raise ValueError("Task state changed concurrently during cancellation")
            self.ledger.append_in_transaction(db, actor_id=identity.owner_id, actor_version="owner",
                domain=task["department"], event_type="task.cancelled", aggregate_id=task_id,
                correlation_id=task["mission_id"], payload={"reason_code": reason_code})
        return self.get(task_id) | {
            "automatic_replay": False,
            "automatic_execution": False,
        }

    def reap_expired(self) -> list[dict[str, Any]]:
        """Recover expired leases; bounded attempts prevent infinite crash loops."""
        now = utc_now()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT * FROM task_queue WHERE status='RUNNING' AND lease_expires_at<?",
                              (now,)).fetchall()
        recovered = []
        for row in rows:
            with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                tables = {item[0] for item in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                reconciliation_required = False
                if "runtime_action_requests" in tables:
                    columns = {item[1] for item in db.execute(
                        "PRAGMA table_info(runtime_action_requests)")}
                    if "mission_id" not in columns:
                        reconciliation_required = db.execute(
                            "SELECT 1 FROM runtime_action_requests WHERE status IN ('IN_PROGRESS','UNCERTAIN') LIMIT 1"
                        ).fetchone() is not None
                    else:
                        # Legacy rows with unknown mission scope block recovery conservatively.
                        reconciliation_required = db.execute(
                            """SELECT 1 FROM runtime_action_requests
                               WHERE status IN ('IN_PROGRESS','UNCERTAIN')
                               AND (mission_id=? OR mission_id IS NULL) LIMIT 1""",
                            (row["mission_id"],)).fetchone() is not None
                # An expired lease cannot prove whether a provider/tool side effect occurred.
                # Never replay automatically, even when no action row is visible.
                unresolved_action_seen = reconciliation_required
                reconciliation_required = True
                next_status = "BLOCKED_RECONCILIATION"
                error_code = ("action_reconciliation_required" if unresolved_action_seen
                              else "lease_expired_owner_reconciliation_required")
                changed = db.execute("""UPDATE task_queue SET status=?, lease_owner=NULL, lease_expires_at=NULL, lease_token=NULL,
                    last_error=?, updated_at=? WHERE task_id=? AND status='RUNNING' AND lease_expires_at<?""",
                    (next_status, error_code, now, row["task_id"], now)).rowcount
                if not changed:
                    continue
                event = self.ledger.append_in_transaction(db,actor_id="WI-SCHEDULER",actor_version="core",
                    domain=row["department"],event_type="task.lease.expired",aggregate_id=row["task_id"],
                    correlation_id=row["mission_id"],
                    payload={"next_status":next_status,"attempt_count":row["attempt_count"],
                             "reconciliation_required":reconciliation_required})
            recovered.append(self.get(row["task_id"]) | {"event_id": event.event_id})
        return recovered

    def owner_release_after_reconciliation_authenticated(self, *, owner_sessions: Any,
            owner_session: str, task_id: str, decision: str,
            evidence_refs: list[str], uncertain_side_effects_disposition: str | None = None) -> dict[str, Any]:
        """Verify a durable owner session before changing a blocked task's queue state."""
        # Verification is repeated under the same BEGIN IMMEDIATE transaction as the
        # queue transition, so a concurrent revoke cannot race between auth and commit.
        return self.owner_release_after_reconciliation(task_id=task_id,
            owner_id=self.owner_id, owner_sessions=owner_sessions, owner_session=owner_session,
            decision=decision, evidence_refs=evidence_refs,
            uncertain_side_effects_disposition=uncertain_side_effects_disposition)

    def owner_release_after_reconciliation(self, *, task_id: str, owner_id: str,
                                            owner_sessions: Any, owner_session: str,
                                            decision: str, evidence_refs: list[str],
                                            uncertain_side_effects_disposition: str | None = None) -> dict[str, Any]:
        """Owner explicitly cancels or requeues a reconciliation-blocked task.

        Requeue is never automatic: the owner must explicitly request it, supply
        evidence, and all mission-scoped external actions must already be terminal.
        This method only changes queue state; it never invokes a model or tool.
        """
        if owner_sessions is None or not isinstance(owner_session, str) or not owner_session:
            raise PermissionError("A live authenticated Owner session is required for reconciliation release")
        if Path(getattr(owner_sessions, "database", "")).resolve() != Path(self.database).resolve():
            raise PermissionError("OwnerSessionAuthority must use the scheduler's canonical database")
        if owner_id != self.owner_id:
            raise PermissionError("Only the configured owner may release reconciliation-blocked work")
        if decision not in {"CANCEL", "REQUEUE_AFTER_RECONCILIATION"}:
            raise ValueError("Unsupported reconciliation release decision")
        if uncertain_side_effects_disposition != "HOLD_FOR_MANUAL_REVIEW":
            raise ValueError("Explicit HOLD_FOR_MANUAL_REVIEW disposition is required")
        if (not isinstance(evidence_refs, list) or not evidence_refs or len(evidence_refs) > 32
                or any(not isinstance(ref, str) or not ref.strip() or len(ref) > 1024
                       or any(ord(ch) < 32 for ch in ref) for ref in evidence_refs)
                or len(set(evidence_refs)) != len(evidence_refs)):
            raise ValueError("One or more bounded evidence references are required")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            identity = owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id or identity.owner_id != owner_id:
                raise PermissionError("Authenticated session is not the configured Owner")
            task = db.execute("SELECT * FROM task_queue WHERE task_id=?", (task_id,)).fetchone()
            if task is None:
                raise KeyError(task_id)
            evidence_json = canonical_json(evidence_refs)
            prior = db.execute("""SELECT attempt_count,decision,disposition,evidence_refs_json
                FROM task_lease_reconciliations WHERE task_id=? ORDER BY attempt_count DESC LIMIT 1""",
                (task_id,)).fetchone()
            if prior and prior[0] == task["attempt_count"]:
                if prior[1] == decision and prior[2] == uncertain_side_effects_disposition and prior[3] == evidence_json:
                    return self.get(task_id) | {
                        "automatic_replay": False,
                        "automatic_execution": False,
                    }
                raise ValueError("Expired-lease reconciliation is immutable once recorded")
            if task["status"] != "BLOCKED_RECONCILIATION":
                raise ValueError("Task is not blocked for reconciliation")
            if decision == "REQUEUE_AFTER_RECONCILIATION":
                tables = {row[0] for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                if "runtime_action_requests" in tables:
                    columns = {row[1] for row in db.execute(
                        "PRAGMA table_info(runtime_action_requests)")}
                    if "mission_id" not in columns:
                        unresolved = db.execute(
                            "SELECT 1 FROM runtime_action_requests WHERE status IN ('IN_PROGRESS','UNCERTAIN') LIMIT 1"
                        ).fetchone()
                    else:
                        unresolved = db.execute("""SELECT 1 FROM runtime_action_requests
                            WHERE status IN ('IN_PROGRESS','UNCERTAIN')
                            AND (mission_id=? OR mission_id IS NULL) LIMIT 1""",
                            (task["mission_id"],)).fetchone()
                    if unresolved:
                        raise ValueError("Mission still has an unresolved external action")
                # A terminal action record is not enough if its resource reservation
                # remains RESERVED. Requeue must wait for primary and auxiliary budget
                # reconciliation as well; otherwise capacity leaks and retries can
                # proceed while the prior attempt is still financially/accountingly open.
                if "resource_budget_reservations" in tables:
                    outstanding_primary = db.execute("""SELECT 1
                        FROM resource_budget_reservations
                        WHERE task_id=? AND status='RESERVED' LIMIT 1""",
                        (task["task_id"],)).fetchone()
                    if outstanding_primary:
                        raise ValueError("Task still has an outstanding primary resource budget reservation")
                if "resource_dimension_reservations" in tables:
                    outstanding_auxiliary = db.execute("""SELECT 1
                        FROM resource_dimension_reservations
                        WHERE status='RESERVED' AND correlation_id IN (?,?) LIMIT 1""",
                        (task["task_id"],task["mission_id"])).fetchone()
                    if outstanding_auxiliary:
                        raise ValueError("Task or mission still has an outstanding auxiliary resource budget reservation")
                if task["attempt_count"] >= task["max_attempts"]:
                    raise ValueError("Task retry budget is exhausted")
                next_status = "QUEUED"
                event_type = "task.reconciliation.owner_requeued"
            else:
                next_status = "CANCELLED"
                event_type = "task.reconciliation.owner_cancelled"
            existing_refs = json.loads(task["evidence_refs_json"])
            merged_refs = list(dict.fromkeys(existing_refs + evidence_refs))
            changed = db.execute("""UPDATE task_queue SET status=?,lease_owner=NULL,
                lease_expires_at=NULL,lease_token=NULL,next_attempt_at=NULL,
                last_error=?,evidence_refs_json=?,updated_at=?
                WHERE task_id=? AND status='BLOCKED_RECONCILIATION'""",
                (next_status, "owner_reconciliation_" + decision.lower(),
                 canonical_json(merged_refs), now, task_id)).rowcount
            if changed != 1:
                raise ValueError("Task state changed during owner reconciliation release")
            db.execute("INSERT INTO task_lease_reconciliations VALUES(?,?,?,?,?,?)",
                (task_id, task["attempt_count"], decision, uncertain_side_effects_disposition,
                 evidence_json, now))
            event = self.ledger.append_in_transaction(db,actor_id=identity.owner_id,actor_version="owner",
                domain=task["department"],event_type=event_type,aggregate_id=task_id,
                correlation_id=task["mission_id"],
                payload={"decision":decision,"evidence_refs":evidence_refs,
                         "uncertain_side_effects_disposition":uncertain_side_effects_disposition,
                         "automatic_replay":False,"automatic_execution":False})
        return self.get(task_id) | {
            "event_id": event.event_id,
            "automatic_replay": False,
            "automatic_execution": False,
        }

    def _get(self, task_id: str, *, include_lease_token: bool = False) -> dict[str, Any]:
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM task_queue WHERE task_id=?", (task_id,)).fetchone()
        if row is None:
            raise KeyError(task_id)
        result = dict(row)
        token = result.pop("lease_token", None)
        if include_lease_token:
            result["lease_token"] = token
        result["payload"] = json.loads(result.pop("payload_json"))
        result["evidence_refs"] = json.loads(result.pop("evidence_refs_json"))
        result["depends_on"] = json.loads(result.pop("depends_on_json", "[]"))
        return result

    def get(self, task_id: str) -> dict[str, Any]:
        """Return task state without exposing the active lease capability."""
        return self._get(task_id, include_lease_token=False)
