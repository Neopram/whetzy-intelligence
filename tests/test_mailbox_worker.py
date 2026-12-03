import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.mailbox import AgentMailbox
from wi.mailbox_worker import AgentMailboxWorker, AgentMailboxProcessingSupervisor
from wi.runtime import AgentPrincipal, SessionAuthority


class TestCipher:
    def encrypt(self, value: bytes) -> bytes:
        return b'worker-test:' + value[::-1]
    def decrypt(self, value: bytes) -> bytes:
        if not value.startswith(b'worker-test:'):
            raise ValueError('invalid test ciphertext')
        return value[len(b'worker-test:'):][::-1]


class AgentMailboxWorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database=Path(self.temp.name)/"wi.sqlite3"
        principals=[
            AgentPrincipal("researcher","v1",("research",),("research",)),
            AgentPrincipal("reviewer","v1",("research",),("review",)),
        ]
        self.sessions=SessionAuthority(b"w"*32,principals,database=self.database)
        self.mailbox=AgentMailbox(self.database,self.sessions,encryption_provider=TestCipher())
        self.tokens={p.agent_id:self.sessions.issue(p.agent_id) for p in principals}
        self.mailbox.send(sender_token=self.tokens["researcher"],recipient_id="reviewer",
            subject="Independent review",body="Check the cited primary sources.",
            idempotency_key="request-1",correlation_id="mission-42")

    def test_processing_supervisor_is_dormant_bounded_and_stoppable(self):
        import threading
        import time
        class Lifecycle:
            def __init__(self):
                self.state="READY"
                self.managed_services=[]
                self.shutdown_event=threading.Event()
            def status(self):
                return {"state":self.state,"shutdown_requested":self.shutdown_event.is_set()}
            def attach_managed_service(self,service):
                self.managed_services.append(service)
        class CountingWorker(AgentMailboxWorker):
            def __init__(self,agent_id):
                self.agent_id=agent_id
                self.calls=0
            def process_one(self):
                self.calls+=1
                return {"status":"ANSWERED"}
        lifecycle=Lifecycle()
        first=CountingWorker("first")
        second=CountingWorker("second")
        service=AgentMailboxProcessingSupervisor(
            {"first":first,"second":second},lifecycle=lifecycle,
            poll_interval_seconds=1,max_messages_per_cycle=1)
        self.assertEqual(service.status()["state"],"PREPARED_NOT_STARTED")
        with self.assertRaisesRegex(RuntimeError,"attached"):
            service.start()
        lifecycle.attach_managed_service(service)
        started=service.start()
        self.assertIn(started["state"],{"STARTING","RUNNING"})
        deadline=time.monotonic()+3
        while service.status()["processed_messages"]<2 and time.monotonic()<deadline:
            time.sleep(0.02)
        status=service.status()
        self.assertGreaterEqual(status["processed_messages"],2)
        self.assertEqual(first.calls+second.calls,status["processed_messages"])
        service.stop()
        self.assertTrue(service.wait_stopped(timeout_seconds=2))
        self.assertEqual(service.status()["state"],"STOPPED")

    def test_processing_supervisor_rejects_non_ready_lifecycle(self):
        import threading
        class Lifecycle:
            managed_services=[]
            shutdown_event=threading.Event()
            def status(self):
                return {"state":"PREPARED_NOT_STARTED"}
        worker=AgentMailboxWorker(self.mailbox,agent_id="reviewer",
            session_issuer=self.sessions.issue,response_handler=lambda **_kwargs:{"subject":"ok","body":"ok"})
        service=AgentMailboxProcessingSupervisor({"reviewer":worker},lifecycle=Lifecycle())
        with self.assertRaisesRegex(RuntimeError,"READY"):
            service.start()

    def test_worker_claims_generates_and_persists_correlated_reply(self):
        issued=[]
        seen=[]
        def issue(agent):
            issued.append(agent)
            return self.sessions.issue(agent)
        def respond(*,session_token,message):
            _,principal=self.sessions.verify(session_token)
            self.assertEqual(principal.agent_id,"reviewer")
            seen.append(message["message_id"])
            return {"subject":"Re: Independent review","body":"The sources support the claim.",
                    "artifact_ref":"sha256:"+"a"*64,"artifact_hash":"a"*64}
        worker=AgentMailboxWorker(self.mailbox,agent_id="reviewer",
            session_issuer=issue,response_handler=respond)
        result=worker.process_one()
        self.assertEqual(result["status"],"ANSWERED")
        self.assertEqual(result["correlation_id"],"mission-42")
        self.assertEqual(issued,["reviewer"])
        self.assertEqual(len(seen),1)
        replies=self.mailbox.list_inbox(recipient_token=self.tokens["researcher"])
        self.assertEqual(len(replies),1)
        self.assertEqual(replies[0]["body"],"The sources support the claim.")
        self.assertEqual(replies[0]["response_to"],result["message_id"])

    def test_worker_does_not_mark_message_answered_when_handler_fails(self):
        def fail(**_kwargs):
            raise RuntimeError("provider unavailable")
        worker=AgentMailboxWorker(self.mailbox,agent_id="reviewer",
            session_issuer=self.sessions.issue,response_handler=fail)
        result=worker.process_one()
        self.assertEqual(result["status"],"RETRY_SCHEDULED")
        inbox=self.mailbox.list_inbox(recipient_token=self.tokens["reviewer"])
        self.assertEqual(inbox[0]["status"],"CLAIMED")
        self.assertEqual(self.mailbox.list_inbox(recipient_token=self.tokens["researcher"]), [])

    def test_worker_rejects_invalid_response_without_answering(self):
        worker=AgentMailboxWorker(self.mailbox,agent_id="reviewer",
            session_issuer=self.sessions.issue,
            response_handler=lambda **_kwargs:{"subject":"","body":"invalid"})
        result=worker.process_one()
        self.assertEqual(result["status"],"RETRY_SCHEDULED")
        inbox=self.mailbox.list_inbox(recipient_token=self.tokens["reviewer"])
        self.assertEqual(inbox[0]["status"],"CLAIMED")


    def test_supervisor_distinguishes_answered_messages_from_deferred_failures(self):
        import threading
        import time
        class Lifecycle:
            def __init__(self):
                self.managed_services=[]
                self.shutdown_event=threading.Event()
            def status(self):
                return {"state":"READY"}
            def attach_managed_service(self,service):
                self.managed_services.append(service)
        class DeferredWorker(AgentMailboxWorker):
            def __init__(self):
                self.agent_id="reviewer"
            def process_one(self):
                return {"status":"RETRY_SCHEDULED"}
        lifecycle=Lifecycle()
        service=AgentMailboxProcessingSupervisor({"reviewer":DeferredWorker()},
            lifecycle=lifecycle,poll_interval_seconds=1,max_messages_per_cycle=1)
        lifecycle.attach_managed_service(service)
        service.start()
        deadline=time.monotonic()+2
        while service.status()["attempted_messages"]<1 and time.monotonic()<deadline:
            time.sleep(0.01)
        service.stop()
        self.assertTrue(service.wait_stopped(timeout_seconds=2))
        status=service.status()
        self.assertEqual(status["attempted_messages"],1)
        self.assertEqual(status["processed_messages"],0)
        self.assertEqual(status["failed_messages"],1)
        self.assertEqual(status["error_count"],0)


    def test_worker_quarantines_provider_uncertainty_without_retrying(self):
        def uncertain(*_args, **_kwargs):
            self.sessions.revoke_session(self.tokens["reviewer"])
            error = RuntimeError("provider outcome may be uncertain")
            error.wi_mailbox_outcome_uncertain = True
            raise error
        worker=AgentMailboxWorker(self.mailbox,agent_id="reviewer",
            session_issuer=self.sessions.issue,response_handler=uncertain)
        result=worker.process_one()
        self.assertEqual(result["status"],"UNCERTAIN")
        self.assertEqual(result["message_status"],"EXPIRED")
        self.assertEqual(self.mailbox.list_inbox(recipient_token=self.tokens["researcher"]), [])
        with sqlite3.connect(self.database) as db:
            state=db.execute("SELECT status,lease_until FROM agent_messages WHERE recipient_id='reviewer'").fetchone()
            events=[row[0] for row in db.execute(
                "SELECT event_type FROM agent_message_events WHERE message_id=(SELECT message_id FROM agent_messages WHERE recipient_id='reviewer')"
            )]
        self.assertEqual(state,("EXPIRED",None))
        self.assertIn("MESSAGE_REPLY_UNCERTAIN",events)
        self.assertNotIn("MESSAGE_RETRY_SCHEDULED",events)

if __name__=="__main__":
    unittest.main()
