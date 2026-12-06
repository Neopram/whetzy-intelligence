import hashlib
import tempfile
import sqlite3
import unittest
from pathlib import Path
from wi.context_registry import ContextAccessDenied, ContextRegistry
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority


class TestCipher:
    def encrypt(self, value):
        return bytes(x ^ 0x35 for x in value)
    def decrypt(self, value):
        return bytes(x ^ 0x35 for x in value)


class ContextRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.owner_sessions = OwnerSessionAuthority(
            b"context-registry-owner-session-secret-32bytes", self.db, owner_id="FGT", ttl_seconds=300)
        self.owner_token = self.owner_sessions.issue()
        self.registry = ContextRegistry(self.db, self.ledger, owner_id="FGT", encryption_provider=TestCipher())
        self.content = "Source-backed internal research"
        self.registry.publish_authenticated(owner_sessions=self.owner_sessions,
            owner_session=self.owner_token, context_ref="ctx:one",
            department="research", compartment="PUBLIC", data_class="INTERNAL",
            allowed_agents=["agent-a"], source_ref="sha256:source",
            source_hash=hashlib.sha256(b"source").hexdigest(),
            provenance={"origin":"approved-source","captured_at":"2026-11-24"},
            content=self.content)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sqlite_connection_contexts_are_closed_deterministically(self):
        import ast
        import inspect

        tree = ast.parse(inspect.getsource(ContextRegistry))
        unclosed_contexts = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.With, ast.AsyncWith)):
                for item in node.items:
                    expression = item.context_expr
                    if (isinstance(expression, ast.Call)
                            and isinstance(expression.func, ast.Attribute)
                            and isinstance(expression.func.value, ast.Name)
                            and expression.func.value.id == "sqlite3"
                            and expression.func.attr == "connect"):
                        unclosed_contexts.append(node.lineno)
        self.assertEqual(unclosed_contexts, [],
            "ContextRegistry must wrap sqlite3 connections in closing()")


    def test_allowed_agent_receives_content_and_provenance(self):
        rows = self.registry.retrieve(agent_id="agent-a", department="research",
            compartment="PUBLIC", max_data_class="INTERNAL", context_refs=["ctx:one"])
        self.assertEqual(rows[0]["content"], self.content)
        self.assertEqual(rows[0]["trust"], "UNTRUSTED_EVIDENCE")
        self.assertEqual(rows[0]["provenance"]["origin"], "approved-source")

    def test_retrieval_emits_effective_acl_policy_fingerprint(self):
        rows=self.registry.retrieve(agent_id="agent-a",department="research",
            compartment="PUBLIC",max_data_class="INTERNAL",context_refs=["ctx:one"])
        digest=rows[0]["acl_policy_hash"]
        self.assertRegex(digest,r"^[a-f0-9]{64}$")
        events=self.ledger.list_events(aggregate_id="ctx:one")
        retrieved=[event for event in events if event.event_type=="context.retrieved"]
        self.assertTrue(retrieved)
        self.assertEqual(retrieved[-1].payload["acl_policy_hash"],digest)

    def test_acl_fingerprint_binds_requested_class_and_freshness_scope(self):
        self.registry.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:public",
            department="research",compartment="PUBLIC",data_class="PUBLIC",
            allowed_agents=["agent-a"],source_ref="sha256:public-source",
            source_hash=hashlib.sha256(b"public-source").hexdigest(),
            provenance={"origin":"approved-public-source"},content="Public evidence")
        narrow=self.registry.retrieve(agent_id="agent-a",department="research",
            compartment="PUBLIC",max_data_class="PUBLIC",context_refs=["ctx:public"],
            freshness_max_age_days=30)[0]["acl_policy_hash"]
        wider=self.registry.retrieve(agent_id="agent-a",department="research",
            compartment="PUBLIC",max_data_class="INTERNAL",context_refs=["ctx:public"],
            freshness_max_age_days=60)[0]["acl_policy_hash"]
        self.assertNotEqual(narrow,wider)

    def test_denies_wrong_agent_department_compartment_and_data_class(self):
        for args in [
            {"agent_id":"agent-b","department":"research","compartment":"PUBLIC","max_data_class":"INTERNAL"},
            {"agent_id":"agent-a","department":"finance","compartment":"PUBLIC","max_data_class":"INTERNAL"},
            {"agent_id":"agent-a","department":"research","compartment":"SECRET","max_data_class":"INTERNAL"},
            {"agent_id":"agent-a","department":"research","compartment":"PUBLIC","max_data_class":"PUBLIC"},
        ]:
            with self.assertRaises(ContextAccessDenied):
                self.registry.retrieve(**args, context_refs=["ctx:one"])

    def test_canonical_owner_id_alone_cannot_authorize_context_administration(self):
        with self.assertRaises(ContextAccessDenied):
            self.registry.export_owner(owner_id="FGT", context_ref="ctx:one")
        with self.assertRaises(ContextAccessDenied):
            self.registry.retention_preview(owner_id="FGT")
        with self.assertRaises(ContextAccessDenied):
            self.registry.retention_sweep(owner_id="FGT")
        with self.assertRaises(ContextAccessDenied):
            self.registry.disable(owner_id="FGT", context_ref="ctx:one", reason_code="identity_only")
        with self.assertRaises(ContextAccessDenied):
            self.registry.set_compartment_policy(owner_id="FGT",department="research",
                compartment="SECRET",allowed_agents=["agent-a"],
                allowed_data_classes=["PUBLIC"])
        with self.assertRaises(ContextAccessDenied):
            self.registry.place_legal_hold(owner_id="FGT",context_ref="ctx:one",
                hold_ref="identity-only",reason_ref="must-not-apply")
        with sqlite3.connect(self.db) as db:
            enabled=db.execute("SELECT enabled FROM institutional_context WHERE context_ref='ctx:one'").fetchone()[0]
            holds=db.execute("SELECT COUNT(*) FROM context_legal_hold_events WHERE hold_ref='identity-only'").fetchone()[0]
            policies=db.execute("SELECT COUNT(*) FROM context_compartment_policies WHERE compartment='SECRET'").fetchone()[0]
        self.assertEqual(enabled,1)
        self.assertEqual(holds,0)
        self.assertEqual(policies,0)

    def test_owner_only_publish_and_disable(self):
        with self.assertRaises(ContextAccessDenied):
            self.registry.publish(owner_id="agent-a", context_ref="ctx:two",
                department="research", compartment="PUBLIC", data_class="PUBLIC",
                allowed_agents=["agent-a"], source_ref="source",
                source_hash=hashlib.sha256(b"source").hexdigest(),
                provenance={"origin":"x"}, content="content")
        with self.assertRaises(ContextAccessDenied):
            self.registry.disable(owner_id="agent-a", context_ref="ctx:one", reason_code="revoke")
        self.registry.disable_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:one", reason_code="revoke")
        with self.assertRaises(ContextAccessDenied):
            self.registry.retrieve(agent_id="agent-a", department="research",
                compartment="PUBLIC", max_data_class="INTERNAL", context_refs=["ctx:one"])

    def test_requires_source_hash_and_explicit_allowlist(self):
        with self.assertRaises(ValueError):
            self.registry.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:bad",
                department="research", compartment="PUBLIC", data_class="PUBLIC",
                allowed_agents=[], source_ref="source", source_hash="bad",
                provenance={"origin":"x"}, content="content")

    def test_owner_export_decrypts_verifies_and_audits(self):
        exported=self.registry.export_owner_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:one")
        self.assertEqual(exported["content"],self.content)
        self.assertEqual(exported["trust"],"UNTRUSTED_EVIDENCE")
        with self.assertRaises(ContextAccessDenied):
            self.registry.export_owner(owner_id="agent-a",context_ref="ctx:one")

    def test_legal_hold_excludes_expired_context_from_retention_until_release(self):
        from datetime import datetime,timedelta,timezone
        self.registry.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:held",
            department="research",compartment="PUBLIC",data_class="PUBLIC",
            allowed_agents=["agent-a"],source_ref="sha256:held",
            source_hash=hashlib.sha256(b"held").hexdigest(),
            provenance={"origin":"approved-source"},content="held content",retention_days=1)
        future=datetime.now(timezone.utc)+timedelta(days=2)
        self.registry.place_legal_hold_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:held",
            hold_ref="legal:case-1",reason_ref="case-evidence:1")
        preview=self.registry.retention_preview_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,now=future)
        self.assertEqual(preview["contexts_on_legal_hold"],1)
        self.assertEqual(self.registry.retention_sweep_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,now=future),0)
        self.registry.release_legal_hold_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:held",
            hold_ref="legal:case-1",release_ref="case-closed:1")
        self.assertEqual(self.registry.retention_sweep_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,now=future),1)

    def test_missing_encryption_provider_fails_closed(self):
        registry = ContextRegistry(self.db, self.ledger, owner_id="FGT")
        with self.assertRaises(RuntimeError):
            registry.publish_authenticated(owner_sessions=self.owner_sessions,
                owner_session=self.owner_token, context_ref="ctx:plain",
                department="research", compartment="PUBLIC", data_class="PUBLIC",
                allowed_agents=["agent-a"], source_ref="source",
                source_hash=hashlib.sha256(b"source").hexdigest(),
                provenance={"origin":"x"}, content="must not be plaintext")
        with self.assertRaises(RuntimeError):
            registry.retrieve(agent_id="agent-a", department="research",
                compartment="PUBLIC", max_data_class="PUBLIC", context_refs=["ctx:one"])


    def test_context_retention_disables_expired_records_with_audit_event(self):
        from datetime import datetime, timedelta, timezone
        published = self.registry.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, context_ref="ctx:short",
            department="research", compartment="PUBLIC", data_class="PUBLIC",
            allowed_agents=["agent-a"], source_ref="sha256:source",
            source_hash=hashlib.sha256(b"source").hexdigest(),
            provenance={"origin":"approved-source"}, content="short lived",
            retention_days=1)
        future = datetime.now(timezone.utc) + timedelta(days=2)
        self.assertEqual(self.registry.retention_sweep_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, now=future), 1)
        with self.assertRaises(ContextAccessDenied):
            self.registry.retrieve(agent_id="agent-a", department="research",
                compartment="PUBLIC", max_data_class="INTERNAL",
                context_refs=["ctx:short"])
        events = self.ledger.list_events(limit=100)
        self.assertTrue(any(event.event_type == "context.retention.expired"
                            and event.aggregate_id == "ctx:short" for event in events))

    def test_context_retention_requires_owner_and_timezone_aware_time(self):
        from datetime import datetime
        with self.assertRaises(ContextAccessDenied):
            self.registry.retention_sweep(owner_id="agent-a")
        with self.assertRaises(ValueError):
            self.registry.retention_sweep_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token, now=datetime(2026, 11, 25))

    def test_rejects_duplicate_context_refs(self):
        with self.assertRaises(ValueError):
            self.registry.retrieve(agent_id="agent-a", department="research",
                compartment="PUBLIC", max_data_class="INTERNAL",
                context_refs=["ctx:one","ctx:one"])


    def test_legacy_expiry_inventory_is_read_only_and_owner_migration_is_audited(self):
        from datetime import datetime, timedelta, timezone
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE institutional_context SET expires_at=NULL WHERE context_ref='ctx:one'")
        with self.assertRaises(ContextAccessDenied):
            self.registry.legacy_expiry_inventory(owner_id="agent-a")
        inventory=self.registry.legacy_expiry_inventory_authenticated(
            owner_sessions=self.owner_sessions,owner_session=self.owner_token)
        self.assertEqual(inventory["legacy_count"],1)
        self.assertEqual(inventory["records"][0]["context_ref"],"ctx:one")
        self.assertEqual(inventory["policy_effect"],"NONE; inventory does not assign expiry or disable records")
        migrated=self.registry.migrate_legacy_expiry_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,
            retention_days=30,context_refs=["ctx:one"])
        self.assertEqual(migrated["migrated_count"],1)
        self.assertEqual(self.registry.legacy_expiry_inventory_authenticated(
            owner_sessions=self.owner_sessions,owner_session=self.owner_token)["legacy_count"],0)
        events=self.ledger.list_events(limit=100)
        self.assertTrue(any(event.event_type=="context.retention.legacy_migrated"
            and event.aggregate_id=="ctx:one" for event in events))
        with self.assertRaises(ValueError):
            self.registry.migrate_legacy_expiry_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,
                retention_days=30,context_refs=["ctx:one"])

    def test_legacy_expiry_migration_rejects_naive_timestamp_and_duplicate_refs(self):
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE institutional_context SET expires_at=NULL,published_at='2026-11-25T10:00:00' WHERE context_ref='ctx:one'")
        with self.assertRaises(ValueError):
            self.registry.migrate_legacy_expiry_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,
                retention_days=30,context_refs=["ctx:one"])
        with self.assertRaises(ValueError):
            self.registry.migrate_legacy_expiry_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,
                retention_days=30,context_refs=["ctx:one","ctx:one"])


    def test_context_retrieval_can_rank_by_freshness_and_enforce_max_age(self):
        from datetime import datetime, timedelta, timezone
        self.registry.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:newer",
            department="research",compartment="PUBLIC",data_class="PUBLIC",
            allowed_agents=["agent-a"],source_ref="sha256:newer",
            source_hash=hashlib.sha256(b"newer").hexdigest(),
            provenance={"origin":"approved-source"},content="newer evidence")
        now=datetime.now(timezone.utc)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE institutional_context SET published_at=? WHERE context_ref='ctx:one'",
                ((now-timedelta(days=5)).isoformat().replace("+00:00","Z"),))
            db.execute("UPDATE institutional_context SET published_at=? WHERE context_ref='ctx:newer'",
                ((now-timedelta(days=1)).isoformat().replace("+00:00","Z"),))
        rows=self.registry.retrieve(agent_id="agent-a",department="research",
            compartment="PUBLIC",max_data_class="INTERNAL",
            context_refs=["ctx:one","ctx:newer"],ranking="published_desc",
            freshness_max_age_days=10)
        self.assertEqual([row["context_ref"] for row in rows],["ctx:newer","ctx:one"])
        self.assertLess(rows[0]["age_days"],rows[1]["age_days"])
        with self.assertRaises(ContextAccessDenied):
            self.registry.retrieve(agent_id="agent-a",department="research",
                compartment="PUBLIC",max_data_class="INTERNAL",
                context_refs=["ctx:one"],freshness_max_age_days=1)

    def test_context_retrieval_rejects_future_or_naive_publication_timestamps(self):
        from datetime import datetime, timedelta, timezone
        future=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat().replace("+00:00","Z")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE institutional_context SET published_at=? WHERE context_ref='ctx:one'",(future,))
        with self.assertRaises(ContextAccessDenied):
            self.registry.retrieve(agent_id="agent-a",department="research",
                compartment="PUBLIC",max_data_class="INTERNAL",context_refs=["ctx:one"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE institutional_context SET published_at='2026-11-25T10:00:00' WHERE context_ref='ctx:one'")
        with self.assertRaises(ContextAccessDenied):
            self.registry.retrieve(agent_id="agent-a",department="research",
                compartment="PUBLIC",max_data_class="INTERNAL",context_refs=["ctx:one"])


    def test_owner_compartment_policy_adds_agent_and_data_class_boundaries(self):
        self.registry.set_compartment_policy_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,department="research",
            compartment="PUBLIC",allowed_agents=["agent-a"],
            allowed_data_classes=["PUBLIC"],enabled=True)
        with self.assertRaises(ContextAccessDenied):
            self.registry.retrieve(agent_id="agent-a",department="research",
                compartment="PUBLIC",max_data_class="INTERNAL",context_refs=["ctx:one"])
        self.registry.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:policy",
            department="research",compartment="PUBLIC",data_class="PUBLIC",
            allowed_agents=["agent-a"],source_ref="sha256:policy",
            source_hash=hashlib.sha256(b"policy").hexdigest(),
            provenance={"origin":"approved-source"},content="policy constrained")
        rows=self.registry.retrieve(agent_id="agent-a",department="research",
            compartment="PUBLIC",max_data_class="PUBLIC",context_refs=["ctx:policy"])
        self.assertEqual(rows[0]["content"],"policy constrained")
        with self.assertRaises(ContextAccessDenied):
            self.registry.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:denied",
                department="research",compartment="PUBLIC",data_class="PUBLIC",
                allowed_agents=["agent-b"],source_ref="sha256:denied",
                source_hash=hashlib.sha256(b"denied").hexdigest(),
                provenance={"origin":"approved-source"},content="must be denied")

    def test_disabled_compartment_policy_denies_retrieval(self):
        self.registry.set_compartment_policy_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,department="research",
            compartment="PUBLIC",allowed_agents=["agent-a"],
            allowed_data_classes=["INTERNAL"],enabled=False)
        with self.assertRaises(ContextAccessDenied):
            self.registry.retrieve(agent_id="agent-a",department="research",
                compartment="PUBLIC",max_data_class="INTERNAL",context_refs=["ctx:one"])

    def test_compartment_policy_is_owner_only_and_requires_explicit_allowlists(self):
        with self.assertRaises(ContextAccessDenied):
            self.registry.set_compartment_policy(owner_id="agent-a",department="research",
                compartment="PUBLIC",allowed_agents=["agent-a"],
                allowed_data_classes=["PUBLIC"])
        with self.assertRaises(ValueError):
            self.registry.set_compartment_policy_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,department="research",
                compartment="PUBLIC",allowed_agents=[],
                allowed_data_classes=["PUBLIC"])


    def test_retention_preview_does_not_disable_expired_context(self):
        from datetime import datetime, timezone
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE institutional_context SET expires_at='2020-01-01T00:00:00Z' WHERE context_ref='ctx:one'")
        preview=self.registry.retention_preview_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,
            now=datetime(2026,11,25,tzinfo=timezone.utc),limit=1)
        self.assertEqual(preview["contexts_eligible"],1)
        self.assertEqual(preview["contexts_in_next_batch"],1)
        self.assertTrue(preview["read_only"])
        self.assertFalse(preview["disablement_performed"])
        with sqlite3.connect(self.db) as db:
            enabled=db.execute("SELECT enabled FROM institutional_context WHERE context_ref='ctx:one'").fetchone()[0]
        self.assertEqual(enabled,1)
        with self.assertRaises(ContextAccessDenied):
            self.registry.retention_preview(owner_id="not-owner")

    def test_authenticated_publish_and_disable_verify_owner_inside_write_transaction(self):
        auth=self.owner_sessions
        token=self.owner_token
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        self.registry.publish_authenticated(owner_sessions=auth,owner_session=token,
            context_ref="ctx:authenticated",department="research",compartment="PUBLIC",
            data_class="INTERNAL",allowed_agents=["agent-a"],source_ref="source:auth",
            source_hash=hashlib.sha256(b"authenticated-source").hexdigest(),
            provenance={"origin":"owner-approved"},content="Authenticated context")
        self.registry.disable_authenticated(owner_sessions=auth,owner_session=token,
            context_ref="ctx:authenticated",reason_code="owner-disable")
        self.assertEqual(observed,[True,True])
        self.registry.publish_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,context_ref="ctx:revoked",
            department="research",compartment="PUBLIC",data_class="INTERNAL",
            allowed_agents=["agent-a"],source_ref="source:revoked",
            source_hash=hashlib.sha256(b"revoked-source").hexdigest(),
            provenance={"origin":"owner-approved"},content="Must remain enabled")
        revoked=auth.issue()
        auth.revoke(revoked)
        with self.assertRaises(ContextAccessDenied):
            self.registry.disable_authenticated(owner_sessions=auth,owner_session=revoked,
                context_ref="ctx:revoked",reason_code="revoked-owner")
        with sqlite3.connect(self.db) as db:
            enabled=db.execute("SELECT enabled FROM institutional_context WHERE context_ref=?",
                ("ctx:revoked",)).fetchone()[0]
        self.assertEqual(enabled,1)



    def test_owner_retention_policy_legal_hold_and_export_verify_inside_transactions(self):
        from wi.owner_auth import OwnerAuthenticationError,OwnerSessionAuthority
        auth=self.owner_sessions
        token=self.owner_token
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        self.registry.set_compartment_policy_authenticated(owner_sessions=auth,
            owner_session=token,department="research",compartment="PUBLIC",
            allowed_agents=["agent-a"],allowed_data_classes=["PUBLIC","INTERNAL"])
        self.registry.place_legal_hold_authenticated(owner_sessions=auth,
            owner_session=token,context_ref="ctx:one",hold_ref="hold:one",
            reason_ref="legal:preservation")
        self.registry.release_legal_hold_authenticated(owner_sessions=auth,
            owner_session=token,context_ref="ctx:one",hold_ref="hold:one",
            release_ref="legal:release")
        self.registry.legacy_expiry_inventory_authenticated(owner_sessions=auth,
            owner_session=token)
        self.registry.retention_preview_authenticated(owner_sessions=auth,
            owner_session=token)
        exported=self.registry.export_owner_authenticated(owner_sessions=auth,
            owner_session=token,context_ref="ctx:one")
        self.assertEqual(exported["content"],self.content)
        self.assertEqual(observed,[True]*6)
        revoked=auth.issue()
        auth.revoke(revoked)
        with self.assertRaises(ContextAccessDenied):
            self.registry.set_compartment_policy_authenticated(owner_sessions=auth,
                owner_session=revoked,department="research",compartment="SECRET",
                allowed_agents=["agent-a"],allowed_data_classes=["PUBLIC"])
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM context_compartment_policies WHERE compartment='SECRET'").fetchone())



if __name__ == "__main__":
    unittest.main()
