"""Governed, zero-budget experiment plans, measurements and immutable outcomes.

This service extends the canonical CommercialEvidenceLedger database. It records
research evidence only: it does not run experiments, contact buyers, spend money,
or perform external actions.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from contextlib import nullcontext
from typing import Any

from .commercial_evidence import CommercialEvidenceError, CommercialEvidenceLedger, _canonical, _hash, _now


class ExperimentGovernanceDenied(PermissionError):
    """An experiment-governance action failed its authenticated authority boundary."""


class ExperimentGovernanceService:
    OPERATORS = {"LT", "LTE", "GT", "GTE"}
    MAX_INT = (1 << 63) - 1

    def __init__(self, ledger: CommercialEvidenceLedger, *, owner_sessions: Any,
                 runtime_sessions: Any, owner_id: str = "FGT"):
        if not isinstance(ledger, CommercialEvidenceLedger) or ledger.owner_id != owner_id or owner_id != "FGT":
            raise ValueError("Experiment governance must extend the canonical FGT commercial ledger")
        if not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if not callable(getattr(runtime_sessions, "verify", None)):
            raise ValueError("Trusted runtime SessionAuthority is required")
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        with self.ledger._connection() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS commercial_experiment_plans (
                    experiment_id TEXT PRIMARY KEY REFERENCES commercial_experiments(experiment_id),
                    sample_plan_json TEXT NOT NULL,
                    stop_rule_json TEXT NOT NULL,
                    budget_ceiling_minor INTEGER NOT NULL CHECK(budget_ceiling_minor=0),
                    plan_sha256 TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commercial_experiment_measurements (
                    measurement_id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES commercial_experiments(experiment_id),
                    sample_size INTEGER NOT NULL CHECK(sample_size>=0),
                    metric_key TEXT NOT NULL,
                    metric_value INTEGER NOT NULL CHECK(metric_value>=0),
                    evidence_refs_json TEXT NOT NULL,
                    evidence_sha256 TEXT NOT NULL,
                    observed_at TEXT NOT NULL,
                    recorded_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(experiment_id,sample_size)
                );
                CREATE TABLE IF NOT EXISTS commercial_experiment_evaluations (
                    evaluation_id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES commercial_experiments(experiment_id),
                    result TEXT NOT NULL CHECK(result IN ('UNKNOWN','CONTINUE','STOP_RECOMMENDED','COMPLETE_RECOMMENDED')),
                    reason TEXT NOT NULL,
                    measurement_id TEXT,
                    sample_size INTEGER,
                    metric_value INTEGER,
                    plan_sha256 TEXT NOT NULL,
                    snapshot_sha256 TEXT NOT NULL,
                    evaluated_by TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commercial_experiment_outcomes (
                    outcome_id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES commercial_experiments(experiment_id),
                    evaluation_id TEXT NOT NULL REFERENCES commercial_experiment_evaluations(evaluation_id),
                    decision TEXT NOT NULL CHECK(decision IN ('CONTINUE','STOP','COMPLETE')),
                    decision_ref TEXT NOT NULL,
                    decided_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    outcome_sha256 TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_experiment_measurements
                    ON commercial_experiment_measurements(experiment_id,sample_size);
                CREATE INDEX IF NOT EXISTS idx_experiment_evaluations
                    ON commercial_experiment_evaluations(experiment_id,created_at);
                CREATE UNIQUE INDEX IF NOT EXISTS idx_experiment_outcome_evaluation
                    ON commercial_experiment_outcomes(evaluation_id);
                CREATE TRIGGER IF NOT EXISTS experiment_plans_no_update
                    BEFORE UPDATE ON commercial_experiment_plans
                    BEGIN SELECT RAISE(ABORT,'experiment plans are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS experiment_plans_no_delete
                    BEFORE DELETE ON commercial_experiment_plans
                    BEGIN SELECT RAISE(ABORT,'experiment plans are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS experiment_measurements_no_update
                    BEFORE UPDATE ON commercial_experiment_measurements
                    BEGIN SELECT RAISE(ABORT,'experiment measurements are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS experiment_measurements_no_delete
                    BEFORE DELETE ON commercial_experiment_measurements
                    BEGIN SELECT RAISE(ABORT,'experiment measurements are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS experiment_evaluations_no_update
                    BEFORE UPDATE ON commercial_experiment_evaluations
                    BEGIN SELECT RAISE(ABORT,'experiment evaluations are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS experiment_evaluations_no_delete
                    BEFORE DELETE ON commercial_experiment_evaluations
                    BEGIN SELECT RAISE(ABORT,'experiment evaluations are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS experiment_outcomes_no_update
                    BEFORE UPDATE ON commercial_experiment_outcomes
                    BEGIN SELECT RAISE(ABORT,'experiment outcomes are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS experiment_outcomes_no_delete
                    BEFORE DELETE ON commercial_experiment_outcomes
                    BEGIN SELECT RAISE(ABORT,'experiment outcomes are immutable'); END;
            """)

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None):
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise ExperimentGovernanceDenied("Authenticated FGT Owner session required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise ExperimentGovernanceDenied("Only constitutional Owner FGT may perform this action")
        return identity

    def _actor(self, *, owner_token: str | None, agent_token: str | None,
               _connection: sqlite3.Connection | None = None) -> str:
        if bool(owner_token) == bool(agent_token):
            raise ExperimentGovernanceDenied("Supply exactly one authenticated Owner or agent session")
        if owner_token:
            return self._owner(owner_token, _connection=_connection).owner_id
        try:
            _, principal = self.runtime_sessions.verify(agent_token, _connection=_connection)
        except Exception as exc:
            raise ExperimentGovernanceDenied("Valid runtime agent session required") from exc
        departments = set(getattr(principal, "departments", ()))
        skills = set(getattr(principal, "skills", ()))
        if not (departments & {"research-ventures", "research", "venture-foundry"}):
            raise ExperimentGovernanceDenied("Agent is outside authorized research departments")
        if not (skills & {"source-evaluation", "evidence-synthesis", "market-research", "commercial-research", "buyer-research"}):
            raise ExperimentGovernanceDenied("Agent lacks an approved research competency")
        return principal.agent_id

    @staticmethod
    def _bounded_int(value: Any, field: str, *, minimum: int = 0) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= ExperimentGovernanceService.MAX_INT:
            raise CommercialEvidenceError(f"{field} must be a bounded integer")
        return value

    @staticmethod
    def _timestamp(value: str | None) -> str:
        if value is None:
            return _now()
        if not isinstance(value, str) or not value.strip():
            raise CommercialEvidenceError("observed_at must be a timezone-aware timestamp")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise CommercialEvidenceError("observed_at is invalid") from exc
        if parsed.tzinfo is None:
            raise CommercialEvidenceError("observed_at must include a timezone")
        return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")

    def define_plan(self, *, owner_token: str, experiment_id: str,
                    sample_plan: dict[str, Any], stop_rule: dict[str, Any],
                    budget_ceiling_minor: int = 0) -> dict[str, Any]:
        owner = self._owner(owner_token)
        if not isinstance(sample_plan, dict) or set(sample_plan) != {
            "minimum_sample_size", "maximum_sample_size", "cohort_ref"
        }:
            raise CommercialEvidenceError("Sample plan requires minimum_sample_size, maximum_sample_size and cohort_ref")
        minimum = self._bounded_int(sample_plan["minimum_sample_size"], "minimum_sample_size", minimum=1)
        maximum = self._bounded_int(sample_plan["maximum_sample_size"], "maximum_sample_size", minimum=1)
        if maximum < minimum:
            raise CommercialEvidenceError("maximum_sample_size must be >= minimum_sample_size")
        cohort_ref = sample_plan["cohort_ref"]
        if not isinstance(cohort_ref, str) or not cohort_ref.strip() or len(cohort_ref) > 512:
            raise CommercialEvidenceError("A bounded cohort evidence reference is required")
        if not isinstance(stop_rule, dict) or set(stop_rule) != {"metric_key", "operator", "threshold"}:
            raise CommercialEvidenceError("Stop rule requires metric_key, operator and threshold")
        metric_key = stop_rule["metric_key"]
        operator = stop_rule["operator"]
        if not isinstance(metric_key, str) or not re.fullmatch(r"[a-z][a-z0-9_]{1,63}", metric_key):
            raise CommercialEvidenceError("metric_key must be a stable lowercase identifier")
        if not isinstance(operator, str) or operator not in self.OPERATORS:
            raise CommercialEvidenceError("Unsupported deterministic stop-rule operator")
        threshold = self._bounded_int(stop_rule["threshold"], "threshold")
        ceiling = self._bounded_int(budget_ceiling_minor, "budget_ceiling_minor")
        if ceiling != 0:
            raise CommercialEvidenceError("W5 experiments are restricted to a zero minor-unit budget ceiling")
        normalized_plan = {"minimum_sample_size": minimum, "maximum_sample_size": maximum, "cohort_ref": cohort_ref.strip()}
        normalized_rule = {"metric_key": metric_key, "operator": operator, "threshold": threshold}
        plan_digest = _hash(_canonical({"sample_plan": normalized_plan, "stop_rule": normalized_rule, "budget_ceiling_minor": 0}))
        now = _now()
        with self.ledger._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner = self._owner(owner_token, _connection=db)
            if transaction_owner.nonce != owner.nonce:
                raise ExperimentGovernanceDenied("Owner session changed or was revoked before experiment plan commit")
            owner = transaction_owner
            experiment = self.ledger._experiment(db, experiment_id)
            if experiment["state"] != "DRAFT":
                raise CommercialEvidenceError("A governed plan must be recorded while the experiment is DRAFT")
            try:
                db.execute("INSERT INTO commercial_experiment_plans VALUES(?,?,?,?,?,?,?)",
                    (experiment_id, _canonical(normalized_plan), _canonical(normalized_rule), 0, plan_digest, owner.owner_id, now))
            except sqlite3.IntegrityError as exc:
                raise CommercialEvidenceError("Experiment plan already exists or violates a constraint") from exc
            self.ledger._event(db, experiment_id, owner.owner_id, "EXPERIMENT_PLAN_DEFINED",
                {"plan_sha256": plan_digest, "budget_ceiling_minor": 0})
        return {"experiment_id": experiment_id, "sample_plan": normalized_plan,
                "stop_rule": normalized_rule, "budget_ceiling_minor": 0,
                "plan_sha256": plan_digest, "created_at": now}

    def require_plan(self, experiment_id: str, *,
                     _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        if _connection is not None and (
            not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction
        ):
            raise CommercialEvidenceError("Shared experiment-plan reads require an active caller transaction")
        with (self.ledger._connection() if _connection is None else nullcontext(_connection)) as db:
            row = db.execute("SELECT sample_plan_json,stop_rule_json,budget_ceiling_minor,plan_sha256 FROM commercial_experiment_plans WHERE experiment_id=?",
                             (experiment_id,)).fetchone()
        if row is None:
            raise CommercialEvidenceError("A structured zero-budget sample plan and stop rule are required before Owner approval")
        return {"sample_plan": json.loads(row[0]), "stop_rule": json.loads(row[1]),
                "budget_ceiling_minor": row[2], "plan_sha256": row[3]}

    def record_measurement(self, *, experiment_id: str, sample_size: int, metric_key: str,
                           metric_value: int, evidence_refs: list[str],
                           owner_token: str | None = None, agent_token: str | None = None,
                           observed_at: str | None = None) -> dict[str, Any]:
        actor = self._actor(owner_token=owner_token, agent_token=agent_token)
        sample = self._bounded_int(sample_size, "sample_size", minimum=1)
        value = self._bounded_int(metric_value, "metric_value")
        if not isinstance(evidence_refs, list) or not 1 <= len(evidence_refs) <= 20:
            raise CommercialEvidenceError("One to twenty evidence references are required")
        if any(not isinstance(ref, str) or not ref.strip() or len(ref) > 512 for ref in evidence_refs):
            raise CommercialEvidenceError("Evidence references must be bounded non-empty strings")
        refs = list(dict.fromkeys(ref.strip() for ref in evidence_refs))
        observed = self._timestamp(observed_at)
        with self.ledger._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_actor = self._actor(owner_token=owner_token, agent_token=agent_token,
                                             _connection=db)
            if transaction_actor != actor:
                raise ExperimentGovernanceDenied("Actor session changed or was revoked before measurement commit")
            actor = transaction_actor
            experiment = self.ledger._experiment(db, experiment_id)
            if experiment["state"] != "ACTIVE":
                raise CommercialEvidenceError("Measurements require an Owner-approved ACTIVE experiment")
            plan_row = db.execute("SELECT sample_plan_json,stop_rule_json FROM commercial_experiment_plans WHERE experiment_id=?",
                                  (experiment_id,)).fetchone()
            if plan_row is None:
                raise CommercialEvidenceError("A structured experiment plan is required before recording measurements")
            plan = json.loads(plan_row[0]); rule = json.loads(plan_row[1])
            if metric_key != rule["metric_key"]:
                raise CommercialEvidenceError("Measurement metric_key does not match the immutable stop rule")
            if sample > plan["maximum_sample_size"]:
                raise CommercialEvidenceError("Measurement exceeds the approved maximum sample size")
            previous = db.execute("SELECT MAX(sample_size) FROM commercial_experiment_measurements WHERE experiment_id=?",
                                  (experiment_id,)).fetchone()[0]
            if previous is not None and sample <= previous:
                raise CommercialEvidenceError("Cumulative sample_size must increase monotonically")
            placeholders = ",".join("?" for _ in refs)
            found = db.execute(f"""SELECT source_ref,evidence_id,evidence_type,source_sha256
                FROM commercial_evidence WHERE experiment_id=? AND source_ref IN ({placeholders})
                ORDER BY source_ref,evidence_id""", (experiment_id, *refs)).fetchall()
            by_ref = {}
            for evidence_row in found:
                by_ref.setdefault(evidence_row[0], []).append({
                    "evidence_id": evidence_row[1], "evidence_type": evidence_row[2],
                    "source_sha256": evidence_row[3],
                })
            if set(by_ref) != set(refs) or any(len(items) != 1 for items in by_ref.values()):
                raise CommercialEvidenceError("Each measurement reference must resolve to exactly one immutable experiment evidence item")
            evidence_snapshot = [{"source_ref": ref, **by_ref[ref][0]} for ref in refs]
            evidence_digest = _hash(_canonical(evidence_snapshot))
            measurement_id = __import__("uuid").uuid4().hex
            now = _now()
            db.execute("INSERT INTO commercial_experiment_measurements VALUES(?,?,?,?,?,?,?,?,?,?)",
                (measurement_id, experiment_id, sample, metric_key, value, _canonical(refs),
                 evidence_digest, observed, actor, now))
            self.ledger._event(db, experiment_id, actor, "EXPERIMENT_MEASUREMENT_RECORDED",
                {"measurement_id": measurement_id, "sample_size": sample, "metric_key": metric_key,
                 "metric_value": value, "evidence_sha256": evidence_digest})
        return {"measurement_id": measurement_id, "experiment_id": experiment_id,
                "sample_size": sample, "metric_key": metric_key, "metric_value": value,
                "evidence_refs": refs, "evidence_sha256": evidence_digest,
                "recorded_by": actor, "observed_at": observed, "created_at": now}

    def evaluate(self, *, owner_token: str, experiment_id: str) -> dict[str, Any]:
        owner = self._owner(owner_token)
        with self.ledger._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner = self._owner(owner_token, _connection=db)
            if transaction_owner.nonce != owner.nonce:
                raise ExperimentGovernanceDenied("Owner session changed or was revoked before experiment evaluation commit")
            owner = transaction_owner
            plan_record = self.require_plan(experiment_id, _connection=db)
            metrics = self.ledger.metrics(experiment_id, _connection=db)
            experiment = self.ledger._experiment(db, experiment_id)
            if experiment["state"] != "ACTIVE":
                raise CommercialEvidenceError("Only an ACTIVE experiment can be evaluated")
            row = db.execute("SELECT measurement_id,sample_size,metric_key,metric_value,evidence_sha256 FROM commercial_experiment_measurements WHERE experiment_id=? ORDER BY sample_size DESC LIMIT 1",
                             (experiment_id,)).fetchone()
            result = "UNKNOWN"; reason = "NO_MEASUREMENTS_RECORDED"
            measurement_id = None; sample = None; value = None
            if metrics["budget_overrun_minor"] > 0:
                result, reason = "STOP_RECOMMENDED", "ZERO_BUDGET_CEILING_EXCEEDED"
            elif row is not None:
                measurement_id, sample, metric_key, value, evidence_digest = row
                plan = plan_record["sample_plan"]; rule = plan_record["stop_rule"]
                if metric_key != rule["metric_key"]:
                    result, reason = "UNKNOWN", "METRIC_MISMATCH"
                elif sample < plan["minimum_sample_size"]:
                    result, reason = "CONTINUE", "MINIMUM_SAMPLE_NOT_REACHED"
                else:
                    operators = {
                        "LT": value < rule["threshold"], "LTE": value <= rule["threshold"],
                        "GT": value > rule["threshold"], "GTE": value >= rule["threshold"],
                    }
                    if operators[rule["operator"]]:
                        result, reason = "STOP_RECOMMENDED", "STOP_RULE_TRIGGERED"
                    elif sample >= plan["maximum_sample_size"]:
                        result, reason = "COMPLETE_RECOMMENDED", "MAXIMUM_SAMPLE_REACHED_WITHOUT_STOP"
                    else:
                        result, reason = "CONTINUE", "STOP_RULE_NOT_TRIGGERED"
            snapshot = {"experiment_id": experiment_id, "result": result, "reason": reason,
                        "measurement_id": measurement_id, "sample_size": sample, "metric_value": value,
                        "plan_sha256": plan_record["plan_sha256"],
                        "measurement_evidence_sha256": row[4] if row else None,
                        "budget_overrun_minor": metrics["budget_overrun_minor"]}
            snapshot_digest = _hash(_canonical(snapshot))
            evaluation_id = __import__("uuid").uuid4().hex
            now = _now()
            db.execute("INSERT INTO commercial_experiment_evaluations VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (evaluation_id, experiment_id, result, reason, measurement_id, sample, value,
                 plan_record["plan_sha256"], snapshot_digest, owner.owner_id, now))
            self.ledger._event(db, experiment_id, owner.owner_id, "EXPERIMENT_EVALUATED",
                {"evaluation_id": evaluation_id, "result": result, "reason": reason,
                 "snapshot_sha256": snapshot_digest})
        return snapshot | {"evaluation_id": evaluation_id, "snapshot_sha256": snapshot_digest,
                           "evaluated_by": owner.owner_id, "created_at": now}

    def record_outcome(self, *, owner_token: str, experiment_id: str, evaluation_id: str,
                       decision: str, decision_ref: str) -> dict[str, Any]:
        owner = self._owner(owner_token)
        if not isinstance(decision, str) or decision not in {"CONTINUE", "STOP", "COMPLETE"}:
            raise CommercialEvidenceError("Outcome decision must be CONTINUE, STOP or COMPLETE")
        if not isinstance(decision_ref, str) or not decision_ref.strip() or len(decision_ref) > 512:
            raise CommercialEvidenceError("Owner outcome evidence reference is required")
        now = _now()
        outcome_id = __import__("uuid").uuid4().hex
        with self.ledger._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            transaction_owner = self._owner(owner_token, _connection=db)
            if transaction_owner.nonce != owner.nonce:
                raise ExperimentGovernanceDenied("Owner session changed or was revoked before experiment outcome commit")
            owner = transaction_owner
            experiment = self.ledger._experiment(db, experiment_id)
            evaluation = db.execute("SELECT result FROM commercial_experiment_evaluations WHERE evaluation_id=? AND experiment_id=?",
                                     (evaluation_id, experiment_id)).fetchone()
            if evaluation is None:
                raise CommercialEvidenceError("Outcome must reference an existing evaluation for this experiment")
            latest = db.execute("SELECT evaluation_id FROM commercial_experiment_evaluations WHERE experiment_id=? ORDER BY created_at DESC,rowid DESC LIMIT 1",
                                (experiment_id,)).fetchone()
            if latest is None or latest[0] != evaluation_id:
                raise CommercialEvidenceError("Outcome must reference the latest immutable evaluation")
            expected = {"CONTINUE": "CONTINUE", "STOP": "STOP_RECOMMENDED", "COMPLETE": "COMPLETE_RECOMMENDED"}
            if evaluation[0] != expected[decision]:
                raise CommercialEvidenceError("Owner outcome must match the deterministic evaluation recommendation")
            if experiment["state"] != "ACTIVE":
                raise CommercialEvidenceError("Only an ACTIVE experiment can receive a final outcome")
            if decision == "STOP":
                db.execute("UPDATE commercial_experiments SET state='STOPPED',updated_at=? WHERE experiment_id=?",
                           (now, experiment_id))
            elif decision == "COMPLETE":
                db.execute("UPDATE commercial_experiments SET state='COMPLETED',updated_at=? WHERE experiment_id=?",
                           (now, experiment_id))
            digest_payload = {"outcome_id": outcome_id, "experiment_id": experiment_id,
                              "evaluation_id": evaluation_id, "decision": decision,
                              "decision_ref": decision_ref.strip(), "decided_by": owner.owner_id,
                              "created_at": now}
            digest = _hash(_canonical(digest_payload))
            db.execute("INSERT INTO commercial_experiment_outcomes VALUES(?,?,?,?,?,?,?,?)",
                (outcome_id, experiment_id, evaluation_id, decision, decision_ref.strip(),
                 owner.owner_id, now, digest))
            self.ledger._event(db, experiment_id, owner.owner_id, "EXPERIMENT_OUTCOME_RECORDED",
                {"outcome_id": outcome_id, "evaluation_id": evaluation_id, "decision": decision,
                 "decision_ref": decision_ref.strip(), "outcome_sha256": digest})
            if decision in {"STOP", "COMPLETE"}:
                self.ledger._event(db, experiment_id, owner.owner_id,
                    "EXPERIMENT_STOPPED" if decision == "STOP" else "EXPERIMENT_COMPLETED",
                    {"decision_ref": decision_ref.strip(), "evaluation_id": evaluation_id})
        return digest_payload | {"outcome_sha256": digest}

