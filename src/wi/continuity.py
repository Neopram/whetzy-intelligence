"""Model/runtime continuity checks over preserved historical records."""
from __future__ import annotations
from dataclasses import dataclass
from .ledger import EventLedger

@dataclass(frozen=True)
class ContinuityReport:
    chain_valid: bool
    first_bad_event_id: int | None
    event_count: int
    runtime_versions: tuple[str, ...]
    event_types: tuple[str, ...]


def inspect_history(ledger: EventLedger) -> ContinuityReport:
    events = ledger.list_events(limit=10000)
    valid, bad_id = ledger.verify_chain()
    return ContinuityReport(valid, bad_id, len(events),
        tuple(sorted({e.actor_version for e in events})),
        tuple(sorted({e.event_type for e in events})))
