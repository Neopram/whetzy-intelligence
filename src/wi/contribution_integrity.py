"""Read-only integrity signals for merit/contribution evidence.

Signals are review prompts, never automatic findings, sanctions, score changes or
permission changes. The EventLedger remains the sole source of history.
"""
from __future__ import annotations

import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from typing import Any

from .ledger import EventLedger


class ContributionIntegrityDenied(PermissionError):
    pass


class ContributionIntegrityAnalyzer:
    def __init__(self, *, ledger: EventLedger, owner_sessions: Any,
                 agent_ids: list[str], owner_id: str = "FGT"):
        if ledger is None or owner_sessions is None or owner_id != "FGT":
            raise ValueError("FGT Owner and EventLedger required")
        if not isinstance(agent_ids, list) or any(
            not isinstance(value, str) or not value.strip() for value in agent_ids
        ):
            raise ValueError("agent_ids must be valid identities")
        authority_database = getattr(owner_sessions, "database", None)
        if (
            authority_database is None
            or Path(authority_database).resolve() != Path(ledger.database).resolve()
            or getattr(owner_sessions, "owner_id", None) != owner_id
        ):
            raise ValueError(
                "ContributionIntegrityAnalyzer and canonical FGT OwnerSessionAuthority "
                "must share one database and identity"
            )
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.agent_ids = tuple(dict.fromkeys(agent_ids))
        self.owner_id = owner_id

    def _owner(self, token: str, *, _connection: sqlite3.Connection | None = None):
        if _connection is not None and not _connection.in_transaction:
            raise ContributionIntegrityDenied(
                "Owner authorization must use the active integrity-read transaction"
            )
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise ContributionIntegrityDenied(
                "Authenticated FGT Owner session required"
            ) from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise ContributionIntegrityDenied("FGT Owner authorization required")
        return identity

    def analyze(self, *, owner_session: str, events_per_agent: int = 1000) -> dict[str, Any]:
        if (isinstance(events_per_agent, bool) or not isinstance(events_per_agent, int)
                or not 1 <= events_per_agent <= 5000):
            raise ValueError("events_per_agent must be 1..5000")

        identity = self._owner(owner_session)
        reviews = []
        # Hold one canonical ledger snapshot and linearize the protected read against
        # Owner-session revocation by revalidating the identical session nonce inside it.
        with closing(sqlite3.connect(self.ledger.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.ledger._require_same_database(db)
            transaction_identity = self._owner(owner_session, _connection=db)
            if transaction_identity.nonce != identity.nonce:
                raise ContributionIntegrityDenied(
                    "Owner session changed or was revoked before integrity analysis read"
                )
            for agent_id in self.agent_ids:
                for event in self.ledger.list_events_in_transaction(
                    db, aggregate_id=agent_id, limit=events_per_agent
                ):
                    if event.event_type != "merit.assessed":
                        continue
                    payload = event.payload
                    refs = payload.get("evidence_refs", []) if isinstance(payload, dict) else []
                    reviews.append({
                        "reviewer_id": event.actor_id,
                        "reviewee_id": agent_id,
                        "event_id": event.event_id,
                        "evidence_refs": refs,
                        "tier": payload.get("tier"),
                        "integrity_flags": payload.get("integrity_flags", []),
                    })

        evidence_owners = defaultdict(list)
        reviewer_counts = Counter()
        reviewed_pairs = set()
        for item in reviews:
            reviewer = item["reviewer_id"]
            reviewee = item["reviewee_id"]
            reviewer_counts[reviewer] += 1
            reviewed_pairs.add((reviewer, reviewee))
            for ref in item["evidence_refs"]:
                if isinstance(ref, str) and ref.strip():
                    evidence_owners[ref].append({
                        "reviewer_id": reviewer,
                        "reviewee_id": reviewee,
                        "event_id": item["event_id"],
                    })

        flags = []
        for item in reviews:
            if item["reviewer_id"] == item["reviewee_id"]:
                flags.append({
                    "kind": "SELF_REVIEW",
                    "severity": "HIGH",
                    "event_ids": [item["event_id"]],
                    "agents": [item["reviewee_id"]],
                })
        for ref, owners in evidence_owners.items():
            unique = {
                (item["reviewer_id"], item["reviewee_id"], item["event_id"])
                for item in owners
            }
            if len(unique) > 1:
                flags.append({
                    "kind": "DUPLICATE_EVIDENCE_REFERENCE",
                    "severity": "REVIEW",
                    "evidence_ref": ref,
                    "event_ids": sorted({item["event_id"] for item in owners}),
                    "agents": sorted(
                        {item["reviewer_id"] for item in owners}
                        | {item["reviewee_id"] for item in owners}
                    ),
                })
        reciprocal = set()
        for reviewer, reviewee in reviewed_pairs:
            if reviewer != reviewee and (reviewee, reviewer) in reviewed_pairs:
                reciprocal.add(tuple(sorted((reviewer, reviewee))))
        for first, second in sorted(reciprocal):
            flags.append({
                "kind": "RECIPROCAL_REVIEW_PAIR",
                "severity": "HIGH",
                "agents": [first, second],
                "event_ids": [],
            })
        total = len(reviews)
        for reviewer, count in reviewer_counts.items():
            if total >= 3 and count / total > 0.5:
                flags.append({
                    "kind": "REVIEWER_CONCENTRATION",
                    "severity": "REVIEW",
                    "agents": [reviewer],
                    "assessment_count": count,
                    "assessment_total": total,
                })
        return {
            "source": "CANONICAL_APPEND_ONLY_EVENT_LEDGER",
            "assessment_count": total,
            "reviewer_count": len(reviewer_counts),
            "flags": flags,
            "reviewer_distribution": dict(reviewer_counts),
            "policy": {
                "automatic_sanctions": False,
                "automatic_score_changes": False,
                "automatic_permission_changes": False,
                "human_review_required": True,
                "false_positive_warning": (
                    "Signals are triage prompts, not proof of collusion or misconduct."
                ),
            },
        }
