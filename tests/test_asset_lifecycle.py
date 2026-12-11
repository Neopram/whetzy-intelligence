"""Tests for immutable, Owner-gated product version metadata."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from wi.asset_development import AssetDevelopmentEngine
from wi.asset_lifecycle import ProductLifecycle, ProductLifecycleError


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


class Development:
    def __init__(self, plan, database):
        self.plan = plan
        self.database = str(Path(database).resolve())
    def get_plan(self, *, owner_session, plan_id):
        if owner_session != "owner":
            raise PermissionError("invalid")
        if plan_id != self.plan["plan_id"]:
            raise ValueError("unknown")
        return self.plan


class ProductLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.asset = {"asset_id":"product:one","owner_id":"FGT","lifecycle_state":"APPROVED",
            "version":3,"metadata":{"permissions":{"network":False,"publication":False,"deployment":False}}}
        plan_data = {"asset_id":"product:one","asset_version":3,"execution":"NOT_AUTHORIZED"}
        plan_raw = __import__("json").dumps(plan_data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        self.plan = {"plan_id":"dev-" + "a"*32,"asset_id":"product:one","asset_version":3,
            "status":"PLANNED","plan":plan_data,"plan_sha256":hashlib.sha256(plan_raw.encode("utf-8")).hexdigest()}
        self.lifecycle = ProductLifecycle(self.db, registry=Registry(self.asset, self.db),
            development=Development(self.plan, self.db), owner_sessions=Sessions(self.db), owner_id="FGT")

    def record(self, version="1.0.0"):
        return self.lifecycle.record_version(owner_session="owner", asset_id="product:one",
            product_version=version, development_plan_id=self.plan["plan_id"],
            artifact_ref="artifact:sha256:sample",
            artifact_sha256=hashlib.sha256(b"artifact").hexdigest(),
            changelog="Initial metadata record", dependency_refs=["python:stdlib"],
            license_status="RIGHTS_REVIEW_REQUIRED",
            license_evidence_refs=["license:review:pending"],
            provenance_refs=["source:commit:abc"], rollback_ref="rollback:keep-prior-version")

    def test_records_version_without_claiming_release(self):
        item = self.record()
        self.assertEqual(item["metadata"]["release_status"], "RECORDED_NOT_RELEASE_APPROVED")
        self.assertFalse(item["metadata"]["publication"])
        self.assertFalse(item["metadata"]["deployment"])
        self.assertFalse(item["metadata"]["distribution"])
        self.assertTrue(self.lifecycle.verify(owner_session="owner", asset_id="product:one")["ok"])

    def test_only_owner_can_record_or_read(self):
        with self.assertRaises(PermissionError):
            self.lifecycle.get_version(owner_session="other", version_id="pv-" + "0"*32)
        with self.assertRaises(PermissionError):
            self.lifecycle.list_versions(owner_session="other", asset_id="product:one")
        with self.assertRaises(PermissionError):
            self.lifecycle.record_version(owner_session="other", asset_id="product:one",
                product_version="1.0.0", development_plan_id=self.plan["plan_id"],
                artifact_ref="a", artifact_sha256=hashlib.sha256(b"a").hexdigest(),
                changelog="c", dependency_refs=["d"], license_status="pending",
                license_evidence_refs=["l"], provenance_refs=["p"], rollback_ref="r")

    def test_rejects_unapproved_or_externally_enabled_asset(self):
        self.asset["lifecycle_state"] = "PROPOSED"
        with self.assertRaises(ProductLifecycleError):
            self.record()
        self.asset["lifecycle_state"] = "APPROVED"
        self.asset["metadata"]["permissions"]["deployment"] = True
        with self.assertRaises(ProductLifecycleError):
            self.record()

    def test_rejects_wrong_plan_and_bad_digest(self):
        self.plan["asset_id"] = "product:other"
        with self.assertRaises(ProductLifecycleError):
            self.record()
        self.plan["asset_id"] = "product:one"
        with self.assertRaises(ProductLifecycleError):
            self.lifecycle.record_version(owner_session="owner", asset_id="product:one",
                product_version="1.0.0", development_plan_id=self.plan["plan_id"],
                artifact_ref="a", artifact_sha256="not-a-digest", changelog="c",
                dependency_refs=["d"], license_status="pending",
                license_evidence_refs=["l"], provenance_refs=["p"], rollback_ref="r")

    def test_version_must_increase(self):
        self.record("1.2.0")
        with self.assertRaises(ProductLifecycleError):
            self.record("1.1.9")

    def test_version_rows_are_immutable(self):
        item = self.record()
        import sqlite3
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE product_versions SET product_version='2.0.0' WHERE version_id=?",
                           (item["version_id"],))


if __name__ == "__main__":
    unittest.main()
