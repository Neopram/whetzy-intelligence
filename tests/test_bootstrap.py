"""Regression tests for dormant, idempotent and authority-safe roster bootstrap."""
import json
import tempfile
import unittest
from pathlib import Path

from wi.bootstrap import bootstrap_agents
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.profiles import ProfileStore


class BootstrapTests(unittest.TestCase):
    def test_bootstrap_is_idempotent_dormant_and_owner_gates_metadata_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            database = root / "wi.db"
            registry = root / "agents.json"
            initial = [{
                "agent_id": "WI",
                "display_name": "WI",
                "department": "global",
                "role": "director",
                "runtime_version": "unassigned",
                "clearance": {"level": "C4", "compartments": ["GLOBAL"]},
                "career_seed": {
                    "state": "CANDIDATE",
                    "rank": "UNRANKED",
                    "permissions": "none_by_default",
                },
                "avatar": {"asset_id": "avatar-WI"},
                "mentorship": {"role_mentor": "FGT"},
                "interests": {"declared": ["governance"], "observed": []},
            }]
            registry.write_text(json.dumps(initial), encoding="utf-8")
            ledger = EventLedger(database)

            first = bootstrap_agents(database, ledger, registry)
            second = bootstrap_agents(database, ledger, registry)
            self.assertEqual(first["created"], ["WI"])
            self.assertEqual(second["existing"], ["WI"])

            store = ProfileStore(database, ledger)
            profile = store.get("WI")
            self.assertEqual(profile.runtime_version, "unassigned")
            self.assertEqual(profile.metadata["avatar"]["asset_id"], "avatar-WI")
            self.assertNotIn("clearance", profile.metadata)
            self.assertNotIn("permissions", profile.metadata["career_seed"])
            self.assertEqual(profile.metadata_version, 1)

            changed = [{
                **initial[0],
                "avatar": {"asset_id": "avatar-WI-v2"},
                "interests": {"declared": ["governance", "teaching"], "observed": []},
            }]
            registry.write_text(json.dumps(changed), encoding="utf-8")

            with self.assertRaises(PermissionError):
                bootstrap_agents(database, ledger, registry)
            unchanged = store.get("WI")
            self.assertEqual(unchanged.metadata_version, 1)
            self.assertEqual(unchanged.metadata["avatar"]["asset_id"], "avatar-WI")

            owner_sessions = OwnerSessionAuthority(
                b"bootstrap-owner-secret-at-least-32-bytes",
                database,
                owner_id="FGT",
                ttl_seconds=300,
            )
            owner_token = owner_sessions.issue()
            third = bootstrap_agents(
                database,
                ledger,
                registry,
                owner_sessions=owner_sessions,
                owner_token=owner_token,
            )
            updated = store.get("WI")
            self.assertEqual(third["existing"], ["WI"])
            self.assertEqual(updated.profile_version, 1)
            self.assertEqual(updated.metadata_version, 2)
            self.assertEqual(updated.metadata["avatar"]["asset_id"], "avatar-WI-v2")

            assigned_roster = [{
                **changed[0],
                "runtime_version": "runtime-1",
            }]
            registry.write_text(json.dumps(assigned_roster), encoding="utf-8")
            with self.assertRaises(PermissionError):
                bootstrap_agents(
                    database,
                    ledger,
                    registry,
                    owner_sessions=owner_sessions,
                    owner_token=owner_token,
                )
            self.assertEqual(store.get("WI").runtime_version, "unassigned")

    def test_duplicate_roster_identity_is_rejected_before_profile_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "agents.json"
            item = {
                "agent_id": "WI",
                "display_name": "WI",
                "department": "global",
                "role": "director",
                "runtime_version": "unassigned",
            }
            registry.write_text(json.dumps([item, item]), encoding="utf-8")
            database = root / "wi.db"
            ledger = EventLedger(database)
            with self.assertRaises(ValueError):
                bootstrap_agents(database, ledger, registry)
            with self.assertRaises(KeyError):
                ProfileStore(database, ledger).get("WI")


if __name__ == "__main__":
    unittest.main()
