import tempfile
import json
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, RuntimeDenied, SessionAuthority
from wi.whetzy_gateway import WhetzyAccessDenied, WhetzyGovernanceGateway

class WhetzyGovernanceGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"wi.sqlite3"
        self.owner=OwnerSessionAuthority(b"owner-whetzy-test-secret-at-least-32-bytes",self.db,owner_id="FGT")
        self.owner_token=self.owner.issue()
        self.runtime=SessionAuthority(b"runtime-whetzy-test-secret-at-least-32-bytes",[
            AgentPrincipal("agent-a","v1",("product-engineering",),("python",)),
            AgentPrincipal("agent-b","v1",("research",),("market-research",))],database=self.db)
        self.agent_token=self.runtime.issue("agent-a")
        self.ledger=EventLedger(self.db)
        self.gateway=WhetzyGovernanceGateway(self.db,owner_sessions=self.owner,
            runtime_sessions=self.runtime,ledger=self.ledger,owner_id="FGT")
        self.expiry=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()

    def tearDown(self):
        self.temp.cleanup()

    def _grant(self,**overrides):
        values=dict(owner_token=self.owner_token,grant_id="grant-1",agent_id="agent-a",
            resource="github.repository.source",target_repository="Neopram/whetzy",target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",environment="github_read_only",
            purpose="Whetzy source audit",data_class="internal",expires_at=self.expiry,
            max_calls=2,reason_ref="owner:approval-1")
        values.update(overrides)
        return self.gateway.create_read_grant(**values)

    def _authorize(self,**overrides):
        values=dict(runtime_token=self.agent_token,grant_id="grant-1",request_id="request-1",
            resource="github.repository.source",target_repository="Neopram/whetzy",target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",environment="github_read_only",
            purpose="Whetzy source audit",data_class="internal")
        values.update(overrides)
        return self.gateway.authorize_read(**values)

    def test_missing_grant_denies(self):
        with self.assertRaises(WhetzyAccessDenied): self._authorize()

    def test_non_fgt_owner_identity_cannot_administer_whetzy_grants(self):
        non_fgt_owner = OwnerSessionAuthority(
            b"owner-whetzy-test-secret-at-least-32-bytes", self.db, owner_id="other-owner"
        )
        restricted_gateway = WhetzyGovernanceGateway(
            self.db, owner_sessions=non_fgt_owner, runtime_sessions=self.runtime,
            ledger=self.ledger, owner_id="FGT"
        )
        with self.assertRaises(WhetzyAccessDenied):
            restricted_gateway.create_read_grant(
                owner_token=non_fgt_owner.issue(), grant_id="other-owner-grant",
                agent_id="agent-a", resource="github.repository.source",
                target_repository="Neopram/whetzy",
                target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",
                environment="github_read_only", purpose="Whetzy source audit",
                data_class="internal",
                expires_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
                max_calls=1, reason_ref="other-owner:approval"
            )

    def test_owner_session_required_to_create_grant(self):
        with self.assertRaises(Exception):
            self.gateway.create_read_grant(owner_token="FGT",grant_id="g",agent_id="agent-a",
                resource="github.repository.source",target_repository="Neopram/whetzy",target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",environment="github_read_only",purpose="audit",
                data_class="internal",expires_at=self.expiry,max_calls=1,reason_ref="evidence:1")

    def test_authenticated_runtime_and_exact_grant_allow_read(self):
        self._grant()
        result=self._authorize()
        self.assertTrue(result["authorized"])
        self.assertEqual("agent-a",result["principal_id"])
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_other_agent_cannot_use_grant(self):
        self._grant()
        with self.assertRaises(WhetzyAccessDenied):
            self._authorize(runtime_token=self.runtime.issue("agent-b"))

    def test_scope_purpose_and_environment_must_match(self):
        self._grant()
        for values in ({"resource":"github.repository.metadata"},
                       {"purpose":"different purpose"},{"environment":"production"}):
            with self.assertRaises(WhetzyAccessDenied): self._authorize(**values)

    def test_repository_and_ref_are_bound_exactly(self):
        with self.assertRaises(WhetzyAccessDenied):
            self._grant(target_repository="another/repository")
        self._grant()
        with self.assertRaises(WhetzyAccessDenied):
            self._authorize(target_ref="a" * 40)

    def test_legacy_database_grants_are_invalidated_by_migration(self):
        legacy_db = Path(self.temp.name) / "legacy.sqlite3"
        legacy_owner = OwnerSessionAuthority(
            b"legacy-owner-test-secret-at-least-32-bytes", legacy_db, owner_id="FGT"
        )
        legacy_runtime = SessionAuthority(
            b"legacy-runtime-test-secret-at-least-32-bytes",
            [AgentPrincipal("agent-a", "v1", ("product-engineering",), ("python",))],
            database=legacy_db,
        )
        legacy_token = legacy_runtime.issue("agent-a")
        legacy_ledger = EventLedger(legacy_db)
        expiry = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        with sqlite3.connect(legacy_db) as db:
            db.execute("""CREATE TABLE whetzy_access_grants(
                grant_id TEXT PRIMARY KEY, business_unit_id TEXT NOT NULL,
                agent_id TEXT NOT NULL, target_repository TEXT NOT NULL, target_ref TEXT NOT NULL,
                resource TEXT NOT NULL, operation TEXT NOT NULL, environment TEXT NOT NULL,
                purpose TEXT NOT NULL, data_class TEXT NOT NULL,
                max_calls INTEGER NOT NULL, calls_used INTEGER NOT NULL DEFAULT 0,
                expires_at TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
                created_by TEXT NOT NULL, created_at TEXT NOT NULL,
                revoked_at TEXT, revocation_ref TEXT)""")
            db.execute("""INSERT INTO whetzy_access_grants
                (grant_id,business_unit_id,agent_id,target_repository,target_ref,resource,operation,
                 environment,purpose,data_class,max_calls,calls_used,expires_at,enabled,
                 created_by,created_at,revoked_at,revocation_ref)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,0,?,1,?,?,NULL,NULL)""",
                ("legacy-grant","whetzy","agent-a","Neopram/whetzy",
                 "ea3e11b59f472bb0e8842dd56ab1f740af5a4855","github.repository.source",
                 "read","github_read_only","Whetzy source audit","internal",2,
                 expiry,"FGT",datetime.now(timezone.utc).isoformat()))
        gateway = WhetzyGovernanceGateway(
            legacy_db, owner_sessions=legacy_owner, runtime_sessions=legacy_runtime,
            ledger=legacy_ledger, owner_id="FGT"
        )
        with sqlite3.connect(legacy_db) as db:
            row = db.execute(
                "SELECT approval_ref,policy_version FROM whetzy_access_grants WHERE grant_id=?",
                ("legacy-grant",)
            ).fetchone()
        self.assertEqual(("legacy-unbound","legacy-unbound"), row)
        with self.assertRaises(WhetzyAccessDenied):
            gateway.authorize_read(
                runtime_token=legacy_token, grant_id="legacy-grant", request_id="legacy-request",
                resource="github.repository.source", target_repository="Neopram/whetzy",
                target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",
                environment="github_read_only", purpose="Whetzy source audit", data_class="internal"
            )

    def test_policy_version_drift_invalidates_existing_grants(self):
        self._grant()
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE whetzy_access_grants SET policy_version=? WHERE grant_id=?", ("whetzy-read-v0", "grant-1"))
        with self.assertRaises(WhetzyAccessDenied):
            self._authorize()

    def test_mutable_branch_refs_are_denied(self):
        with self.assertRaises(WhetzyAccessDenied):
            self._grant(target_ref="master")

    def test_restricted_data_classes_are_denied(self):
        for data_class in ("personal","financial","secret","restricted","unknown"):
            with self.assertRaises(WhetzyAccessDenied):
                self._grant(data_class=data_class,grant_id="g-"+data_class)

    def test_mutating_or_unlisted_resources_are_denied(self):
        for resource in ("github.repository.delete","github.repository.settings","github.pull_request.metadata","github.issue.metadata","paddle.transactions"):
            with self.assertRaises(WhetzyAccessDenied):
                self._grant(resource=resource,grant_id="g-"+resource.replace(".","-"))

    def test_request_id_replay_is_rejected(self):
        self._grant()
        self._authorize()
        with self.assertRaises(WhetzyAccessDenied): self._authorize()

    def test_quota_and_revocation_are_enforced(self):
        self._grant(max_calls=1)
        self._authorize()
        with self.assertRaises(WhetzyAccessDenied): self._authorize(request_id="request-2")
        self.gateway.revoke_read_grant(owner_token=self.owner_token,grant_id="grant-1",reason_ref="owner:revoke-1")
        with self.assertRaises(WhetzyAccessDenied): self._authorize(request_id="request-3")

    def test_revocation_remains_fail_closed_and_reconciles_audit_outbox(self):
        self._grant()
        original=self.ledger.append_in_transaction
        def fail_audit(*args,**kwargs):
            raise OSError("ledger unavailable")
        with patch.object(self.ledger,"append_in_transaction",side_effect=fail_audit):
            with self.assertRaises(OSError):
                self.gateway.revoke_read_grant(
                    owner_token=self.owner_token,grant_id="grant-1",
                    reason_ref="owner:emergency-revoke")
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT enabled,revoked_at,revocation_ref FROM whetzy_access_grants WHERE grant_id=?",
                ("grant-1",)).fetchone()
            pending=db.execute("SELECT COUNT(*) FROM whetzy_access_audit_outbox WHERE status='PENDING'").fetchone()[0]
        self.assertEqual(row[0],0)
        self.assertIsNotNone(row[1])
        self.assertEqual(row[2],"owner:emergency-revoke")
        self.assertEqual(pending,1)
        with self.assertRaises(WhetzyAccessDenied):
            self._authorize()
        self.assertEqual({"reconciled":1,"pending":0},
            self.gateway.reconcile_audit_outbox(owner_token=self.owner_token))
        self.assertTrue(self.ledger.verify_chain()[0])


    def test_expired_grant_is_rejected(self):
        expired=(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat()
        with self.assertRaises(ValueError): self._grant(expires_at=expired,grant_id="expired")

    def test_invalid_runtime_session_is_rejected(self):
        self._grant()
        with self.assertRaises(RuntimeDenied): self._authorize(runtime_token="invalid-token")


    def test_rejects_split_ledger_database(self):
        with self.assertRaisesRegex(ValueError, "share one database"):
            WhetzyGovernanceGateway(Path(self.temp.name) / "other.db", owner_sessions=self.owner,
                runtime_sessions=self.runtime, ledger=self.ledger, owner_id="FGT")

    def test_grant_creation_rolls_back_if_audit_append_fails(self):
        with patch.object(self.ledger, "append_in_transaction", side_effect=OSError("ledger unavailable")):
            with self.assertRaises(OSError):
                self._grant()
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0, db.execute("SELECT COUNT(*) FROM whetzy_access_grants WHERE grant_id='grant-1'").fetchone()[0])

    def test_authorization_request_and_quota_roll_back_if_audit_append_fails(self):
        self._grant()
        with patch.object(self.ledger, "append_in_transaction", side_effect=OSError("ledger unavailable")):
            with self.assertRaises(OSError):
                self._authorize()
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0, db.execute("SELECT COUNT(*) FROM whetzy_access_requests WHERE request_id='request-1'").fetchone()[0])
            self.assertEqual(0, db.execute("SELECT calls_used FROM whetzy_access_grants WHERE grant_id='grant-1'").fetchone()[0])



    def test_rejects_split_runtime_authority_database(self):
        other_db=Path(self.temp.name)/"other-runtime.sqlite3"
        other_runtime=SessionAuthority(b"other-whetzy-runtime-secret-at-least-32",
            [AgentPrincipal("agent-a","v1",("product-engineering",),("python",))],database=other_db)
        with self.assertRaisesRegex(ValueError,"SessionAuthority must share one database"):
            WhetzyGovernanceGateway(self.db,owner_sessions=self.owner,
                runtime_sessions=other_runtime,ledger=self.ledger,owner_id="FGT")

    def test_owner_approval_is_an_exact_digest_bound_ledger_event(self):
        receipt = self._grant()
        self.assertEqual("grant-1", receipt["grant_id"])
        self.assertGreater(receipt["owner_approval_event_id"], 0)
        self.assertEqual(64, len(receipt["approval_digest"]))
        result = self._authorize()
        self.assertEqual(receipt["owner_approval_event_id"], result["owner_approval_event_id"])
        self.assertEqual(receipt["approval_digest"], result["approval_digest"])
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_tampered_owner_approval_digest_blocks_before_quota_use(self):
        self._grant()
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE whetzy_access_grants SET approval_digest=? WHERE grant_id=?",
                ("0" * 64, "grant-1"))
        with self.assertRaises(WhetzyAccessDenied):
            self._authorize()
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0, db.execute(
                "SELECT calls_used FROM whetzy_access_grants WHERE grant_id='grant-1'"
            ).fetchone()[0])
            self.assertEqual(0, db.execute(
                "SELECT COUNT(*) FROM whetzy_access_requests WHERE request_id='request-1'"
            ).fetchone()[0])

    def test_missing_owner_approval_event_blocks_before_quota_use(self):
        self._grant()
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE whetzy_access_grants SET owner_approval_event_id=0 WHERE grant_id=?",
                ("grant-1",))
        with self.assertRaises(WhetzyAccessDenied):
            self._authorize()
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0, db.execute(
                "SELECT calls_used FROM whetzy_access_grants WHERE grant_id='grant-1'"
            ).fetchone()[0])

    def test_owner_approval_event_payload_tampering_is_denied(self):
        receipt = self._grant()
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE ledger_events SET payload_json=? WHERE event_id=?",
                (json.dumps({"approval_digest": receipt["approval_digest"]}), receipt["owner_approval_event_id"]))
        with self.assertRaises(WhetzyAccessDenied):
            self._authorize()

    def test_owner_approval_event_reference_cannot_be_swapped_between_grants(self):
        first = self._grant()
        second = self._grant(grant_id="grant-2")
        self.assertNotEqual(first["owner_approval_event_id"], second["owner_approval_event_id"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE whetzy_access_grants SET owner_approval_event_id=? WHERE grant_id=?",
                (second["owner_approval_event_id"], "grant-1"))
        with self.assertRaises(WhetzyAccessDenied):
            self._authorize()
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0, db.execute(
                "SELECT calls_used FROM whetzy_access_grants WHERE grant_id='grant-1'"
            ).fetchone()[0])

    def test_owner_approval_event_hash_tampering_is_denied(self):
        receipt = self._grant()
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE ledger_events SET event_hash=? WHERE event_id=?",
                ("f" * 64, receipt["owner_approval_event_id"]))
        with self.assertRaises(WhetzyAccessDenied):
            self._authorize()

    def test_fgt_owner_can_authorize_only_a_grant_created_for_fgt(self):
        grant_id="owner-grant"
        purpose="owner_source_read:test:path_sha256:" + ("a" * 64)
        self.gateway.create_read_grant(
            owner_token=self.owner_token,
            grant_id=grant_id,
            agent_id="FGT",
            resource="github.repository.source",
            target_repository="Neopram/whetzy",
            target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",
            environment="github_read_only",
            purpose=purpose,
            data_class="internal",
            expires_at=(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat(),
            max_calls=1,
            reason_ref="owner:direct-observation",
        )
        result=self.gateway.authorize_owner_read(
            owner_token=self.owner_token,grant_id=grant_id,request_id="owner-read-1",
            resource="github.repository.source",target_repository="Neopram/whetzy",
            target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",
            environment="github_read_only",purpose=purpose,data_class="internal",
        )
        self.assertTrue(result["authorized"])
        self.assertEqual("FGT",result["principal_id"])
        self.assertEqual("owner_invoked",result["authorization_mode"])
        self.assertEqual("owner-session",result["actor_version"])
        self.assertGreater(result["authorization_event_id"],0)
        self.assertTrue(self.ledger.verify_chain()[0])
        with self.assertRaises(WhetzyAccessDenied):
            self.gateway.authorize_owner_read(
                owner_token=self.owner_token,grant_id=grant_id,request_id="owner-read-2",
                resource="github.repository.source",target_repository="Neopram/whetzy",
                target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",
                environment="github_read_only",purpose=purpose,data_class="internal",
            )

    def test_fgt_owner_direct_path_cannot_use_an_agent_grant(self):
        self._grant()
        with self.assertRaises(WhetzyAccessDenied):
            self.gateway.authorize_owner_read(
                owner_token=self.owner_token,grant_id="grant-1",request_id="owner-read-agent-grant",
                resource="github.repository.source",target_repository="Neopram/whetzy",
                target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",
                environment="github_read_only",purpose="Whetzy source audit",data_class="internal",
            )
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0,db.execute(
                "SELECT calls_used FROM whetzy_access_grants WHERE grant_id='grant-1'"
            ).fetchone()[0])

    def test_non_fgt_owner_cannot_use_direct_source_read(self):
        other=OwnerSessionAuthority(
            b"owner-whetzy-test-secret-at-least-32-bytes",self.db,owner_id="other-owner"
        )
        with self.assertRaises(WhetzyAccessDenied):
            self.gateway.authorize_owner_read(
                owner_token=other.issue(),grant_id="missing",request_id="other-owner-read",
                resource="github.repository.source",target_repository="Neopram/whetzy",
                target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",
                environment="github_read_only",purpose="Whetzy source audit",data_class="internal",
            )


if __name__=="__main__":
    unittest.main()
