"""Owner-gated administration for authenticated runtime principals and sessions.

This service is only provisioned inside an explicitly trusted runtime host. It does not
expose HTTP routes, start workers, rotate secrets, or grant runtime permissions.
"""
from __future__ import annotations

from typing import Any

from .ledger import EventLedger


class RuntimeAdministration:
    def __init__(self, *, owner_sessions: Any, runtime_sessions: Any,
                 ledger: EventLedger, owner_id: str = "FGT") -> None:
        if owner_sessions is None or runtime_sessions is None:
            raise ValueError("Trusted Owner and runtime session authorities are required")
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.ledger = ledger
        self.owner_id = owner_id

    def _authorize(self, owner_token: str) -> str:
        identity = self.owner_sessions.verify(owner_token)
        if identity.owner_id != self.owner_id:
            raise PermissionError("Only the constitutional Owner may administer runtime identity")
        return identity.owner_id

    def revoke_agent(self, *, owner_token: str, agent_id: str,
                     reason_ref: str) -> int:
        actor = self._authorize(owner_token)
        if not isinstance(reason_ref, str) or not reason_ref.strip():
            raise ValueError("Revocation evidence reference is required")
        revoked = self.runtime_sessions.revoke_agent(agent_id, reason=reason_ref.strip())
        self.ledger.append(
            actor_id=actor, actor_version="owner-session", domain="runtime-identity",
            event_type="runtime.agent_revoked", aggregate_id=agent_id,
            correlation_id=agent_id,
            payload={"reason_ref": reason_ref.strip(), "sessions_revoked": revoked},
        )
        return revoked

    def revoke_session(self, *, owner_token: str, runtime_token: str,
                       reason_ref: str) -> None:
        actor = self._authorize(owner_token)
        if not isinstance(reason_ref, str) or not reason_ref.strip():
            raise ValueError("Revocation evidence reference is required")
        claims, principal = self.runtime_sessions.verify(runtime_token)
        self.runtime_sessions.revoke_session(runtime_token)
        self.ledger.append(
            actor_id=actor, actor_version="owner-session", domain="runtime-identity",
            event_type="runtime.session_revoked", aggregate_id=principal.agent_id,
            correlation_id=claims["nonce"],
            payload={"reason_ref": reason_ref.strip(), "runtime_version": principal.runtime_version},
        )
