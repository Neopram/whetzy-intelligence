"""Tests for the gated, zero-budget WI Venture Foundry."""
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path

from wi.ledger import EventLedger
from wi.venture import VentureFoundry


class FakeOwnerSessions:
    def __init__(self, database):
        self.database = str(Path(database).resolve())

    def verify(self, token, *, _connection=None):
        if _connection is None or not _connection.in_transaction:
            raise AssertionError("Owner session must be verified inside the venture transaction")
        if token != "owner-token":
            raise PermissionError("invalid Owner session")
        return SimpleNamespace(owner_id="owner", nonce="n" * 32)


class FakeRuntimeSessions:
    def __init__(self, database):
        self.database = str(Path(database).resolve())

    def verify(self, token, *, _connection=None):
        if _connection is None or not _connection.in_transaction:
            raise AssertionError("Agent session must be verified inside the venture write transaction")
        agents = {"research-token": "research-agent", "engineer-token": "engineer",
                  "auditor-token": "auditor"}
        if token not in agents:
            raise PermissionError("invalid agent session")
        return ({"nonce": "n" * 32}, SimpleNamespace(agent_id=agents[token], enabled=True))


class FakeGovernance:
    def require_owner_ratified_resolution(self, *, owner_token, docket_id, required_evidence_refs=None, _connection=None):
        if _connection is None or not _connection.in_transaction:
            raise AssertionError("Venture governance proof must be checked inside the consuming transaction")
        expected = {
            "docket-owner": {"venture:v1", "venture-stage:OWNER_DECISION", "venture-decision-evidence:audit:passed"},
            "docket-pilot": {"venture:v1", "venture-stage:APPROVED_PILOT", "venture-decision-evidence:approval:1"},
        }
        refs = set(required_evidence_refs or [])
        if owner_token != "owner-token" or docket_id not in expected or refs != expected[docket_id]:
            raise PermissionError("invalid or incorrectly bound governance ratification")
        digest = ("a" if docket_id == "docket-owner" else "b") * 64
        return {"docket_id": docket_id, "decision_digest": digest,
                "owner_decision": "RATIFY", "resolution_status": "RATIFIED",
                "bound_evidence_refs": sorted(refs)}


class VentureFoundryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.owner_sessions = FakeOwnerSessions(self.db)
        self.runtime_sessions = FakeRuntimeSessions(self.db)
        self.governance = FakeGovernance()
        self.governance.database = str(self.db.resolve())
        self.foundry = VentureFoundry(self.db, self.ledger, owner_id="owner",
            owner_sessions=self.owner_sessions, runtime_sessions=self.runtime_sessions, governance=self.governance)
        self.foundry.propose(venture_id="v1", title="Learning analytics tool",
                             problem_statement="A validated problem hypothesis",
                             evidence_refs=["research:1"], cost_ceiling_eur=0,
                             created_by="research-agent", agent_token="research-token")

    def tearDown(self):
        self.temp.cleanup()

    def test_zero_budget_stage_gates_and_owner_approval(self):
        self.foundry.transition("v1", "EVIDENCE_DOSSIER", actor_id="research-agent", agent_token="research-token")
        self.foundry.attach_validation(venture_id="v1", validation_plan="Falsifiable synthetic-user test",
                                       actor_id="research-agent", agent_token="research-token", evidence_refs=["research:2"])
        self.foundry.transition("v1", "VALIDATION_DESIGNED", actor_id="research-agent", agent_token="research-token")
        self.foundry.transition("v1", "SANDBOX_PROTOTYPE", actor_id="engineer", agent_token="engineer-token")
        self.foundry.attach_prototype(venture_id="v1", prototype_ref="artifact:prototype-1",
                                      actor_id="engineer", agent_token="engineer-token", cost_eur=0)
        self.foundry.transition("v1", "INDEPENDENT_REVIEW", actor_id="auditor", agent_token="auditor-token")
        with self.assertRaises(ValueError):
            self.foundry.transition("v1", "OWNER_DECISION", actor_id="auditor",
                                    evidence_ref="audit:passed")
        self.foundry.transition("v1", "OWNER_DECISION", actor_id="auditor",
            evidence_ref="audit:passed",governance_docket_id="docket-owner",
            governance_decision_digest="a"*64, owner_token="owner-token")
        with self.assertRaises(PermissionError):
            self.foundry.transition("v1", "APPROVED_PILOT", actor_id="director",
                evidence_ref="approval:1",governance_docket_id="docket-pilot",
                governance_decision_digest="b"*64, owner_token="invalid")
        approved = self.foundry.transition("v1", "APPROVED_PILOT", actor_id="owner",
            evidence_ref="approval:1",governance_docket_id="docket-pilot",
            governance_decision_digest="b"*64, owner_token="owner-token")
        self.assertEqual(len(approved["governance_decisions"]),2)
        self.assertEqual(approved["governance_decisions"][-1]["governance_docket_id"],"docket-pilot")
        self.assertEqual(approved["governance_decisions"][-1]["decided_by"],"owner")
        self.assertEqual(approved["stage"], "APPROVED_PILOT")
        self.assertEqual(approved["cost_ceiling_eur"], 0)
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE venture_governance_decisions SET evidence_ref='tampered' WHERE venture_id='v1'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM venture_governance_decisions WHERE venture_id='v1'")

    def test_venture_dossier_writes_and_ledger_events_roll_back_together(self):
        before = len(self.ledger.list_events())
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaises(RuntimeError):
                self.foundry.propose(venture_id="v2", title="Atomic proposal",
                    problem_statement="rollback", evidence_refs=["research:2"],
                    cost_ceiling_eur=0, created_by="research-agent", agent_token="research-token")
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM ventures WHERE venture_id='v2'").fetchone())
        self.foundry.transition("v1", "EVIDENCE_DOSSIER", actor_id="research-agent", agent_token="research-token")
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaises(RuntimeError):
                self.foundry.attach_validation(venture_id="v1",
                    validation_plan="atomic validation", actor_id="research-agent",
                    agent_token="research-token", evidence_refs=["research:atomic"])
        self.assertIsNone(self.foundry.get("v1")["validation_plan"])
        self.foundry.attach_validation(venture_id="v1", validation_plan="test",
            actor_id="research-agent", agent_token="research-token", evidence_refs=["research:3"])
        self.foundry.transition("v1", "VALIDATION_DESIGNED", actor_id="research-agent", agent_token="research-token")
        self.foundry.transition("v1", "SANDBOX_PROTOTYPE", actor_id="engineer", agent_token="engineer-token")
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("injected ledger failure")):
            with self.assertRaises(RuntimeError):
                self.foundry.attach_prototype(venture_id="v1",
                    prototype_ref="artifact:atomic", actor_id="engineer", agent_token="engineer-token", cost_eur=0)
        self.assertIsNone(self.foundry.get("v1")["prototype_ref"])
        self.assertEqual(len(self.ledger.list_events()), before + 4)

    def test_paid_prototype_is_rejected(self):
        self.foundry.transition("v1", "EVIDENCE_DOSSIER", actor_id="research-agent", agent_token="research-token")
        self.foundry.attach_validation(venture_id="v1", validation_plan="test",
                                       actor_id="research-agent", agent_token="research-token", evidence_refs=["evidence:1"])
        self.foundry.transition("v1", "VALIDATION_DESIGNED", actor_id="research-agent", agent_token="research-token")
        self.foundry.transition("v1", "SANDBOX_PROTOTYPE", actor_id="engineer", agent_token="engineer-token")
        with self.assertRaises(ValueError):
            self.foundry.attach_prototype(venture_id="v1", prototype_ref="artifact:1",
                                          actor_id="engineer", agent_token="engineer-token", cost_eur=1)


    def test_agent_token_must_match_proposal_actor(self):
        with self.assertRaises(PermissionError):
            self.foundry.propose(
                venture_id="forged", title="Forged actor",
                problem_statement="identity mismatch", evidence_refs=["research:forged"],
                cost_ceiling_eur=0, created_by="engineer", agent_token="research-token",
            )
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM ventures WHERE venture_id='forged'").fetchone())

    def test_stage_transition_rejects_actor_session_mismatch(self):
        with self.assertRaises(PermissionError):
            self.foundry.transition(
                "v1", "EVIDENCE_DOSSIER", actor_id="engineer",
                agent_token="research-token",
            )
        self.assertEqual(self.foundry.get("v1")["stage"], "DISCOVERED")

    def test_initial_proposal_rejects_nonzero_budget(self):
        with self.assertRaises(ValueError):
            self.foundry.propose(venture_id="v2", title="Paid idea",
                                 problem_statement="x", evidence_refs=["evidence:1"],
                                 cost_ceiling_eur=5, created_by="research-agent", agent_token="research-token")


if __name__ == "__main__":
    unittest.main()
