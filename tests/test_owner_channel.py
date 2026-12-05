"""Authenticated, transactional tests for the persistent owner channel."""
import hashlib
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.owner_channel import OwnerChannel
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.service_authorization import build_service_authorizer


class OwnerChannelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.db"
        self.ledger = EventLedger(self.db)
        self.owner_sessions = OwnerSessionAuthority(
            b"owner-session-test-secret-32-bytes-minimum!!", self.db, owner_id="FGT"
        )
        self.runtime_sessions = SessionAuthority(
            b"runtime-session-test-secret-32-bytes-minimum!!",
            [AgentPrincipal("agent-a", "v1", ("research",), ("analysis",), clearance_level="C4", compartments=("COUNCIL-SECRET",)),
             AgentPrincipal("agent-b", "v1", ("research",), ("analysis",))],
            self.db,
        )
        self.owner_token = self.owner_sessions.issue()
        self.agent_a_token = self.runtime_sessions.issue("agent-a")
        self.agent_b_token = self.runtime_sessions.issue("agent-b")
        self.authorizer = build_service_authorizer(
            owner_sessions=self.owner_sessions, runtime_sessions=self.runtime_sessions,
            owner_id="FGT", database=str(self.db),
        )
        self.channel = OwnerChannel(
            self.db, self.ledger, owner_id="FGT", authorize=self.authorizer
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_agent_can_queue_and_fgt_can_read_and_acknowledge(self):
        self.channel.send_to_owner(
            message_id="m1", sender_id="agent-a", recipient_id="FGT",
            priority="IMPORTANT", subject="Daily brief", body="Two decisions need review.",
            evidence_refs=["mission:1"], session_token=self.agent_a_token,
        )
        messages = self.channel.list_for_owner(
            requester_id="FGT", session_token=self.owner_token
        )
        self.assertEqual(messages[0]["body"], "Two decisions need review.")
        self.assertEqual(messages[0]["status"], "UNREAD")
        with sqlite3.connect(self.db) as db:
            payload = db.execute(
                "SELECT payload_json FROM ledger_events WHERE event_type='owner.message_queued'"
            ).fetchone()[0]
        self.assertNotIn("Daily brief", payload)
        self.assertNotIn("Two decisions need review.", payload)
        self.assertNotIn(self.agent_a_token, payload)
        self.assertEqual(json.loads(payload)["subject_sha256"], hashlib.sha256(
            b"Daily brief"
        ).hexdigest())
        result = self.channel.acknowledge(
            message_id="m1", actor_id="FGT", session_token=self.owner_token
        )
        self.assertEqual(result["status"], "ACKNOWLEDGED")

    def test_fgt_can_send_to_agent_and_only_that_agent_can_acknowledge(self):
        self.channel.send_from_owner(
            message_id="m4", recipient_id="agent-a", priority="IMPORTANT",
            subject="Please review", body="Check the new research docket.",
            session_token=self.owner_token,
        )
        inbox = self.channel.list_for_agent(
            requester_id="agent-a", session_token=self.agent_a_token
        )
        self.assertEqual(inbox[0]["body"], "Check the new research docket.")
        self.assertEqual(self.channel.list_for_agent(
            requester_id="agent-b", session_token=self.agent_b_token
        ), [])
        with self.assertRaises(PermissionError):
            self.channel.acknowledge_for_agent(
                message_id="m4", actor_id="agent-b", session_token=self.agent_b_token
            )
        self.assertEqual(self.channel.acknowledge_for_agent(
            message_id="m4", actor_id="agent-a", session_token=self.agent_a_token
        )["status"], "ACKNOWLEDGED")

    def test_agents_cannot_read_or_acknowledge_owner_inbox(self):
        self.channel.send_to_owner(
            message_id="m2", sender_id="agent-a", recipient_id="FGT",
            priority="NORMAL", subject="Update", body="A progress update.",
            session_token=self.agent_a_token,
        )
        with self.assertRaises(PermissionError):
            self.channel.list_for_owner(
                requester_id="agent-a", session_token=self.agent_a_token
            )
        with self.assertRaises(PermissionError):
            self.channel.acknowledge(
                message_id="m2", actor_id="agent-a", session_token=self.agent_a_token
            )

    def test_cannot_route_direct_channel_to_another_recipient(self):
        with self.assertRaises(PermissionError):
            self.channel.send_to_owner(
                message_id="m3", sender_id="agent-a", recipient_id="other",
                priority="NORMAL", subject="Hi", body="Hello",
                session_token=self.agent_a_token,
            )

    def test_forged_actor_id_is_rejected_even_with_a_valid_agent_session(self):
        with self.assertRaises(PermissionError):
            self.channel.send_to_owner(
                message_id="forged", sender_id="agent-b", recipient_id="FGT",
                priority="NORMAL", subject="Spoof", body="Forged actor",
                session_token=self.agent_a_token,
            )

    def test_message_write_rolls_back_when_ledger_append_fails(self):
        with patch.object(self.ledger, "append_in_transaction",
                          side_effect=RuntimeError("simulated ledger failure")):
            with self.assertRaises(RuntimeError):
                self.channel.send_to_owner(
                    message_id="rollback", sender_id="agent-a", recipient_id="FGT",
                    priority="NORMAL", subject="Rollback", body="Must not persist",
                    session_token=self.agent_a_token,
                )
        with sqlite3.connect(self.db) as db:
            count = db.execute(
                "SELECT COUNT(*) FROM owner_messages WHERE message_id='rollback'"
            ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_missing_authorizer_fails_closed(self):
        channel = OwnerChannel(self.db, self.ledger, owner_id="FGT")
        with self.assertRaises(PermissionError):
            channel.send_to_owner(
                message_id="no-auth", sender_id="agent-a", recipient_id="FGT",
                priority="NORMAL", subject="No auth", body="Must fail",
                session_token=self.agent_a_token,
            )


if __name__ == "__main__":
    unittest.main()
