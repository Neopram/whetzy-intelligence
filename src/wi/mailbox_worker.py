"""Explicit, one-message-at-a-time agent mailbox worker.

The worker never starts itself. A trusted host supplies session renewal and a
policy-gated response handler; mailbox content is passed as untrusted data.
"""
from __future__ import annotations
from typing import Any, Callable

class AgentMailboxWorker:
    def __init__(self, mailbox: Any, *, agent_id: str,
                 session_issuer: Callable[[str], str],
                 response_handler: Callable[..., dict[str, Any]]):
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("A registered agent identity is required")
        if not callable(session_issuer) or not callable(response_handler):
            raise ValueError("Trusted session issuer and response handler are required")
        self.mailbox=mailbox
        self.agent_id=agent_id
        self.session_issuer=session_issuer
        self.response_handler=response_handler

    def process_one(self) -> dict[str, Any] | None:
        """Claim one message, generate a bounded reply, and persist it idempotently."""
        token=self.session_issuer(self.agent_id)
        if not isinstance(token,str) or not token.strip():
            raise RuntimeError("Trusted host returned an invalid agent session")
        message=self.mailbox.claim_next(recipient_token=token)
        if message is None:
            return None
        if message.get("recipient_id")!=self.agent_id:
            raise RuntimeError("Mailbox returned a message for a different principal")
        try:
            generated=self.response_handler(session_token=token,message=message)
            if not isinstance(generated,dict):
                raise RuntimeError("Mailbox response handler returned an invalid result")
            subject=generated.get("subject")
            body=generated.get("body")
            if not isinstance(subject,str) or not subject.strip() or len(subject)>160:
                raise RuntimeError("Mailbox response subject violates policy")
            if not isinstance(body,str) or not body.strip() or len(body)>16000:
                raise RuntimeError("Mailbox response body violates policy")
            response=self.mailbox.respond(recipient_token=token,message_id=message["message_id"],
                subject=subject,body=body,idempotency_key="agent-reply:"+message["message_id"])
        except Exception as exc:
            deferred=self.mailbox.defer(recipient_token=token,message_id=message["message_id"],
                reason_code=type(exc).__name__[:64])
            return {"agent_id":self.agent_id,"message_id":message["message_id"],
                "status":deferred["status"],"retry_at":deferred.get("retry_at"),
                "backoff_seconds":deferred.get("backoff_seconds"),
                "claim_count":deferred.get("claim_count")}
        return {"agent_id":self.agent_id,"message_id":message["message_id"],
            "response_message_id":response["message_id"],"correlation_id":response["correlation_id"],
            "status":"ANSWERED","artifact_ref":generated.get("artifact_ref"),
            "artifact_hash":generated.get("artifact_hash")}
