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
        claim_generation=message.get("claim_generation")
        if isinstance(claim_generation,bool) or not isinstance(claim_generation,int) or claim_generation<1:
            raise RuntimeError("Mailbox returned an invalid claim fencing generation")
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
                subject=subject,body=body,idempotency_key="agent-reply:"+message["message_id"],
                claim_generation=claim_generation)
        except Exception as exc:
            if getattr(exc, "wi_mailbox_outcome_uncertain", False):
                # A provider call may have completed or consumed budget. Obtain a fresh
                # session after session-only revocation; if the agent itself was revoked,
                # issuance fails closed and the lease expires naturally.
                recovery_token = self.session_issuer(self.agent_id)
                closed = self.mailbox.close_uncertain(
                    recipient_token=recovery_token, message_id=message["message_id"],
                    claim_generation=claim_generation, reason_code=type(exc).__name__[:64])
                return {"agent_id":self.agent_id,"message_id":message["message_id"],
                    "status":"UNCERTAIN","message_status":closed["message_status"],
                    "claim_generation":claim_generation}
            deferred=self.mailbox.defer(recipient_token=token,message_id=message["message_id"],
                claim_generation=claim_generation,reason_code=type(exc).__name__[:64])
            return {"agent_id":self.agent_id,"message_id":message["message_id"],
                "status":deferred["status"],"message_status":deferred.get("message_status"),
                "retry_at":deferred.get("retry_at"),
                "backoff_seconds":deferred.get("backoff_seconds"),
                "dead_lettered_at":deferred.get("dead_lettered_at"),
                "claim_count":deferred.get("claim_count")}
        return {"agent_id":self.agent_id,"message_id":message["message_id"],
            "response_message_id":response["message_id"],"correlation_id":response["correlation_id"],
            "status":"ANSWERED","artifact_ref":generated.get("artifact_ref"),
            "artifact_hash":generated.get("artifact_hash")}


class AgentMailboxProcessingSupervisor:
    """Owner-started, bounded mailbox processor; construction is always dormant."""
    def __init__(self, workers: dict[str, AgentMailboxWorker], *, lifecycle: Any,
                 poll_interval_seconds: float = 5.0, max_messages_per_cycle: int = 1):
        import threading
        import time
        if not isinstance(workers, dict) or not workers or len(workers) > 32:
            raise ValueError("Provide 1–32 provisioned mailbox workers")
        if any(not isinstance(key, str) or not key.strip()
               or not isinstance(worker, AgentMailboxWorker)
               or worker.agent_id != key for key, worker in workers.items()):
            raise ValueError("Mailbox workers must be keyed by their registered agent identity")
        if isinstance(poll_interval_seconds, bool) or not isinstance(poll_interval_seconds, (int, float)) or not 1 <= poll_interval_seconds <= 60:
            raise ValueError("Mailbox poll interval must be between 1 and 60 seconds")
        if isinstance(max_messages_per_cycle, bool) or not isinstance(max_messages_per_cycle, int) or not 1 <= max_messages_per_cycle <= 8:
            raise ValueError("Mailbox cycle limit must be between 1 and 8")
        self.workers = dict(workers)
        self.lifecycle = lifecycle
        self.poll_interval_seconds = float(poll_interval_seconds)
        self.max_messages_per_cycle = max_messages_per_cycle
        self._stop = threading.Event()
        self._thread = None
        self._lock = threading.RLock()
        self._started_once = False
        self._state = "PREPARED_NOT_STARTED"
        self._processed = 0
        self._failed_messages = 0
        self._attempted = 0
        self._empty_cycles = 0
        self._error_count = 0
        self._last_error_code = None
        self._last_activity_at = None
        self._next_worker = 0

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "state": self._state,
                "started": self._thread is not None and self._thread.is_alive(),
                "worker_count": len(self.workers),
                "poll_interval_seconds": self.poll_interval_seconds,
                "max_messages_per_cycle": self.max_messages_per_cycle,
                "processed_messages": self._processed,
                "failed_messages": self._failed_messages,
                "attempted_messages": self._attempted,
                "empty_cycles": self._empty_cycles,
                "error_count": self._error_count,
                "last_error_code": self._last_error_code,
                "last_activity_at": self._last_activity_at,
                "model_calls_possible": True,
                "external_actions_enabled": False,
            }

    def start(self) -> dict[str, Any]:
        import threading
        with self._lock:
            if self._started_once or self._stop.is_set():
                raise RuntimeError("Mailbox processing supervisor is single-use or already stopped")
            if self.lifecycle.status().get("state") != "READY":
                raise RuntimeError("Mailbox processing requires a READY runtime host")
            if self not in getattr(self.lifecycle, "managed_services", []):
                raise RuntimeError("Mailbox processing must be attached to host shutdown before start")
            self._started_once = True
            self._state = "STARTING"
            self._thread = threading.Thread(target=self._run, name="wi-mailbox-processing", daemon=True)
            self._thread.start()
        return self.status()

    def _run(self) -> None:
        import time
        try:
            while not self._stop.is_set() and not self.lifecycle.shutdown_event.is_set():
                attempted_this_cycle = 0
                worker_ids = list(self.workers)
                with self._lock:
                    self._last_error_code = None
                for offset in range(len(worker_ids)):
                    if self._stop.is_set() or self.lifecycle.shutdown_event.is_set():
                        break
                    if attempted_this_cycle >= self.max_messages_per_cycle:
                        break
                    index = (self._next_worker + offset) % len(worker_ids)
                    worker = self.workers[worker_ids[index]]
                    try:
                        result = worker.process_one()
                        if result is not None:
                            attempted_this_cycle += 1
                            status = result.get("status") if isinstance(result, dict) else None
                            with self._lock:
                                self._attempted += 1
                                if status == "ANSWERED":
                                    self._processed += 1
                                else:
                                    # Worker-level deferrals/dead letters are handled
                                    # outcomes, but not successful message processing.
                                    self._failed_messages += 1
                                self._last_activity_at = time.time()
                    except Exception as exc:
                        attempted_this_cycle += 1
                        with self._lock:
                            self._attempted += 1
                            self._failed_messages += 1
                            self._last_activity_at = time.time()
                            self._error_count += 1
                            self._last_error_code = type(exc).__name__[:64]
                self._next_worker = (self._next_worker + 1) % len(worker_ids)
                with self._lock:
                    if attempted_this_cycle == 0:
                        self._empty_cycles += 1
                    self._state = "DEGRADED" if self._last_error_code else "RUNNING"
                self._stop.wait(self.poll_interval_seconds)
        finally:
            with self._lock:
                self._state = "STOPPED"

    def stop(self) -> dict[str, Any]:
        self._stop.set()
        with self._lock:
            if self._thread is None:
                self._state = "STOPPED"
            elif self._thread.is_alive():
                self._state = "STOPPING"
        return self.status()

    def wait_stopped(self, *, timeout_seconds: float = 30.0) -> bool:
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 0 <= timeout_seconds <= 300:
            raise ValueError("timeout_seconds must be between 0 and 300")
        thread = self._thread
        if thread is None:
            return self._state == "STOPPED"
        thread.join(timeout_seconds)
        return not thread.is_alive()
