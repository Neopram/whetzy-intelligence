import sqlite3\nimport tempfile
import unittest
from pathlib import Path
from wi.policy import Action,PolicyEngine

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.engine=PolicyEngine(Path(self.tmp.name)/"p.db",owner_id="owner")
        self.engine.grant(grant_id="g1",agent_id="road-runner",mission_id="m1",compartment="WHETZY",
            resource="repo:branch",operation="read",risk="R0",max_calls=2,
            expires_at="2099-01-01T00:00:00+00:00",actor_id="owner")
    def tearDown(self):self.tmp.cleanup()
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
        self.engine.grant(grant_id="g-concurrent",agent_id="concurrent-agent",mission_id="m-concurrent",
            compartment="PUBLIC",resource="local:bounded",operation="execute",risk="R0",max_calls=1,
            expires_at="2099-01-01T00:00:00+00:00",actor_id="owner")
        action=Action("concurrent-agent","m-concurrent","PUBLIC","local:bounded","execute","R0",{"n":1})
        with ThreadPoolExecutor(max_workers=12) as pool:
            decisions=list(pool.map(lambda _:self.engine.authorize(action),range(12)))
        self.assertEqual(sum(decision.allowed for decision in decisions),1)
        with sqlite3.connect(self.engine.database) as db:
            used=db.execute("SELECT calls_used FROM capability_grants WHERE grant_id='g-concurrent'").fetchone()[0]
            audit=db.execute("""SELECT COUNT(*) FROM policy_audit
                WHERE agent_id='concurrent-agent' AND mission_id='m-concurrent'""").fetchone()[0]
        self.assertEqual(used,1)
        self.assertEqual(audit,12)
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
    def test_r3_requires_exact_action_approval(self):
        self.engine.grant(grant_id="g3",agent_id="road-runner",mission_id="m3",compartment="WHETZY",
            resource="social:post",operation="create",risk="R3",max_calls=2,
            expires_at="2099-01-01T00:00:00+00:00",actor_id="owner")
        action=Action("road-runner","m3","WHETZY","social:post","create","R3",{"text":"draft"})
        self.assertFalse(self.engine.authorize(action).allowed)
        self.engine.approve_action(approval_ref="a1",mission_id="m3",agent_id="road-runner",
            resource="social:post",operation="create",payload={"text":"draft"},
            expires_at="2099-01-01T00:00:00+00:00",owner_id="owner")
        self.assertTrue(self.engine.authorize(Action(**{**action.__dict__,"approval_ref":"a1"})).allowed)
        replay=self.engine.authorize(Action(**{**action.__dict__,"approval_ref":"a1"}))
        self.assertFalse(replay.allowed)
        self.assertIn("replayed",replay.reason)
        changed=Action("road-runner","m3","WHETZY","social:post","create","R3",{"text":"different"},"a1")
        self.assertFalse(self.engine.authorize(changed).allowed)
    def test_r5_is_never_authorized(self):
        self.assertFalse(self.engine.authorize(self.action(risk="R5")).allowed)

if __name__=="__main__":unittest.main()
