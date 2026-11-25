"""Durable multi-scope resource budgets for WI runtime work.

Budgets are explicit Owner-configured integer units (for example estimated tokens or
normalized compute units). This module does not infer provider prices or actual token
counts. Missing limits fail closed; overruns are recorded and block future reservations.
"""
from __future__ import annotations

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
        "tool": "owner_defined_operation_units", "compute": "inference_tokens",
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
        with sqlite3.connect(self.database) as db:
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

    def set_limit(self, *, owner_id: str, dimension: str, scope_id: str,
                  period: str, max_units: int) -> dict[str, Any]:
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may configure resource budgets")
        if dimension not in self.DIMENSIONS or not isinstance(scope_id, str) or not scope_id.strip():
            raise ValueError("A supported dimension and non-empty scope are required")
        period = self._validate_period(period)
        if isinstance(max_units, bool) or not isinstance(max_units, int) or max_units < 1:
            raise ValueError("max_units must be a positive integer")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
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
        with sqlite3.connect(self.database, timeout=10) as db:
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
        with sqlite3.connect(self.database, timeout=10) as db:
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
                         actual_units: int) -> dict[str, Any]:
        if isinstance(actual_units, bool) or not isinstance(actual_units, int) or actual_units < 0:
            raise ValueError("actual_units must be a non-negative integer")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM resource_dimension_reservations WHERE request_id=?",
                             (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
            if row["actor_id"] != actor_id:
                raise ResourceBudgetDenied("Only the reserving actor may settle auxiliary usage")
            if row["status"] == "SETTLED":
                if row["actual_units"] != actual_units:
                    raise ResourceBudgetDenied("Auxiliary settlement is immutable")
                return dict(row)
            if row["status"] != "RESERVED":
                raise ResourceBudgetDenied("Only a live auxiliary reservation can be settled")
            overrun = int(actual_units > row["reserved_units"])
            now = utc_now()
            db.execute("""UPDATE resource_dimension_reservations SET status='SETTLED',
                actual_units=?,overrun=?,settled_at=? WHERE request_id=? AND status='RESERVED'""",
                (actual_units, overrun, now, request_id))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="runtime",
                domain="operations", event_type="resource_budget.auxiliary_settled",
                aggregate_id=request_id, correlation_id=row["correlation_id"],
                payload={"dimension": row["dimension"], "scope_id": row["scope_id"],
                         "reserved_units": row["reserved_units"], "actual_units": actual_units,
                         "overrun": bool(overrun), "period": row["period"]})
        return {"request_id": request_id, "status": "SETTLED",
                "dimension": row["dimension"], "reserved_units": row["reserved_units"],
                "actual_units": actual_units, "overrun": bool(overrun), "event_id": event.event_id}

    def release_auxiliary(self, *, request_id: str, actor_id: str,
                          reason_code: str) -> dict[str, Any]:
        if (not isinstance(reason_code, str) or not reason_code
                or not reason_code.replace("_", "").isalnum() or len(reason_code) > 64):
            raise ValueError("A short sanitized reason code is required")
        with sqlite3.connect(self.database, timeout=10) as db:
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

    def settle(self, *, request_id: str, actor_id: str, actual_units: int) -> dict[str, Any]:
        if isinstance(actual_units, bool) or not isinstance(actual_units, int) or actual_units < 0:
            raise ValueError("actual_units must be a non-negative integer")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM resource_budget_reservations WHERE request_id=?",
                             (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
            if row["status"] == "SETTLED":
                if row["actual_units"] != actual_units:
                    raise ResourceBudgetDenied("Settled usage is immutable")
                return dict(row)
            if row["status"] != "RESERVED":
                raise ResourceBudgetDenied("Only a live reservation can be settled")
            overrun = int(actual_units > row["reserved_units"])
            now = utc_now()
            db.execute("""UPDATE resource_budget_reservations SET status='SETTLED',
                actual_units=?,overrun=?,settled_at=? WHERE request_id=? AND status='RESERVED'""",
                (actual_units, overrun, now, request_id))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id, actor_version="runtime",
                domain=row["department"], event_type="resource_budget.settled",
                aggregate_id=request_id, correlation_id=row["task_id"],
                payload={"reserved_units": row["reserved_units"], "actual_units": actual_units,
                         "overrun": bool(overrun), "period": row["period"]})
        return {"request_id": request_id, "status": "SETTLED",
                "reserved_units": row["reserved_units"], "actual_units": actual_units,
                "overrun": bool(overrun), "event_id": event.event_id}


    def summary(self, *, owner_id: str, period: str | None = None) -> dict[str, Any]:
        """Owner-only aggregate reconciliation projection across all budget dimensions."""
        if owner_id != self.owner_id:
            raise PermissionError("Only the canonical Owner may inspect aggregate resource budgets")
        if period is not None:
            period = self._validate_period(period)
        with sqlite3.connect(self.database) as db:
            db.row_factory = sqlite3.Row
            primary_sql = """SELECT period,provider,task_id,agent_id,department,
                COUNT(*) AS reservation_count,
                SUM(CASE WHEN status='RESERVED' THEN reserved_units ELSE 0 END) AS outstanding_units,
                SUM(CASE WHEN status='SETTLED' THEN actual_units ELSE 0 END) AS settled_units,
                SUM(overrun) AS overrun_count
                FROM resource_budget_reservations"""
            auxiliary_sql = """SELECT period,dimension,scope_id,COUNT(*) AS reservation_count,
                SUM(CASE WHEN status='RESERVED' THEN reserved_units ELSE 0 END) AS outstanding_units,
                SUM(CASE WHEN status='SETTLED' THEN actual_units ELSE 0 END) AS settled_units,
                SUM(overrun) AS overrun_count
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

    def release(self, *, request_id: str, actor_id: str, reason_code: str) -> dict[str, Any]:
        if not isinstance(reason_code, str) or not reason_code.replace("_", "").isalnum() or len(reason_code) > 64:
            raise ValueError("A short sanitized reason code is required")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM resource_budget_reservations WHERE request_id=?",
                             (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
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
