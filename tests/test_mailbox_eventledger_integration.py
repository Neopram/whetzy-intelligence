import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.mailbox import AgentMailbox
from wi.owner_auth import OwnerSessionAuthority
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
        self.owner_sessions = OwnerSessionAuthority(
            b"mailbox-ledger-owner-auth-secret",
            self.database,
            owner_id="FGT",
            ttl_seconds=300,
        )
        self.owner_token = self.owner_sessions.issue()
        self.mailbox = AgentMailbox(
            self.database,
            self.sessions,
            encryption_provider=TestCipher(),
            owner_id="FGT",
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

    def test_send_claim_and_response_all_reach_the_canonical_event_ledger(self):
        sent = self.mailbox.send(
            sender_token=self.sender_token,
            recipient_id="reviewer",
            subject="Lifecycle integration",
            body="The central ledger should receive every lifecycle transition.",
            idempotency_key="mailbox-lifecycle-001",
            correlation_id="mission-lifecycle-001",
        )
        reviewer_token = self.sessions.issue("reviewer")
        claimed = self.mailbox.claim_next(recipient_token=reviewer_token)
        self.assertEqual(claimed["message_id"], sent["message_id"])
        response = self.mailbox.respond(
            recipient_token=reviewer_token,
            message_id=sent["message_id"],
            subject="Lifecycle response",
            body="The response must be recorded atomically.",
            idempotency_key="mailbox-lifecycle-response-001",
            claim_generation=claimed["claim_generation"],
        )
        self.assertTrue(response["message_id"])
        envelopes = [
            event.payload["communication_envelope"]
            for event in self.ledger.list_events()
            if isinstance(event.payload, dict)
            and "communication_envelope" in event.payload
        ]
        event_types = [item["event_type"] for item in envelopes]
        self.assertEqual(event_types.count("agent_mailbox.message_sent"), 1)
        self.assertEqual(event_types.count("agent_mailbox.message_claimed"), 1)
        self.assertEqual(event_types.count("agent_mailbox.message_response_sent"), 1)
        self.assertEqual(event_types.count("agent_mailbox.message_answered"), 1)
        self.assertTrue(all(item["mission_id"] == "mission-lifecycle-001" for item in envelopes))
        self.assertNotIn("The central ledger should receive every lifecycle transition.", str(envelopes))
        self.assertEqual(self.ledger.verify_communication_event_index()["status"], "PASS")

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


    def _communication_event_types(self):
        return [
            event.payload["communication_envelope"]["event_type"]
            for event in self.ledger.list_events()
            if isinstance(event.payload, dict)
            and "communication_envelope" in event.payload
        ]

    def test_read_acknowledgement_is_projected_into_canonical_ledger(self):
        sent = self.mailbox.send(
            sender_token=self.sender_token, recipient_id="reviewer",
            subject="Read projection", body="Read acknowledgement is an audited transition.",
            idempotency_key="mailbox-read-projection", correlation_id="mission-read-projection",
        )
        reviewer_token = self.sessions.issue("reviewer")
        claimed = self.mailbox.claim_next(recipient_token=reviewer_token)
        read = self.mailbox.acknowledge_read(
            recipient_token=reviewer_token, message_id=sent["message_id"],
            claim_generation=claimed["claim_generation"],
        )
        self.assertEqual(read["status"], "READ")
        self.assertIn("agent_mailbox.message_read", self._communication_event_types())
        self.assertEqual(self.ledger.verify_communication_event_index()["status"], "PASS")

    def test_retry_and_dead_letter_transitions_are_projected(self):
        from datetime import datetime, timedelta, timezone
        from unittest.mock import patch

        sent = self.mailbox.send(
            sender_token=self.sender_token, recipient_id="reviewer",
            subject="Retry projection", body="Retry and dead-letter transitions are audited.",
            idempotency_key="mailbox-retry-projection", correlation_id="mission-retry-projection",
        )
        reviewer_token = self.sessions.issue("reviewer")
        bounded = AgentMailbox(
            self.database, self.sessions, encryption_provider=TestCipher(),
            max_delivery_attempts=2, retry_base_backoff_seconds=1,
            retry_max_backoff_seconds=1, ledger=self.ledger,
        )
        first = bounded.claim_next(recipient_token=reviewer_token)
        deferred = bounded.defer(
            recipient_token=reviewer_token, message_id=sent["message_id"],
            claim_generation=first["claim_generation"], reason_code="ProviderUnavailable",
        )
        self.assertEqual(deferred["status"], "RETRY_SCHEDULED")
        retry_moment = datetime.fromisoformat(deferred["retry_at"]) + timedelta(seconds=1)
        with patch("wi.mailbox._utc_now", return_value=retry_moment):
            second = bounded.claim_next(recipient_token=reviewer_token)
            terminal = bounded.defer(
                recipient_token=reviewer_token, message_id=sent["message_id"],
                claim_generation=second["claim_generation"], reason_code="ProviderUnavailable",
            )
        self.assertEqual(terminal["status"], "DEAD_LETTERED")
        event_types = self._communication_event_types()
        self.assertIn("agent_mailbox.message_retry_scheduled", event_types)
        self.assertIn("agent_mailbox.message_dead_lettered", event_types)
        self.assertEqual(self.ledger.verify_communication_event_index()["status"], "PASS")

    def test_ttl_expiration_is_projected_when_recipient_claims_inbox(self):
        from datetime import timedelta
        from unittest.mock import patch
        from wi.mailbox import _utc_now

        sent = self.mailbox.send(
            sender_token=self.sender_token, recipient_id="reviewer",
            subject="Expiry projection", body="Expired messages must be visible in the central ledger.",
            idempotency_key="mailbox-expiry-projection", correlation_id="mission-expiry-projection",
            ttl_seconds=60,
        )
        expired_at = _utc_now() + timedelta(seconds=61)
        with patch("wi.mailbox._utc_now", return_value=expired_at):
            claimed = self.mailbox.claim_next(recipient_token=self.sessions.issue("reviewer"))
        self.assertIsNone(claimed)
        self.assertIn("agent_mailbox.message_expired", self._communication_event_types())
        with sqlite3.connect(self.database) as db:
            status = db.execute(
                "SELECT status FROM agent_messages WHERE message_id=?", (sent["message_id"],)
            ).fetchone()[0]
        self.assertEqual(status, "EXPIRED")
        self.assertEqual(self.ledger.verify_communication_event_index()["status"], "PASS")

    def test_uncertain_reply_quarantine_is_projected_without_payload_content(self):
        sent = self.mailbox.send(
            sender_token=self.sender_token, recipient_id="reviewer",
            subject="Uncertain projection", body="Do not copy this body into ledger metadata.",
            idempotency_key="mailbox-uncertain-projection", correlation_id="mission-uncertain-projection",
        )
        reviewer_token = self.sessions.issue("reviewer")
        claimed = self.mailbox.claim_next(recipient_token=reviewer_token)
        closed = self.mailbox.close_uncertain(
            recipient_token=reviewer_token, message_id=sent["message_id"],
            claim_generation=claimed["claim_generation"], reason_code="ProviderOutcomeUnknown",
        )
        self.assertEqual(closed["status"], "UNCERTAIN")
        envelopes = [
            event.payload["communication_envelope"]
            for event in self.ledger.list_events()
            if isinstance(event.payload, dict)
            and "communication_envelope" in event.payload
        ]
        uncertain = next(
            item for item in envelopes
            if item["event_type"] == "agent_mailbox.message_reply_uncertain"
        )
        self.assertEqual(uncertain["mission_id"], "mission-uncertain-projection")
        self.assertNotIn("Do not copy this body into ledger metadata.", str(envelopes))
        self.assertEqual(self.ledger.verify_communication_event_index()["status"], "PASS")

    def test_canonical_ledger_failure_rolls_back_mailbox_send_atomically(self):
        from unittest.mock import patch

        with patch.object(
            self.ledger, "append_communication_event_in_transaction",
            side_effect=RuntimeError("injected ledger append failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "injected ledger append failure"):
                self.mailbox.send(
                    sender_token=self.sender_token, recipient_id="reviewer",
                    subject="Rollback projection", body="Domain and audit writes must commit together.",
                    idempotency_key="mailbox-ledger-rollback",
                    correlation_id="mission-ledger-rollback",
                )
        with sqlite3.connect(self.database) as db:
            message_count = db.execute(
                "SELECT COUNT(*) FROM agent_messages WHERE idempotency_key=?",
                ("mailbox-ledger-rollback",),
            ).fetchone()[0]
            local_event_count = db.execute(
                "SELECT COUNT(*) FROM agent_message_events WHERE event_type='MESSAGE_SENT'"
            ).fetchone()[0]
            rate_event_count = db.execute(
                "SELECT COUNT(*) FROM agent_mailbox_rate_events"
            ).fetchone()[0]
        self.assertEqual(message_count, 0)
        self.assertEqual(local_event_count, 0)
        self.assertEqual(rate_event_count, 0)


    def test_retention_payload_erasure_is_projected_without_original_body(self):
        from datetime import datetime, timedelta, timezone
        from unittest.mock import patch

        created = datetime(2020, 1, 1, tzinfo=timezone.utc)
        with patch("wi.mailbox._utc_now", return_value=created):
            sent = self.mailbox.send(
                sender_token=self.sender_token, recipient_id="reviewer",
                subject="Retention projection", body="Sensitive payload must be erased.",
                idempotency_key="mailbox-retention-projection",
                correlation_id="mission-retention-projection", ttl_seconds=60,
            )
        with sqlite3.connect(self.database) as db:
            db.execute(
                "UPDATE agent_messages SET status='EXPIRED' WHERE message_id=?",
                (sent["message_id"],),
            )
        erased_at = created + timedelta(days=30)
        erased_count = self.mailbox.retention_sweep_authenticated(
            owner_sessions=self.owner_sessions, owner_session=self.owner_token,
            now=erased_at, limit=10,
        )
        self.assertEqual(erased_count, 1)
        with sqlite3.connect(self.database) as db:
            subject, body, erased_timestamp = db.execute(
                "SELECT subject,body,payload_erased_at FROM agent_messages WHERE message_id=?",
                (sent["message_id"],),
            ).fetchone()
        self.assertEqual((subject, body), ("[ERASED]", ""))
        self.assertIsNotNone(erased_timestamp)
        envelopes = [
            event.payload["communication_envelope"]
            for event in self.ledger.list_events()
            if isinstance(event.payload, dict)
            and "communication_envelope" in event.payload
        ]
        erased = next(
            item for item in envelopes
            if item["event_type"] == "agent_mailbox.message_payload_erased"
        )
        self.assertEqual(erased["mission_id"], "mission-retention-projection")
        self.assertNotIn("Sensitive payload must be erased.", str(envelopes))
        self.assertEqual(self.ledger.verify_communication_event_index()["status"], "PASS")

    def test_claim_ledger_failure_rolls_back_claim_and_local_event(self):
        from unittest.mock import patch

        sent = self.mailbox.send(
            sender_token=self.sender_token, recipient_id="reviewer",
            subject="Claim rollback", body="Claim and ledger append must be atomic.",
            idempotency_key="mailbox-claim-ledger-rollback",
            correlation_id="mission-claim-ledger-rollback",
        )
        with patch.object(
            self.ledger, "append_communication_event_in_transaction",
            side_effect=RuntimeError("injected claim ledger failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "injected claim ledger failure"):
                self.mailbox.claim_next(recipient_token=self.sessions.issue("reviewer"))
        with sqlite3.connect(self.database) as db:
            status, claim_count = db.execute(
                "SELECT status,claim_count FROM agent_messages WHERE message_id=?",
                (sent["message_id"],),
            ).fetchone()
            local_events = [
                row[0] for row in db.execute(
                    "SELECT event_type FROM agent_message_events WHERE message_id=? ORDER BY rowid",
                    (sent["message_id"],),
                ).fetchall()
            ]
        self.assertEqual((status, claim_count), ("QUEUED", 0))
        self.assertEqual(local_events, ["MESSAGE_SENT"])
        self.assertEqual(self.ledger.verify_communication_event_index()["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
