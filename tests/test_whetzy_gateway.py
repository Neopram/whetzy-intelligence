import tempfile
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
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
        self.gateway.create_read_grant(**values)

    def _authorize(self,**overrides):
        values=dict(runtime_token=self.agent_token,grant_id="grant-1",request_id="request-1",
            resource="github.repository.source",target_repository="Neopram/whetzy",target_ref="ea3e11b59f472bb0e8842dd56ab1f740af5a4855",environment="github_read_only",
            purpose="Whetzy source audit",data_class="internal")
        values.update(overrides)
        return self.gateway.authorize_read(**values)

    def test_missing_grant_denies(self):
        with self.assertRaises(WhetzyAccessDenied): self._authorize()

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

    def test_expired_grant_is_rejected(self):
        expired=(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat()
        with self.assertRaises(ValueError): self._grant(expires_at=expired,grant_id="expired")

    def test_invalid_runtime_session_is_rejected(self):
        self._grant()
        with self.assertRaises(RuntimeDenied): self._authorize(runtime_token="invalid-token")

if __name__=="__main__":
    unittest.main()
