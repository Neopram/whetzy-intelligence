"""Read-only, evidence-linked contribution projection over the canonical EventLedger.

No second contribution ledger, token balance, wallet, payable or permission grant is
created. Merit remains non-financial recognition only.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any
from datetime import datetime, timezone

from .ledger import EventLedger


class ContributionProjectionDenied(PermissionError):
    pass


class AgentContributionProjection:
    def __init__(self, *, ledger: EventLedger, owner_sessions: Any,
                 agent_ids: list[str], owner_id: str = "FGT"):
        if ledger is None or owner_sessions is None or owner_id != "FGT":
            raise ValueError("FGT Owner authority and canonical EventLedger required")
        if not isinstance(agent_ids, list) or any(
            not isinstance(value, str) or not value.strip() for value in agent_ids
        ):
            raise ValueError("agent_ids must be a list of identities")
        authority_database = getattr(owner_sessions, "database", None)
        if (
            authority_database is None
            or Path(authority_database).resolve() != Path(ledger.database).resolve()
            or getattr(owner_sessions, "owner_id", None) != owner_id
        ):
            raise ValueError(
                "AgentContributionProjection and canonical FGT OwnerSessionAuthority "
                "must share one database and identity"
            )
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.agent_ids = tuple(dict.fromkeys(agent_ids))
        self.owner_id = owner_id

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None):
        if _connection is not None and not _connection.in_transaction:
            raise ContributionProjectionDenied(
                "Owner authorization must use the active contribution-read transaction"
            )
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise ContributionProjectionDenied(
                "Authenticated FGT Owner session required"
            ) from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise ContributionProjectionDenied(
                "Only FGT may view institutional contribution evidence"
            )
        return identity

    def snapshot(self, *, owner_session: str, limit_agents: int = 100,
                 events_per_agent: int = 1000) -> dict[str, Any]:
        if (isinstance(limit_agents, bool) or not isinstance(limit_agents, int)
                or not 1 <= limit_agents <= 200):
            raise ValueError("limit_agents must be 1..200")
        if (isinstance(events_per_agent, bool) or not isinstance(events_per_agent, int)
                or not 1 <= events_per_agent <= 5000):
            raise ValueError("events_per_agent must be 1..5000")

        identity = self._owner(owner_session)
        agents = []
        # Revalidate and read the complete projection from one canonical SQLite snapshot.
        # BEGIN IMMEDIATE linearizes this protected read against concurrent Owner revocation.
        with closing(sqlite3.connect(self.ledger.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.ledger._require_same_database(db)
            transaction_identity = self._owner(owner_session, _connection=db)
            if transaction_identity.nonce != identity.nonce:
                raise ContributionProjectionDenied(
                    "Owner session changed or was revoked before contribution projection read"
                )
            for agent_id in self.agent_ids[:limit_agents]:
                events = self.ledger.list_events_in_transaction(
                    db, aggregate_id=agent_id, limit=events_per_agent
                )
                contributions = []
                for event in events:
                    if event.event_type != "merit.assessed":
                        continue
                    payload = event.payload
                    flags = payload.get("integrity_flags", [])
                    void = payload.get("tier") == "VOID" or bool(flags)
                    contributions.append({
                        "event_id": event.event_id,
                        "at": event.timestamp_utc,
                        "evaluator_id": event.actor_id,
                        "department": event.domain,
                        "tier": payload.get("tier", "UNKNOWN"),
                        "score": payload.get("score"),
                        "non_financial_points": payload.get("non_financial_points", 0),
                        "dimensions": payload.get("dimensions", {}),
                        "weights": payload.get("weights", {}),
                        "sample_size": payload.get("sample_size", 0),
                        "evidence_refs": payload.get("evidence_refs", []),
                        "integrity_flags": flags,
                        "rubric_version": payload.get("rubric_version"),
                        "evidence_state": (
                            "VOID_INTEGRITY_FLAG" if void
                            else "INDEPENDENTLY_ASSESSED_NOT_EXTERNAL_VERIFIED"
                        ),
                        "permissions_changed": False,
                        "financial_value": None,
                    })
                valid = [
                    item for item in contributions
                    if item["evidence_state"] != "VOID_INTEGRITY_FLAG"
                ]
                agents.append({
                    "agent_id": agent_id,
                    "contribution_count": len(contributions),
                    "independently_assessed_count": len(valid),
                    "void_count": len(contributions) - len(valid),
                    "non_financial_points": sum(
                        int(item["non_financial_points"] or 0) for item in valid
                    ),
                    "sample_size_total": sum(
                        int(item["sample_size"] or 0) for item in valid
                    ),
                    "latest_assessment_at": contributions[-1]["at"] if contributions else None,
                    "contributions": contributions,
                    "reputation_scalar": "NOT_COMPUTED",
                    "authority_effect": "NONE",
                    "financial_entitlement": "NONE",
                })

        return {
            "as_of": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": "CANONICAL_APPEND_ONLY_EVENT_LEDGER",
            "agents": agents,
            "totals": {
                "agents_included": len(agents),
                "assessments": sum(item["contribution_count"] for item in agents),
                "independent_assessments": sum(
                    item["independently_assessed_count"] for item in agents
                ),
                "void_assessments": sum(item["void_count"] for item in agents),
                "non_financial_points": sum(
                    item["non_financial_points"] for item in agents
                ),
            },
            "policy": {
                "transferable_points": False,
                "token_balances": False,
                "cash_or_payables": False,
                "permissions_from_merit": False,
                "owner_reserved_actions": True,
                "external_provider_or_whetzy_contributions": False,
            },
        }
