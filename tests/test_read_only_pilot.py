import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.read_only_pilot import ReadOnlyPilot
from wi.runtime import AgentPrincipal, SessionAuthority


class ReadOnlyPilotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.db, owner_id="FGT")
        self.owner_token = self.owner_sessions.issue()
        principals = [
            AgentPrincipal("agent-a", "v1", ("engineering",), ("python",)),
            AgentPrincipal("agent-b", "v1", ("research-ventures",), ("research",)),
            AgentPrincipal("agent-c", "v1", ("engineering",), ("testing",)),
            AgentPrincipal("agent-d", "v1", ("research-ventures",), ("source-evaluation",)),
            AgentPrincipal("agent-e", "v1", ("engineering",), ("architecture",)),
            AgentPrincipal("independent-reviewer", "v1", ("global-audit",), ("quality-assurance",)),
            AgentPrincipal("participant-reviewer", "v1", ("global-audit",), ("quality-assurance",)),
        ]
        self.runtime_sessions = SessionAuthority(b"r" * 32, principals, database=self.db)
        self.tokens = {p.agent_id: self.runtime_sessions.issue(p.agent_id) for p in principals}
        self.pilot = ReadOnlyPilot(
            self.db, self.ledger, owner_id="FGT", owner_sessions=self.owner_sessions,
            runtime_sessions=self.runtime_sessions, registered_agent_ids=[p.agent_id for p in principals],
        )
        self.scope = {"capabilities":["runtime.status.read","context.read"],
                      "external_effects":False,"financial_actions":False}

    def tearDown(self):
        self.tmp.cleanup()

    def test_prepares_bounded_registered_read_only_pilot(self):
        result = self.pilot.prepare(owner_token=self.owner_token, pilot_id="pilot-01",
            principal_ids=["agent-a","agent-b"], approval_ref="approval:owner:1",
            scope=self.scope)
        self.assertEqual(result["status"], "PREPARED")
        self.assertEqual(len(result["principal_ids"]), 2)
        self.assertFalse(result["execution_started"])

    def test_rejects_too_few_or_too_many_or_unregistered_principals(self):
        for principals in [[], ["agent-a"], ["agent-a","agent-b","agent-c","agent-d","agent-e"],
                           ["agent-a","unknown-agent"]]:
            with self.assertRaises(ValueError):
                self.pilot.prepare(owner_token=self.owner_token, pilot_id="pilot-02",
                    principal_ids=principals, approval_ref="approval:1", scope=self.scope)

    def test_rejects_mutating_or_financial_capabilities(self):
        for scope in [
            {"capabilities":["runtime.task.execute"],"external_effects":False,"financial_actions":False},
            {"capabilities":["context.read"],"external_effects":True,"financial_actions":False},
            {"capabilities":["context.read"],"external_effects":False,"financial_actions":True},
        ]:
            with self.assertRaises(PermissionError):
                self.pilot.prepare(owner_token=self.owner_token, pilot_id="pilot-03",
                    principal_ids=["agent-a","agent-b"], approval_ref="approval:1", scope=scope)

    def test_independent_pass_requires_qualified_nonparticipant_reviewer_and_owner_acceptance(self):
        self.pilot.prepare(owner_token=self.owner_token, pilot_id="pilot-04",
            principal_ids=["agent-a","participant-reviewer"], approval_ref="approval:1", scope=self.scope)
        with self.assertRaises(PermissionError):
            self.pilot.record_independent_pass(agent_token=self.tokens["participant-reviewer"],
                pilot_id="pilot-04",evidence_refs=["evidence:1"])
        result = self.pilot.record_independent_pass(agent_token=self.tokens["independent-reviewer"],
            pilot_id="pilot-04", evidence_refs=["evidence:1","evidence:2"])
        self.assertEqual(result["status"], "INDEPENDENT_PASS")
        with self.assertRaises(ValueError):
            self.pilot.record_independent_pass(agent_token=self.tokens["independent-reviewer"],
                pilot_id="pilot-04",evidence_refs=["evidence:1"])
        accepted=self.pilot.record_owner_acceptance(owner_token=self.owner_token,
            pilot_id="pilot-04",acceptance_ref="owner:pilot-acceptance")
        self.assertEqual(accepted["status"],"OWNER_ACCEPTED")
        with self.assertRaises(ValueError):
            self.pilot.record_owner_acceptance(owner_token=self.owner_token,
                pilot_id="pilot-04",acceptance_ref="owner:duplicate")

    def test_only_authenticated_owner_can_prepare_or_accept(self):
        with self.assertRaises(PermissionError):
            self.pilot.prepare(owner_token="invalid", pilot_id="pilot-05",
                principal_ids=["agent-a","agent-b"], approval_ref="approval:1", scope=self.scope)

    def test_owner_can_inspect_and_list_pilots_without_executing_them(self):
        self.pilot.prepare(owner_token=self.owner_token, pilot_id="pilot-inspect",
            principal_ids=["agent-a","agent-b"], approval_ref="approval:inspect", scope=self.scope)
        record=self.pilot.get_pilot(owner_id="FGT", pilot_id="pilot-inspect")
        self.assertEqual(record["status"], "PREPARED")
        self.assertEqual(record["scope"], self.scope)
        self.assertFalse(record["execution_started"])
        self.assertEqual([x["pilot_id"] for x in self.pilot.list_pilots(owner_id="FGT")],
                         ["pilot-inspect"])
        with self.assertRaises(PermissionError):
            self.pilot.get_pilot(owner_id="not-owner", pilot_id="pilot-inspect")
        with self.assertRaises(ValueError):
            self.pilot.list_pilots(owner_id="FGT", limit=0)



    def test_owner_and_independent_reviewer_sessions_are_revalidated_inside_pilot_transactions(self):
        owner_original=self.owner_sessions.verify
        reviewer_original=self.runtime_sessions.verify
        owner_checks=[];reviewer_checks=[]
        def owner_verify(token,*,_connection=None):
            owner_checks.append(_connection is not None and _connection.in_transaction)
            return owner_original(token,_connection=_connection)
        def reviewer_verify(token,*,_connection=None):
            reviewer_checks.append(_connection is not None and _connection.in_transaction)
            return reviewer_original(token,_connection=_connection)
        self.owner_sessions.verify=owner_verify
        self.runtime_sessions.verify=reviewer_verify
        self.pilot.prepare(owner_token=self.owner_token,pilot_id="pilot-auth-01",
            principal_ids=["agent-a","agent-b"],approval_ref="approval:tx-bound",scope=self.scope)
        self.pilot.record_independent_pass(agent_token=self.tokens["independent-reviewer"],
            pilot_id="pilot-auth-01",evidence_refs=["review:evidence:tx-bound"])
        self.pilot.record_owner_acceptance(owner_token=self.owner_token,
            pilot_id="pilot-auth-01",acceptance_ref="acceptance:tx-bound")
        self.pilot.list_pilots_authenticated(owner_sessions=self.owner_sessions,
            owner_session=self.owner_token)
        self.pilot.get_pilot_authenticated(owner_sessions=self.owner_sessions,
            owner_session=self.owner_token,pilot_id="pilot-auth-01")
        self.assertEqual(owner_checks,[True]*5)
        self.assertEqual(reviewer_checks,[True])
        revoked=self.owner_sessions.issue()
        owner_original(revoked)
        self.owner_sessions.revoke(revoked)
        with self.assertRaises(PermissionError):
            self.pilot.prepare(owner_token=revoked,pilot_id="pilot-revoked",
                principal_ids=["agent-a","agent-b"],approval_ref="approval:revoked",scope=self.scope)

    def test_owner_and_reviewer_authorities_must_share_the_pilot_database(self):
        other_db=Path(self.tmp.name)/"other.sqlite3"
        other_owner=OwnerSessionAuthority(b"x"*32,other_db,owner_id="FGT")
        other_runtime=SessionAuthority(b"y"*32,[
            AgentPrincipal("agent-a","v1",("engineering",),("python",))
        ],database=other_db)
        with self.assertRaisesRegex(ValueError,"OwnerSessionAuthority and pilot registry"):
            ReadOnlyPilot(self.db,self.ledger,owner_id="FGT",owner_sessions=other_owner,
                runtime_sessions=self.runtime_sessions,registered_agent_ids=["agent-a","agent-b"])
        with self.assertRaisesRegex(ValueError,"Runtime SessionAuthority and pilot registry"):
            ReadOnlyPilot(self.db,self.ledger,owner_id="FGT",owner_sessions=self.owner_sessions,
                runtime_sessions=other_runtime,registered_agent_ids=["agent-a","agent-b"])


if __name__ == "__main__":
    unittest.main()
