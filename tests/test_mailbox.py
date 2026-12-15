import ast
import inspect
import multiprocessing
import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from datetime import timedelta
from pathlib import Path

from wi.mailbox import AgentMailbox, MailboxError
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, RuntimeDenied, SessionAuthority


class TestCipher:
    def encrypt(self, value: bytes) -> bytes:
        return b'test-only:' + value[::-1]
    def decrypt(self, value: bytes) -> bytes:
        if not value.startswith(b'test-only:'):
            raise ValueError('invalid test ciphertext')
        return value[len(b'test-only:'):][::-1]


def _process_send_mailbox_message(database, barrier, results):
    """Independent interpreter: initialize its own authority and mailbox."""
    try:
        principals = [
            AgentPrincipal("researcher", "v1", ("research",), ("research",)),
            AgentPrincipal("reviewer", "v1", ("research",), ("review", "independent-review")),
        ]
        sessions = SessionAuthority(b"m" * 32, principals, database=database)
        token = sessions.issue("researcher")
        mailbox = AgentMailbox(database, sessions, encryption_provider=TestCipher())
        barrier.wait(timeout=15)
        result = mailbox.send(sender_token=token, recipient_id="reviewer",
            subject="Cross-process send", body="One committed message across processes.",
            idempotency_key="cross-process-idempotency", correlation_id="mission-process")
        results.put(("ok", result["message_id"]))
    except BaseException as exc:
        results.put(("error", repr(exc)))


def _crash_during_mailbox_write(database, message_id, changed):
    """Exit without commit/close while holding a SQLite write transaction."""
    db = sqlite3.connect(database, timeout=10)
    db.execute("BEGIN IMMEDIATE")
    db.execute("UPDATE agent_messages SET lease_until=? WHERE message_id=?",
        ("2000-01-01T00:00:00+00:00", message_id))
    changed.set()
    os._exit(0)


class AgentMailboxTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite3"
        principals = [
            AgentPrincipal("researcher", "v1", ("research",), ("research",)),
            AgentPrincipal("reviewer", "v1", ("research",), ("review", "independent-review")),
            AgentPrincipal("finance", "v1", ("finance",), ("accounting",)),
        ]
        self.sessions = SessionAuthority(b"m" * 32, principals, database=self.database)
        self.tokens = {p.agent_id: self.sessions.issue(p.agent_id) for p in principals}
        self.owner_sessions=OwnerSessionAuthority(b"mailbox-owner-auth-secret-32-bytes",
            self.database,owner_id="FGT",ttl_seconds=300)
        self.owner_token=self.owner_sessions.issue()
        self.mailbox = AgentMailbox(self.database, self.sessions, encryption_provider=TestCipher(), owner_id="FGT")

    def send(self, key="m-1", ttl_seconds=86400):
        return self.mailbox.send(
            sender_token=self.tokens["researcher"], recipient_id="reviewer",
            subject="Review source set", body="Please independently check these claims.",
            idempotency_key=key, correlation_id="mission-42", ttl_seconds=ttl_seconds,
        )

    def test_all_mailbox_connection_scopes_close_deterministically(self):
        import wi.mailbox as mailbox_module

        tree = ast.parse(inspect.getsource(mailbox_module.AgentMailbox))
        direct_contexts = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.With, ast.AsyncWith)):
                for item in node.items:
                    expression = item.context_expr
                    if (isinstance(expression, ast.Call)
                            and isinstance(expression.func, ast.Attribute)
                            and isinstance(expression.func.value, ast.Name)
                            and expression.func.value.id == "self"
                            and expression.func.attr == "_connect"):
                        direct_contexts.append(node.lineno)
        self.assertEqual(direct_contexts, [],
            "Mailbox methods must use the closing _connection() context manager")

    def test_all_public_mailbox_authorization_is_bound_to_the_data_transaction(self):
        import wi.mailbox as mailbox_module

        tree = ast.parse(inspect.getsource(mailbox_module.AgentMailbox))
        protected_methods = {
            "send", "claim_next", "defer", "list_dead_letters", "close_uncertain",
            "acknowledge_read", "respond", "list_inbox", "list_outbox",
        }
        methods = {
            node.name: node for node in tree.body[0].body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        for method_name in protected_methods:
            calls = [
                node for node in ast.walk(methods[method_name])
                if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "self"
                and node.func.attr == "_principal"
            ]
            self.assertTrue(calls, f"{method_name} must authenticate its principal")
            self.assertTrue(
                any(any(keyword.arg == "_connection" for keyword in call.keywords)
                    for call in calls),
                f"{method_name} must revalidate inside its protected database transaction",
            )

        principal_helper = methods["_principal"]
        verify_calls = [
            node for node in ast.walk(principal_helper)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "verify"
        ]
        self.assertEqual(len(verify_calls), 1)
        self.assertTrue(any(keyword.arg == "_connection" for keyword in verify_calls[0].keywords))

    def test_transactional_mailbox_verification_observes_active_sqlite_transaction(self):
        original_verify = self.sessions.verify
        observed = []

        def recording_verify(token, *, _connection=None):
            if _connection is not None:
                observed.append(_connection.in_transaction)
            return original_verify(token, _connection=_connection)

        with patch.object(self.sessions, "verify", side_effect=recording_verify):
            self.send("transaction-bound-auth")
            self.mailbox.list_inbox(recipient_token=self.tokens["reviewer"])
            self.mailbox.list_outbox(sender_token=self.tokens["researcher"])
            self.mailbox.list_dead_letters(recipient_token=self.tokens["reviewer"])

        self.assertEqual(observed, [True, True, True, True])

    def test_mailbox_rejects_session_authority_on_another_database(self):
        other_database = Path(self.temp.name) / "other-authority.sqlite3"
        other_sessions = SessionAuthority(b"n" * 32, [
            AgentPrincipal("researcher", "v1", ("research",), ("research",)),
        ], database=other_database)
        with self.assertRaisesRegex(ValueError, "canonical database"):
            AgentMailbox(self.database, other_sessions, encryption_provider=TestCipher())

    def test_authenticated_send_claim_read_and_reply(self):
        message = self.send()
        claimed = self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
        self.assertEqual(claimed["message_id"], message["message_id"])
        self.assertEqual(claimed["status"], "CLAIMED")
        read = self.mailbox.acknowledge_read(
            recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
            claim_generation=claimed["claim_generation"])
        self.assertEqual(read["status"], "READ")
        response = self.mailbox.respond(
            recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
            subject="Review complete", body="Two primary sources corroborate the claim.",
            idempotency_key="reply-1", claim_generation=claimed["claim_generation"],
        )
        self.assertEqual(response["recipient_id"], "researcher")
        self.assertEqual(response["response_to"], message["message_id"])
        self.assertEqual(response["correlation_id"], "mission-42")
        self.assertEqual(self.mailbox.list_inbox(recipient_token=self.tokens["researcher"])[0]["message_id"],
                         response["message_id"])

    def test_send_is_idempotent_across_different_clock_times(self):
        first = self.send("stable-key")
        replay = self.send("stable-key")
        self.assertEqual(first["message_id"], replay["message_id"])
        with self.assertRaises(MailboxError):
            self.mailbox.send(
                sender_token=self.tokens["researcher"], recipient_id="reviewer",
                subject="Different content", body="Not the same request.",
                idempotency_key="stable-key", correlation_id="mission-42",
            )

    def test_response_retry_is_idempotent_after_original_is_answered(self):
        message = self.send()
        claimed = self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
        first = self.mailbox.respond(
            recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
            subject="Done", body="Reviewed.", idempotency_key="reply-stable",
            claim_generation=claimed["claim_generation"],
        )
        replay = self.mailbox.respond(
            recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
            subject="Done", body="Reviewed.", idempotency_key="reply-stable",
            claim_generation=claimed["claim_generation"],
        )
        self.assertEqual(first["message_id"], replay["message_id"])
        with sqlite3.connect(self.database) as db:
            response_count = db.execute(
                "SELECT COUNT(*) FROM agent_messages WHERE response_to=?",
                (message["message_id"],)).fetchone()[0]
            sent_events = db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE message_id=? AND event_type='MESSAGE_RESPONSE_SENT'""",
                (first["message_id"],)).fetchone()[0]
            answered_events = db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE message_id=? AND event_type='MESSAGE_ANSWERED'""",
                (message["message_id"],)).fetchone()[0]
        self.assertEqual(response_count, 1)
        self.assertEqual(sent_events, 1)
        self.assertEqual(answered_events, 1)
        with self.assertRaises(MailboxError):
            self.mailbox.respond(recipient_token=self.tokens["reviewer"],
                message_id=message["message_id"],subject="Different",body="Conflicting payload",
                idempotency_key="reply-stable",claim_generation=claimed["claim_generation"])

    def test_cross_department_and_wrong_recipient_access_are_denied(self):
        with self.assertRaises(RuntimeDenied):
            self.mailbox.send(
                sender_token=self.tokens["researcher"], recipient_id="finance",
                subject="Private", body="No shared compartment.",
                idempotency_key="cross-department",
            )
        message = self.send()
        self.assertIsNone(self.mailbox.claim_next(recipient_token=self.tokens["finance"]))
        with self.assertRaises(RuntimeDenied):
            self.mailbox.acknowledge_read(
                recipient_token=self.tokens["finance"], message_id=message["message_id"],
                claim_generation=1)

    def test_expired_messages_are_not_claimed(self):
        message = self.send()
        with sqlite3.connect(self.database) as db:
            db.execute("DROP TRIGGER prevent_agent_message_payload_update")
            db.execute("UPDATE agent_messages SET expires_at='2000-01-01T00:00:00+00:00' WHERE message_id=?",
                       (message["message_id"],))
        self.assertIsNone(self.mailbox.claim_next(recipient_token=self.tokens["reviewer"]))
        with sqlite3.connect(self.database) as db:
            status = db.execute("SELECT status FROM agent_messages WHERE message_id=?",
                                (message["message_id"],)).fetchone()[0]
        self.assertEqual(status, "EXPIRED")
        with sqlite3.connect(self.database) as db:
            event = db.execute(
                "SELECT event_type FROM agent_message_events WHERE message_id=? ORDER BY occurred_at DESC LIMIT 1",
                (message["message_id"],),
            ).fetchone()
        self.assertEqual(event[0], "MESSAGE_EXPIRED")

    def test_claim_lease_can_be_recovered_after_expiry(self):
        message = self.send()
        first = self.mailbox.claim_next(recipient_token=self.tokens["reviewer"], lease_seconds=15)
        self.assertEqual(first["claim_count"], 1)
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET lease_until='2000-01-01T00:00:00+00:00' WHERE message_id=?",
                       (message["message_id"],))
        second = self.mailbox.claim_next(recipient_token=self.tokens["reviewer"], lease_seconds=15)
        self.assertEqual(second["claim_count"], 2)
        self.assertEqual(second["status"], "CLAIMED")

    def test_stale_claim_generation_cannot_respond_or_defer_after_reclaim(self):
        message=self.send("fenced-claim")
        first=self.mailbox.claim_next(recipient_token=self.tokens["reviewer"],lease_seconds=15)
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET lease_until='2000-01-01T00:00:00+00:00' WHERE message_id=?",
                (message["message_id"],))
        second=self.mailbox.claim_next(recipient_token=self.tokens["reviewer"],lease_seconds=120)
        self.assertGreater(second["claim_generation"],first["claim_generation"])
        with self.assertRaises(MailboxError):
            self.mailbox.respond(recipient_token=self.tokens["reviewer"],message_id=message["message_id"],
                subject="Stale",body="Old worker",idempotency_key="stale-reply",
                claim_generation=first["claim_generation"])
        with self.assertRaises(MailboxError):
            self.mailbox.defer(recipient_token=self.tokens["reviewer"],message_id=message["message_id"],
                claim_generation=first["claim_generation"],reason_code="StaleWorker")
        response=self.mailbox.respond(recipient_token=self.tokens["reviewer"],message_id=message["message_id"],
            subject="Current",body="Latest lease owner",idempotency_key="current-reply",
            claim_generation=second["claim_generation"])
        self.assertEqual(response["response_to"],message["message_id"])
        with sqlite3.connect(self.database) as db:
            status=db.execute("SELECT status FROM agent_messages WHERE message_id=?",
                (message["message_id"],)).fetchone()[0]
        self.assertEqual(status,"ANSWERED")

    def test_defer_rotates_claim_generation_before_retry_window(self):
        message=self.send("fence-defer")
        first=self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
        deferred=self.mailbox.defer(recipient_token=self.tokens["reviewer"],message_id=message["message_id"],
            claim_generation=first["claim_generation"],reason_code="Transient")
        self.assertEqual(deferred["status"],"RETRY_SCHEDULED")
        with self.assertRaises(MailboxError):
            self.mailbox.respond(recipient_token=self.tokens["reviewer"],message_id=message["message_id"],
                subject="Late",body="Should be fenced",idempotency_key="late-reply",
                claim_generation=first["claim_generation"])

    def test_mailbox_events_are_append_only_and_exclude_message_body(self):
        message = self.send()
        self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
        with sqlite3.connect(self.database) as db:
            events = db.execute(
                "SELECT event_type,payload_sha256 FROM agent_message_events WHERE message_id=? ORDER BY occurred_at",
                (message["message_id"],),
            ).fetchall()
            columns = {row[1] for row in db.execute("PRAGMA table_info(agent_message_events)")}
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM agent_message_events WHERE message_id=?", (message["message_id"],))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE agent_messages SET body='tampered' WHERE message_id=?",
                           (message["message_id"],))
        self.assertEqual([row[0] for row in events], ["MESSAGE_SENT", "MESSAGE_CLAIMED"])
        self.assertNotIn("body", columns)
        self.assertTrue(all(len(row[1]) == 64 for row in events))


    def test_message_payload_is_encrypted_at_rest_and_outbox_is_queryable(self):
        message = self.send()
        with sqlite3.connect(self.database) as db:
            subject, body, encrypted = db.execute(
                'SELECT subject,body,payload_encrypted FROM agent_messages WHERE message_id=?',
                (message['message_id'],)).fetchone()
        self.assertEqual(subject, '[ENCRYPTED]')
        self.assertEqual(encrypted, 1)
        self.assertNotIn('Please independently check', body)
        outbox = self.mailbox.list_outbox(sender_token=self.tokens['researcher'])
        self.assertEqual(outbox[0]['message_id'], message['message_id'])
        self.assertEqual(outbox[0]['body'], 'Please independently check these claims.')

    def test_mailbox_fails_closed_without_encryption_provider(self):
        unprotected = AgentMailbox(self.database, self.sessions)
        with self.assertRaises(MailboxError):
            unprotected.send(sender_token=self.tokens['researcher'], recipient_id='reviewer',
                subject='No plaintext', body='must not be stored', idempotency_key='no-provider')

    def test_persistent_sender_rate_limit_applies_to_sends(self):
        limited = AgentMailbox(self.database, self.sessions, encryption_provider=TestCipher(),
                               per_minute_limit=1, per_day_limit=10)
        limited.send(sender_token=self.tokens['researcher'], recipient_id='reviewer',
            subject='First', body='one', idempotency_key='rate-1')
        with self.assertRaises(MailboxError):
            limited.send(sender_token=self.tokens['researcher'], recipient_id='reviewer',
                subject='Second', body='two', idempotency_key='rate-2')


    def test_retention_sweep_erases_expired_payload_once(self):
        from datetime import datetime, timedelta, timezone
        message = self.send('retention-1')
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET status='EXPIRED' WHERE message_id=?",
                       (message['message_id'],))
        future = datetime.now(timezone.utc) + timedelta(days=8)
        self.assertEqual(self.mailbox.retention_sweep_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,now=future), 1)
        self.assertEqual(self.mailbox.retention_sweep_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token,now=future), 0)
        with sqlite3.connect(self.database) as db:
            subject, body, erased = db.execute(
                'SELECT subject,body,payload_erased_at FROM agent_messages WHERE message_id=?',
                (message['message_id'],)).fetchone()
        self.assertEqual((subject, body), ('[ERASED]', ''))
        self.assertIsNotNone(erased)

    def test_owner_outbox_requires_canonical_owner_and_returns_auditable_messages(self):
        message = self.send('owner-outbox')
        with self.assertRaises(RuntimeDenied):
            self.mailbox.list_owner_outbox(owner_id='not-owner')
        owner_mail = AgentMailbox(self.database, self.sessions, encryption_provider=TestCipher(), owner_id='FGT')
        result = owner_mail.list_owner_outbox_authenticated(owner_sessions=self.owner_sessions,owner_session=self.owner_token)
        self.assertEqual(result[0]['message_id'], message['message_id'])
    def test_retention_trigger_rejects_erasure_before_expiry(self):
        message = self.send('retention-guard')
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE agent_messages SET subject='[ERASED]',body='',payload_erased_at='2099-01-01T00:00:00+00:00' WHERE message_id=?",
                           (message['message_id'],))
    def test_delivery_retry_uses_bounded_backoff_and_dead_letters_after_attempt_limit(self):
        from wi.mailbox import _utc_now
        message = self.send('retry-policy')
        first = self.mailbox.claim_next(recipient_token=self.tokens['reviewer'])
        deferred = AgentMailbox(self.database,self.sessions,encryption_provider=TestCipher(),
            max_delivery_attempts=2).defer(recipient_token=self.tokens['reviewer'],
            message_id=message['message_id'],claim_generation=first['claim_generation'],
            reason_code='ProviderUnavailable')
        self.assertEqual(deferred['status'],'RETRY_SCHEDULED')
        self.assertGreaterEqual(deferred['backoff_seconds'],7)
        self.assertLessEqual(deferred['backoff_seconds'],22)
        later = _utc_now() + timedelta(seconds=deferred['backoff_seconds'] + 1)
        with patch('wi.mailbox._utc_now',return_value=later):
            second = self.mailbox.claim_next(recipient_token=self.tokens['reviewer'])
            self.assertEqual(second['claim_count'],2)
            terminal = AgentMailbox(self.database,self.sessions,encryption_provider=TestCipher(),
                max_delivery_attempts=2).defer(recipient_token=self.tokens['reviewer'],
                message_id=message['message_id'],claim_generation=second['claim_generation'],
                reason_code='ProviderUnavailable')
        self.assertEqual(terminal['status'],'DEAD_LETTERED')
        with sqlite3.connect(self.database) as db:
            status=db.execute('SELECT status FROM agent_messages WHERE message_id=?',
                (message['message_id'],)).fetchone()[0]
            events=[row[0] for row in db.execute('SELECT event_type FROM agent_message_events WHERE message_id=?',
                (message['message_id'],)).fetchall()]
        self.assertEqual(status,'EXPIRED')
        self.assertIn('MESSAGE_RETRY_SCHEDULED',events)
        self.assertIn('MESSAGE_DEAD_LETTERED',events)
    def test_invalid_status_transition_is_rejected_by_database(self):
        message = self.send()
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "UPDATE agent_messages SET status='ANSWERED' WHERE message_id=?",
                    (message["message_id"],),
                )

    def test_invalid_session_and_unbounded_inputs_fail_closed(self):
        with self.assertRaises(RuntimeDenied):
            self.mailbox.claim_next(recipient_token="invalid")
        with self.assertRaises(MailboxError):
            self.mailbox.send(
                sender_token=self.tokens["researcher"], recipient_id="reviewer",
                subject="x" * 161, body="body", idempotency_key="bad-subject",
            )
        with self.assertRaises(MailboxError):
            self.mailbox.send(
                sender_token=self.tokens["researcher"], recipient_id="reviewer",
                subject="subject", body="body", idempotency_key="bad-ttl", ttl_seconds=10,
            )


    def test_owner_retention_preview_is_read_only_and_bounded(self):
        from datetime import datetime, timezone
        from unittest.mock import patch
        with patch("wi.mailbox._utc_now",return_value=datetime(2020,1,1,tzinfo=timezone.utc)):
            sent=self.send("retention-preview")
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET status='EXPIRED' WHERE message_id=?",
                       (sent["message_id"],))
        from datetime import datetime, timezone
        preview=self.mailbox.retention_preview_authenticated(owner_sessions=self.owner_sessions,
            owner_session=self.owner_token,now=datetime(2026,11,25,tzinfo=timezone.utc),limit=1)
        self.assertEqual(preview["payloads_eligible"],1)
        self.assertEqual(preview["payloads_in_next_batch"],1)
        self.assertTrue(preview["read_only"])
        self.assertFalse(preview["erasure_performed"])
        with sqlite3.connect(self.database) as db:
            row=db.execute("SELECT body,payload_erased_at FROM agent_messages WHERE message_id=?",
                           (sent["message_id"],)).fetchone()
        self.assertTrue(row[0])
        self.assertIsNone(row[1])
        with self.assertRaises(PermissionError):
            self.mailbox.retention_preview(owner_id="not-owner")

    def _create_task(self, task_id="task-1"):
        from wi.ledger import EventLedger
        from wi.missions import MissionStore
        from wi.scheduler import TaskScheduler
        ledger=EventLedger(self.database)
        missions=MissionStore(self.database,ledger,owner_id="FGT")
        missions.create(mission_id="m-task",title="Research task",department="research",
            acceptance=["primary source"],owner_approval_required=False,created_by="FGT")
        missions.transition("m-task","PLANNED",actor_id="FGT")
        missions.transition("m-task","QUEUED",actor_id="FGT")
        scheduler=TaskScheduler(self.database,ledger,missions,owner_id="FGT")
        return scheduler.enqueue(task_id=task_id,mission_id="m-task",title="Verify evidence",
            department="research",assigned_agent_id="researcher",required_skill="research",
            payload={"objective":"Verify the source","compartment":"RESEARCH","risk_level":"R1","data_class":"PUBLIC"},actor_id="FGT",actor_version="owner")

    def test_task_linked_exact_idempotent_replay_survives_task_completion(self):
        self._create_task("task-replay-completed")
        args=dict(sender_token=self.tokens["researcher"],recipient_id="reviewer",
            subject="Task status update",body="The evidence package is ready.",
            idempotency_key="task-completed-replay",task_id="task-replay-completed")
        original=self.mailbox.send(**args)
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET status='COMPLETED' WHERE task_id=?",
                ("task-replay-completed",))
        replay=self.mailbox.send(**args)
        self.assertEqual(replay["message_id"],original["message_id"])
        self.assertEqual(replay["correlation_id"],"wi-task:task-replay-completed")
        with sqlite3.connect(self.database) as db:
            count=db.execute("""SELECT COUNT(*) FROM agent_messages
                WHERE sender_id='researcher' AND idempotency_key='task-completed-replay'""").fetchone()[0]
            events=db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE message_id=? AND event_type='MESSAGE_SENT'""",
                (original["message_id"],)).fetchone()[0]
        self.assertEqual(count,1)
        self.assertEqual(events,1)
        with self.assertRaises(MailboxError):
            self.mailbox.send(**(args | {"body":"Changed payload"}))
        with self.assertRaises(MailboxError):
            self.mailbox.send(**(args | {"idempotency_key":"new-message-after-completion"}))

    def test_task_linked_replay_still_requires_current_task_participation(self):
        self._create_task("task-replay-scope")
        args=dict(sender_token=self.tokens["researcher"],recipient_id="reviewer",
            subject="Task status update",body="The evidence package is ready.",
            idempotency_key="task-replay-scope-key",task_id="task-replay-scope")
        original=self.mailbox.send(**args)
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE task_queue SET assigned_agent_id='finance' WHERE task_id=?",
                ("task-replay-scope",))
        with self.assertRaises(RuntimeDenied):
            self.mailbox.send(**args)

    def test_task_linked_message_validates_durable_task_and_correlates_reply(self):
        self._create_task()
        message=self.mailbox.send(sender_token=self.tokens["researcher"],recipient_id="reviewer",
            subject="Task review",body="Please inspect the evidence.",idempotency_key="task-message-1",
            task_id="task-1")
        self.assertEqual(message["correlation_id"],"wi-task:task-1")
        claimed=self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
        response=self.mailbox.respond(recipient_token=self.tokens["reviewer"],
            message_id=claimed["message_id"],subject="Review findings",body="Evidence checked.",
            idempotency_key="task-reply-1",claim_generation=claimed["claim_generation"])
        self.assertEqual(response["correlation_id"],"wi-task:task-1")

    def test_task_linked_message_rejects_unknown_task_and_unqualified_recipient(self):
        self._create_task("task-existing")
        with self.assertRaises(MailboxError):
            self.mailbox.send(sender_token=self.tokens["researcher"],recipient_id="reviewer",
                subject="Unknown task",body="No task record.",idempotency_key="unknown-task",
                task_id="missing-task")
        with self.assertRaises(RuntimeDenied):
            self.mailbox.send(sender_token=self.tokens["researcher"],recipient_id="finance",
                subject="Out of scope",body="No finance task grant.",idempotency_key="wrong-recipient",
                task_id="task-existing")


    def test_reserved_task_correlation_cannot_be_forged_without_task_id(self):
        with self.assertRaises(MailboxError):
            self.mailbox.send(sender_token=self.tokens["researcher"],recipient_id="reviewer",
                subject="Forged task scope",body="No validated task link.",
                idempotency_key="forged-task-correlation",correlation_id="wi-task:task-1")


    def test_owner_mailbox_retention_and_oversight_are_transaction_authenticated(self):
        from datetime import datetime,timezone
        from unittest.mock import patch
        expired_now=datetime(2020,1,3,tzinfo=timezone.utc)
        with patch("wi.mailbox._utc_now",return_value=datetime(2020,1,1,tzinfo=timezone.utc)):
            message=self.send("owner-retention-auth")
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET status='EXPIRED' WHERE message_id=?",
                (message["message_id"],))
        original=self.owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.owner_sessions.verify=verify_in_transaction
        self.mailbox.retention_preview_authenticated(owner_sessions=self.owner_sessions,
            owner_session=self.owner_token,now=expired_now)
        self.mailbox.list_owner_outbox_authenticated(owner_sessions=self.owner_sessions,
            owner_session=self.owner_token)
        revoked=self.owner_sessions.issue()
        original(revoked)
        self.owner_sessions.revoke(revoked)
        with self.assertRaises(RuntimeDenied):
            self.mailbox.retention_sweep_authenticated(owner_sessions=self.owner_sessions,
                owner_session=revoked,now=expired_now)
        with sqlite3.connect(self.database) as db:
            erased=db.execute("SELECT payload_erased_at FROM agent_messages WHERE message_id=?",
                (message["message_id"],)).fetchone()[0]
        self.assertIsNone(erased)
        self.mailbox.retention_sweep_authenticated(owner_sessions=self.owner_sessions,
            owner_session=self.owner_token,now=expired_now)
        self.assertEqual(observed,[True]*5)


    def test_uncertainty_quarantine_cannot_override_elapsed_message_ttl(self):
        from datetime import timedelta
        from wi.mailbox import _utc_now
        message = self.mailbox.send(sender_token=self.tokens["researcher"],
            recipient_id="reviewer", subject="Short TTL", body="TTL boundary",
            idempotency_key="uncertain-after-ttl", ttl_seconds=60)
        claim = self.mailbox.claim_next(recipient_token=self.tokens["reviewer"], lease_seconds=900)
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET lease_until='2099-01-01T00:00:00+00:00' WHERE message_id=?",
                (message["message_id"],))
        expired_now = _utc_now() + timedelta(seconds=61)
        with patch("wi.mailbox._utc_now", return_value=expired_now):
            with self.assertRaisesRegex(MailboxError, "TTL has expired"):
                self.mailbox.close_uncertain(recipient_token=self.tokens["reviewer"],
                    message_id=message["message_id"],claim_generation=claim["claim_generation"],
                    reason_code="ProviderTimeout")
        with sqlite3.connect(self.database) as db:
            status = db.execute("SELECT status FROM agent_messages WHERE message_id=?",
                (message["message_id"],)).fetchone()[0]
            uncertain_events = db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE message_id=? AND event_type='MESSAGE_REPLY_UNCERTAIN'""",
                (message["message_id"],)).fetchone()[0]
        self.assertEqual(status, "CLAIMED")
        self.assertEqual(uncertain_events, 0)
        with patch("wi.mailbox._utc_now", return_value=expired_now):
            self.assertIsNone(self.mailbox.claim_next(recipient_token=self.tokens["reviewer"]))
        with sqlite3.connect(self.database) as db:
            status, event = db.execute("""SELECT status,(SELECT event_type FROM agent_message_events
                WHERE message_id=? ORDER BY occurred_at DESC,event_id DESC LIMIT 1)
                FROM agent_messages WHERE message_id=?""",
                (message["message_id"], message["message_id"])).fetchone()
        self.assertEqual(status, "EXPIRED")
        self.assertEqual(event, "MESSAGE_EXPIRED")

    def test_owner_event_history_uses_append_order_when_timestamps_collide(self):
        from datetime import datetime, timezone
        message = self.send("event-order")
        fixed = datetime(2026, 12, 3, 12, 0, 0, tzinfo=timezone.utc)
        with patch("wi.mailbox._utc_now", return_value=fixed):
            claimed = self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
            self.mailbox.acknowledge_read(recipient_token=self.tokens["reviewer"],
                message_id=message["message_id"],claim_generation=claimed["claim_generation"])
        item = next(row for row in self.mailbox.list_owner_outbox_authenticated(
            owner_sessions=self.owner_sessions,owner_session=self.owner_token)
            if row["message_id"] == message["message_id"])
        self.assertEqual([event["event_type"] for event in item["events"]],
            ["MESSAGE_SENT","MESSAGE_CLAIMED","MESSAGE_READ"])
        self.assertEqual(item["events"][1]["occurred_at"],item["events"][2]["occurred_at"])

    def test_owner_oversight_exposes_uncertainty_and_retention_waits_for_ttl(self):
        from datetime import datetime, timedelta, timezone
        message = self.send("uncertain-owner-oversight")
        claim = self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
        closed = self.mailbox.close_uncertain(
            recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
            claim_generation=claim["claim_generation"], reason_code="ProviderTimeout")
        self.assertEqual(closed["status"], "UNCERTAIN")
        oversight = self.mailbox.list_owner_outbox_authenticated(
            owner_sessions=self.owner_sessions, owner_session=self.owner_token)
        item = next(row for row in oversight if row["message_id"] == message["message_id"])
        self.assertIn("MESSAGE_REPLY_UNCERTAIN", [event["event_type"] for event in item["events"]])
        expires_at = datetime.fromisoformat(message["expires_at"])
        before_ttl = self.mailbox.retention_preview_authenticated(
            owner_sessions=self.owner_sessions, owner_session=self.owner_token,
            now=expires_at - timedelta(seconds=1))
        self.assertEqual(before_ttl["payloads_eligible_by_ttl"], 0)
        self.assertEqual(before_ttl["uncertain_quarantine_total"], 1)
        self.assertEqual(before_ttl["uncertain_quarantine_waiting_for_ttl"], 1)
        self.assertEqual(self.mailbox.retention_sweep_authenticated(
            owner_sessions=self.owner_sessions, owner_session=self.owner_token,
            now=expires_at - timedelta(seconds=1)), 0)
        after_ttl = self.mailbox.retention_preview_authenticated(
            owner_sessions=self.owner_sessions, owner_session=self.owner_token,
            now=expires_at + timedelta(seconds=1))
        self.assertEqual(after_ttl["payloads_eligible_by_ttl"], 1)
        self.assertEqual(after_ttl["uncertain_quarantine_total"], 1)
        self.assertEqual(self.mailbox.retention_sweep_authenticated(
            owner_sessions=self.owner_sessions, owner_session=self.owner_token,
            now=expires_at + timedelta(seconds=1)), 1)
        final_item = next(row for row in self.mailbox.list_owner_outbox_authenticated(
            owner_sessions=self.owner_sessions, owner_session=self.owner_token)
            if row["message_id"] == message["message_id"])
        self.assertTrue(final_item["payload_erased_at"])
        self.assertIn("MESSAGE_REPLY_UNCERTAIN", [event["event_type"] for event in final_item["events"]])

    def test_legacy_schema_backfills_claim_generation_from_claim_count(self):
        legacy_db = Path(self.temp.name) / "legacy.sqlite3"
        legacy_sessions = SessionAuthority(b"l" * 32, [
            AgentPrincipal("legacy-sender", "v1", ("research",), ("research",)),
            AgentPrincipal("legacy-recipient", "v1", ("research",), ("review",)),
        ], database=legacy_db)
        with sqlite3.connect(legacy_db) as db:
            db.execute("""
                CREATE TABLE agent_messages (
                    message_id TEXT PRIMARY KEY, sender_id TEXT NOT NULL,
                    recipient_id TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL,
                    correlation_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('QUEUED','CLAIMED','READ','ANSWERED','EXPIRED')),
                    created_at TEXT NOT NULL, expires_at TEXT NOT NULL, lease_until TEXT,
                    claim_count INTEGER NOT NULL DEFAULT 0,
                    response_to TEXT UNIQUE REFERENCES agent_messages(message_id),
                    payload_encrypted INTEGER NOT NULL DEFAULT 0, payload_erased_at TEXT,
                    UNIQUE(sender_id,idempotency_key)
                )
            """)
            db.execute("""INSERT INTO agent_messages
                (message_id,sender_id,recipient_id,subject,body,correlation_id,idempotency_key,
                 payload_sha256,status,created_at,expires_at,lease_until,claim_count,payload_encrypted)
                VALUES ('legacy-message','legacy-sender','legacy-recipient','[ENCRYPTED]',
                 'ciphertext','legacy-correlation','legacy-key',?,'EXPIRED',
                 '2026-01-01T00:00:00+00:00','2026-01-02T00:00:00+00:00',NULL,3,1)""",
                ("a" * 64,))
        AgentMailbox(legacy_db, legacy_sessions, encryption_provider=TestCipher())
        with sqlite3.connect(legacy_db) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(agent_messages)")}
            generation = db.execute(
                "SELECT claim_generation FROM agent_messages WHERE message_id='legacy-message'"
            ).fetchone()[0]
        self.assertIn("claim_generation", columns)
        self.assertEqual(generation, 3)
        AgentMailbox(legacy_db, legacy_sessions, encryption_provider=TestCipher())
        with sqlite3.connect(legacy_db) as db:
            self.assertEqual(db.execute(
                "SELECT claim_generation FROM agent_messages WHERE message_id='legacy-message'"
            ).fetchone()[0], 3)

    def test_concurrent_idempotent_sends_across_independent_instances(self):
        second=AgentMailbox(self.database,self.sessions,encryption_provider=TestCipher())
        barrier=Barrier(2)
        args=dict(sender_token=self.tokens["researcher"],recipient_id="reviewer",
            subject="Concurrent send",body="Exactly one durable message.",
            idempotency_key="concurrent-send-key",correlation_id="mission-concurrent")
        def submit(mailbox):
            barrier.wait(timeout=5)
            return mailbox.send(**args)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(submit,mailbox) for mailbox in (self.mailbox,second)]
            results=[future.result(timeout=15) for future in futures]
        self.assertEqual(results[0]["message_id"],results[1]["message_id"])
        with sqlite3.connect(self.database) as db:
            messages=db.execute("""SELECT COUNT(*) FROM agent_messages
                WHERE sender_id='researcher' AND idempotency_key='concurrent-send-key'""").fetchone()[0]
            sent_events=db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE event_type='MESSAGE_SENT' AND message_id=?""",
                (results[0]["message_id"],)).fetchone()[0]
            rate_events=db.execute("""SELECT COUNT(*) FROM agent_mailbox_rate_events
                WHERE sender_id='researcher'""").fetchone()[0]
        self.assertEqual(messages,1)
        self.assertEqual(sent_events,1)
        self.assertEqual(rate_events,1)

    def test_concurrent_same_response_key_across_independent_instances(self):
        message=self.send("concurrent-response-original")
        claim=self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
        second=AgentMailbox(self.database,self.sessions,encryption_provider=TestCipher())
        barrier=Barrier(2)
        args=dict(recipient_token=self.tokens["reviewer"],message_id=message["message_id"],
            subject="Concurrent response",body="One immutable response.",
            idempotency_key="concurrent-response-key",claim_generation=claim["claim_generation"])
        def submit(mailbox):
            barrier.wait(timeout=5)
            return mailbox.respond(**args)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(submit,mailbox) for mailbox in (self.mailbox,second)]
            results=[future.result(timeout=15) for future in futures]
        self.assertEqual(results[0]["message_id"],results[1]["message_id"])
        with sqlite3.connect(self.database) as db:
            count=db.execute("SELECT COUNT(*) FROM agent_messages WHERE response_to=?",
                (message["message_id"],)).fetchone()[0]
            sent=db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE message_id=? AND event_type='MESSAGE_RESPONSE_SENT'""",
                (results[0]["message_id"],)).fetchone()[0]
            answered=db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE message_id=? AND event_type='MESSAGE_ANSWERED'""",
                (message["message_id"],)).fetchone()[0]
        self.assertEqual(count,1)
        self.assertEqual(sent,1)
        self.assertEqual(answered,1)

    def test_concurrent_different_response_keys_only_one_can_answer(self):
        message=self.send("concurrent-response-race")
        claim=self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
        second=AgentMailbox(self.database,self.sessions,encryption_provider=TestCipher())
        barrier=Barrier(2)
        def submit(mailbox,key):
            barrier.wait(timeout=5)
            try:
                return mailbox.respond(recipient_token=self.tokens["reviewer"],
                    message_id=message["message_id"],subject="Race",body="Single winner.",
                    idempotency_key=key,claim_generation=claim["claim_generation"])
            except MailboxError as exc:
                return exc
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(submit,self.mailbox,"race-response-a"),
                     pool.submit(submit,second,"race-response-b")]
            results=[future.result(timeout=15) for future in futures]
        successes=[result for result in results if isinstance(result,dict)]
        failures=[result for result in results if isinstance(result,MailboxError)]
        self.assertEqual(len(successes),1)
        self.assertEqual(len(failures),1)
        with sqlite3.connect(self.database) as db:
            count=db.execute("SELECT COUNT(*) FROM agent_messages WHERE response_to=?",
                (message["message_id"],)).fetchone()[0]
        self.assertEqual(count,1)

    def test_send_transaction_rolls_back_message_event_and_rate_event_on_failure(self):
        original=self.mailbox._record_event
        with patch.object(self.mailbox,"_record_event",side_effect=RuntimeError("injected event failure")):
            with self.assertRaises(RuntimeError):
                self.send("send-rollback")
        with sqlite3.connect(self.database) as db:
            messages=db.execute("SELECT COUNT(*) FROM agent_messages WHERE idempotency_key='send-rollback'").fetchone()[0]
            events=db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE event_type='MESSAGE_SENT'""").fetchone()[0]
            rates=db.execute("SELECT COUNT(*) FROM agent_mailbox_rate_events WHERE sender_id='researcher'").fetchone()[0]
        self.assertEqual(messages,0)
        self.assertEqual(events,0)
        self.assertEqual(rates,0)

    def test_response_transaction_rolls_back_insert_and_answer_transition_on_event_failure(self):
        message=self.send("response-rollback-original")
        claim=self.mailbox.claim_next(recipient_token=self.tokens["reviewer"])
        original=AgentMailbox._record_event
        calls={"count":0}
        def fail_second_event(db,**kwargs):
            calls["count"]+=1
            if calls["count"]==2:
                raise RuntimeError("injected second response event failure")
            return original(db,**kwargs)
        with patch.object(AgentMailbox,"_record_event",side_effect=fail_second_event):
            with self.assertRaises(RuntimeError):
                self.mailbox.respond(recipient_token=self.tokens["reviewer"],
                    message_id=message["message_id"],subject="Rollback",body="Must not partially commit.",
                    idempotency_key="response-rollback-key",claim_generation=claim["claim_generation"])
        with sqlite3.connect(self.database) as db:
            original_status=db.execute("SELECT status FROM agent_messages WHERE message_id=?",
                (message["message_id"],)).fetchone()[0]
            response_count=db.execute("SELECT COUNT(*) FROM agent_messages WHERE response_to=?",
                (message["message_id"],)).fetchone()[0]
            response_events=db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE event_type IN ('MESSAGE_RESPONSE_SENT','MESSAGE_ANSWERED')""").fetchone()[0]
            rates=db.execute("SELECT COUNT(*) FROM agent_mailbox_rate_events WHERE sender_id='reviewer'").fetchone()[0]
        self.assertEqual(original_status,"CLAIMED")
        self.assertEqual(response_count,0)
        self.assertEqual(response_events,0)
        self.assertEqual(rates,0)


    def test_concurrent_idempotent_sends_from_independent_processes(self):
        context = multiprocessing.get_context("spawn")
        barrier = context.Barrier(2)
        results = context.Queue()
        processes = [context.Process(target=_process_send_mailbox_message,
            args=(str(self.database), barrier, results)) for _ in range(2)]
        for process in processes:
            process.start()
        try:
            outcomes = [results.get(timeout=30) for _ in processes]
        finally:
            for process in processes:
                process.join(timeout=30)
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=5)
        self.assertTrue(all(process.exitcode == 0 for process in processes), outcomes)
        self.assertTrue(all(outcome[0] == "ok" for outcome in outcomes), outcomes)
        self.assertEqual(outcomes[0][1], outcomes[1][1])
        with sqlite3.connect(self.database) as db:
            messages = db.execute("""SELECT COUNT(*) FROM agent_messages
                WHERE sender_id='researcher' AND idempotency_key='cross-process-idempotency'""").fetchone()[0]
            events = db.execute("""SELECT COUNT(*) FROM agent_message_events
                WHERE message_id=? AND event_type='MESSAGE_SENT'""", (outcomes[0][1],)).fetchone()[0]
            rates = db.execute("""SELECT COUNT(*) FROM agent_mailbox_rate_events
                WHERE sender_id='researcher'""").fetchone()[0]
        self.assertEqual((messages, events, rates), (1, 1, 1))

    def test_abrupt_process_exit_rolls_back_uncommitted_mailbox_write(self):
        message = self.send("crash-rollback")
        claim = self.mailbox.claim_next(recipient_token=self.tokens["reviewer"], lease_seconds=120)
        with sqlite3.connect(self.database) as db:
            original_lease = db.execute("SELECT lease_until FROM agent_messages WHERE message_id=?",
                (message["message_id"],)).fetchone()[0]
        context = multiprocessing.get_context("spawn")
        changed = context.Event()
        process = context.Process(target=_crash_during_mailbox_write,
            args=(str(self.database), message["message_id"], changed))
        process.start()
        try:
            self.assertTrue(changed.wait(timeout=15), "child never entered its write transaction")
            process.join(timeout=15)
        finally:
            if process.is_alive():
                process.terminate()
                process.join(timeout=5)
        self.assertEqual(process.exitcode, 0)
        with sqlite3.connect(self.database) as db:
            status, lease = db.execute("SELECT status,lease_until FROM agent_messages WHERE message_id=?",
                (message["message_id"],)).fetchone()
        self.assertEqual(status, "CLAIMED")
        self.assertEqual(lease, original_lease)
        self.assertGreater(claim["claim_generation"], 0)

    def test_independent_mailbox_instances_share_claim_fencing(self):
        message = self.send("independent-connections")
        first_instance = self.mailbox
        second_instance = AgentMailbox(self.database, self.sessions, encryption_provider=TestCipher())
        first = first_instance.claim_next(recipient_token=self.tokens["reviewer"], lease_seconds=120)
        self.assertIsNone(second_instance.claim_next(recipient_token=self.tokens["reviewer"]))
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET lease_until='2000-01-01T00:00:00+00:00' WHERE message_id=?",
                       (message["message_id"],))
        second = second_instance.claim_next(recipient_token=self.tokens["reviewer"], lease_seconds=120)
        self.assertEqual(second["claim_generation"], first["claim_generation"] + 1)
        with self.assertRaises(MailboxError):
            first_instance.defer(recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
                claim_generation=first["claim_generation"], reason_code="StaleConnection")
        with self.assertRaises(MailboxError):
            first_instance.respond(recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
                subject="Stale", body="Old connection", idempotency_key="stale-connection-reply",
                claim_generation=first["claim_generation"])
        current = second_instance.respond(recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
            subject="Current", body="Current connection", idempotency_key="current-connection-reply",
            claim_generation=second["claim_generation"])
        self.assertEqual(current["response_to"], message["message_id"])

    def test_expired_lease_cannot_respond_or_defer_without_reclaim(self):
        message = self.send("expired-lease")
        claim = self.mailbox.claim_next(recipient_token=self.tokens["reviewer"], lease_seconds=120)
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET lease_until='2000-01-01T00:00:00+00:00' WHERE message_id=?",
                       (message["message_id"],))
        with self.assertRaises(MailboxError):
            self.mailbox.respond(recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
                subject="Too late", body="Expired lease", idempotency_key="expired-lease-reply",
                claim_generation=claim["claim_generation"])
        with self.assertRaises(MailboxError):
            self.mailbox.defer(recipient_token=self.tokens["reviewer"], message_id=message["message_id"],
                claim_generation=claim["claim_generation"], reason_code="ExpiredLease")
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT status,claim_generation FROM agent_messages WHERE message_id=?",
                             (message["message_id"],)).fetchone()
        self.assertEqual(row, ("CLAIMED", claim["claim_generation"]))

if __name__ == "__main__":
    unittest.main()
