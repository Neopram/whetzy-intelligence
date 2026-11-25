import unittest
from types import SimpleNamespace

from wi.founder_wealth_boundary import FounderWealthBoundary, FounderWealthBoundaryError


class FakeOwnerSessions:
    def __init__(self, owner_id="FGT"):
        self.owner_id = owner_id

    def verify(self, token):
        if token != "owner-token":
            raise PermissionError("invalid owner token")
        return SimpleNamespace(owner_id=self.owner_id)


class FounderWealthBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = FounderWealthBoundary(owner_sessions=FakeOwnerSessions())

    def test_owner_snapshot_keeps_two_compartments_separate(self):
        snapshot = self.boundary.snapshot(owner_session="owner-token")
        self.assertEqual(set(snapshot["compartments"]), {
            "FOUNDER_PERSONAL", "WI_INSTITUTIONAL_RESEARCH"})
        self.assertFalse(snapshot["personal_data_present"])
        self.assertEqual(snapshot["compartments"]["FOUNDER_PERSONAL"]["agent_access"], "DENIED")
        self.assertEqual(snapshot["compartments"]["WI_INSTITUTIONAL_RESEARCH"]["founder_personal_data"], "DENIED")

    def test_invalid_owner_session_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.boundary.snapshot(owner_session="not-owner")

    def test_non_founder_identity_cannot_construct_boundary(self):
        with self.assertRaises(ValueError):
            FounderWealthBoundary(owner_sessions=FakeOwnerSessions("OTHER"))

    def test_agents_are_denied_in_both_compartments(self):
        for compartment in (self.boundary.PERSONAL, self.boundary.INSTITUTIONAL):
            with self.subTest(compartment=compartment):
                with self.assertRaises(PermissionError):
                    self.boundary.authorize(actor_id="agent-1", role="AGENT",
                        compartment=compartment, action="READ_POLICY")

    def test_personal_data_operations_are_not_yet_implemented(self):
        with self.assertRaises(PermissionError):
            self.boundary.authorize(actor_id="FGT", role="OWNER",
                compartment=self.boundary.PERSONAL, action="READ_DATA")

    def test_unknown_compartment_and_action_fail_closed(self):
        with self.assertRaises(FounderWealthBoundaryError):
            self.boundary.authorize(actor_id="FGT", role="OWNER",
                compartment="UNKNOWN", action="READ_POLICY")
        with self.assertRaises(FounderWealthBoundaryError):
            self.boundary.authorize(actor_id="FGT", role="OWNER",
                compartment=self.boundary.PERSONAL, action="EXECUTE_TRADE")


if __name__ == "__main__":
    unittest.main()
