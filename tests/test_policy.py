import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from wi.policy import Action,PolicyEngine
from wi.owner_auth import OwnerSessionAuthority
from wi.ledger import EventLedger

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.database=Path(self.tmp.name)/"p.db"
        self.ledger=EventLedger(self.database)
        self.sessions=OwnerSessionAuthority(b"policy-test-owner-secret-32bytes",self.database,owner_id="owner",ttl_seconds=300)
        self.owner_token=self.sessions.issue()
        self.engine=PolicyEngine(self.database,owner_id="owner",owner_sessions=self.sessions,ledger=self.ledger)
        self.engine.grant_authenticated(grant_id="g1",agent_id="road-runner",mission_id="m1",compartment="WHETZY",
            resource="repo:branch",operation="read",risk="R0",max_calls=2,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
    def tearDown(self):self.tmp.cleanup()
    def _revoke_after_preflight(self, token):
        original=self.sessions.verify
        revoked=False
        def verify(value,*,_connection=None):
            nonlocal revoked
            identity=original(value,_connection=_connection)
            if value==token and _connection is None and not revoked:
                revoked=True
                self.sessions.revoke(value)
            return identity
        return verify
    def action(self,**kw):
        args=dict(agent_id="road-runner",mission_id="m1",compartment="WHETZY",resource="repo:branch",
            operation="read",risk="R0",payload={"path":"README.md"})
        args.update(kw);return Action(**args)
    def test_default_deny(self):
        self.assertFalse(self.engine.authorize(self.action(resource="repo:other")).allowed)
        with sqlite3.connect(self.engine.database) as db:
            row=db.execute("SELECT decision,reason FROM policy_audit ORDER BY audit_id DESC LIMIT 1").fetchone()
        self.assertEqual(row,("DENY","no_matching_active_capability"))
    def test_concurrent_authorization_never_exceeds_grant_quota(self):
        from concurrent.futures import ThreadPoolExecutor
        self.engine.grant_authenticated(grant_id="g-concurrent",agent_id="concurrent-agent",mission_id="m-concurrent",
            compartment="PUBLIC",resource="local:bounded",operation="execute",risk="R0",max_calls=1,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        action=Action("concurrent-agent","m-concurrent","PUBLIC","local:bounded","execute","R0",{"n":1})
        with ThreadPoolExecutor(max_workers=12) as pool:
            decisions=list(pool.map(lambda _:self.engine.authorize(action),range(12)))
        self.assertEqual(sum(decision.allowed for decision in decisions),1)
        with sqlite3.connect(self.engine.database) as db:
            used=db.execute("SELECT calls_used FROM capability_grants WHERE grant_id='g-concurrent'").fetchone()[0]
            audit=db.execute("SELECT COUNT(*) FROM policy_audit WHERE agent_id='concurrent-agent' AND mission_id='m-concurrent'").fetchone()[0]
        self.assertEqual(used,1);self.assertEqual(audit,12)
    def test_exact_scope_and_quota(self):
        self.assertTrue(self.engine.authorize(self.action()).allowed)
        self.assertTrue(self.engine.authorize(self.action()).allowed)
        self.assertFalse(self.engine.authorize(self.action()).allowed)
    def test_expired_grant(self):
        result=self.engine.authorize(self.action(),now="2100-01-01T00:00:00+00:00")
        self.assertFalse(result.allowed)
    def test_non_owner_cannot_grant_or_revoke(self):
        with self.assertRaises(PermissionError):
            self.engine.grant(grant_id="g2",agent_id="x",mission_id="m1",compartment="WHETZY",
                resource="x",operation="write",risk="R2",max_calls=1,
                expires_at="2099-01-01T00:00:00+00:00",actor_id="agent")
        with self.assertRaises(PermissionError):self.engine.revoke("g1",actor_id="agent")
    def _approved_action(self,**kwargs):
        action=Action("road-runner","m3","WHETZY","social:post","create","R3",
            {"text":"draft"},target_id="social-account-1",scope="CONTENT_DRAFT")
        result=self.engine.approve_action_authenticated(approval_ref="approval-1",action=action,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token,**kwargs)
        approved=Action(**{**action.__dict__,"approval_ref":result["approval_ref"],
            "approval_nonce":result["nonce"]})
        return action,approved,result
    def test_r3_requires_authenticated_exact_action_approval(self):
        self.engine.grant_authenticated(grant_id="g3",agent_id="road-runner",mission_id="m3",compartment="WHETZY",
            resource="social:post",operation="create",risk="R3",max_calls=2,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        action,approved,result=self._approved_action()
        self.assertFalse(self.engine.authorize(action).allowed)
        self.assertTrue(self.engine.authorize(approved).allowed)
        replay=self.engine.authorize(approved)
        self.assertFalse(replay.allowed);self.assertIn("replayed",replay.reason)
        changed=Action(**{**approved.__dict__,"payload":{"text":"different"}})
        self.assertFalse(self.engine.authorize(changed).allowed)
    def test_exact_approval_binds_target_scope_and_nonce(self):
        self.engine.grant_authenticated(grant_id="g3",agent_id="road-runner",mission_id="m3",compartment="WHETZY",
            resource="social:post",operation="create",risk="R3",max_calls=3,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        _,approved,_=self._approved_action()
        self.assertFalse(self.engine.authorize(Action(**{**approved.__dict__,"target_id":"other"})).allowed)
        self.assertFalse(self.engine.authorize(Action(**{**approved.__dict__,"scope":"OTHER"})).allowed)
        self.assertFalse(self.engine.authorize(Action(**{**approved.__dict__,"approval_nonce":"wrong"})).allowed)
    def test_amount_and_quantity_limits_are_decimal_and_bound(self):
        self.engine.grant_authenticated(grant_id="g4",agent_id="road-runner",mission_id="m4",compartment="WHETZY",
            resource="content:campaign",operation="prepare",risk="R3",max_calls=2,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        action=Action("road-runner","m4","WHETZY","content:campaign","prepare","R3",
            {"draft":"x"},target_id="campaign-1",scope="CAMPAIGN_DRAFT",amount="10.25",quantity="2")
        result=self.engine.approve_action_authenticated(approval_ref="approval-limits",action=action,
            expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token,
            max_amount="15.00",max_quantity="3")
        approved=Action(**{**action.__dict__,"approval_ref":result["approval_ref"],"approval_nonce":result["nonce"]})
        self.assertTrue(self.engine.authorize(approved).allowed)
    def test_reserved_financial_or_production_actions_cannot_be_approved_or_authorized(self):
        reserved=Action("road-runner","m5","GLOBAL","wallet:withdraw","execute","R3",
            {"amount":"1"},target_id="wallet-1",scope="WITHDRAWAL")
        with self.assertRaises(PermissionError):
            self.engine.approve_action_authenticated(approval_ref="blocked",action=reserved,
                expires_at="2099-01-01T00:00:00+00:00",owner_token=self.owner_token)
        self.assertFalse(self.engine.authorize(reserved).allowed)
    def test_approval_is_invalidated_when_approver_session_is_revoked(self):
        self.engine.grant_authenticated(grant_id="g-revoke-session",agent_id="road-runner",
            mission_id="m3",compartment="WHETZY",resource="social:post",operation="create",
            risk="R3",max_calls=1,expires_at="2099-01-01T00:00:00+00:00",
            owner_token=self.owner_token)
        _,approved,_=self._approved_action()
        self.sessions.revoke(self.owner_token)
        decision=self.engine.authorize(approved)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason,"approver_session_invalid_or_revoked")
    def test_authenticated_grant_rejects_revoked_owner_session(self):
        self.sessions.revoke(self.owner_token)
        with self.assertRaises(PermissionError):
            self.engine.grant_authenticated(grant_id="revoked-grant",agent_id="a",
                mission_id="m",compartment="GLOBAL",resource="local:test",operation="read",
                risk="R0",max_calls=1,expires_at="2099-01-01T00:00:00+00:00",
                owner_token=self.owner_token)
    def test_owner_revocation_between_preflight_and_policy_writes_is_fenced(self):
        grant_token=self.sessions.issue()
        with patch.object(self.sessions,"verify",side_effect=self._revoke_after_preflight(grant_token)):
            with self.assertRaises(PermissionError):
                self.engine.grant_authenticated(grant_id="revoked-before-commit",
                    agent_id="agent-x",mission_id="mission-x",compartment="PUBLIC",
                    resource="local:test",operation="read",risk="R0",max_calls=1,
                    expires_at="2099-01-01T00:00:00+00:00",owner_token=grant_token)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM capability_grants WHERE grant_id='revoked-before-commit'").fetchone()[0],0)

        approval_token=self.sessions.issue()
        action=Action("road-runner","mission-approval","WHETZY","social:post","create","R3",
            {"text":"draft"},target_id="social-account-1",scope="CONTENT_DRAFT")
        with patch.object(self.sessions,"verify",side_effect=self._revoke_after_preflight(approval_token)):
            with self.assertRaises(PermissionError):
                self.engine.approve_action_authenticated(approval_ref="revoked-approval",
                    action=action,expires_at="2099-01-01T00:00:00+00:00",
                    owner_token=approval_token)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM action_approvals WHERE approval_ref='revoked-approval'").fetchone()[0],0)

        revoke_token=self.sessions.issue()
        with patch.object(self.sessions,"verify",side_effect=self._revoke_after_preflight(revoke_token)):
            with self.assertRaises(PermissionError):
                self.engine.revoke_authenticated("g1",owner_token=revoke_token)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT enabled FROM capability_grants WHERE grant_id='g1'").fetchone()[0],1)

    def test_legacy_owner_id_string_approval_is_disabled(self):
        with self.assertRaises(PermissionError):
            self.engine.approve_action(approval_ref="legacy",mission_id="m3",agent_id="road-runner",
                resource="social:post",operation="create",payload={},expires_at="2099-01-01T00:00:00+00:00",
                owner_id="owner")
    def test_r5_is_never_authorized(self):
        self.assertFalse(self.engine.authorize(self.action(risk="R5")).allowed)

if __name__=="__main__":unittest.main()
