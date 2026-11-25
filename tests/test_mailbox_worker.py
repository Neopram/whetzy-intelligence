import tempfile
import unittest
from pathlib import Path

from wi.mailbox import AgentMailbox
from wi.mailbox_worker import AgentMailboxWorker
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


if __name__=="__main__":
    unittest.main()
