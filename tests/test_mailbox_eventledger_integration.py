import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.mailbox import AgentMailbox
from wi.runtime import AgentPrincipal, SessionAuthority


class TestCipher:
    def encrypt(self, value: bytes) -> bytes:
        return b"integration-test:" + value[::-1]

    def decrypt(self, value: bytes) -> bytes:
        prefix = b"integration-test:"
        if not value.startswith(prefix):
            raise ValueError("invalid test ciphertext")
        return value[len(prefix):][::-1]


class MailboxEventLedgerIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite3"
        principals = [
            AgentPrincipal("researcher", "v1", ("research",), ("research",)),
            AgentPrincipal("reviewer", "v1", ("research",), ("review",)),
        ]
        self.sessions = SessionAuthority(
            b"mailbox-event-ledger-integration-key",
            principals,
            database=self.database,
        )
        self.ledger = EventLedger(self.database)
        self.mailbox = AgentMailbox(
            self.database,
            self.sessions,
            encryption_provider=TestCipher(),
            ledger=self.ledger,
        )
        self.sender_token = self.sessions.issue("researcher")

    def test_mailbox_send_is_projected_into_canonical_event_ledger(self):
        sent = self.mailbox.send(
            sender_token=self.sender_token,
            recipient_id="reviewer",
            subject="Canonical event integration",
            body="The central ledger should receive metadata only.",
            idempotency_key="mailbox-ledger-001",
            correlation_id="mission-mailbox-001",
        )
        events = self.ledger.list_events()
        self.assertGreaterEqual(len(events), 1)
        envelopes = [
            event.payload.get("communication_envelope")
            for event in events
            if isinstance(event.payload, dict)
        ]
        envelope = next(item for item in envelopes if item is not None)
        self.assertEqual(envelope["actor_id"], "researcher")
        self.assertEqual(envelope["mission_id"], "mission-mailbox-001")
        self.assertEqual(envelope["correlation_id"], "mission-mailbox-001")
        self.assertEqual(self.ledger.verify_communication_event_index()["status"], "PASS")
        self.assertTrue(sent["message_id"])

    def test_mailbox_rejects_ledger_on_a_different_database(self):
        with tempfile.TemporaryDirectory() as directory:
            other_ledger = EventLedger(Path(directory) / "other.sqlite3")
            with self.assertRaisesRegex(ValueError, "same canonical database"):
                AgentMailbox(
                    self.database,
                    self.sessions,
                    encryption_provider=TestCipher(),
                    ledger=other_ledger,
                )


if __name__ == "__main__":
    unittest.main()
