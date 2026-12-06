"""Request-scoped authentication adapters for privileged domain services.

The session token is verified against the same SQLite transaction as the protected
operation. Caller-supplied actor IDs are compared with the verified principal and
never treated as credentials.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Callable

from .owner_auth import OwnerSessionAuthority
from .runtime import SessionAuthority
from .clearance import CLEARANCE_ORDER


OWNER_ONLY_ACTIONS = frozenset({
    "owner_channel.send_from_owner",
    "owner_channel.list_for_owner",
    "owner_channel.acknowledge",
    "governance.add_member",
    "governance.remove_member",
    "governance.propose_director_challenge",
    "governance.provision_permanent_seats",
    "governance.ratify_director",
})
AGENT_ONLY_ACTIONS = frozenset({
    "owner_channel.send_to_owner",
    "owner_channel.list_for_agent",
    "owner_channel.acknowledge_for_agent",
    "governance.vote",
})
READ_ACTIONS = frozenset({"governance.council_result"})


def require_canonical_authority_database(database: str | Path, **authorities: object) -> str:
    """Require every supplied session authority to share one canonical SQLite file."""
    canonical_database = Path(database).expanduser().resolve()
    for label, authority in authorities.items():
        if authority is None:
            raise ValueError(f"{label} is required")
        authority_database = getattr(authority, "database", None)
        if not isinstance(authority_database, (str, Path)) or not str(authority_database).strip():
            raise ValueError(f"{label} must expose its canonical database path")
        if Path(authority_database).expanduser().resolve() != canonical_database:
            raise ValueError(f"{label} must share the privileged services canonical database")
    return str(canonical_database)


def build_service_authorizer(
    *, owner_sessions: OwnerSessionAuthority | None,
    runtime_sessions: SessionAuthority | None, owner_id: str, database: str,
) -> Callable[[sqlite3.Connection, str, str, str], None]:
    """Build a deny-by-default authorizer for per-request owner/agent session tokens."""
    if not isinstance(owner_id, str) or not owner_id.strip():
        raise ValueError("owner_id is required")
    supplied_authorities = {label: authority for label, authority in (("OwnerSessionAuthority", owner_sessions), ("RuntimeSessionAuthority", runtime_sessions)) if authority is not None}
    canonical_database = Path(require_canonical_authority_database(database, **supplied_authorities))

    def authorize(db: sqlite3.Connection, actor_id: str, action: str,
                  session_token: str) -> None:
        if not db.in_transaction:
            raise PermissionError("Authorization must run inside the protected operation transaction")
        main_path = next((str(row[2]) for row in db.execute("PRAGMA database_list") if row[1] == "main"), "")
        if not main_path or Path(main_path).resolve() != canonical_database:
            raise PermissionError("Authorization connection is not the canonical WI database")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise PermissionError("A verified actor identity is required")
        if not isinstance(action, str) or not action.strip():
            raise PermissionError("A named authorization action is required")
        if not isinstance(session_token, str) or not session_token:
            raise PermissionError("A live session token is required")
        if action in OWNER_ONLY_ACTIONS or action in READ_ACTIONS:
            if owner_sessions is None:
                raise PermissionError("Owner session authority is unavailable")
            identity = owner_sessions.verify(session_token, _connection=db)
            if identity.owner_id != owner_id or actor_id != identity.owner_id:
                raise PermissionError("Verified Owner identity does not match the requested actor")
            return
        if action in AGENT_ONLY_ACTIONS:
            if runtime_sessions is None:
                raise PermissionError("Runtime agent session authority is unavailable")
            _, principal = runtime_sessions.verify(session_token, _connection=db)
            if principal.agent_id != actor_id or not principal.enabled:
                raise PermissionError("Verified agent identity does not match the requested actor")
            if action == "governance.vote" and (
                CLEARANCE_ORDER.get(principal.clearance_level, -1) < CLEARANCE_ORDER["C4"]
                or "COUNCIL-SECRET" not in principal.compartments
            ):
                raise PermissionError("Council voting requires C4 clearance and COUNCIL-SECRET compartment")
            return
        raise PermissionError("Action is not registered in the privileged service authorization policy")

    return authorize
