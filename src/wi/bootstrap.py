"""Idempotent bootstrap of the versioned agent roster."""
from __future__ import annotations
import json
from pathlib import Path
from .ledger import EventLedger
from .profiles import ProfileStore

def bootstrap_agents(database: str|Path, ledger: EventLedger, registry_path: str|Path|None=None) -> dict:
    path=Path(registry_path) if registry_path else Path(__file__).resolve().parents[2]/"config"/"agents.json"
    roster=json.loads(path.read_text(encoding="utf-8"))
    store=ProfileStore(database,ledger)
    created=[]; existing=[]
    identity_keys = {"agent_id", "display_name", "department", "role", "runtime_version",
                     "profile_version", "declared_style", "observed_dimensions"}
    for item in roster:
        metadata = {key: value for key, value in item.items() if key not in identity_keys}
        try:
            store.get(item["agent_id"])
            store.set_metadata(agent_id=item["agent_id"], metadata=metadata, actor_id="WI")
            existing.append(item["agent_id"])
        except KeyError:
            store.create(agent_id=item["agent_id"],display_name=item["display_name"],
                department=item["department"],role=item["role"],
                runtime_version=item["runtime_version"],declared_style=item.get("declared_style",{}),
                metadata=metadata)
            created.append(item["agent_id"])
    return {"created":created,"existing":existing,"total":len(roster)}
