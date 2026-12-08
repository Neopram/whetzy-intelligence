import hashlib
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from wi.artifact_vault import EncryptedArtifactVault
from wi.ledger import EventLedger, canonical_json
from wi.missions import MissionStore
from wi.owner_auth import OwnerSessionAuthority
from wi.reflections import ReflectionDenied, ReflectionJournal
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.scheduler import TaskScheduler


class TestCipher:
    def encrypt(self, value):
        return bytes(x ^ 0x35 for x in value)

    def decrypt(self, value):
        return bytes(x ^ 0x35 for x in value)


class ReflectionJournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.database=Path(self.tmp.name)/"wi.db"
        self.ledger=EventLedger(self.database)
        self.owner_sessions=OwnerSessionAuthority(b"o"*32,self.database,owner_id="FGT")
        principals=[
            AgentPrincipal("agent-a","runtime-a",("research",),("analysis",)),
            AgentPrincipal("reviewer","runtime-review",("research",),("review",)),
        ]
        self.sessions=SessionAuthority(b"r"*32,principals,database=self.database)
        self.agent_token=self.sessions.issue("agent-a")
        self.reviewer_token=self.sessions.issue("reviewer")
        self.owner_token=self.owner_sessions.issue()
        self.missions=MissionStore(self.database,self.ledger,owner_id="FGT")
        self.scheduler=TaskScheduler(self.database,self.ledger,self.missions,owner_id="FGT")
        self.scheduler.runtime_sessions=self.sessions
        self.vault=EncryptedArtifactVault(self.database,Path(self.tmp.name)/"vault",
            self.ledger,owner_id="FGT",encryption_provider=TestCipher(),
            owner_sessions=self.owner_sessions,runtime_sessions=self.sessions)
        self.journal=ReflectionJournal(self.database,missions=self.missions,
            artifact_vault=self.vault,runtime_sessions=self.sessions,
            owner_sessions=self.owner_sessions,ledger=self.ledger,
            agent_data_class_ceilings={"agent-a":"PUBLIC"})
        self.run_id="run-1"
        self._seed_run()

    def tearDown(self):
        self.tmp.cleanup()

    def _seed_run(self):
        self.missions.create(mission_id="mission-1",title="Research",department="research",
            acceptance=["Evidence collected"],created_by="FGT",owner_approval_required=False)
        self.missions.transition("mission-1","PLANNED",actor_id="FGT")
        self.missions.transition("mission-1","QUEUED",actor_id="FGT")
        self.scheduler.enqueue(task_id="task-1",mission_id="mission-1",title="Research task",
            department="research",assigned_agent_id="agent-a",required_skill="analysis",
            payload={"objective":"Collect evidence","compartment":"PUBLIC",
                "risk_level":"R0","data_class":"PUBLIC"},
            actor_id="FGT",actor_version="owner")
        task=self.scheduler.claim_next(agent_id="agent-a",runtime_version="runtime-a",
            session_token=self.agent_token)
        artifact={"result":"Source-backed result","citations":["source:1"]}
        artifact_ref,artifact_hash=self.vault.put_runtime(artifact,actor_id="agent-a",
            department="research",agent_id="agent-a",data_class="PUBLIC")
        self.scheduler.submit_for_review(task_id="task-1",agent_id="agent-a",
            runtime_version="runtime-a",lease_token=task["lease_token"],
            artifact_ref=artifact_ref,artifact_hash=artifact_hash,
            evidence_refs=["artifact:"+artifact_hash],session_token=self.agent_token)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_runs(
                run_id TEXT PRIMARY KEY,task_id TEXT NOT NULL,agent_id TEXT NOT NULL,provider TEXT NOT NULL,
                model_id TEXT NOT NULL,status TEXT NOT NULL,artifact_ref TEXT NOT NULL,artifact_hash TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            db.execute("INSERT INTO runtime_runs VALUES(?,?,?,?,?,?,?,?,?)",
                (self.run_id,"task-1","agent-a","local","test-model","AWAITING_REVIEW",
                 artifact_ref,artifact_hash,"2026-11-25T00:00:00Z"))
        event=self.ledger.append(actor_id="agent-a",actor_version="runtime-a",domain="research",
            event_type="runtime.result.persisted",aggregate_id="task-1",correlation_id="mission-1",
            payload={"run_id":self.run_id,"artifact_hash":artifact_hash,"provider":"local","model_id":"test-model"})
        self.artifact_hash=artifact_hash
        self.source_event_id=event.event_id

    def _create(self, reflection_id="reflection-1"):
        return self.journal.create(agent_token=self.agent_token,reflection_id=reflection_id,
            mission_id="mission-1",run_id=self.run_id,intended_outcome="Collect three verified sources",
            self_reported_outcome="One source collected; further review required",
            failure_modes=["Search coverage incomplete"],assumptions=["Source is current"],
            dissent_refs=["docket:dissent-1"],reusable_lessons=["Validate source freshness"],
            confidence=.65,evidence_refs=["artifact:"+self.artifact_hash,
                f"event:{self.source_event_id}"])

    def test_reflection_is_grounded_in_exact_run_and_keeps_mission_unchanged(self):
        result=self._create()
        self.assertEqual(result["state"],"PENDING_REVIEW")
        self.assertFalse(result["mission_or_task_mutated"])
        detail=self.journal.get(owner_token=self.owner_token,reflection_id="reflection-1")
        self.assertEqual(detail["content"]["canonical_observed_state"]["mission_status"],"QUEUED")
        self.assertTrue(detail["content"]["self_assessment_is_not_acceptance"])

    def test_revocation_after_reflection_preflight_blocks_artifact_read(self):
        original=self.sessions.verify
        revoked=False
        def revoke_after_preflight(token,*,_connection=None):
            nonlocal revoked
            result=original(token,_connection=_connection)
            if _connection is None and not revoked:
                revoked=True
                self.sessions.revoke_session(token)
            return result
        with patch.object(self.sessions,"verify",side_effect=revoke_after_preflight):
            with self.assertRaises(ReflectionDenied):
                self._create("reflection-revoked-before-artifact-read")
        with sqlite3.connect(self.database) as db:
            count=db.execute("SELECT COUNT(*) FROM agent_reflections WHERE reflection_id=?",
                ("reflection-revoked-before-artifact-read",)).fetchone()[0]
        self.assertEqual(count,0)

    def test_agent_revocation_after_evidence_read_blocks_reflection_commit(self):
        original=self.sessions.verify
        connection_checks=0
        def revoke_after_artifact_read(token,*,_connection=None):
            nonlocal connection_checks
            result=original(token,_connection=_connection)
            if _connection is not None:
                connection_checks+=1
                if connection_checks==2:
                    self.sessions.revoke_session(token)
            return result
        with patch.object(self.sessions,"verify",side_effect=revoke_after_artifact_read):
            with self.assertRaises(ReflectionDenied):
                self._create("reflection-revoked-before-commit")
        with sqlite3.connect(self.database) as db:
            count=db.execute("SELECT COUNT(*) FROM agent_reflections WHERE reflection_id=?",
                ("reflection-revoked-before-commit",)).fetchone()[0]
        self.assertEqual(count,0)

    def test_reviewer_revocation_between_preflight_and_review_write_is_fenced(self):
        self._create("reflection-review-revocation")
        original=self.sessions.verify
        def revoke_after_preflight(token,*,_connection=None):
            result=original(token,_connection=_connection)
            if _connection is None:
                self.sessions.revoke_session(token)
            return result
        with patch.object(self.sessions,"verify",side_effect=revoke_after_preflight):
            with self.assertRaises(ReflectionDenied):
                self.journal.review(reviewer_token=self.reviewer_token,
                    reflection_id="reflection-review-revocation",decision="ACCEPT",
                    evidence_ref="review:revoked")
        with sqlite3.connect(self.database) as db:
            count=db.execute("""SELECT COUNT(*) FROM agent_reflection_events
                WHERE reflection_id=? AND state='REVIEWED'""",
                ("reflection-review-revocation",)).fetchone()[0]
        self.assertEqual(count,0)

    def test_run_mission_and_agent_must_match(self):
        with self.assertRaises(ReflectionDenied):
            self.journal.create(agent_token=self.agent_token,reflection_id="bad",
                mission_id="other-mission",run_id=self.run_id,intended_outcome="x",
                self_reported_outcome="y",failure_modes=[],assumptions=[],dissent_refs=[],
                reusable_lessons=[],confidence=.5,
                evidence_refs=["artifact:"+self.artifact_hash,f"event:{self.source_event_id}"])

    def test_self_review_is_denied_and_independent_review_does_not_complete_mission(self):
        self._create()
        with self.assertRaises(ReflectionDenied):
            self.journal.review(reviewer_token=self.agent_token,reflection_id="reflection-1",
                decision="ACCEPT",evidence_ref="review:self")
        result=self.journal.review(reviewer_token=self.reviewer_token,reflection_id="reflection-1",
            decision="ACCEPT",evidence_ref="review:independent")
        self.assertEqual(result["state"],"REVIEWED")
        self.assertEqual(self.missions.get("mission-1").status,"QUEUED")

    def test_reflection_requires_exact_run_artifact_and_persisted_event(self):
        with self.assertRaises(ReflectionDenied):
            self.journal.create(agent_token=self.agent_token,reflection_id="missing-evidence",
                mission_id="mission-1",run_id=self.run_id,intended_outcome="x",
                self_reported_outcome="y",failure_modes=[],assumptions=[],dissent_refs=[],
                reusable_lessons=[],confidence=.5,evidence_refs=["artifact:wrong","event:999"])


if __name__ == "__main__":
    unittest.main()
