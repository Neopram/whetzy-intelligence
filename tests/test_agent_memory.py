import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.agent_memory import AgentMemoryDenied, AgentMemoryIndex
from wi.context_registry import ContextAccessDenied, ContextRegistry
from wi.artifact_vault import EncryptedArtifactVault
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority


class TestCipher:
    def encrypt(self, value):
        return bytes(x ^ 0x35 for x in value)

    def decrypt(self, value):
        return bytes(x ^ 0x35 for x in value)


class AgentMemoryIndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name) / "wi.db"
        self.ledger = EventLedger(self.database)
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.database, owner_id="FGT")
        principals = [
            AgentPrincipal("agent-a", "runtime-a", ("research",), ("analysis",)),
            AgentPrincipal("agent-b", "runtime-b", ("research",), ("analysis",)),
        ]
        self.runtime_sessions = SessionAuthority(b"r" * 32, principals, database=self.database)
        self.owner_token = self.owner_sessions.issue()
        self.agent_a_token = self.runtime_sessions.issue("agent-a")
        self.agent_b_token = self.runtime_sessions.issue("agent-b")
        self.contexts = ContextRegistry(self.database, self.ledger, owner_id="FGT",
            encryption_provider=TestCipher())
        self.artifact_vault = EncryptedArtifactVault(self.database,
            Path(self.tmp.name) / "protected-artifacts", self.ledger,
            owner_id="FGT", encryption_provider=TestCipher(),owner_sessions=self.owner_sessions)
        self.source_hash = hashlib.sha256(b"canonical-source").hexdigest()
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:memory-a",
            department="research", compartment="PUBLIC", data_class="INTERNAL",
            allowed_agents=["agent-a"], source_ref="event:42", source_hash=self.source_hash,
            provenance={"source_kind":"canonical_event","event_ref":"event:42"},
            content="A source-backed research lesson")
        self.memory = AgentMemoryIndex(self.database, context_registry=self.contexts,
            owner_sessions=self.owner_sessions, runtime_sessions=self.runtime_sessions,
            ledger=self.ledger, agent_data_class_ceilings={"agent-a":"INTERNAL"},
            artifact_vault=self.artifact_vault)

    def tearDown(self):
        self.tmp.cleanup()

    def _index(self, memory_id="memory-a", context_ref="ctx:memory-a", author="agent-a"):
        return self.memory.index_context(owner_token=self.owner_token, memory_id=memory_id,
            memory_type="SEMANTIC", author_agent_id=author, department="research",
            compartment="PUBLIC", context_ref=context_ref, confidence=.8,
            claim_kind="FACT")

    def test_constructor_rejects_incompatible_legacy_index_atomically(self):
        database = Path(self.tmp.name) / "legacy-agent-memory.db"
        ledger = EventLedger(database)
        owner = OwnerSessionAuthority(b"l" * 32, database, owner_id="FGT")
        sessions = SessionAuthority(b"s" * 32, [], database=database)
        contexts = ContextRegistry(database, ledger, owner_id="FGT", encryption_provider=TestCipher())
        vault = EncryptedArtifactVault(database, Path(self.tmp.name) / "legacy-vault",
            ledger, owner_id="FGT", encryption_provider=TestCipher())
        with sqlite3.connect(database) as db:
            db.execute("CREATE TABLE agent_memory_index(memory_id TEXT PRIMARY KEY)")
        with self.assertRaisesRegex(RuntimeError, "missing required columns"):
            AgentMemoryIndex(database, context_registry=contexts, owner_sessions=owner,
                runtime_sessions=sessions, ledger=ledger, artifact_vault=vault)
        with sqlite3.connect(database) as db:
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertNotIn("agent_memory_events", tables)

    def test_memory_is_pending_until_owner_review_then_retrievable_as_untrusted_evidence(self):
        self._index()
        self.assertEqual(self.memory.summary(owner_token=self.owner_token)["pending_review"], 1)
        self.assertEqual(self.memory.retrieve(agent_token=self.agent_a_token,
            department="research", compartment="PUBLIC"), [])
        self.memory.review(owner_token=self.owner_token, memory_id="memory-a",
            decision="APPROVE", reason_ref="owner-review:1")
        rows=self.memory.retrieve(agent_token=self.agent_a_token,
            department="research", compartment="PUBLIC")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["content"], "A source-backed research lesson")
        self.assertEqual(rows[0]["trust"], "UNTRUSTED_EVIDENCE")
        self.assertFalse(rows[0]["instruction_authority"])

    def test_agent_session_and_context_allowlist_prevent_cross_agent_reads(self):
        self._index()
        self.memory.review(owner_token=self.owner_token, memory_id="memory-a",
            decision="APPROVE", reason_ref="owner-review:2")
        self.assertEqual(self.memory.retrieve(agent_token=self.agent_b_token,
            department="research", compartment="PUBLIC"), [])
        with self.assertRaises(AgentMemoryDenied):
            self.memory.retrieve(agent_token=self.agent_a_token,
                department="finance", compartment="PUBLIC")

    def test_index_rejects_context_scope_mismatch(self):
        with self.assertRaises(AgentMemoryDenied):
            self.memory.index_context(owner_token=self.owner_token, memory_id="scope-mismatch",
                memory_type="SEMANTIC", author_agent_id="agent-a", department="finance",
                compartment="PUBLIC", context_ref="ctx:memory-a", claim_kind="FACT")

    def test_owner_session_is_required_for_index_and_review(self):
        with self.assertRaises(AgentMemoryDenied):
            self.memory.index_context(owner_token="forged", memory_id="bad",
                memory_type="EPISODIC", author_agent_id="agent-a",
                department="research", compartment="PUBLIC", context_ref="ctx:memory-a")
        self._index()
        with self.assertRaises(AgentMemoryDenied):
            self.memory.review(owner_token="forged", memory_id="memory-a",
                decision="APPROVE", reason_ref="fake")

    def test_data_class_ceiling_defaults_to_public(self):
        self._index()
        self.memory.review(owner_token=self.owner_token, memory_id="memory-a",
            decision="APPROVE", reason_ref="owner-review:3")
        public_only = AgentMemoryIndex(self.database, context_registry=self.contexts,
            owner_sessions=self.owner_sessions, runtime_sessions=self.runtime_sessions,
            ledger=self.ledger)
        with self.assertRaises(ContextAccessDenied):
            public_only.retrieve(agent_token=self.agent_a_token,
                department="research", compartment="PUBLIC")

    def test_memory_index_and_lifecycle_are_append_only(self):
        self._index()
        with self.assertRaises(sqlite3.IntegrityError):
            with sqlite3.connect(self.database) as db:
                db.execute("DELETE FROM agent_memory_index WHERE memory_id='memory-a'")
        with self.assertRaises(sqlite3.IntegrityError):
            with sqlite3.connect(self.database) as db:
                db.execute("UPDATE agent_memory_events SET state='APPROVED' WHERE memory_id='memory-a'")

    def test_owner_export_and_revocation_preserve_content_and_disable_retrieval(self):
        self._index()
        self.memory.review(owner_token=self.owner_token,memory_id="memory-a",
            decision="APPROVE",reason_ref="owner-review:export")
        exported=self.memory.export(owner_token=self.owner_token,memory_id="memory-a")
        self.assertEqual(exported["content_record"]["content"],"A source-backed research lesson")
        revoked=self.memory.revoke(owner_token=self.owner_token,memory_id="memory-a",
            reason_code="owner_revoke")
        self.assertTrue(revoked["retrieval_disabled"])
        self.assertFalse(revoked["content_deleted"])
        self.assertEqual(self.memory.retrieve(agent_token=self.agent_a_token,
            department="research",compartment="PUBLIC"),[])
        self.assertEqual(self.memory.export(owner_token=self.owner_token,
            memory_id="memory-a")["content_record"]["content"],"A source-backed research lesson")

    def test_rejected_memory_never_enters_agent_retrieval(self):
        self._index()
        self.memory.review(owner_token=self.owner_token, memory_id="memory-a",
            decision="REJECT", reason_ref="owner-review:reject")
        self.assertEqual(self.memory.retrieve(agent_token=self.agent_a_token,
            department="research", compartment="PUBLIC"), [])

    def test_semantic_claim_kinds_and_contradictions_remain_separate(self):
        self._index()
        self.memory.review(owner_token=self.owner_token, memory_id="memory-a",
            decision="APPROVE", reason_ref="owner-review:fact")
        other_hash = hashlib.sha256(b"hypothesis-source").hexdigest()
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:hypothesis",
            department="research", compartment="PUBLIC", data_class="INTERNAL",
            allowed_agents=["agent-a"], source_ref="source:hypothesis", source_hash=other_hash,
            provenance={"source_kind":"approved_source"}, content="A competing hypothesis")
        self.memory.index_context(owner_token=self.owner_token, memory_id="memory-hypothesis",
            memory_type="SEMANTIC", author_agent_id="agent-a", department="research",
            compartment="PUBLIC", context_ref="ctx:hypothesis", confidence=.6,
            claim_kind="HYPOTHESIS", contradiction_group="research-claim-1")
        self.memory.review(owner_token=self.owner_token, memory_id="memory-hypothesis",
            decision="APPROVE", reason_ref="owner-review:hypothesis")
        rows = self.memory.retrieve(agent_token=self.agent_a_token,
            department="research", compartment="PUBLIC")
        claims = {row["memory_id"]: row for row in rows}
        self.assertEqual(claims["memory-a"]["claim_kind"], "FACT")
        self.assertEqual(claims["memory-hypothesis"]["claim_kind"], "HYPOTHESIS")
        self.assertEqual(claims["memory-hypothesis"]["contradiction_group"], "research-claim-1")
        self.assertEqual(len(claims), 2)

    def test_semantic_memory_requires_explicit_claim_kind(self):
        other_hash = hashlib.sha256(b"claim-source").hexdigest()
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:no-claim-kind",
            department="research", compartment="PUBLIC", data_class="INTERNAL",
            allowed_agents=["agent-a"], source_ref="source:claim", source_hash=other_hash,
            provenance={"source_kind":"approved_source"}, content="Unclassified claim")
        with self.assertRaises(ValueError):
            self.memory.index_context(owner_token=self.owner_token, memory_id="unclassified",
                memory_type="SEMANTIC", author_agent_id="agent-a", department="research",
                compartment="PUBLIC", context_ref="ctx:no-claim-kind")

    def test_runtime_result_memory_requires_mission_run_and_encrypted_artifact(self):
        class VerifiedVault:
            def __init__(self):self.calls=[]
            def get_owner(self,artifact_ref,*,owner_id,owner_token=None,owner_sessions=None,_connection=None):
                self.calls.append((artifact_ref,owner_id))
                return {"agent_id":"agent-a","task_id":"task-a","content":"persisted output"}
        self.memory.artifact_vault=VerifiedVault()
        digest="a"*64
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE IF NOT EXISTS missions(mission_id TEXT PRIMARY KEY,department TEXT)")
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_runs(
                run_id TEXT PRIMARY KEY,task_id TEXT,agent_id TEXT,provider TEXT,model_id TEXT,
                status TEXT,artifact_ref TEXT,artifact_hash TEXT,created_at TEXT)""")
            db.execute("INSERT INTO missions VALUES('mission-a','research')")
            db.execute("""CREATE TABLE IF NOT EXISTS task_queue(
                task_id TEXT PRIMARY KEY,mission_id TEXT,department TEXT,
                assigned_agent_id TEXT,status TEXT)""")
            db.execute("INSERT INTO task_queue VALUES('task-a','mission-a','research','agent-a','AWAITING_REVIEW')")
            db.execute("INSERT INTO runtime_runs VALUES('run-a','task-a','agent-a','local','test-model','AWAITING_REVIEW','artifact:run-a',?,'2026-11-25T00:00:00Z')",(digest,))
        event=self.ledger.append(actor_id="agent-a",actor_version="runtime-a",domain="research",
            event_type="runtime.result.persisted",aggregate_id="task-a",correlation_id="mission-a",
            payload={"agent_id":"agent-a","run_id":"run-a","artifact_hash":digest})
        context_ref="ctx:runtime-result-a"
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref=context_ref,department="research",
            compartment="PUBLIC",data_class="INTERNAL",allowed_agents=["agent-a"],
            source_ref=f"event:{event.event_id}",source_hash=event.event_hash,
            provenance={"event_id":event.event_id,"run_id":"run-a"},
            content='{"status":"AWAITING_REVIEW"}',retention_days=30)
        result=self.memory.index_context(owner_token=self.owner_token,memory_id="runtime-result-a",
            memory_type="EPISODIC",author_agent_id="agent-a",department="research",
            compartment="PUBLIC",context_ref=context_ref)
        self.assertEqual(result["state"],"PENDING_REVIEW")
        self.assertEqual(self.memory.artifact_vault.calls,[("artifact:run-a","FGT")])
    def test_runtime_result_rejects_missing_run_record(self):
        self.memory.artifact_vault=type("Vault",(),{"get_owner":lambda *a,**k:{"agent_id":"agent-a","task_id":"task-a"}})()
        digest="b"*64
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE IF NOT EXISTS missions(mission_id TEXT PRIMARY KEY,department TEXT)")
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_runs(
                run_id TEXT PRIMARY KEY,task_id TEXT,agent_id TEXT,provider TEXT,model_id TEXT,
                status TEXT,artifact_ref TEXT,artifact_hash TEXT,created_at TEXT)""")
            db.execute("INSERT INTO missions VALUES('mission-b','research')")
        event=self.ledger.append(actor_id="agent-a",actor_version="runtime-a",domain="research",
            event_type="runtime.result.persisted",aggregate_id="task-a",correlation_id="mission-b",
            payload={"agent_id":"agent-a","run_id":"missing-run","artifact_hash":digest})
        context_ref="ctx:runtime-result-missing"
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref=context_ref,department="research",
            compartment="PUBLIC",data_class="INTERNAL",allowed_agents=["agent-a"],
            source_ref=f"event:{event.event_id}",source_hash=event.event_hash,
            provenance={"event_id":event.event_id},content='{"status":"AWAITING_REVIEW"}',retention_days=30)
        with self.assertRaises(AgentMemoryDenied):
            self.memory.index_context(owner_token=self.owner_token,memory_id="runtime-result-missing",
                memory_type="EPISODIC",author_agent_id="agent-a",department="research",
                compartment="PUBLIC",context_ref=context_ref)
    def test_episodic_memory_requires_existing_agent_attributed_hash_verified_event(self):
        event = self.ledger.append(actor_id="agent-a", actor_version="runtime-a",
            domain="research", event_type="mission.run.completed",
            aggregate_id="mission-1", correlation_id="mission-1",
            payload={"agent_id":"agent-a","outcome":"completed"})
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:episode",
            department="research", compartment="PUBLIC", data_class="INTERNAL",
            allowed_agents=["agent-a"], source_ref=f"event:{event.event_id}",
            source_hash=event.event_hash,
            provenance={"source_kind":"canonical_event","event_id":event.event_id},
            content="Agent A completed a source-backed mission run")
        indexed = self.memory.index_context(owner_token=self.owner_token,
            memory_id="episode-1", memory_type="EPISODIC", author_agent_id="agent-a",
            department="research", compartment="PUBLIC", context_ref="ctx:episode")
        self.assertEqual(indexed["state"], "PENDING_REVIEW")
        with self.assertRaises(AgentMemoryDenied):
            self.memory.index_context(owner_token=self.owner_token,
                memory_id="episode-missing", memory_type="EPISODIC", author_agent_id="agent-a",
                department="research", compartment="PUBLIC", context_ref="ctx:memory-a")

    def test_runtime_result_episode_verifies_mission_run_and_encrypted_artifact(self):
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE missions(mission_id TEXT PRIMARY KEY,department TEXT NOT NULL)")
            db.execute("INSERT INTO missions VALUES('mission-run','research')")
            db.execute("""CREATE TABLE task_queue(task_id TEXT PRIMARY KEY,mission_id TEXT NOT NULL,
                department TEXT NOT NULL,assigned_agent_id TEXT NOT NULL,status TEXT NOT NULL)""")
            db.execute("INSERT INTO task_queue VALUES('task-run','mission-run','research','agent-a','AWAITING_REVIEW')")
            db.execute("""CREATE TABLE runtime_runs(run_id TEXT PRIMARY KEY,task_id TEXT NOT NULL,
                agent_id TEXT NOT NULL,status TEXT NOT NULL,artifact_ref TEXT NOT NULL,artifact_hash TEXT NOT NULL)""")
        artifact={"agent_id":"agent-a","task_id":"task-run","result":"persisted"}
        artifact_ref,artifact_hash=self.artifact_vault.put_runtime(artifact,
            actor_id="agent-a",department="research",agent_id="agent-a",data_class="PUBLIC")
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO runtime_runs VALUES(?,?,?,?,?,?)",
                ("run-verified","task-run","agent-a","AWAITING_REVIEW",artifact_ref,artifact_hash))
        event=self.ledger.append(actor_id="agent-a",actor_version="runtime-a",domain="research",
            event_type="runtime.result.persisted",aggregate_id="task-run",correlation_id="mission-run",
            payload={"run_id":"run-verified","artifact_hash":artifact_hash})
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:verified-run",
            department="research",compartment="PUBLIC",data_class="INTERNAL",
            allowed_agents=["agent-a"],source_ref=f"event:{event.event_id}",
            source_hash=event.event_hash,provenance={"source_kind":"runtime_result",
                "event_id":event.event_id},content="Verified persisted runtime result")
        indexed=self.memory.index_context(owner_token=self.owner_token,memory_id="episode-runtime",
            memory_type="EPISODIC",author_agent_id="agent-a",department="research",
            compartment="PUBLIC",context_ref="ctx:verified-run")
        self.assertEqual(indexed["state"],"PENDING_REVIEW")

    def test_episodic_memory_rejects_event_from_another_agent(self):
        event = self.ledger.append(actor_id="agent-b", actor_version="runtime-b",
            domain="research", event_type="mission.run.completed",
            aggregate_id="mission-2", correlation_id="mission-2",
            payload={"agent_id":"agent-b","outcome":"completed"})
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:foreign-episode",
            department="research", compartment="PUBLIC", data_class="INTERNAL",
            allowed_agents=["agent-a"], source_ref=f"event:{event.event_id}",
            source_hash=event.event_hash,
            provenance={"source_kind":"canonical_event","event_id":event.event_id},
            content="Foreign agent event")
        with self.assertRaises(AgentMemoryDenied):
            self.memory.index_context(owner_token=self.owner_token,
                memory_id="episode-foreign", memory_type="EPISODIC", author_agent_id="agent-a",
                department="research", compartment="PUBLIC", context_ref="ctx:foreign-episode")

    def test_supersession_requires_approved_linked_replacement_and_preserves_history(self):
        self._index()
        self.memory.review(owner_token=self.owner_token, memory_id="memory-a",
            decision="APPROVE", reason_ref="owner-review:old")
        new_hash = hashlib.sha256(b"new-source").hexdigest()
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:memory-b",
            department="research", compartment="PUBLIC", data_class="INTERNAL",
            allowed_agents=["agent-a"], source_ref="event:43", source_hash=new_hash,
            provenance={"source_kind":"canonical_event","event_ref":"event:43"},
            content="A corrected research lesson")
        self.memory.index_context(owner_token=self.owner_token, memory_id="memory-b",
            memory_type="SEMANTIC", author_agent_id="agent-a", department="research",
            compartment="PUBLIC", context_ref="ctx:memory-b", confidence=.9, claim_kind="FACT",
            supersedes_memory_id="memory-a")
        self.memory.review(owner_token=self.owner_token, memory_id="memory-b",
            decision="APPROVE", reason_ref="owner-review:new")
        old = self.memory.supersede(owner_token=self.owner_token, memory_id="memory-a",
            replacement_memory_id="memory-b", reason_ref="correction:43")
        self.assertEqual(old["state"], "SUPERSEDED")
        rows = self.memory.retrieve(agent_token=self.agent_a_token,
            department="research", compartment="PUBLIC")
        self.assertEqual([row["memory_id"] for row in rows], ["memory-b"])


    def test_owner_session_is_verified_inside_agent_memory_write_transactions(self):
        self._index(memory_id="memory-auth-review")
        original=self.owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.owner_sessions.verify=verify_in_transaction
        self.memory.review(owner_token=self.owner_token,memory_id="memory-auth-review",
            decision="APPROVE",reason_ref="owner-review:transaction-bound")
        self.memory.revoke(owner_token=self.owner_token,memory_id="memory-auth-review",
            reason_code="owner-revocation")
        self.assertEqual(observed,[True,True,True])
        self.contexts.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:memory-auth-revoked",
            department="research", compartment="PUBLIC", data_class="INTERNAL",
            allowed_agents=["agent-a"], source_ref="event:43", source_hash=self.source_hash,
            provenance={"source_kind":"canonical_event","event_ref":"event:43"},
            content="A second source-backed research lesson")
        self._index(memory_id="memory-auth-revoked",context_ref="ctx:memory-auth-revoked")
        revoked=self.owner_sessions.issue()
        self.owner_sessions.revoke(revoked)
        with self.assertRaises(AgentMemoryDenied):
            self.memory.review(owner_token=revoked,memory_id="memory-auth-revoked",
                decision="APPROVE",reason_ref="owner-review:revoked")
        with sqlite3.connect(self.database) as db:
            state=db.execute("SELECT state FROM agent_memory_events WHERE memory_id=? ORDER BY event_id DESC LIMIT 1",
                ("memory-auth-revoked",)).fetchone()[0]
        self.assertEqual(state,"PENDING_REVIEW")



    def test_owner_memory_reads_and_export_verify_inside_read_transactions(self):
        self._index(memory_id="memory-read-auth")
        original=self.owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.owner_sessions.verify=verify_in_transaction
        self.memory.get("memory-read-auth",owner_token=self.owner_token)
        self.memory.list_review_queue(owner_token=self.owner_token)
        self.memory.list_records(owner_token=self.owner_token)
        self.memory.summary(owner_token=self.owner_token)
        exported=self.memory.export(owner_token=self.owner_token,memory_id="memory-read-auth")
        self.assertEqual(exported["content_record"]["content"],"A source-backed research lesson")
        self.assertEqual(observed,[True]*6)
        revoked=self.owner_sessions.issue()
        self.owner_sessions.revoke(revoked)
        with self.assertRaises(AgentMemoryDenied):
            self.memory.list_records(owner_token=revoked)



if __name__ == "__main__":
    unittest.main()
