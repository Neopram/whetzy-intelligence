import unittest
from types import SimpleNamespace

from wi.mission_control import attach_runtime_host

from wi.owner_coordination_bridge import OwnerCoordinationBridge


class FakeCoordination:
    def __init__(self):
        self.messages=[{"message_id":"owner-msg-1","correlation_id":"owner-msg-1",
            "sender_id":"owner","recipient_id":"research-agent","priority":"HIGH",
            "subject":"Assess the opportunity","body":"Compare evidence and risks."}]
        self.tokens={"owner-token":{"actor_id":"owner","role":"OWNER"},
            "agent-token":{"actor_id":"research-agent","role":"AGENT","departments":["research"]}}
    def _principal(self,token):
        return self.tokens[token]
    def thread(self,*,token,correlation_id,limit):
        return [m for m in self.messages if m["correlation_id"]==correlation_id]
    def send(self,*,token,message_id,recipient_id,message_type,priority,subject,body,
             correlation_id,evidence_refs):
        if token!="agent-token" or recipient_id!="owner":
            raise PermissionError("agent identity not authorized")
        message={"message_id":message_id,"correlation_id":correlation_id,
            "sender_id":"research-agent","recipient_id":recipient_id,
            "message_type":message_type,"priority":priority,"subject":subject,
            "body":body,"evidence_refs":evidence_refs,"status":"UNREAD"}
        self.messages.append(message)
        return message


class FakeRuntime:
    def __init__(self): self.calls=[]
    def generate_mailbox_reply(self,*,session_token,message):
        self.calls.append((session_token,message))
        return {"subject":"Re: "+message["subject"],"body":"Evidence review completed.",
            "artifact_ref":"sha256:"+"a"*64,"artifact_hash":"a"*64}


class OwnerCoordinationBridgeTests(unittest.TestCase):
    def setUp(self):
        self.coordination=FakeCoordination()
        self.runtime=FakeRuntime()
        self.host={"runtime":self.runtime,"sessions":object(),
            "session_issuer":lambda agent:"agent-token","agent_ids":["research-agent"]}
        self.bridge=OwnerCoordinationBridge(coordination=self.coordination,
            runtime_host=self.host,owner_id="owner")

    def test_owner_message_gets_correlated_agent_reply(self):
        result=self.bridge.process_one(owner_token="owner-token",message_id="owner-msg-1")
        self.assertEqual(result["status"],"ANSWERED")
        reply=result["message"]
        self.assertEqual(reply["sender_id"],"research-agent")
        self.assertEqual(reply["recipient_id"],"owner")
        self.assertEqual(reply["correlation_id"],"owner-msg-1")
        self.assertEqual(reply["body"],"Evidence review completed.")
        self.assertEqual(result["artifact_hash"],"a"*64)
        self.assertEqual(len(self.runtime.calls),1)

    def test_reprocessing_returns_existing_reply_without_second_model_call(self):
        first=self.bridge.process_one(owner_token="owner-token",message_id="owner-msg-1")
        second=self.bridge.process_one(owner_token="owner-token",message_id="owner-msg-1")
        self.assertEqual(first["message"]["message_id"],second["message"]["message_id"])
        self.assertEqual(second["status"],"ALREADY_ANSWERED")
        self.assertEqual(len(self.runtime.calls),1)

    def test_non_owner_cannot_invoke_bridge(self):
        self.coordination.tokens["agent-token"]={"actor_id":"research-agent","role":"AGENT"}
        with self.assertRaises(PermissionError):
            self.bridge.process_one(owner_token="agent-token",message_id="owner-msg-1")

    def test_unknown_or_unenabled_recipient_is_rejected(self):
        self.coordination.messages[0]["recipient_id"]="unregistered"
        with self.assertRaises(RuntimeError):
            self.bridge.process_one(owner_token="owner-token",message_id="owner-msg-1")


    def test_explicit_host_attachment_enables_agent_identity_without_starting_workers(self):
        class Sessions:
            def verify(self,token):
                if token!="agent-token":
                    raise PermissionError("invalid agent token")
                return ("agent-token",SimpleNamespace(agent_id="research-agent",departments=("research",)))
        class Coordination:
            owner_id="owner"
            verify_token=None
        class Server:
            coordination=Coordination()
            def verify_principal(self,token):
                if token=="owner-token":
                    return {"actor_id":"owner","role":"OWNER"}
                raise PermissionError("not an Owner session")
        server=Server()
        host={"runtime":self.runtime,"sessions":Sessions(),
            "session_issuer":lambda agent:"agent-token","agent_ids":["research-agent"],
            "mailbox_workers":{},"model_adapters":[]}
        state=attach_runtime_host(server,host)
        self.assertEqual(state["status"],"PREPARED_NOT_STARTED")
        self.assertFalse(state["workers_started"])
        self.assertEqual(server.coordination.verify_token("agent-token")["role"],"AGENT")
        self.assertEqual(server.coordination.verify_token("owner-token")["role"],"OWNER")
        with self.assertRaises(PermissionError):
            server.coordination.verify_token("invalid-token")


    def test_unrelated_or_non_owner_message_is_rejected(self):
        self.coordination.messages[0]["sender_id"]="research-agent"
        with self.assertRaises(RuntimeError):
            self.bridge.process_one(owner_token="owner-token",message_id="owner-msg-1")


if __name__=="__main__":
    unittest.main()
