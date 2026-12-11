"""Durable multi-scope resource budgets for WI runtime work.

Budgets are explicit Owner-configured integer units (for example estimated tokens or
normalized compute units). This module does not infer provider prices or actual token
counts. Missing limits fail closed; overruns are recorded and block future reservations.
"""
from __future__ import annotations
from contextlib import closing

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now


class ResourceBudgetDenied(PermissionError):
    pass


class ResourceBudgetLedger:
    DIMENSIONS = {"provider", "task", "agent", "department", "tool", "compute", "storage"}
    DIMENSION_UNITS = {
        "provider": "inference_tokens", "task": "inference_tokens",
        "agent": "inference_tokens", "department": "inference_tokens",
        "tool": "owner_defined_operation_units", "compute": "inference_token_equivalents",
        "storage": "plaintext_bytes",
    }

    @staticmethod
    def _validate_period(period: str) -> str:
        if not isinstance(period, str):
            raise ValueError("Budget period must be an ISO UTC date or month")
        try:
            if len(period) == 10:
                datetime.strptime(period, "%Y-%m-%d")
            elif len(period) == 7:
                datetime.strptime(period, "%Y-%m")
            else:
                raise ValueError()
        except ValueError:
            raise ValueError("Budget period must use YYYY-MM-DD or YYYY-MM") from None
        return period

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str):
        if not owner_id or not owner_id.strip():
            raise ValueError("Canonical budget owner is required")
        if Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Budget ledger and event ledger must share one database")
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            # Serialize additive schema upgrades so concurrent process startup cannot
            # race between PRAGMA table_info and ALTER TABLE.
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS resource_budget_limits (
                dimension TEXT NOT NULL, scope_id TEXT NOT NULL, period TEXT NOT NULL,
                max_units INTEGER NOT NULL, updated_at TEXT NOT NULL,
                PRIMARY KEY(dimension,scope_id,period))""")
            db.execute("""CREATE TABLE IF NOT EXISTS resource_budget_reservations (
                request_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, task_id TEXT NOT NULL,
                agent_id TEXT NOT NULL, provider TEXT NOT NULL, department TEXT NOT NULL,
                period TEXT NOT NULL, dimensions_json TEXT NOT NULL,
                reserved_units INTEGER NOT NULL, actual_units INTEGER,
                status TEXT NOT NULL, overrun INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL, settled_at TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_budget_period ON resource_budget_reservations(period,status)")
            db.execute("""CREATE TABLE IF NOT EXISTS resource_dimension_reservations (
                request_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, dimension TEXT NOT NULL,
                scope_id TEXT NOT NULL, correlation_id TEXT NOT NULL, period TEXT NOT NULL,
                reserved_units INTEGER NOT NULL, actual_units INTEGER,
                status TEXT NOT NULL CHECK(status IN ('RESERVED','SETTLED','RELEASED')),
                overrun INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, settled_at TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_aux_budget_period ON resource_dimension_reservations(dimension,scope_id,period,status)")
            primary_columns = {row[1] for row in db.execute("PRAGMA table_info(resource_budget_reservations)")}
            if "actual_is_estimate" not in primary_columns:
                db.execute("ALTER TABLE resource_budget_reservations ADD COLUMN actual_is_estimate INTEGER NOT NULL DEFAULT 0")
            auxiliary_columns = {row[1] for row in db.execute("PRAGMA table_info(resource_dimension_reservations)")}
            if "actual_is_estimate" not in auxiliary_columns:
                db.execute("ALTER TABLE resource_dimension_reservations ADD COLUMN actual_is_estimate INTEGER NOT NULL DEFAULT 0")
            db.execute("""CREATE TABLE IF NOT EXISTS resource_budget_reconciliations (
                reservation_type TEXT NOT NULL CHECK(reservation_type IN ('PRIMARY','AUXILIARY')),
                request_id TEXT NOT NULL, owner_id TEXT NOT NULL, disposition TEXT NOT NULL,
                evidence_ref TEXT NOT NULL, accounted_units INTEGER, recorded_at TEXT NOT NULL,
                PRIMARY KEY(reservation_type,request_id))""")
            db.execute("""CREATE TABLE IF NOT EXISTS provider_usage_calibration (
                evidence_id TEXT PRIMARY KEY, provider TEXT NOT NULL, model_id TEXT NOT NULL,
                evidence_ref TEXT NOT NULL, evidence_sha256 TEXT NOT NULL,
                estimated_input_tokens INTEGER NOT NULL, estimated_output_tokens INTEGER NOT NULL,
                reported_input_tokens INTEGER NOT NULL, reported_output_tokens INTEGER NOT NULL,
                observed_at TEXT NOT NULL, recorded_at TEXT NOT NULL, recorded_by TEXT NOT NULL,
                UNIQUE(provider,model_id,evidence_ref))""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_provider_calibration ON provider_usage_calibration(provider,model_id,observed_at)")
            db.execute("""CREATE TABLE IF NOT EXISTS resource_budget_alert_policies (
                dimension TEXT NOT NULL, scope_id TEXT NOT NULL, period TEXT NOT NULL,
                warning_percent INTEGER NOT NULL, critical_percent INTEGER NOT NULL,
                updated_at TEXT NOT NULL, updated_by TEXT NOT NULL,
                PRIMARY KEY(dimension,scope_id,period))""")



    def set_limit_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                 dimension: str, scope_id: str, period: str,
                                 max_units: int) -> dict[str, Any]:
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and resource budgets must share one database")
        return self.set_limit(owner_id=self.owner_id,dimension=dimension,scope_id=scope_id,
            period=period,max_units=max_units,_owner_sessions=owner_sessions,
            _owner_session=owner_session)

    def set_limit(self, *, owner_id: str, dimension: str, scope_id: str,
                  period: str, max_units: int, _owner_sessions: Any = None,
                  _owner_session: str | None = None) -> dict[str, Any]:
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may configure resource budgets")
        if dimension not in self.DIMENSIONS or not isinstance(scope_id, str) or not scope_id.strip():
            raise ValueError("A supported dimension and non-empty scope are required")
        period = self._validate_period(period)
        if isinstance(max_units, bool) or not isinstance(max_units, int) or max_units < 1:
            raise ValueError("max_units must be a positive integer")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                owner_id = identity.owner_id
            db.execute("""INSERT INTO resource_budget_limits VALUES(?,?,?,?,?)
                ON CONFLICT(dimension,scope_id,period) DO UPDATE SET
                max_units=excluded.max_units,updated_at=excluded.updated_at""",
                (dimension, scope_id, period, max_units, utc_now()))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain="operations", event_type="resource_budget.limit_set",
                aggregate_id=f"{dimension}:{scope_id}:{period}",
                correlation_id=f"{dimension}:{scope_id}:{period}",
                payload={"dimension": dimension, "scope_id": scope_id,
                         "period": period, "max_units": max_units})
        return {"dimension": dimension, "scope_id": scope_id, "period": period, "max_units": max_units}

    def _scopes(self, *, provider: str, task_id: str, agent_id: str,
                department: str) -> dict[str, str]:
        values = {"provider": provider, "task": task_id,
                  "agent": agent_id, "department": department}
        if any(not isinstance(v, str) or not v.strip() for v in values.values()):
            raise ValueError("All four budget scope identifiers are required")
        return values

    def reserve(self, *, request_id: str, actor_id: str, provider: str,
                task_id: str, agent_id: str, department: str,
                period: str, estimated_units: int) -> dict[str, Any]:
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 160:
            raise ValueError("A bounded idempotency request_id is required")
        if isinstance(estimated_units, bool) or not isinstance(estimated_units, int) or estimated_units < 1:
            raise ValueError("estimated_units must be a positive integer")
        scopes = self._scopes(provider=provider, task_id=task_id, agent_id=agent_id, department=department)
        period = self._validate_period(period)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT * FROM resource_budget_reservations WHERE request_id=?",
                                  (request_id,)).fetchone()
            if existing:
                expected = (actor_id, task_id, agent_id, provider, department, period, estimated_units)
                actual = (existing["actor_id"], existing["task_id"], existing["agent_id"],
                          existing["provider"], existing["department"], existing["period"],
                          existing["reserved_units"])
                if actual != expected:
                    raise ResourceBudgetDenied("Idempotency key was reused with different reservation data")
                if existing["status"] != "RESERVED":
                    raise ResourceBudgetDenied("Reservation is already settled or released; provider call must not be replayed")
                return dict(existing)
            for dimension, scope_id in scopes.items():
                limit = db.execute("""SELECT max_units FROM resource_budget_limits
                    WHERE dimension=? AND scope_id=? AND period=?""",
                    (dimension, scope_id, period)).fetchone()
                if limit is None:
                    raise ResourceBudgetDenied(f"Missing explicit {dimension} budget for {scope_id}")
                scope_column = {"provider":"provider","task":"task_id",
                                 "agent":"agent_id","department":"department"}[dimension]
                consumed = db.execute(f"""SELECT COALESCE(SUM(
                    CASE WHEN status='RESERVED' THEN reserved_units
                         WHEN status='SETTLED' THEN actual_units ELSE 0 END),0)
                    FROM resource_budget_reservations WHERE period=? AND status IN ('RESERVED','SETTLED')
                    AND {scope_column}=?""", (period, scope_id)).fetchone()[0]
                if consumed + estimated_units > limit[0]:
                    raise ResourceBudgetDenied(f"{dimension} resource budget exhausted for {scope_id}")
            now = utc_now()
            db.execute("""INSERT INTO resource_budget_reservations
                (request_id,actor_id,task_id,agent_id,provider,department,period,dimensions_json,
                 reserved_units,actual_units,status,overrun,created_at,settled_at)
                VALUES(?,?,?,?,?,?,?,?,?,NULL,'RESERVED',0,?,NULL)""",
                (request_id, actor_id, task_id, agent_id, provider, department, period,
                 canonical_json(scopes), estimated_units, now))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="runtime",
                domain=department, event_type="resource_budget.reserved",
                aggregate_id=request_id, correlation_id=task_id,
                payload={"provider": provider, "agent_id": agent_id,
                         "estimated_units": estimated_units, "period": period})
        return {"request_id": request_id, "status": "RESERVED",
                "reserved_units": estimated_units, "event_id": event.event_id}


    def reserve_auxiliary(self, *, request_id: str, actor_id: str, dimension: str,
                          scope_id: str, correlation_id: str, period: str,
                          estimated_units: int) -> dict[str, Any]:
        """Reserve tool/compute/storage units before the corresponding operation."""
        if dimension not in {"tool", "compute", "storage"}:
            raise ValueError("Auxiliary dimension must be tool, compute or storage")
        values = (request_id, actor_id, scope_id, correlation_id)
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError("Reservation identity, scope, correlation and period are required")
        if len(request_id) > 160 or len(correlation_id) > 160:
            raise ValueError("Reservation identifiers exceed their bounds")
        period = self._validate_period(period)
        if isinstance(estimated_units, bool) or not isinstance(estimated_units, int) or estimated_units < 1:
            raise ValueError("estimated_units must be a positive integer")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT * FROM resource_dimension_reservations WHERE request_id=?",
                                  (request_id,)).fetchone()
            expected = (actor_id, dimension, scope_id, correlation_id, period, estimated_units)
            if existing:
                actual = (existing["actor_id"], existing["dimension"], existing["scope_id"],
                          existing["correlation_id"], existing["period"], existing["reserved_units"])
                if actual != expected or existing["status"] != "RESERVED":
                    raise ResourceBudgetDenied("Auxiliary budget idempotency key conflicts with prior use")
                return dict(existing)
            limit = db.execute("""SELECT max_units FROM resource_budget_limits
                WHERE dimension=? AND scope_id=? AND period=?""",
                (dimension, scope_id, period)).fetchone()
            if limit is None:
                raise ResourceBudgetDenied(f"Missing explicit {dimension} budget for {scope_id}")
            consumed = db.execute("""SELECT COALESCE(SUM(
                CASE WHEN status='RESERVED' THEN reserved_units
                     WHEN status='SETTLED' THEN actual_units ELSE 0 END),0)
                FROM resource_dimension_reservations
                WHERE dimension=? AND scope_id=? AND period=? AND status IN ('RESERVED','SETTLED')""",
                (dimension, scope_id, period)).fetchone()[0]
            if consumed + estimated_units > limit[0]:
                raise ResourceBudgetDenied(f"{dimension} resource budget exhausted for {scope_id}")
            now = utc_now()
            db.execute("""INSERT INTO resource_dimension_reservations
                (request_id,actor_id,dimension,scope_id,correlation_id,period,
                 reserved_units,actual_units,status,overrun,created_at,settled_at)
                VALUES(?,?,?,?,?,?,?,NULL,'RESERVED',0,?,NULL)""",
                (request_id, actor_id, dimension, scope_id, correlation_id, period, estimated_units, now))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="runtime",
                domain="operations", event_type="resource_budget.auxiliary_reserved",
                aggregate_id=request_id, correlation_id=correlation_id,
                payload={"dimension": dimension, "scope_id": scope_id,
                         "estimated_units": estimated_units, "period": period})
        return {"request_id": request_id, "status": "RESERVED",
                "dimension": dimension, "reserved_units": estimated_units, "event_id": event.event_id}

    def settle_auxiliary(self, *, request_id: str, actor_id: str,
                         actual_units: int, estimated: bool = False) -> dict[str, Any]:
        if isinstance(actual_units, bool) or not isinstance(actual_units, int) or actual_units < 0:
            raise ValueError("actual_units must be a non-negative integer")
        if not isinstance(estimated, bool):
            raise ValueError("estimated must be a boolean")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM resource_dimension_reservations WHERE request_id=?",
                             (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
            if row["actor_id"] != actor_id:
                raise ResourceBudgetDenied("Only the reserving actor may settle auxiliary usage")
            if row["status"] == "SETTLED":
                if row["actual_units"] != actual_units or bool(row["actual_is_estimate"]) != estimated:
                    raise ResourceBudgetDenied("Auxiliary settlement is immutable")
                return dict(row)
            if row["status"] != "RESERVED":
                raise ResourceBudgetDenied("Only a live auxiliary reservation can be settled")
            overrun = int(actual_units > row["reserved_units"])
            now = utc_now()
            db.execute("""UPDATE resource_dimension_reservations SET status='SETTLED',
                actual_units=?,overrun=?,actual_is_estimate=?,settled_at=? WHERE request_id=? AND status='RESERVED'""",
                (actual_units, overrun, int(estimated), now, request_id))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="runtime",
                domain="operations", event_type="resource_budget.auxiliary_settled",
                aggregate_id=request_id, correlation_id=row["correlation_id"],
                payload={"dimension": row["dimension"], "scope_id": row["scope_id"],
                         "reserved_units": row["reserved_units"], "actual_units": actual_units,
                         "overrun": bool(overrun), "period": row["period"],
                         "actual_units_are_estimated": estimated})
        return {"request_id": request_id, "status": "SETTLED",
                "dimension": row["dimension"], "reserved_units": row["reserved_units"],
                "actual_units": actual_units, "actual_units_are_estimated": estimated,
                "overrun": bool(overrun), "event_id": event.event_id}

    def release_auxiliary(self, *, request_id: str, actor_id: str,
                          reason_code: str) -> dict[str, Any]:
        if (not isinstance(reason_code, str) or not reason_code
                or not reason_code.replace("_", "").isalnum() or len(reason_code) > 64):
            raise ValueError("A short sanitized reason code is required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM resource_dimension_reservations WHERE request_id=?",
                             (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
            if row["actor_id"] != actor_id:
                raise ResourceBudgetDenied("Only the reserving actor may release auxiliary usage")
            if row["status"] == "RELEASED":
                return dict(row)
            if row["status"] != "RESERVED":
                raise ResourceBudgetDenied("Only a live auxiliary reservation can be released")
            now = utc_now()
            db.execute("UPDATE resource_dimension_reservations SET status='RELEASED',settled_at=? WHERE request_id=?",
                       (now, request_id))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="runtime",
                domain="operations", event_type="resource_budget.auxiliary_released",
                aggregate_id=request_id, correlation_id=row["correlation_id"],
                payload={"dimension": row["dimension"], "scope_id": row["scope_id"],
                         "reason_code": reason_code, "reserved_units": row["reserved_units"]})
        return {"request_id": request_id, "status": "RELEASED",
                "dimension": row["dimension"], "event_id": event.event_id}

    def settle(self, *, request_id: str, actor_id: str, actual_units: int,
               estimated: bool = False) -> dict[str, Any]:
        if isinstance(actual_units, bool) or not isinstance(actual_units, int) or actual_units < 0:
            raise ValueError("actual_units must be a non-negative integer")
        if not isinstance(estimated, bool):
            raise ValueError("estimated must be a boolean")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM resource_budget_reservations WHERE request_id=?",
                             (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
            if row["actor_id"] != actor_id:
                raise ResourceBudgetDenied("Only the reserving actor may settle this reservation")
            if row["status"] == "SETTLED":
                if row["actual_units"] != actual_units or bool(row["actual_is_estimate"]) != estimated:
                    raise ResourceBudgetDenied("Settled usage is immutable")
                return dict(row)
            if row["status"] != "RESERVED":
                raise ResourceBudgetDenied("Only a live reservation can be settled")
            overrun = int(actual_units > row["reserved_units"])
            now = utc_now()
            db.execute("""UPDATE resource_budget_reservations SET status='SETTLED',
                actual_units=?,overrun=?,actual_is_estimate=?,settled_at=? WHERE request_id=? AND status='RESERVED'""",
                (actual_units, overrun, int(estimated), now, request_id))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="runtime",
                domain=row["department"], event_type="resource_budget.settled",
                aggregate_id=request_id, correlation_id=row["task_id"],
                payload={"reserved_units": row["reserved_units"], "actual_units": actual_units,
                         "overrun": bool(overrun), "period": row["period"],
                         "actual_units_are_estimated": estimated})
        return {"request_id": request_id, "status": "SETTLED",
                "reserved_units": row["reserved_units"], "actual_units": actual_units,
                "actual_units_are_estimated": estimated,
                "overrun": bool(overrun), "event_id": event.event_id}




    def set_alert_policy_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                       dimension: str, scope_id: str, period: str,
                                       warning_percent: int, critical_percent: int) -> dict[str, Any]:
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and resource budgets must share one database")
        return self.set_alert_policy(owner_id=self.owner_id,dimension=dimension,scope_id=scope_id,
            period=period,warning_percent=warning_percent,critical_percent=critical_percent,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def set_alert_policy(self, *, owner_id: str, dimension: str, scope_id: str,
                         period: str, warning_percent: int, critical_percent: int,
                         _owner_sessions: Any = None,
                         _owner_session: str | None = None) -> dict[str, Any]:
        """Persist explicit Owner-approved utilization thresholds; no defaults are inferred."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may configure resource budget alerts")
        if dimension not in self.DIMENSIONS or not isinstance(scope_id,str) or not scope_id.strip():
            raise ValueError("A supported dimension and non-empty scope are required")
        period=self._validate_period(period)
        if (isinstance(warning_percent,bool) or not isinstance(warning_percent,int)
                or isinstance(critical_percent,bool) or not isinstance(critical_percent,int)
                or not 1<=warning_percent<critical_percent<=100):
            raise ValueError("Alert thresholds must satisfy 1 <= warning < critical <= 100")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                owner_id = identity.owner_id
            exists=db.execute("""SELECT 1 FROM resource_budget_limits
                WHERE dimension=? AND scope_id=? AND period=?""",(dimension,scope_id,period)).fetchone()
            if exists is None:
                raise ResourceBudgetDenied("An explicit budget limit is required before configuring alerts")
            db.execute("""INSERT INTO resource_budget_alert_policies
                (dimension,scope_id,period,warning_percent,critical_percent,updated_at,updated_by)
                VALUES(?,?,?,?,?,?,?) ON CONFLICT(dimension,scope_id,period) DO UPDATE SET
                warning_percent=excluded.warning_percent,critical_percent=excluded.critical_percent,
                updated_at=excluded.updated_at,updated_by=excluded.updated_by""",
                (dimension,scope_id,period,warning_percent,critical_percent,utc_now(),owner_id))
            self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner",
                domain="operations",event_type="resource_budget.alert_policy_set",
                aggregate_id=f"{dimension}:{scope_id}:{period}",
                correlation_id=f"{dimension}:{scope_id}:{period}",
                payload={"dimension":dimension,"scope_id":scope_id,"period":period,
                    "warning_percent":warning_percent,"critical_percent":critical_percent})
        return {"dimension":dimension,"scope_id":scope_id,"period":period,
            "warning_percent":warning_percent,"critical_percent":critical_percent,
            "configured_by":owner_id}

    def evaluate_alerts_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                       period: str) -> dict[str, Any]:
        """Evaluate alert policy after transaction-bound canonical Owner verification."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and resource budgets must share one database")
        return self.evaluate_alerts(owner_id=self.owner_id, period=period,
            _owner_sessions=owner_sessions, _owner_session=owner_session)

    def evaluate_alerts(self, *, owner_id: str, period: str,
                        _owner_sessions: Any = None,
                        _owner_session: str | None = None) -> dict[str, Any]:
        """Read-only evaluation of Owner-configured thresholds against reserved plus settled usage."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may evaluate resource budget alerts")
        period=self._validate_period(period)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
            db.row_factory=sqlite3.Row
            policies=db.execute("""SELECT p.*,l.max_units FROM resource_budget_alert_policies p
                JOIN resource_budget_limits l USING(dimension,scope_id,period)
                WHERE p.period=? ORDER BY p.dimension,p.scope_id LIMIT 1000""",(period,)).fetchall()
            alerts=[]
            for policy in policies:
                dimension=policy["dimension"]; scope=policy["scope_id"]
                if dimension in {"provider","task","agent","department"}:
                    column={"provider":"provider","task":"task_id","agent":"agent_id","department":"department"}[dimension]
                    used=db.execute(f"""SELECT COALESCE(SUM(CASE WHEN status='RESERVED' THEN reserved_units
                        WHEN status='SETTLED' THEN actual_units ELSE 0 END),0)
                        FROM resource_budget_reservations WHERE period=? AND {column}=?""",(period,scope)).fetchone()[0]
                else:
                    used=db.execute("""SELECT COALESCE(SUM(CASE WHEN status='RESERVED' THEN reserved_units
                        WHEN status='SETTLED' THEN actual_units ELSE 0 END),0)
                        FROM resource_dimension_reservations WHERE period=? AND dimension=? AND scope_id=?""",
                        (period,dimension,scope)).fetchone()[0]
                utilization=used/policy["max_units"]*100
                level=("CRITICAL" if utilization>=policy["critical_percent"] else
                       "WARNING" if utilization>=policy["warning_percent"] else "NORMAL")
                alerts.append({"dimension":dimension,"scope_id":scope,"period":period,
                    "used_units":used,"limit_units":policy["max_units"],
                    "utilization_percent":round(utilization,2),
                    "warning_percent":policy["warning_percent"],
                    "critical_percent":policy["critical_percent"],"level":level,
                    "unit":self.DIMENSION_UNITS[dimension]})
        return {"period":period,"configured_policy_count":len(alerts),"alerts":alerts,
            "unconfigured_scopes_are_silent":True,"read_only":True,"budget_limits_mutated":False}

    def record_provider_usage_evidence_authenticated(self, *, owner_sessions: Any,
            owner_session: str, evidence_id: str, provider: str, model_id: str,
            evidence_ref: str, evidence_sha256: str, estimated_input_tokens: int,
            estimated_output_tokens: int, reported_input_tokens: int,
            reported_output_tokens: int, observed_at: str) -> dict[str, Any]:
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and resource budgets must share one database")
        return self.record_provider_usage_evidence(owner_id=self.owner_id,
            evidence_id=evidence_id,provider=provider,model_id=model_id,
            evidence_ref=evidence_ref,evidence_sha256=evidence_sha256,
            estimated_input_tokens=estimated_input_tokens,
            estimated_output_tokens=estimated_output_tokens,
            reported_input_tokens=reported_input_tokens,
            reported_output_tokens=reported_output_tokens,observed_at=observed_at,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def record_provider_usage_evidence(self, *, owner_id: str, evidence_id: str,
            provider: str, model_id: str, evidence_ref: str, evidence_sha256: str,
            estimated_input_tokens: int, estimated_output_tokens: int,
            reported_input_tokens: int, reported_output_tokens: int,
            observed_at: str, _owner_sessions: Any = None,
            _owner_session: str | None = None) -> dict[str, Any]:
        """Append Owner-recorded usage evidence; never changes limits or runtime estimates."""
        import re
        from datetime import datetime, timezone
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may record provider calibration evidence")
        identifiers=(evidence_id,provider,model_id,evidence_ref)
        if any(not isinstance(value,str) or not value.strip() or len(value)>200 for value in identifiers):
            raise ValueError("Bounded evidence, provider, model and source identifiers are required")
        if not isinstance(evidence_sha256,str) or not re.fullmatch(r"[a-f0-9]{64}",evidence_sha256):
            raise ValueError("Evidence SHA-256 digest is required")
        counts=(estimated_input_tokens,estimated_output_tokens,reported_input_tokens,reported_output_tokens)
        if any(isinstance(value,bool) or not isinstance(value,int) or value<0 for value in counts):
            raise ValueError("Token counts must be non-negative integers")
        if estimated_input_tokens+estimated_output_tokens<1 or reported_input_tokens+reported_output_tokens<1:
            raise ValueError("Both estimated and provider-reported usage must be non-zero")
        try:
            moment=datetime.fromisoformat(observed_at.replace("Z","+00:00"))
        except (AttributeError,ValueError):
            raise ValueError("observed_at must be an offset-aware ISO-8601 timestamp") from None
        if moment.tzinfo is None:
            raise ValueError("observed_at must be timezone-aware")
        observed=moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
        recorded=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                owner_id = identity.owner_id
            db.execute("""INSERT INTO provider_usage_calibration
                (evidence_id,provider,model_id,evidence_ref,evidence_sha256,
                 estimated_input_tokens,estimated_output_tokens,reported_input_tokens,
                 reported_output_tokens,observed_at,recorded_at,recorded_by)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (evidence_id,provider,model_id,evidence_ref,evidence_sha256,
                 estimated_input_tokens,estimated_output_tokens,reported_input_tokens,
                 reported_output_tokens,observed,recorded,owner_id))
            event=self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner",
                domain="operations",event_type="resource_budget.provider_usage_evidence_recorded",
                aggregate_id=evidence_id,correlation_id=f"{provider}:{model_id}",
                payload={"provider":provider,"model_id":model_id,"evidence_ref":evidence_ref,
                    "evidence_sha256":evidence_sha256,
                    "estimated_total_tokens":estimated_input_tokens+estimated_output_tokens,
                    "reported_total_tokens":reported_input_tokens+reported_output_tokens,
                    "observed_at":observed})
        return {"evidence_id":evidence_id,"provider":provider,"model_id":model_id,
            "estimated_total_tokens":estimated_input_tokens+estimated_output_tokens,
            "reported_total_tokens":reported_input_tokens+reported_output_tokens,
            "event_id":event.event_id}

    def provider_usage_calibration(self, *, owner_id: str, provider: str | None = None,
                                   model_id: str | None = None) -> dict[str, Any]:
        """Read-only Owner projection; samples are evidence, not automatic policy."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may inspect provider calibration")
        if (provider is not None and (not isinstance(provider,str) or not provider.strip())
                or model_id is not None and (not isinstance(model_id,str) or not model_id.strip())):
            raise ValueError("Provider/model filters must be non-empty identifiers")
        clauses=[]; params=[]
        if provider is not None: clauses.append("provider=?"); params.append(provider)
        if model_id is not None: clauses.append("model_id=?"); params.append(model_id)
        where=(" WHERE "+" AND ".join(clauses)) if clauses else ""
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory=sqlite3.Row
            rows=db.execute("SELECT * FROM provider_usage_calibration"+where+
                " ORDER BY observed_at,evidence_id LIMIT 1000",params).fetchall()
        samples=[]
        for row in rows:
            estimated=row["estimated_input_tokens"]+row["estimated_output_tokens"]
            reported=row["reported_input_tokens"]+row["reported_output_tokens"]
            samples.append({"evidence_id":row["evidence_id"],"provider":row["provider"],
                "model_id":row["model_id"],"evidence_ref":row["evidence_ref"],
                "evidence_sha256":row["evidence_sha256"],"observed_at":row["observed_at"],
                "estimated_total_tokens":estimated,"reported_total_tokens":reported,
                "absolute_error_tokens":abs(estimated-reported),
                "absolute_error_ratio":abs(estimated-reported)/reported})
        return {"sample_count":len(samples),"samples":samples,
            "policy_effect":"NONE; calibration evidence never changes limits or runtime estimates"}

    def summary_authenticated(self, *, owner_sessions: Any, owner_session: str,
                               period: str | None = None) -> dict[str, Any]:
        """Return the aggregate budget projection after transaction-bound Owner verification."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and resource budgets must share one database")
        return self.summary(owner_id=self.owner_id, period=period,
            _owner_sessions=owner_sessions, _owner_session=owner_session)

    def summary(self, *, owner_id: str, period: str | None = None,
                _owner_sessions: Any = None,
                _owner_session: str | None = None) -> dict[str, Any]:
        """Owner-only aggregate reconciliation projection across all budget dimensions."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may inspect aggregate resource budgets")
        if period is not None:
            period = self._validate_period(period)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                owner_id = identity.owner_id
            db.row_factory = sqlite3.Row
            primary_sql = """SELECT period,provider,task_id,agent_id,department,
                COUNT(*) AS reservation_count,
                SUM(CASE WHEN status='RESERVED' THEN reserved_units ELSE 0 END) AS outstanding_units,
                SUM(CASE WHEN status='SETTLED' THEN actual_units ELSE 0 END) AS settled_units,
                SUM(overrun) AS overrun_count,
                SUM(CASE WHEN status='SETTLED' AND actual_is_estimate=0 THEN actual_units ELSE 0 END) AS measured_settled_units,
                SUM(CASE WHEN status='SETTLED' AND actual_is_estimate=1 THEN actual_units ELSE 0 END) AS estimated_settled_units,
                SUM(CASE WHEN status='SETTLED' AND actual_is_estimate=1 THEN 1 ELSE 0 END) AS estimated_settlement_count
                FROM resource_budget_reservations"""
            auxiliary_sql = """SELECT period,dimension,scope_id,COUNT(*) AS reservation_count,
                SUM(CASE WHEN status='RESERVED' THEN reserved_units ELSE 0 END) AS outstanding_units,
                SUM(CASE WHEN status='SETTLED' THEN actual_units ELSE 0 END) AS settled_units,
                SUM(overrun) AS overrun_count,
                SUM(CASE WHEN status='SETTLED' AND actual_is_estimate=0 THEN actual_units ELSE 0 END) AS measured_settled_units,
                SUM(CASE WHEN status='SETTLED' AND actual_is_estimate=1 THEN actual_units ELSE 0 END) AS estimated_settled_units,
                SUM(CASE WHEN status='SETTLED' AND actual_is_estimate=1 THEN 1 ELSE 0 END) AS estimated_settlement_count
                FROM resource_dimension_reservations"""
            if period is None:
                primary = db.execute(primary_sql + " GROUP BY period,provider,task_id,agent_id,department ORDER BY period DESC LIMIT 1000").fetchall()
                auxiliary = db.execute(auxiliary_sql + " GROUP BY period,dimension,scope_id ORDER BY period DESC LIMIT 1000").fetchall()
            else:
                primary = db.execute(primary_sql + " WHERE period=? GROUP BY period,provider,task_id,agent_id,department ORDER BY provider,task_id LIMIT 1000",(period,)).fetchall()
                auxiliary = db.execute(auxiliary_sql + " WHERE period=? GROUP BY period,dimension,scope_id ORDER BY dimension,scope_id LIMIT 1000",(period,)).fetchall()
        primary_rows = [dict(row, unit="inference_tokens") for row in primary]
        auxiliary_rows = [dict(row, unit=self.DIMENSION_UNITS[row["dimension"]]) for row in auxiliary]
        return {"period": period, "primary_scopes": primary_rows,
                "auxiliary_scopes": auxiliary_rows,
                "scope_count": len(primary) + len(auxiliary)}



    def list_outstanding_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                        period: str | None = None,
                                        limit: int = 500) -> dict[str, Any]:
        """List unresolved reservations after transaction-bound canonical Owner verification."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and resource budgets must share one database")
        return self.list_outstanding(owner_id=self.owner_id, period=period, limit=limit,
            _owner_sessions=owner_sessions, _owner_session=owner_session)

    def list_outstanding(self, *, owner_id: str, period: str | None = None,
                         limit: int = 500, _owner_sessions: Any = None,
                         _owner_session: str | None = None) -> dict[str, Any]:
        """List individual unresolved reservations; aggregate summaries are not sufficient for recovery."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may inspect outstanding reservations")
        if period is not None:
            period = self._validate_period(period)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
            db.row_factory = sqlite3.Row
            primary_sql = """SELECT request_id,actor_id,task_id,agent_id,provider,department,
                period,reserved_units,actual_units,actual_is_estimate,status,created_at
                FROM resource_budget_reservations
                WHERE (status='RESERVED' OR (status='SETTLED' AND actual_is_estimate=1))"""
            auxiliary_sql = """SELECT request_id,actor_id,dimension,scope_id,correlation_id,
                period,reserved_units,actual_units,actual_is_estimate,status,created_at
                FROM resource_dimension_reservations
                WHERE (status='RESERVED' OR (status='SETTLED' AND actual_is_estimate=1))"""
            params = ()
            if period is not None:
                primary_sql += " AND period=?"
                auxiliary_sql += " AND period=?"
                params = (period,)
            primary = [dict(row, reservation_type="PRIMARY") for row in db.execute(
                primary_sql + " ORDER BY created_at,request_id LIMIT ?", (*params, limit)).fetchall()]
            auxiliary = [dict(row, reservation_type="AUXILIARY") for row in db.execute(
                auxiliary_sql + " ORDER BY created_at,request_id LIMIT ?", (*params, limit)).fetchall()]
        items = sorted(primary + auxiliary, key=lambda row: (row["created_at"], row["request_id"], row["reservation_type"]))
        return {"period": period, "count": len(items[:limit]), "truncated": len(items) > limit,
                "reservations": items[:limit],
                "policy": "No reservation is automatically released or replayed; every disposition requires Owner evidence."}

    def reconcile_reservation_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                            reservation_type: str, request_id: str,
                                            disposition: str, evidence_ref: str,
                                            accounted_units: int | None = None) -> dict[str, Any]:
        """Resolve a reservation with Owner verification bound to its write transaction."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and resource budgets must share one database")
        return self.reconcile_reservation(owner_id=self.owner_id,
            reservation_type=reservation_type,request_id=request_id,
            disposition=disposition,evidence_ref=evidence_ref,
            accounted_units=accounted_units,_owner_sessions=owner_sessions,
            _owner_session=owner_session)

    def reconcile_reservation(self, *, owner_id: str, reservation_type: str,
                              request_id: str, disposition: str, evidence_ref: str,
                              accounted_units: int | None = None,
                              _owner_sessions: Any = None,
                              _owner_session: str | None = None) -> dict[str, Any]:
        """Resolve an interrupted reservation with explicit Owner evidence and immutable disposition."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may reconcile resource reservations")
        if reservation_type not in {"PRIMARY", "AUXILIARY"}:
            raise ValueError("reservation_type must be PRIMARY or AUXILIARY")
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 160:
            raise ValueError("A bounded request_id is required")
        if (not isinstance(evidence_ref, str) or not evidence_ref.strip()
                or len(evidence_ref) > 1024):
            raise ValueError("A durable evidence_ref is required")
        if disposition not in {"RELEASE_CONFIRMED_UNUSED", "SETTLE_AT_RESERVED_ESTIMATE",
                               "SETTLE_EVIDENCED_USAGE"}:
            raise ValueError("Unsupported reconciliation disposition")
        if disposition == "SETTLE_EVIDENCED_USAGE":
            if isinstance(accounted_units, bool) or not isinstance(accounted_units, int) or accounted_units < 0:
                raise ValueError("Evidenced usage requires a non-negative integer accounted_units")
        elif accounted_units is not None:
            raise ValueError("accounted_units is accepted only for SETTLE_EVIDENCED_USAGE")

        table = ("resource_budget_reservations" if reservation_type == "PRIMARY"
                 else "resource_dimension_reservations")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                owner_id = identity.owner_id
            row = db.execute(f"SELECT * FROM {table} WHERE request_id=?", (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
            prior = db.execute("""SELECT * FROM resource_budget_reconciliations
                WHERE reservation_type=? AND request_id=?""", (reservation_type, request_id)).fetchone()
            if prior:
                expected_prefix = (owner_id, disposition, evidence_ref)
                actual_prefix = (prior["owner_id"], prior["disposition"], prior["evidence_ref"])
                if actual_prefix != expected_prefix:
                    raise ResourceBudgetDenied("A reconciled reservation is immutable; evidence or disposition differs")
                if disposition == "RELEASE_CONFIRMED_UNUSED":
                    expected_status, expected_units, expected_estimate = "RELEASED", None, 0
                    if prior["accounted_units"] is not None or accounted_units is not None:
                        raise ResourceBudgetDenied("Stored release reconciliation evidence is inconsistent")
                elif disposition == "SETTLE_AT_RESERVED_ESTIMATE":
                    expected_status, expected_units, expected_estimate = "SETTLED", prior["accounted_units"], 1
                    if accounted_units is not None:
                        raise ResourceBudgetDenied("An estimate cannot accept measured units")
                else:
                    expected_status, expected_units, expected_estimate = "SETTLED", accounted_units, 0
                    if prior["accounted_units"] != accounted_units:
                        raise ResourceBudgetDenied("A reconciled reservation is immutable; accounted usage differs")
                if expected_status == "SETTLED" and (
                        isinstance(expected_units, bool) or not isinstance(expected_units, int)
                        or expected_units < 0):
                    raise ResourceBudgetDenied("Stored reconciliation usage is invalid")
                expected_overrun = int(expected_units is not None and expected_units > row["reserved_units"])
                if (row["status"] != expected_status or row["actual_units"] != expected_units
                        or bool(row["actual_is_estimate"]) != bool(expected_estimate)
                        or row["overrun"] != expected_overrun):
                    raise ResourceBudgetDenied("Reconciliation record and reservation state disagree")
                return dict(prior) | {"status": "RECONCILED"}
            previous_status = row["status"]
            previous_estimated = bool(row["actual_is_estimate"])
            if previous_status not in {"RESERVED", "SETTLED"} or (
                    previous_status == "SETTLED" and not previous_estimated):
                raise ResourceBudgetDenied("Only a RESERVED or estimated SETTLED entry can be reconciled")
            if disposition == "RELEASE_CONFIRMED_UNUSED":
                status = "RELEASED"
                final_units = None
                estimate_flag = 0
            else:
                status = "SETTLED"
                final_units = (row["actual_units"] if previous_status == "SETTLED"
                               and disposition == "SETTLE_AT_RESERVED_ESTIMATE"
                               else row["reserved_units"] if disposition == "SETTLE_AT_RESERVED_ESTIMATE"
                               else accounted_units)
                estimate_flag = int(disposition == "SETTLE_AT_RESERVED_ESTIMATE")
            overrun = int(final_units is not None and final_units > row["reserved_units"])
            now = utc_now()
            changed = db.execute(f"""UPDATE {table} SET status=?,actual_units=?,overrun=?,
                actual_is_estimate=?,settled_at=? WHERE request_id=? AND status=?""",
                (status, final_units, overrun, estimate_flag, now, request_id, previous_status)).rowcount
            if changed != 1:
                raise ResourceBudgetDenied("Reservation state changed during reconciliation")
            db.execute("""INSERT INTO resource_budget_reconciliations
                (reservation_type,request_id,owner_id,disposition,evidence_ref,accounted_units,recorded_at)
                VALUES(?,?,?,?,?,?,?)""",
                (reservation_type, request_id, owner_id, disposition, evidence_ref, final_units, now))
            event = self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain="operations", event_type="resource_budget.reservation_reconciled",
                aggregate_id=request_id, correlation_id=row["task_id"] if reservation_type == "PRIMARY"
                    else row["correlation_id"],
                payload={"reservation_type": reservation_type, "disposition": disposition,
                    "evidence_ref": evidence_ref, "previous_status": previous_status,
                    "new_status": status, "reserved_units": row["reserved_units"],
                    "accounted_units": final_units, "accounted_units_are_estimated": bool(estimate_flag)})
        return {"reservation_type": reservation_type, "request_id": request_id,
                "status": status, "disposition": disposition, "accounted_units": final_units,
                "accounted_units_are_estimated": bool(estimate_flag), "event_id": event.event_id}

    def release(self, *, request_id: str, actor_id: str, reason_code: str) -> dict[str, Any]:
        if not isinstance(reason_code, str) or not reason_code.replace("_", "").isalnum() or len(reason_code) > 64:
            raise ValueError("A short sanitized reason code is required")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM resource_budget_reservations WHERE request_id=?",
                             (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
            if row["actor_id"] != actor_id:
                raise ResourceBudgetDenied("Only the reserving actor may release this reservation")
            if row["status"] == "RELEASED":
                return dict(row)
            if row["status"] != "RESERVED":
                raise ResourceBudgetDenied("Only an unsettled reservation can be released")
            db.execute("UPDATE resource_budget_reservations SET status='RELEASED',settled_at=? WHERE request_id=?",
                       (utc_now(), request_id))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="runtime",
                domain=row["department"], event_type="resource_budget.released",
                aggregate_id=request_id, correlation_id=row["task_id"],
                payload={"reason_code": reason_code, "reserved_units": row["reserved_units"]})
        return {"request_id": request_id, "status": "RELEASED", "event_id": event.event_id}
