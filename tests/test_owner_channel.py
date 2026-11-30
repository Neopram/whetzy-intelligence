"""Tests for the persistent FGT owner communication channel."""
import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.owner_channel import OwnerChannel


class OwnerChannelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.db"
        self.channel = OwnerChannel(self.db, EventLedger(self.db), owner_id="FGT")

    def tearDown(self):
        self.temp.cleanup()

    def test_agent_can_queue_and_fgt_can_read_and_acknowledge(self):
        self.channel.send_to_owner(message_id="m1", sender_id="WI", recipient_id="FGT",
            priority="IMPORTANT", subject="Daily brief", body="Two decisions need review.",
            evidence_refs=["mission:1"])
        messages = self.channel.list_for_owner(requester_id="FGT")
        self.assertEqual(messages[0]["body"], "Two decisions need review.")
        self.assertEqual(messages[0]["status"], "UNREAD")
        result = self.channel.acknowledge(message_id="m1", actor_id="FGT")
        self.assertEqual(result["status"], "ACKNOWLEDGED")

    def test_fgt_can_send_to_agent_and_only_that_agent_can_acknowledge(self):
        self.channel.send_from_owner(message_id="m4", recipient_id="agent-a",
            priority="IMPORTANT", subject="Please review", body="Check the new research docket.")
        inbox = self.channel.list_for_agent(requester_id="agent-a")
        self.assertEqual(inbox[0]["body"], "Check the new research docket.")
        # A different agent sees only its own inbox; absence is returned as an
        # empty collection and does not disclose the addressed agent's message.
        self.assertEqual([], self.channel.list_for_agent(requester_id="agent-b"))
        with self.assertRaises(PermissionError):
            self.channel.acknowledge_for_agent(message_id="m4", actor_id="agent-b")
        self.assertEqual(self.channel.acknowledge_for_agent(
            message_id="m4", actor_id="agent-a")["status"], "ACKNOWLEDGED")

    def test_agents_cannot_read_or_acknowledge_owner_inbox(self):
        self.channel.send_to_owner(message_id="m2", sender_id="agent", recipient_id="FGT",
            priority="NORMAL", subject="Update", body="A progress update.")
        with self.assertRaises(PermissionError):
            self.channel.list_for_owner(requester_id="agent")
        with self.assertRaises(PermissionError):
            self.channel.acknowledge(message_id="m2", actor_id="agent")

    def test_cannot_route_direct_channel_to_another_recipient(self):
        with self.assertRaises(PermissionError):
            self.channel.send_to_owner(message_id="m3", sender_id="agent",
                recipient_id="other", priority="NORMAL", subject="Hi", body="Hello")


if __name__ == "__main__":
    unittest.main()
