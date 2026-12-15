"""Evidence-backed institutional graph, decision journal and opportunity registry.

These services record knowledge and proposals; they do not execute external actions.
The append-only WI event ledger remains the audit source. SQLite tables are query projections.
"""
from __future__ import annotations
from contextlib import closing

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .ledger import EventLedger, utc_now
from .decision_envelope import decision_envelope_digest, validate_decision_envelope


def _required(value: str, label: str) -> str:
    """Validate a required human-readable or identifier field."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _probability(value: float, label: str = "probability") -> float:
    """Constrain a probability or confidence value to the closed unit interval."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise ValueError(f"{label} must be between 0 and 1")
    return float(value)


class InstitutionalGraph:
    """Temporal provenance-aware graph projection for institutional knowledge."""

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, ledger: EventLedger):
        self.database = str(Path(database).resolve())
        self.ledger = ledger
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("InstitutionalGraph and EventLedger must share one database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS graph_nodes (
                node_id TEXT PRIMARY KEY, node_type TEXT NOT NULL, label TEXT NOT NULL,
                compartment TEXT NOT NULL, source_ref TEXT NOT NULL, confidence REAL NOT NULL,
                valid_from TEXT NOT NULL, valid_until TEXT, schema_version TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS graph_edges (
                edge_id TEXT PRIMARY KEY, source_node TEXT NOT NULL REFERENCES graph_nodes(node_id),
                target_node TEXT NOT NULL REFERENCES graph_nodes(node_id), relation TEXT NOT NULL,
                compartment TEXT NOT NULL, source_ref TEXT NOT NULL, confidence REAL NOT NULL,
                valid_from TEXT NOT NULL, valid_until TEXT, schema_version TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_graph_edges_source ON graph_edges(source_node)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_graph_edges_target ON graph_edges(target_node)")

    def add_node(self, *, node_id: str, node_type: str, label: str, compartment: str,
                 source_ref: str, confidence: float = 1.0, valid_from: str | None = None,
                 valid_until: str | None = None, actor_id: str = "WI",
                 _owner_sessions: Any = None, _owner_session: str | None = None) -> dict[str, Any]:
        """Add a sourced graph entity; corrections are new events, not silent overwrites."""
        values = [_required(v, name) for v, name in (
            (node_id, "node_id"), (node_type, "node_type"), (label, "label"),
            (compartment, "compartment"), (source_ref, "source_ref"), (actor_id, "actor_id"))]
        node_id, node_type, label, compartment, source_ref, actor_id = values
        confidence = _probability(confidence, "confidence")
        start = valid_from or utc_now()
        if valid_until is not None and valid_until < start:
            raise ValueError("valid_until cannot precede valid_from")
        created = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != "FGT":
                    raise PermissionError("Only FGT may write the institutional graph")
                actor_id = identity.owner_id
            db.execute("INSERT INTO graph_nodes VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (node_id, node_type, label, compartment, source_ref, confidence,
                        start, valid_until, "1.0.0", created))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id,
                actor_version="core", domain=compartment,
                event_type="graph.node.created", aggregate_id=node_id, correlation_id=node_id,
                payload={"node_type": node_type, "label": label, "source_ref": source_ref,
                         "confidence": confidence, "schema_version": "1.0.0"})
        return {"node_id": node_id, "node_type": node_type, "label": label,
                "compartment": compartment, "source_ref": source_ref, "confidence": confidence,
                "valid_from": start, "valid_until": valid_until, "event_id": event.event_id}

    def add_edge(self, *, edge_id: str, source_node: str, target_node: str, relation: str,
                 compartment: str, source_ref: str, confidence: float = 1.0,
                 valid_from: str | None = None, valid_until: str | None = None,
                 actor_id: str = "WI", _owner_sessions: Any = None,
                 _owner_session: str | None = None) -> dict[str, Any]:
        """Connect two existing entities with a sourced, time-bounded relation."""
        edge_id, source_node, target_node, relation, compartment, source_ref, actor_id = [
            _required(v, name) for v, name in (
                (edge_id, "edge_id"), (source_node, "source_node"), (target_node, "target_node"),
                (relation, "relation"), (compartment, "compartment"),
                (source_ref, "source_ref"), (actor_id, "actor_id"))]
        confidence = _probability(confidence, "confidence")
        start = valid_from or utc_now()
        if valid_until is not None and valid_until < start:
            raise ValueError("valid_until cannot precede valid_from")
        created = utc_now()
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != "FGT":
                    raise PermissionError("Only FGT may write the institutional graph")
                actor_id = identity.owner_id
            db.execute("INSERT INTO graph_edges VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       (edge_id, source_node, target_node, relation, compartment, source_ref,
                        confidence, start, valid_until, "1.0.0", created))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id,
                actor_version="core", domain=compartment,
                event_type="graph.edge.created", aggregate_id=edge_id, correlation_id=edge_id,
                payload={"source_node": source_node, "target_node": target_node,
                         "relation": relation, "source_ref": source_ref, "confidence": confidence})
        return {"edge_id": edge_id, "source_node": source_node, "target_node": target_node,
                "relation": relation, "compartment": compartment, "source_ref": source_ref,
                "confidence": confidence, "event_id": event.event_id}

    def neighbors(self, node_id: str, *, relation: str | None = None,
                  compartment: str | None = None,
                  _owner_sessions: Any = None, _owner_session: str | None = None) -> list[dict[str, Any]]:
        """Return adjacent edges; an explicit compartment hides cross-compartment endpoints.

        The unscoped form is a trusted internal projection only. Authenticated callers
        must request one compartment through InstitutionalGraphOwnerAccess.
        """
        _required(node_id, "node_id")
        if compartment is not None:
            compartment = _required(compartment, "compartment")
        with self._connect() as db:
            db.execute("BEGIN")
            if _owner_sessions is not None:
                identity = _owner_sessions.verify(_owner_session, _connection=db)
                if identity.owner_id != "FGT":
                    raise PermissionError("Only FGT may read the institutional graph")
                if compartment is None:
                    raise PermissionError("An explicit graph compartment is required")
            db.row_factory = sqlite3.Row
            sql = """SELECT e.*, CASE WHEN e.source_node=? THEN e.target_node
                ELSE e.source_node END AS neighbor_id FROM graph_edges e
                JOIN graph_nodes source_node ON source_node.node_id=e.source_node
                JOIN graph_nodes target_node ON target_node.node_id=e.target_node
                WHERE (e.source_node=? OR e.target_node=?)"""
            params: list[Any] = [node_id, node_id, node_id]
            if compartment is not None:
                sql += """ AND e.compartment=? AND source_node.compartment=?
                    AND target_node.compartment=?"""
                params.extend((compartment, compartment, compartment))
            sql += " ORDER BY e.created_at"
            rows = db.execute(sql, tuple(params)).fetchall()
        results = [dict(row) for row in rows]
        if relation is not None:
            results = [row for row in results if row["relation"] == relation]
        return results


