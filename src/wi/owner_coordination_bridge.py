"""Explicit Owner-to-agent bridge for Mission Control coordination messages.

No polling loop is started. An authenticated Owner must request processing of a
specific queued message, and the runtime host must have been attached by trusted
bootstrap code. Agent replies are sent under the agent's own runtime session.
"""
from __future__ import annotations
import hashlib
import sqlite3
import threading
from typing import Any

class OwnerCoordinationBridgeError(RuntimeError):
    pass

class OwnerCoordinationBridge:
    def __init__(self, *, coordination: Any, runtime_host: dict[str, Any], owner_id: str):
        required={"runtime","sessions","session_issuer","agent_ids"}
        if not isinstance(runtime_host,dict) or not required.issubset(runtime_host):
            raise ValueError("A fully prepared runtime host is required")
        self.coordination=coordination
        self.runtime_host=runtime_host
        self.owner_id=owner_id
        self._lock=threading.RLock()

    def process_one(self, *, owner_token: str, message_id: str) -> dict[str, Any]:
        if not isinstance(message_id,str) or not message_id.strip() or len(message_id)>128:
            raise ValueError("A bounded coordination message ID is required")
        with self._lock:
            owner=self.coordination._principal(owner_token)
            if owner.get("role")!="OWNER" or owner.get("actor_id")!=self.owner_id:
                raise PermissionError("Only the configured Owner can invoke the agent bridge")
            # Coordination message IDs are also the thread IDs for Owner-originated requests.
            thread=self.coordination.thread(token=owner_token,correlation_id=message_id,limit=100)
            original=next((m for m in thread if m.get("message_id")==message_id),None)
            if original is None or original.get("sender_id")!=self.owner_id:
                raise OwnerCoordinationBridgeError("Owner message was not found in its authenticated thread")
            agent_id=original.get("recipient_id")
            if agent_id not in self.runtime_host["agent_ids"]:
                raise OwnerCoordinationBridgeError("Recipient has no explicitly enabled runtime principal")
            agent_token=self.runtime_host["session_issuer"](agent_id)
            # Deterministic reply identity makes retries idempotent across process restarts.
            reply_id=hashlib.sha256(("wi-owner-reply:"+message_id).encode()).hexdigest()
            existing=next((m for m in thread if m.get("message_id")==reply_id),None)
            if existing:
                return {"status":"ALREADY_ANSWERED","message":existing}
            generated=self.runtime_host["runtime"].generate_mailbox_reply(
                session_token=agent_token,
                message={"message_id":message_id,"sender_id":self.owner_id,
                    "recipient_id":agent_id,"subject":original["subject"],"body":original["body"],
                    "correlation_id":original["correlation_id"]})
            try:
                sent=self.coordination.send(token=agent_token,message_id=reply_id,
                    recipient_id=self.owner_id,message_type="MESSAGE",priority=original["priority"],
                    subject=generated["subject"],body=generated["body"],
                    correlation_id=original["correlation_id"],
                    evidence_refs=[generated["artifact_ref"]])
            except sqlite3.IntegrityError:
                refreshed=self.coordination.thread(token=owner_token,
                    correlation_id=original["correlation_id"],limit=100)
                existing=next((m for m in refreshed if m.get("message_id")==reply_id),None)
                if existing:return {"status":"ALREADY_ANSWERED","message":existing}
                raise
            return {"status":"ANSWERED","message":sent,
                "artifact_ref":generated["artifact_ref"],"artifact_hash":generated["artifact_hash"]}
