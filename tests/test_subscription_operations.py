"""Invariant tests for the institutional graph, decision journal and opportunity pipeline."""
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from wi.institutional import DecisionJournal, InstitutionalGraph, InstitutionalGraphOwnerAccess, OpportunityRegistry
from wi.owner_auth import OwnerSessionAuthority
from wi.ledger import EventLedger
from wi.runtime import AgentPrincipal, SessionAuthority


class InstitutionalGraphTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.graph = InstitutionalGraph(self.db, self.ledger)

    def tearDown(self):
        self.temp.cleanup()

    def test_nodes_and_edges_preserve_provenance(self):
        self.graph.add_node(node_id="agent:alpha", node_type="agent", label="Alpha",
                            compartment="CORE", source_ref="roster:alpha")
        self.graph.add_node(node_id="skill:python", node_type="skill", label="Python",
                            compartment="CORE", source_ref="taxonomy:python")
        edge = self.graph.add_edge(edge_id="edge:alpha-python", source_node="agent:alpha",
                                   target_node="skill:python", relation="demonstrated_skill",
                                   compartment="CORE", source_ref="assessment:42", confidence=0.8)
        self.assertEqual(edge["relation"], "demonstrated_skill")
        self.assertEqual(self.graph.neighbors("agent:alpha")[0]["neighbor_id"], "skill:python")

    def test_graph_rejects_missing_provenance_and_unknown_endpoints(self):
        with self.assertRaises(ValueError):
            self.graph.add_node(node_id="x", node_type="fact", label="X",
                                compartment="CORE", source_ref="")
        with self.assertRaises(Exception):
            self.graph.add_edge(edge_id="bad", source_node="missing", target_node="missing",
                                relation="related_to", compartment="CORE", source_ref="test:1")

    def test_graph_projection_and_ledger_rollback_together(self):
        original=self.ledger.append_in_transaction
        def fail_append(*args,**kwargs):
            raise RuntimeError("injected graph ledger failure")
        self.ledger.append_in_transaction=fail_append
        with self.assertRaisesRegex(RuntimeError,"injected graph ledger failure"):
            self.graph.add_node(node_id="agent:rollback",node_type="agent",label="Rollback",
                compartment="CORE",source_ref="roster:rollback")
        self.ledger.append_in_transaction=original
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM graph_nodes WHERE node_id='agent:rollback'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='graph.node.created' AND aggregate_id='agent:rollback'").fetchone()[0],0)

        self.graph.add_node(node_id="agent:edge-source",node_type="agent",label="Source",
            compartment="CORE",source_ref="roster:source")
        self.graph.add_node(node_id="skill:edge-target",node_type="skill",label="Target",
            compartment="CORE",source_ref="taxonomy:target")
        self.ledger.append_in_transaction=fail_append
        with self.assertRaisesRegex(RuntimeError,"injected graph ledger failure"):
            self.graph.add_edge(edge_id="edge:rollback",source_node="agent:edge-source",
                target_node="skill:edge-target",relation="knows",compartment="CORE",
                source_ref="evidence:rollback")
        self.ledger.append_in_transaction=original
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM graph_edges WHERE edge_id='edge:rollback'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='graph.edge.created' AND aggregate_id='edge:rollback'").fetchone()[0],0)

    def test_owner_graph_facade_derives_actor_from_verified_fgt_session(self):
        owner_sessions=OwnerSessionAuthority(b"g"*32,self.db,owner_id="FGT")
        access=InstitutionalGraphOwnerAccess(self.graph,owner_sessions)
        token=owner_sessions.issue()
        original=owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        owner_sessions.verify=verify_in_transaction
        try:
            access.add_node(owner_token=token,node_id="owner:node",node_type="decision",
                label="Founder decision",compartment="FOUNDER_PERSONAL",source_ref="decision:1")
        finally:
            owner_sessions.verify=original
        self.assertEqual(observed,[True])
        events=self.ledger.list_events(aggregate_id="owner:node",limit=10)
        self.assertEqual(len(events),1)
        self.assertEqual(events[0].actor_id,"FGT")
        with self.assertRaises(PermissionError):
            access.neighbors(owner_token="invalid",node_id="owner:node",compartment="FOUNDER_PERSONAL")

        legacy_sessions=OwnerSessionAuthority(b"g"*32,self.db,owner_id="owner")
        legacy_access=InstitutionalGraphOwnerAccess(self.graph,legacy_sessions)
        with self.assertRaises(PermissionError):
            legacy_access.neighbors(owner_token=legacy_sessions.issue(),node_id="owner:node",compartment="FOUNDER_PERSONAL")

    def test_owner_graph_read_is_confined_to_one_compartment_and_hides_cross_compartment_edges(self):
        owner_sessions=OwnerSessionAuthority(b"m"*32,self.db,owner_id="FGT")
        access=InstitutionalGraphOwnerAccess(self.graph,owner_sessions)
        token=owner_sessions.issue()
        self.graph.add_node(node_id="core:a",node_type="fact",label="Core A",
            compartment="CORE",source_ref="test:core-a")
        self.graph.add_node(node_id="core:b",node_type="fact",label="Core B",
            compartment="CORE",source_ref="test:core-b")
        self.graph.add_node(node_id="finance:c",node_type="fact",label="Finance C",
            compartment="FINANCE",source_ref="test:finance-c")
        self.graph.add_edge(edge_id="core:edge",source_node="core:a",target_node="core:b",
            relation="related",compartment="CORE",source_ref="test:core-edge")
        self.graph.add_edge(edge_id="cross:edge",source_node="core:a",target_node="finance:c",
            relation="related",compartment="CORE",source_ref="test:cross-edge")
        core=access.neighbors(owner_token=token,node_id="core:a",compartment="CORE")
        finance=access.neighbors(owner_token=token,node_id="core:a",compartment="FINANCE")
        self.assertEqual([row["edge_id"] for row in core],["core:edge"])
        self.assertEqual([row["neighbor_id"] for row in core],["core:b"])
        self.assertEqual(finance,[])
        with self.assertRaises(PermissionError):
            self.graph.neighbors("core:a",_owner_sessions=owner_sessions,_owner_session=token)

    def test_graph_requires_shared_ledger_database(self):
        other=EventLedger(Path(self.temp.name)/"other.sqlite3")
        with self.assertRaisesRegex(ValueError,"share one database"):
            InstitutionalGraph(self.db,other)

    def test_graph_rejects_invalid_confidence(self):
        with self.assertRaises(ValueError):
            self.graph.add_node(node_id="x", node_type="fact", label="X",
                                compartment="CORE", source_ref="test:1", confidence=1.1)


class DecisionJournalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.owner_sessions=OwnerSessionAuthority(b"d"*32,self.db,owner_id="owner",ttl_seconds=300)
        self.owner_token=self.owner_sessions.issue()
        self.runtime_sessions = SessionAuthority(
            b"r" * 32,
            [AgentPrincipal(agent_id="research-agent", runtime_version="runtime-v1",
                            departments=("CORE",), skills=("research",))],
            self.db, ttl_seconds=300,
        )
        self.journal = DecisionJournal(
            self.db, self.ledger, owner_id="owner", runtime_sessions=self.runtime_sessions
        )
        self.journal.create(decision_id="d1", question="Will experiment meet its target?",
                            decision_owner="owner", options=["yes", "no"],
                            evidence_refs=["report:baseline"], assumptions={"target": 0.8})

    def tearDown(self):
        self.temp.cleanup()

    def test_forecasts_are_locked_before_outcome_and_scored(self):
        self.journal.add_forecast(forecast_id="f1", decision_id="d1", forecaster_id="agent-a",
                                  runtime_version="model-a", probability=0.7,
                                  forecast_key="target-hit", evidence_ref="analysis:a")
        self.journal.resolve(decision_id="d1", outcome=1.0,
                             evidence_ref="experiment:result", owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertAlmostEqual(self.journal.brier_scores("d1")[0]["brier_score"], 0.09)
        with self.assertRaises(ValueError):
            self.journal.add_forecast(forecast_id="f2", decision_id="d1", forecaster_id="agent-b",
                                      runtime_version="model-b", probability=0.5,
                                      forecast_key="target-hit", evidence_ref="analysis:b")

    def test_only_owner_can_resolve_material_decision(self):
        with self.assertRaises(PermissionError):
            self.journal.resolve(decision_id="d1", outcome=0.0,
                                 evidence_ref="experiment:result", owner_sessions=self.owner_sessions, owner_session="invalid-owner-session")

    def test_decision_writes_and_ledger_events_roll_back_together(self):
        before = len(self.ledger.list_events())
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaises(RuntimeError):
                self.journal.create(decision_id="d2", question="Second decision?",
                    decision_owner="owner", options=["yes","no"],
                    evidence_refs=["source:2"], assumptions={})
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM decisions WHERE decision_id='d2'").fetchone())
        self.assertEqual(len(self.ledger.list_events()), before)
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaises(RuntimeError):
                self.journal.add_forecast(forecast_id="f-fail", decision_id="d1",
                    forecaster_id="agent-a", runtime_version="model-a", probability=.4,
                    forecast_key="atomic-fail", evidence_ref="analysis:fail")
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM decision_forecasts WHERE forecast_id='f-fail'").fetchone())
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaises(RuntimeError):
                self.journal.resolve(decision_id="d1", outcome=1.0,
                    evidence_ref="result:fail", owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertIsNone(self.journal.get("d1")["outcome"])
        self.assertEqual(len(self.ledger.list_events()), before)

    def test_forecast_probability_is_bounded(self):
        with self.assertRaises(ValueError):
            self.journal.add_forecast(forecast_id="f1", decision_id="d1", forecaster_id="agent-a",
                                      runtime_version="model-a", probability=2.0,
                                      forecast_key="target-hit", evidence_ref="analysis:a")


    def _runtime_research_session(self):
        return self.runtime_sessions, self.runtime_sessions.issue("research-agent")

    def test_authenticated_decision_creation_derives_actor_inside_write_transaction(self):
        sessions, token = self._runtime_research_session()
        original = sessions.verify
        observed = []
        def verify_in_transaction(value, *, _connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value, _connection=_connection)
        sessions.verify = verify_in_transaction
        try:
            with patch.object(self.journal, "get",
                              side_effect=AssertionError("authenticated write must not use raw get")):
                decision = self.journal.create_authenticated(
                    decision_id="d-auth", question="Authenticated proposal?",
                    options=["yes", "no"], evidence_refs=["source:auth"],
                    assumptions={"scope": "test"}, runtime_sessions=sessions,
                    runtime_session=token,
                )
        finally:
            sessions.verify = original
        self.assertEqual(decision["decision_owner"], "research-agent")
        self.assertEqual(observed, [True])
        event = self.ledger.list_events(aggregate_id="d-auth", limit=10)[0]
        self.assertEqual(event.actor_id, "research-agent")
        self.assertEqual(event.actor_version, "runtime-v1")

    def test_authenticated_forecast_derives_agent_and_runtime_version(self):
        sessions, token = self._runtime_research_session()
        result = self.journal.add_forecast_authenticated(
            forecast_id="f-auth", decision_id="d1", probability=0.65,
            forecast_key="authenticated-key", evidence_ref="analysis:auth",
            runtime_sessions=sessions, runtime_session=token,
        )
        self.assertEqual(result["forecaster_id"], "research-agent")
        self.assertEqual(result["runtime_version"], "runtime-v1")
        forecast = self.journal.get("d1")["forecasts"][-1]
        self.assertEqual(forecast["forecaster_id"], "research-agent")
        self.assertEqual(forecast["runtime_version"], "runtime-v1")
        events = self.ledger.list_events(aggregate_id="d1", limit=20)
        forecast_event = next(event for event in events
                              if event.event_type == "decision.forecast.locked"
                              and event.payload.get("forecast_id") == "f-auth")
        self.assertEqual(forecast_event.actor_id, "research-agent")

    def test_revoked_runtime_session_cannot_create_decision_or_forecast(self):
        sessions, token = self._runtime_research_session()
        sessions.revoke_session(token)
        with self.assertRaises(PermissionError):
            self.journal.create_authenticated(
                decision_id="d-revoked", question="Must not persist",
                options=["yes"], evidence_refs=[], assumptions={},
                runtime_sessions=sessions, runtime_session=token,
            )
        with self.assertRaises(PermissionError):
            self.journal.add_forecast_authenticated(
                forecast_id="f-revoked", decision_id="d1", probability=0.5,
                forecast_key="revoked", evidence_ref="analysis:revoked",
                runtime_sessions=sessions, runtime_session=token,
            )
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM decisions WHERE decision_id='d-revoked'"
            ).fetchone())
            self.assertIsNone(db.execute(
                "SELECT 1 FROM decision_forecasts WHERE forecast_id='f-revoked'"
            ).fetchone())

    def test_authenticated_decision_write_rolls_back_when_ledger_append_fails(self):
        sessions, token = self._runtime_research_session()
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaisesRegex(RuntimeError, "injected ledger failure"):
                self.journal.create_authenticated(
                    decision_id="d-auth-rollback", question="Rollback?",
                    options=["yes"], evidence_refs=[], assumptions={},
                    runtime_sessions=sessions, runtime_session=token,
                )
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM decisions WHERE decision_id='d-auth-rollback'"
            ).fetchone())

    def test_authenticated_forecast_write_rolls_back_when_ledger_append_fails(self):
        sessions, token = self._runtime_research_session()
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected forecast ledger failure")):
            with self.assertRaisesRegex(RuntimeError, "injected forecast ledger failure"):
                self.journal.add_forecast_authenticated(
                    forecast_id="f-auth-rollback", decision_id="d1", probability=0.4,
                    forecast_key="rollback-key", evidence_ref="analysis:rollback",
                    runtime_sessions=sessions, runtime_session=token,
                )
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM decision_forecasts WHERE forecast_id='f-auth-rollback'"
            ).fetchone())

    def test_authenticated_journal_rejects_split_runtime_authority_database(self):
        other_db = Path(self.temp.name) / "other-runtime.sqlite3"
        principal = AgentPrincipal(
            agent_id="research-agent", runtime_version="runtime-v1",
            departments=("CORE",), skills=("research",),
        )
        sessions = SessionAuthority(
            b"s" * 32, [principal], other_db, ttl_seconds=300
        )
        token = sessions.issue("research-agent")
        with self.assertRaisesRegex(ValueError, "share one database"):
            self.journal.create_authenticated(
                decision_id="d-split", question="Must not persist",
                options=["yes"], evidence_refs=[], assumptions={},
                runtime_sessions=sessions, runtime_session=token,
            )
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM decisions WHERE decision_id='d-split'"
            ).fetchone())

    def test_unbound_journal_rejects_caller_supplied_runtime_authority(self):
        sessions, token = self._runtime_research_session()
        unbound = DecisionJournal(self.db, self.ledger, owner_id="owner")
        with self.assertRaisesRegex(PermissionError, "not bound to a canonical"):
            unbound.create_authenticated(
                decision_id="d-unbound", question="Must fail closed",
                options=["yes"], evidence_refs=[], assumptions={},
                runtime_sessions=sessions, runtime_session=token,
            )
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM decisions WHERE decision_id='d-unbound'"
            ).fetchone())

    def test_bound_journal_rejects_same_database_but_different_runtime_authority(self):
        canonical, canonical_token = self._runtime_research_session()
        journal = DecisionJournal(
            self.db, self.ledger, owner_id="owner", runtime_sessions=canonical
        )
        attacker = SessionAuthority(
            b"r" * 32,
            [AgentPrincipal(agent_id="research-agent", runtime_version="runtime-v1",
                            departments=("CORE",), skills=("research",))],
            self.db, ttl_seconds=300,
        )
        attacker_token = attacker.issue("research-agent")
        with self.assertRaisesRegex(PermissionError, "canonical RuntimeHost"):
            journal.create_authenticated(
                decision_id="d-authority-substitution", question="Must be denied",
                options=["yes"], evidence_refs=[], assumptions={},
                runtime_sessions=attacker, runtime_session=attacker_token,
            )
        result = journal.create_authenticated(
            decision_id="d-canonical-authority", question="Canonical authority",
            options=["yes"], evidence_refs=[], assumptions={},
            runtime_sessions=canonical, runtime_session=canonical_token,
        )
        self.assertEqual(result["decision_owner"], "research-agent")
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM decisions WHERE decision_id='d-authority-substitution'"
            ).fetchone())

    def test_decision_read_projection_verifies_owner_inside_read_transaction(self):
        original=self.owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.owner_sessions.verify=verify_in_transaction
        try:
            result=self.journal.get_authenticated("d1",owner_sessions=self.owner_sessions,
                owner_session=self.owner_token)
        finally:
            self.owner_sessions.verify=original
        self.assertEqual(result["decision_id"],"d1")
        self.assertEqual(observed,[True])

    def test_revoked_owner_session_cannot_read_decision_projection(self):
        token=self.owner_sessions.issue()
        self.owner_sessions.revoke(token)
        with self.assertRaises(PermissionError):
            self.journal.get_authenticated("d1",owner_sessions=self.owner_sessions,owner_session=token)

class OpportunityRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.owner_sessions=OwnerSessionAuthority(b"opportunity-owner-session-secret-32bytes",
            self.db,owner_id="owner",ttl_seconds=300)
        self.owner_token=self.owner_sessions.issue()
        self.registry = OpportunityRegistry(self.db, self.ledger, owner_id="owner")
        self.graph = InstitutionalGraph(self.db, self.ledger)
        self.journal = DecisionJournal(self.db, self.ledger, owner_id="owner")
        self.registry.create(opportunity_id="o1", title="Open-source bounty",
                             source_url="https://example.org/bounty", description="Research-only lead",
                             estimated_cost_eur=0, hidden_costs=["time"], probability=0.25,
                             risk_level="medium", terms_reviewed=True,
                             legal_notes="Terms not yet reviewed", created_by="research-agent")

    def tearDown(self):
        self.temp.cleanup()

    def test_owner_approval_is_required_and_does_not_execute(self):
        self.registry.transition("o1", "UNDER_REVIEW", actor_id="research-agent")
        self.registry.transition("o1", "OWNER_REVIEW", actor_id="auditor")
        with self.assertRaises(PermissionError):
            self.registry.transition("o1", "APPROVED", owner_sessions=self.owner_sessions, owner_session="invalid-owner-session")
        approved = self.registry.transition("o1", "APPROVED", owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        self.assertEqual(approved["status"], "APPROVED")
        self.assertEqual(approved["source_url"], "https://example.org/bounty")


    def test_opportunity_writes_and_ledger_events_roll_back_together(self):
        before = len(self.ledger.list_events())
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaises(RuntimeError):
                self.registry.create(opportunity_id="o2", title="Atomic lead",
                    source_url="https://example.org/atomic", description="rollback",
                    estimated_cost_eur=0, hidden_costs=[], probability=.2,
                    risk_level="low", terms_reviewed=False, legal_notes="pending",
                    created_by="research-agent")
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM opportunities WHERE opportunity_id='o2'").fetchone())
        self.assertEqual(len(self.ledger.list_events()), before)
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaises(RuntimeError):
                self.registry.transition("o1", "UNDER_REVIEW", actor_id="research-agent")
        self.assertEqual(self.registry.get("o1")["status"], "DISCOVERED")
        self.assertEqual(len(self.ledger.list_events()), before)

    def test_terms_review_is_required_before_approval(self):
        self.registry.transition("o1", "UNDER_REVIEW", actor_id="research-agent")
        self.registry.transition("o1", "OWNER_REVIEW", actor_id="auditor")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE opportunities SET terms_reviewed=0 WHERE opportunity_id='o1'")
        with self.assertRaises(ValueError):
            self.registry.transition("o1", "APPROVED", owner_sessions=self.owner_sessions, owner_session=self.owner_token)

    def test_invalid_or_non_http_source_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.create(opportunity_id="bad", title="Bad", source_url="javascript:alert(1)",
                                 description="x", estimated_cost_eur=0, hidden_costs=[],
                                 probability=0.2, risk_level="high", terms_reviewed=False,
                                 legal_notes="not reviewed", created_by="agent")

    def test_invalid_status_transition_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.transition("o1", "VALIDATED", actor_id="owner")


    def test_graph_owner_facade_rechecks_session_inside_each_graph_transaction(self):
        owner_sessions=OwnerSessionAuthority(b"opportunity-owner-session-secret-32bytes",self.db,owner_id="FGT",ttl_seconds=300)
        access=InstitutionalGraphOwnerAccess(self.graph,owner_sessions)
        token=owner_sessions.issue()
        original=owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        owner_sessions.verify=verify_in_transaction
        try:
            access.add_node(owner_token=token,node_id="owner:tx",node_type="decision",
                label="Tx",compartment="FOUNDER_PERSONAL",source_ref="decision:tx")
            access.add_node(owner_token=token,node_id="owner:tx-target",node_type="venture",
                label="Target",compartment="WI_INSTITUTIONAL",source_ref="venture:tx")
            access.add_edge(owner_token=token,edge_id="owner:tx-edge",source_node="owner:tx",
                target_node="owner:tx-target",relation="evaluates",compartment="FOUNDER_PERSONAL",
                source_ref="evidence:tx")
            access.neighbors(owner_token=token,node_id="owner:tx",compartment="FOUNDER_PERSONAL")
        finally:
            owner_sessions.verify=original
        self.assertEqual(observed,[True,True,True])

    def test_revoked_graph_owner_session_cannot_write_or_read(self):
        owner_sessions=OwnerSessionAuthority(b"opportunity-owner-session-secret-32bytes",self.db,owner_id="FGT",ttl_seconds=300)
        access=InstitutionalGraphOwnerAccess(self.graph,owner_sessions)
        token=owner_sessions.issue()
        owner_sessions.revoke(token)
        with self.assertRaises(PermissionError):
            access.add_node(owner_token=token,node_id="owner:revoked",node_type="decision",
                label="Revoked",compartment="FOUNDER_PERSONAL",source_ref="decision:revoked")
        with self.assertRaises(PermissionError):
            access.neighbors(owner_token=token,node_id="owner:node",compartment="FOUNDER_PERSONAL")
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute("SELECT 1 FROM graph_nodes WHERE node_id='owner:revoked'").fetchone())

    def test_graph_owner_access_rejects_split_session_database(self):
        other=Path(self.temp.name)/"other-graph-owner.sqlite3"
        sessions=OwnerSessionAuthority(b"j"*32,other,owner_id="FGT")
        with self.assertRaisesRegex(ValueError,"share one database"):
            InstitutionalGraphOwnerAccess(self.graph,sessions)

    def test_decision_resolution_verifies_owner_inside_write_transaction(self):
        self.journal.create(decision_id="d-tx",question="Question?",decision_owner="owner",
            options=["yes","no"],evidence_refs=["source:1"],assumptions={})
        original=self.owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.owner_sessions.verify=verify_in_transaction
        try:
            self.journal.resolve(decision_id="d-tx",outcome=1.0,evidence_ref="outcome:1",
                owner_sessions=self.owner_sessions,owner_session=self.owner_token)
        finally:
            self.owner_sessions.verify=original
        self.assertEqual(observed,[True])

    def test_revoked_owner_session_cannot_resolve_decision(self):
        self.journal.create(decision_id="d-revoked",question="Question?",decision_owner="owner",
            options=["yes","no"],evidence_refs=["source:1"],assumptions={})
        token=self.owner_sessions.issue()
        self.owner_sessions.revoke(token)
        with self.assertRaises(PermissionError):
            self.journal.resolve(decision_id="d-revoked",outcome=1.0,evidence_ref="outcome:1",
                owner_sessions=self.owner_sessions,owner_session=token)
        self.assertIsNone(self.journal.get("d-revoked")["outcome"])

    def test_opportunity_approval_verifies_owner_inside_write_transaction(self):
            self.registry.assess_eligibility(owner_token=self.owner_token, opportunity_id="o1",
                matrix={"country_eligibility":"ELIGIBLE","entity_eligibility":"ELIGIBLE",
                    "terms_status":"REVIEWED_ACCEPTABLE","ip_license_status":"CLEAR",
                    "tax_status":"REVIEWED","deadline_status":"OPEN","activity_scope":"IN_SCOPE"},
                decision_ref="eligibility:verified")
        original=self.owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.owner_sessions.verify=verify_in_transaction
        try:
            result=self.registry.transition("o1","APPROVED",
                owner_sessions=self.owner_sessions,owner_session=self.owner_token)
        finally:
            self.owner_sessions.verify=original
        self.assertEqual(result["status"],"APPROVED")
        self.assertEqual(observed,[True])

    def test_revoked_owner_session_cannot_approve_opportunity(self):
        token=self.owner_sessions.issue()
        self.owner_sessions.revoke(token)
        with self.assertRaises(PermissionError):
            self.registry.transition("o1","APPROVED",
                owner_sessions=self.owner_sessions,owner_session=token)
        self.assertEqual(self.registry.get("o1")["status"],"DISCOVERED")

    def test_opportunity_approval_rejects_split_owner_database(self):
        other=Path(self.temp.name)/"other-opportunity-owner.sqlite3"
        sessions=OwnerSessionAuthority(b"other-opportunity-owner-session-secret",
            other,owner_id="owner",ttl_seconds=300)
        with self.assertRaisesRegex(ValueError,"same one database"):
            self.registry.transition("o1","APPROVED",
                owner_sessions=sessions,owner_session=sessions.issue())
        self.assertEqual(self.registry.get("o1")["status"],"DISCOVERED")

    def test_opportunity_read_projection_verifies_owner_inside_read_transaction(self):
        original=self.owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.owner_sessions.verify=verify_in_transaction
        try:
            result=self.registry.get_authenticated("o1",owner_sessions=self.owner_sessions,
                owner_session=self.owner_token)
        finally:
            self.owner_sessions.verify=original
        self.assertEqual(result["opportunity_id"],"o1")
        self.assertEqual(observed,[True])

    def test_revoked_owner_session_cannot_read_opportunity_details(self):
        token=self.owner_sessions.issue()
        self.owner_sessions.revoke(token)
        with self.assertRaises(PermissionError):
            self.registry.get_authenticated("o1",owner_sessions=self.owner_sessions,owner_session=token)

if __name__ == "__main__":
    unittest.main()
