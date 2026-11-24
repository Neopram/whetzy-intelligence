import json
import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.bootstrap import bootstrap_agents
from wi.profiles import ProfileStore

class BootstrapTests(unittest.TestCase):
    def test_bootstrap_is_idempotent_and_agents_are_not_claimed_running(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); registry=root/"agents.json"
            registry.write_text(json.dumps([{"agent_id":"WI","display_name":"WI","department":"global","role":"director","runtime_version":"unassigned","avatar":{"asset_id":"avatar-WI"},"mentorship":{"role_mentor":"FGT"},"interests":{"declared":["governance"],"observed":[]}}]),encoding="utf-8")
            ledger=EventLedger(root/"wi.db")
            first=bootstrap_agents(root/"wi.db",ledger,registry); second=bootstrap_agents(root/"wi.db",ledger,registry)
            self.assertEqual(first["created"],["WI"]); self.assertEqual(second["existing"],["WI"])
            store=ProfileStore(root/"wi.db",ledger)
            profile=store.get("WI")
            self.assertEqual(profile.runtime_version,"unassigned")
            self.assertEqual(profile.metadata["avatar"]["asset_id"],"avatar-WI")
            self.assertEqual(profile.metadata_version,1)
            registry.write_text(json.dumps([{"agent_id":"WI","display_name":"WI","department":"global","role":"director","runtime_version":"unassigned","avatar":{"asset_id":"avatar-WI-v2"},"mentorship":{"role_mentor":"FGT"},"interests":{"declared":["governance","teaching"],"observed":[]}}]),encoding="utf-8")
            third=bootstrap_agents(root/"wi.db",ledger,registry)
            updated=store.get("WI")
            self.assertEqual(third["existing"],["WI"])
            self.assertEqual(updated.profile_version,1)
            self.assertEqual(updated.metadata_version,2)
            self.assertEqual(updated.metadata["avatar"]["asset_id"],"avatar-WI-v2")

if __name__ == "__main__": unittest.main()