class InstitutionalGraphOwnerAccess:
    """FGT-only trusted façade; raw graph methods are internal primitives."""

    def __init__(self, graph: InstitutionalGraph, owner_sessions: Any):
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("A trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(graph.database).resolve():
            raise ValueError("InstitutionalGraph and OwnerSessionAuthority must share one database")
        self.graph = graph
        self.owner_sessions = owner_sessions

    def add_node(self, *, owner_token: str, node_id: str, node_type: str, label: str,
                 compartment: str, source_ref: str, confidence: float = 1.0,
                 valid_from: str | None = None, valid_until: str | None = None) -> dict[str, Any]:
        return self.graph.add_node(node_id=node_id, node_type=node_type, label=label,
            compartment=compartment, source_ref=source_ref, confidence=confidence,
            valid_from=valid_from, valid_until=valid_until,
            _owner_sessions=self.owner_sessions, _owner_session=owner_token)

    def add_edge(self, *, owner_token: str, edge_id: str, source_node: str,
                 target_node: str, relation: str, compartment: str, source_ref: str,
                 confidence: float = 1.0, valid_from: str | None = None,
                 valid_until: str | None = None) -> dict[str, Any]:
        return self.graph.add_edge(edge_id=edge_id, source_node=source_node,
            target_node=target_node, relation=relation, compartment=compartment,
            source_ref=source_ref, confidence=confidence, valid_from=valid_from,
            valid_until=valid_until, _owner_sessions=self.owner_sessions,
            _owner_session=owner_token)

    def neighbors(self, *, owner_token: str, node_id: str, compartment: str,
                  relation: str | None = None) -> list[dict[str, Any]]:
        """Read only edges whose edge and both endpoints belong to this compartment."""
        compartment = _required(compartment, "compartment")
        return self.graph.neighbors(node_id, relation=relation, compartment=compartment,
            _owner_sessions=self.owner_sessions, _owner_session=owner_token)


class DecisionJournal:
    """Decision records and pre-outcome forecasts for later calibration.

    Security contract: create/create_from_envelope/add_forecast and get/brier_scores
    are trusted internal primitives; their actor fields or read access are not
    authenticated. External writers must use the runtime-session facades and external
    readers must use an explicitly authorized projection. resolve() is Owner-session
    authenticated on its write transaction. No agent-scoped forecast reader exists.
    """

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str,
                 runtime_sessions: Any = None):
        self.database = str(Path(database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("DecisionJournal and EventLedger must share one database")
        if runtime_sessions is not None:
            if not callable(getattr(runtime_sessions, "verify", None)):
                raise ValueError("DecisionJournal runtime_sessions must be a trusted SessionAuthority")
            if Path(runtime_sessions.database).resolve() != Path(self.database).resolve():
                raise ValueError("DecisionJournal and SessionAuthority must share one database")
        self.ledger = ledger
        self.owner_id = _required(owner_id, "owner_id")
        # RuntimeHost supplies the canonical authority object. A caller cannot replace it
        # with another authority that happens to point at the same SQLite file.
        self.runtime_sessions = runtime_sessions
        self._initialize_schema()

    def _initialize_schema(self) -> None:
        """Create journal storage at construction, independent of optional auth facades."""
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS decisions (
                decision_id TEXT PRIMARY KEY, question TEXT NOT NULL, decision_owner TEXT NOT NULL,
                status TEXT NOT NULL, options_json TEXT NOT NULL, evidence_json TEXT NOT NULL,
                assumptions_json TEXT NOT NULL, created_at TEXT NOT NULL,
                outcome REAL, outcome_evidence_ref TEXT, resolved_at TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS decision_forecasts (
                forecast_id TEXT PRIMARY KEY, decision_id TEXT NOT NULL REFERENCES decisions(decision_id),
                forecaster_id TEXT NOT NULL, runtime_version TEXT NOT NULL, probability REAL NOT NULL,
                forecast_key TEXT NOT NULL, evidence_ref TEXT NOT NULL, created_at TEXT NOT NULL,
                UNIQUE(decision_id, forecaster_id, forecast_key))""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_forecasts_decision ON decision_forecasts(decision_id)")

    def _require_runtime_authority(self, runtime_sessions: Any) -> None:
        if self.runtime_sessions is None:
            raise PermissionError("DecisionJournal is not bound to a canonical RuntimeHost SessionAuthority")
        if not callable(getattr(runtime_sessions, "verify", None)):
            raise PermissionError("Trusted SessionAuthority is required")
        if Path(runtime_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("DecisionJournal and SessionAuthority must share one SQLite database")
        if runtime_sessions is not self.runtime_sessions:
            raise PermissionError("DecisionJournal requires its canonical RuntimeHost SessionAuthority")

    def create(self, *, decision_id: str, question: str, decision_owner: str,
               options: list[str], evidence_refs: list[str], assumptions: dict[str, Any]) -> dict[str, Any]:
        """Legacy internal proposal write; decision_owner is attribution, not authentication."""
        decision_id = _required(decision_id, "decision_id")
        question = _required(question, "question")
        decision_owner = _required(decision_owner, "decision_owner")
        if not options or any(not isinstance(x, str) or not x.strip() for x in options):
            raise ValueError("At least one non-empty decision option is required")
        if not isinstance(evidence_refs, list) or any(not isinstance(x, str) or not x.strip() for x in evidence_refs):
            raise ValueError("evidence_refs must be a list of non-empty references")
        if not isinstance(assumptions, dict):
            raise ValueError("assumptions must be an object")
        created = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (decision_id, question, decision_owner, "PROPOSED", json.dumps(options),
                 json.dumps(evidence_refs), json.dumps(assumptions, sort_keys=True), created,
                 None, None, None))
            self.ledger.append_in_transaction(db, actor_id=decision_owner, actor_version="unknown",
                domain="CORE", event_type="decision.proposed", aggregate_id=decision_id,
                correlation_id=decision_id,
                payload={"question": question, "options": options, "evidence_refs": evidence_refs})
        return self.get(decision_id)

    def create_authenticated(self, *, decision_id: str, question: str,
                             options: list[str], evidence_refs: list[str],
                             assumptions: dict[str, Any], runtime_sessions: Any,
                             runtime_session: str) -> dict[str, Any]:
        """Create a decision from a live runtime principal on the write transaction."""
        self._require_runtime_authority(runtime_sessions)
        decision_id = _required(decision_id, "decision_id")
        question = _required(question, "question")
        if not isinstance(options, list) or not options or any(
            not isinstance(item, str) or not item.strip() for item in options
        ):
            raise ValueError("At least one non-empty decision option is required")
        if not isinstance(evidence_refs, list) or any(
            not isinstance(item, str) or not item.strip() for item in evidence_refs
        ):
            raise ValueError("evidence_refs must be a list of non-empty references")
        if not isinstance(assumptions, dict):
            raise ValueError("assumptions must be an object")
        created = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            _, principal = runtime_sessions.verify(runtime_session, _connection=db)
            actor_id = _required(principal.agent_id, "authenticated agent_id")
            runtime_version = _required(principal.runtime_version, "authenticated runtime_version")
            db.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (decision_id, question, actor_id, "PROPOSED", json.dumps(options),
                 json.dumps(evidence_refs), json.dumps(assumptions, sort_keys=True), created,
                 None, None, None))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id,
                actor_version=runtime_version, domain="CORE", event_type="decision.proposed",
                aggregate_id=decision_id, correlation_id=decision_id,
                payload={"question": question, "options": options, "evidence_refs": evidence_refs,
                         "authorization_basis": "transaction-bound-runtime-session"})
        # Do not call the raw get() projection here: it includes every agent's
        # forecasts and is not an agent-scoped read facade.
        return {
            "decision_id": decision_id, "question": question,
            "decision_owner": actor_id, "status": "PROPOSED",
            "options": list(options), "evidence_refs": list(evidence_refs),
            "assumptions": dict(assumptions), "created_at": created,
            "forecasts": [], "event_id": event.event_id,
        }

    def create_from_envelope(self, envelope: dict[str, Any]) -> dict[str, Any]:
        """Legacy trusted-orchestrator envelope write; this method does not authenticate.

        It records a proposal only. It does not approve policy, authorize tools or execute
        the proposed action. Use create_from_envelope_authenticated at runtime boundaries.
        """
        normalized = validate_decision_envelope(envelope)
        digest = decision_envelope_digest(normalized)
        proposer = next(item for item in normalized["opinions"] if item["role"] == "PROPOSER")
        decision_id = normalized["envelope_id"]
        evidence_refs = [
            f'{item["evidence_id"]}:{item["content_sha256"]}'
            for item in normalized["evidence"]
        ]
        assumptions = {
            "decision_envelope": normalized,
            "decision_envelope_digest": digest,
            "mission_id": normalized["mission_id"],
            "compartment": normalized["compartment"],
            "risk_level": normalized["risk_level"],
            "assumptions": normalized["assumptions"],
            "unknowns": normalized["unknowns"],
        }
        created = normalized["created_at"]
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO decisions
                (decision_id,question,decision_owner,status,options_json,evidence_json,
                 assumptions_json,created_at,outcome,outcome_evidence_ref,resolved_at)
                VALUES (?,?,?,'PROPOSED',?,?,?,?,NULL,NULL,NULL)""",
                (decision_id, normalized["proposal"]["question"], proposer["agent_id"],
                 json.dumps(normalized["proposal"]["options"], sort_keys=True),
                 json.dumps(evidence_refs, sort_keys=True),
                 json.dumps(assumptions, sort_keys=True, separators=(",", ":")), created))
            event = self.ledger.append_in_transaction(db, actor_id=proposer["agent_id"],
                actor_version=proposer["model_version"], domain=normalized["compartment"],
                event_type="decision.envelope.recorded", aggregate_id=decision_id,
                correlation_id=normalized["mission_id"],
                payload={"envelope_digest": digest, "schema_version": normalized["schema_version"],
                         "mission_id": normalized["mission_id"], "state": normalized["state"],
                         "claim_count": len(normalized["claims"]),
                         "evidence_count": len(normalized["evidence"]),
                         "opinion_count": len(normalized["opinions"]),
                         "objection_count": len(normalized["objections"]),
                         "execution_authorized": False})
        return self.get(decision_id) | {"envelope_digest": digest, "event_id": event.event_id}

    def create_from_envelope_authenticated(self, envelope: dict[str, Any], *,
                                           runtime_sessions: Any,
                                           runtime_session: str) -> dict[str, Any]:
        """Persist an envelope only when its proposer matches a live runtime session."""
        self._require_runtime_authority(runtime_sessions)
        normalized = validate_decision_envelope(envelope)
        digest = decision_envelope_digest(normalized)
        proposer = next(item for item in normalized["opinions"] if item["role"] == "PROPOSER")
        decision_id = normalized["envelope_id"]
        evidence_refs = [
            f'{item["evidence_id"]}:{item["content_sha256"]}'
            for item in normalized["evidence"]
        ]
        assumptions = {
            "decision_envelope": normalized,
            "decision_envelope_digest": digest,
            "mission_id": normalized["mission_id"],
            "compartment": normalized["compartment"],
            "risk_level": normalized["risk_level"],
            "assumptions": normalized["assumptions"],
            "unknowns": normalized["unknowns"],
        }
        created = normalized["created_at"]
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            _, principal = runtime_sessions.verify(runtime_session, _connection=db)
            actor_id = _required(principal.agent_id, "authenticated agent_id")
            runtime_version = _required(principal.runtime_version, "authenticated runtime_version")
            if actor_id != proposer["agent_id"] or runtime_version != proposer["model_version"]:
                raise PermissionError("Decision envelope proposer does not match the authenticated runtime principal")
            db.execute("""INSERT INTO decisions
                (decision_id,question,decision_owner,status,options_json,evidence_json,
                 assumptions_json,created_at,outcome,outcome_evidence_ref,resolved_at)
                VALUES (?,?,?,'PROPOSED',?,?,?,?,NULL,NULL,NULL)""",
                (decision_id, normalized["proposal"]["question"], actor_id,
                 json.dumps(normalized["proposal"]["options"], sort_keys=True),
                 json.dumps(evidence_refs, sort_keys=True),
                 json.dumps(assumptions, sort_keys=True, separators=(",", ":")), created))
            event = self.ledger.append_in_transaction(db, actor_id=actor_id,
                actor_version=runtime_version, domain=normalized["compartment"],
                event_type="decision.envelope.recorded", aggregate_id=decision_id,
                correlation_id=normalized["mission_id"],
                payload={"envelope_digest": digest, "schema_version": normalized["schema_version"],
                         "mission_id": normalized["mission_id"], "state": normalized["state"],
                         "claim_count": len(normalized["claims"]),
                         "evidence_count": len(normalized["evidence"]),
                         "opinion_count": len(normalized["opinions"]),
                         "objection_count": len(normalized["objections"]),
                         "execution_authorized": False,
                         "authorization_basis": "transaction-bound-runtime-session"})
        # Avoid raw get(): the projection contains forecasts from every agent.
        return {
            "decision_id": decision_id,
            "question": normalized["proposal"]["question"],
            "decision_owner": actor_id,
            "status": "PROPOSED",
            "options": list(normalized["proposal"]["options"]),
            "evidence_refs": list(evidence_refs),
            "assumptions": assumptions,
            "created_at": created,
            "forecasts": [],
            "envelope_digest": digest,
            "event_id": event.event_id,
        }

    def add_forecast(self, *, forecast_id: str, decision_id: str, forecaster_id: str,
                     runtime_version: str, probability: float, forecast_key: str,
                     evidence_ref: str) -> dict[str, Any]:
        """Legacy internal forecast write; forecaster_id/runtime_version are attribution only."""
        forecast_id, decision_id, forecaster_id, runtime_version, forecast_key, evidence_ref = [
            _required(v, name) for v, name in (
                (forecast_id, "forecast_id"), (decision_id, "decision_id"),
                (forecaster_id, "forecaster_id"), (runtime_version, "runtime_version"),
                (forecast_key, "forecast_key"), (evidence_ref, "evidence_ref"))]
        probability = _probability(probability)
        created = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            decision = db.execute("SELECT outcome FROM decisions WHERE decision_id=?",
                (decision_id,)).fetchone()
            if decision is None:
                raise KeyError(decision_id)
            if decision[0] is not None:
                raise ValueError("Forecasts cannot be added after the decision outcome is recorded")
            db.execute("INSERT INTO decision_forecasts VALUES (?,?,?,?,?,?,?,?)",
                (forecast_id, decision_id, forecaster_id, runtime_version, probability,
                 forecast_key, evidence_ref, created))
            event = self.ledger.append_in_transaction(db, actor_id=forecaster_id,
                actor_version=runtime_version, domain="CORE",
                event_type="decision.forecast.locked", aggregate_id=decision_id,
                correlation_id=decision_id,
                payload={"forecast_id": forecast_id, "probability": probability,
                         "forecast_key": forecast_key, "evidence_ref": evidence_ref})
        return {"forecast_id": forecast_id, "decision_id": decision_id,
                "forecaster_id": forecaster_id, "probability": probability,
                "forecast_key": forecast_key, "created_at": created, "event_id": event.event_id}

    def add_forecast_authenticated(self, *, forecast_id: str, decision_id: str,
                                   probability: float, forecast_key: str, evidence_ref: str,
                                   runtime_sessions: Any, runtime_session: str) -> dict[str, Any]:
        """Record a forecast using the live runtime principal and version from SQLite."""
        self._require_runtime_authority(runtime_sessions)
        forecast_id, decision_id, forecast_key, evidence_ref = [
            _required(value, label) for value, label in (
                (forecast_id, "forecast_id"), (decision_id, "decision_id"),
                (forecast_key, "forecast_key"), (evidence_ref, "evidence_ref"))
        ]
        probability = _probability(probability)
        created = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            _, principal = runtime_sessions.verify(runtime_session, _connection=db)
            forecaster_id = _required(principal.agent_id, "authenticated agent_id")
            runtime_version = _required(principal.runtime_version, "authenticated runtime_version")
            decision = db.execute("SELECT outcome FROM decisions WHERE decision_id=?",
                                  (decision_id,)).fetchone()
            if decision is None:
                raise KeyError(decision_id)
            if decision[0] is not None:
                raise ValueError("Forecasts cannot be added after the decision outcome is recorded")
            db.execute("INSERT INTO decision_forecasts VALUES (?,?,?,?,?,?,?,?)",
                (forecast_id, decision_id, forecaster_id, runtime_version, probability,
                 forecast_key, evidence_ref, created))
            event = self.ledger.append_in_transaction(db, actor_id=forecaster_id,
                actor_version=runtime_version, domain="CORE", event_type="decision.forecast.locked",
                aggregate_id=decision_id, correlation_id=decision_id,
                payload={"forecast_id": forecast_id, "probability": probability,
                         "forecast_key": forecast_key, "evidence_ref": evidence_ref,
                         "authorization_basis": "transaction-bound-runtime-session"})
        return {"forecast_id": forecast_id, "decision_id": decision_id,
                "forecaster_id": forecaster_id, "runtime_version": runtime_version,
                "probability": probability, "forecast_key": forecast_key,
                "created_at": created, "event_id": event.event_id}

    def resolve(self, *, decision_id: str, outcome: float, evidence_ref: str,
                owner_sessions: Any, owner_session: str) -> dict[str, Any]:
        """Record a sourced outcome once using a live Owner session in the write transaction."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("DecisionJournal and OwnerSessionAuthority must share one database")
        outcome = _probability(outcome, "outcome")
        if outcome not in (0.0, 1.0):
            raise ValueError("Brier outcome must be binary: 0 or 1")
        evidence_ref = _required(evidence_ref, "evidence_ref")
        resolved = utc_now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            identity = owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Authenticated session is not the configured Owner")
            actor_id = identity.owner_id
            decision = db.execute("SELECT outcome FROM decisions WHERE decision_id=?",
                (decision_id,)).fetchone()
            if decision is None:
                raise KeyError(decision_id)
            if decision[0] is not None:
                raise ValueError("Decision outcome is already recorded")
            changed = db.execute("""UPDATE decisions SET status='RESOLVED',
                outcome=?, outcome_evidence_ref=?, resolved_at=?
                WHERE decision_id=? AND outcome IS NULL""",
                (outcome, evidence_ref, resolved, decision_id)).rowcount
            if changed != 1:
                raise RuntimeError("Decision outcome changed during resolution")
            event = self.ledger.append_in_transaction(db, actor_id=actor_id,
                actor_version="owner", domain="CORE", event_type="decision.outcome.recorded",
                aggregate_id=decision_id, correlation_id=decision_id,
                payload={"outcome": outcome, "evidence_ref": evidence_ref})
        return self.get(decision_id) | {"event_id": event.event_id}

    def get(self, decision_id: str) -> dict[str, Any]:
        """Unauthenticated internal projection; includes all forecasts for the decision."""
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM decisions WHERE decision_id=?", (decision_id,)).fetchone()
            if row is None:
                raise KeyError(decision_id)
            forecasts = db.execute("SELECT * FROM decision_forecasts WHERE decision_id=? ORDER BY created_at",
                                   (decision_id,)).fetchall()
        result = dict(row)
        for key in ("options_json", "evidence_json", "assumptions_json"):
            result[key.removesuffix("_json")] = json.loads(result.pop(key))
        result["forecasts"] = [dict(item) for item in forecasts]
        return result

    def get_authenticated(self, decision_id: str, *, owner_sessions: Any,
                         owner_session: str) -> dict[str, Any]:
        """Return a decision and forecasts through an Owner-authenticated read snapshot."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("DecisionJournal and OwnerSessionAuthority must share one database")
        with self._connect() as db:
            db.execute("BEGIN")
            identity = owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Authenticated session is not the configured Owner")
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM decisions WHERE decision_id=?", (decision_id,)).fetchone()
            if row is None:
                raise KeyError(decision_id)
            forecasts = db.execute("SELECT * FROM decision_forecasts WHERE decision_id=? ORDER BY created_at",
                                   (decision_id,)).fetchall()
        result = dict(row)
        for key in ("options_json", "evidence_json", "assumptions_json"):
            result[key.removesuffix("_json")] = json.loads(result.pop(key))
        result["forecasts"] = [dict(item) for item in forecasts]
        return result

    def brier_scores_authenticated(self, decision_id: str, *, owner_sessions: Any,
                                   owner_session: str) -> list[dict[str, Any]]:
        """Score forecasts only after an Owner-authenticated decision snapshot."""
        decision = self.get_authenticated(decision_id, owner_sessions=owner_sessions,
                                          owner_session=owner_session)
        if decision["outcome"] is None:
            raise ValueError("Decision must have a recorded outcome before scoring")
        return [{"forecaster_id": f["forecaster_id"], "runtime_version": f["runtime_version"],
                 "forecast_id": f["forecast_id"], "probability": f["probability"],
                 "outcome": decision["outcome"],
                 "brier_score": (f["probability"] - decision["outcome"]) ** 2}
                for f in decision["forecasts"]]

    def brier_scores(self, decision_id: str) -> list[dict[str, Any]]:
        """Unauthenticated internal projection; never expose to an agent or API caller."""
        decision = self.get(decision_id)
        if decision["outcome"] is None:
            raise ValueError("Decision must have a recorded outcome before scoring")
        return [{"forecaster_id": f["forecaster_id"], "runtime_version": f["runtime_version"],
                 "forecast_id": f["forecast_id"], "probability": f["probability"],
                 "outcome": decision["outcome"],
                 "brier_score": (f["probability"] - decision["outcome"]) ** 2}
                for f in decision["forecasts"]]


OPPORTUNITY_TRANSITIONS = {
    "DISCOVERED": {"UNDER_REVIEW", "REJECTED", "PARKED"},
    "UNDER_REVIEW": {"OWNER_REVIEW", "REJECTED", "PARKED"},
    "OWNER_REVIEW": {"APPROVED", "REJECTED", "PARKED"},
    "APPROVED": {"VALIDATED", "PARKED"},
    "VALIDATED": {"PARKED"},
    "REJECTED": set(),
    "PARKED": set(),
}


class OpportunityRegistry:
    """Evidence-backed opportunity pipeline; approval never performs the opportunity."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str):
        self.database = str(Path(database).resolve())
        if Path(ledger.database).resolve() != Path(self.database).resolve():
            raise ValueError("OpportunityRegistry and EventLedger must share one database")
        self.ledger = ledger
        self.owner_id = _required(owner_id, "owner_id")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS opportunities (
                opportunity_id TEXT PRIMARY KEY, title TEXT NOT NULL, source_url TEXT NOT NULL,
                captured_at TEXT NOT NULL, description TEXT NOT NULL, estimated_cost_eur REAL NOT NULL,
                hidden_costs_json TEXT NOT NULL, probability REAL NOT NULL, risk_level TEXT NOT NULL,
                terms_reviewed INTEGER NOT NULL, legal_notes TEXT NOT NULL, status TEXT NOT NULL,
                created_by TEXT NOT NULL, updated_at TEXT NOT NULL)""")

    def create(self, *, opportunity_id: str, title: str, source_url: str, description: str,
               estimated_cost_eur: float, hidden_costs: list[str], probability: float,
               risk_level: str, terms_reviewed: bool, legal_notes: str,
               created_by: str) -> dict[str, Any]:
        """Record a research finding; URL is a source, not an instruction to browse or act."""
        opportunity_id, title, source_url, description, risk_level, legal_notes, created_by = [
            _required(v, name) for v, name in (
                (opportunity_id, "opportunity_id"), (title, "title"), (source_url, "source_url"),
                (description, "description"), (risk_level, "risk_level"),
                (legal_notes, "legal_notes"), (created_by, "created_by"))]
        parsed = urlsplit(source_url)
        if parsed.scheme not in {"https", "http"} or not parsed.netloc:
            raise ValueError("source_url must be an absolute HTTP(S) URL")
        if isinstance(estimated_cost_eur, bool) or not isinstance(estimated_cost_eur, (int, float)) or estimated_cost_eur < 0:
            raise ValueError("estimated_cost_eur must be a non-negative number")
        if not isinstance(hidden_costs, list) or any(not isinstance(x, str) or not x.strip() for x in hidden_costs):
            raise ValueError("hidden_costs must be a list of non-empty strings")
        probability = _probability(probability)
        if not isinstance(terms_reviewed, bool):
            raise ValueError("terms_reviewed must be boolean")
        created = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO opportunities VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (opportunity_id, title, source_url, created, description, float(estimated_cost_eur),
                 json.dumps(hidden_costs), probability, risk_level, int(terms_reviewed),
                 legal_notes, "DISCOVERED", created_by, created))
            event = self.ledger.append_in_transaction(db, actor_id=created_by,
                actor_version="unknown", domain="RESEARCH", event_type="opportunity.discovered",
                aggregate_id=opportunity_id, correlation_id=opportunity_id,
                payload={"title": title, "source_url": source_url, "estimated_cost_eur": float(estimated_cost_eur),
                         "probability": probability, "risk_level": risk_level, "terms_reviewed": terms_reviewed})
        return self.get(opportunity_id) | {"event_id": event.event_id}

    def transition(self, opportunity_id: str, target: str, *, actor_id: str | None = None,
                   owner_sessions: Any = None, owner_session: str | None = None) -> dict[str, Any]:
        """Move a proposal through review; APPROVED requires a live Owner session."""
        if target == "APPROVED":
            if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
                raise PermissionError("Trusted OwnerSessionAuthority is required for opportunity approval")
            if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
                raise ValueError("OpportunityRegistry and OwnerSessionAuthority must share one database")
        else:
            actor_id = _required(actor_id, "actor_id")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            if target == "APPROVED":
                identity = owner_sessions.verify(owner_session, _connection=db)
                if identity.owner_id != self.owner_id:
                    raise PermissionError("Authenticated session is not the configured Owner")
                actor_id = identity.owner_id
            row = db.execute("SELECT * FROM opportunities WHERE opportunity_id=?",
                (opportunity_id,)).fetchone()
            if row is None:
                raise KeyError(opportunity_id)
            record = dict(row)
            if target not in OPPORTUNITY_TRANSITIONS.get(record["status"], set()):
                raise ValueError(f"Invalid opportunity transition: {record['status']} -> {target}")
            if target == "APPROVED" and not record["terms_reviewed"]:
                raise ValueError("Terms must be reviewed before an opportunity can be approved")
            if target == "APPROVED" and record["estimated_cost_eur"] != 0:
                raise ValueError("Zero-budget mode cannot approve opportunities with upfront EUR cost")
            changed = db.execute("""UPDATE opportunities SET status=?, updated_at=?
                WHERE opportunity_id=? AND status=?""",
                (target, now, opportunity_id, record["status"])).rowcount
            if changed != 1:
                raise RuntimeError("Opportunity status changed during transition")
            event = self.ledger.append_in_transaction(db, actor_id=actor_id,
                actor_version="unknown", domain="RESEARCH",
                event_type="opportunity.status.changed", aggregate_id=opportunity_id,
                correlation_id=opportunity_id,
                payload={"from": record["status"], "to": target})
        return self.get(opportunity_id) | {"event_id": event.event_id}

    def get_authenticated(self, opportunity_id: str, *, owner_sessions: Any,
                         owner_session: str) -> dict[str, Any]:
        """Return opportunity details through a transaction-bound Owner read."""
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise PermissionError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OpportunityRegistry and OwnerSessionAuthority must share one database")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            identity = owner_sessions.verify(owner_session, _connection=db)
            if identity.owner_id != self.owner_id:
                raise PermissionError("Authenticated session is not the configured Owner")
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM opportunities WHERE opportunity_id=?", (opportunity_id,)).fetchone()
        if row is None:
            raise KeyError(opportunity_id)
        result = dict(row)
        result["hidden_costs"] = json.loads(result.pop("hidden_costs_json"))
        return result

    def get(self, opportunity_id: str) -> dict[str, Any]:
        """Return a research record with decoded hidden-cost list (internal projection)."""
        with closing(sqlite3.connect(self.database)) as db, db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM opportunities WHERE opportunity_id=?", (opportunity_id,)).fetchone()
        if row is None:
            raise KeyError(opportunity_id)
        result = dict(row)
        result["hidden_costs"] = json.loads(result.pop("hidden_costs_json"))
        result["terms_reviewed"] = bool(result["terms_reviewed"])
        return result
