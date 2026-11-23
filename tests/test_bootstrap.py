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
            registry.write_text(json.dumps([{"agent_id":"WI","display_name":"WI","department":"global","role":"director","runtime_version":"unassigned"}]),encoding="utf-8")
            ledger=EventLedger(root/"wi.db")
            first=bootstrap_agents(root/"wi.db",ledger,registry); second=bootstrap_agents(root/"wi.db",ledger,registry)
            self.assertEqual(first["created"],["WI"]); self.assertEqual(second["existing"],["WI"])
            self.assertEqual(ProfileStore(root/"wi.db",ledger).get("WI").runtime_version,"unassigned")

if __name__ == "__main__": unittest.main()
