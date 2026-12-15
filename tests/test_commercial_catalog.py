import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from wi.commercial_catalog import CommercialCatalogService, CommercialCatalogError


class FakeOwner:
    def __init__(self):
        self.revoked = False
    def verify(self, token, *, _connection=None):
        if token != "owner" or self.revoked:
            raise PermissionError("bad owner")
        return SimpleNamespace(owner_id="FGT", nonce="owner-session")


class CommercialCatalogTests(unittest.TestCase):
    def test_rejects_private_in_memory_database(self):
        with self.assertRaisesRegex(ValueError, "file-backed"):
            CommercialCatalogService(":memory:", owner_sessions=FakeOwner(), owner_id="FGT")

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=str(Path(self.tmp.name)/"wi.sqlite")
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TABLE owner_release_approvals(
                approval_id TEXT, asset_id TEXT, version_id TEXT, owner_id TEXT,
                status TEXT)""")
            db.execute("INSERT INTO owner_release_approvals VALUES(?,?,?,?,?)",
                ("ra-1","asset-1","pv-1","FGT","OWNER_RELEASE_APPROVED_NOT_PUBLISHED"))
        self.owner=FakeOwner()
        self.service=CommercialCatalogService(self.db,owner_sessions=self.owner,owner_id="FGT")

    def tearDown(self):
        self.tmp.cleanup()

    def create(self, version="pv-1"):
        return self.service.create_offer(owner_session="owner",version_id=version,
            product_type="SOFTWARE",title="WI Product",description="Digital product",
            currency="EUR",amount_minor=1999,billing_interval="ONE_TIME",
            fulfillment_type="DOWNLOAD",fulfillment_ref="artifact:sha256",
            terms_ref="terms:v1",support_policy_ref="support:v1")

    def _revoke_after_preflight(self):
        original=self.owner.verify
        def verify(token,*,_connection=None):
            identity=original(token,_connection=_connection)
            if _connection is None:
                self.owner.revoked=True
            return identity
        return verify

    def test_owner_revocation_between_preflight_and_offer_writes_is_fenced(self):
        with patch.object(self.owner,"verify",side_effect=self._revoke_after_preflight()):
            with self.assertRaises(PermissionError):
                self.create()
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_offers").fetchone()[0],0)

        self.owner.revoked=False
        offer=self.create()
        with patch.object(self.owner,"verify",side_effect=self._revoke_after_preflight()):
            with self.assertRaises(PermissionError):
                self.service.approve_for_channel_configuration(owner_session="owner",
                    offer_id=offer["offer_id"],approval_evidence_ref="owner-decision:revoked")
        self.owner.revoked=False
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("""SELECT COUNT(*) FROM commercial_offer_events
                WHERE offer_id=? AND event_type='OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION'""",
                (offer["offer_id"],)).fetchone()[0],0)

    def test_offer_requires_release_approval(self):
        with self.assertRaises(CommercialCatalogError):
            self.create("pv-unknown")

    def test_offer_is_draft_until_owner_approves(self):
        offer=self.create()
        self.assertEqual("DRAFT",offer["status"])
        approved=self.service.approve_for_channel_configuration(
            owner_session="owner",offer_id=offer["offer_id"],approval_evidence_ref="owner-decision:5")
        self.assertEqual("APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED",approved["status"])

    def test_offer_revision_is_immutable_and_versioned(self):
        first=self.create()
        second=self.service.create_offer(owner_session="owner",version_id="pv-1",
            product_type="SOFTWARE",title="WI Product v2",description="Revised product",
            currency="EUR",amount_minor=2499,billing_interval="ONE_TIME",
            fulfillment_type="DOWNLOAD",fulfillment_ref="artifact:sha256-2",
            terms_ref="terms:v2",support_policy_ref="support:v2",
            previous_offer_id=first["offer_id"])
        self.assertEqual(2,second["offer_revision"])

    def test_price_must_be_positive_integer_minor_units(self):
        with self.assertRaises(CommercialCatalogError):
            self.service.create_offer(owner_session="owner",version_id="pv-1",
                product_type="SOFTWARE",title="x",description="x",currency="EUR",
                amount_minor=0,billing_interval="ONE_TIME",fulfillment_type="DOWNLOAD",
                fulfillment_ref="x",terms_ref="x",support_policy_ref="x")

    def test_usage_pricing_requires_explicit_unit_and_immutable_details(self):
        offer=self.service.create_offer(owner_session="owner",version_id="pv-1",
            product_type="API",title="Metered API",description="Usage priced API",
            currency="EUR",amount_minor=100,billing_interval="USAGE",
            fulfillment_type="API_ENTITLEMENT",fulfillment_ref="api:basic",
            terms_ref="terms:v1",support_policy_ref="support:v1",
            pricing_model="API_METERED",
            pricing_details={"unit":"request","unit_amount_minor":2,"included_units":1000},
            territory_codes=["GR","IT"],entitlement_ref="entitlement:api-basic")
        self.assertEqual("API_METERED",offer["pricing_model"])
        stored=self.service.get_offer(owner_session="owner",offer_id=offer["offer_id"])
        self.assertEqual({"unit":"request","unit_amount_minor":2,"included_units":1000},stored["pricing_details"])
        self.assertEqual("UNASSESSED",stored["tax_treatment"])
        self.assertEqual(["GR","IT"],stored["territory_codes"])

    def test_pricing_model_interval_mismatch_is_rejected(self):
        with self.assertRaises(CommercialCatalogError):
            self.service.create_offer(owner_session="owner",version_id="pv-1",
                product_type="API",title="Bad",description="Bad",
                currency="EUR",amount_minor=100,billing_interval="ONE_TIME",
                fulfillment_type="API_ENTITLEMENT",fulfillment_ref="api:basic",
                terms_ref="terms:v1",support_policy_ref="support:v1",
                pricing_model="API_METERED",
                pricing_details={"unit":"request","unit_amount_minor":2})

    def test_bundle_requires_unique_component_references(self):
        with self.assertRaises(CommercialCatalogError):
            self.service.create_offer(owner_session="owner",version_id="pv-1",
                product_type="SOFTWARE",title="Bundle",description="Bundle",
                currency="EUR",amount_minor=1000,billing_interval="BUNDLE",
                fulfillment_type="DOWNLOAD",fulfillment_ref="bundle:1",
                terms_ref="terms:v1",support_policy_ref="support:v1",
                pricing_model="BUNDLE",pricing_details={"components":["asset:a","asset:a"]})

    def test_pricing_metadata_is_append_only(self):
        offer=self.create()
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE commercial_offer_pricing SET tax_treatment='ASSESSED' WHERE offer_id=?",
                    (offer["offer_id"],))

    def test_duplicate_offer_approval_is_rejected(self):
        offer=self.create()
        self.service.approve_for_channel_configuration(owner_session="owner",
            offer_id=offer["offer_id"],approval_evidence_ref="owner-decision:5")
        with self.assertRaises(CommercialCatalogError):
            self.service.approve_for_channel_configuration(owner_session="owner",
                offer_id=offer["offer_id"],approval_evidence_ref="owner-decision:6")

    def test_offer_records_are_append_only(self):
        offer=self.create()
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM commercial_offers WHERE offer_id=?",(offer["offer_id"],))


if __name__ == "__main__":
    unittest.main()
