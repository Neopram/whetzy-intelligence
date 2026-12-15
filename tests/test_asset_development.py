"""Regression tests for the Owner-gated, plan-only asset development engine."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from wi.asset_development import AssetDevelopmentEngine, AssetDevelopmentError
from wi.asset_registry import AssetRegistry


class Sessions:
    def __init__(self, database):
        self.database = str(Path(database).resolve())

    def verify(self, token, *, _connection=None):
        if _connection is None or not _connection.in_transaction:
            raise PermissionError("active transaction required")
        if token == "owner":
            return SimpleNamespace(owner_id="FGT")
        if token == "other":
            return SimpleNamespace(owner_id="other")
        raise PermissionError("invalid")


class Registry:
    def __init__(self, asset, database):
        self.asset = asset
        self.database = str(Path(database).resolve())
    def get(self, asset_id):
        if asset_id != self.asset["asset_id"]:
            raise ValueError("unknown")
        return self.asset


class AssetDevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.asset = {"asset_id":"product:1","owner_id":"FGT","lifecycle_state":"APPROVED",
            "version":2,"metadata":{"permissions":{"network":False,"publication":False}}}
        self.engine = AssetDevelopmentEngine(self.db, registry=Registry(self.asset, self.db),
            owner_sessions=Sessions(self.db), owner_id="FGT")

    def create(self, token="owner"):
        return self.engine.create_plan(owner_session=token, asset_id="product:1",
            objective="Build a private prototype", scope=["Core feature"],
            acceptance_criteria=["Reproducible output"], evidence_refs=["approval:1"])

    def test_owner_can_create_zero_budget_plan_only(self):
        plan = self.create()
        self.assertEqual(plan["status"], "PLANNED")
        self.assertEqual(plan["budget_eur"], 0)
        self.assertEqual(plan["execution"], "NOT_AUTHORIZED")
        self.assertEqual(plan["worker_assignment"], "NOT_ASSIGNED")
        self.assertFalse(plan["network"])
        self.assertFalse(plan["publication"])
        self.assertFalse(plan["deployment"])
        self.assertTrue(plan["reviewer_must_differ_from_author"])

    def test_invalid_or_non_owner_session_rejected(self):
        with self.assertRaises(PermissionError):
            self.create("bad")
        with self.assertRaises(PermissionError):
            self.create("other")

    def test_unapproved_asset_rejected(self):
        self.asset["lifecycle_state"] = "PROPOSED"
        with self.assertRaises(AssetDevelopmentError):
            self.create()

    def test_external_permissions_must_remain_disabled(self):
        self.asset["metadata"]["permissions"]["network"] = True
        with self.assertRaises(AssetDevelopmentError):
            self.create()

    def test_plan_is_retrievable_only_by_owner(self):
        plan = self.create()
        stored = self.engine.get_plan(owner_session="owner", plan_id=plan["plan_id"])
        self.assertEqual(stored["plan"]["asset_id"], "product:1")
        with self.assertRaises(PermissionError):
            self.engine.get_plan(owner_session="bad", plan_id=plan["plan_id"])
        with self.assertRaises(PermissionError):
            self.engine.get_plan(owner_session="other", plan_id=plan["plan_id"])


if __name__ == "__main__":
    unittest.main()
